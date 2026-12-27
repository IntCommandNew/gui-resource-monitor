"""Tests for the graph of past values."""

import pytest
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QWheelEvent
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from resource_monitor.storage import Interval, Series
from resource_monitor.ui.formatting import (
    format_moment,
    format_percent,
    format_rate,
)
from resource_monitor.ui.history_graph import (
    HistoryGraph,
    to_line,
    to_ranges,
)
from resource_monitor.ui.theme import (
    DARK,
    LIGHT,
    Metric,
    faded,
    make_palette,
)
from tests.samples import MIB, START, make_point, make_series

SHOWN = Interval(START, START + 10_000)
CPU = "cpu_percent"
START_SECONDS = START / 1000


def offsets(times: list[float]) -> list[float]:
    """Return the seconds since the start."""
    return [time - START_SECONDS for time in times]


def make_graph(qtbot: QtBot, *fields: str) -> HistoryGraph:
    """Return a visible graph of ten seconds, for rates if named."""
    if fields:
        graph = HistoryGraph(Metric.DISK, "Rates", fields, format_rate)
    else:
        graph = HistoryGraph(
            Metric.CPU, "Load", (CPU,), format_percent, limit=100
        )
    qtbot.addWidget(graph)
    graph.setPalette(make_palette(DARK))
    graph.resize(600, 200)
    graph.set_interval(SHOWN)
    with qtbot.waitExposed(graph):
        graph.show()
    return graph


def count_pixels(graph: HistoryGraph, color: QColor) -> int:
    """Return how many pixels of the graph have the color."""
    image = graph.grab().toImage()
    return sum(
        image.pixel(x, y) == color.rgb()
        for x in range(image.width())
        for y in range(image.height())
    )


def turn_wheel(graph: HistoryGraph, steps: int) -> None:
    """Turn the mouse wheel over the middle of the graph."""
    position = QPointF(300, 100)
    event = QWheelEvent(
        position,
        graph.viewport().mapToGlobal(position),
        QPoint(),
        QPoint(0, 120 * steps),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(graph.viewport(), event)


def send_mouse(
    graph: HistoryGraph, kind: QEvent.Type, x: int, *, pressed: bool
) -> None:
    """Send one event of the mouse at a horizontal position."""
    left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
    position = QPointF(x, 100)
    event = QMouseEvent(
        kind,
        position,
        graph.viewport().mapToGlobal(position),
        none if kind == QEvent.Type.MouseMove else left,
        left if pressed else none,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(graph.viewport(), event)


def drag(graph: HistoryGraph, start: int, end: int) -> None:
    """Drag the graph from one horizontal position to another."""
    move = QEvent.Type.MouseMove
    send_mouse(graph, QEvent.Type.MouseButtonPress, start, pressed=True)
    send_mouse(graph, move, (start + end) // 2, pressed=True)
    send_mouse(graph, move, end, pressed=True)
    send_mouse(graph, QEvent.Type.MouseButtonRelease, end, pressed=False)


class PaintCounter(QObject):
    """Counts how often a widget is painted."""

    def __init__(self) -> None:
        """Start at zero."""
        super().__init__()
        self.count = 0

    def eventFilter(  # noqa: N802 - Qt's name
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Count the event if it paints, and let it pass."""
        self.count += event.type() == QEvent.Type.Paint
        return False


def settle() -> None:
    """Handle all waiting events, and the ones that they cause."""
    for _ in range(5):
        QApplication.processEvents()


class TestToLine:
    """Tests for `to_line`."""

    def test_given_neighbors_when_converting_then_joins_them(self) -> None:
        """The line ends with the time that the last point covers."""
        times, values, joined = to_line(make_series(1.0, 2.0), CPU)

        assert offsets(times.tolist()) == [0, 1, 2]
        assert values.tolist() == [1, 2, 2]
        assert joined.tolist() == [1, 1, 0]

    def test_given_averages_when_converting_then_are_in_the_middle(
        self,
    ) -> None:
        """An average is shown in the middle of the time it covers."""
        times, values, joined = to_line(make_series(1.0, 2.0, width=4000), CPU)

        assert offsets(times.tolist()) == [0, 2, 6, 8]
        assert values.tolist() == [1, 1, 2, 2]
        assert joined.tolist() == [1, 1, 1, 0]

    def test_given_missing_value_when_converting_then_leaves_gap(
        self,
    ) -> None:
        """A missing value is neither zero nor joined."""
        times, values, joined = to_line(make_series(1.0, None, 3.0), CPU)

        assert offsets(times.tolist()) == [0, 1, 2, 3]
        assert values.tolist() == [1, 1, 3, 3]
        assert joined.tolist() == [1, 0, 1, 0]

    @pytest.mark.parametrize(
        ("distance", "joined"), [(2100, [1, 1, 0]), (3000, [1, 0, 1, 0])]
    )
    def test_given_distance_when_converting_then_only_far_is_gap(
        self, distance: int, joined: list[int]
    ) -> None:
        """Neighbors can be two widths apart without a gap."""
        series = Series(1000, (make_point(0, 1.0), make_point(distance, 1.0)))

        assert to_line(series, CPU)[2].tolist() == joined

    def test_given_downward_graph_when_converting_then_is_negative(
        self,
    ) -> None:
        """The second metric grows down."""
        assert to_line(make_series(4.0), CPU, -1)[1].tolist() == [-4, -4]

    def test_given_no_points_when_converting_then_is_empty(self) -> None:
        """An empty interval has no line."""
        assert to_line(make_series(), CPU)[0].size == 0


class TestToRanges:
    """Tests for `to_ranges`."""

    def test_given_points_when_converting_then_keeps_only_ranges(
        self,
    ) -> None:
        """Single and missing values have no range."""
        series = Series(
            1000,
            (
                make_point(0, 5.0),
                make_point(1000, None),
                make_point(2000, 5.0, spread=2.0),
            ),
        )

        times, lowest, highest = to_ranges(series, CPU, -1)

        assert offsets(times.tolist()) == [2]
        assert (lowest.tolist(), highest.tolist()) == ([-3], [-7])


class TestHistoryGraph:
    """Tests for `HistoryGraph`."""

    def test_given_series_when_drawing_then_shows_line_and_range(
        self, qtbot: QtBot
    ) -> None:
        """Short peaks stay visible behind the average."""
        graph = make_graph(qtbot)
        color = DARK.metrics[Metric.CPU]
        before = count_pixels(graph, color)

        graph.set_series(make_series(*[50.0] * 10, spread=30.0))

        assert before == 0
        assert count_pixels(graph, color) > 400
        assert count_pixels(graph, faded(color, DARK.background)) > 10_000

    def test_given_single_point_when_drawing_then_is_visible(
        self, qtbot: QtBot
    ) -> None:
        """A lonely sample between two gaps is not lost."""
        graph = make_graph(qtbot)

        graph.set_series(make_series(None, 50.0, None))

        assert count_pixels(graph, DARK.metrics[Metric.CPU]) > 20

    def test_given_light_theme_when_changing_then_uses_its_colors(
        self, qtbot: QtBot
    ) -> None:
        """The graph follows the window's theme."""
        graph = make_graph(qtbot)
        graph.set_series(make_series(*[50.0] * 10))

        graph.setPalette(make_palette(LIGHT))

        assert count_pixels(graph, LIGHT.metrics[Metric.CPU]) > 400
        assert count_pixels(graph, LIGHT.background) > 10_000

    def test_given_rates_when_showing_then_scale_follows_highest(
        self, qtbot: QtBot
    ) -> None:
        """Peaks fit into the graph, not only the averages."""
        graph = make_graph(qtbot, "disk_read_rate", "disk_write_rate")

        graph.set_series(make_series(1.0 * MIB, spread=0.8 * MIB))

        assert graph.limit == 2 * MIB

    def test_given_percentages_when_showing_then_scale_is_fixed(
        self, qtbot: QtBot
    ) -> None:
        """Percentages always go up to 100."""
        graph = make_graph(qtbot)

        graph.set_series(make_series(3.0))

        assert graph.limit == 100

    @pytest.mark.parametrize(("steps", "is_shorter"), [(1, True), (-1, False)])
    def test_given_wheel_when_turning_then_zooms(
        self, qtbot: QtBot, steps: int, is_shorter: bool
    ) -> None:
        """Turning forward shows a shorter interval."""
        graph = make_graph(qtbot)
        moves: list[Interval] = []
        graph.moved.connect(moves.append)

        turn_wheel(graph, steps)

        assert (moves[-1].span < SHOWN.span) is is_shorter

    def test_given_mouse_when_dragging_then_scrolls(
        self, qtbot: QtBot
    ) -> None:
        """Dragging to the right shows earlier times."""
        graph = make_graph(qtbot)
        moves: list[Interval] = []
        graph.moved.connect(moves.append)

        drag(graph, 200, 400)

        assert moves[-1].start < SHOWN.start
        assert moves[-1].span == pytest.approx(SHOWN.span, abs=2)

    def test_given_new_interval_when_drawing_then_paints_once(
        self, qtbot: QtBot
    ) -> None:
        """Scrolling does not draw every graph twice."""
        graph = make_graph(qtbot)
        graph.set_series(make_series(10.0, 20.0))
        settle()
        counter = PaintCounter()
        graph.viewport().installEventFilter(counter)

        graph.set_interval(Interval(START + 1000, START + 11_000))
        settle()

        assert counter.count == 1

    def test_given_program_when_changing_interval_then_reports_nothing(
        self, qtbot: QtBot
    ) -> None:
        """Only the user's movements are reported."""
        graph = make_graph(qtbot)
        moves: list[Interval] = []
        graph.moved.connect(moves.append)

        graph.set_interval(Interval(START, START + 5000))

        assert moves == []

    def test_given_mouse_when_moving_then_reports_time(
        self, qtbot: QtBot
    ) -> None:
        """Times outside of the graph are reported as its ends."""
        graph = make_graph(qtbot)
        moments: list[int | None] = []
        graph.hovered.connect(moments.append)

        send_mouse(graph, QEvent.Type.MouseMove, 0, pressed=False)
        send_mouse(graph, QEvent.Type.MouseMove, 599, pressed=False)
        QApplication.sendEvent(graph, QEvent(QEvent.Type.Leave))

        assert moments == [
            pytest.approx(SHOWN.start, abs=50),
            pytest.approx(SHOWN.end, abs=50),
            None,
        ]

    def test_given_cursor_when_on_point_then_tells_its_values(
        self, qtbot: QtBot
    ) -> None:
        """The highest value is shown if it differs."""
        graph = make_graph(qtbot, "disk_read_rate", "disk_write_rate")
        graph.set_place(first=False, last=False)
        graph.set_series(make_series(None, 300.0, spread=100.0))

        graph.set_cursor(START + 1200)

        assert graph.cursor_texts() == ["300 B/s (max 400 B/s)"] * 2
        assert graph.cursor_texts(short=True) == ["300 B/s"] * 2

    def test_given_first_graph_when_showing_cursor_then_tells_time(
        self, qtbot: QtBot
    ) -> None:
        """The time is that of the line, like the times below it."""
        graph = make_graph(qtbot)
        graph.set_series(make_series(10.0, 20.0))

        graph.set_cursor(START + 1400)

        moment = format_moment(START + 1400)
        assert graph.cursor_texts() == [f"{moment}  20%"]

    def test_given_cursor_between_points_when_drawing_then_marks_nearest(
        self, qtbot: QtBot
    ) -> None:
        """A dot shows which point the value belongs to."""
        graph = make_graph(qtbot)
        graph.set_series(make_series(10.0, 50.0, 90.0))

        graph.set_cursor(START + 1400)

        image = graph.grab().toImage()
        box = graph.getPlotItem().getViewBox()
        seconds = START_SECONDS + 1
        point = box.mapViewToScene(QPointF(seconds, 50)).toPoint()
        assert image.pixel(point) == DARK.text.rgb()

    @pytest.mark.parametrize(
        ("offset", "text"),
        [
            (-60_000, "n/a"),
            (0, "10%"),
            (59_000, "10%"),
            (61_000, "90%"),
            (119_000, "90%"),
        ],
    )
    def test_given_long_points_when_moving_cursor_then_uses_covering_one(
        self, qtbot: QtBot, offset: int, text: str
    ) -> None:
        """The value belongs to the minute under the line."""
        graph = make_graph(qtbot)
        graph.set_place(first=False, last=True)
        graph.set_series(make_series(10.0, 90.0, width=60_000))

        graph.set_cursor(START + offset)

        assert graph.cursor_texts() == [text]

    def test_given_unknown_value_when_drawing_cursor_then_has_no_mark(
        self, qtbot: QtBot
    ) -> None:
        """A point without a value is not marked as zero."""
        graph = make_graph(qtbot)
        graph.set_series(make_series(None, None))
        graph.set_cursor(START + 1000)

        with_line = graph.grab().toImage()
        graph.set_series(make_series())
        without_points = graph.grab().toImage()

        assert graph.cursor_texts()[0].endswith("n/a")
        assert with_line == without_points

    @pytest.mark.parametrize("series", [make_series(), make_series(10.0)])
    def test_given_cursor_when_in_gap_then_says_value_is_missing(
        self, qtbot: QtBot, series: Series
    ) -> None:
        """The value of a distant point is not shown."""
        graph = make_graph(qtbot)
        graph.set_place(first=False, last=True)
        graph.set_series(series)

        graph.set_cursor(START + 5000)

        assert graph.cursor_texts() == ["n/a"]

    @pytest.mark.parametrize(
        ("offset", "is_drawn"),
        [(0, True), (5000, True), (10_000, True), (20_000, False)],
    )
    def test_given_cursor_when_drawing_then_shows_it_inside_only(
        self, qtbot: QtBot, offset: int, is_drawn: bool
    ) -> None:
        """The line is visible at both ends, but not beyond them."""
        graph = make_graph(qtbot)
        before = graph.grab().toImage()

        graph.set_cursor(START + offset)

        assert (graph.grab().toImage() != before) is is_drawn

    def test_given_narrow_graph_when_drawing_cursor_then_text_fits(
        self, qtbot: QtBot
    ) -> None:
        """Long texts are shortened instead of cut."""
        graph = make_graph(qtbot)
        graph.set_series(make_series(*[50.0] * 10, spread=30.0))
        graph.resize(graph.minimumSizeHint().width(), 200)

        graph.set_cursor(START + 5000)

        image = graph.grab().toImage()
        edge = [
            image.pixel(x, y)
            for x in range(image.width() - 3, image.width())
            for y in range(image.height())
        ]
        assert count_pixels(graph, DARK.text) > 0
        assert DARK.text.rgb() not in edge

    def test_given_last_graph_when_placing_then_shows_times(
        self, qtbot: QtBot
    ) -> None:
        """Only the last of several graphs needs the times."""
        graph = make_graph(qtbot)
        with_times = count_pixels(graph, DARK.background)

        graph.set_place(first=True, last=False)

        assert count_pixels(graph, DARK.background) != with_times

    def test_given_larger_font_when_changing_then_needs_more_room(
        self, qtbot: QtBot
    ) -> None:
        """The labels keep their room with larger text."""
        graph = make_graph(qtbot)
        before = graph.sizeHint()
        font = graph.font()
        font.setPointSizeF(font.pointSizeF() * 2)

        graph.setFont(font)

        assert graph.sizeHint().width() > before.width()
        assert graph.sizeHint().height() > before.height()
