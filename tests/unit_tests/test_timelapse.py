"""File contains unit tests for timelapse."""

import json
import os
import time
from typing import Optional

import pytest

from labthings_fastapi.testing import create_thing_without_server

from openflexure_microscope_server.gallery_db import GalleryEntry, ImageViewerData
from openflexure_microscope_server.things import RelativeDataPath
from openflexure_microscope_server.things.timelapse import (
    TIMELAPSE_DATA_FILENAME,
    Timelapse,
    TimelapseCaptureData,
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
    assert tab_ui[0].label == "Total duration"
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
    timelapse_thing._capture("fake_name", [], time.time())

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


def make_fake_timelapse(
    timelapse_thing, name: str, data: Optional[str]
) -> tuple[str, str]:
    """Make a fake timelapse.

    Saving the input data to a datafile unless it is None.
    """
    tl_dir = os.path.join(timelapse_thing._data_dir, name)
    tl_data_path = os.path.join(tl_dir, TIMELAPSE_DATA_FILENAME)

    # Create a fake timelapse directory
    os.makedirs(tl_dir)

    if data is not None:
        with open(tl_data_path, "w", encoding="utf-8") as file_obj:
            file_obj.write(data)

    return tl_dir, tl_data_path


@pytest.mark.parametrize(
    ("data", "exception"),
    [
        # No data file raises a file not found error on add
        (None, FileNotFoundError),
        # Even with a file it won't add as it isn't the correct model in valid JSON.
        ("foobar", json.decoder.JSONDecodeError),
    ],
)
def test_gallery_add_bad_data(timelapse_thing, data, exception):
    """Check cannot add to gallery without correct datafile."""
    tl_dir, tl_data_path = make_fake_timelapse(timelapse_thing, "fake_timelapse", data)

    # Can't add it as there is no data file
    with pytest.raises(exception):
        timelapse_thing.gallery_db_engine.add("fake_timelapse")


def generate_mock_timelapse_gallery_info(timelapse_thing, n_captures, start_time):
    """Generate timelapse gallery info with a number of captures."""
    all_captures = [
        TimelapseCaptureData(name=f"image_{i:05d}.jpeg", time=float(i))
        for i in range(n_captures)
    ]
    return timelapse_thing._generate_gallery_info(all_captures, start_time)


def test_gallery_add(timelapse_thing):
    """Write valid gallery info to the data and it will add to the db."""
    info = generate_mock_timelapse_gallery_info(timelapse_thing, 3, time.time() - 2)
    tl_dir, tl_data_path = make_fake_timelapse(
        timelapse_thing, "fake_timelapse", info.model_dump_json()
    )

    timelapse_thing.gallery_db_engine.add("fake_timelapse")

    entry = timelapse_thing.gallery_db_engine.get("fake_timelapse")
    assert isinstance(entry, GalleryEntry)
    assert entry.path == "fake_timelapse"
    assert entry.thumbnail_source == "fake_timelapse/image_00000.jpeg"
    assert info == TimelapseGalleryInfo(**entry.gallery_info)

    # Convert to the basemodel for the server to check viewer data
    gallery_entry_model = timelapse_thing.gallery_db_engine.entry_to_base_model(entry)
    assert gallery_entry_model.viewer_data.data_type == "Directory"
    assert gallery_entry_model.viewer_data.starting_index == 0

    # Each item should be a ImageViewerData
    for item in gallery_entry_model.viewer_data.items:
        assert isinstance(item, ImageViewerData)

    item_paths = [i.path for i in gallery_entry_model.viewer_data.items]
    expected_item_paths = [
        "timelapse/fake_timelapse/image_00000.jpeg",
        "timelapse/fake_timelapse/image_00001.jpeg",
        "timelapse/fake_timelapse/image_00002.jpeg",
    ]
    assert item_paths == expected_item_paths


def get_all_timelapses(timelapse_thing):
    """Get all the timelapses.

    Check both database and the directory and error if they are not consistent.
    """
    all_paths = timelapse_thing.gallery_db_engine.get_all_paths()
    dirs = [
        item.name for item in os.scandir(timelapse_thing._data_dir) if item.is_dir()
    ]
    assert set(all_paths) == set(dirs)
    return all_paths


def test_delete_timelapses(timelapse_thing):
    """Test deleting timelapses."""
    # Create 10 fake timelapses
    for i in range(10):
        info = generate_mock_timelapse_gallery_info(timelapse_thing, 3, time.time() - 2)
        tl_dir, tl_data_path = make_fake_timelapse(
            timelapse_thing, f"fake_timelapse_{i}", info.model_dump_json()
        )
        timelapse_thing.gallery_db_engine.add(f"fake_timelapse_{i}")

    all_paths = get_all_timelapses(timelapse_thing)

    assert len(all_paths) == 10
    assert "fake_timelapse_9" in all_paths

    # Delete a timelapse that exists and check it is gone
    timelapse_thing.delete_timelapse("fake_timelapse_9")

    all_paths = get_all_timelapses(timelapse_thing)
    assert len(all_paths) == 9
    assert "fake_timelapse_9" not in all_paths

    # Delete all timelapses and check they are gone
    timelapse_thing.delete_all_gallery_items()
    all_paths = get_all_timelapses(timelapse_thing)
    assert len(all_paths) == 0
