"""Tests for the sampling thread."""

import logging
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest
from pytestqt.qtbot import QtBot

from resource_monitor import workers
from resource_monitor.sample import Details, Sample, TopPrograms
from resource_monitor.storage import HistoryReader
from resource_monitor.workers import SamplingThread
from tests.samples import DETAILS, START, TOP, make_sample


class FakeRun:
    """A clock, stop signal, and data source that never really wait."""

    def __init__(self) -> None:
        """Start the clock at zero."""
        self.clock = 0.0
        self.stop_at = 4.5
        self.sample_times: list[float] = []
        self.program_times: list[float] = []
        self.reading_times: list[float] = []
        self.actions: dict[int, Callable[[], object]] = {}

    def monotonic(self) -> float:
        """Return the time of the fake clock."""
        return self.clock

    def wait(self, seconds: float) -> bool:
        """Move the clock, and return whether the time is up."""
        assert seconds >= 0
        self.clock += seconds
        return self.clock > self.stop_at

    def collect(self) -> tuple[Sample, Details]:
        """Return a sample, and take the time set for the reading.

        An action set for the sample with that number runs first.
        """
        self.sample_times.append(self.clock)
        self.actions.get(len(self.sample_times), lambda: None)()
        if self.reading_times:
            self.clock += self.reading_times.pop(0)
        return make_sample(len(self.sample_times)), DETAILS

    def update(self) -> TopPrograms:
        """Return the top programs."""
        self.program_times.append(self.clock)
        return TOP


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeRun:
    """Connect the thread's work to a fake clock and data source."""
    run = FakeRun()
    monkeypatch.setattr(workers, "Collector", lambda: run)
    monkeypatch.setattr(workers, "ProgramTracker", lambda: run)
    monkeypatch.setattr(workers, "Event", lambda: run)
    monkeypatch.setattr(workers, "time", run)
    return run


@pytest.fixture
def database(tmp_path: Path) -> Path:
    """Return the path of a database that does not exist yet."""
    return tmp_path / "data" / "history.db"


def saved_seconds(database: Path) -> list[int]:
    """Return when each saved sample was taken, from the start."""
    with closing(HistoryReader(database)) as reader:
        points = reader.read(START, START + 60_000).points
    return [(point.timestamp - START) // 1000 for point in points]


class TestSamplingThread:
    """Tests for `SamplingThread`."""

    def test_given_start_when_running_then_samples_every_second(
        self, fake: FakeRun, database: Path
    ) -> None:
        """Samples are taken every second, programs every two."""
        SamplingThread(database).run()

        assert fake.sample_times == [1, 2, 3, 4]
        assert fake.program_times == [2, 4]

    def test_given_slow_readings_when_running_then_samples_stay_on_time(
        self, fake: FakeRun, database: Path
    ) -> None:
        """Samples stay on whole seconds although readings take time."""
        fake.reading_times = [0.25] * 4

        SamplingThread(database).run()

        assert fake.sample_times == pytest.approx([1, 2, 3, 4])

    def test_given_long_delay_when_running_then_skips_missed_intervals(
        self, fake: FakeRun, database: Path
    ) -> None:
        """After a long delay, the thread does not rush to catch up."""
        fake.stop_at = 6.5
        fake.reading_times = [3.5]

        SamplingThread(database).run()

        assert fake.sample_times == [1, 5, 6]

    def test_given_receivers_when_running_then_sends_all_values(
        self, fake: FakeRun, database: Path
    ) -> None:
        """The signals carry the sample, the details, and programs."""
        received: list[object] = []

        def receive(sample: Sample, details: Details) -> None:
            received.append((sample, details))

        thread = SamplingThread(database)
        thread.sampled.connect(receive)
        thread.programs_updated.connect(received.append)
        fake.stop_at = 2.5

        thread.run()

        assert received == [
            (make_sample(1), DETAILS),
            (make_sample(2), DETAILS),
            TOP,
        ]

    def test_given_running_thread_when_stopping_then_it_ends_at_once(
        self, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, database: Path
    ) -> None:
        """A real thread sends real samples and stops when told to."""
        monkeypatch.setattr(workers, "SAMPLE_INTERVAL", 0.05)
        thread = SamplingThread(database)

        with qtbot.waitSignal(thread.programs_updated, timeout=10_000):
            thread.start()
        monkeypatch.setattr(workers, "SAMPLE_INTERVAL", 60.0)
        thread.stop()

        assert thread.isFinished()
        assert database.exists()

    def test_given_samples_when_running_then_saves_them(
        self, fake: FakeRun, database: Path
    ) -> None:
        """Every sample is in the database afterwards."""
        SamplingThread(database).run()

        assert saved_seconds(database) == [1, 2, 3, 4]

    def test_given_ended_thread_when_deleting_database_then_works(
        self, fake: FakeRun, database: Path
    ) -> None:
        """The thread does not leave the file or its log open."""
        SamplingThread(database).run()

        assert [file.name for file in database.parent.iterdir()] == [
            "history.db"
        ]
        database.unlink()

    def test_given_damaged_database_when_running_then_sampling_continues(
        self,
        fake: FakeRun,
        database: Path,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The problem is reported and logged once, with the file."""
        database.parent.mkdir()
        database.write_bytes(b"not a database" * 100)
        problems: list[str] = []
        thread = SamplingThread(database)
        thread.saving_changed.connect(problems.append)

        thread.run()

        assert fake.sample_times == [1, 2, 3, 4]
        assert problems == [f"{database}: file is not a database"]
        assert len(caplog.records) == 1

    def test_given_locked_database_when_released_then_saves_again(
        self,
        fake: FakeRun,
        database: Path,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Saving recovers by itself, and says so."""
        caplog.set_level(logging.INFO)
        problems: list[str] = []
        thread = SamplingThread(database)
        thread.saving_changed.connect(problems.append)
        database.parent.mkdir()
        with closing(sqlite3.connect(database)) as other:
            fake.actions = {
                2: lambda: other.execute("BEGIN IMMEDIATE"),
                3: other.rollback,
            }

            thread.run()

        assert saved_seconds(database) == [1, 3, 4]
        assert problems == [f"{database}: database is locked", ""]
        assert caplog.messages[-1] == "Saving samples works again"

    def test_given_working_database_when_running_then_reports_nothing(
        self, fake: FakeRun, database: Path
    ) -> None:
        """The window only hears about changes."""
        problems: list[str] = []
        thread = SamplingThread(database)
        thread.saving_changed.connect(problems.append)

        thread.run()

        assert problems == []
