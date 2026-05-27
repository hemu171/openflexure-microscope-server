"""Experimental autofocus algorithms for the OpenFlexure Microscope.

This module defines a Thing that is responsible for using the stage and
camera together to perform an autofocus routine, and for collecting stacks
of images (a 'z-stack').

See repository root for licensing information.
"""

import os
import time
from typing import Literal

import muyltiprocessing as mp
import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter
from scipy.optimize import minimize

import labthings_fastapi as lt

from .autofocus import AutofocusThing, JPEGSharpnessMonitor, SharpnessDataArrays
from .camera import BaseCamera
from .stage import BacklashCompensation
from .stage.sangaboard import SangaboardThing


class ExperimentalAutofocusThing(lt.Thing):
    """An experimental autofocus algorithm that uses feedforward control."""

    _autofocus: AutofocusThing = lt.thing_slot()
    _stage: SangaboardThing = lt.thing_slot()
    _cam: BaseCamera = lt.thing_slot()

    def process_sharpness_sweep_data(
        self,
        positions: ArrayLike,
        sizes: ArrayLike,
        sigma: float = 2,
    ) -> tuple[NDArray, NDArray]:
        """Process the data obtained from a sharpness sweep into forward and reverse sweeps, with the size data smoothed.

        :param positions: The times for the frames.
        :parameter sizes: The JPEG sizes.
        :param sigma: The standard deviation for Gaussian kernel used in smoothing the size data.


        :returns: numpy arrays containing
        - forward z positions
        - smoothed forward sizes
        """
        forward_sizes = np.asarray(sizes)
        forward_z_positions = np.asarray(positions)
        forward_sizes_smoothed = gaussian_filter(forward_sizes, sigma=sigma)
        return forward_z_positions, forward_sizes_smoothed

    def perform_spline_refit(
        self,
        positions: ArrayLike,
        sizes: ArrayLike,
        template_spline: CubicSpline,
        peak_time: float,
    ) -> tuple[float, float]:
        """Fit sharpness data to a template spline.

        This function takes a template spline for an autofocus curve, and some new sharpness data,
        and updates queues with updated values for the number of iterations and the newly calculated
        focus peak.
        """
        # Process the sharpness data
        points_near_peak, size_near_peak = self.process_sharpness_sweep_data(
            positions, sizes, sigma=2
        )
        # Chop off the end element (magic, I do not know what is wrong with the end element)
        z_meas = points_near_peak
        z_meas = np.array(z_meas)
        size_meas = size_near_peak

        # Set parameter guesses and bounds for re-fit

        def transformed_curve(
            template_spline: CubicSpline, x: NDArray, shift: float, scale: float
        ) -> NDArray:
            """Transform the template spline according to fit parameters.

            Define a transformation to the curve that shifts it in z,
            stretches it in z, and scales it in size.
            """
            z_transformed = shift + x
            return scale * template_spline(z_transformed)

        def objective(params: NDArray) -> float:
            """Minimisation function."""
            shift, scale = params

            size_pred = transformed_curve(
                template_spline, z_meas.astype(float), shift, scale
            )
            return np.sum((size_pred - size_meas) ** 2)

        params0 = [0.0, 1.0]
        bounds = [(-100, 100), (0.1, 2.0)]

        start_time = time.time()
        res = minimize(objective, params0, bounds=bounds, method="Powell")
        end_time = time.time()
        self.logger.info(f"Took {start_time - end_time}s to minimise")
        shift_fit, scale_fit = res.x

        self.logger.info(f"Shift is: {shift_fit}")

        z_pred = np.arange(peak_time, peak_time + 50, 0.1, dtype=float)
        size_pred = transformed_curve(template_spline, z_pred, shift_fit, scale_fit)

        peak_est = np.argmax(size_pred)
        size_peak = z_pred[peak_est]

        return size_peak, z_meas

    @lt.action
    def spline_autofocus(
        self,
        dz: int = 10000,
        start_point: int = -5000,
    ) -> SharpnessDataArrays:
        """Autofocus by fitting against a previous sharpness sweep."""
        # Move the stage to the predefined start point (this will likely be changed once this is better developed)
        self._stage.move_relative(
            z=-dz // 2, backlash_compensation=BacklashCompensation.Z_ONLY
        )

        # Perform a sharpness sweep of distance dz
        sharpness_data = self._autofocus.z_move_and_measure_sharpness([dz])

        # Process the sharpness data and work out an estimate for the peak location
        forward_positions, forward_sizes = self.process_sharpness_sweep_data(
            sharpness_data.jpeg_times, sharpness_data.jpeg_sizes
        )

        peak_idx = np.argmax(forward_sizes)
        self.logger.info(f"Peak estimate index: {peak_idx}")
        peak_time = forward_positions[peak_idx]
        peak_estimate = (forward_positions[peak_idx] - forward_positions[0]) * (
            1e3
        ) + start_point
        self.logger.info(
            f"Sweep completed, first estimate of peak time: {peak_time:.2f}"
        )

        # Find a template for the autofocus curve
        template_spline = CubicSpline(
            forward_positions, forward_sizes, extrapolate=True
        )

        # Move the stage back to the start point, and then move to around 2000 steps from where the peak should be
        # Extra move forward is to eliminate backlash
        self._stage.move_relative(
            x=0,
            y=0,
            z=peak_estimate - self._stage.position["z"] - 2000,
            backlash_compensation=BacklashCompensation.Z_ONLY,
        )

        positions = []
        sizes = []

        # move_rel is used here instead of move_relative so that the code can continue after
        # the command is sent, i.e. we're effectively using the Sangaboard asynchronously.

        with self._stage._hardware_lock:
            self._stage._sangaboard.move_rel(-10000, axis="z")

        i = 0
        fit = False

        # Run the sharpness monitor so we can monitor the sharpness of each individual frame
        with JPEGSharpnessMonitor(self._stage, self._cam) as sharpness_monitor:
            # "While the peak has not been located, for every new frame, append sharpness and position to existing data"
            # "and fit/extrapolate a spline to the data. Change the parameters so it can fit the current trajectory."

            temp_time_at_frame = 0

            frame_rates = np.array([])

            while not fit:
                # Wait for a new frame event, and then clear it straight away
                sharpness_monitor.new_frame_arrived.wait()
                sharpness_monitor.new_frame_arrived.clear()

                time_at_frame = time.time()
                frame_rates = np.append(
                    frame_rates, np.abs(1 / (time_at_frame - temp_time_at_frame))
                )

                temp_time_at_frame = time_at_frame

                # Save the new positions and sizes

                positions.append(sharpness_monitor.jpeg_times[-1])
                sizes.append(sharpness_monitor.jpeg_sizes[-1])

                # Fit the new data points to the old spline template

                size_peak, z_meas = self.perform_spline_refit(
                    positions, sizes, template_spline, peak_time
                )
                i += 1
                if i > 50:
                    self.logger.info(f"Peak Time: {size_peak}")
                    self.logger.info(f"Measured Time values {z_meas}")
                    time.sleep(size_peak - positions[-1])
                    with self._stage._hardware_lock:
                        self._stage._sangaboard.query("stop")
                    fit = True

        self.logger.info("Thread ended")
        self.logger.info(f"iterations: {i}")
        frame_rates = frame_rates[2:]
        self.logger.info(f"Average frame rate: {np.mean(frame_rates):.2f} fps")
        self._stage.update_position()

        return sharpness_monitor.data_to_array()

    # The methods below are from Henry's "queued autofocus" branch.

    def split_and_smooth_sharpness_sweep_data(
        self,
        sharpness_data: SharpnessDataArrays,
        sigma: float = 2,
        sweep_type: Literal["continuous", "stepped"] = "continuous",
    ) -> tuple[NDArray, NDArray]:
        """Split a sharpness sweep into forward and reverse sweeps, with the size data smoothed.

        :param sharpness_data: The data obtained from the autofocus sharpness sweep.
        :param sigma: The standard deviation for Gaussian kernel used in smoothing the size data.
        :param sweep_type: The type of sweep, either 'continuous' or 'stepped'.


        :returns: numpy arrays containing
            - forward z positions
            - smoothed forward sizes
        """
        # Extract the data from the sharpness_data dictionary
        times = sharpness_data.jpeg_times
        sizes = sharpness_data.jpeg_sizes
        positions = sharpness_data.stage_positions
        z_positions = np.array(el["z"] for el in positions)

        # If the sweep type is continuous, we need to interpolate the z positions
        # to match the times, otherwise we can use the positions directly
        if sweep_type == "continuous":
            z_positions_interpolated = np.interp(
                times, sharpness_data.stage_times, z_positions
            )
            reverse_index = np.argmax(z_positions_interpolated)
        # We already have all of the z positions in the stepped sharpness_data, so we can use them directly
        else:
            z_positions_interpolated = z_positions
            reverse_index = np.argmax(z_positions_interpolated)

        # Crop to the forward sweeps
        forward_sizes = sizes[0:reverse_index]
        forward_z_positions = z_positions_interpolated[0:reverse_index]

        # Smooth the size data using a Gaussian filter
        forward_sizes_smoothed = gaussian_filter(forward_sizes, sigma=sigma)

        return forward_z_positions, forward_sizes_smoothed

    def check_if_at_peak(
        self,
        positions: mp.Queue,
        stop_flag: mp.Event,
        iterations: mp.Queue,
        size_peaks: mp.Queue,
    ) -> None:
        """Continuously re-fit the sharpness data against the template.

        Continuously update the position of the stage and check it against the newly calculated size peak

        If we are only using the data after 30 iterations, we dont need to perform a spline fit until
        we have done 30 iterations. (to be fixed)
        """
        # Set this process to run on a separate core, hopefully improving performance
        pid = os.getpid()
        affinity = {2}
        os.sched_setaffinity(pid, affinity)

        self.logger.info("Thread started")
        with self._stage._hardware_lock:
            self._stage._sangaboard.move_rel(-10000, axis="z")
        time_started = time.time()
        while not stop_flag.is_set():
            if time.time() > time_started + 10:
                self.logger.info("Thread timed out")
                return
            positions.put(-self._stage.position["z"])
            time.sleep(0.01)
            self._stage.update_position()
            with self._stage._hardware_lock:
                if iterations.get() >= 38 and (
                    -self._stage.position["z"] >= size_peaks.get()
                ):
                    stop_flag.set()
                else:
                    continue
        with self._stage._hardware_lock:
            self._stage._sangaboard.query("stop")
        self.logger.info("Stop query sent!")
        self.logger.info(f"Final peak at: {size_peaks.get():.2f}")

    def perform_spline_refit_queued(
        self,
        iterations: mp.Queue,
        size_peaks: mp.Queue,
        partial_sharpness_data: SharpnessDataArrays,
        template_spline: CubicSpline,
        peak_estimate: float,
        i: int,
    ) -> None:
        """Fit a template spline to the current autofocus sweep.

        This function takes a template spline for an autofocus curve, and some new sharpness data,
        and updates queues with updated values for the number of iterations and the newly calculated
        focus peak.
        """
        # Process the sharpness data
        points_near_peak, size_near_peak = self.split_and_smooth_sharpness_sweep_data(
            partial_sharpness_data, sigma=2, sweep_type="stepped"
        )
        # Chop off the end element (magic, I do not know what is wrong with the end element)
        z_meas = points_near_peak[0:-1]
        z_meas = np.array(z_meas)
        size_meas = size_near_peak[0:-1]

        # Set parameter guesses and bounds for re-fit

        def transformed_curve(
            template_spline: CubicSpline,
            x: NDArray,
            shift: float,
            stretch: float,
            scale: float,
        ) -> NDArray:
            """Shift and scale the template curve in x, and scale it in y."""
            z_transformed = shift + x * stretch
            return scale * template_spline(z_transformed)

        def objective(params: NDArray) -> float:
            """Perform a least squares fit on the data to the spline template."""
            shift, stretch, scale = params
            if stretch <= 0:
                return np.inf
            size_pred = transformed_curve(
                template_spline, z_meas.astype(float), shift, stretch, scale
            )
            return np.sum((size_pred - size_meas) ** 2)

        params0 = [0.0, 1.0, 1.0]
        bounds = [(-200, 200), (0.5, 2.0), (0.1, 2.0)]

        # Do a least squares fit and work out the new parameters for the new spline
        res = minimize(objective, params0, bounds=bounds)
        shift_fit, stretch_fit, scale_fit = res.x

        z_pred = np.arange(peak_estimate - 1000, peak_estimate + 1000, 1, dtype=float)
        size_pred = transformed_curve(
            template_spline, z_pred, shift_fit, stretch_fit, scale_fit
        )

        forward_peak_index = np.argmax(size_pred)

        size_peak = z_pred[forward_peak_index]

        time.sleep(0)

        i = i + 1
        iterations.put(i)

        size_peaks.put(size_peak)

        return i

    @lt.action
    def spline_autofocus_queued(
        self, dz: int = 10000, start_point: int = -5000
    ) -> SharpnessDataArrays:
        """Experimental autofocus method using on-the-fly fitting."""
        partial_sharpness_data = {
            "jpeg_times": [],
            "jpeg_sizes": [],
            "stage_positions": [],
            "stage_times": [],
        }

        # Move the stage to the predefined start point (this will likely be changed once this is better developed)
        self._stage.move_absolute(
            x=self._stage.position["x"], y=self._stage.position["y"], z=start_point
        )

        # Perform a sharpness sweep of distance dz
        sharpness_data = self._autofocus.z_move_and_measure_sharpness([dz])

        # Process the sharpness data and work out an estimate for the peak location
        forward_positions, forward_sizes = self.split_and_smooth_sharpness_sweep_data(
            sharpness_data
        )
        peak_estimate = forward_positions[np.argmax(forward_sizes)]
        self.logger.info(
            f"Sweep completed, first estimate of peak: {peak_estimate:.2f}"
        )

        # Find a template for the autofocus curve
        template_spline = CubicSpline(
            forward_positions, forward_sizes, extrapolate=True
        )

        # Move the stage back to the start point, and then move to around 2000 steps from where the peak should be
        # Extra move forward is to eliminate backlash
        self._stage.move_relative(x=0, y=0, z=-dz)
        self._stage.move_relative(
            x=0, y=0, z=peak_estimate - self._stage.position["z"] - 3200
        )
        self._stage.move_relative(x=0, y=0, z=200)

        positions = []
        sizes = []

        # Create an event to stop the stage when it is at the focus position
        # and save the number of iterations and current size peak in a queue
        stop_flag = mp.Event()
        iterations = mp.Queue()
        size_peaks = mp.Queue()
        positions_queue = mp.Queue()

        i = 0
        iterations.put(i)
        # start a move of 10000 steps, move_rel is used here instead of move_relative so that the code can continue after
        # the command is sent

        # Start a thread to continuously check the stopping condition
        check_position_thread = mp.Process(
            target=self.check_if_at_peak,
            args=(positions_queue, stop_flag, iterations, size_peaks),
        )

        check_position_thread.start()

        # Run the sharpness monitor so we can monitor the sharpness of each individual frame
        with JPEGSharpnessMonitor(self._stage, self._cam) as sharpness_monitor:
            # "While the peak has not been located, for every new frame, append sharpness and position to existing data"
            # "and fit/extrapolate a spline to the data. Change the parameters so it can fit the current trajectory."

            temp_time_at_frame = 0

            frame_rates = np.array([])

            while not stop_flag.is_set():
                # Wait for a new frame event, and then clear it straight away
                sharpness_monitor.new_frame_arrived.wait()
                sharpness_monitor.new_frame_arrived.clear()

                time_at_frame = time.time()
                frame_rates = np.append(
                    frame_rates, np.abs(1 / (time_at_frame - temp_time_at_frame))
                )
                temp_time_at_frame = time_at_frame

                # Save the new positions and sizes
                positions.append(positions_queue.get())
                self.logger.info(f"Stage position is: {positions[-1]}")
                sizes.append(sharpness_monitor.jpeg_sizes[-1])

                # Update dictionary with new values
                partial_sharpness_data.update({"stage_positions": positions})
                partial_sharpness_data.update({"jpeg_sizes": sizes})

                # Fit the new data points to the old spline template
                i = self.perform_spline_refit_queued(
                    iterations,
                    size_peaks,
                    partial_sharpness_data,
                    template_spline,
                    peak_estimate,
                    i,
                )

        # Join the thread
        check_position_thread.join()
        self.logger.info("Thread ended")
        self.logger.info(f"iterations: {i}")
        frame_rates = frame_rates[2:]
        self.logger.info(f"Average frame rate: {np.mean(frame_rates):.2f} fps")
