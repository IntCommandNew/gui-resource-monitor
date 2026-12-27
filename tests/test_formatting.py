"""Tests for the text of values."""

from datetime import datetime

import pytest

from resource_monitor.ui.formatting import (
    format_age,
    format_bytes,
    format_duration,
    format_interval,
    format_moment,
    format_percent,
    format_rate,
    format_rate_limit,
    format_time,
    format_width,
)


def to_timestamp(local: datetime) -> int:
    """Return the timestamp of a local time in milliseconds."""
    return int(local.timestamp() * 1000)


class TestFormatPercent:
    """Tests for `format_percent`."""

    def test_given_value_when_formatting_then_rounds_to_whole_number(
        self,
    ) -> None:
        """A percentage has no decimals by default."""
        assert format_percent(12.6) == "13%"

    def test_given_decimals_when_formatting_then_shows_them(self) -> None:
        """More decimals can be requested."""
        assert format_percent(12.34, 1) == "12.3%"

    def test_given_no_value_when_formatting_then_marks_it(self) -> None:
        """A missing percentage does not look like zero."""
        assert format_percent(None) == "n/a"


class TestFormatBytes:
    """Tests for `format_bytes`."""

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (None, "n/a"),
            (0, "0 B"),
            (999, "999 B"),
            (999.7, "1.0 KB"),
            (1536, "1.5 KB"),
            (99.94 * 1024, "99.9 KB"),
            (99.96 * 1024, "100 KB"),
            (999.6 * 1024, "1.0 MB"),
            (2.5 * 1024**2, "2.5 MB"),
            (31.7 * 1024**3, "31.7 GB"),
            (2 * 1024**4, "2.0 TB"),
        ],
    )
    def test_given_size_when_formatting_then_uses_fitting_unit(
        self, value: float | None, expected: str
    ) -> None:
        """There are never more than three digits before the unit."""
        assert format_bytes(value) == expected


class TestFormatRate:
    """Tests for `format_rate`."""

    def test_given_rate_when_formatting_then_adds_per_second(self) -> None:
        """A rate is a size per second."""
        assert format_rate(1536) == "1.5 KB/s"

    def test_given_no_rate_when_formatting_then_marks_it(self) -> None:
        """A missing rate has no unit."""
        assert format_rate(None) == "n/a"


class TestFormatDuration:
    """Tests for `format_duration`."""

    def test_given_seconds_when_formatting_then_splits_them(self) -> None:
        """A duration is given in days, hours, and minutes."""
        assert format_duration(93_784.0) == "1 d 2 h 3 min"

    def test_given_no_duration_when_formatting_then_marks_it(self) -> None:
        """A missing duration is marked."""
        assert format_duration(None) == "n/a"


class TestFormatAge:
    """Tests for `format_age`."""

    @pytest.mark.parametrize(
        ("seconds", "expected"),
        [
            (0, "Now"),
            (59, "59 s ago"),
            (60, "1 min ago"),
            (95, "1 min 35 s ago"),
        ],
    )
    def test_given_seconds_when_formatting_then_leaves_out_zeros(
        self, seconds: int, expected: str
    ) -> None:
        """Only the parts that are not zero are shown."""
        assert format_age(seconds) == expected


class TestFormatTime:
    """Tests for `format_time`."""

    def test_given_timestamp_when_formatting_then_shows_local_time(
        self,
    ) -> None:
        """Timestamps are in UTC, and the user sees local time."""
        local = datetime(2026, 1, 31, 14, 5, 9)

        assert format_time(int(local.timestamp() * 1000)) == "14:05:09"


class TestFormatRateLimit:
    """Tests for `format_rate_limit`."""

    def test_given_round_limit_when_formatting_then_has_no_decimals(
        self,
    ) -> None:
        """The ends of a scale are always round."""
        assert format_rate_limit(5 * 1024**2) == "5 MB/s"


class TestFormatMoment:
    """Tests for `format_moment`."""

    def test_given_timestamp_when_formatting_then_shows_local_time(
        self,
    ) -> None:
        """The day is shown too, because history covers many."""
        moment = datetime(2026, 3, 5, 14, 7, 9)

        assert format_moment(to_timestamp(moment)) == "05 Mar 14:07:09"


class TestFormatInterval:
    """Tests for `format_interval`."""

    @pytest.mark.parametrize(
        ("start", "end", "text"),
        [
            (
                datetime(2026, 3, 5, 14, 0),
                datetime(2026, 3, 5, 15, 0),
                "05 Mar 2026 14:00 - 15:00",
            ),
            (
                datetime(2026, 3, 5, 14, 0, 5),
                datetime(2026, 3, 5, 14, 0, 20),
                "05 Mar 2026 14:00:05 - 14:00:20",
            ),
            (
                datetime(2026, 3, 5, 14, 0),
                datetime(2026, 4, 5, 14, 0),
                "05 Mar 14:00 - 05 Apr 2026 14:00",
            ),
            (
                datetime(2025, 12, 31, 14, 0),
                datetime(2026, 1, 1, 14, 0),
                "31 Dec 2025 14:00 - 01 Jan 2026 14:00",
            ),
        ],
    )
    def test_given_interval_when_formatting_then_repeats_nothing(
        self, start: datetime, end: datetime, text: str
    ) -> None:
        """The day, year, and seconds appear only where needed."""
        assert format_interval(to_timestamp(start), to_timestamp(end)) == text


class TestFormatWidth:
    """Tests for `format_width`."""

    @pytest.mark.parametrize(
        ("seconds", "text"),
        [
            (4, "4 s"),
            (119, "119 s"),
            (120, "2 min"),
            (31_560, "8.8 h"),
            (32_400, "9 h"),
        ],
    )
    def test_given_width_when_formatting_then_uses_fitting_unit(
        self, seconds: int, text: str
    ) -> None:
        """The text stays short from an hour to a year."""
        assert format_width(seconds * 1000) == text
