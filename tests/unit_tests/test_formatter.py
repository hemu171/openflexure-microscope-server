"""Unit tests for string formatting functions."""

import pytest

from openflexure_microscope_server.formatter import format_duration


@pytest.mark.parametrize(
    ("duration", "decimal_places", "expected"),
    [
        (5, 0, "5s"),
        (5.123, 0, "5s"),
        (5.123, 1, "5.1s"),
        (5.123, 2, "5.12s"),
        (65.123, 0, "1m 5s"),
        (65.123, 1, "1m 5.1s"),
        (3665.123, 0, "1h 1m 5s"),
        (3665.123, 2, "1h 1m 5.12s"),
    ],
)
def test_format_duration(duration, decimal_places, expected):
    """Format durations as hours, minutes and seconds with the requested precision."""
    assert format_duration(duration, decimal_places) == expected
