"""Unit testing for accuracy and repeatability test."""

import numpy as np
from PIL import Image

import openflexure_microscope_server.things.accrep_test as act


def test_compare_start_pos():
    """Check that the dataclass has the correct data appended to it."""
    mock_image1 = np.array(Image.open("test_image1.jpeg"))
    mock_image2 = np.array(Image.open("test_image2.jpeg"))
    mock_data = act.AccRepTracker()
    act._compare_start_pos(image1=mock_image1, image2=mock_image2, data=mock_data)
    mock_dif = np.array([3.341521894315466, 190.20912532179923])

    print(mock_data.start_difs[0])

    assert len(mock_data.start_difs) == 1
    for i in range(2):
        assert mock_data.start_difs[0][i] == mock_dif[i]


def test_accreptracker_init():
    """Check initialisation of data tracker class."""
    mock_object = act.AccRepTracker()
    assert mock_object.stage_coords == []
    assert mock_object.pixels == []
    assert mock_object.start_difs == []


def test_measure():
    """Check measure method of data tracker class assigns values correctly."""
    mock_object = act.AccRepTracker()
    test_arr = [{"x": 123, "y": 123, "z": 123}, [12.3, 12.3]]
    mock_object.measure(test_arr[0], test_arr[1])
    assert len(mock_object.stage_coords) == 1
    assert len(mock_object.pixels) == 1


def test_save_start_diffs():
    """Check save_start_diffs method of data tracker class assigns value correctly."""
    mock_object = act.AccRepTracker()
    test_diff = [12.3, 12.3]
    mock_object.save_start_diffs(test_diff)
    assert len(mock_object.start_difs) == 1


def test_backlash_move():
    """Check that the dictionary returns 200 multiplied by the direction of the move."""
    expected_result = {"x": -200, "y": 200}
    mock_move = [-123, 123]

    mock_dict = act._backlash_move(x_move=mock_move[0], y_move=mock_move[1])

    assert expected_result == mock_dict
