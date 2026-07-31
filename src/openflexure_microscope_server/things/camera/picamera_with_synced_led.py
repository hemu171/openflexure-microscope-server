from datetime import datetime
import threading
import time
import labthings_fastapi as lt
from typing import Mapping, Optional
import logging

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
from openflexure_microscope_server.things.camera import picamera_recalibrate_utils as recalibrate_utils

LOGGER = logging.getLogger(__name__)


class SyncedPiCameraV2(StreamingPiCamera2):
    _sangaboard: SangaboardThing = lt.thing_slot()

    _camera_board = "picamera_v2"
    _sensor_info = recalibrate_utils.IMX219_SENSOR_INFO

    def __init__(
        self,
        thing_server_interface: lt.ThingServerInterface,
    ):
        super().__init__(thing_server_interface)

        self._z_stack_active: bool = False # Not in a z-stack until autofocus tells us
        self._led_flash_duration_us: int = 300 # Autoset value to 300 microseconds for the flash duration. Free to change.

        # We expect to capture, at most, 25 frames in the 1.2 seconds for a motor move.
        # Memory is no longer an issue since we save downsampled resolution into memory buffer now. 
        # Set to 35 as some stacks exceed 27.
        self._continuous_capture_buffer_length: int = 35 

        # Objects used by Threads
        self.continuous_capture_info: list[StackCaptureInfo] = []
        self.capture_info_lock = threading.Lock()
        self.continuous_capture_new_frame = threading.Event()

        self._metadata: Optional[dict] = None
        self._metadata_im_to_stage_matrix: Optional[list] = None
        self._metadata_im_resolution: Optional[tuple] = None

    def __enter__(self):
        super().__enter__()

        # self._set_exposure_time(self._led_flash_duration_us)

    def __exit__(self, *args):
        pass

    @lt.setting
    def exposure_time(self) -> int:
        """The LED exposure time in microseconds."""
        return self._led_flash_duration_us

    @exposure_time.setter
    def _set_exposure_time(self, value: int) -> None:
        # Warning: hard-coding exposure time breaks camera calibration. Flat field correction will not work correctly.
        ### self._exposure_time = 999_999  # By default for LED syncing, exposure time of the Pi camera should be maximised.
        self._exposure_time = value
        if self.streaming:
            with (self._streaming_picamera() as cam):  
                cam.set_controls({"ExposureTime": self._exposure_time})

        # PROBLEM: Sangaboard Thing is not initialised before the Camera Thing. 
        # Need way to control the setup order of Things for this to work.
        ## with self._sangaboard._hardware_lock:
              # Effective exposure time setting. Duration that the LED is on for in microseconds. Always have zero delay.
        ##    self._sangaboard._sangaboard.query(f"set_flash_duration {value}") 
        self._led_flash_duration_us = value

    def _on_frame_complete(self, request: Request) -> None:
        """
        Callback function is executed every time the camera captures a new frame. Selectively
        exits the callback early if we are not currently doing a z-stack, since function is called 
        whenever camera is on.
        """

        # First get time that the frame finished.
        # z-estimate might be off by a few steps because of time between the LED flash and the callback function being called. 
        # Offsetting frame_time backwards by a few micro/milli secs could improve z-estimate accuracy?
        frame_time = time.time()
        current_time = datetime.now()
        super()._on_frame_complete(request)

        # Prevent program below here from running if z-stack not happening 
        if not self._z_stack_active:
            return
        
        # Calculate z-position when frame was captured
        estimated_position = self.get_estimated_position(frame_time, self._start_time, self.z_steps)
        
        # Grab the image from the "main" stream before JPEG processing
        image = request.make_image("main")

        with self.capture_info_lock:
            # Re-check under the lock: disable_z_stack_active may have run while this
            # frame was being decoded from the request. Dropping it here keeps the memory buffer and the
            # capture list consistent with the stack that has just been evaluated.
            if not self._z_stack_active:
                return

            # Must provide current position and frame_time in datetime format to metadata. Other metadata is missing but isn't affecting scans.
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
                mode="continuous_stack",  # Saved images are downsampled to 2x2 boxes, so add downsampled images to memory buffer to save memory
                buffer_max=self._continuous_capture_buffer_length 
            )
            self.continuous_capture_info.append(
                StackCaptureInfo(
                    buffer_id=buffer_id,
                    position=estimated_position,
                    sharpness=self.focus_fom,
                )
            )

            if len(self.continuous_capture_info) > self._continuous_capture_buffer_length:
                # The oldest image has been cleared from buffer by now, so we need to clear its StackCaptureInfo
                self.continuous_capture_info.pop(0)
                self.logger.debug(f"Warning: continuous_capture_info list length exceeded max buffer length: {self._continuous_capture_buffer_length}")

        # Set event flag to tell the autofocus while loop that a new frame is available 
        self.continuous_capture_new_frame.set() 


    def get_estimated_position(self, 
        t: float, 
        t0: float, 
        z_steps:int
        ) -> Mapping[str, int]:
        """
        Use the elapsed time since starting the move and motor
        speed to estimate the z-position of this current frame.
        Params:
            t: Time that the current frame was captured
            t0: Time when we started the motor move
            z_steps: Number of steps passed to the motor for the relative move
        """
        elapsed: float = t - t0
        
        # Warning! Assumption: Time for motor move, and hence capturing frames, is not longer than the duration (1.2s) it takes for the motor to move z_steps
        # Does not account for any delay 
        duration: float = (self.z_steps / self.stack_params.motor_speed)

        frac: float = elapsed / duration

        # Fraction of z-stack completed should be bounded [0, 1]
        frac = max(0, min(1.0, frac))  

        estimated_z: float = self._start_pos["z"] + frac * self.z_steps

        # Cast estimated_z to integer to prevent regex error in image file naming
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
        with self.capture_info_lock:
            self._start_time = start_time
            self._start_pos = start_pos
            self.z_steps = z_steps
            self.stack_params = stack_params
            # Collect initial metadata to avoid calling collect_ofm_metadata 21 times a second - too slow; causes event.wait() to timeout.
            self._metadata = self._collect_ofm_metadata()
            self._metadata_im_to_stage_matrix = self._metadata["things_states"]["camera_stage_mapping"]["image_to_stage_displacement_matrix"]
            self._metadata_im_resolution = self._metadata["things_states"]["camera_stage_mapping"]["image_resolution"]
            # Enable extra processing in frame callback
            self._z_stack_active = True


    def disable_z_stack_active(self, final_position=None) -> None:
        if final_position is not None:
            self._final_position = final_position # Final position not yet used, but available if needed in future
        with self.capture_info_lock:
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
            "continuous_stack": PiCamera2StreamingMode(
                description="Half-resolution main stream for continuous z-stacks.",
                main_resolution=(1640, 1232),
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
            "continuous_stack": PiCamera2CaptureMode(
                description="Half-resolution frames buffered during continuous z-stacks.",
                save_resolution=(1640, 1232),
                streaming_mode="continuous_stack",
                stream_name="main",
            ),
        }
