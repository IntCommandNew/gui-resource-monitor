"""Print live metrics until Ctrl+C is pressed.

Start it with `python -m resource_monitor`.
"""

import io
import sys
import time
from datetime import datetime
from typing import cast

from resource_monitor.collector import Collector
from resource_monitor.history import History
from resource_monitor.processes import ProgramTracker
from resource_monitor.sample import (
    Details,
    ProgramUsage,
    Sample,
    TopPrograms,
)

SAMPLE_INTERVAL = 1.0
SAMPLES_PER_PROGRAM_UPDATE = 2

_MISSING = "n/a"


def main() -> None:
    """Collect and print metrics until the user presses Ctrl+C."""
    # A program name can contain characters that the output lacks.
    cast(io.TextIOWrapper, sys.stdout).reconfigure(errors="replace")
    history = History()
    print("Collecting system metrics. Press Ctrl+C to stop.")
    try:
        _run(history)
    except KeyboardInterrupt:
        print(f"\nStopped with {len(history)} samples in memory.")


def _run(history: History) -> None:
    """Take a sample at every interval, without ever returning."""
    collector = Collector()
    tracker = ProgramTracker()
    start = time.monotonic()
    interval_number = 0
    sample_count = 0
    while True:
        # Counting from the start keeps small delays from adding up.
        # Intervals that have already passed are skipped.
        passed = int((time.monotonic() - start) / SAMPLE_INTERVAL)
        interval_number = max(interval_number, passed) + 1
        due = start + interval_number * SAMPLE_INTERVAL
        time.sleep(max(0.0, due - time.monotonic()))

        sample, details = collector.collect()
        history.add(sample)
        sample_count += 1
        print(format_metrics(sample, details), flush=True)
        if sample_count % SAMPLES_PER_PROGRAM_UPDATE == 0:
            print(format_programs(tracker.update()), flush=True)


def format_metrics(sample: Sample, details: Details) -> str:
    """Return the metrics as text, with the time in local time."""
    local_time = datetime.fromtimestamp(sample.timestamp / 1000)
    if details.core_percents is None:
        cores = _MISSING
    else:
        cores = " ".join(f"{core:.0f}" for core in details.core_percents)
    power = {True: ", plugged in", False: ", on battery", None: ""}
    return "\n".join(
        (
            f"\n{local_time:%H:%M:%S}  up {_format_uptime(details.uptime)}",
            f"  CPU        {_format_percent(sample.cpu_percent)}"
            f"  (cores: {cores})",
            f"  Memory     {_format_percent(sample.memory_percent)}"
            f"  ({_format_bytes(details.memory_used)} of"
            f" {_format_bytes(details.memory_total)})",
            f"  Page file  {_format_percent(sample.swap_percent)}"
            f"  ({_format_bytes(details.swap_used)} of"
            f" {_format_bytes(details.swap_total)})",
            f"  Disk       {_format_percent(sample.disk_percent)}"
            f"  ({_format_bytes(details.disk_free)} free of"
            f" {_format_bytes(details.disk_total)})",
            f"             read {_format_bytes(sample.disk_read_rate)}/s,"
            f" write {_format_bytes(sample.disk_write_rate)}/s",
            f"  Network    sent {_format_bytes(sample.network_sent_rate)}/s,"
            f" received {_format_bytes(sample.network_received_rate)}/s",
            f"             since start: sent"
            f" {_format_bytes(details.network_sent_total)}, received"
            f" {_format_bytes(details.network_received_total)}",
            f"  Battery    {_format_percent(sample.battery_percent)}"
            f"{power[details.power_plugged]}",
        )
    )


def format_programs(top: TopPrograms | None) -> str:
    """Return the top programs as text, or say that there are none."""
    if top is None:
        return "  Top programs are not available."
    return "\n".join(
        (
            "  Top programs by CPU",
            *map(_format_program, top.by_cpu),
            "  Top programs by memory",
            *map(_format_program, top.by_memory),
        )
    )


def _format_program(program: ProgramUsage) -> str:
    """Return one line about a program."""
    name = f"{program.name} ({program.process_count})"
    return (
        f"    {name:<40} {_format_percent(program.cpu_percent)}"
        f"  {_format_bytes(program.memory_bytes):>10}"
    )


def _format_percent(value: float | None) -> str:
    """Return a percentage with one decimal and a fixed width."""
    return f"{_MISSING:>6}" if value is None else f"{value:5.1f}%"


def _format_bytes(value: float | None) -> str:
    """Return a size in the largest unit that keeps it above 1."""
    if value is None:
        return _MISSING
    if value < 1024:
        return f"{value:.0f} B"
    for unit in ("KB", "MB", "GB"):
        value /= 1024
        if value < 1024:
            return f"{value:.1f} {unit}"
    return f"{value / 1024:.1f} TB"


def _format_uptime(seconds: float | None) -> str:
    """Return a duration in days, hours, and minutes."""
    if seconds is None:
        return _MISSING
    hours, minutes = divmod(int(seconds) // 60, 60)
    days, hours = divmod(hours, 24)
    return f"{days} d {hours} h {minutes} min"


if __name__ == "__main__":
    main()
