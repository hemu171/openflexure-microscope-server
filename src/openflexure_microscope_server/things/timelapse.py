"""A timelapse thing written using the extension framework."""

import time

import labthings_fastapi as lt

from openflexure_microscope_server import ui

from .camera import BaseCamera


class Timelapse(lt.Thing):
    """A thing for creating timelapses."""

    _class_settings = {"validate_properties_on_set": True}

    _cam: BaseCamera = lt.thing_slot()

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="Timelapse", icon="timelapse"), readonly=True
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.UIElementList:
        """Return the UI specification for the tab in the webapp."""
        return ui.UIElementList(
            [
                ui.action_button_for(
                    self,
                    "capture_timelapse",
                    submit_label="Capture Timelapse",
                    can_terminate=True,
                    requires_confirmation=False,
                ),
            ],
        )

    @lt.action
    def capture_timelapse(self) -> None:
        """Capture a timelapse."""
        self._cam.capture()
        time.sleep(2)
        self._cam.capture()
        time.sleep(2)
        self._cam.capture()
        time.sleep(2)
        self._cam.capture()
