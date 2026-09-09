"""File contains unit tests for timelapse."""

import json
import os
import time

import pytest

from labthings_fastapi.testing import create_thing_without_server

from openflexure_microscope_server.things import RelativeDataPath
from openflexure_microscope_server.things.timelapse import (
    Timelapse,
    TimelapseGalleryInfo,
)
from openflexure_microscope_server.ui import ActionButton, PropertyControl


@pytest.fixture
def timelapse_thing(mocker, tmp_path) -> Timelapse:
    """Return a Timelapse Thing with all slots mocked that is in an entred state."""
    timelapse = create_thing_without_server(Timelapse, mock_all_slots=True)

    mock_app_config = mocker.PropertyMock(return_value={"data_folder": str(tmp_path)})
    mocker.patch.object(
        type(timelapse._thing_server_interface), "application_config", mock_app_config
    )
    with timelapse:
        return timelapse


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
    assert tab_ui[0].label == "Total Duration"
    assert isinstance(tab_ui[1], PropertyControl)
    assert tab_ui[1].property_name == "dt"
    assert tab_ui[1].label == "Time Between Captures (seconds)"
    assert isinstance(tab_ui[2], PropertyControl)
    assert tab_ui[2].property_name == "autofocus_enabled"
    assert tab_ui[2].label == "Autofocus Before Each Capture"
    assert isinstance(tab_ui[3], PropertyControl)
    assert tab_ui[3].property_name == "autofocus_dz"
    assert tab_ui[3].label == "Autofocus Range (steps)"
    assert isinstance(tab_ui[4], ActionButton)
    assert tab_ui[4].action == "capture_timelapse"
    assert tab_ui[4].submit_label == "Capture Timelapse"


def test_capture_timelapse(timelapse_thing, mocker):
    """Check running timelapse calls the loop and adds the result to the gallery."""
    timelapse_thing._run_timelapse = mocker.Mock()
    mock_add = mocker.patch.object(timelapse_thing.gallery_db_engine, "add")

    timelapse_thing.capture_timelapse()

    # We expect the timelapse loop and gallery add to be called once each
    assert timelapse_thing._run_timelapse.call_count == 1
    assert mock_add.call_count == 1


def test_run_timelapse(timelapse_thing, mocker):
    """Test the logic for main timelapse loop."""
    times = []

    def append_time(*_args, **_kwargs):
        """Append time as a mock side effect when capture is called."""
        times.append(time.time())

    timelapse_thing._capture = mocker.Mock(side_effect=append_time)
    timelapse_thing.dt = 0.2
    timelapse_thing.duration = 1

    timelapse_thing._run_timelapse("foobar")

    # We expect 6 captures
    assert timelapse_thing._capture.call_count == 6

    # And all measured dts to be very close to the expected one
    real_dts = [times[i + 1] - times[i] for i in range(5)]
    assert all(abs(real_dt - timelapse_thing.dt) < 0.05 for real_dt in real_dts)


@pytest.mark.parametrize("autofocus_enabled", [True, False])
def test_capture(timelapse_thing, autofocus_enabled):
    """Test capture performs as expected."""
    os.makedirs(os.path.join(timelapse_thing._data_dir, "fake_name"))

    timelapse_thing.autofocus_enabled = autofocus_enabled
    timelapse_thing._capture("fake_name", 0, time.time())

    # Check it saved and with the expected path (linked to the correct Thing)
    assert timelapse_thing._cam.capture_and_save_to_path.call_count == 1
    save_arg = timelapse_thing._cam.capture_and_save_to_path.call_args.args[0]
    assert isinstance(save_arg, RelativeDataPath)
    assert save_arg.root == "fake_name/image_00000.jpeg"
    assert save_arg._saving_thing is timelapse_thing

    if autofocus_enabled:
        assert timelapse_thing._autofocus.fast_autofocus.call_count == 1
    else:
        assert timelapse_thing._autofocus.fast_autofocus.call_count == 0

    # Check data was written and can be re-read
    data_path = timelapse_thing.gallery_db_engine.data_path_for("fake_name")
    with open(data_path, "r", encoding="utf-8") as data_file:
        info = TimelapseGalleryInfo(**json.load(data_file))

    # Check the correct image count is reported.
    assert info.number_of_images == 1
