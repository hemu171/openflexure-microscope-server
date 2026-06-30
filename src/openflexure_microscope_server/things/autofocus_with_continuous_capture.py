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
        # Always check for focus using the the last `min_images_to_test` in the
        # stack so check is fair
        ims_to_check = slice(-stack_parameters.min_images_to_test, None)

        self._start_pos = self._stage.position
        z_steps = stack_parameters.stack_dz * stack_parameters.max_images_to_test

        # START MOTOR MOVE AND THREAD HERE
        motor_thread = Thread(
            target=self._make_continuous_move, args=(z_steps, stack_parameters)
        )
        motor_thread.start()

        while True:
            frame_began = self._cam.continuous_capture_new_frame.wait(
                timeout=1
            )  # Process new frame once _on_frame_complete is finished adding it to _memory_buffer.
            if not frame_began:
                self.logger.warning("Ran out of frames to process!")
                break
            self._cam.continuous_capture_new_frame.clear()

            with self._cam.capture_info_lock:
                pending = (
                    len(captures) < len(self._cam.continuous_capture_info)
                    and len(self._cam.continuous_capture_info)
                    <= stack_parameters.max_images_to_test
                )

            if not self._moving_flag and not pending:
                # If motor stopped and processed captures are up-to-date, exit processing loop
                self.logger.info("No frames will arrive - stack must have failed.")
                break

            # Append a new image to the stack
            with self._cam.capture_info_lock:
                captures.append(self._cam.continuous_capture_info[-1])

            # If the number of images is enough to test, test them
            if len(captures) >= stack_parameters.min_images_to_test:
                result, capture_id = self.check_stack_result(
                    captures[ims_to_check], check_turning_points=check_turning_points
                )

                if result == "success":
                    self._cam.disable_z_stack_active()
                    motor_thread.join()
                    return True, captures, capture_id

                if result == "restart":
                    self._cam.disable_z_stack_active()
                    motor_thread.join()
                    return False, captures, capture_id
            # If reached here the result was "continue"
        self._cam.disable_z_stack_active()
        motor_thread.join()
        return False, captures, capture_id

    def _make_continuous_move(
        self, z_steps: int, stack_parameters: SmartStackParams
    ) -> None:
        self._moving_flag = True
        self._start_time = time.time_ns()
        self.logger.info(f"Starting z stack move at {self._start_time}")
        self._cam.enable_z_stack_active(
            self._start_time, self._start_pos, stack_parameters
        )
        self._stage.move_relative(z=z_steps)
        self.logger.info(f"Stopping move after {(time.time_ns() - self._start_time)/1000000000}")
        self._moving_flag = False
