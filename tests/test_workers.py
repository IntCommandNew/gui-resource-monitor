"""Tests for the background threads."""

import logging
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing
from pathlib import Path
from threading import Event

import pytest
from PySide6.QtGui import QImage
from pytestqt.qtbot import QtBot

from resource_monitor import workers
from resource_monitor.sample import Details, Sample, TopPrograms
from resource_monitor.storage import (
    HistoryReader,
    HistoryWriter,
    Interval,
    Series,
)
from resource_monitor.workers import (
    ExportThread,
    HistoryThread,
    SamplingThread,
)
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
            """Remember the values of one signal."""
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


class SlowReader:
    """A reader whose first query lasts until it is interrupted."""

    def __init__(self) -> None:
        """Create a reader that has not been used."""
        self.started = Event()
        self.interrupted = Event()
        self.starts: list[int] = []

    def read(self, start: int, end: int) -> Series:
        """Wait for the interruption, but answer all later queries."""
        self.starts.append(start)
        self.started.set()
        if len(self.starts) == 1:
            assert self.interrupted.wait(5)
            raise sqlite3.OperationalError("interrupted")
        return Series(1000, ())

    def interrupt(self) -> None:
        """End the query."""
        self.interrupted.set()

    def close(self) -> None:
        """Do nothing."""


class Answers:
    """Remembers the answers of a history thread."""

    def __init__(self, thread: HistoryThread) -> None:
        """Listen to both signals of the thread."""
        self.loaded: list[tuple[Interval, Series]] = []
        self.failed: list[tuple[Interval, str]] = []
        thread.loaded.connect(self._add_series)
        thread.failed.connect(self._add_problem)

    def _add_series(self, interval: Interval, series: Series) -> None:
        """Remember a series."""
        self.loaded.append((interval, series))

    def _add_problem(self, interval: Interval, problem: str) -> None:
        """Remember a problem."""
        self.failed.append((interval, problem))


HOUR = Interval(START, START + 3_600_000)
LATER_HOUR = Interval(HOUR.end, HOUR.end + 3_600_000)


@pytest.fixture
def reading(database: Path) -> Iterator[HistoryThread]:
    """Return a running thread, and stop it after the test."""
    thread = HistoryThread(database)
    thread.start()
    yield thread
    thread.stop()


class TestHistoryThread:
    """Tests for `HistoryThread`."""

    def test_given_samples_when_requesting_then_sends_them(
        self, qtbot: QtBot, database: Path, reading: HistoryThread
    ) -> None:
        """The answer names the interval that it belongs to."""
        with closing(HistoryWriter(database)) as writer:
            writer.add(make_sample(3))
        answers = Answers(reading)

        with qtbot.waitSignal(reading.loaded):
            reading.request(HOUR)

        interval, series = answers.loaded[0]
        assert interval == HOUR
        assert [point.timestamp for point in series.points] == [START + 3000]

    def test_given_no_database_when_requesting_then_is_empty(
        self, qtbot: QtBot, database: Path, reading: HistoryThread
    ) -> None:
        """A new user has no history, which is not an error."""
        answers = Answers(reading)

        with qtbot.waitSignal(reading.loaded):
            reading.request(HOUR)

        assert answers.loaded == [(HOUR, Series(1000, ()))]
        assert not database.exists()

    def test_given_damaged_database_when_requesting_then_says_why(
        self,
        qtbot: QtBot,
        database: Path,
        reading: HistoryThread,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The thread survives, and answers again after a repair."""
        database.parent.mkdir()
        database.write_bytes(b"damaged" * 1000)
        answers = Answers(reading)

        with qtbot.waitSignal(reading.failed):
            reading.request(HOUR)
        database.unlink()
        with qtbot.waitSignal(reading.loaded):
            reading.request(HOUR)

        problem = f"{database}: file is not a database"
        assert answers.failed == [(HOUR, problem)]
        assert caplog.messages == [f"Cannot read history from {problem}"]

    def test_given_slow_reading_when_requesting_then_only_new_one_counts(
        self,
        qtbot: QtBot,
        database: Path,
        reading: HistoryThread,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A new request ends the old one, which gets no answer."""
        reader = use_slow_reader(monkeypatch, database)
        answers = Answers(reading)
        reading.request(HOUR)
        assert reader.started.wait(5)

        with qtbot.waitSignal(reading.loaded):
            reading.request(LATER_HOUR)

        assert reader.starts == [HOUR.start, LATER_HOUR.start]
        assert answers.loaded == [(LATER_HOUR, Series(1000, ()))]
        assert answers.failed == []

    def test_given_slow_reading_when_stopping_then_ends_at_once(
        self, database: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Closing the window does not wait for a long query."""
        reader = use_slow_reader(monkeypatch, database)
        thread = HistoryThread(database)
        thread.start()
        thread.request(HOUR)
        assert reader.started.wait(5)

        thread.stop()

        assert thread.isFinished()
        assert reader.interrupted.is_set()


def use_slow_reader(
    monkeypatch: pytest.MonkeyPatch, database: Path
) -> SlowReader:
    """Let the thread find a database that is slow to read."""
    database.parent.mkdir()
    database.touch()
    reader = SlowReader()

    def open_reader(path: Path) -> SlowReader:
        """Return the slow reader for any path."""
        return reader

    monkeypatch.setattr(workers, "HistoryReader", open_reader)
    return reader


def make_image() -> QImage:
    """Return a small black image."""
    image = QImage(4, 4, QImage.Format.Format_RGB32)
    image.fill(0)
    return image


class TestExportThread:
    """Tests for `ExportThread`."""

    def test_given_image_when_running_then_saves_file(
        self, qtbot: QtBot, tmp_path: Path
    ) -> None:
        """The real thread saves the file, then ends."""
        path = tmp_path / "a.jpg"
        thread = ExportThread(make_image(), path)

        with qtbot.waitSignal(thread.finished):
            thread.start()

        assert thread.wait(5000)
        assert thread.problem is None
        assert path.read_bytes().startswith(b"\xff\xd8\xff")

    def test_given_missing_folder_when_running_then_keeps_reason(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The failure is also in the log."""
        path = tmp_path / "missing" / "a.jpg"
        thread = ExportThread(make_image(), path)

        thread.run()

        assert thread.problem
        assert thread.problem in caplog.text

    def test_given_unexpected_error_when_running_then_has_problem(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An error that nobody foresaw never looks like success."""

        def fail(page: QImage, path: Path) -> None:
            """Fail in an unusual way."""
            raise MemoryError

        monkeypatch.setattr(workers, "save_page", fail)
        thread = ExportThread(make_image(), tmp_path / "a.jpg")

        with pytest.raises(MemoryError):
            thread.run()

        assert thread.problem == "The export did not finish."
