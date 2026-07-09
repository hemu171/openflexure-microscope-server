import enum
import logging
import time
import math
from dataclasses import dataclass
from types import TracebackType
from typing import Literal, Mapping, Optional, Self, Sequence
from threading import Thread

import numpy as np
from pydantic import BaseModel, Field, computed_field, field_validator, model_validator

import labthings_fastapi as lt
from labthings_fastapi.types.numpy import NDArray

from .camera import BaseCamera, CaptureParams
from .stage import BacklashCompensation, BaseStage

from openflexure_microscope_server.things.autofocus import (
    AutofocusThing,
    SmartStackParams,
    CaptureInfo as StackCaptureInfo,
    SharpnessMethod,
    AutofocusParams,
    CaptureParams,
    NotAPeakError,
    NoFocusFoundError,
    NotStreamingError,
)
from openflexure_microscope_server.things.camera.picamera_with_synced_led import (
    SyncedPiCameraV2,
)


LOGGER = logging.getLogger(__name__)
MIN_TEST_IMAGE_COUNT = 3
MAX_TEST_IMAGE_COUNT = 9
EXTRA_STACK_CAPTURES = 15


class ContinuousAutofocus(AutofocusThing):
    _class_settings = {"validate_properties_on_set": True}
    _cam: BaseCamera = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._moving_flag: bool = False
        self._start_z_pos: int
        self._start_time: int

        
    @lt.action
    def run_smart_stack(
        self,
        stack_parameters: SmartStackParams,
        capture_parameters: CaptureParams,
        autofocus_parameters: AutofocusParams,
    ) -> tuple[bool, int]:
        """Run a smart stack.

        A smart stack captures images offset in z, testing whether the sharpest image
        is towards the centre of the stack.

        The sharpest image, and optionally images around the sharpest, will be saved
        to the images_dir with their coordinates in the filename.

        :param stack_parameters: A SmartStackParams object containing the required
            parameters to run a stack.

        :returns: A tuple containing:

            * A boolean, True if stack was successfully
            * The z position of the sharpest image
        """
        attempt = 0
        LOGGER.debug(f"In run_smart_stack()... Time: {time.time()}")
        while True:
            attempt += 1
            success, captures, sharpest_id = self.smart_z_stack(
                stack_parameters=stack_parameters,
                check_turning_points=stack_parameters.check_turning_points,
            )

            if success or attempt >= stack_parameters.max_attempts:
                break
            # New statement allows smart_z_stack to retry if some motor thread setup delay meant the event flag timed out and exited with no captures.
            if not captures:
                self.logger.warning("Stack attempt produced no captures; retrying from current position.")
                continue  # Skip reset_stack entirely, try again without a position to reset to


            # The z position of the first images in the previous attempt.
            initial_z_pos = captures[0].position["z"]
            # If a stack is not successful, move to the start and autofocus
            try:
                self.reset_stack(initial_z_pos, autofocus_parameters.dz)
            except NoFocusFoundError:
                break

        # Save stack_parameters.image_to_save images centred on the sharpest capture.
        # If the smart_stack failed the exact number of images saved may not be
        # stack_parameters.image_to_save
        if success or stack_parameters.save_on_failure:
            self.save_stack(
                sharpest_id=sharpest_id,
                captures=captures,
                stack_parameters=stack_parameters,
                capture_parameters=capture_parameters,
            )

        return success, _get_capture_by_id(captures, sharpest_id).position["z"]

    def smart_z_stack(
        self,
        stack_parameters: SmartStackParams,
        check_turning_points: bool,
    ) -> tuple[bool, list[StackCaptureInfo], int]:

        self.logger.info(f"In smart_z_stack {time.time()}")

        # Move down by the height of the z stack, plus an overshoot
        # Better to start too low and take too many images than too high and need to refocus
        self._stage.move_relative(
            z=-int(
                stack_parameters.steps_undershoot + stack_parameters.stack_z_range / 2
            ),
            backlash_compensation=BacklashCompensation.Z_ONLY,
        )

        # Always check for focus using the the last `min_images_to_test` in the
        # stack so check is fair
        ims_to_check = slice(-stack_parameters.min_images_to_test, None)
        captures: list[StackCaptureInfo] = []
        capture_id: int = -1

        self._start_pos = self._stage.position
        self.logger.info(f"---Stack 0--- Starting Position: {self._start_pos}")
        z_steps = stack_parameters.stack_dz * stack_parameters.max_images_to_test

        # Initialise motor thread here
        motor_thread = lt.ThreadWithInvocationID(
            target=self._make_continuous_move, args=(z_steps, stack_parameters)
        )
        self.logger.info("---Stack 1--- Z stack starting")
        motor_thread.start()
        self.logger.info(f"---Stack 2--- Z move thread ({z_steps=}) started at {time.time()}")
        time.sleep(0.05) # Give time for move to start
        result = "not evaluated"
        while True:

            frame_began = self._cam.continuous_capture_new_frame.wait(timeout=1)  # Wait before moving test so that we break
            self.logger.info(f"---Stack (L1) 3--- Passed Event.wait() with {frame_began}")


            if not self._moving_flag and not self._cam.continuous_capture_new_frame.is_set():
                break

            if not frame_began:
                self.logger.warning("Timed out waiting on event.set() for frames")
                self._cam.continuous_capture_new_frame.clear()
                break
                
                # raise RuntimeError("continuous capture timed out :(")

            if not self._cam.continuous_capture_info: # If list empty [], clear the new_frame event flag, continue so new frames may be added
                self.logger.warning(
                    "Frame event set but capture_info empty "
                    f"(moving={self._moving_flag}, event={self._cam.continuous_capture_new_frame.is_set()})"
                )
                self._cam.continuous_capture_new_frame.clear()
                continue
            else:
                self.logger.info(f"---Stack (L2) 4--- Got a new frame with sharpness {self._cam.continuous_capture_info[-1].sharpness}, Time: {time.time()}")
                self._cam.continuous_capture_new_frame.clear()
                self.logger.info(f"---Stack (L3) 4.1--- Cleared continuous_capture_new_frame, Time: {time.time()}")



            # Create captures slice with lock
            with self._cam.capture_info_lock:
                self.logger.info(f"---Stack (L4) 4.2--- Got capture_info_lock to assign captures at Time: {time.time()}")
                captures = self._cam.continuous_capture_info[ims_to_check]

                # If the number of images is enough to test, test them
                if len(captures) >= stack_parameters.min_images_to_test:
                    self.logger.info(f"---Stack (L5) 4.3--- Checking stack results, Time: {time.time()}")
                    result, capture_id = self.check_stack_result(
                        captures, check_turning_points=check_turning_points
                    )
                    self.logger.info(f"---Stack (L6) 4.4--- Checked stack results, Time: {time.time()}")
                    if result in ("success", "restart"):
                        break
                # If reached here the result was "continue"
        self.logger.info(f"---Stack 5--- Z move loop exited at {time.time()} with result {result}")

        motor_thread.cancel()
        self.logger.info(f"---Stack 5.1--- Cancelled motor thread, Time: {time.time()}")
        motor_thread.join(timeout=4)
        self.logger.info(f"---Stack 5.2--- Joined motor thread, Time: {time.time()}")
        self._cam.disable_z_stack_active(final_position = self._stage.position)
        self._cam.continuous_capture_new_frame.clear() # Reset event for next z-stack

        self.logger.info(f"---Stack 6-- Joined motor thread at {time.time()}\nFINISHED - FOUND SHARPEST FRAME #########################################\n")
        return result=="success", captures, capture_id

    def _make_continuous_move(
        self, z_steps: int, stack_parameters: SmartStackParams
    ) -> None:

        self.logger.info(f"---Mot 1.0--- Entered motor_thread make_continuous_move callback Time: {time.time()}")

        with self._cam.capture_info_lock: 
            self.logger.info(f"Got capture lock at time: {time.time()}")
            self._cam.continuous_capture_info.clear() # Prevent check_result from using previous frames 
            self.logger.info(f"Continuous_capture_info cleared at time {time.time()}")

        self._start_time = time.time()
        self.logger.info(f"---Mot 1.1--- Starting z stack move at {self._start_time}")
        self._cam.enable_z_stack_active(
            self._start_time, self._start_pos, z_steps, stack_parameters # Passing necessary parameters to SyncedPiCameraV2 Class
        ) 
        self.logger.info(f"Enabled z-stack at time: {time.time()}")
        self.logger.info(f"---Mot 1.2--- Moving... Time: {time.time()}")

        self._moving_flag = True
        try:
            self._stage.move_relative(z=z_steps)
            self.logger.info(f"Finished move_relative at time: {time.time()}")

        except Exception as e:
            self.logger.exception(f"The move failed with an errror {e}")

        except lt.exceptions.InvocationCancelledError:
            self.logger.info("---Mot 1.2a-- Move was cancelled.")
            self.logger.info(f"---Mot 1.2b-- Z-stack disabled at time: {time.time()}.")

        finally:
            self.logger.info(f"---Mot 1.3--- Move completed in {(time.time() - self._start_time)}")
            self.logger.info(f"---Mot 1.4--- Final Position: {self._stage.position}")
            self._cam.disable_z_stack_active(final_position = self._stage.position)
            self._moving_flag = False

    def reset_stack(
        self,
        initial_z_pos: int,
        autofocus_dz: int,
    ) -> None:
        """Return to the initial z position and run a looping autofocus.

        :param initial_z_pos: The initial z positions of previous captures
        :param  autofocus_dz: the range in steps to autofocus

        ``stage`` and ``sharpness_monitor`` are Thing dependencies passed through
        from the calling action.
        """
        self.logger.info(f"In reset_stack()... Time: {time.time()}")
        self._stage.move_absolute(z=initial_z_pos)
        self.looping_autofocus(dz=autofocus_dz)
        

def _get_capture_by_id(captures: list[StackCaptureInfo], buffer_id: int) -> StackCaptureInfo:
    """Return the capture from a list of StackCaptureInfo objects with the matching id.

    :param captures: A list of capture objects
    :param buffer_id: The buffer id of the image to return

    :returns: the StackCaptureInfo object of the capture with matching id

    :raises ValueError: if buffer_id does not match the buffer_id of any captures
    """
    return captures[_get_capture_index_by_id(captures, buffer_id)]


def _get_capture_index_by_id(captures: list[StackCaptureInfo], buffer_id: int) -> int:
    """Return the index of the capture with the matching id.

    :param captures: A list of capture objects
    :param buffer_id: The buffer id of the image to return

    :returns: the list index of the capture with matching id

    :raises ValueError: if buffer_id does not match the buffer_id of any captures
    """
    ids = [capture.buffer_id for capture in captures]
    if buffer_id not in ids:
        raise ValueError(f"No capture has a buffer id of {buffer_id}")
    return ids.index(buffer_id)