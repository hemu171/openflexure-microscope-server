"""Test the OpenCV utilities for setting up the camera perform the expected logic.

This is tested without connecting to cameras.
"""

import importlib
import sys
from dataclasses import dataclass

import cv2
import pytest

MODULE = "openflexure_microscope_server.things.camera.opencv_utils"


def import_module_fresh(
    module_name: str,
):
    """Import a module from scratch.

    :param module_name: Name of the module to import.

    :return: The imported module.
    """
    # Remove any existing copy of the module
    sys.modules.pop(module_name, None)
    # Import the module
    return importlib.import_module(module_name)


@pytest.fixture
def opencv_utils():
    """Import the module fresh before a test.

    This is needed as we mock the importing behaviour in some tests. So this is needed
    to ensure the copy is "clean".
    """
    return import_module_fresh(MODULE)


@pytest.mark.parametrize(
    ("platform", "expected_backend"),
    [
        ("win32", cv2.CAP_DSHOW),
        ("linux", cv2.CAP_V4L2),
        ("darwin", cv2.CAP_AVFOUNDATION),
    ],
)
def test_backend_is_set_from_platform(mocker, platform, expected_backend):
    """Check the expected backend is set for each platform."""
    mocker.patch.object(sys, "platform", platform)

    module = import_module_fresh(MODULE)

    assert expected_backend == module.BACKEND


@pytest.mark.parametrize(
    "platform",
    ["freebsd", "openbsd", "android"],
)
def test_unsupported_platform_raises(mocker, platform):
    """Test unsupported platforms raise runtime errors."""
    mocker.patch.object(sys, "platform", platform)

    with pytest.raises(RuntimeError, match=f"Unsupported platform {platform}"):
        import_module_fresh(MODULE)


def test_enumerate_cameras_is_none_when_package_is_missing(mocker):
    """Check enumerate cameras is set to None if the optional package is missing."""
    real_import = __import__

    def mock_import(name, *args, **kwargs):
        if name.startswith("cv2_enumerate_cameras"):
            raise ModuleNotFoundError("No module named 'cv2_enumerate_cameras'")
        return real_import(name, *args, **kwargs)

    mocker.patch("builtins.__import__", side_effect=mock_import)

    module = import_module_fresh(MODULE)

    assert module.enumerate_cameras is None


def test_enumerate_cameras_is_imported(mocker):
    """Check enumerate_cameras is populated if the module imported."""
    fake_enumerate_cameras = mocker.Mock()

    mock_camera_info = mocker.MagicMock()
    mock_camera_info.CameraInfo = mocker.Mock()

    mock_cameras = mocker.MagicMock()
    mock_cameras.enumerate_cameras = fake_enumerate_cameras

    mocker.patch.dict(
        sys.modules,
        {
            "cv2_enumerate_cameras": mock_cameras,
            "cv2_enumerate_cameras.camera_info": mock_camera_info,
        },
    )

    module = import_module_fresh(MODULE)

    assert module.enumerate_cameras is fake_enumerate_cameras


@pytest.mark.parametrize(
    "available_cameras",
    [
        [],
        [0],
        [0, 2],
        [1, 3, 5],
    ],
)
def test_find_all_cameras(available_cameras, opencv_utils, mocker):
    """Check all cameras that cv2 can open are returned from find_all_cameras."""
    started_video_captures = []

    # Note backend not used but needed for mock, hence the noqa
    def mock_video_capture(index, backend):  # noqa: ARG001
        """Return a mock video capture object."""
        cap = mocker.MagicMock()
        available = index in available_cameras
        cap.isOpened.return_value = available
        # Store each mock object created for an available camera.
        if available:
            started_video_captures.append(cap)
        return cap

    mocker.patch(MODULE + ".cv2.VideoCapture", side_effect=mock_video_capture)
    result = opencv_utils.find_all_cameras()

    # Check all video captures that opened were closed.
    for video_capture in started_video_captures:
        assert video_capture.release.call_count == 1

    assert result == available_cameras


@dataclass
class CameraInfoTestData:
    """Camera information returned by camera enumeration."""

    index: int
    name: str


@dataclass
class IdentifyCamerasTestCase:
    """Test cases for identifying camera names."""

    camera_ids: list[int]
    enumerated_cameras: list[CameraInfoTestData]
    expected: dict[str, int]


IDENTIFY_CAMERAS_CASES = [
    # All cameras are identified by the enumeration backend.
    IdentifyCamerasTestCase(
        camera_ids=[0, 1],
        enumerated_cameras=[
            CameraInfoTestData(index=0, name="camera1"),
            CameraInfoTestData(index=1, name="camera2"),
        ],
        expected={
            "camera1": 0,
            "camera2": 1,
        },
    ),
    # Cameras which aren't returned by enumeration keep their default name.
    IdentifyCamerasTestCase(
        camera_ids=[0, 1, 2],
        enumerated_cameras=[
            CameraInfoTestData(index=1, name="camera2"),
        ],
        expected={
            "Unknown Camera 0": 0,
            "camera2": 1,
            "Unknown Camera 2": 2,
        },
    ),
    # Enumeration doesn't find any of the requested cameras.
    IdentifyCamerasTestCase(
        camera_ids=[0, 1],
        enumerated_cameras=[],
        expected={
            "Unknown Camera 0": 0,
            "Unknown Camera 1": 1,
        },
    ),
    # Handle multiple identical cameras
    IdentifyCamerasTestCase(
        camera_ids=[0, 1, 2],
        enumerated_cameras=[
            CameraInfoTestData(index=0, name="C270 HD WEBCAM"),
            CameraInfoTestData(index=1, name="Other camera"),
            CameraInfoTestData(index=2, name="C270 HD WEBCAM"),
        ],
        expected={
            "C270 HD WEBCAM": 0,
            "Other camera": 1,
            "C270 HD WEBCAM-1": 2,
        },
    ),
]


@pytest.mark.parametrize("testcase", IDENTIFY_CAMERAS_CASES)
def test_identify_cameras(testcase, opencv_utils, mocker):
    """Test camera names from cv2_enumerated_cameras are converted to dictionaries."""
    mocker.patch.object(
        opencv_utils, "enumerate_cameras", return_value=testcase.enumerated_cameras
    )
    result = opencv_utils.identify_cameras(testcase.camera_ids)
    assert result == testcase.expected


@dataclass
class IdentifyCamerasV4L2TestCase:
    """Test cases for identifying camera names using V4L2."""

    camera_ids: list[int]
    camera_names: list[str]
    expected: dict[str, int]


IDENTIFY_CAMERAS_V4L2_CASES = [
    # 1 camera
    IdentifyCamerasV4L2TestCase(
        camera_ids=[0],
        camera_names=["C270 HD WEBCAM"],
        expected={
            "C270 HD WEBCAM": 0,
        },
    ),
    # 2 cameras
    IdentifyCamerasV4L2TestCase(
        camera_ids=[0, 1],
        camera_names=["Front Camera", "Rear Camera"],
        expected={
            "Front Camera": 0,
            "Rear Camera": 1,
        },
    ),
    # 2 identical cameras
    IdentifyCamerasV4L2TestCase(
        camera_ids=[0, 1],
        camera_names=["C270 HD WEBCAM", "C270 HD WEBCAM"],
        expected={
            "C270 HD WEBCAM": 0,
            "C270 HD WEBCAM-1": 1,
        },
    ),
]


@pytest.mark.parametrize("testcase", IDENTIFY_CAMERAS_V4L2_CASES)
def test_identify_cameras_v4l2(testcase, opencv_utils, mocker):
    """Test camera names can be identified using the V4L2, reading from file system."""
    mock_open = mocker.mock_open()

    mock_read = mocker.Mock(side_effect=[f"{name}\n" for name in testcase.camera_names])
    mock_open.return_value.read = mock_read

    mocker.patch.object(opencv_utils, "enumerate_cameras", new=None)
    mocker.patch.object(opencv_utils, "BACKEND", cv2.CAP_V4L2)
    mocker.patch.object(opencv_utils, "open", mock_open)

    result = opencv_utils.identify_cameras(testcase.camera_ids)

    assert result == testcase.expected
    for cam_id in testcase.camera_ids:
        # Check the expected file was read
        file_read = mock_open.call_args_list[cam_id].args[0]
        assert file_read == f"/sys/class/video4linux/video{cam_id}/name"
