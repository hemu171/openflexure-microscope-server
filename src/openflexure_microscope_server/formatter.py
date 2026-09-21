"""String formatting operations that are or may be required in multiple locations."""


def format_duration(duration: float, decimal_places: int = 0) -> str:
    """Format duration in seconds into hrs mins seconds.

    :param duration: The duration in seconds
    :param decimal_places: The number of decimal places to format seconds to.

    :return: The formatted string.
    """
    zero_threshold = 0.5 * 10 ** (-decimal_places)

    if abs(duration) < zero_threshold:
        duration = 0

    hours, remainder = divmod(duration, 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours:
        return f"{int(hours)}h {int(minutes)}m {seconds:.{decimal_places}f}s"
    if minutes:
        return f"{int(minutes)}m {seconds:.{decimal_places}f}s"
    return f"{seconds:.{decimal_places}f}s"
