"""Tests for the database of past samples."""

import sqlite3
import threading
from collections.abc import Callable, Generator, Iterable, Iterator
from contextlib import closing, contextmanager
from dataclasses import replace
from pathlib import Path

import pytest

from resource_monitor.sample import Sample
from resource_monitor.storage import (
    DAY,
    HOUR,
    MAX_DELETED_AT_ONCE,
    METRICS,
    MINUTE,
    SECOND,
    HistoryReader,
    HistoryWriter,
    MetricSummary,
    Point,
    Series,
)
from tests.samples import (
    START,
    make_missing_sample,
    make_sample,
    make_series,
)

type Save = Callable[[Iterable[Sample]], None]

UNKNOWN = MetricSummary(None, None, None, 0)
SUMMARY_START = START - START % MINUTE
HOUR_START = START - START % HOUR


def at(timestamp: int, cpu: float | None = 12.0) -> Sample:
    """Return a sample taken at that time."""
    return replace(make_sample(cpu=cpu), timestamp=timestamp)


def single(value: float) -> MetricSummary:
    """Return the summary of one value."""
    return MetricSummary(value, value, value, 1)


def timestamps(series: Series) -> list[int]:
    """Return the time of each point."""
    return [point.timestamp for point in series.points]


def cpu_values(series: Series) -> list[MetricSummary]:
    """Return the CPU load of each point."""
    return [point.metrics["cpu_percent"] for point in series.points]


def count_rows(path: Path, table: str) -> int:
    """Return the number of rows in a table."""
    with closing(sqlite3.connect(path)) as connection:
        query = f"SELECT count(*) FROM {table}"
        return connection.execute(query).fetchone()[0]


def change(path: Path, statement: str) -> None:
    """Change the database without the app."""
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(statement)


@contextmanager
def interruptions(reader: HistoryReader) -> Generator[None]:
    """Interrupt the reader again and again from another thread.

    A single interruption could come between two queries.
    """
    done = threading.Event()

    def interrupt() -> None:
        """Interrupt every millisecond until the end."""
        while not done.wait(0.001):
            reader.interrupt()

    thread = threading.Thread(target=interrupt)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def read_often(reader: HistoryReader) -> None:
    """Read the same interval many times, for several seconds."""
    for _ in range(100_000):
        reader.read(START, START + DAY)


@pytest.fixture
def path(tmp_path: Path) -> Path:
    """Return the path of a database that does not exist yet."""
    return tmp_path / "new folder" / "history #1.db"


@pytest.fixture
def save(path: Path) -> Save:
    """Return a function that opens the database and saves samples."""

    def save_all(samples: Iterable[Sample]) -> None:
        """Save the samples, and close the database."""
        with closing(HistoryWriter(path)) as writer:
            for sample in samples:
                writer.add(sample)

    return save_all


@pytest.fixture
def reader(path: Path, save: Save) -> Iterator[HistoryReader]:
    """Return a reader of a database that has no samples yet."""
    save([])
    with closing(HistoryReader(path)) as reader:
        yield reader


class TestHistoryWriter:
    """Tests for `HistoryWriter`."""

    def test_given_closed_database_when_opening_again_then_keeps_samples(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Samples from before a restart stay."""
        save([make_sample(0)])

        save([make_sample(5)])

        series = reader.read(START, START + MINUTE)
        assert timestamps(series) == [START, START + 5 * SECOND]

    def test_given_same_time_when_adding_then_newer_sample_wins(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """A clock that was set back does not stop the saving."""
        save([make_sample(0, cpu=10.0), make_sample(0, cpu=30.0)])

        series = reader.read(START, START + MINUTE)

        assert cpu_values(series) == [single(30.0)]

    def test_given_old_samples_when_adding_then_deletes_only_them(
        self, save: Save, path: Path, reader: HistoryReader
    ) -> None:
        """Samples of exactly the kept age stay."""
        save([at(START - 1), at(START)])

        save([at(START + 30 * DAY)])

        assert count_rows(path, "samples") == 2
        assert timestamps(reader.read(START, START + MINUTE)) == [START]

    def test_given_deleted_samples_when_reading_then_summaries_remain(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Older intervals are still known by the minute."""
        save([at(SUMMARY_START, cpu=10.0), at(SUMMARY_START + 1, cpu=30.0)])
        save([at(SUMMARY_START + 30 * DAY + MINUTE)])

        series = reader.read(SUMMARY_START + 1, SUMMARY_START + MINUTE)

        assert timestamps(series) == [SUMMARY_START]
        assert cpu_values(series) == [MetricSummary(20.0, 10.0, 30.0, 2)]

    @pytest.mark.parametrize(
        ("table", "length"),
        [("minute_summaries", MINUTE), ("hour_summaries", HOUR)],
    )
    def test_given_old_summaries_when_adding_then_deletes_only_them(
        self, save: Save, path: Path, table: str, length: int
    ) -> None:
        """Summaries of exactly the kept age stay."""
        save([at(HOUR_START - length), at(HOUR_START)])

        save([at(HOUR_START + 365 * DAY)])

        assert count_rows(path, table) == 2

    def test_given_older_version_when_opening_then_adds_hours(
        self, save: Save, path: Path, reader: HistoryReader
    ) -> None:
        """Databases from before the summaries of hours get them."""
        times = [HOUR_START, HOUR_START + MINUTE, HOUR_START + HOUR]
        save(at(time) for time in times)
        change(path, "DROP TABLE hour_summaries")

        save([])

        series = reader.read(HOUR_START, HOUR_START + 61 * DAY)
        assert count_rows(path, "hour_summaries") == 2
        assert cpu_values(series) == [MetricSummary(12.0, 12.0, 12.0, 3)]

    def test_given_missing_hours_when_opening_then_completes_them(
        self, save: Save, path: Path, reader: HistoryReader
    ) -> None:
        """An older version saves minutes, but leaves out the hours."""
        save([at(HOUR_START, cpu=10.0)])
        change(path, "CREATE TABLE earlier AS SELECT * FROM hour_summaries")
        save([at(HOUR_START + MINUTE, 30.0), at(HOUR_START + HOUR, 50.0)])
        change(path, "DELETE FROM hour_summaries")
        change(path, "INSERT INTO hour_summaries SELECT * FROM earlier")

        save([])

        series = reader.read(HOUR_START, HOUR_START + 61 * DAY)
        assert cpu_values(series) == [MetricSummary(30.0, 10.0, 50.0, 3)]

    def test_given_many_old_samples_when_adding_then_deletes_in_steps(
        self, save: Save, path: Path
    ) -> None:
        """One sample never has to wait for a very long deletion."""
        save(at(START + index) for index in range(MAX_DELETED_AT_ONCE + 5))

        save([at(START + 60 * DAY)])

        assert count_rows(path, "samples") == 6

    def test_given_locked_database_when_adding_then_fails_unchanged(
        self, path: Path, reader: HistoryReader
    ) -> None:
        """A failed sample leaves nothing, and later ones work."""
        with closing(HistoryWriter(path)) as writer:
            with closing(sqlite3.connect(path)) as other:
                other.execute("BEGIN IMMEDIATE")
                with pytest.raises(sqlite3.OperationalError, match="locked"):
                    writer.add(make_sample(0))
            writer.add(make_sample(1))

        series = reader.read(START, START + MINUTE)

        assert timestamps(series) == [START + SECOND]

    def test_given_busy_reader_when_adding_then_does_not_wait(
        self, path: Path, reader: HistoryReader
    ) -> None:
        """Reading a long interval does not stop the saving."""
        with (
            closing(HistoryWriter(path)) as writer,
            closing(sqlite3.connect(path)) as busy,
        ):
            writer.add(make_sample(0))
            busy.execute("BEGIN")
            busy.execute("SELECT * FROM samples").fetchall()

            writer.add(make_sample(1))

        assert count_rows(path, "samples") == 2

    def test_given_damaged_file_when_opening_then_fails_and_keeps_it(
        self, path: Path
    ) -> None:
        """The file is not replaced, and is not left open."""
        content = b"not a database" * 100
        path.parent.mkdir()
        path.write_bytes(content)

        with pytest.raises(sqlite3.DatabaseError):
            HistoryWriter(path)

        assert path.read_bytes() == content
        path.unlink()

    def test_given_file_as_folder_when_opening_then_fails(
        self, tmp_path: Path
    ) -> None:
        """A folder that cannot be created is reported."""
        (tmp_path / "file").touch()

        with pytest.raises(OSError):
            HistoryWriter(tmp_path / "file" / "history.db")


class TestHistoryReader:
    """Tests for `HistoryReader`."""

    def test_given_sample_when_reading_then_returns_every_metric(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Each value is found under its own name."""
        sample = Sample(START, *[float(number) for number in range(1, 10)])
        save([sample])

        (point,) = reader.read(START, START + MINUTE).points

        assert point.timestamp == START
        assert point.metrics == {
            name: single(getattr(sample, name)) for name in METRICS
        }

    @pytest.mark.parametrize("length", [MINUTE, 2 * DAY])
    def test_given_missing_values_when_reading_then_they_stay_missing(
        self, save: Save, reader: HistoryReader, length: int
    ) -> None:
        """A value that could not be read never becomes zero."""
        save([make_missing_sample()])

        (point,) = reader.read(START, START + length).points

        assert set(point.metrics.values()) == {UNKNOWN}

    def test_given_interval_when_reading_then_only_end_is_excluded(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Neighbouring intervals never share a sample."""
        save(make_sample(second) for second in range(5))

        series = reader.read(START + SECOND, START + 3 * SECOND)

        assert timestamps(series) == [START + SECOND, START + 2 * SECOND]

    def test_given_uneven_times_when_reading_then_keeps_each_sample(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Small delays between samples do not look like gaps."""
        times = [START, START + 999, START + 2001]
        save(at(time) for time in times)

        series = reader.read(START, START + MINUTE)

        assert timestamps(series) == times
        assert series.width == SECOND

    def test_given_few_points_when_reading_then_combines_samples(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Short peaks and missing values survive the combining."""
        loads = [10.0, 90.0, 20.0, None]
        save(make_sample(second, cpu) for second, cpu in enumerate(loads))

        series = reader.read(START, START + 4 * SECOND, max_points=2)

        assert series.width == 2 * SECOND
        assert cpu_values(series) == [
            MetricSummary(50.0, 10.0, 90.0, 2),
            single(20.0),
        ]

    def test_given_long_interval_when_reading_then_combines_minutes(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Minutes with more values count more in the average."""
        save(
            [
                at(SUMMARY_START, cpu=10.0),
                at(SUMMARY_START + 1, cpu=20.0),
                at(SUMMARY_START + 2, cpu=30.0),
                at(SUMMARY_START + MINUTE, cpu=80.0),
                at(SUMMARY_START + 2 * DAY - 1, cpu=5.0),
            ]
        )

        series = reader.read(
            SUMMARY_START, SUMMARY_START + 2 * DAY, max_points=2
        )

        assert series.width == DAY
        assert cpu_values(series) == [
            MetricSummary(35.0, 10.0, 80.0, 4),
            single(5.0),
        ]

    def test_given_very_long_interval_when_reading_then_combines_hours(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Hours with more values count more, and peaks stay."""
        save(
            [
                at(HOUR_START, cpu=10.0),
                at(HOUR_START + MINUTE, cpu=20.0),
                at(HOUR_START + 2 * MINUTE, cpu=30.0),
                at(HOUR_START + HOUR, cpu=80.0),
                at(HOUR_START + 61 * DAY - 1, cpu=5.0),
            ]
        )

        series = reader.read(HOUR_START, HOUR_START + 61 * DAY)

        assert series.width == 2 * HOUR
        assert timestamps(series) == [
            HOUR_START,
            HOUR_START + 61 * DAY - HOUR,
        ]
        assert cpu_values(series) == [
            MetricSummary(35.0, 10.0, 80.0, 4),
            single(5.0),
        ]

    def test_given_long_interval_when_reading_then_limits_are_exact(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Values from the same minute, but outside, do not count."""
        start = SUMMARY_START + 30 * SECOND
        end = SUMMARY_START + 2 * DAY + 10 * SECOND
        save(
            [
                at(start - 1, cpu=99.0),
                at(start, cpu=10.0),
                at(start + MINUTE, cpu=20.0),
                at(end - 1, cpu=30.0),
                at(end, cpu=95.0),
            ]
        )

        series = reader.read(start, end)

        assert series.summarize("cpu_percent") == MetricSummary(
            20.0, 10.0, 30.0, 3
        )
        assert timestamps(series)[0] == SUMMARY_START

    def test_given_very_long_interval_when_reading_then_limits_are_exact(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Values from the same hour, but outside, do not count."""
        start = HOUR_START + 30 * MINUTE
        end = HOUR_START + 61 * DAY + 10 * MINUTE + 30 * SECOND
        save(
            [
                at(HOUR_START, cpu=99.0),
                at(HOUR_START + 40 * MINUTE, cpu=10.0),
                at(HOUR_START + DAY, cpu=20.0),
                at(end - 1, cpu=30.0),
                at(end, cpu=95.0),
                at(end + 40 * MINUTE, cpu=96.0),
            ]
        )

        series = reader.read(start, end)

        assert series.summarize("cpu_percent") == MetricSummary(
            20.0, 10.0, 30.0, 3
        )

    def test_given_limit_and_hours_in_one_part_when_reading_then_joins(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Values from two tables become one point."""
        save(
            [
                at(HOUR_START + 40 * MINUTE, cpu=10.0),
                at(HOUR_START + 41 * MINUTE, cpu=20.0),
                at(HOUR_START + HOUR, cpu=60.0),
            ]
        )

        series = reader.read(
            HOUR_START + 30 * MINUTE, HOUR_START + 61 * DAY
        )

        assert timestamps(series) == [HOUR_START]
        assert cpu_values(series) == [MetricSummary(30.0, 10.0, 60.0, 3)]

    def test_given_deleted_samples_when_reading_then_only_end_is_exact(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Without samples, the first minute can only be read whole."""
        start = SUMMARY_START + 30 * SECOND
        end = SUMMARY_START + 40 * DAY + 10 * SECOND
        save([at(start - 1, cpu=10.0), at(end - 1, 20.0), at(end, 95.0)])

        series = reader.read(start, end)

        assert cpu_values(series) == [single(10.0), single(20.0)]

    def test_given_old_interval_when_reading_then_whole_minutes_count(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Nothing more exact than a minute is left after 30 days."""
        save([at(SUMMARY_START), at(SUMMARY_START + 50 * SECOND)])
        save([at(SUMMARY_START + 40 * DAY)])

        series = reader.read(
            SUMMARY_START + 20 * SECOND, SUMMARY_START + 30 * SECOND
        )

        assert cpu_values(series) == [MetricSummary(12.0, 12.0, 12.0, 2)]

    @pytest.mark.parametrize("minute", [59, 0])
    def test_given_limits_near_full_hour_when_reading_then_are_exact(
        self, save: Save, reader: HistoryReader, minute: int
    ) -> None:
        """A limit can be in the minute next to a whole hour."""
        end = HOUR_START + 61 * DAY + minute * MINUTE + 30 * SECOND
        save([at(end - 1, cpu=10.0), at(end, cpu=95.0)])

        series = reader.read(HOUR_START, end)

        assert cpu_values(series) == [single(10.0)]

    def test_given_no_hours_when_reading_then_uses_minutes(
        self, save: Save, path: Path, reader: HistoryReader
    ) -> None:
        """The history can be read before a writer adds the hours."""
        save([at(HOUR_START)])
        change(path, "DROP TABLE hour_summaries")

        series = reader.read(HOUR_START, HOUR_START + 61 * DAY)

        assert series.width == 88 * MINUTE
        assert timestamps(series) == [HOUR_START]

    @pytest.mark.parametrize(
        ("length", "width"),
        [
            (DAY, 87 * SECOND),
            (DAY + 1, 2 * MINUTE),
            (60 * DAY, 87 * MINUTE),
            (60 * DAY + 1, 2 * HOUR),
        ],
    )
    def test_given_length_when_reading_then_uses_fitting_table(
        self, reader: HistoryReader, length: int, width: int
    ) -> None:
        """Longer intervals are read from shorter tables."""
        start = HOUR_START

        assert reader.read(start, start + length).width == width

    def test_given_break_when_reading_then_has_no_points_there(
        self, save: Save, reader: HistoryReader
    ) -> None:
        """Time without the app is left out, not filled."""
        save([make_sample(0), make_sample(30)])

        series = reader.read(START, START + MINUTE)

        assert timestamps(series) == [START, START + 30 * SECOND]

    def test_given_no_samples_when_reading_then_is_empty(
        self, reader: HistoryReader
    ) -> None:
        """A new database can be read."""
        assert reader.read(START, START + MINUTE).points == ()

    def test_given_open_writer_when_reading_then_sees_new_samples(
        self, path: Path, reader: HistoryReader
    ) -> None:
        """Reading and writing work at the same time."""
        with closing(HistoryWriter(path)) as writer:
            writer.add(make_sample())

            series = reader.read(START, START + MINUTE)

        assert timestamps(series) == [START]

    @pytest.mark.parametrize(
        ("length", "max_points"), [(0, 10), (-1, 10), (MINUTE, 0)]
    )
    def test_given_invalid_request_when_reading_then_raises_error(
        self, reader: HistoryReader, length: int, max_points: int
    ) -> None:
        """An interval that contains nothing is a mistake."""
        with pytest.raises(ValueError, match="interval"):
            reader.read(START, START + length, max_points)

    def test_given_missing_file_when_opening_then_creates_nothing(
        self, tmp_path: Path
    ) -> None:
        """Only the writer creates the database."""
        path = tmp_path / "history.db"

        with pytest.raises(sqlite3.OperationalError):
            HistoryReader(path)

        assert not path.exists()

    def test_given_running_query_when_interrupting_then_it_ends(
        self, path: Path, save: Save
    ) -> None:
        """Nobody has to wait for an answer that is not needed."""
        save([make_sample()])
        with (
            closing(HistoryReader(path)) as reader,
            interruptions(reader),
            pytest.raises(sqlite3.OperationalError, match="interrupted"),
        ):
            read_often(reader)


class TestSeries:
    """Tests for `Series`."""

    def test_given_points_when_summarizing_then_weighs_by_count(self) -> None:
        """A point with more values counts more in the average."""
        points = (
            Point(START, {"cpu_percent": MetricSummary(10.0, 5.0, 20.0, 3)}),
            Point(START, {"cpu_percent": MetricSummary(50.0, 40.0, 90.0, 1)}),
            Point(START, {"cpu_percent": UNKNOWN}),
        )

        summary = Series(SECOND, points).summarize("cpu_percent")

        assert summary == MetricSummary(20.0, 5.0, 90.0, 4)

    @pytest.mark.parametrize("series", [make_series(), make_series(None)])
    def test_given_no_values_when_summarizing_then_is_unknown(
        self, series: Series
    ) -> None:
        """Missing data has no statistics, instead of zeros."""
        assert series.summarize("cpu_percent") == UNKNOWN
