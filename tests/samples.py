"""Values and helpers that several test files use."""

from PySide6.QtWidgets import QLabel, QWidget

from resource_monitor.sample import (
    Details,
    ProgramUsage,
    Sample,
    TopPrograms,
)
from resource_monitor.storage import METRICS, MetricSummary, Point, Series

GIB = 1024**3
MIB = 1024**2
START = 1_800_000_000_000

DETAILS = Details(
    core_percents=(5.0, 20.0),
    memory_used=8 * GIB,
    memory_total=16 * GIB,
    swap_used=0,
    swap_total=GIB,
    disk_free=GIB,
    disk_total=2048 * GIB,
    network_sent_total=2048,
    network_received_total=GIB,
    power_plugged=True,
    uptime=93_784.0,
)
NO_DETAILS = Details(*[None] * 11)
PROGRAM = ProgramUsage("app.exe", 3, 7.5, 200 * MIB)
OTHER_PROGRAM = ProgramUsage("other.exe", 1, 0.0, 900 * MIB)
TOP = TopPrograms(by_cpu=(PROGRAM,), by_memory=(OTHER_PROGRAM, PROGRAM))


def make_sample(second: int = 0, cpu: float | None = 12.0) -> Sample:
    """Return a sample taken that many seconds after the start."""
    return Sample(
        timestamp=START + second * 1000,
        cpu_percent=cpu,
        memory_percent=50.0,
        swap_percent=1.0,
        disk_percent=75.0,
        disk_read_rate=1536.0,
        disk_write_rate=0.0,
        network_sent_rate=100.0,
        network_received_rate=2.5 * MIB,
        battery_percent=80.0,
    )


def make_missing_sample(second: int = 0) -> Sample:
    """Return a sample in which no metric could be read."""
    return Sample(START + second * 1000, *[None] * 9)


def texts(widget: QWidget) -> list[str]:
    """Return the text of every label that is not empty."""
    labels = widget.findChildren(QLabel)
    return [label.text() for label in labels if label.text()]


def make_series(
    *values: float | None, width: int = 1000, spread: float = 0.0
) -> Series:
    """Return a series with one point after the other from the start.

    Every metric has the given average, and a lowest and highest value
    that are the spread away from it. None makes a point without values.
    """
    return Series(
        width,
        tuple(
            make_point(index * width, value, spread)
            for index, value in enumerate(values)
        ),
    )


def make_point(
    offset: int, value: float | None, spread: float = 0.0
) -> Point:
    """Return a point that many milliseconds after the start."""
    summary = MetricSummary(None, None, None, 0)
    if value is not None:
        summary = MetricSummary(value, value - spread, value + spread, 1)
    return Point(START + offset, dict.fromkeys(METRICS, summary))
