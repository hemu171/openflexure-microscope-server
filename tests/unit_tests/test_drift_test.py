"""Module contains unit tests for drift_test."""

import src.openflexure_microscope_server.things.drift_test as dt


def test_generate_random_step_sizes():
    """Check that the random step sizes generated are within expected limits."""
    mock_dict = dt._generate_random_step_sizes([100, 200], [100, 200])
    assert -200 < mock_dict["x"] < 200
    assert -200 < mock_dict["y"] < 200
