"""Unit tests for the OpenCV camera class with the camera itself mocked.

These cameras check the base logic of the class but don't run as hardware specific tests
as the OpenCV camera isn't the core target of the OFM.
"""

import logging
import time
from dataclasses import dataclass

import cv2
import numpy as np
import pytest
from PIL import Image

from labthings_fastapi.testing import create_thing_without_server

from openflexure_microscope_server.things.camera.opencv import OpenCVCamera
from openflexure_microscope_server.ui import PropertyControl


@pytest.fixture
def opencv_camera(tmp_path, mocker):
    """Return an OpenCVCamera Thing with slots mocked."""
    camera = create_thing_without_server(OpenCVCamera, mock_all_slots=True)
    mocker.patch.object(
        type(camera._thing_server_interface),
        "application_config",
        {"data_folder": str(tmp_path)},
    )
    # Don't have a default background detector as it will cause a warning for not
    # matching the mock names
    camera._default_background_detector = None
    return camera


@pytest.fixture
def mock_utils(mocker):
    """Return mocked open CV utilities for finding cameras."""
    base_import = "openflexure_microscope_server.things.camera.opencv"

    # Mock the camera finding to give a strange number. In CI there will never be a
    # camera.
    mock_find = mocker.patch(
        base_import + ".opencv_utils.find_all_cameras",
        return_value=[11],
    )
    mock_ident = mocker.patch(
        base_import + ".opencv_utils.identify_cameras",
        return_value={"mock_camera": 11},
    )
    return mock_find, mock_ident


def test_start_and_stop_camera(opencv_camera, mock_utils, mocker):
    """Test starting and stopping the camera calls correct methods."""
    mock_find, mock_ident = mock_utils

    frame = np.zeros((480, 640, 3), dtype=np.uint8)

    mocker.patch.object(cv2.VideoCapture, "read", return_value=(True, frame))

    assert not hasattr(opencv_camera, "cap")
    assert opencv_camera.camera_name == ""

    with opencv_camera as _cam:
        assert mock_find.call_count == 1
        assert mock_ident.call_count == 1
        # The camera should be called mock_camera
        assert opencv_camera.camera_name == "mock_camera"
        # It should be a video capture object.
        assert isinstance(opencv_camera.cap, cv2.VideoCapture)
        time.sleep(0.1)
        assert opencv_camera.stream_active

    assert not opencv_camera.stream_active


def test_cannot_start_with_no_cameras(opencv_camera, mock_utils):
    """Test starting and stopping the camera calls correct methods."""
    mock_find, mock_ident = mock_utils
    mock_find.return_value = []
    mock_ident.return_value = {}

    # Ruff wants to combine the with statements. But then the error doesn't get caught.
    with pytest.raises(RuntimeError, match="No cameras available."):  # noqa: SIM117
        with opencv_camera as _cam:
            pass


@dataclass
class StartingCameraNameTestCase:
    """Test cases for the setting the camera name on startup."""

    preset_name: str
    name_when_started: str
    warnings: list[str]


STARTING_NAME_CASES = [
    # If name starts unset pick the first camera
    StartingCameraNameTestCase(
        preset_name="",
        name_when_started="camera1",
        warnings=[],
    ),
    # If name with a specific camera it is chosen
    StartingCameraNameTestCase(
        preset_name="camera1",
        name_when_started="camera1",
        warnings=[],
    ),
    StartingCameraNameTestCase(
        preset_name="camera2",
        name_when_started="camera2",
        warnings=[],
    ),
    # If an unavailable camera is loaded in settings, a warning is logged and the first
    # camera is used instead
    StartingCameraNameTestCase(
        preset_name="unavailable_camera",
        name_when_started="camera1",
        warnings=["unavailable_camera not found."],
    ),
]


@pytest.mark.parametrize("testcase", STARTING_NAME_CASES)
def test_set_camera_name_on_start(testcase, opencv_camera, mock_utils, mocker, caplog):
    """Test setting the camera name."""
    mock_find, mock_ident = mock_utils
    mock_find.return_value = [10, 11]
    mock_ident.return_value = {"camera1": 10, "camera2": 11}

    opencv_camera._start_streaming = mocker.Mock()
    opencv_camera._stop_streaming = mocker.Mock()

    # Set the preset name as though it was set by labthings from a settings file
    opencv_camera.camera_name = testcase.preset_name

    # This should not trigger start streaming as the camera hasn't started
    assert opencv_camera._start_streaming.call_count == 0

    with caplog.at_level(logging.WARNING):
        with opencv_camera as _cam:
            assert opencv_camera.camera_name == testcase.name_when_started

        # Check the warnings match and use strict zipping to check the lengths match.
        for logged_warning, expected_warning in zip(
            caplog.messages, testcase.warnings, strict=True
        ):
            assert logged_warning == expected_warning


def test_changing_camera(opencv_camera, mock_utils, mocker):
    """Test switching the camera when started."""
    mock_find, mock_ident = mock_utils
    mock_find.return_value = [10, 11]
    mock_ident.return_value = {"camera1": 10, "camera2": 11}

    opencv_camera._start_streaming = mocker.Mock()
    opencv_camera._stop_streaming = mocker.Mock()

    with opencv_camera as _cam:
        assert opencv_camera._start_streaming.call_count == 1
        assert opencv_camera.camera_name == "camera1"

        # Set to current value. Value does not change. _start_streaming isn't run
        opencv_camera.camera_name = "camera1"
        assert opencv_camera.camera_name == "camera1"
        assert opencv_camera._start_streaming.call_count == 1

        # Change to camera 2, _start_streaming is run
        opencv_camera.camera_name = "camera2"
        assert opencv_camera.camera_name == "camera2"
        assert opencv_camera._start_streaming.call_count == 2

        # Change back to camera 1, _start_streaming is run
        opencv_camera.camera_name = "camera1"
        assert opencv_camera.camera_name == "camera1"
        assert opencv_camera._start_streaming.call_count == 3

        # Request an invalid camera, value error raised, value unchanged, and
        # _start_streaming is not run
        with pytest.raises(ValueError, match="camera0 is not a valid camera name."):
            opencv_camera.camera_name = "camera0"
        assert opencv_camera.camera_name == "camera1"
        assert opencv_camera._start_streaming.call_count == 3


def test_start_streaming(opencv_camera, mock_utils, mocker):
    """Test start_streaming checks mode and calls stop_streaming."""
    _mock_find, _mock_ident = (
        mock_utils  # Unpack so ruff doesn't complain it is unused.
    )

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    mocker.patch.object(cv2.VideoCapture, "read", return_value=(True, frame))

    stop_streaming_spy = mocker.spy(opencv_camera, "_stop_streaming")

    with opencv_camera as _cam:
        # Started streaming but never stopped
        assert opencv_camera.stream_active
        assert stop_streaming_spy.call_count == 0

        # Call with a bad mode, stop_streaming is never called
        with pytest.raises(ValueError, match="Unknown mode fun"):
            opencv_camera._start_streaming(mode="fun")
        assert opencv_camera.stream_active
        assert stop_streaming_spy.call_count == 0

        # Start streaming it will stop and start again
        opencv_camera._start_streaming()
        assert opencv_camera.stream_active
        assert stop_streaming_spy.call_count == 1

    time.sleep(0.1)
    # One exit the stream is no longer active and stop was called again
    assert not opencv_camera.stream_active
    assert stop_streaming_spy.call_count == 2


def test_stop_streaming_on_bad_frame(opencv_camera, mock_utils, mocker, caplog):
    """Check that if the camera can't get a frame the stream stops."""
    _mock_find, _mock_ident = (
        mock_utils  # Unpack so ruff doesn't complain it is unused.
    )

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    mocker.patch.object(
        cv2.VideoCapture,
        "read",
        side_effect=[
            (True, frame),
            (True, frame),
            (True, frame),
            (True, frame),
            (True, frame),
            (False, None),
        ],
    )

    with caplog.at_level(logging.WARNING):
        with opencv_camera as _cam:
            assert opencv_camera.stream_active
            time.sleep(0.5)
            assert not opencv_camera.stream_active
        assert len(caplog.messages) == 1
        assert caplog.messages[0] == "Failed to capture frame from camera."


def test_discard_frames(opencv_camera, mock_utils, mocker):
    """Check that discard_frames calls capture_as_array."""
    _mock_find, _mock_ident = (
        mock_utils  # Unpack so ruff doesn't complain it is unused.
    )

    opencv_camera.capture_as_array = mocker.Mock()

    with opencv_camera as _cam:
        opencv_camera.discard_frames()
        assert opencv_camera.capture_as_array.call_count == 1


def test_capture_array_and_image(opencv_camera, mock_utils, mocker):
    """Check capture_as_array errors if asked for raw and converts BGR to RGB."""
    _mock_find, _mock_ident = (
        mock_utils  # Unpack so ruff doesn't complain it is unused.
    )

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    # Set BGR channels to 1, 2, 3
    frame[:, :, 0] = 1
    frame[:, :, 1] = 2
    frame[:, :, 2] = 3
    mocker.patch.object(cv2.VideoCapture, "read", return_value=(True, frame))

    with opencv_camera as _cam:
        with pytest.raises(NotImplementedError):
            opencv_camera.capture_as_array(raw=True)
        array = opencv_camera.capture_as_array()
        # Check OpenCV's BGR array is converted to RGB
        assert array[0, 0].tolist() == [3, 2, 1]

        # Check this is an PIL image with the same data as the array
        img = opencv_camera._capture_image()
        assert isinstance(img, Image.Image)
        assert np.array_equal(array, np.array(img))


def test_settings_ui(opencv_camera, mock_utils):
    """Check the settings UI returns the expected property control."""
    mock_find, mock_ident = mock_utils
    mock_find.return_value = [10, 11]
    mock_ident.return_value = {"camera1": 10, "camera2": 11}

    with opencv_camera as _cam:
        ui = opencv_camera.manual_camera_settings

    assert len(ui) == 1
    assert isinstance(ui[0], PropertyControl)
    assert ui[0].property_name == "camera_name"
    assert ui[0].label == "Camera"
    # Options are a dictionary but the key and value are both the name for each camera
    assert ui[0].options == {"camera1": "camera1", "camera2": "camera2"}
