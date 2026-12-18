"""File contains unit tests for timelapse."""

import json
import logging
import os
import threading
import time
import zipfile
from dataclasses import dataclass
from typing import Literal, Optional

import pytest

import labthings_fastapi as lt
from labthings_fastapi.exceptions import InvocationCancelledError, InvocationError
from labthings_fastapi.testing import create_thing_without_server

from openflexure_microscope_server.gallery_db import GalleryEntry, ImageViewerData
from openflexure_microscope_server.things import RelativeDataPath
from openflexure_microscope_server.things.timelapse import (
    TIMELAPSE_DATA_FILENAME,
    SaveQueueData,
    Timelapse,
    TimelapseCaptureData,
    TimelapseGalleryInfo,
)
from openflexure_microscope_server.ui import (
    ActionButton,
    PropertyControl,
    StreamDisplay,
    TextBlock,
)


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
    tab_ui = timelapse_thing.tab_ui()

    assert tab_ui.tab_spec == "sidebar"
    assert isinstance(tab_ui.ui_elements_main, StreamDisplay)

    intro, duration, interval, autofocus, autofocus_range, capture = (
        tab_ui.ui_elements_sidebar.root
    )
    assert isinstance(intro, TextBlock)
    assert "Timelapse captures images at regular intervals" in intro.text
    assert isinstance(duration, PropertyControl)
    assert duration.property_name == "duration"
    assert duration.label == "Total Capture Duration"
    assert isinstance(interval, PropertyControl)
    assert interval.property_name == "dt"
    assert interval.label == "Seconds Between Each Capture"
    assert isinstance(autofocus, PropertyControl)
    assert autofocus.property_name == "autofocus_enabled"
    assert autofocus.label == "Autofocus Before Each Capture"
    assert isinstance(autofocus_range, PropertyControl)
    assert autofocus_range.property_name == "autofocus_dz"
    assert autofocus_range.label == "Autofocus Range (steps)"
    assert isinstance(capture, ActionButton)
    assert capture.action == "capture_timelapse"
    assert capture.submit_label == "Capture Timelapse"


@dataclass
class CaptureTimelapseTestCase:
    """Describes capture_timelapse behaviour (with _run_timelapse mocked).

    This same testcase is used for both the test_capture_timelapse and
    test_completion_routine.
    """

    testcase_id: str
    image_count: int
    run_exception: Optional[type[Exception]]
    completion_action: Literal["add", "rmtree"]
    completion_action_exception: Optional[type[Exception]]


CAPTURE_TIMELAPSE_TEST_CASES = [
    CaptureTimelapseTestCase(
        testcase_id="Run completes successfully",
        image_count=10,
        run_exception=None,
        completion_action="add",
        completion_action_exception=None,
    ),
    CaptureTimelapseTestCase(
        testcase_id="Run cancelled after taking images",
        image_count=10,
        run_exception=InvocationCancelledError,
        completion_action="add",
        completion_action_exception=None,
    ),
    CaptureTimelapseTestCase(
        testcase_id="Run exits with error after taking images",
        image_count=10,
        run_exception=RuntimeError,
        completion_action="add",
        completion_action_exception=None,
    ),
    CaptureTimelapseTestCase(
        testcase_id="Run cancelled before taking images",
        image_count=0,
        run_exception=InvocationCancelledError,
        completion_action="rmtree",  # Empty directory removed
        completion_action_exception=None,
    ),
    CaptureTimelapseTestCase(
        testcase_id="Run exits with error before taking images",
        image_count=0,
        run_exception=RuntimeError,
        completion_action="rmtree",  # Empty directory removed
        completion_action_exception=None,
    ),
    CaptureTimelapseTestCase(
        testcase_id="Error adding to database",
        image_count=10,
        run_exception=None,
        completion_action="add",
        completion_action_exception=IOError,
    ),
    CaptureTimelapseTestCase(
        testcase_id="Error deleting directory",
        image_count=0,
        run_exception=None,
        completion_action="rmtree",
        completion_action_exception=IOError,
    ),
]


@pytest.mark.parametrize(
    "testcase",
    CAPTURE_TIMELAPSE_TEST_CASES,
    ids=lambda testcase: testcase.testcase_id,
)
def test_capture_timelapse(testcase, timelapse_thing, mocker):
    """Check running timelapse calls the loop and adds the result to the gallery."""

    # Set up a mock for the run loop behaviour
    def mock_run_func(_name, all_captures):
        """Append the time rather than a whole capture object to the capture list."""
        for i in range(testcase.image_count):
            all_captures.append(i)
        if testcase.run_exception is not None:
            raise testcase.run_exception

    timelapse_thing._run_timelapse = mocker.Mock(side_effect=mock_run_func)
    mocker.patch.object(timelapse_thing, "_completion_routine")

    # Run the action
    if testcase.run_exception is None:
        timelapse_thing.capture_timelapse()
    else:
        with pytest.raises(testcase.run_exception):
            timelapse_thing.capture_timelapse()

    # We expect the timelapse loop and completion routine to always be called once each
    assert timelapse_thing._run_timelapse.call_count == 1
    assert timelapse_thing._completion_routine.call_count == 1

    # The name and capture list are passed to the completion routine
    completion_args = timelapse_thing._completion_routine.call_args.args
    assert completion_args[0].startswith("Timelapse")
    assert completion_args[1] == list(range(testcase.image_count))

    # The camera mode should be switched to full res and back.
    assert timelapse_thing._cam.change_streaming_mode.call_count == 2
    mode_calls = timelapse_thing._cam.change_streaming_mode.call_args_list
    modes_set = [call.kwargs["mode"] for call in mode_calls]
    assert modes_set == ["full_resolution", "default"]


@pytest.mark.parametrize(
    "testcase",
    CAPTURE_TIMELAPSE_TEST_CASES,
    ids=lambda testcase: testcase.testcase_id,
)
def test_completion_routine(testcase, timelapse_thing, mocker, caplog):
    """Check completion routine adds to gallery or tidies up empty dirs."""
    rmtree_mock = mocker.patch(
        "openflexure_microscope_server.things.timelapse.shutil.rmtree",
        side_effect=testcase.completion_action_exception,
    )
    mocker.patch.object(
        timelapse_thing.gallery_db_engine,
        "add",
        side_effect=testcase.completion_action_exception,
    )

    # This should never error even if there is an error in the completion action
    # instead it should log
    with caplog.at_level(logging.WARNING):
        timelapse_thing._completion_routine(
            "Timelapse-name", list(range(testcase.image_count))
        )

    if testcase.completion_action_exception is None:
        assert len(caplog.records) == 0
    else:
        assert len(caplog.records) == 1
        assert caplog.records[0].levelno == logging.ERROR

    if testcase.completion_action == "add":
        assert timelapse_thing.gallery_db_engine.add.call_count == 1
        assert rmtree_mock.call_count == 0
    else:
        assert timelapse_thing.gallery_db_engine.add.call_count == 0
        assert rmtree_mock.call_count == 1
        path = timelapse_thing.gallery_db_engine.normpath_to_fullpath("Timelapse-name")
        assert rmtree_mock.call_args.args[0] == path


def test_run_timelapse(timelapse_thing, mocker):
    """Test the logic for main timelapse loop."""

    def append_time(_dir_name, all_captures, _start_time):
        """Append the time rather than a whole capture object to the capture list."""
        all_captures.append(time.time())

    timelapse_thing._capture = mocker.Mock(side_effect=append_time)
    timelapse_thing.dt = 0.2
    timelapse_thing.duration = 1

    all_captures = []
    timelapse_thing._run_timelapse("foobar", all_captures)

    # We expect 6 captures and them to have been appended to the list passed to
    # _run_timelapse
    assert timelapse_thing._capture.call_count == 6
    assert len(all_captures) == 6

    # And all measured dts to be very close to the expected one
    times = all_captures  # the mocked capture method records times not capture objects
    real_dts = [times[i + 1] - times[i] for i in range(5)]
    assert all(abs(real_dt - timelapse_thing.dt) < 0.05 for real_dt in real_dts)


@pytest.fixture
def timelapse_thing_w_save_thread_running(timelapse_thing):
    """Yield a timelapse thing with the save thread running."""
    # Create a thread for saving
    save_thread = threading.Thread(target=timelapse_thing._save_thread_loop)
    save_thread.start()

    yield timelapse_thing

    # Close thread
    if save_thread.is_alive():
        timelapse_thing._save_queue.put(None)
    save_thread.join()


@pytest.mark.parametrize("autofocus_enabled", [True, False])
def test_capture(timelapse_thing_w_save_thread_running, autofocus_enabled, mocker):
    """Test capture performs as expected."""
    timelapse_thing = timelapse_thing_w_save_thread_running
    # spy on the queue.
    queue_spy = mocker.spy(timelapse_thing._save_queue, "put")

    os.makedirs(os.path.join(timelapse_thing._data_dir, "fake_name"))
    timelapse_thing.autofocus_enabled = autofocus_enabled

    timelapse_thing._cam.capture_to_memory.return_value = 123

    # Run capture
    timelapse_thing._capture("fake_name", [], time.monotonic())
    # Give everything time to save in the thread
    time.sleep(0.2)

    # Check it saved and with the expected path (linked to the correct Thing)
    assert timelapse_thing._cam.capture_to_memory.call_count == 1
    capture_kwargs = timelapse_thing._cam.capture_to_memory.call_args.kwargs
    assert capture_kwargs["buffer_max"] == 8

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

    # Check the capture was queued correctly
    assert queue_spy.call_count == 1
    queued_item = queue_spy.call_args.args[0]
    assert queued_item.buffer_id == 123
    assert isinstance(queued_item, SaveQueueData)
    assert isinstance(queued_item.save_path, RelativeDataPath)
    assert queued_item.save_path.root == "fake_name/image_00000.jpeg"
    assert queued_item.save_path._saving_thing is timelapse_thing
    assert queued_item.data_path == data_path
    assert queued_item.info == info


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
    info = generate_mock_timelapse_gallery_info(
        timelapse_thing, 3, time.monotonic() - 2
    )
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
    assert gallery_entry_model.id == f"{entry.created}:timelapse/fake_timelapse"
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
        info = generate_mock_timelapse_gallery_info(
            timelapse_thing, 3, time.monotonic() - 2
        )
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


@dataclass
class DownloadZipTestCase:
    """Describes download_zip behaviour."""

    testcase_id: str
    gallery_entry: Optional[GalleryEntry]
    existing_files: list[str]
    expected_exception: Optional[type[Exception]]
    expected_logs: list[dict[str, str | int]]
    expected_zip_contents: list[str]


def make_gallery_entry(captures: list[str]) -> GalleryEntry:
    """Create a gallery DB entry for a timelapse test."""
    all_captures = [
        TimelapseCaptureData(name=name, time=i) for i, name in enumerate(captures)
    ]
    info = TimelapseGalleryInfo(
        duration_set=123,
        dt=456,
        duration=789,
        number_of_images=len(all_captures),
        captures=all_captures,
        settings={
            "autofocus_dz": 987,
            "autofocus_enabled": False,
        },
    )
    return GalleryEntry(
        path="test-timelapse",
        hash="test-hash",
        created=0,
        modified=0,
        gallery_info=info.model_dump(),
        thumbnail_source=None,
        gallery_added_data={},
        # Add any OFMGalleryBase-required fields here if necessary.
    )


DOWNLOAD_ZIP_TEST_CASES = [
    DownloadZipTestCase(
        testcase_id="No timelapse found",
        gallery_entry=None,
        existing_files=(),
        expected_exception=InvocationError,
        expected_logs=[],
        expected_zip_contents=(),
    ),
    DownloadZipTestCase(
        testcase_id="Zip created as expected",
        gallery_entry=make_gallery_entry(
            captures=["capture-1.jpg", "capture-2.jpg"],
        ),
        existing_files=[
            TIMELAPSE_DATA_FILENAME,
            "capture-1.jpg",
            "capture-2.jpg",
        ],
        expected_exception=None,
        expected_logs=[
            {
                "message": "Creating zip of data for test-timelapse",
                "level": logging.INFO,
            },
            {
                "message": "Zip created",
                "level": logging.INFO,
            },
        ],
        expected_zip_contents=[
            TIMELAPSE_DATA_FILENAME,
            "capture-1.jpg",
            "capture-2.jpg",
        ],
    ),
    DownloadZipTestCase(
        testcase_id="Zip created but a capture is missing",
        gallery_entry=make_gallery_entry(
            captures=["capture-1.jpg", "missing.jpg"],
        ),
        existing_files=[
            TIMELAPSE_DATA_FILENAME,
            "capture-1.jpg",
        ],
        expected_exception=None,
        expected_logs=[
            {
                "message": "Creating zip of data for test-timelapse",
                "level": logging.INFO,
            },
            {
                "message": "File image_00001.jpeg not found",
                "level": logging.WARNING,
            },
            {
                "message": "Zip created",
                "level": logging.INFO,
            },
        ],
        expected_zip_contents=[
            TIMELAPSE_DATA_FILENAME,
            "capture-1.jpg",
        ],
    ),
    DownloadZipTestCase(
        testcase_id="Zip was already created",
        gallery_entry=make_gallery_entry(
            captures=["capture-1.jpg"],
        ),
        existing_files=["test-timelapse.zip"],
        expected_exception=None,
        expected_logs=[
            {
                "message": "Zip of data for test-timelapse already exists",
                "level": logging.INFO,
            },
        ],
        expected_zip_contents=["existing.txt"],
    ),
]


@pytest.mark.parametrize(
    "testcase",
    DOWNLOAD_ZIP_TEST_CASES,
    ids=lambda testcase: testcase.testcase_id,
)
def test_download_zip(testcase, timelapse_thing, mocker, caplog):
    """Check that the expected zip is created and returned for each testcase."""
    name = "test-timelapse"
    directory = os.path.join(timelapse_thing.data_dir, name)
    expected_zip_path = os.path.join(directory, f"{name}.zip")

    mocker.patch.object(
        timelapse_thing.gallery_db_engine,
        "get",
        return_value=testcase.gallery_entry,
    )

    if testcase.gallery_entry is not None:
        os.makedirs(directory)

        # Create any existing files
        for filename in testcase.existing_files:
            path = os.path.join(directory, filename)

            # For a zip just add a single placeholder file
            if filename == f"{name}.zip":
                with zipfile.ZipFile(path, mode="w") as zip_obj:
                    zip_obj.writestr("existing.txt", b"existing")
            else:
                with open(path, "wb") as file_obj:
                    file_obj.write(filename.encode())

    # Run timelapse
    if testcase.gallery_entry is None:
        with pytest.raises(
            testcase.expected_exception,
            match=f"Timelapse: {name} was not found.",
        ):
            timelapse_thing.download_zip(name)
        # If it errors do no further testing!
        return

    with caplog.at_level(logging.INFO):
        blob = timelapse_thing.download_zip(name)

    # It returned a labthing blob pointing to the zipfile
    assert isinstance(blob, lt.blob.Blob)
    assert blob.media_type == "application/zip"
    assert blob._data._file_path == expected_zip_path

    # Check the zipfile contains the expected files.
    with zipfile.ZipFile(blob._data._file_path) as zip_obj:
        assert set(zip_obj.namelist()) == set(testcase.expected_zip_contents)
