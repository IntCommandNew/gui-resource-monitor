"""Tests for the text of values."""

from datetime import datetime

import pytest

from resource_monitor.ui.formatting import (
    format_age,
    format_bytes,
    format_duration,
    format_percent,
    format_rate,
    format_time,
)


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
