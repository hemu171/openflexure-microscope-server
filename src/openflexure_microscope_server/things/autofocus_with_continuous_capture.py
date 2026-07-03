import enum
import logging
import time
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
    CaptureInfo,
    SharpnessMethod,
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

    def smart_z_stack(
        self,
        stack_parameters: SmartStackParams,
        check_turning_points: bool,
    ) -> tuple[bool, list[CaptureInfo], int]:

        # Move down by the height of the z stack, plus an overshoot
        # Better to start too low and take too many images than too high and need to refocus
        self._stage.move_relative(
            z=-int(
                stack_parameters.steps_undershoot + stack_parameters.stack_z_range / 2
            ),
            backlash_compensation=BacklashCompensation.Z_ONLY,
        )

        captures: list[CaptureInfo] = []
        capture_id: int = -1
        # Always check for focus using the the last `min_images_to_test` in the
        # stack so check is fair
        ims_to_check = slice(-stack_parameters.min_images_to_test, None)

        self._start_pos = self._stage.position
        self.logger.info(f"---Stack 0--- Starting Position: {self._start_pos}")
        z_steps = stack_parameters.stack_dz * stack_parameters.max_images_to_test

        # START MOTOR MOVE AND THREAD HERE
        motor_thread = lt.ThreadWithInvocationID(
            target=self._make_continuous_move, args=(z_steps, stack_parameters)
        )
        self.time_refs = self.calc_time_reference(time.time())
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
                self.logger.warning("Ran out of frames to process!")
                result = "restart"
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
                self.logger.info(f"---Stack (L2) 4--- Got a new frame with sharpness {self._cam.continuous_capture_info[-1].sharpness}")
                self._cam.continuous_capture_new_frame.clear()


            # Append a new image to the stack
            captures = self._cam.continuous_capture_info[ims_to_check]

            # If the number of images is enough to test, test them
            if len(captures) >= stack_parameters.min_images_to_test:
                result, capture_id = self.check_stack_result(
                    captures, check_turning_points=check_turning_points
                )
                if result in ("success", "restart"):
                    break
            # If reached here the result was "continue"
        self.logger.info(f"---Stack 5--- Z move loop stopped at {time.time()} with result {result}")
        self._cam.disable_z_stack_active()

        motor_thread.cancel()
        motor_thread.join()
        self._cam.continuous_capture_new_frame.clear() # Reset event for next z-stack

        self.logger.info(f"---Stack 6-- Joined motor thread at {time.time()}\nFINISHED - FOUND SHARPEST FRAME #########################################\n")
        return result=="success", captures, capture_id

    def _make_continuous_move(
        self, z_steps: int, stack_parameters: SmartStackParams
    ) -> None:

        self.logger.info(f"---Mot 1.0--- Entered motor_thread make_continuous_move callback")


        with self._cam.capture_info_lock: 
            self._cam.continuous_capture_info.clear() # Prevent check_result from using previous frames 

        self._moving_flag = True
        self._start_time = time.time()
        
        self.logger.info(f"---Mot 1.1--- Starting z stack move at {self._start_time}")
        self._cam.enable_z_stack_active(
            self._start_time, self._start_pos, stack_parameters, self.time_refs
        ) # Passing necessary parameters to SyncedPiCameraV2 Class
        self.logger.info("---Mot 1.2--- Moving...")
        try:
            self._stage.move_relative(z=z_steps)

        except Exception as e:
            self.logger.exception(f"The move failed with an errror {e}")
        except lt.exceptions.InvocationCancelledError:
            self.logger.info("---Mot 1.2a-- Move was cancelled.")
        finally:
            self.logger.info(f"---Mot 1.3--- Move completed in {(time.time() - self._start_time)}")
            self.logger.info(f"---Mot 1.4--- Final Position: {self._stage.position}")
            self._cam.disable_z_stack_active()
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
        self.logger.info("Restarting stack")
        self._stage.move_absolute(z=initial_z_pos)
        self.looping_autofocus(dz=autofocus_dz)

    def calc_time_reference(self, start_time, move_duration = 1.2):
        FPS = 21
        return [start_time + (move_duration / FPS) * i for i in range(FPS)]


