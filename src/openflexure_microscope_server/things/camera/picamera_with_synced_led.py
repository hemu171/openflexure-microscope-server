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
            self.i_counter = -1
            return
        
        self.i_counter += 1

        estimated_position = self.get_estimated_position(frame_time, self._start_time, self.z_steps, self.i_counter)
        

        image = request.make_image("main")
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

        with self.capture_info_lock:
            self.continuous_capture_info.append(
                StackCaptureInfo(
                    buffer_id=buffer_id,
                    position=estimated_position,
                    sharpness=self.focus_fom,
                )
            )
            if len(self.continuous_capture_info) > self._continuous_capture_buffer_length:
                self.continuous_capture_info.pop(0)

        self.continuous_capture_new_frame.set() # Set event


    def get_estimated_position(self, 
        t: float, 
        t0: float, 
        z_steps:int, 
        i_counter: int
        ) -> dict[str, float]:
        """
        Params:
            t: Time that the current frame was captured
            t0: Time when we started the motor move
            z_steps: Number of steps passed to the motor for the relative move
            i_counter: 
        """
        elapsed: float = t - t0
        
        duration: float = (self.z_steps / self.stack_params.motor_speed)

        frac: float = elapsed / duration

        # Fraction of z-stack completed should be bounded [0, 1]
        frac: float = max(0, min(1.0, frac))  

        estimated_z: float = self._start_pos["z"] + frac * self.z_steps

        return {"x": self._start_pos["x"], "y": self._start_pos["y"], "z": int(estimated_z)}


    def enable_z_stack_active(self, 
        start_time: float, 
        start_pos: Mapping[str, int], 
        z_steps: int, 
        stack_params: SmartStackParams
        ) -> None:
        """ 
        Pass in values from ContinuousAutofocus for estimating z-position and enable frame callback function
            to reach smart z-stack processing.
        Params:
            start_time: Time.time() immediately before scheduling move to sangaboard
            start_pos: stage position after having moved to current position but before flying z-stack
            z_steps: motor steps used to schedule z-move
            stack_params: SmartStackParams for this move. Used to get motor speed.
        """
        self._start_time = start_time
        self._start_pos = start_pos
        self.z_steps = z_steps
        self.stack_params = stack_params
        # Enable extra processing in frame callback
        self._z_stack_active = True


    def disable_z_stack_active(self, final_position) -> None:
        self._final_position = final_position # Final position not yet used, but available if needed in future
        self._z_stack_active = False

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
