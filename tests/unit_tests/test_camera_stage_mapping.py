"""Test camera stage mapping."""

import os

import numpy as np
import pytest

from openflexure_microscope_server.things.camera.simulation import SimulatedCamera
from openflexure_microscope_server.things.camera_stage_mapping import (
    CameraStageMapper,
    CSMUncalibratedError,
)
from openflexure_microscope_server.things.stage.dummy import DummyStage

from ..shared_utils.lt_test_utils import LabThingsTestEnv


@pytest.fixture
def test_env(mocker) -> LabThingsTestEnv:
    """Yield a test environment with the Simulated Camera, Dummy Stage, and CSM."""
    thing_conf = {
        "camera": SimulatedCamera,
        "stage": DummyStage,
        "camera_stage_mapping": CameraStageMapper,
    }

    def incrementing_position_generator():
        """Generate an incrementing position."""
        i = 0
        while True:
            yield {"x": i, "y": i, "z": i}
            i += 1

    position_generator = incrementing_position_generator()
    mock_pos = mocker.PropertyMock(side_effect=lambda: next(position_generator))
    mocker.patch.object(DummyStage, "position", mock_pos)

    with LabThingsTestEnv(things=thing_conf) as env:
        yield env


@pytest.fixture
def csm(test_env) -> LabThingsTestEnv:
    """Return a CameraStageMapper in the test env."""
    return test_env.get_thing_by_type(CameraStageMapper)


def test_top_level_calibration_calls(csm, mocker):
    """Test the internal calibration functions are called by the top level action."""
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
