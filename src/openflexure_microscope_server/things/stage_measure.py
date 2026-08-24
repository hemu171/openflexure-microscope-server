"""File contains functions used to measure the stage against the camera.

This includes:

* Finding the centre of motion
* Measuring the range of motion
* Testing for skipped motor steps
"""

import json
import os
import time
from copy import copy
from datetime import datetime
from threading import Lock
from typing import Any, Literal, Mapping, Optional, overload

import numpy as np
import cv2

import labthings_fastapi as lt
from camera_stage_mapping import fft_image_tracking

# Things
from openflexure_microscope_server.things import OFMThing

from .autofocus import AutofocusThing
from .camera import BaseCamera
from .camera_stage_mapping import CameraStageMapper, csm_stage_to_img
from .stage import BaseStage

## Size of movement in percentage of field of view
SMALL_STEP = 20
MEDIUM_STEP = 50
BIG_STEP = 200

PARASITIC_MOTION_TOL = 0.1
DETECT_MOTION_TOL = 0.65
# Fractional shortfall (measured vs. expected on-axis displacement) above which a
# single move in the step-skip test is flagged as having skipped steps.
STEP_SKIP_TOLERANCE = 0.1


class CamStageTracker:
    """Class for tracking camera and stage movement together.

    The attributes storing data are:

    * ``stage_coords`` A list of the the stage coordinates at each measurement location
    * ``displacements`` A list of the displacement calculated after each movement
    """

    def __init__(self) -> None:
        """Define useful data tracked throughout test."""
        self.stage_coords: list[Mapping[str, int]] = []
        self.offsets: list[Mapping[str, float]] = []

    def record_movement(
        self, current_pos: Mapping[str, int], offset: Mapping[str, float]
    ) -> None:
        """Record the current position and the measured offset of the last move."""
        self.stage_coords.append(current_pos)
        self.offsets.append(offset)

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
        self._cam_stage_data = CamStageTracker()

    @lt.action
    def perform_rom_test(self) -> Mapping[str, Any]:
        """Measures the range of motion of the stage across the x and y axes.

        The range of motion is measured by first taking 5 'medium' sized steps which
        gives enough positions to predict future z positions. Next, one 'big' step is
        taken followed by 3 'small' steps to test that the stage is still moving as
        expected and has not reached the edge. Once the edge has been found and to
        account for the possibility that the edge was reached during a "big" step, the
        stage is moved in a sequence of steps in the opposite direction until motion is
        detected. This position is taken as the final position.

        Throughout the test, parasitic motion (motion in the axis not being measured)
        is tracked and an error is raised if it exceeds a minimum amount. Currently
        this is 10% of the expected motion in the measured axis.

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
                    self._cam_stage_data = CamStageTracker()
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

    @lt.action
    def perform_step_skip_test(
        self,
        n_repeats: int = 20,
        step_size: int = 300,
        axis: Literal["x", "y", "both"] = "both",
        test_label: str = "",
    ) -> Mapping[str, Any]:
        """Repeatedly move the stage by a fixed step count and check for skipped steps.

        This is intended to check whether a change to the motor drive settings (e.g.
        increased current/torque) causes the stage to skip steps. It commands a
        deterministic sequence of small forward-and-back moves (see
        ``_step_test_sequence``), and after each move compares the *measured*
        displacement (from cross-correlation of camera images) against the
        displacement that would be *expected* if every commanded step had been
        achieved, using the CSM calibration. A move is flagged as having skipped
        steps if the measured on-axis displacement falls short of the expected one
        by more than ``STEP_SKIP_TOLERANCE``.

        As a second, independent check, an image is taken before the first move and
        after the last one. Because the sequence commands an equal number of forward
        and backward steps on each axis under test, the expected net displacement
        between these two images is zero; any measured drift here can't be explained
        away by per-move noise averaging out, and is a strong sign of accumulated
        skipped steps.

        Because the move sequence is deterministic, this test can be re-run after
        changing motor settings (e.g. current/torque) and the results compared
        directly, both per-move and via the net drift. Use ``test_label`` to tag
        each run (e.g. with the current/torque setting used) for later comparison.

        :param n_repeats: Number of forward+back cycles to run per axis under test.
        :param step_size: Size of each commanded move, in motor steps. Choose a
            value comparable to the step sizes used during normal scanning.
        :param axis: Which axis/axes to test. Must be 'x', 'y', or 'both'.
        :param test_label: Optional label (e.g. the torque/current setting under
            test) recorded in the output data, to help identify results later.
        :return: Summary dictionary with the number of moves flagged as having
            skipped steps, the net drift measured over the full sequence, and the
            path to the full results file.
        """
        got_lock = self._lock.acquire(blocking=False)
        if not got_lock:
            raise RuntimeError(
                "Trying to run step-skip test when a test is already running."
            )

        try:
            self.logger.info(
                f"Starting step-skip test: {n_repeats} repeats, step size "
                f"{step_size} steps, axis={axis}."
            )
            start_time = time.time()

            self._csm.assert_calibration()
            self._set_stream_resolution()
            self._autofocus.looping_autofocus(dz=1000)
            starting_position = self._stage.position

            sequence = _step_test_sequence(
                n_repeats=n_repeats, step_size=step_size, axis=axis
            )

            first_move = sequence[0]
            first_axis = _axis_from_movement_dict(first_move)
            first_direction = 1 if first_move[first_axis] > 0 else -1

            self._clear_backlash(
                axis=first_axis,
                direction=first_direction,
                step_size=step_size,
            )

            # An independent, cumulative check: an image taken before any moves is
            # compared to one taken after all of them, once the loop below is done.
            start_img = self._cam.grab_as_array()

            records: list[dict[str, Any]] = []
            n_skipped = 0

            try:
                for i, commanded in enumerate(sequence):
                    self.run_commanded_move(commanded)
                    record = self._move_and_check_for_skip(commanded)
                    records.append(record)
                    if record["skipped"]:
                        n_skipped += 1
                    if (i + 1) % 10 == 0:
                        self.logger.info(
                            f"Completed {i + 1}/{len(sequence)} moves, "
                            f"{n_skipped} skipped so far."
                        )
            finally:
                end_img = self._cam.grab_as_array()
                self.logger.info("Returning stage to starting position.")
                self._stage.move_absolute(
                    **starting_position,
                    block_cancellation=True,
                    backlash_compensation=None,
                )

            net_offset = fft_image_tracking.displacement_between_images(
                image_0=start_img,
                image_1=end_img,
                sigma=10,
                fractional_threshold=0.1,
                pad=True,
            )
            net_drift_px = {"x": net_offset[1], "y": net_offset[0]}

            total_time = time.time() - start_time
            self.logger.info(
                f"Step-skip test complete: {n_skipped}/{len(sequence)} moves "
                f"flagged, net drift after full sequence was "
                f"({net_drift_px['x']:.1f}, {net_drift_px['y']:.1f}) px."
            )

            data = {
                "test_label": test_label,
                "n_repeats": n_repeats,
                "step_size": step_size,
                "axis": axis,
                "step_skip_tolerance": STEP_SKIP_TOLERANCE,
                "n_moves": len(sequence),
                "n_skipped": n_skipped,
                "net_drift_px": net_drift_px,
                "records": records,
                "time": total_time,
            }

            timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M")
            datafile_path = os.path.join(
                self.data_dir, f"step_skip_data_{timestamp}.json"
            )
            with open(datafile_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, default=self.make_json_serializable,)

        finally:
            self._lock.release()

        return {
            "Moves": len(sequence),
            "Skipped": n_skipped,
            "Net Drift (px)": net_drift_px,
            "Data File": datafile_path,
        }

    def make_json_serializable(self, obj):
        if isinstance(obj, np.bool_):
            return bool(obj)
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")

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
        self._cam_stage_data.stage_coords.append(starting_position)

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
                self._cam_stage_data.stage_coords.append(self._stage.position)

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
        self._cam_stage_data = CamStageTracker()
        # Direction is in image coords, initial assumption is that centre is at (0,0).
        direction = self._img_dir_from_stage_coords({"x": 0, "y": 0, "z": 0}, axis)

        i = 0
        while True:
            i += 1
            # Find z then make a number of moves (autofocussing and logging position)
            # 5 moves initially (2 subsequently).
            self._autofocus.looping_autofocus(dz=1000)
            self._cam_stage_data.stage_coords.append(self._stage.position)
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
        """Move the stage against the direction of test unil motion is detected.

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

    def _offset_from(self, before_img: np.ndarray) -> Mapping[str, float]:
        """Take an image and calculate the offset from an input image.

        :param before_img: The image the offset should be calculated with respect to.
        :return: The calculated offset as a dictionary in pixels
        """
        is_sample, _bg_message = self._cam.image_is_sample()
        if not is_sample:
            raise RuntimeError(
                "No sample detected. Sample must be densely featured and cover the "
                "whole range of motion."
            )
        after_img = self._cam.grab_as_array()
        offset = fft_image_tracking.displacement_between_images(
            image_0=before_img,
            image_1=after_img,
            sigma=10,
            fractional_threshold=0.1,
            pad=True,
        )
        return {"x": offset[1], "y": offset[0]}

    def _clear_backlash(
        self,
        axis: Literal["x", "y"],
        direction: Literal[1, -1],
        step_size: int,
    ) -> None:
        """Move through backlash before starting an acceleration step-skip test.

        The stage is first moved in the test direction, then reversed far enough
        to take up backlash, and finally moved back to the starting position.
        The final move establishes the desired direction of approach so that the
        acceleration test starts with backlash already taken up.
        """
        move = {axis: step_size * direction, "y" if axis == "x" else "x": 0}
        reverse_move = {
            axis: -step_size * direction,
            "y" if axis == "x" else "x": 0,
        }

        self.logger.info(
            f"Clearing backlash on {axis}-axis before acceleration test."
        )

        # Move away from the starting position.
        self._stage.move_relative(
            x=move["x"],
            y=move["y"],
            block_cancellation=False,
            backlash_compensation=None,
        )

        # Reverse direction far enough to move through the backlash.
        self._stage.move_relative(
            x=reverse_move["x"],
            y=reverse_move["y"],
            block_cancellation=False,
            backlash_compensation=None,
        )

        # Return to the starting position, approaching it from the test direction.
        self._stage.move_relative(
            x=move["x"],
            y=move["y"],
            block_cancellation=False,
            backlash_compensation=None,
        )


    def _move_and_check_for_skip(
        self, commanded_move: Mapping[str, int]
    ) -> dict[str, Any]:
        """Move the stage by a commanded step count and check it moved as far as expected.

        Unlike ``_move_and_measure``, this commands a move directly in motor steps
        (rather than a fraction of the field of view), since it's the fidelity of the
        raw step response we want to test here.

        :param commanded_move: The relative move to command, in motor steps, with
            both "x" and "y" keys present (one of which should be zero).
        :return: A dictionary record of the move: the axis moved, the commanded step
            count, the resulting stage position, the expected and measured pixel
            offsets, the on-axis error fraction, and whether the move was flagged as
            having skipped steps.
        """
        axis = _axis_from_movement_dict(commanded_move)
        csm_matrix = self._csm.assert_calibration()

        before_img = self._cam.grab_as_array()
        self._stage.move_relative(
            x=commanded_move.get("x", 0),
            y=commanded_move.get("y", 0),
            block_cancellation=False,
            backlash_compensation=None,
        )
        measured_offset = self._offset_from(before_img)

        # FFT image displacement uses the opposite sign convention
        # to the stage->image calibration.
        measured_offset = {
            "x": -measured_offset["x"],
            "y": -measured_offset["y"],
        }

        expected_offset = csm_stage_to_img(
            csm_matrix, x=commanded_move.get("x", 0), y=commanded_move.get("y", 0)
        )

        expected_on_axis = expected_offset[axis]
        measured_on_axis = measured_offset[axis]
        expected_magnitude = abs(expected_on_axis)
        measured_magnitude = abs(measured_on_axis)

        relative_error = (
            1.0 - measured_magnitude / expected_magnitude
            if expected_magnitude != 0
            else 0.0
        )

        out_of_tolerance = abs(relative_error) > STEP_SKIP_TOLERANCE
        skipped = out_of_tolerance

        if skipped:
            self.logger.warning(
                f"Move outside tolerance on {axis}-axis: commanded "
                f"{commanded_move[axis]} steps, expected ~{expected_on_axis:.0f}px "
                f"of motion, measured {measured_on_axis:.0f}px "
                f"({relative_error * 100:+.0f}% error)."
            )
        else:
            self.logger.info(
                f"Move within tolerance on {axis}-axis: commanded "
                f"{commanded_move[axis]} steps, expected ~{expected_on_axis:.0f}px "
                f"of motion, measured {measured_on_axis:.0f}px "
                f"({relative_error * 100:+.0f}% error)."
            )

        return {
            "axis": axis,
            "commanded_steps": dict(commanded_move),
            "stage_position": self._stage.position,
            "expected_offset_px": expected_offset,
            "measured_offset_px": measured_offset,
            "error_fraction": relative_error,
            "skipped": skipped,
        }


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


def _acceleration_step_skip_test_sequence(
    n_repeats: int,
    long_step_size: int,
    short_step_size: int,
    n_reverse_moves: int,
    axis: Literal["x", "y"],
    direction: Literal[1, -1],
) -> list[Mapping[str, int]]:
    """Build the long-move/reversal sequence used by the acceleration test.

    Each repeat moves long_step_size steps in the test direction, then makes
    n_reverse_moves short moves in the opposite direction, followed by one
    short move in the original direction. The final move intentionally does
    not make the complete sequence net-zero; it is kept as a distinct move so
    its response can be analysed separately.
    """
    sequence: list[Mapping[str, int]] = []
    for _cycle in range(n_repeats):
        sequence.append(
            {axis: long_step_size * direction, "y" if axis == "x" else "x": 0}
        )
        for _move in range(n_reverse_moves):
            sequence.append(
                {axis: -short_step_size * direction, "y" if axis == "x" else "x": 0}
            )
        sequence.append(
            {axis: short_step_size * direction, "y" if axis == "x" else "x": 0}
        )
    return sequence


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
