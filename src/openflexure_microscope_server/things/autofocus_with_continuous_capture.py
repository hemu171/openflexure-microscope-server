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
    _cam: SyncedPiCameraV2 = lt.thing_slot()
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
    ) -> tuple[bool, Optional[int]]:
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
        while True:
            attempt += 1
            success, captures, sharpest_id = self.smart_z_stack(
                stack_parameters=stack_parameters,
                check_turning_points=stack_parameters.check_turning_points,
            )

            if success:
                break

            if not captures:
                self.logger.warning("Stack attempt produced no captures; retrying from current position.")
                if attempt >= stack_parameters.max_attempts:
                    self.logger.error("MAx attempts reached with no captures - skipping this tile")
                    return False, None
                continue  # Skip reset_stack entirely, try again without a position to reset to

            if attempt >= stack_parameters.max_attempts:
                break
            # New statement allows smart_z_stack to retry if some motor thread setup delay meant the event flag timed out and exited with no captures.

            # The z position of the first images in the previous attempt.
            initial_z_pos = captures[0].position["z"]
            # If a stack is not successful, move to the start and autofocus
            try:
                self.logger.info(f"Resetting stack at time: {time.time()}")
                self.reset_stack(initial_z_pos, autofocus_parameters.dz)
            except NoFocusFoundError:
                break

        # Save stack_parameters.image_to_save images centred on the sharpest capture.
        # If the smart_stack failed the exact number of images saved may not be
        # stack_parameters.image_to_save
        if success or (stack_parameters.save_on_failure and sharpest_id >= 0):
            self.save_stack(
                sharpest_id=sharpest_id,
                captures=captures,
                stack_parameters=stack_parameters,
                capture_parameters=capture_parameters,
            )

        capture = _get_capture_by_id(captures, sharpest_id)
        if capture is None:
            self.logger.error("No valid capture found - tile failed")
            # Scan_workflows says focus height should be None if not focussed
            # Tile will be marked as background
            return False, None
        return success, capture.position["z"]

    def smart_z_stack(
        self,
        stack_parameters: SmartStackParams,
        check_turning_points: bool,
    ) -> tuple[bool, list[StackCaptureInfo], int]:

        # Change the mode to the downsampled stream to match the capture resolution. 
        # Reduces memory buffer size from 700MB to ~200MB
        self._cam.change_streaming_mode("continuous_stack")

        # Move down by the height of the z stack, plus an overshoot
        # Better to start too low and take too many images than too high and need to refocus
        self._stage.move_relative(
            z=-int(
                stack_parameters.steps_undershoot + stack_parameters.stack_z_range / 2
            ),
            backlash_compensation=BacklashCompensation.Z_ONLY,
        )

        # ASSIGNING FUNC VARIABLES

        # Always check for focus using the the last `min_images_to_test` in the
        # stack so check is fair
        ims_to_check = slice(-stack_parameters.min_images_to_test, None)

        # Points to slice of results to check
        captures: list[StackCaptureInfo] = []

        # Indicates there are no captures in list if capture_id is -1 in IndexError
        capture_id: int = -1

        # If we never checked stack results, this value will instead appear in the error message
        result = "not evaluated"

        # Pass starting position to frame callback to estimate z in camera class 
        self._start_pos = self._stage.position

        # Total steps for motor to move
        z_steps = stack_parameters.stack_dz * stack_parameters.max_images_to_test

        # Initialise motor thread
        motor_thread = lt.ThreadWithInvocationID(
            target=self._make_continuous_move, 
            args=(z_steps, stack_parameters)
        )

        # Starting motor move
        motor_thread.start()
        # Give time for move to start, otherwise throws error in loop.
        # Likely space to optimally decrease sleep time further.
        time.sleep(0.05) 

        # Cycle through loops during move, waiting on new frame each time
        while True:

            # Wait for new frame event to be set in frame callback
            frame_began = self._cam.continuous_capture_new_frame.wait(timeout=1.5) 

            # If move stopped and extra frame processing stopped, exit the loop - smart_z_stack has completed.
            if not self._moving_flag and not self._cam.continuous_capture_new_frame.is_set():
                self.logger.info(f"In not moving and no frame has been set. Breaking")
                break

            # If new frame never set, something took too long. Reset flag for next time and continue loop. 
            # Motor thread/sangaboard most likely to take too long
            if not frame_began:
                self.logger.warning("Timed out waiting on event.set() for frames")
                self._cam.continuous_capture_new_frame.clear()
                break
            
            else:
                self._cam.continuous_capture_new_frame.clear()

            # Using capture_info lock, assign a pointer to a slice of the StackCaptureInfo list and check the stack result
            with self._cam.capture_info_lock:
                captures = self._cam.continuous_capture_info[ims_to_check]

                # If the number of images is enough to test, test them
                if len(captures) >= stack_parameters.min_images_to_test:
                    result, capture_id = self.check_stack_result(
                        captures, 
                        check_turning_points=check_turning_points
                    )
                    if result in ("success", "restart"):
                        break
                    # If reached here the result was "continue"

        # Disable the z-stack frame processing before cancelling thread to prevent frames overwriting stack while thread joins.
        self._cam.disable_z_stack_active() 
        t_cancel = time.time()
        # Stop motor moving immediately once we break from loop as we have found sharpest result
        motor_thread.cancel()
        # Motor thread joins after 4 seconds by default to prevent hanging
        motor_thread.join(timeout=4) 
        self.logger.info("join returned after %.3fs", time.time() - t_cancel)

        # Stop the extra processing on every frame
        self._cam.disable_z_stack_active(final_position = self._stage.position) 

        self.logger.info("position read done at %.3fs", time.time() - t_cancel)
        # Defensively reset event flag for the next smart_z_stack
        self._cam.continuous_capture_new_frame.clear() 

        return result=="success", captures, capture_id

    def _make_continuous_move(
        self, 
        z_steps: int, 
        stack_parameters: SmartStackParams
    ) -> None:

        # Clear buffer to prevent images accumulating on failed stacks
        self._cam.clear_buffers()
        with self._cam.capture_info_lock: 
            # Clear StackCaptureInfo list so we don't use data from previous x-y position to check the sharpness result
            self._cam.continuous_capture_info.clear() 

        self._start_time = time.time()
        # Passing necessary parameters to SyncedPiCameraV2 Class and enable extra frame callback processing
        self._cam.enable_z_stack_active(
            self._start_time, 
            self._start_pos, 
            z_steps, 
            stack_parameters 
        ) 

        # Indicate to while loop that we are moving
        self._moving_flag = True
        try:
            self.logger.info(f"Moving at time: {time.time()}")
            self._stage.move_relative(z=z_steps)
            self.logger.info(f"Returned move_relative at time: {time.time()}")

        except lt.exceptions.InvocationCancelledError:
            self.logger.info(f"Motor thread cancelled. Time: {time.time()}")
            
        except Exception as e:
            self.logger.exception(f"The move failed with an error: {e}")
        
        finally:
            # Stop extra frame processing once move complete 
            self._cam.disable_z_stack_active(final_position = self._stage.position)
            # Exit while loop using moving flag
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
        self._stage.move_absolute(z=initial_z_pos)
        self.logger.info(f"Length of memory buffer storage after failed stack: {len(self._cam._memory_buffer._storage)}")
        self.logger.info(f"Entering looping_autofocus. Time: {time.time()}")
        self.looping_autofocus(dz=autofocus_dz)
        

def _get_capture_by_id(captures: list[StackCaptureInfo], buffer_id: int) -> Optional[StackCaptureInfo]:
    """Return the capture from a list of StackCaptureInfo objects with the matching id.

    :param captures: A list of capture objects
    :param buffer_id: The buffer id of the image to return

    :returns: the StackCaptureInfo object of the capture with matching id

    :raises ValueError: if buffer_id does not match the buffer_id of any captures
    """
    if not captures or buffer_id < 0:
        return None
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