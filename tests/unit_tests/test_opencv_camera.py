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

from labthings_fastapi.testing import create_thing_without_server

from openflexure_microscope_server.things.camera.opencv import OpenCVCamera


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
