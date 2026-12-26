"""Save samples in a database, and read them back as series.

Every sample is kept for 30 days. For long intervals, there is also one
summary per minute, which is kept for a year and is faster to read.

All timestamps are in milliseconds since 1970, in UTC. A failure raises
`sqlite3.Error` or `OSError`.
"""

import sqlite3
from dataclasses import astuple, dataclass, fields
from pathlib import Path

from resource_monitor.sample import Sample

SECOND = 1000
MINUTE = 60 * SECOND
DAY = 24 * 60 * MINUTE

SAMPLES_KEPT = 30 * DAY
SUMMARIES_KEPT = 365 * DAY

# Longer intervals are read from the summaries.
LONGEST_FROM_SAMPLES = DAY

DEFAULT_MAX_POINTS = 1000

# Deleting in small steps keeps each one short, even after a long time
# without the app. It also limits the loss if the clock is wrong.
MAX_DELETED_AT_ONCE = 1000

# Seconds to wait while another program uses the database. Waiting must
# not delay the next sample.
_LOCK_TIMEOUT = 0.5

METRICS = tuple(
    field.name for field in fields(Sample) if field.name != "timestamp"
)


@dataclass(frozen=True, slots=True)
class Interval:
    """The time from the start until before the end."""

    start: int
    end: int

    @property
    def span(self) -> int:
        """The length in milliseconds."""
        return self.end - self.start


@dataclass(frozen=True, slots=True)
class MetricSummary:
    """Statistics about one metric in a part of an interval.

    The count is the number of known values. If it is zero, the others
    are None.
    """

    average: float | None
    minimum: float | None
    maximum: float | None
    count: int


@dataclass(frozen=True, slots=True)
class Point:
    """All metrics in one part of an interval, by name.

    The timestamp is that of the part's first sample or minute.
    """

    timestamp: int
    metrics: dict[str, MetricSummary]


@dataclass(frozen=True, slots=True)
class Series:
    """The points of an interval, from oldest to newest.

    Each point covers about `width` milliseconds. Parts without any
    samples have no point.
    """

    width: int
    points: tuple[Point, ...]

    def summarize(self, metric: str) -> MetricSummary:
        """Return the statistics of a metric in the whole interval."""
        known = [
            summary
            for point in self.points
            if (summary := point.metrics[metric]).average is not None
        ]
        count = sum(summary.count for summary in known)
        if count == 0:
            return MetricSummary(None, None, None, 0)
        # Points with more values count more in the average.
        total = sum((s.average or 0.0) * s.count for s in known)
        return MetricSummary(
            total / count,
            min(s.minimum for s in known if s.minimum is not None),
            max(s.maximum for s in known if s.maximum is not None),
            count,
        )


class HistoryWriter:
    """Saves samples, and deletes the ones that are too old.

    Use a writer only in the thread that created it.
    """

    def __init__(self, path: Path) -> None:
        """Open the database, and create it if it does not exist."""
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, timeout=_LOCK_TIMEOUT)
        try:
            # Lets another thread read while this one writes.
            self._connection.execute("PRAGMA journal_mode = WAL")
            # Only a power failure can lose the last samples this way,
            # and the disk has much less work.
            self._connection.execute("PRAGMA synchronous = NORMAL")
            self._connection.execute(_CREATE_SAMPLES)
            self._connection.execute(_CREATE_SUMMARIES)
        except sqlite3.Error:
            self._connection.close()
            raise

    def add(self, sample: Sample) -> None:
        """Save a sample, and update the summary of its minute.

        If this fails, nothing is changed.
        """
        minute = sample.timestamp - sample.timestamp % MINUTE
        with self._connection as connection:
            connection.execute(_INSERT_SAMPLE, astuple(sample))
            connection.execute(
                _SUMMARIZE_MINUTE, (minute, minute, minute + MINUTE)
            )
            connection.execute(
                _DELETE_SAMPLES,
                (sample.timestamp - SAMPLES_KEPT, MAX_DELETED_AT_ONCE),
            )
            connection.execute(
                _DELETE_SUMMARIES,
                (sample.timestamp - SUMMARIES_KEPT, MAX_DELETED_AT_ONCE),
            )

    def close(self) -> None:
        """Close the database."""
        self._connection.close()


class HistoryReader:
    """Reads intervals, also while a writer is saving samples.

    Use a reader only in the thread that created it.
    """

    def __init__(self, path: Path) -> None:
        """Open an existing database, which this never changes."""
        self._connection = sqlite3.connect(
            f"{path.absolute().as_uri()}?mode=ro", uri=True
        )

    def read(
        self, start: int, end: int, max_points: int = DEFAULT_MAX_POINTS
    ) -> Series:
        """Return the metrics from the start until before the end.

        Intervals of more than a day, or from before the oldest kept
        samples, have a precision of one minute. If there is room for a
        point per second, every sample has its own point.

        Raises:
            ValueError: The interval is empty, or no points are allowed.
        """
        if start >= end or max_points < 1:
            raise ValueError("The interval must contain at least one point")
        if self._has_samples(start, end):
            query, step = _READ_SAMPLES, SECOND
        else:
            query, step = _READ_SUMMARIES, MINUTE
            start -= start % MINUTE
        # Rounded up to whole steps, so that no part is without a value
        # only because of its limits.
        steps = -(-(end - start) // (max_points * step))
        width = steps * step
        # Samples are not taken at exact seconds, so groups of a second
        # would sometimes hold two samples and sometimes none.
        group = 1 if width == SECOND else width
        rows = self._connection.execute(
            query, {"start": start, "end": end, "group": group}
        )
        return Series(width, tuple(_make_point(row) for row in rows))

    def interrupt(self) -> None:
        """End a running `read`, which then raises `sqlite3.Error`.

        Unlike the other methods, this may be called from any thread,
        but not after `close`.
        """
        self._connection.interrupt()

    def close(self) -> None:
        """Close the database."""
        self._connection.close()

    def _has_samples(self, start: int, end: int) -> bool:
        """Return whether to read the samples and not the summaries."""
        if end - start > LONGEST_FROM_SAMPLES:
            return False
        (newest,) = self._connection.execute(
            "SELECT max(timestamp) FROM samples"
        ).fetchone()
        return newest is None or start >= newest - SAMPLES_KEPT


def _make_point(row: tuple[int, *tuple[float | None, ...]]) -> Point:
    """Return the point for a row with four values for each metric."""
    timestamp, *values = row
    metrics = {
        name: MetricSummary(
            average, minimum, maximum, int(count) if count else 0
        )
        for name, average, minimum, maximum, count in zip(
            METRICS,
            values[0::4],
            values[1::4],
            values[2::4],
            values[3::4],
            strict=True,
        )
    }
    return Point(timestamp, metrics)


def _for_each_metric(template: str) -> str:
    """Return the text once per metric, with `@` as its name."""
    return ", ".join(template.replace("@", name) for name in METRICS)


# Only names from this file are put into the text of the statements.
# Values are always parameters.
_CREATE_SAMPLES = f"""
    CREATE TABLE IF NOT EXISTS samples (
        timestamp INTEGER PRIMARY KEY, {_for_each_metric("@ REAL")}
    )
"""
_SUMMARY_COLUMNS = _for_each_metric(
    "@_average REAL, @_minimum REAL, @_maximum REAL, @_count INTEGER"
)
_CREATE_SUMMARIES = f"""
    CREATE TABLE IF NOT EXISTS minute_summaries (
        timestamp INTEGER PRIMARY KEY, {_SUMMARY_COLUMNS}
    )
"""
_INSERT_SAMPLE = f"""
    INSERT OR REPLACE INTO samples VALUES (?{", ?" * len(METRICS)})
"""
_SUMMARIZE = _for_each_metric("avg(@), min(@), max(@), count(@)")
# Calculating the whole minute again takes at most a few rows, and is
# right after a restart, a crash, or a change of the clock.
_SUMMARIZE_MINUTE = f"""
    INSERT OR REPLACE INTO minute_summaries
    SELECT ?, {_SUMMARIZE}
    FROM samples WHERE timestamp >= ? AND timestamp < ?
"""
_DELETE_OLD = """
    DELETE FROM {table} WHERE timestamp IN (
        SELECT timestamp FROM {table} WHERE timestamp < ?
        ORDER BY timestamp LIMIT ?
    )
"""
_DELETE_SAMPLES = _DELETE_OLD.format(table="samples")
_DELETE_SUMMARIES = _DELETE_OLD.format(table="minute_summaries")
_READ = """
    SELECT min(timestamp), {values}
    FROM {table} WHERE timestamp >= :start AND timestamp < :end
    GROUP BY (timestamp - :start) / :group
    ORDER BY 1
"""
_READ_SAMPLES = _READ.format(table="samples", values=_SUMMARIZE)
# Minutes with more values count more in the average.
_READ_SUMMARIES = _READ.format(
    table="minute_summaries",
    values=_for_each_metric(
        "sum(@_average * @_count) / sum(@_count),"
        " min(@_minimum), max(@_maximum), sum(@_count)"
    ),
)
