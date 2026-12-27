"""Save samples in a database, and read them back as series.

Every sample is kept for 30 days. For long intervals, there are also
summaries of each minute and each hour, which are kept for a year and
are faster to read.

All timestamps are in milliseconds since 1970, in UTC. A failure raises
`sqlite3.Error` or `OSError`.
"""

import sqlite3
from collections.abc import Iterator
from dataclasses import astuple, dataclass, fields
from itertools import groupby
from pathlib import Path

from resource_monitor.sample import Sample

SECOND = 1000
MINUTE = 60 * SECOND
HOUR = 60 * MINUTE
DAY = 24 * HOUR

SAMPLES_KEPT = 30 * DAY
SUMMARIES_KEPT = 365 * DAY

# Longer intervals are read from the summaries of minutes, and even
# longer ones from those of hours.
LONGEST_FROM_SAMPLES = DAY
LONGEST_FROM_MINUTES = 60 * DAY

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

    The timestamp is that of the part's first sample, minute, or hour.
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
        """Open the database, and create it if it does not exist.

        A database without summaries of hours, from an earlier version
        of the app, gets them. With a full year, this takes seconds.
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, timeout=_LOCK_TIMEOUT)
        try:
            # Lets another thread read while this one writes.
            self._connection.execute("PRAGMA journal_mode = WAL")
            # Only a power failure can lose the last samples this way,
            # and the disk has much less work.
            self._connection.execute("PRAGMA synchronous = NORMAL")
            self._connection.execute(_CREATE_SAMPLES)
            self._connection.execute(_CREATE_MINUTES)
            # In one step, so that no reader finds an unfinished table.
            with self._connection as connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute(_CREATE_HOURS)
                connection.execute(_ADD_MISSING_HOURS)
        except sqlite3.Error:
            self._connection.close()
            raise

    def add(self, sample: Sample) -> None:
        """Save a sample, and update its minute and its hour.

        If this fails, nothing is changed.
        """
        minute = sample.timestamp - sample.timestamp % MINUTE
        hour = sample.timestamp - sample.timestamp % HOUR
        with self._connection as connection:
            connection.execute(_INSERT_SAMPLE, astuple(sample))
            connection.execute(
                _SUMMARIZE_MINUTE, (minute, minute, minute + MINUTE)
            )
            connection.execute(_SUMMARIZE_HOUR, (hour, hour, hour + HOUR))
            for statement, age in (
                (_DELETE_SAMPLES, SAMPLES_KEPT),
                (_DELETE_MINUTES, SUMMARIES_KEPT),
                (_DELETE_HOURS, SUMMARIES_KEPT),
            ):
                connection.execute(
                    statement, (sample.timestamp - age, MAX_DELETED_AT_ONCE)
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

        Long intervals are read from summaries, and the incomplete
        minutes and hours at both limits from the samples. For a limit
        from before the oldest kept samples, the whole minute counts.
        If there is room for a point per second, every sample has its
        own point.

        Raises:
            ValueError: The interval is empty, or no points are allowed.
        """
        if start >= end or max_points < 1:
            raise ValueError("The interval must contain at least one point")
        oldest = self._oldest_sample()
        if end - start <= LONGEST_FROM_SAMPLES and start >= oldest:
            step = SECOND
        elif end - start > LONGEST_FROM_MINUTES and self._has_hours():
            step = HOUR
        else:
            step = MINUTE
        origin = start if step == SECOND else start - start % step
        # Rounded up to whole steps, so that no part is without a value
        # only because of its limits.
        steps = -(-(end - origin) // (max_points * step))
        width = steps * step
        # Samples are not taken at exact seconds, so groups of a second
        # would sometimes hold two samples and sometimes none.
        group = 1 if width == SECOND else width
        points = [
            _make_point(row)
            for part_step, part in _split(Interval(start, end), step, oldest)
            for row in self._connection.execute(
                _READ[part_step],
                {
                    "origin": origin,
                    "start": part.start,
                    "end": part.end,
                    "group": group,
                },
            )
        ]
        if step > SECOND:
            points = [
                _join(list(same), step)
                for _, same in groupby(
                    points, lambda point: (point.timestamp - origin) // group
                )
            ]
        return Series(width, tuple(points))

    def interrupt(self) -> None:
        """End a running `read`, which then raises `sqlite3.Error`.

        Unlike the other methods, this may be called from any thread,
        but not after `close`.
        """
        self._connection.interrupt()

    def close(self) -> None:
        """Close the database."""
        self._connection.close()

    def _oldest_sample(self) -> int:
        """Return the time since when all samples are still there."""
        (newest,) = self._connection.execute(
            "SELECT max(timestamp) FROM samples"
        ).fetchone()
        return 0 if newest is None else newest - SAMPLES_KEPT

    def _has_hours(self) -> bool:
        """Return whether a writer has added the summaries of hours."""
        return (
            self._connection.execute(
                "SELECT 1 FROM sqlite_master WHERE name = 'hour_summaries'"
            ).fetchone()
            is not None
        )


def _split(
    interval: Interval, step: int, oldest_sample: int
) -> Iterator[tuple[int, Interval]]:
    """Yield the parts of an interval, and the step to read each with.

    Whole hours or minutes are in the middle, and shorter steps at the
    limits. A minute that began before the oldest sample stays whole.
    """
    start, end = interval.start, interval.end
    if step == SECOND:
        yield SECOND, interval
        return
    finer = MINUTE if step == HOUR else SECOND
    first, last = start - start % step, end - end % step
    if first < start and (finer == MINUTE or start >= oldest_sample):
        first += step
    if last < end and finer == SECOND and last < oldest_sample:
        last += step
    if first >= last:
        # The interval contains no whole step.
        yield from _split(interval, finer, oldest_sample)
        return
    if start < first:
        yield from _split(Interval(start, first), finer, oldest_sample)
    yield step, Interval(first, last)
    if last < end:
        yield from _split(Interval(last, end), finer, oldest_sample)


def _join(points: list[Point], step: int) -> Point:
    """Return one point for several, at the start of a step."""
    timestamp = points[0].timestamp - points[0].timestamp % step
    if len(points) == 1:
        return Point(timestamp, points[0].metrics)
    series = Series(step, tuple(points))
    return Point(
        timestamp, {name: series.summarize(name) for name in METRICS}
    )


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
_CREATE_SUMMARIES = """
    CREATE TABLE IF NOT EXISTS {table} (
        timestamp INTEGER PRIMARY KEY, {columns}
    )
"""
_CREATE_MINUTES = _CREATE_SUMMARIES.format(
    table="minute_summaries", columns=_SUMMARY_COLUMNS
)
_CREATE_HOURS = _CREATE_SUMMARIES.format(
    table="hour_summaries", columns=_SUMMARY_COLUMNS
)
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
# Minutes with more values count more in the average.
_COMBINE = _for_each_metric(
    "sum(@_average * @_count) / sum(@_count),"
    " min(@_minimum), max(@_maximum), sum(@_count)"
)
_SUMMARIZE_HOUR = f"""
    INSERT OR REPLACE INTO hour_summaries
    SELECT ?, {_COMBINE}
    FROM minute_summaries WHERE timestamp >= ? AND timestamp < ?
"""
# Starts with the last known hour, which may not have been complete. An
# earlier version of the app may have saved only the minutes since then.
_ADD_MISSING_HOURS = f"""
    INSERT OR REPLACE INTO hour_summaries
    SELECT timestamp - timestamp % {HOUR} AS hour, {_COMBINE}
    FROM minute_summaries WHERE timestamp >= (
        SELECT coalesce(max(timestamp), 0) FROM hour_summaries
    )
    GROUP BY hour
"""
_DELETE_OLD = """
    DELETE FROM {table} WHERE timestamp IN (
        SELECT timestamp FROM {table} WHERE timestamp < ?
        ORDER BY timestamp LIMIT ?
    )
"""
_DELETE_SAMPLES = _DELETE_OLD.format(table="samples")
_DELETE_MINUTES = _DELETE_OLD.format(table="minute_summaries")
_DELETE_HOURS = _DELETE_OLD.format(table="hour_summaries")
_READ_TABLE = """
    SELECT min(timestamp), {values}
    FROM {table} WHERE timestamp >= :start AND timestamp < :end
    GROUP BY (timestamp - :origin) / :group
    ORDER BY 1
"""
# The query for each length of the steps.
_READ = {
    SECOND: _READ_TABLE.format(table="samples", values=_SUMMARIZE),
    MINUTE: _READ_TABLE.format(table="minute_summaries", values=_COMBINE),
    HOUR: _READ_TABLE.format(table="hour_summaries", values=_COMBINE),
}
