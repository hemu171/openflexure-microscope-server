"""A timelapse thing written using the extension framework."""

import time

import labthings_fastapi as lt

from openflexure_microscope_server import ui

from .autofocus import AutofocusThing
from .camera import BaseCamera


class Timelapse(lt.Thing):
    """A thing for creating timelapses."""

    _class_settings = {"validate_properties_on_set": True}

    _cam: BaseCamera = lt.thing_slot()
    _autofocus: AutofocusThing = lt.thing_slot()

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="Timelapse", icon="timelapse"), readonly=True
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.UIElementList:
        """Return the UI specification for the tab in the webapp."""
        return ui.UIElementList(
            [
                ui.property_control_for(
                    self, "duration", label="Total Duration", input_style="DurationHMS"
                ),
                ui.property_control_for(
                    self, "dt", label="Time Between Captures (seconds)"
                ),
                ui.property_control_for(
                    self, "autofocus_enabled", label="Autofocus Before Each Capture"
                ),
                ui.property_control_for(
                    self, "autofocus_dz", label="Autofocus Range (steps)"
                ),
                ui.action_button_for(
                    self,
                    "capture_timelapse",
                    submit_label="Capture Timelapse",
                    can_terminate=True,
                    requires_confirmation=False,
                ),
            ],
        )

    dt: float = lt.setting(default=2.0, ge=0.1)
    """Time interval between captures in seconds."""

    duration: int = lt.setting(default=10, ge=1)
    """Total duration of the timelapse in seconds."""

    autofocus_enabled: bool = lt.setting(default=False)
    """Set to True to autofocus prior to each image."""

    autofocus_dz: int = lt.setting(default=1000, ge=400, le=3000)
    """Z range in steps over which autofocus is performed."""

    @lt.action
    def capture_timelapse(self) -> None:
        """Capture a timelapse.

        Timelapse currently doesn't create a directory or add its own gallery cards,
        this will come in a later update. For now it is capturing a number of images
        to the disk.
        """
        # Start in 0.5 second. This gives everything time to set up, preventing
        # the first frame from being late.
        start_time = time.time() + 0.5
        # Add 0.05 as the smallest dt is 0.1, but floating point rounding errors can
        # stop the last capture
        end_time = start_time + self.duration + 0.05
        next_capture = start_time
        image_index = 0

        while next_capture <= end_time:
            wait = next_capture - time.time()
            # Warn and skip the image if the capture is getting behind. Allow 1/4 of dt
            # as jitter
            if wait < -self.dt / 4:
                self.logger.warning("Skipping capture as the time already passed.")
            else:
                if wait > 0:
                    lt.cancellable_sleep(wait)
                self._capture()
                image_index += 1
            next_capture += self.dt

    def _capture(self) -> None:
        """Capture a single image in the timelapse."""
        if self.autofocus_enabled:
            self._autofocus.fast_autofocus(dz=self.autofocus_dz, start="centre")
        self._cam.capture()
