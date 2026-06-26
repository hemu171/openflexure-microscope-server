"""Test camera stage mapping."""

import os

import numpy as np
import pytest

from labthings_fastapi.testing import create_thing_without_server

from openflexure_microscope_server.things.camera.simulation import SimulatedCamera
from openflexure_microscope_server.things.camera_stage_mapping import (
    CameraStageMapper,
    CSMUncalibratedError,
    MappingError,
)
from openflexure_microscope_server.things.stage.dummy import DummyStage

from ..shared_utils.lt_test_utils import LabThingsTestEnv

RNG = np.random.default_rng()


def incrementing_position_generator():
    """Generate an incrementing position."""
    i = 0
    while True:
        yield {"x": i, "y": i, "z": i}
        i += 1


def incrementing_offset_generator():
    """Generate an incrementing (x, y) offset, starting (10, 10) incrementing by 10."""
    i = 10.0
    while True:
        yield (i, i)
        i += 10.0


@pytest.fixture
def test_env(mocker) -> LabThingsTestEnv:
    """Yield a test environment with the Simulated Camera, Dummy Stage, and CSM."""
    thing_conf = {
        "camera": SimulatedCamera,
        "stage": DummyStage,
        "camera_stage_mapping": CameraStageMapper,
    }

    position_generator = incrementing_position_generator()
    mock_pos = mocker.PropertyMock(side_effect=lambda: next(position_generator))
    mocker.patch.object(DummyStage, "position", mock_pos)

    with LabThingsTestEnv(things=thing_conf) as env:
        yield env


@pytest.fixture
def csm_in_env(test_env) -> LabThingsTestEnv:
    """Return a CameraStageMapper in the test env.

    This is useful when it need to write to disk, but limits isolation as camera and
    stage are also loaded.
    """
    return test_env.get_thing_by_type(CameraStageMapper)


def test_top_level_calibration_calls(csm_in_env, mocker):
    """Test the internal calibration functions are called by the top level action."""
    csm = csm_in_env
    # Set up to mock internal functions.
    mock_stage_pos_list = [(1, 2, 4), (8, 12, 32), (64, 128, 256)]
    mock_cam_pos_list = [(1.0, 2.0), (3.0, 4.0), (5.0, 6.0)]
    mock_csm = [[1.0, 2.0], [3.0, 4.0]]
    mock_detect_motion = mocker.patch.object(
        csm,
        "_detect_motion_on_axis",
        return_value=(mock_stage_pos_list, mock_cam_pos_list),
    )
    mock_measure_axis = mocker.patch.object(
        csm,
        "_measure_axis_displacement",
        return_value=(mock_stage_pos_list, mock_cam_pos_list),
    )
    mock_fit_csm = mocker.patch.object(
        csm, "_fit_all_csm_runs", return_value=(np.array(mock_csm), 99)
    )
    mock_fit_csm = mocker.patch.object(
        csm._cam, "grab_as_array", return_value=(np.zeros([123, 456, 3]))
    )

    # Check not calibrated.
    assert csm.image_to_stage_displacement_matrix is None
    assert csm.image_resolution is None
    assert csm.last_cal_timestamp is None
    with pytest.raises(CSMUncalibratedError):
        csm.assert_calibration()

    csm.calibrate_xy()

    # Detect motion once on each axis
    assert mock_detect_motion.call_count == 2
    # Then measure 4 times on each acis
    assert mock_measure_axis.call_count == 8
    # Measure the y axis before x
    meas_kwargs = [call.kwargs for call in mock_measure_axis.call_args_list]
    assert [kwarg["axis"] for kwarg in meas_kwargs] == ["y"] * 4 + ["x"] * 4
    # As detect motion should have returned a starting x of 1 and final of 64, and a
    # starting y of 2 and a final y of 128, we expect their motions to be 63 and 126.
    sizes = [126, -126, 126, -126, 63, -63, 63, -63]
    assert [kwarg["step_size"] for kwarg in meas_kwargs] == sizes
    assert mock_fit_csm.call_count == 1

    # Check the calibrations were saved
    assert csm.image_to_stage_displacement_matrix == mock_csm
    assert csm.image_resolution == (123, 456)
    assert csm.assert_calibration() == mock_csm

    # Read the timestamp setting and check there is a corresponding file
    timestamp = csm.last_cal_timestamp
    assert os.path.isfile(os.path.join(csm._data_dir, f"csm_data_{timestamp}.json"))
    # Load the calibration with the property
    last_cal = csm.last_calibration
    assert isinstance(last_cal, dict)
    # Check the csm and backlash can be read back
    assert last_cal["csm_matrix"] == mock_csm
    assert last_cal["backlash"] == 99


def test_detect_motion_on_axis(mocker):
    """Check that detect motion makes the expected moves and calls."""
    # Don't settle as it takes too long.
    mocker.patch(
        "openflexure_microscope_server.things.camera_stage_mapping.SETTLING_TIME", 0.0
    )
    csm = create_thing_without_server(CameraStageMapper, mock_all_slots=True)
    csm._cam.grab_as_array.side_effect = lambda: RNG.normal(size=[2, 2])
    csm._stage.get_xyz_position.return_value = [123, 456, 789]

    mock_displacement = mocker.patch(
        "openflexure_microscope_server.things.camera_stage_mapping."
        "displacement_between_images",
        return_value=(0, 0),
    )

    # As the displacement is always 0 this should run until it errors
    with pytest.raises(MappingError):
        csm._detect_motion_on_axis("x", 65)

    # Check moves are exponential
    moves = [call.kwargs["x"] for call in csm._stage.move_relative.call_args_list]
    exp_moves = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384]
    assert moves == exp_moves

    # Check all comparison are to the initial image at this stage.
    # Cache images from first run
    first_im = mock_displacement.call_args_list[0].args[0]
    second_im = mock_displacement.call_args_list[0].args[1]
    for call in mock_displacement.call_args_list[1:]:
        assert np.array_equal(call.args[0], first_im)
        assert not np.array_equal(call.args[1], second_im)
        # Update second image to check it is changing
        second_im = call.args[1]

    # Redo but with incrementing offset
    offset_generator = incrementing_offset_generator()
    mock_displacement = mocker.patch(
        "openflexure_microscope_server.things.camera_stage_mapping."
        "displacement_between_images",
        side_effect=lambda _im1, _im2: next(offset_generator),
    )

    # Run again and it will complete without error
    stage_pos, cam_pos = csm._detect_motion_on_axis("x", 65)
    # Stage positiona are all the values set by the mock get_xyz_position
    assert all(pos == [123, 456, 789] for pos in stage_pos)
    # There are 8 values (7 moves)
    assert len(cam_pos) == 8
    # The offsets increase until greater than 65, and the are incrementing by 10
    assert cam_pos[-1] == (70.0, 70.0)
