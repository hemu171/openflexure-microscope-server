"""Experimental autofocus algorithms for the OpenFlexure Microscope.

This module defines a Thing that is responsible for using the stage and
camera together to perform an autofocus routine, and for collecting stacks
of images (a 'z-stack').

See repository root for licensing information.
"""

import time
from typing import Sequence

import numpy as np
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
        positions: Sequence[float],
        sizes: Sequence[float],
        sigma: float = 2,
    ) -> tuple[np.ndarray, np.ndarray]:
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
        positions: Sequence[float],
        sizes: Sequence[float],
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
            positions, sizes, sigma=2, sweep_type="stepped"
        )
        # Chop off the end element (magic, I do not know what is wrong with the end element)
        z_meas = points_near_peak
        z_meas = np.array(z_meas)
        size_meas = size_near_peak

        # Set parameter guesses and bounds for re-fit

        def transformed_curve(
            template_spline: CubicSpline, x: np.ndarray, shift: float, scale: float
        ) -> np.ndarray:
            """Transform the template spline according to fit parameters.

            Define a transformation to the curve that shifts it in z,
            stretches it in z, and scales it in size.
            """
            z_transformed = shift + x
            return scale * template_spline(z_transformed)

        def objective(params: np.ndarray) -> float:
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
        with JPEGSharpnessMonitor(self._stage, self._cam) as sharpness_monitor:
            sharpness_data = self._autofocus.z_move_and_measure_sharpness(
                sharpness_monitor, dz=[dz]
            )

        # Process the sharpness data and work out an estimate for the peak location
        forward_positions, forward_sizes = self.process_sharpness_sweep_data(
            sharpness_data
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
