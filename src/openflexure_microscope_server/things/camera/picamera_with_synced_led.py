from datetime import datetime
import threading
import time
import labthings_fastapi as lt
from typing import Mapping

from libcamera import Request
from openflexure_microscope_server.things.camera.picamera import (
    StreamingPiCamera2,
    PiCamera2StreamingMode,
    PiCamera2CaptureMode,
)
from openflexure_microscope_server.things.stage.sangaboard import SangaboardThing
from openflexure_microscope_server.things.autofocus import (
    SmartStackParams,
    CaptureInfo as StackCaptureInfo,
)
from . import picamera_recalibrate_utils as recalibrate_utils


class SyncedPiCameraV2(StreamingPiCamera2):
    _sangaboard: SangaboardThing = lt.thing_slot()

    _camera_board = "picamera_v2"
    _sensor_info = recalibrate_utils.IMX219_SENSOR_INFO

    def __init__(
        self,
        thing_server_interface: lt.ThingServerInterface,
    ):
        super().__init__(thing_server_interface)

        self._z_stack_active = False
        self._led_flash_duration_us = 300

        # Thread coordination
        self.continuous_capture_info: list[StackCaptureInfo] = []
        self.capture_info_lock = threading.Lock()
        self.continuous_capture_new_frame = threading.Event()

        self._continuous_capture_buffer_length = 30
        self.i_counter = -1


    def __enter__(self):
        super().__enter__()

        # Collect initial metadata to avoid calling collect_ofm_metadata 21 times a second - too slow; causes event to timeout after 1 sec.
        self._metadata = self._collect_ofm_metadata()
        self._metadata_im_to_stage_matrix = self._metadata["things_states"]["camera_stage_mapping"]["image_to_stage_displacement_matrix"]
        self._metadata_im_resolution = self._metadata["things_states"]["camera_stage_mapping"]["image_resolution"]

        # self._set_exposure_time(self._led_flash_duration_us)

    def __exit__(self, *args):
        pass

    @lt.setting
    def exposure_time(self) -> int:
        """The LED exposure time in microseconds."""
        return self._led_flash_duration_us

    @exposure_time.setter
    def _set_exposure_time(self, value: int) -> None:
        self._exposure_time = 999_999  # By default for LED syncing, exposure time of the Pi camer a should be maximised.
        if self.streaming:
            with (
                self._streaming_picamera() as cam
            ):  # Is _streaming_picamera still valid for this Synced subclass?
                cam.set_controls({"ExposureTime": self._exposure_time})

        # with self._sangaboard._hardware_lock:
        #    self._sangaboard._sangaboard.query(f"set_flash_duration {value}") # Duration that the LED is on for in microseconds. Always have zero delay.
        self._led_flash_duration_us = value

    def _on_frame_complete(self, request: Request) -> None:
        frame_time = time.time()
        current_time = datetime.now()
        super()._on_frame_complete(request)

        if not self._z_stack_active:
            #self.logger.info("SKIPPING FRAME CALLBACK: Z-STACK NOT ACTIVE")
            self.i_counter = -1
            return
        
        self.i_counter += 1
        self.logger.info(f"---Frame -1--- Frame {self.i_counter} Time: {frame_time}")

        estimated_position = self.get_estimated_position(frame_time, self._start_time, self.z_steps, self.i_counter)
        
        self.logger.info(f"---Frame 4--- Estimated Position: {estimated_position}")


        image = request.make_image("main")
        self.logger.info(f"---Frame 4.1--- Adding imahe to memory buffer, time: {time.time()}")
        buffer_id = self._memory_buffer.add_image(
            image=image,
            metadata={
                "things_states": {
                    "stage": {
                        "position": estimated_position, 
                    },
                "camera_stage_mapping": {
                    "image_to_stage_displacement_matrix": self._metadata_im_to_stage_matrix, 
                    "image_resolution": self._metadata_im_resolution
                    },
                },
                "capture_time": current_time.timestamp(),
                "timezone": current_time.astimezone().utcoffset(),
                "make": "OpenFlexure",
                "model": "OpenFlexure Microscope",
            },
            mode="standard",  # Not 100% sure if this is right, or if it matters
            buffer_max=self._continuous_capture_buffer_length 
        )
        self.logger.info(f"---Frame 4.2--- Added image to memory buffer, time: {time.time()}")

        self.logger.info(f"---Frame 5--- Added frame id {buffer_id} to buffer, Time: {time.time()}")
        with self.capture_info_lock:
            self.logger.info(f"---Frame 5.1--- Got capture_info_lock to append StackCaptureInfo Time: {time.time()}")
            self.continuous_capture_info.append(
                StackCaptureInfo(
                    buffer_id=buffer_id,
                    position=estimated_position,
                    sharpness=self.focus_fom,
                )
            )
            if len(self.continuous_capture_info) > self._continuous_capture_buffer_length:
                self.continuous_capture_info.pop(0)
        self.logger.info(f"---Frame 6--- Appended to continuous_capture_info. Length: {len(self.continuous_capture_info)}, Time: {time.time()}")

        self.continuous_capture_new_frame.set() # Set event
        self.logger.info(f"---Frame 7 -> Stack (L1) 3--- New Frame Event has been set\n")


    def get_estimated_position(self, t: float, t0: float, z_steps:int, i_counter: int) -> dict[str, float]:
        elapsed: float = t - t0
        
        duration: float = (self.z_steps / self.stack_params.motor_speed)

        frac: float = elapsed / duration

        self.logger.info(f"---Frame 1 (Est P)--- Fraction of z-range: {frac}")
        frac: float = max(0, min(1.0, frac))  # Fraction of z-stack completed should be bounded [0, 1]
        self.logger.info(f"---Frame 2 (Est P)--- Truncated frac value: {frac}")

        estimated_z: float = self._start_pos["z"] + frac * self.z_steps
        self.logger.info(f"---Frame 3 (Est P) -> Frame 4--- Estimated z: {estimated_z}")
        self.logger.info(f"self.stack_params.stack_z_range: {self.stack_params.stack_z_range}")

        return {"x": self._start_pos["x"], "y": self._start_pos["y"], "z": int(estimated_z)}


    def enable_z_stack_active(self, start_time, start_pos, z_steps, stack_params):
        self.logger.info(f"In enable_z_stack_active... Time: {time.time()}")
        self._start_time = start_time
        self._start_pos = start_pos
        self.z_steps = z_steps
        self.stack_params = stack_params
        self._z_stack_active = True
        self.logger.info(f"Exiting enable_z_stack_active... Time: {time.time()}")


    def disable_z_stack_active(self, final_position):
        self.logger.info(f"In disable_z_stack_active... Time: {time.time()}")
        self._final_position = final_position
        self._z_stack_active = False
        self.logger.info(f"Exiting disable_z_stack_active... Time: {time.time()}")

    @lt.property
    def streaming_modes(self) -> Mapping[str, PiCamera2StreamingMode]:
        """Modes the camera can stream in."""
        return {
            "default": PiCamera2StreamingMode(
                description=(
                    "The standard mode that balances capture resolution and stream "
                    "size."
                ),
                main_resolution=(820, 616),
                lores_resolution=(320, 240),
                sensor_mode_resolution=(3280, 2464),
                bit_depth=10,
                use_lores_as_preview=False,
            ),
            "full_resolution": PiCamera2StreamingMode(
                description=(
                    "Streaming the camera in 8MP full resolution. The preview stream "
                    "sent to the UI will be the low resolution (lores) stream. "
                    "This allows better image capture at expense of preview quality."
                ),
                main_resolution=(3280, 2464),
                lores_resolution=(320, 240),
                sensor_mode_resolution=(3280, 2464),
                bit_depth=10,
                use_lores_as_preview=True,
            ),
        }

    @lt.property
    def capture_modes(self) -> Mapping[str, PiCamera2CaptureMode]:
        """Modes the camera can use for capturing."""
        return {
            "standard": PiCamera2CaptureMode(
                description=(
                    "The standard mode, 2MP image created from downsampling an 8MP "
                    "capture."
                ),
                save_resolution=(1640, 1232),
                streaming_mode="full_resolution",
                stream_name="main",
            ),
            "full": PiCamera2CaptureMode(
                description="A full resolution 8MP capture.",
                streaming_mode="full_resolution",
                stream_name="main",
            ),
            "quick": PiCamera2CaptureMode(
                description="Capture without altering the stream settings.",
                streaming_mode=None,
                stream_name="main",
            ),
        }

    # @lt.action
    # def start_continuous_capture(self, buffer_count: int):
    #     self.logger.info(f"Printing memory buffer (?): {_memory_buffer}")

    # @lt.action
    # def stop_continuous_capture(self):
    #     ...
