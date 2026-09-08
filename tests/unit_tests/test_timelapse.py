"""File contains unit tests for stage_measure."""

import time

import pytest

from labthings_fastapi.testing import create_thing_without_server

from openflexure_microscope_server.things.timelapse import Timelapse
from openflexure_microscope_server.ui import ActionButton, PropertyControl


@pytest.fixture
def timelapse_thing() -> Timelapse:
    """Return a Timelapse Thing with all slots mocked."""
    return create_thing_without_server(Timelapse, mock_all_slots=True)


def test_timelapse_tab_description_and_ui_endpoint(timelapse_thing):
    """Check the Timelapse Thing's tab description for the server."""
    # The lt.property that notifies the server there is a tab.
    tab_description = timelapse_thing.tab_description
    assert tab_description.title == "Timelapse"
    assert tab_description.icon == "timelapse"

    # The endpoint with the full tab interface.
    tab_ui = timelapse_thing.tab_ui().root

    assert len(tab_ui) == 5
    assert isinstance(tab_ui[0], PropertyControl)
    assert tab_ui[0].property_name == "duration"
    assert tab_ui[0].label == "Total duration (seconds)"
    assert isinstance(tab_ui[1], PropertyControl)
    assert tab_ui[1].property_name == "dt"
    assert tab_ui[1].label == "Time Between Captures (seconds)"
    assert isinstance(tab_ui[2], PropertyControl)
    assert tab_ui[2].property_name == "autofocus_enabled"
    assert tab_ui[2].label == "Autofocus before each capture"
    assert isinstance(tab_ui[3], PropertyControl)
    assert tab_ui[3].property_name == "autofocus_dz"
    assert tab_ui[3].label == "Autofocus Range (steps)"
    assert isinstance(tab_ui[4], ActionButton)
    assert tab_ui[4].action == "capture_timelapse"
    assert tab_ui[4].submit_label == "Capture Timelapse"


def test_capture_timelapse(timelapse_thing, mocker):
    """Test the logic for capture timelapse."""
    times = []

    def append_time():
        """Append time as a mock sideffect when capture is called."""
        times.append(time.time())

    timelapse_thing._capture = mocker.Mock(side_effect=append_time)
    timelapse_thing.dt = 0.2
    timelapse_thing.duration = 1

    timelapse_thing.capture_timelapse()

    # We expect 6 captures
    assert timelapse_thing._capture.call_count == 6

    # And all measured dts to be very close to the expected one
    real_dts = [times[i + 1] - times[i] for i in range(5)]
    assert all(abs(real_dt - timelapse_thing.dt) < 0.05 for real_dt in real_dts)


@pytest.mark.parametrize("autofocus_enabled", [True, False])
def test_capture(timelapse_thing, autofocus_enabled):
    """Test capture performs as expected."""
    timelapse_thing.autofocus_enabled = autofocus_enabled
    timelapse_thing._capture()
    assert timelapse_thing._cam.capture.call_count == 1

    if autofocus_enabled:
        assert timelapse_thing._autofocus.fast_autofocus.call_count == 1
    else:
        assert timelapse_thing._autofocus.fast_autofocus.call_count == 0
