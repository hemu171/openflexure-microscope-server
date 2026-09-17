"""Unit tests for the OpenCV camera class with the camera itself mocked.

These cameras check the base logic of the class but don't run as hardware specific tests
as the OpenCV camera isn't the core target of the OFM.
"""

import time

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
