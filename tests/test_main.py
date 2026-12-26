"""Tests for the loop that prints metrics."""

import io
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace

import pytest

from resource_monitor import __main__ as app
from resource_monitor.sample import (
    Details,
    ProgramUsage,
    Sample,
    TopPrograms,
)

GIB = 1024**3
TIME = datetime(2026, 1, 31, 14, 5, 9)
SAMPLE = Sample(
    timestamp=int(TIME.timestamp() * 1000),
    cpu_percent=12.34,
    memory_percent=50.0,
    swap_percent=1.0,
    disk_percent=75.0,
    disk_read_rate=1536.0,
    disk_write_rate=0.0,
    network_sent_rate=100.0,
    network_received_rate=2.5 * 1024**2,
    battery_percent=80,
)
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
PROGRAM = ProgramUsage("app.exe", 3, 7.5, 200 * 1024**2)
TOP = TopPrograms(by_cpu=(PROGRAM,), by_memory=(PROGRAM,))


class FakeRun:
    """A clock and data source for running the loop without waiting."""

    def __init__(self) -> None:
        """Start the clock at zero."""
        self.clock = 0.0
        self.stop_at = 4.5
        self.sample_times: list[float] = []
        self.program_times: list[float] = []
        self.reading_times: list[float] = []

    def sleep(
        self, seconds: float
    ) -> None:
        """Move the clock, and press Ctrl+C when the time is up."""
        assert seconds >= 0
        self.clock += seconds
        if self.clock > self.stop_at:
            raise KeyboardInterrupt

    def collect(self) -> tuple[Sample, Details]:
        """Return a sample, and take the time set for the reading."""
        self.sample_times.append(self.clock)
        if self.reading_times:
            self.clock += self.reading_times.pop(0)
        return SAMPLE, DETAILS

    def update(self) -> TopPrograms:
        """Return the top programs."""
        self.program_times.append(self.clock)
        return TOP


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> FakeRun:
    """Connect the loop to a fake clock and data source."""
    fake = FakeRun()
    monkeypatch.setattr(app, "Collector", lambda: fake)
    monkeypatch.setattr(app, "ProgramTracker", lambda: fake)
    monkeypatch.setattr(
        app,
        "time",
        SimpleNamespace(monotonic=lambda: fake.clock, sleep=fake.sleep),
    )
    return fake


class TestMain:
    """Tests for `main`."""

    def test_given_running_loop_when_pressing_ctrl_c_then_ends_with_message(
        self, run: FakeRun, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Ctrl+C ends the loop with a message instead of an error."""
        app.main()

        assert run.sample_times == [1, 2, 3, 4]
        assert run.program_times == [2, 4]
        output = capsys.readouterr().out
        assert output.count("14:05:09") == 4
        assert output.count("Top programs by CPU") == 2
        assert output.endswith("Stopped with 4 samples in memory.\n")

    def test_given_slow_readings_when_running_then_samples_stay_on_time(
        self, run: FakeRun
    ) -> None:
        """Samples stay on whole seconds although readings take time."""
        run.reading_times = [0.25] * 4

        app.main()

        assert run.sample_times == pytest.approx([1, 2, 3, 4])

    def test_given_long_delay_when_running_then_skips_missed_intervals(
        self, run: FakeRun
    ) -> None:
        """After a long delay, the loop does not rush to catch up."""
        run.stop_at = 6.5
        run.reading_times = [3.5]

        app.main()

        assert run.sample_times == [1, 5, 6]

    def test_given_startup_when_pressing_ctrl_c_then_ends_with_message(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Stopping before the first sample works too."""

        def interrupt() -> None:
            raise KeyboardInterrupt

        monkeypatch.setattr(app, "Collector", interrupt)

        app.main()

        assert "Stopped with 0 samples" in capsys.readouterr().out

    def test_given_unprintable_name_when_printing_then_replaces_characters(
        self, run: FakeRun, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Characters that the output lacks are replaced."""
        program = replace(PROGRAM, name="\u4e2d.exe")
        top = TopPrograms(by_cpu=(program,), by_memory=(program,))
        monkeypatch.setattr(run, "update", lambda: top)
        raw = io.BytesIO()
        output = io.TextIOWrapper(raw, encoding="cp1252")
        monkeypatch.setattr(app.sys, "stdout", output)

        app.main()

        output.flush()
        assert b"?.exe (3)" in raw.getvalue()


class TestFormatMetrics:
    """Tests for `format_metrics`."""

    def test_given_all_values_when_formatting_then_shows_units(
        self,
    ) -> None:
        """Every value appears with its unit."""
        text = app.format_metrics(SAMPLE, DETAILS)

        assert text.splitlines() == [
            "",
            "14:05:09  up 1 d 2 h 3 min",
            "  CPU         12.3%  (cores: 5 20)",
            "  Memory      50.0%  (8.0 GB of 16.0 GB)",
            "  Page file    1.0%  (0 B of 1.0 GB)",
            "  Disk        75.0%  (1.0 GB free of 2.0 TB)",
            "             read 1.5 KB/s, write 0 B/s",
            "  Network    sent 100 B/s, received 2.5 MB/s",
            "             since start: sent 2.0 KB, received 1.0 GB",
            "  Battery     80.0%, plugged in",
        ]

    def test_given_missing_values_when_formatting_then_marks_them(
        self,
    ) -> None:
        """Values that could not be read are marked."""
        sample = Sample(SAMPLE.timestamp, *[None] * 9)
        details = Details(*[None] * 11)

        text = app.format_metrics(sample, details)

        assert text.count("n/a") == 19
        assert "0.0" not in text

    def test_given_unplugged_computer_when_formatting_then_says_so(
        self,
    ) -> None:
        """The output says when the computer is not plugged in."""
        details = replace(DETAILS, power_plugged=False)

        text = app.format_metrics(SAMPLE, details)

        assert "80.0%, on battery" in text


class TestFormatPrograms:
    """Tests for `format_programs`."""

    def test_given_programs_when_formatting_then_shows_their_values(
        self,
    ) -> None:
        """Both lists show the name, process count, CPU, and memory."""
        lines = app.format_programs(TOP).splitlines()

        assert lines[0] == "  Top programs by CPU"
        assert lines[2] == "  Top programs by memory"
        assert lines[1].split() == ["app.exe", "(3)", "7.5%", "200.0", "MB"]
        assert lines[3] == lines[1]

    def test_given_no_programs_when_formatting_then_says_so(
        self,
    ) -> None:
        """The output says when the program list is missing."""
        text = app.format_programs(None)

        assert "not available" in text
