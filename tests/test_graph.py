"""Tests for the time graph."""

import pytest
from PySide6.QtCore import QEvent, QPoint
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from resource_monitor.ui.formatting import format_percent, format_rate
from resource_monitor.ui.graph import DotGraph, rate_limit, to_columns
from resource_monitor.ui.theme import DARK, Metric, make_palette
from tests.samples import START

KIB = 1024
CPU_COLOR = DARK.metrics[Metric.CPU]
DISK_COLOR = DARK.metrics[Metric.DISK]


def seconds(*values: int) -> list[int]:
    """Return timestamps that many seconds after the start."""
    return [START + value * 1000 for value in values]


def count_rows(graph: DotGraph, color: QColor, top: float, end: float) -> int:
    """Return how many pixel rows of a part contain the color.

    The part is given as shares of the graph's height.
    """
    image = graph.grab().toImage()
    height = image.height()
    return sum(
        any(
            image.pixelColor(x, y) == color
            for x in range(image.width() - 30, image.width())
        )
        for y in range(int(height * top), int(height * end))
    )


@pytest.fixture
def cpu_graph(qtbot: QtBot) -> DotGraph:
    """Return a graph of percentages in the dark theme."""
    graph = DotGraph(Metric.CPU, "CPU", format_percent, 100, shows_age=True)
    qtbot.addWidget(graph)
    graph.setPalette(make_palette(DARK))
    graph.resize(600, 200)
    return graph


@pytest.fixture
def disk_graph(qtbot: QtBot) -> DotGraph:
    """Return a graph of two rates in the dark theme."""
    graph = DotGraph(Metric.DISK, "Disk", format_rate)
    qtbot.addWidget(graph)
    graph.setPalette(make_palette(DARK))
    graph.resize(600, 200)
    return graph


class TestToColumns:
    """Tests for `to_columns`. 300 columns make one per second."""

    def test_given_no_samples_when_dividing_then_columns_are_empty(
        self,
    ) -> None:
        """Without samples, the graph is empty."""
        assert to_columns([], [], 3) == [None, None, None]

    def test_given_no_room_when_dividing_then_there_are_no_columns(
        self,
    ) -> None:
        """A graph that is too narrow does not fail."""
        assert to_columns(seconds(1), [5.0], 0) == []

    def test_given_samples_when_dividing_then_newest_is_last(self) -> None:
        """Each second has a column, and the newest is on the right."""
        columns = to_columns(seconds(1, 2, 3), [1.0, 2.0, 3.0], 300)

        assert columns[-4:] == [None, 1.0, 2.0, 3.0]

    def test_given_wide_columns_when_dividing_then_keeps_peaks(
        self,
    ) -> None:
        """A short peak stays visible when samples share a column."""
        columns = to_columns(seconds(7, 8, 9, 10), [1.0, 9.0, 2.0, 1.0], 30)

        assert columns[-1] == 9.0

    def test_given_narrow_columns_when_dividing_then_leaves_no_gaps(
        self,
    ) -> None:
        """One sample fills all columns of its second."""
        columns = to_columns(seconds(1, 2), [1.0, 2.0], 600)

        assert columns[-5:] == [None, 1.0, 1.0, 2.0, 2.0]

    def test_given_late_sample_when_dividing_then_leaves_no_gap(
        self,
    ) -> None:
        """A sample that comes a little late still joins the others."""
        columns = to_columns([START, START + 2100], [1.0, 2.0], 300)

        assert None not in columns[-3:]

    def test_given_break_when_dividing_then_leaves_gap(self) -> None:
        """Time without samples stays empty."""
        columns = to_columns(seconds(1, 6), [1.0, 2.0], 300)

        assert columns[-6:] == [1.0, None, None, None, None, 2.0]

    def test_given_missing_value_when_dividing_then_leaves_gap(
        self,
    ) -> None:
        """A value that could not be read is not zero."""
        columns = to_columns(seconds(1, 2, 3), [1.0, None, 0.0], 300)

        assert columns[-3:] == [1.0, None, 0.0]

    def test_given_old_sample_when_dividing_then_leaves_it_out(
        self,
    ) -> None:
        """Samples from before the graph's start are not shown."""
        columns = to_columns(seconds(0, 400), [9.0, 1.0], 300)

        assert columns == [None] * 299 + [1.0]

    def test_given_clock_set_back_when_dividing_then_does_not_fail(
        self,
    ) -> None:
        """After a clock change, samples from the future are hidden."""
        columns = to_columns(seconds(100, 50), [9.0, 1.0], 300)

        assert columns == [None] * 299 + [1.0]


class TestRateLimit:
    """Tests for `rate_limit`."""

    @pytest.mark.parametrize(
        ("highest", "expected"),
        [
            (0, 100 * KIB),
            (100 * KIB, 100 * KIB),
            (101 * KIB, 200 * KIB),
            (600 * KIB, KIB**2),
            (61 * KIB**2, 100 * KIB**2),
            (3 * KIB**4, 5 * KIB**4),
        ],
    )
    def test_given_highest_when_finding_limit_then_it_is_round(
        self, highest: float, expected: float
    ) -> None:
        """The limit is the next round number, but never tiny."""
        assert rate_limit(highest) == expected


class TestDotGraph:
    """Tests for `DotGraph`."""

    def test_given_higher_value_when_drawing_then_dots_reach_higher(
        self, cpu_graph: DotGraph
    ) -> None:
        """A full load fills the top of the graph, and half does not."""
        cpu_graph.set_samples(seconds(1), [50.0])
        half = count_rows(cpu_graph, CPU_COLOR, 0, 0.25)

        cpu_graph.set_samples(seconds(1), [100.0])
        full = count_rows(cpu_graph, CPU_COLOR, 0, 0.25)

        assert half == 0
        assert full > 0

    def test_given_zero_when_drawing_then_shows_one_dot(
        self, cpu_graph: DotGraph
    ) -> None:
        """Zero is visible, so that it differs from a missing value."""
        cpu_graph.set_samples(seconds(1), [0.0])

        assert count_rows(cpu_graph, CPU_COLOR, 0, 1) > 0

    def test_given_missing_value_when_drawing_then_shows_nothing(
        self, cpu_graph: DotGraph
    ) -> None:
        """A missing value leaves the graph empty."""
        cpu_graph.set_samples(seconds(1), [None])

        assert count_rows(cpu_graph, CPU_COLOR, 0, 1) == 0

    @pytest.mark.parametrize(
        ("upper", "lower", "above", "below"),
        [(90.0, None, True, False), (None, 90.0, False, True)],
    )
    def test_given_two_series_when_drawing_then_they_grow_apart(
        self,
        disk_graph: DotGraph,
        upper: float | None,
        lower: float | None,
        above: bool,
        below: bool,
    ) -> None:
        """The first series grows up and the second one down."""
        values = [None if v is None else v * KIB for v in (upper, lower)]

        disk_graph.set_samples(seconds(1), [values[0]], [values[1]])

        assert (count_rows(disk_graph, DISK_COLOR, 0, 0.3) > 0) == above
        assert (count_rows(disk_graph, DISK_COLOR, 0.6, 1) > 0) == below

    def test_given_rates_when_showing_then_scale_fits_both_series(
        self, disk_graph: DotGraph
    ) -> None:
        """Both directions use the scale of the higher series."""
        disk_graph.set_samples(seconds(1), [KIB], [150 * KIB])

        assert disk_graph.limit == 200 * KIB

    def test_given_rates_when_showing_then_scale_has_unit(
        self, disk_graph: DotGraph
    ) -> None:
        """The scale says that the values are per second."""
        disk_graph.set_samples(seconds(1), [3 * KIB**2], [0.0])

        assert disk_graph.scale_labels() == ("5 MB/s", "0", "5 MB/s")

    def test_given_percentages_when_showing_then_scale_is_fixed(
        self, cpu_graph: DotGraph
    ) -> None:
        """Percentages always go from 0 to 100."""
        cpu_graph.set_samples(seconds(1), [3.0])

        assert cpu_graph.limit == 100

    def test_given_mouse_when_moving_then_reports_age(
        self, cpu_graph: DotGraph
    ) -> None:
        """The right end is now, and further left is earlier."""
        ages: list[int] = []
        cpu_graph.hovered.connect(ages.append)
        cpu_graph.show()

        QTest.mouseMove(cpu_graph, QPoint(599, 50))
        QTest.mouseMove(cpu_graph, QPoint(320, 50))
        QTest.mouseMove(cpu_graph, QPoint(1, 50))

        assert ages[0] <= 1
        assert 100 < ages[1] < 200
        assert ages[2] == 300

    def test_given_mouse_when_leaving_then_reports_no_age(
        self, cpu_graph: DotGraph
    ) -> None:
        """Without a mouse over the graph, there is no moment."""
        ages: list[int | None] = []
        cpu_graph.hovered.connect(ages.append)

        QApplication.sendEvent(cpu_graph, QEvent(QEvent.Type.Leave))

        assert ages == [None]

    def test_given_cursor_when_reading_then_shows_exact_value(
        self, cpu_graph: DotGraph
    ) -> None:
        """The text belongs to the sample at the cursor."""
        cpu_graph.set_samples(seconds(1, 2, 3), [10.0, 20.0, 30.0])

        cpu_graph.set_cursor(1)

        assert cpu_graph.cursor_text() == "1 s ago  20%"

    def test_given_two_series_when_reading_cursor_then_shows_both(
        self, disk_graph: DotGraph
    ) -> None:
        """Both values are shown, and the time only where asked."""
        disk_graph.set_samples(seconds(1), [KIB], [None])

        disk_graph.set_cursor(0)

        assert disk_graph.cursor_text() == "1.0 KB/s / n/a"

    def test_given_break_when_reading_cursor_then_value_is_missing(
        self, cpu_graph: DotGraph
    ) -> None:
        """Far from any sample, no value is shown."""
        cpu_graph.set_samples(seconds(1, 100), [10.0, 20.0])

        cpu_graph.set_cursor(50)

        assert cpu_graph.cursor_text() == "50 s ago  n/a"

    def test_given_no_samples_when_reading_cursor_then_is_empty(
        self, cpu_graph: DotGraph
    ) -> None:
        """An empty graph has nothing to show at the cursor."""
        cpu_graph.set_cursor(5)

        assert cpu_graph.cursor_text() == ""

    @pytest.mark.parametrize("age", [0, 150, 300])
    def test_given_cursor_when_drawing_then_line_is_visible(
        self, cpu_graph: DotGraph, age: int
    ) -> None:
        """The line is inside the graph, also at both ends."""
        cpu_graph.set_samples(seconds(1), [None])
        without = cpu_graph.grab().toImage()

        cpu_graph.set_cursor(age)

        assert cpu_graph.grab().toImage() != without
