"""Turn values into the text that the window shows.

A value that could not be read is None and is shown as "n/a".
"""

from datetime import datetime

MISSING = "n/a"


def format_percent(value: float | None, decimals: int = 0) -> str:
    """Return a percentage."""
    return MISSING if value is None else f"{value:.{decimals}f}%"


def format_bytes(value: float | None) -> str:
    """Return a size with at most three digits before the unit."""
    if value is None:
        return MISSING
    if round(value) < 1000:
        return f"{value:.0f} B"
    for unit in ("KB", "MB", "GB"):
        value /= 1024
        if round(value, 1) < 100:
            return f"{value:.1f} {unit}"
        if round(value) < 1000:
            return f"{value:.0f} {unit}"
    return f"{value / 1024:.1f} TB"


def format_rate(value: float | None) -> str:
    """Return a number of bytes per second."""
    return MISSING if value is None else f"{format_bytes(value)}/s"


def format_duration(seconds: float | None) -> str:
    """Return a duration in days, hours, and minutes."""
    if seconds is None:
        return MISSING
    hours, minutes = divmod(int(seconds) // 60, 60)
    days, hours = divmod(hours, 24)
    return f"{days} d {hours} h {minutes} min"


def format_age(seconds: int) -> str:
    """Return how long ago something was, such as "1 min 5 s ago"."""
    if seconds == 0:
        return "Now"
    minutes, seconds = divmod(seconds, 60)
    if minutes == 0:
        return f"{seconds} s ago"
    if seconds == 0:
        return f"{minutes} min ago"
    return f"{minutes} min {seconds} s ago"


def format_time(timestamp: int) -> str:
    """Return the local time of a timestamp in milliseconds."""
    return f"{datetime.fromtimestamp(timestamp / 1000):%H:%M:%S}"
