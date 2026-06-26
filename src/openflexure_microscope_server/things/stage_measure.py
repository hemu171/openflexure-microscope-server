"""File contains all the functions used to measure the stage against the camera.

This includes:

* Calibrating the relationship between camera and stage coordinates.
* Finding the centre of motion
* Measuring the range of motion
"""

import json
import os
import re
import time
from copy import copy
from datetime import datetime
from threading import Lock
from typing import Any, Literal, Mapping, Optional, overload

import numpy as np

import labthings_fastapi as lt
from openflexure_stitching.correlation import displacement_between_images

# Things
from openflexure_microscope_server.things import OFMThing

from .autofocus import AutofocusThing
from .camera import BaseCamera
from .camera_stage_mapping import CameraStageMapper
from .stage import BaseStage

## Size of movement in percentage of field of view
SMALL_STEP = 20
MEDIUM_STEP = 50
BIG_STEP = 200

PARASITIC_MOTION_TOL = 0.1
DETECT_MOTION_TOL = 0.65

SETTLING_TIME = 0.1
CSM_RUN_REGEX = re.compile(r"^(x|y)_run_(\d+)$")


class CamStageTracker:
    """Class for tracking camera and stage movement together.

    The attributes storing data are:

    * ``stage_coords`` A list of the the stage coordinates at each measurement location
    * ``offsets`` A list of the displacement calculated after movement

    Note that different tests use this slightly differently to store the data required.
    """

    def __init__(self) -> None:
        """Define useful data tracked throughout test."""
        self.stage_coords: list[Mapping[str, int]] = []
        self.offsets: list[Mapping[str, float]] = []

    def record_stage_pos(self, current_pos: Mapping[str, int]) -> None:
        """Record the current stage position."""
        self.stage_coords.append(current_pos)

    def record_movement(
        self, current_pos: Mapping[str, int], offset: Mapping[str, float]
    ) -> None:
        """Record the current position and the measured offset of the last move."""
        self.stage_coords.append(current_pos)
        self.offsets.append(offset)

    def stage_and_camera_position(
        self, offsets_rel_to_prev: bool = False
    ) -> tuple[list[tuple[int, int, int]], list[tuple[float, float]]]:
        """Return stage positions and camera positions.

        For this there mut be exactly 1 more position (initial position) than offset.

        It also returns the camera positions as the (y, x) matrix, as opposed to the
        (x, y) coordinates that the offsets are stored in.

        :param offsets_rel_to_prev: Set to True if each offset is relative to the
            image used for the previous offset. Or False (default) is each offset is
            relative to the initial stage position.
        """
        if len(self.stage_coords) != len(self.offsets) + 1:
            raise RuntimeError(
                "Expecting the number of offsets to be one more than the number of "
                "recorded stage positions."
            )
        initial_pos = self.stage_coords[0]
        stage_positions = [(initial_pos["x"], initial_pos["y"], initial_pos["z"])]
        camera_positions = [(0.0, 0.0)]
        for stage_pos, offset in zip(self.stage_coords[1:], self.offsets, strict=True):
            stage_positions.append((stage_pos["x"], stage_pos["y"], stage_pos["z"]))
            if offsets_rel_to_prev:
                camera_positions.append(
                    (
                        camera_positions[-1][0] + offset["y"],
                        camera_positions[-1][1] + offset["x"],
                    )
                )
            else:
                camera_positions.append((offset["y"], offset["x"]))
        return stage_positions, camera_positions

    @property
    def final_position(self) -> Mapping[str, int]:
        """The last stage coordinate recorded."""
        return copy(self.stage_coords[-1])

    def fit_axis(self, axis: Literal["x", "y"]) -> np.poly1d:
        """Quadratic fit stage z against x or y and return poly1d of fit.

        Note that this considers only one of x and y, and ignores the other coordinate. If
        this function is used on moves where both x and y are changing, it will give misleading
        results.
        """
        lateral_positions = [i[axis] for i in self.stage_coords]
        z_positions = [i["z"] for i in self.stage_coords]
        fit_params = np.polyfit(lateral_positions, z_positions, 2)
        return np.poly1d(fit_params)

    def predict_z_displacement(
        self,
        axis: Literal["x", "y"],
        stage_movement: Mapping[str, int],
        stage_position: Mapping[str, int],
    ) -> int:
        """Predict the z-displacement needed for a given movement.

        :param axis: The axis which is being measured. This must be 'x' or 'y'.
        :param stage_movement: The movement to be performed in stage coordinates.
        :param stage_position: The current stage position in stage coordinates.
        :return: The predicted relative z displacement needed to stay in focus.
        """
        fit_func = self.fit_axis(axis)
        z_dest = fit_func(stage_position[axis] + stage_movement[axis])

        return int(z_dest - stage_position["z"])

    def find_turning_point(self, axis: Literal["x", "y"]) -> Mapping[str, int]:
        """Find the turing point from the recorded coordinates."""
        fit_func = self.fit_axis(axis)
        turning_loc = fit_func.deriv().roots[0]
        turning_z = fit_func(turning_loc)

        # As we only move in 1 direction, pull the other axis from the coords.
        other_axis = "x" if axis == "y" else "y"
        other_coord = self.stage_coords[-1][other_axis]
        return {axis: int(turning_loc), other_axis: other_coord, "z": int(turning_z)}


class ParasiticMotionError(lt.exceptions.InvocationError):
    """Custom exception raised when parasitic motion is detected.

    Parasitic motion is when motion in the direction not being measured
    is too high.
    """


class StageMeasurementThing(OFMThing):
    """A class used to measure the range of motion of the stage in X and Y."""

    _class_settings = {"validate_properties_on_set": True}

    _autofocus: AutofocusThing = lt.thing_slot()
    _cam: BaseCamera = lt.thing_slot()
    _csm: CameraStageMapper = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()

    calibrated_range: Optional[tuple[int, int]] = lt.setting(
        default=None, readonly=True
    )

    def __init__(self, thing_server_interface: lt.ThingServerInterface) -> None:
        """Initialise and create the lock."""
        super().__init__(thing_server_interface)
        self._lock = Lock()
        self._stream_resolution: Optional[tuple[int, int]] = None
        self.new_data_tracker()

    def new_data_tracker(self) -> None:
        """Replace the camera stage tracker with a new clean one."""
        self._cam_stage_data = CamStageTracker()

    @lt.action
    def map_camera_stage_displacement(self) -> None:
        """Calibrate the relationship between camera and stage coordinates."""
        cal_data: dict[str, Any] = {}
        starting_position = self._stage.position
        self._set_stream_resolution()

        # Strictly typed definitions to iterate over for MyPys sake.
        axes: tuple[Literal["x", "y"], ...] = ("y", "x")
        for axis in axes:
            stage_positions, cam_offsets = self._detect_motion_on_axis(axis=axis)
            index = 0 if axis == "x" else 1
            step_size = stage_positions[-1][index] - stage_positions[0][index]
            cal_data[f"{axis}_detection"] = {
                "stage_positions": stage_positions,
                "cam_offsets": cam_offsets,
            }

            for i in range(4):
                sign = 1 if i % 2 == 0 else -1
                stage_positions, cam_offsets = self._measure_axis_displacement(
                    axis=axis, step_size=sign * step_size, n_moves=10
                )
                cal_data[f"{axis}_run_{i}"] = {
                    "stage_positions": stage_positions,
                    "cam_offsets": cam_offsets,
                }

            self._stage.move_absolute(
                **starting_position, block_cancellation=True, backlash_compensation=None
            )
        csm_matrix, backlash = self._fit_all_csm_runs(cal_data)
        cal_data["csm_matrix"] = csm_matrix.tolist()
        cal_data["backlash"] = backlash

        timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M")
        datafile_path = os.path.join(self.data_dir, f"csm_data_{timestamp}.json")
        with open(datafile_path, "w", encoding="utf-8") as f:
            json.dump(cal_data, f, indent=4)

    def _detect_motion_on_axis(
        self, axis: Literal["x", "y"]
    ) -> tuple[list[tuple[int, int, int]], list[tuple[float, float]]]:
        """Move the stage in increasing steps until motion is detected.

        :return: Two lists, One of absolute x positions and camera .
        """
        self.new_data_tracker()
        self._cam_stage_data.record_stage_pos(self._stage.position)

        if self._stream_resolution is None:
            raise RuntimeError("Stream resolution must be set before detecting motion.")

        # Set the target motion in pixels to one 10th of the smallest camera axis
        target_movement_px = min(self._stream_resolution) / 10

        initial_image = self._cam.grab_as_array()

        for step_size in [2**i for i in range(15)]:
            ## Explicitly define steps as MyPy gets condused by the kwarg dict
            if axis == "x":
                x_step = step_size
                y_step = 0
            else:
                x_step = 0
                y_step = step_size
            self._stage.move_relative(x=x_step, y=y_step)
            time.sleep(SETTLING_TIME)
            offset = self._offset_from(initial_image)
            self._cam_stage_data.record_movement(self._stage.position, offset)
            largest = max([abs(i) for i in offset.values()])
            if largest > target_movement_px:
                break
        return self._cam_stage_data.stage_and_camera_position(offsets_rel_to_prev=False)

    def _measure_axis_displacement(
        self, axis: Literal["x", "y"], step_size: int, n_moves: int = 10
    ) -> tuple[list[tuple[int, int, int]], list[tuple[float, float]]]:
        """Measure camera vs stage displacement in 1 direction on one axis."""
        self.new_data_tracker()
        self._cam_stage_data.record_stage_pos(self._stage.position)

        previous_image = self._cam.grab_as_array()

        ## Explicitly define steps as MyPy gets condused by the kwarg dict
        if axis == "x":
            x_step = step_size
            y_step = 0
        else:
            x_step = 0
            y_step = step_size

        for _i in range(n_moves):
            self._stage.move_relative(x=x_step, y=y_step)
            time.sleep(SETTLING_TIME)
            new_image = self._cam.grab_as_array()
            offset = self._offset_from(before_img=previous_image, after_img=new_image)
            previous_image = new_image
            self._cam_stage_data.record_movement(self._stage.position, offset)
        return self._cam_stage_data.stage_and_camera_position(offsets_rel_to_prev=True)

    def _fit_all_csm_runs(self, csm_data: dict[str, Any]) -> tuple[np.ndarray, float]:
        """Fit all runs from the camera stage.

        :param csm_data: The dictionary created by ``map_camera_stage_displacement``

        :return: The camera stage mapping matrix and the magnitude of the backlash.
        """
        x_runs, y_runs = self._get_run_keys(csm_data)
        all_stage_displacements = []
        all_cam_displacements = []
        backlashes = []
        for run_keys in x_runs, y_runs:
            for i, key in enumerate(run_keys):
                stage = np.array(csm_data[key]["stage_positions"])
                cam = np.array(csm_data[key]["cam_offsets"])

                stage_index = 0 if key.startswith("x") else 1
                # Look at last position to get camera index
                cam_index = 0 if abs(cam[-1, 0]) > abs(cam[-1, 1]) else 1

                if i > 0:
                    backlash, points_to_remove = self._fit_backlash(
                        stage[:, stage_index], cam[:, cam_index]
                    )
                    backlashes.append(abs(backlash))
                else:
                    backlash = 0
                    points_to_remove = 0

                stage_displacements = stage[1:, :] - stage[:-1, :]
                cam_displacements = cam[1:, :] - cam[:-1, :]

                all_stage_displacements.append(stage_displacements[points_to_remove:])
                all_cam_displacements.append(cam_displacements[points_to_remove:])

        csm_matrix = self._fit_csm_matrix(
            all_stage_displacements, all_cam_displacements
        )
        return csm_matrix, float(np.mean(backlashes))

    def _get_run_keys(self, csm_data: dict[str, Any]) -> tuple[list[str], list[str]]:
        """Get the keys from the linear runs of the camera stage mapping dictionary.

        :param csm_data: The dictionary created by ``map_camera_stage_displacement``
        :return: List of x keys, list of y keys
        """
        y_runs = []
        x_runs = []
        for key in csm_data:
            match = CSM_RUN_REGEX.match(key)
            if not match:
                continue
            if match.group(1) == "x":
                x_runs.append(key)
            elif match.group(1) == "y":
                y_runs.append(key)
            else:
                self.logger.warning(f"CSM run found for unknown axis {match.group(1)}.")

        # Sort just in case dictionary order was altered
        return sorted(x_runs), sorted(y_runs)

    def _fit_backlash(
        self, stage_pos: np.ndarray, cam_pos: np.ndarray
    ) -> tuple[float, int]:
        """Fit the backlash in this run.

        Start with the full fit and remove the initial points until the standard error
        minimises. Then use the displacement between the first point and the
        extrapolated fit to calculate the backlash.

        :param stage_pos: A nx3 matrix of stage positions.
        :param stage_pos: A nx2 matrix of camera positions.

        :return: The estimated backlash, and the number of points to exclude due to
            backlash.
        """
        n_points = len(stage_pos)
        # Allow removing up to 1/2 of the points
        max_cut = n_points // 2

        # standard errors of each fit
        errs = []
        # backlashes for each fit
        backlashes = []
        for n_cut in range(max_cut + 1):
            stage_pos_cut = stage_pos[n_cut:]
            cam_pos_cut = cam_pos[n_cut:]
            m, c = np.polyfit(stage_pos_cut, cam_pos_cut, 1)
            residuals = cam_pos_cut - (stage_pos_cut * m + c)
            errs.append(np.std(residuals, ddof=2) / np.sqrt(len(stage_pos_cut)))
            # Use first element to calculate backlash from extrapolated line
            backlashes.append(stage_pos[0] - (cam_pos[0] - c) / m)
        # The backlash for the lowest standard error fit.
        backlash = backlashes[np.argmin(errs)]
        points_to_remove = int(np.ceil(abs(backlash / (stage_pos[1] - stage_pos[0]))))
        if points_to_remove > n_points / 2:
            raise RuntimeError(
                "Over half the points detected as backlash. This usually indicates a poor fit."
            )
        return backlash, points_to_remove

    def _fit_csm_matrix(
        self,
        all_stage_displacements: list[np.ndarray],
        all_cam_displacements: list[np.ndarray],
    ) -> np.ndarray:
        """Fit the camera stage mapping matrix from all the displacements recorded.

        :param all_stage_displacements: A list of nx3 matrixies with the camera
            displacements for each run.
        :param all_cam_displacements: A list of nx3 matrixies with the stage
            displacements for each run.

        :return: The camera stage mapping matrix.
        """
        # Create a matrix of the positions
        stage_mat = np.concatenate(all_stage_displacements)[:, :2]
        cam_mat = np.concatenate(all_cam_displacements)

        csm_matrix, _res, _rank, _s = np.linalg.lstsq(cam_mat, stage_mat)

        residuals = np.linalg.norm(np.dot(cam_mat, csm_matrix) - stage_mat)
        steps = np.linalg.norm(stage_mat, axis=1)
        fractional_error = residuals / len(steps) / np.mean(steps)
        if fractional_error > 0.05:
            raise RuntimeError(
                "The relative standard error fitting the camera stage matrix was"
                f"{fractional_error:.4f}. This is a poor fit and may indicate stage"
                "problems."
            )
        return csm_matrix

    @lt.action
    def perform_rom_test(self) -> Mapping[str, Any]:
        """Measures the range of motion of the stage across the x and y axes.

        The range of motion is measured by first taking 5 'medium' sized steps which
        gives enough positions to predict future z positions. Next, one 'big' step is
        taken followed by 3 'small' steps to test that the stage is still moving as
        expected and has not reached the edge. Once the edge has been found and to
        account for the possibility that the edge was reached during a "big" step, the
        stage is moved in a sequence of steps in the opposite direction until motion is
        detected. This is position is taken as the final position.

        Throughout the test, parasitic motion (motion in the axis not being measured)
        is tracked and an error is raised if it exceeds a minimum amount. Currently
        this is 10% of the expected motion is the measured axis.

        :return: Results dictionary separated into keys of each axis and direction.
        """
        got_lock = self._lock.acquire(blocking=False)
        if not got_lock:
            raise RuntimeError("Trying to run ROM test when a test is already running.")

        try:
            self.logger.info(
                "Using the stage to measure the Range of Motion. "
                "Please ensure you are using a sample that covers the whole range of "
                "motion. This should be approximately 12 x 12 mm."
            )
            start_time = time.time()

            self._set_stream_resolution()

            # The total range for the two axes under test
            step_range = []

            # Strictly typed definitions to iterate over for MyPys sake.
            axes: tuple[Literal["x"], Literal["y"]] = ("x", "y")
            directions: tuple[Literal[1], Literal[-1]] = (1, -1)

            stage_dic = {}
            cor_dic = {}

            for axis in axes:
                # The final position of the axis under test in the given direction
                axis_limits = []
                for axis_dir in directions:
                    # Create a new tracker at start of measurement.
                    self.new_data_tracker()
                    self._move_until_edge(axis=axis, direction=axis_dir)
                    # Append final position from tracker
                    axis_limits.append(self._cam_stage_data.final_position[axis])
                    axis_string = "positive" if axis_dir == 1 else "negative"
                    stage_dic[f"{axis}_{axis_string}"] = (
                        self._cam_stage_data.stage_coords
                    )
                    cor_dic[f"{axis}_{axis_string}"] = self._cam_stage_data.offsets
                # Calculate step range.
                step_range.append(abs(axis_limits[0] - axis_limits[1]))

            total_time = time.time() - start_time
            self.logger.info(
                f"Range of motion is {step_range[0]} x {step_range[1]} steps"
            )
            data = {
                "calibrated_range": [step_range[0], step_range[1]],
                "stage_coords": stage_dic,
                "correlations": cor_dic,
                "csm_matrix": self._csm.image_to_stage_displacement_matrix,
                "time": total_time,
            }

            timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M")
            datafile_path = os.path.join(self.data_dir, f"rom_data_{timestamp}.json")
            with open(datafile_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)

        finally:
            self._lock.release()
        return {
            "Time": total_time,
            "CSM Matrix": self._csm.image_to_stage_displacement_matrix,
            "Step Range": step_range,
        }

    @lt.action
    def perform_recentre(self) -> None:
        """Measures the curvature of the motion to centre x and y axes."""
        got_lock = self._lock.acquire(blocking=False)
        if not got_lock:
            raise RuntimeError("Trying to run recentre when a test is already running.")

        try:
            self.logger.info("Recentring the stage.")

            self._set_stream_resolution()

            # Strictly typed definitions to iterate over for MyPys sake.
            axes: tuple[Literal["x"], Literal["y"]] = ("x", "y")

            for axis in axes:
                self._recentre_axis(axis)

            centre = self._stage.position
            centre_str = f"({centre['x']}, {centre['y']})"
            self.logger.info(f"Centre is estimated at {centre_str}.")
            # Set the central position to (0,0,0)
            self._stage.set_zero_position()
            self.logger.info("Position reset to (0, 0, 0).")

        finally:
            self._lock.release()

    def _set_stream_resolution(self) -> None:
        """Set the self._stream_resolution attribute by reading camera."""
        stream_shape = self._cam.grab_as_array().shape
        # Swap axes as numpy is [y, x]
        self._stream_resolution = (stream_shape[1], stream_shape[0])

    def _move_until_edge(
        self, axis: Literal["x", "y"], direction: Literal[1, -1]
    ) -> None:
        """Move in one direction until movement per step decreases significantly.

        This should move until the edge of the stage. Once the edge is reached there
        will be some movement as there is no hard stop, but it will reduce
        significantly.

        :param axis: The axis which is being measured. This must be 'x' or 'y'.
        :param direction: The direction which is being measured. This must be 1 or -1.
        :return: Results dictionary containing stage positions,
           correlations and the final position.
        """
        # Start by performing an autofocus and recording starting position
        self._autofocus.looping_autofocus(dz=1000)
        starting_position = self._stage.position
        self._cam_stage_data.record_stage_pos(starting_position)

        try:
            dir_str = "positive" if direction == 1 else "negative"
            self.logger.info(f"Beginning the {axis}-axis in the {dir_str} direction")

            self.logger.info("Moving the stage in 5 medium sized steps.")
            self._moves_for_z_prediction(axis=axis, direction=direction)

            still_moving = True
            # Loop taking 1 big step followed by 3 small steps to check if the
            # stage is moving as expected or has reached end of range of motion.
            # Stop once end of range of motion is detected.
            while still_moving:
                self._big_z_corrected_movement(axis=axis, direction=direction)
                # Autofocus and record position
                self._autofocus.looping_autofocus(dz=800)
                self._cam_stage_data.record_stage_pos(self._stage.position)

                # Perform small moves to check stage is still moving.
                still_moving = self._stage_still_moves(axis=axis, direction=direction)

            # Stage may have crashed during a large move. Move stage back until motion
            # is detected
            self.logger.info("Moving stage back until motion is detected")
            self._move_back_until_motion_detected(axis=axis, direction=direction)

            # Replace final position.
            self._cam_stage_data.stage_coords[-1] = self._stage.position

        finally:
            self._stage.move_absolute(
                **starting_position, block_cancellation=True, backlash_compensation=None
            )

    def _recentre_axis(self, axis: Literal["x", "y"]) -> None:
        """Recentre a single axis.

        :param axis: The axis to recentre
        """
        self.logger.info(f"Finding centre in {axis}.")
        # A new tracker for this axis.
        self.new_data_tracker()
        # Direction is in image coords, initial assumption is that centre is at (0,0).
        direction = self._img_dir_from_stage_coords({"x": 0, "y": 0, "z": 0}, axis)

        i = 0
        while True:
            i += 1
            # Find z then make a number of moves (autofocussing and logging position)
            # 5 moves initially (2 subsequently).
            self._autofocus.looping_autofocus(dz=1000)
            self._cam_stage_data.record_stage_pos(self._stage.position)
            self._moves_for_z_prediction(
                axis=axis,
                direction=direction,
                n_moves=5 if i == 1 else 2,
            )

            centred, direction = self._recentre_decision(axis)
            if centred:
                break

            # If still going at iteration 9 exit
            if i > 9:
                raise RuntimeError(f"Couldn't find centre of {axis}-axis")

            # Make a big z-corrected move towards estimate of centre.
            self._big_z_corrected_movement(axis, direction)

    def _recentre_decision(
        self, axis: Literal["x", "y"]
    ) -> tuple[bool, Literal[1, -1]]:
        """Decide what to do next during recentreing.

        The algorithm here:

        * Estimate turning point location
        * Check if distance to point is further than a "BIG_STEP"
        * If smaller, move to estimated centre, and return that it is centred
        * If larger, return that it is not centred, and the direction to move in.

        :param axis: The axis to recentre
        :return: A tuple. The first value is True for "the stage is now centred" and
            False for "the stage is not centred". The second value is the direction to
            move in, this only has meaning if the first value is False.
        """
        estimate = self._cam_stage_data.find_turning_point(axis=axis)
        img_perc = self._distance_in_img_percentage(estimate, axis)

        # if the distance is less than 1 big step away then move to it and exit
        if abs(img_perc) < BIG_STEP:
            self.logger.info(f"Estimated centre of {axis}-axis is {estimate[axis]}")
            self._stage.move_absolute(
                **estimate, block_cancellation=False, backlash_compensation=None
            )
            # Note the second return, the direction, is meaningless here.
            return True, 1
        self.logger.info(
            f"Estimated centre {abs(img_perc):.0f}% of a field of view away. "
            "Moving towards centre."
        )
        # Else calculate the desired direction in image coordinates.
        direction = self._img_dir_from_stage_coords(estimate, axis)
        return False, direction

    def _img_percentage_to_img_coords(
        self, fov_perc: int, axis: Literal["x", "y"]
    ) -> float:
        """For a given image percentage and axis return the distance in img coords.

        :param fov_perc: The percentage of field of view the stage should move by.
        :param axis: The axis which is being measured. This must be 'x' or 'y'.
        :return: Distance in image coordinates (pixels)
        """
        if self._stream_resolution is None:
            raise RuntimeError(
                "Stream resolution must be set before generating movement in coords"
            )

        img_index = 0 if axis == "x" else 1
        return (fov_perc / 100) * self._stream_resolution[img_index]

    def _img_dir_from_stage_coords(
        self, target: Mapping[str, int], axis: Literal["x", "y"]
    ) -> Literal[1, -1]:
        """For a target location in stage coords, return the direction in image coordinates.

        :param target: The target poisiton in stage coordinates
        :param axis: The axis which is being measured. This must be 'x' or 'y'.
        :return: Direction to move in image coordinates.
        """
        target_im_coords = self._csm.convert_stage_to_image_coordinates(**target)
        current_loc = self._stage.position
        current_loc_im_coords = self._csm.convert_stage_to_image_coordinates(
            **current_loc
        )
        return -1 if target_im_coords[axis] < current_loc_im_coords[axis] else 1

    def _distance_in_img_percentage(
        self, target: Mapping[str, int], axis: Literal["x", "y"]
    ) -> float:
        """For a target location in stage coords return the distance in percentage of FOV.

        :param target: The target poisiton in stage coordinates
        :param axis: The axis which is being measured. This must be 'x' or 'y'.
        :return: Percentage of field of view the stage should move by.
        """
        if self._stream_resolution is None:
            raise RuntimeError(
                "Stream resolution must be set before converting coords to percentage"
            )

        current_loc = self._stage.position
        move_stage = {key: target[key] - current_loc[key] for key in target}
        move_img = self._csm.convert_stage_to_image_coordinates(**move_stage)

        img_index = 0 if axis == "x" else 1
        return (move_img[axis] / self._stream_resolution[img_index]) * 100

    def _movement_in_img_coords(
        self,
        fov_perc: int,
        axis: Literal["x", "y"],
        direction: Literal[1, -1],
    ) -> Mapping[str, float]:
        """Return the dictionary for a move in image coordinates.

        This dictionary can be passed directly to csm.move_in_image_coordinates

        :param fov_perc: The percentage of field of view the stage should move by.
        :param axis: The resolution of the stream from the camera.
        :param direction: The direction the stage moves.

        :return: The movement size in image coordinates
        """
        distance = self._img_percentage_to_img_coords(fov_perc=fov_perc, axis=axis)
        if axis == "x":
            return {"x": distance * direction, "y": 0}
        return {"x": 0, "y": distance * direction}

    def _moves_for_z_prediction(
        self, axis: Literal["x", "y"], direction: Literal[1, -1], n_moves: int = 5
    ) -> None:
        """Perform medium sized moves with autofocus for z feed-forward.

        z-feed forward allows prediction of the z-position as the stage moves. For the
        feed forward calculation to work an initial number of measurements must be
        taken.

        :param direction: The direction the stage moves.
        :param axis: The axis which is being measured. This must be 'x' or 'y'.
        :param n_moves: Number of moves to make. Default is 5 which is enough for an
            initial z estimate.
        """
        movement = self._movement_in_img_coords(
            fov_perc=MEDIUM_STEP, axis=axis, direction=direction
        )
        for _loop in range(n_moves):
            offset = self._move_and_measure(movement=movement)

            self._cam_stage_data.record_movement(self._stage.position, offset)
            if _parasitic_motion_detected(movement, offset):
                raise ParasiticMotionError(
                    "Parasitic motion detected during images to calculate z-curvature. "
                    "This may indicate you have started at the end of the range of "
                    "travel, or that camera stage mapping is poorly calibrated."
                )

    def _big_z_corrected_movement(
        self, axis: Literal["x", "y"], direction: Literal[1, -1]
    ) -> None:
        """Take one big move with feed-forward z-correction.

        The size is defined by the BIG_STEP constant.

        :param axis: The axis to move in.
        :param direction: The direction to move in.
        """
        movement = self._movement_in_img_coords(
            fov_perc=BIG_STEP, axis=axis, direction=direction
        )
        # Convert to stage coordinates
        stage_movement = self._csm.convert_image_to_stage_coordinates(**movement)

        z_disp = self._cam_stage_data.predict_z_displacement(
            axis=axis,
            stage_movement=stage_movement,
            stage_position=self._stage.position,
        )
        self._stage.move_relative(z=z_disp)
        self._csm.move_in_image_coordinates(**movement)

    def _stage_still_moves(
        self,
        axis: Literal["x", "y"],
        direction: Literal[1, -1],
    ) -> bool:
        """Carry out 3 small moves in a given direction and axis.

        An image is taken before and after each move to check the stage has moved as
        far as it should. If the offset (calculated by cross correlation) is less than
        expected, 3 attempts are made to refocus the image to ensure that image quality
        is not causing the offset to mistakenly be reported as a low value. If the
        calculated offset is still too low then this is taken as an indication that the
        edge has been found.

        :param axis: The axis which is being measured. This must be 'x' or 'y'.
        :param direction: The direction the stage moves.
        """
        movement = self._movement_in_img_coords(
            fov_perc=SMALL_STEP, axis=axis, direction=direction
        )
        abs_min_offset = abs(movement[axis] * DETECT_MOTION_TOL)

        for _loop in range(3):
            offset = self._move_and_measure(
                movement=movement,
                # Don't autofocus initially
                perform_autofocus=False,
                # But retry focus 3 times if detected motion is too small or parasitic
                max_autofocus_repeats=3,
                abs_min_offset=abs_min_offset,
            )
            parasitic_motion = _parasitic_motion_detected(movement, offset)
            self.logger.info(f"Offset measured as {int(offset[axis])}")
            self._cam_stage_data.record_movement(self._stage.position, offset)

            if abs(offset[axis]) < abs_min_offset or parasitic_motion:
                # If the offset is below the abs min offset, or significant
                # parasitic motion is detected then the edge has been found.
                self.logger.info("Edge has been found.")
                return False
        # If we reached here the stage is still moving fine
        return True

    def _move_back_until_motion_detected(
        self,
        axis: Literal["x", "y"],
        direction: Literal[1, -1],
    ) -> None:
        """Move the stage against the direction of test until motion is detected.

        In the case that the stage has reached the end of the motion, this method moves
        the motor in the opposite direction until reliable motion is detected.

        :param axis: The axis in which the stage is moving. This must be 'x' or 'y'.
        :param direction: The direction in which the stage was moving during the test,
            this method will move in the opposite direction.
        """
        movement = self._movement_in_img_coords(
            fov_perc=SMALL_STEP, axis=axis, direction=-direction
        )

        max_moves = int(1.5 * BIG_STEP / SMALL_STEP)
        # minimum number of pixels for motion to be detected as reliable
        motion_minimum = abs(movement[axis] * DETECT_MOTION_TOL)

        for i in range(max_moves):
            # Increment movement
            self.logger.info(f"Testing with step size {int(movement[axis])}")

            # Run an autofocus every 3 steps
            run_autofocus = i % 3 == 2
            offset = self._move_and_measure(
                movement=movement, perform_autofocus=run_autofocus
            )

            self.logger.info(f"Offset measured as {int(abs(offset[axis]))}")
            if abs(offset[axis]) > motion_minimum:
                self.logger.info("Motion detected.")
                return
        # If this point is reached then motion is never detected
        raise RuntimeError("Cannot detect motion again after reaching end of range.")

    def _move_and_measure(
        self,
        movement: Mapping[str, float],
        perform_autofocus: bool = True,
        max_autofocus_repeats: int = 0,
        abs_min_offset: float = 0.0,
    ) -> Mapping[str, float]:
        """Move the stage and measure the offset between the two positions.

        :param movement: A dictionary containing the distance to move in image coords.
        :param perform_autofocus: Set to False to disable autofocus after move.
            Default is  True
        :param max_autofocus_repeats: The number of times to repeat the focus if the
            detected (on-axis) offset is below ``abs_min_offset``. This will only work
            if ``abs_min_offset`` is also set
        :param abs_min_offset: The absolute minimum (on-axis) offset, under which the
            autofocus is repeated.
        :return: The calculated offset from cross correlation.
        """
        if max_autofocus_repeats > 0 and abs_min_offset <= 0:
            raise ValueError(
                "abs_min_offset must be positive if max_autofocus_repeats > 0."
            )

        # Take image before move
        before_img = self._cam.grab_as_array()
        # Move and autofocus if required
        self._csm.move_in_image_coordinates(**movement)
        if perform_autofocus:
            self._autofocus.looping_autofocus(dz=800)
        # Take image and calculate offset
        offset = self._offset_from(before_img)

        if max_autofocus_repeats > 0:
            axis = _axis_from_movement_dict(movement)
            af_repeats = 0
            parasitic_motion = _parasitic_motion_detected(movement, offset)
            while abs(offset[axis]) < abs_min_offset or parasitic_motion:
                af_repeats += 1
                self.logger.info(
                    f"Motion not detected. Refocusing to check. Attempt {af_repeats}/3."
                )
                self._autofocus.looping_autofocus(dz=800)
                # Re-take image and calculate offset
                offset = self._offset_from(before_img)
                parasitic_motion = _parasitic_motion_detected(movement, offset)
                if af_repeats >= max_autofocus_repeats:
                    # break if the maximum number of tries are exceeded.
                    break

        return offset

    def _offset_from(
        self, before_img: np.ndarray, after_img: Optional[np.ndarray] = None
    ) -> Mapping[str, float]:
        """Take an image and calculate the offset from an input image.

        :param before_img: The image the offset should be calculated with respect to.
        :param after_img: Use this image rather than taking an image.

        :return: The calculated offset as a dictionary in pixels
        """
        if after_img is None:
            is_sample, _bg_message = self._cam.image_is_sample()
            if not is_sample:
                raise RuntimeError(
                    "No sample detected. Sample must be densely featured and cover the "
                    "whole range of motion."
                )
            after_img = self._cam.grab_as_array()
        offset = displacement_between_images(
            image_0=before_img,
            image_1=after_img,
            sigma=10,
            fractional_threshold=0.1,
            pad=True,
        )
        return {"x": float(offset[1]), "y": float(offset[0])}


# The number of return arguments depends on if return_other is True or False
# let MyPy know with overloads typed to Literal[False] and Literal[True].
@overload
def _axis_from_movement_dict(
    movement: Mapping[str, float], return_other: Literal[False]
) -> str: ...
@overload
def _axis_from_movement_dict(
    movement: Mapping[str, float], return_other: Literal[True]
) -> tuple[str, str]: ...


# Overload the case where return_other is not specified, this is needed
# because MyPy doesn't see that return other's default is `False` and use
# the `Literal[False]` overload.
@overload
def _axis_from_movement_dict(movement: Mapping[str, float]) -> str: ...


# Finally The function.
def _axis_from_movement_dict(
    movement: Mapping[str, float], return_other: bool = False
) -> str | tuple[str, str]:
    """Return the axis that a given movement dictionary moves in.

    For example: ``_axis_from_movement_dict({"x": 10, "y":0})`` will return ``x``.

    :param movement: The movement dictionary.
    :param return_other: If True return a tuple with the first value being the movement
        axis and the second being the other axis. Default is False
    :return: The movement axis (and optionally the other axis) as strings.
    """
    # Not exclusive or, this errors if both axes are zero or neither axes are zero.
    if not ((movement["x"] == 0) ^ (movement["y"] == 0)):
        raise ValueError("Either x or y movement should be zero, but not both.")

    if return_other:
        return ("y", "x") if movement["x"] == 0 else ("x", "y")
    return "y" if movement["x"] == 0 else "x"


def _parasitic_motion_detected(
    movement: Mapping[str, float], offset: Mapping[str, float]
) -> bool:
    """Compare desired movement to measured offset, report if parasitic motion was detected.

    :param movement: The movement dictionary in image coordinates.
    :param offset: The offset calculated from correlation.
    :return: True if too much parasitic motion is detects. False if movement is as
        expected.
    """
    movement_axis, other_axis = _axis_from_movement_dict(movement, return_other=True)
    parasitic_motion = abs(offset[other_axis])
    max_parasitic_motion = abs(movement[movement_axis] * PARASITIC_MOTION_TOL)
    return parasitic_motion > max_parasitic_motion
