"""OpenFlexure Microscope autofocus module

This module defines a Thing that is responsible for using the stage and
camera together to perform an autofocus routine.

See repository root for licensing information.
"""

from contextlib import contextmanager
import logging
import threading
import time
import warnings
#import queue
from typing import Annotated, Mapping, Optional, Sequence, Literal
from scipy.ndimage import gaussian_filter
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize
import multiprocessing as mp
import os
from dataclasses import dataclass
#import stage.sangaboard as SangaStage


from numpy.polynomial import polynomial as P

from fastapi import Depends

import scipy
import numpy as np
from pydantic import BaseModel

import labthings_fastapi as lt
from labthings_fastapi.types.numpy import NDArray

from .camera import RawCameraDependency as Camera
from .camera import CameraDependency as WrappedCamera
from .stage import StageDependency as Stage
from .stage import BaseStage


RawStage = lt.deps.raw_thing_dependency(BaseStage)
logging.getLogger().setLevel(logging.INFO)



class StackParams:
    """A class for holding for scan parameters

    All arguments are keyword only

    :param stack_dz: The number of motor steps between images
    :param images_to_save: The number of images to save to disk
    :param min_images_to_test: The minimum number of images in the stack before, the
    stack is evaluated for focus. As more images are captured evaluation of the focus
    is always evaluated with the same number of images. i.e. if min_images_to_test=9,
    then 9 images are captured, if the stack is not well focused, a 10th image is
    captured and images 2 to 10 are evaluated for focus
    :param autofocus_dz: The number of steps in a full autofocus (when required)
    :param images_dir: The directory to save images to disk
    :param save_resolution: The resolution to save the captures to disk with
    """

    def __init__(
        self,
        *,
        stack_dz: int,
        images_to_save: int,
        min_images_to_test: int,
        autofocus_dz: int,
        images_dir: str,
        save_resolution: tuple[int, int],
    ) -> None:
        if min_images_to_test < images_to_save:
            raise ValueError("Can't save more images than the minimum number tested")
        if min_images_to_test % 2 == 0 or min_images_to_test <= 0:
            raise ValueError(
                "Minimum number of images to test should be positive and odd"
            )
        if images_to_save % 2 == 0 or images_to_save <= 0:
            raise ValueError("Images to save must be positive and odd")

        self.stack_dz = stack_dz
        self.images_to_save = images_to_save
        self.min_images_to_test = min_images_to_test
        self.autofocus_dz = autofocus_dz
        self.images_dir = images_dir
        self.save_resolution = save_resolution

    # Using docstrings under variables as this is how pdoc would expect
    # attributed to be documented

    settling_time: float = 0.3
    """Time (in seconds) between moving and capturing an image"""

    backlash_correction: int = 250
    """
    Distance (in steps) to overshoot a move and then undo, to account for backlash
    """

    stack_height_limit: int = 15
    """
    How many images can be appended to the stack after the predicted peak to test
    for focus before assuming the focus was passed, and restarting the stack
    """

    img_undershoot: int = 5
    """
    How far below (in factors of stack_dz) the estimated optimal starting position to
    begin the stack. Better to start slightly too low and require many images, rather
    than too high and needing to autofocus and restart the stack
    """

    max_attempts: int = 3
    """Maximum number of times to attempt fast stack"""

    @property
    def stack_z_range(self) -> int:
        """The range of the z stack, in steps

        Note that this is the range of the minimum number of images captured,
        which is also the range of the images stored in memory that can be
        saved."""
        return self.stack_dz * (self.min_images_to_test - 1)

    @property
    def steps_undershoot(self) -> int:
        """
        The distance to deliberately undershoot the estimated optimal starting point
        """

        # Starting too low by "steps_undershoot" makes smart stacking faster.
        # Starting a stack too high requires it to move to the start,
        # autofocus and then re-stack. Starting slightly too low only
        # requires extra +z movements and captures.
        return self.stack_dz * self.img_undershoot

    @property
    def max_images_to_test(self) -> int:
        """The maximum number of images that will be captured and tested in a stack

        This is 15 images more then the minimum number that are captured.
        """
        return self.min_images_to_test + 15

    def slice_to_save(self, sharpest_index):
        """Return the slice of images to save given the index of the sharpest image"""
        images_each_side = (self.images_to_save - 1) // 2
        return slice(
            max(sharpest_index - images_each_side, 0),
            sharpest_index + images_each_side + 1,
        )


@dataclass
class CaptureInfo:
    """
    The information from a capture in a z_stack
    """

    buffer_id: int
    position: dict[str, int]
    sharpness: int

    @property
    def filename(self) -> str:
        """The filename for this image generated from the position"""
        return f"{self.position['x']}_{self.position['y']}_{self.position['z']}.jpeg"


def _get_capture_by_id(captures: list[CaptureInfo], buffer_id: int) -> CaptureInfo:
    """Return the capture from a list of CaptureInfo objects with the matching id.

    :param captures: A list of capture objects
    :param buffer_id: The buffer id of the image to return

    :returns: the CaptureInfo object of the capture with matching id

    :raises: ValueError if buffer_id does not match the buffer_id of any captures
    """
    return captures[_get_capture_index_by_id(captures, buffer_id)]


def _get_capture_index_by_id(captures: list[CaptureInfo], buffer_id: int) -> int:
    """Return the index of the capture with the matching id from a list of CaptureInfo
    objects

    :param captures: A list of capture objects
    :param buffer_id: The buffer id of the image to return

    :returns: the list index of the capture with matching id

    :raises: ValueError if buffer_id does not match the buffer_id of any captures
    """
    ids = [capture.buffer_id for capture in captures]
    if buffer_id not in ids:
        raise ValueError(f"No capture has a buffer id of {buffer_id}")
    return ids.index(buffer_id)


class SharpnessDataArrays(BaseModel):
    jpeg_times: NDArray
    jpeg_sizes: NDArray
    stage_times: NDArray
    stage_positions: list[dict[str, int]]
'''
Define sharpness monitors for each direction. This allows the microscope to check whether the motors have been plugged into the correct place
'''
class JPEGSharpnessMonitorX:
    def __init__(self, stage: Stage, camera: Camera, portal: lt.deps.BlockingPortal):
        self.camera = camera
        self.stage = stage
        self.portal = portal
        print(f"Created sharpness monitor with {stage}, {camera}, {portal}")
        self.stage_positions: list[Mapping[str, int]] = []
        self.stage_times: list[float] = []
        self.jpeg_times: list[float] = []
        self.jpeg_sizes: list[int] = []


    running = False

    async def monitor_sharpness(self):
        """Start monitoring the frame sizes"""
        self.running = True
        async for frame in self.camera.lores_mjpeg_stream.frame_async_generator():
            self.jpeg_times.append(time.time())
            self.jpeg_sizes.append(len(frame))

            if not self.running:
                break

    @contextmanager
    def run(self):
        """Context manager, during which we will monitor sharpness from the camera"""
        self.portal.start_task_soon(self.monitor_sharpness)
        try:
            yield
        finally:
            self.running = False

    def focus_rel(self, dx: int, **kwargs) -> tuple[int, int]:
        # Store the start time and position
        self.stage_times.append(time.time())
        self.stage_positions.append(self.stage.position)

        # Main move
        self.stage.move_relative(x=dx, **kwargs)

        # Store the end time and position
        self.stage_times.append(time.time())
        self.stage_positions.append(self.stage.position)

        # Index of the data for this movement
        data_index: int = len(self.stage_positions) - 2
        # Final x position after move
        final_x_position: int = self.stage_positions[-1]["x"]
        return data_index, final_x_position

    def move_data(
        self, istart: int, istop: Optional[int] = None
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Extract sharpness as a function of (interpolated) x"""
        if istop is None:
            istop = istart + 2
        jpeg_times: np.ndarray = np.array(self.jpeg_times)
        jpeg_sizes: np.ndarray = np.array(self.jpeg_sizes)
        stage_times: np.ndarray = np.array(self.stage_times)[istart:istop]
        stage_xs: np.ndarray = np.array(
            [p["x"] for p in self.stage_positions[istart:istop]]
        )
        try:
            start: int = int(np.argmax(jpeg_times > stage_times[0]))
            stop: int = int(np.argmax(jpeg_times > stage_times[1]))
        except ValueError as e:
            if np.sum(jpeg_times > stage_times[0]) == 0:
                errmsg = (
                    "No images were captured during the move of the stage. "
                    "Perhaps the camera is not streaming images?"
                )
                raise ValueError(errmsg) from e
            raise e
        if stop < 1:
            stop = len(jpeg_times)
            logging.debug("changing stop to %s", (stop))
        jpeg_times = jpeg_times[start:stop]
        jpeg_xs: np.ndarray = np.interp(jpeg_times, stage_times, stage_xs)
        return jpeg_times, jpeg_xs, jpeg_sizes[start:stop]

    def sharpest_x_on_move(self, index: int) -> int:
        """Return the z position of the sharpest image on a given move"""
        _, jz, js = self.move_data(index)
        if len(js) == 0:
            raise ValueError(
                "No images were captured during the move of the stage.  Perhaps the camera is not streaming images?"
            )
        return jz[np.argmax(js)]

    def data_dict(self) -> SharpnessDataArrays:
        """Return the gathered data as a single convenient dictionary"""
        data = {}
        for k in ["jpeg_times", "jpeg_sizes", "stage_times", "stage_positions"]:
            data[k] = getattr(self, k)
        return SharpnessDataArrays(**data)

class JPEGSharpnessMonitorY:
    def __init__(self, stage: Stage, camera: Camera, portal: lt.deps.BlockingPortal):
        self.camera = camera
        self.stage = stage
        self.portal = portal
        print(f"Created sharpness monitor with {stage}, {camera}, {portal}")
        self.stage_positions: list[Mapping[str, int]] = []
        self.stage_times: list[float] = []
        self.jpeg_times: list[float] = []
        self.jpeg_sizes: list[int] = []

    running = False

    async def monitor_sharpness(self):
        """Start monitoring the frame sizes"""
        self.running = True
        async for frame in self.camera.lores_mjpeg_stream.frame_async_generator():
            self.jpeg_times.append(time.time())
            self.jpeg_sizes.append(len(frame))
            if not self.running:
                break

    @contextmanager
    def run(self):
        """Context manager, during which we will monitor sharpness from the camera"""
        self.portal.start_task_soon(self.monitor_sharpness)
        try:
            yield
        finally:
            self.running = False

    def focus_rel(self, dy: int, **kwargs) -> tuple[int, int]:
        # Store the start time and position
        self.stage_times.append(time.time())
        self.stage_positions.append(self.stage.position)

        # Main move
        self.stage.move_relative(y=dy, **kwargs)

        # Store the end time and position
        self.stage_times.append(time.time())
        self.stage_positions.append(self.stage.position)

        # Index of the data for this movement
        data_index: int = len(self.stage_positions) - 2
        # Final y position after move
        final_y_position: int = self.stage_positions[-1]["y"]
        return data_index, final_y_position

    def move_data(
        self, istart: int, istop: Optional[int] = None
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Extract sharpness as a function of (interpolated) y"""
        if istop is None:
            istop = istart + 2
        jpeg_times: np.ndarray = np.array(self.jpeg_times)
        jpeg_sizes: np.ndarray = np.array(self.jpeg_sizes)
        stage_times: np.ndarray = np.array(self.stage_times)[istart:istop]
        stage_ys: np.ndarray = np.array(
            [p["y"] for p in self.stage_positions[istart:istop]]
        )
        try:
            start: int = int(np.argmax(jpeg_times > stage_times[0]))
            stop: int = int(np.argmax(jpeg_times > stage_times[1]))
        except ValueError as e:
            if np.sum(jpeg_times > stage_times[0]) == 0:
                errmsg = (
                    "No images were captured during the move of the stage. "
                    "Perhaps the camera is not streaming images?"
                )
                raise ValueError(errmsg) from e
            raise e
        if stop < 1:
            stop = len(jpeg_times)
            logging.debug("changing stop to %s", (stop))
        jpeg_times = jpeg_times[start:stop]
        jpeg_ys: np.ndarray = np.interp(jpeg_times, stage_times, stage_ys)
        return jpeg_times, jpeg_ys, jpeg_sizes[start:stop]

    def sharpest_y_on_move(self, index: int) -> int:
        """Return the z position of the sharpest image on a given move"""
        _, jz, js = self.move_data(index)
        if len(js) == 0:
            raise ValueError(
                "No images were captured during the move of the stage.  Perhaps the camera is not streaming images?"
            )
        return jz[np.argmax(js)]

    def data_dict(self) -> SharpnessDataArrays:
        """Return the gathered data as a single convenient dictionary"""
        data = {}
        for k in ["jpeg_times", "jpeg_sizes", "stage_times", "stage_positions"]:
            data[k] = getattr(self, k)
        return SharpnessDataArrays(**data)


class JPEGSharpnessMonitorZ:
    def __init__(self, stage: Stage, camera: Camera, portal: lt.deps.BlockingPortal):
        self.camera = camera
        self.stage = stage
        self.portal = portal
        print(f"Created sharpness monitor with {stage}, {camera}, {portal}")
        self.stage_positions: list[Mapping[str, int]] = []
        self.stage_times: list[float] = []
        self.jpeg_times: list[float] = []
        self.jpeg_sizes: list[int] = []
        self.new_frame_arrived = threading.Event()

    running = False

    async def monitor_sharpness(self):
        """Start monitoring the frame sizes"""
        self.running = True
        async for frame in self.camera.lores_mjpeg_stream.frame_async_generator():
            self.jpeg_times.append(time.time())
            self.jpeg_sizes.append(len(frame))
            self.new_frame_arrived.set()
            if not self.running:
                break

    @contextmanager
    def run(self):
        """Context manager, during which we will monitor sharpness from the camera"""
        self.portal.start_task_soon(self.monitor_sharpness)
        try:
            yield
        finally:
            self.running = False

    def focus_rel(self, dz: int, **kwargs) -> tuple[int, int]:
        # Store the start time and position
        self.stage_times.append(time.time())
        self.stage_positions.append(self.stage.position)

        # Main move
        self.stage.move_relative(z=dz, **kwargs)

        # Store the end time and position
        self.stage_times.append(time.time())
        self.stage_positions.append(self.stage.position)

        # Index of the data for this movement
        data_index: int = len(self.stage_positions) - 2
        # Final z position after move
        final_z_position: int = self.stage_positions[-1]["z"]
        return data_index, final_z_position

    def move_data(
        self, istart: int, istop: Optional[int] = None
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Extract sharpness as a function of (interpolated) z"""
        if istop is None:
            istop = istart + 2
        jpeg_times: np.ndarray = np.array(self.jpeg_times)
        jpeg_sizes: np.ndarray = np.array(self.jpeg_sizes)
        stage_times: np.ndarray = np.array(self.stage_times)[istart:istop]
        stage_zs: np.ndarray = np.array(
            [p["z"] for p in self.stage_positions[istart:istop]]
        )
        try:
            start: int = int(np.argmax(jpeg_times > stage_times[0]))
            stop: int = int(np.argmax(jpeg_times > stage_times[1]))
        except ValueError as e:
            if np.sum(jpeg_times > stage_times[0]) == 0:
                errmsg = (
                    "No images were captured during the move of the stage. "
                    "Perhaps the camera is not streaming images?"
                )
                raise ValueError(errmsg) from e
            raise e
        if stop < 1:
            stop = len(jpeg_times)
            logging.debug("changing stop to %s", (stop))
        jpeg_times = jpeg_times[start:stop]
        jpeg_zs: np.ndarray = np.interp(jpeg_times, stage_times, stage_zs)
        return jpeg_times, jpeg_zs, jpeg_sizes[start:stop]

    def sharpest_z_on_move(self, index: int) -> int:
        """Return the z position of the sharpest image on a given move"""
        _, jz, js = self.move_data(index)
        if len(js) == 0:
            raise ValueError(
                "No images were captured during the move of the stage.  Perhaps the camera is not streaming images?"
            )
        return jz[np.argmax(js)]

    def data_dict(self) -> SharpnessDataArrays:
        """Return the gathered data as a single convenient dictionary"""
        data = {}
        for k in ["jpeg_times", "jpeg_sizes", "stage_times", "stage_positions"]:
            data[k] = getattr(self, k)
        return SharpnessDataArrays(**data)




SharpnessMonitorDepX = Annotated[JPEGSharpnessMonitorX, Depends()]
SharpnessMonitorDepY = Annotated[JPEGSharpnessMonitorY, Depends()]
SharpnessMonitorDepZ = Annotated[JPEGSharpnessMonitorZ, Depends()]



class AutofocusThing(lt.Thing):
    """The Thing concerned with combinations of z axis movements and the camera.

    Actions here involve moving a stage in z, and using the camera to either
    capture images (generally, z-stacking) and measuring the sharpness of the
    field of view to assess focus (autofocus and testing the success of a z-stack)"""

    @lt.thing_action
    def fast_autofocus(
        self,
        sharpness_monitor: SharpnessMonitorDepZ,
        dz: int = 2000,
        start: str = "centre",
    ) -> SharpnessDataArrays:
        """Sweep the stage up and down, then move to the sharpest point

        This method will will move down by dz/2, sweep up by dz, and then evaluate
        the position where the image was sharpest. We'll then move back down, and
        finally up to the sharpest point.
        """
        with sharpness_monitor.run():
            # Move to (-dz / 2)
            if start == "centre":
                sharpness_monitor.focus_rel(-dz / 2)
            # Move to dz while monitoring sharpness
            # i: Sharpness monitor index for this move
            # z: Final z position after move
            i, z = sharpness_monitor.focus_rel(dz, block_cancellation=True)
            # Get the z position with highest sharpness from the previous move (index i)
            fz: int = sharpness_monitor.sharpest_z_on_move(i)
            # Move all the way to the start so it's consistent
            i, z = sharpness_monitor.focus_rel(-dz)
            # Move to the target position fz (relative move of (fz - z))
            sharpness_monitor.focus_rel(fz - z)
            # Return all focus data
            return sharpness_monitor.data_dict()

   
        


    @lt.thing_action
    def z_move_and_measure_sharpness(
        self,
        sharpness_monitor: SharpnessMonitorDepZ,
        dz: Sequence[int],
        wait: float = 0,
    ) -> SharpnessDataArrays:
        """Make a move (or a series of moves) and monitor sharpness

        This method will will make a series of relative moves in z, and
        return the sharpness (JPEG size) vs time, along with timestamps
        for the moves. This can be used to calibrate autofocus.

        Each move is relative to the last one, i.e. we will finish at
        `sum(dz)` relative to the starting position.

        If `wait` is specified, we will wait for that many seconds
        between moves.
        """
        with sharpness_monitor.run():
            for i, current_dz in enumerate(dz):
                if i > 0 and wait > 0:
                    time.sleep(wait)
                sharpness_monitor.focus_rel(current_dz)
            return sharpness_monitor.data_dict()

    @lt.thing_action
    def x_move_and_measure_sharpness(
        self,
        sharpness_monitorx: SharpnessMonitorDepX,
        dx: Sequence[int],
        wait: float = 0,
    ) -> SharpnessDataArrays:
        """Make a move (or a series of moves) and monitor sharpness

        This method will will make a series of relative moves in x, and
        return the sharpness (JPEG size) vs time, along with timestamps
        for the moves. This can be used to calibrate autofocus.

        Each move is relative to the last one, i.e. we will finish at
        `sum(dx)` relative to the starting position.

        If `wait` is specified, we will wait for that many seconds
        between moves.
        """
        with sharpness_monitorx.run():
            for i, current_dx in enumerate(dx):
                if i > 0 and wait > 0:
                    time.sleep(wait)
                sharpness_monitorx.focus_rel(current_dx)
            return sharpness_monitorx.data_dict()


    def process_sharpness_sweep_data(
        self,
        sharpness_data,
        sigma=2,
        sweep_type='continuous'
    ):
        """Process the data obtained from a sharpness sweep into forward and reverse sweeps, with the size data smoothed. 
        
        :param sharpness_data: The data obtained from the autofocus sharpness sweep.
        :param sigma: The standard deviation for Gaussian kernel used in smoothing the size data.
        :param sweep_type: The type of sweep, either 'continuous' or 'stepped'.


        :returns: numpy arrays containing
        - forward z positions
        - reverse z positions
        - smoothed forward sizes
        - smoothed reverse sizes
        """
        
        if isinstance(sharpness_data, BaseModel):
            sharpness_data = sharpness_data.model_dump()
        #Extract the data from the sharpness_data dictionary
        times = sharpness_data['jpeg_times']
        sizes = sharpness_data['jpeg_sizes']
        positions = sharpness_data['stage_positions']

        #If the sweep type is continuous, we need to interpolate the z positions
        #to match the times, otherwise we can use the positions directly
        z_positions = np.array([])
        if sweep_type == 'continuous':
            for el in positions:
                z_positions = np.append(z_positions, el['z'])
            z_positions_interpolated = np.interp(times, sharpness_data['stage_times'], z_positions)
            reverse_index = np.argmax(z_positions_interpolated)
        #We already have all of the z positions in the stepped sharpness_data, so we can use them directly    
        else:
            z_positions_interpolated = positions
            reverse_index = np.argmax(z_positions_interpolated)

        #Split the data into forward and reverse sweeps
        get_forward_data = lambda x: x[0:reverse_index]
        get_reverse_data = lambda x: x[reverse_index:]

        forward_sizes = get_forward_data(sizes)
        forward_z_positions = get_forward_data(z_positions_interpolated)
        reverse_sizes = get_reverse_data(sizes) 
        reverse_z_positions = get_reverse_data(z_positions_interpolated)

        #Smooth the size data using a Gaussian filter
        forward_sizes_smoothed = gaussian_filter(forward_sizes, sigma=sigma)
        reverse_sizes_smoothed = gaussian_filter(reverse_sizes, sigma=sigma)

        return forward_z_positions, reverse_z_positions, forward_sizes_smoothed, reverse_sizes_smoothed

    def check_if_at_peak(self, positions, stop_flag, stage, iterations, size_peaks, raw_stage):
        '''Continuously update the position of the stage and check it against the newly calculated size peak'''
        '''TODO If we are only using the data after 30 iterations, we dont need to perform a spline fit until
        we have done 30 iterations'''

        #Set this process to run on a separate core, hopefully improving performance
        pid = os.getpid()
        affinity = {2}
        os.sched_setaffinity(pid, affinity)

        logging.info("Thread started")
        with raw_stage.sangaboard() as sb:
            sb.move_rel(-10000, axis='z')
        time_started = time.time()
        while not stop_flag.is_set():
            if time.time() > time_started + 10:
                logging.info("Thread timed out")
                return
            positions.put(-sb.position[2])
            time.sleep(0.01)
            raw_stage.update_position()
            with raw_stage.sangaboard() as sb:
                if iterations.get() >=  38 and (-sb.position[2] >= size_peaks.get()):
                        stop_flag.set()
                else:
                    continue
        sb.query("stop")
        logging.info("Stop query sent!")
        logging.info(f"Final peak at: {size_peaks.get():.2f}")

    def perform_spline_refit(self, iterations, size_peaks, partial_sharpness_data, template_spline, peak_estimate, i):
        '''This function takes a template spline for an autofocus curve, and some new sharpness data,
        and updates queues with updated values for the number of iterations and the newly calculated
        focus peak'''
        #Process the sharpness data
        points_near_peak, dummy_reverse, size_near_peak, dummy_reverse2 = self.process_sharpness_sweep_data(partial_sharpness_data,sigma=2, sweep_type="stepped")
        #TODO Chop off the end element (magic, I do not know what is wrong with the end element)
        z_meas = points_near_peak[0:-1]
        z_meas = np.array(z_meas)
        size_meas = size_near_peak[0:-1]

        #Set parameter guesses and bounds for re-fit

        def transformed_curve(template_spline, x, shift, stretch, scale):
            '''Define a transformation to the curve that shifts it in z, 
            stretches it in z, and scales it in size'''
            z_transformed = shift + x*stretch
            return (scale * template_spline(z_transformed))


        def objective(params):
            '''Perform a least squares fit on the data to the spline template'''
            shift, stretch, scale = params
            if stretch <= 0:
                return np.inf
            size_pred = transformed_curve(template_spline, z_meas.astype(float), shift, stretch, scale)
            return np.sum((size_pred - size_meas)**2)    

        params0 = [0.0, 1.0, 1.0]
        bounds = [(-200, 200), (0.5, 2.0), (0.1, 2.0)]


        #Do a least squares fit and work out the new parameters for the new spline
        res = minimize(objective, params0, bounds=bounds)
        shift_fit, stretch_fit, scale_fit = res.x


        z_pred = np.arange(peak_estimate-1000,peak_estimate+1000,1, dtype=float)
        size_pred = transformed_curve(template_spline, z_pred, shift_fit, stretch_fit, scale_fit)

        splice_polynomial_points = lambda x, a, b: x[max(a-b,0):min(a+b+1,len(x))]     

        forward_peak_index = np.argmax(size_pred)

        forward_z_positions_spliced = splice_polynomial_points(z_pred, forward_peak_index, 9)
        forward_sizes_spliced = splice_polynomial_points(size_pred, forward_peak_index, 9)

        
        forward_polynomial = P.Polynomial.fit(forward_z_positions_spliced, forward_sizes_spliced, 2)            
        forward_peak = forward_polynomial.deriv().roots()

        size_peak = z_pred[forward_peak_index]

        time.sleep(0)

        i = i + 1
        iterations.put(i)

        size_peaks.put(size_peak)

        return i


        
    
    @lt.thing_action
    def spline_autofocus(
        self,
        stage: Stage,
        raw_stage: RawStage,
        sharpness_monitor: SharpnessMonitorDepZ,
        dz: int = 10000,
        start_point: int = -5000
    ) -> SharpnessDataArrays:

        logging.getLogger().setLevel(logging.INFO)
        
        partial_sharpness_data = {
            'jpeg_times': [],
            'jpeg_sizes': [],
            'stage_positions': [],
            'stage_times': []
        }

        #Move the stage to the predefined start point (this will likely be changed once this is better developed)
        stage.move_absolute(x=stage.position['x'],y=stage.position['y'],z=start_point)

        #Perform a sharpness sweep of distance dz
        with sharpness_monitor.run():
            sharpness_data = self.z_move_and_measure_sharpness(sharpness_monitor,dz=[dz])

        #Process the sharpness data and work out an estimate for the peak location
        forward_positions, reverse_positions, forward_sizes, reverse_sizes = self.process_sharpness_sweep_data(sharpness_data)
        peak_estimate = forward_positions[np.argmax(forward_sizes)]
        logging.info(f"Sweep completed, first estimate of peak: {peak_estimate:.2f}")

        #Find a template for the autofocus curve
        template_spline = CubicSpline(forward_positions, forward_sizes, extrapolate=True)

        #Move the stage back to the start point, and then move to around 2000 steps from where the peak should be
        #Extra move forward is to eliminate backlash
        stage.move_relative(x=0,y=0,z=-dz)
        stage.move_relative(x=0,y=0,z=peak_estimate-stage.position['z']-3200)
        stage.move_relative(x=0,y=0,z=200)

        positions = []
        sizes = []
        size_peak = peak_estimate

        #Create an event to stop the stage when it is at the focus position
        #and save the number of iterations and current size peak in a queue
        stop_flag = mp.Event()
        iterations = mp.Queue()
        size_peaks=mp.Queue()
        positionsQueue = mp.Queue()

        i=0
        iterations.put(i)
        #start a move of 10000 steps, move_rel is used here instead of move_relative so that the code can continue after
        #the command is sent


        #Start a thread to continuously check the stopping condition
        check_position_thread = mp.Process(target=self.check_if_at_peak, 
        args=(positionsQueue, stop_flag, stage, iterations, size_peaks, raw_stage))

        check_position_thread.start()

        #Run the sharpness monitor so we can monitor the sharpness of each individual frame
        with sharpness_monitor.run():

            #For debugging
            logging.getLogger().setLevel(logging.INFO)

            #"While the peak has not been located, for every new frame, append sharpness and position to existing data"
            #"and fit/extrapolate a spline to the data. Change the parameters so it can fit the current trajectory."

            temp_time_at_frame = 0

            frame_rates = np.array([])

            while not stop_flag.is_set():

                #Wait for a new frame event, and then clear it straight away    
                sharpness_monitor.new_frame_arrived.wait()
                sharpness_monitor.new_frame_arrived.clear()

                time_at_frame = time.time()

                #logging.info(f"Running at {np.abs(1/(time_at_frame-temp_time_at_frame)):.2f} fps")

                frame_rates = np.append(frame_rates, np.abs(1/(time_at_frame-temp_time_at_frame)))

                temp_time_at_frame = time_at_frame

                

                #Save the new positions and sizes

                positions.append(positionsQueue.get())
                logging.info(f"Stage position is: {positions[-1]}")
                sizes.append(sharpness_monitor.jpeg_sizes[-1])

                #Update dictionary with new values
                partial_sharpness_data.update({'stage_positions': positions})
                partial_sharpness_data.update({'jpeg_sizes': sizes})

                #Fit the new data points to the old spline template
   
                i = self.perform_spline_refit(iterations, size_peaks, partial_sharpness_data, template_spline,peak_estimate, i)

                #Join the thread
        check_position_thread.join()
        logging.info("Thread ended")
        logging.info(f"iterations: {i}")
        frame_rates = frame_rates[2:]
        logging.info(f"Average frame rate: {np.mean(frame_rates):.2f} fps")

    @lt.thing_action
    def y_move_and_measure_sharpness(
        self,
        sharpness_monitory: SharpnessMonitorDepY,
        dy: Sequence[int],
        wait: float = 0,
    ) -> SharpnessDataArrays:
        """Make a move (or a series of moves) and monitor sharpness

        This method will will make a series of relative moves in y, and
        return the sharpness (JPEG size) vs time, along with timestamps
        for the moves. This can be used to calibrate autofocus.

        Each move is relative to the last one, i.e. we will finish at
        `sum(dx)` relative to the starting position.

        If `wait` is specified, we will wait for that many seconds
        between moves.
        """
        with sharpness_monitory.run():
            for i, current_dy in enumerate(dy):
                if i > 0 and wait > 0:
                    time.sleep(wait)
                sharpness_monitory.focus_rel(current_dy)
            return sharpness_monitory.data_dict()




    @lt.thing_action
    def looping_autofocus(
        self,
        stage: Stage,
        sharpness_monitor: SharpnessMonitorDepZ,
        dz=2000,
        start="centre",
    ):
        """Repeatedly autofocus the stage until it looks focused.

        This action will run the `fast_autofocus` action until it settles on a point
        in the middle 3/5 of its range. Such logic can be helpful if the microscope
        is close to focus, but not quite within `dz/2`. It will attempt to autofocus
        up to 10 times.
        """
        repeat = True
        attempts = 0
        backlash = 200

        with sharpness_monitor.run():
            while repeat and attempts < 10:
                if start == "centre":
                    stage.move_relative(x=0, y=0, z=-(backlash + dz / 2))
                    stage.move_relative(x=0, y=0, z=backlash)

                i, z = sharpness_monitor.focus_rel(dz, block_cancellation=True)
                _, heights, sizes = sharpness_monitor.move_data(i)

                peak_height = heights[np.argmax(sizes)]
                height_min = np.min(heights)
                height_max = np.max(heights)

                if (
                    peak_height - height_min < dz / 5
                    or height_max - peak_height < dz / 5
                ):
                    attempts += 1
                    start = "centre"
                    stage.move_absolute(z=peak_height - backlash)
                    stage.move_absolute(z=peak_height)
                else:
                    repeat = False
                    stage.move_relative(x=0, y=0, z=-(dz + backlash))
                    stage.move_absolute(z=peak_height)
            return heights.tolist(), sizes.tolist()

    stack_images_to_save = lt.ThingSetting(
        initial_value=1,
        model=int,
        description="""The number of images to save in a stack.

            Defaults to 1 unless you need to see either side of focus""",
    )

    stack_min_images_to_test = lt.ThingSetting(
        initial_value=9,
        model=int,
        description="""The minimum number of images to capture in a stack.

            This many images are captures and tested for focus, if the focus
            is not central enough more images may be captured. After new images
            are captured the number sets the number of images used for checking
            if focus is central.

            Defaults to 9 which balances reliability and speed
            """,
    )

    stack_dz = lt.ThingSetting(
        initial_value=50,
        model=int,
        description="""Space in steps between images in a z-stack
            Suggested is 50 for 60-100x
            100 for 40x
            200 for 20x""",
    )

    @lt.thing_action
    def run_smart_stack(
        self,
        cam: WrappedCamera,
        stage: Stage,
        sharpness_monitor: SharpnessMonitorDepZ,
        images_dir: str,
        autofocus_dz: int,
        save_resolution: tuple[int, int],
    ) -> tuple[bool, int]:
        """Run a smart stack, which captures images offset in z, testing
        whether the sharpest image is towards the centre of the stack.
        The sharpest image, and optionally images around the sharpest,
        will be saved using their coordinates to images_dir


        :param cam: Camera Dependency supplied by LabThings dependency injection
        :param stage: Stage Dependency supplied by LabThings dependency injection
        :param sharpness_monitor: Sharpness Monitor Dependency (for focus detection)
        supplied by LabThings dependency injection
        :param images_dir: the folder to save all images
        :param autofocus_dz: the range to autofocus over if a stack fails
        :param save_resolution: The resolution the images should be saved at, the
        images will be resampled if this doesn't match the camera's capture resolution

        :returns: A tuple containing:
        - A boolean, True if stack was successfully
        - The z position of the sharpest image
        """

        # Set the variables to prevent changes from the GUI or other windows
        stack_parameters = StackParams(
            stack_dz=self.stack_dz,
            images_to_save=self.stack_images_to_save,
            min_images_to_test=self.stack_min_images_to_test,
            autofocus_dz=autofocus_dz,
            images_dir=images_dir,
            save_resolution=save_resolution,
        )

        trys = 0
        # Loop until a stack is successful
        while trys < stack_parameters.max_attempts:
            success, captures, sharpest_id = self.z_stack(
                stack_parameters=stack_parameters,
                cam=cam,
                stage=stage,
            )

            if success:
                break

            # The z position of the first images in the previous attempt.
            initial_z_pos = captures[0].position["z"]
            # If a stack is not successful, move to the start and autofocus
            self.reset_stack(
                initial_z_pos,
                stack_parameters.autofocus_dz,
                stage,
                sharpness_monitor,
            )

        # Save stack_parameters.image_to_save images centred on the sharpest capture.
        # If the smart_stack failed the exact number of images saved may not be
        # stack_parameters.image_to_save
        self.save_stack(
            sharpest_id=sharpest_id,
            captures=captures,
            stack_parameters=stack_parameters,
            cam=cam,
        )

        # Return whether or not the smart stack was successful, and the z position of
        # the sharpest image, for path planning and tracking
        return success, _get_capture_by_id(captures, sharpest_id).position["z"]

    def reset_stack(
        self,
        initial_z_pos: list[int],
        autofocus_dz: int,
        stage: Stage,
        sharpness_monitor: SharpnessMonitorDepZ,
    ) -> None:
        """Return to the initial height of the current stack, and run
        a looping autofocus.

        Arguments:
        initial_z_pos: The initial z positions of previous captures
        autofocus_dz: the range in steps to autofocus
        variables stage and sharpness_monitor are Thing dependencies passed through from
        the calling action
        """
        stage.move_absolute(z=initial_z_pos)
        self.looping_autofocus(
            stage=stage,
            sharpness_monitor=sharpness_monitor,
            dz=autofocus_dz,
        )

    def save_stack(
        self,
        sharpest_id: int,
        captures: list[list],
        stack_parameters: StackParams,
        cam: WrappedCamera,
    ) -> int:
        """Save the required captures to disk. Will save the sharpest image,
        and any images either side of focus.

        Arguments:
        sharpest_id: the buffer id index of the sharpest image
        captures: a list of captures, including file name, image data and metadata
        stack_parameters: a StackParams object holding stack parameters
        variables logger and capture are Thing dependencies passed through from the
        calling action
        """

        sharpest_index = _get_capture_index_by_id(captures, sharpest_id)
        slice_to_save = stack_parameters.slice_to_save(sharpest_index)

        # Loop through the range, saving each capture to disk
        for capture in captures[slice_to_save]:
            cam.save_from_memory(
                jpeg_path=os.path.join(stack_parameters.images_dir, capture.filename),
                save_resolution=stack_parameters.save_resolution,
                buffer_id=capture.buffer_id,
            )
        cam.clear_buffers()
        return sharpest_index

    def z_stack(
        self,
        stack_parameters: StackParams,
        cam: WrappedCamera,
        stage: Stage,
    ) -> tuple[bool, list[CaptureInfo], Optional[int]]:
        """Capture a series of images offset by stack_parameters.stack_dz, and test whether
        the sharpest image is towards the centre of the stack.

        :param stack_parameters: a StackParams object holding stack parameters
        :param cam: Camera Dependency to be passed through from the calling action
        :param stage: Stage Dependency to be passed through from the calling action

        :returns: A tuple of
        - the stack result (True for successful stack, False for failed stack),
        - a list of CaptureInfo objects,
        - the buffer_id of the shapest image (or None if the stack failed)
        """
        # Move down by the height of the z stack, plus an overshoot
        # Better to start too low and take too many images than too high and need to refocus
        stage.move_relative(
            z=-(
                stack_parameters.steps_undershoot
                + stack_parameters.backlash_correction
                + stack_parameters.stack_z_range / 2
            )
        )
        stage.move_relative(z=stack_parameters.backlash_correction)

        captures = []
        # Always check for focus using the the last `min_images_to_test` in the
        # stack so check is fair
        ims_to_check = slice(-stack_parameters.min_images_to_test, None)

        # If the sharpest image isn't found within the maximum number of images
        # end the loop and return "restart"
        while len(captures) < stack_parameters.max_images_to_test:
            time.sleep(stack_parameters.settling_time)

            # Append a new image to the stack
            captures.append(
                self.capture_stack_image(
                    cam,
                    stage,
                    buffer_max=stack_parameters.min_images_to_test,
                )
            )

            # If the number of images is enough to test, test them
            if len(captures) >= stack_parameters.min_images_to_test:
                result, capture_id = self.check_stack_result(captures[ims_to_check])

                if result == "success":
                    return True, captures, capture_id

                if result == "restart":
                    return False, captures, None
                # If reached here the result was "continue"
            stage.move_relative(z=stack_parameters.stack_dz)
        return False, captures, None

    def capture_stack_image(
        self,
        cam: WrappedCamera,
        stage: Stage,
        buffer_max: int,
    ) -> CaptureInfo:
        """Capture another image and return the capture information.

        The capture is stored by the camera Thing, and can be saved by ID.

        :param cam: Camera Dependency to be passed through from the calling action
        :param stage: Stage Dependency to be passed through from the calling action
        :buffer_max: The maximum number of images to tell the camera to keep in memory
        for saving once the stack is complete

        :return: A CaptureInfo object containing the capture information including its
        camera buffer_id needed for saving.
        """
        stage_location = stage.position
        buffer_id = cam.capture_to_memory(buffer_max=buffer_max)
        return CaptureInfo(
            buffer_id=buffer_id,
            position=stage_location,
            sharpness=cam.grab_jpeg_size(stream_name="lores"),
        )

    def check_stack_result(
        self, captures: list[CaptureInfo]
    ) -> tuple[Literal["success", "continue", "restart"], int]:
        """Test a list of captures, to decide whether the sharpest image from a
        stack is centrally enough in the stack

        :param captures: a list of the capture objects to for testing if the
        sharpeness has converged in the centre

        :return: A tuple with two values:
        - result - which is one of three literal values:
          'success' if the sharpest image is towards the centre
          'continue' if the sharpest image is in the final two images of the list
          'restart' if the sharpest image is in the first two images of the list
        - capture_id - the buffer id of the sharpest image
        """
        sharpest_index = np.argmax([capture.sharpness for capture in captures])
        # The buffer id of the sharpest image
        capture_id = captures[sharpest_index].buffer_id
        sharpness_length = len(captures)

        # If only testing one image, then by definition the sharpest is central
        if sharpness_length == 1:
            return "success", capture_id
        # If testing three images, test if the centre is the sharpest
        if sharpness_length == 3:
            if sharpest_index == 1:
                return "success", capture_id
            if sharpest_index == 0:
                return "restart", capture_id
            return "continue", capture_id

        # For larger stacks, test if the best image is not within two of the edge of the stack
        # ie for a stack of 7 images, best image must be between 3rd and and 5th
        exclusion_range = 2

        if sharpest_index < exclusion_range:
            return "restart", capture_id
        if sharpest_index >= sharpness_length - exclusion_range:
            return "continue", capture_id
        return "success", capture_id
