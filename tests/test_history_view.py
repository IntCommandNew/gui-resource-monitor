"""Tests for the view of past values."""

from collections.abc import Callable, Iterator

import pytest
from PySide6.QtCore import QDateTime, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDateTimeEdit, QPushButton, QWidget
from pytestqt.qtbot import QtBot

from resource_monitor.storage import (
    DAY,
    MINUTE,
    SECOND,
    SUMMARIES_KEPT,
    Interval,
    Series,
)
from resource_monitor.ui.formatting import format_interval
from resource_monitor.ui.history_graph import HistoryGraph
from resource_monitor.ui.history_view import (
    MIN_SPAN,
    HistoryView,
    IntervalDialog,
    fit_interval,
)
from resource_monitor.ui.widgets import Panel
from tests.samples import make_series, texts

HOUR = 60 * MINUTE
NOW = 1_800_000_000_000
LAST_HOUR = Interval(NOW - HOUR, NOW)
OLD = Interval(NOW - 5 * DAY, NOW - 4 * DAY)


class Recorder:
    """A view with a fixed clock, and the requests that it sends."""

    def __init__(self, qtbot: QtBot) -> None:
        """Show the view, and answer nothing yet."""
        self.now = NOW
        self.requests: list[Interval] = []
        self.view = HistoryView(now=lambda: self.now)
        self.view.requested.connect(self.requests.append)
        qtbot.addWidget(self.view)
        with qtbot.waitExposed(self.view):
            self.view.show()
        self.view.activateWindow()

    @property
    def graphs(self) -> list[HistoryGraph]:
        """The graphs from top to bottom."""
        return self.view.findChildren(HistoryGraph)

    def answer(self, series: Series) -> None:
        """Answer the newest request."""
        self.view.show_series(self.requests[-1], series)

    def shows(self, interval: Interval) -> bool:
        """Return whether the view names that interval."""
        return format_interval(interval.start, interval.end) in texts(
            self.view
        )


@pytest.fixture
def recorder(qtbot: QtBot) -> Recorder:
    """Return a view that has asked for the last hour."""
    recorder = Recorder(qtbot)
    recorder.view.refresh()
    return recorder


def button(parent: QWidget, text: str) -> QPushButton:
    """Return the button with that text."""
    buttons = parent.findChildren(QPushButton)
    return next(button for button in buttons if button.text() == text)


def click(parent: QWidget, text: str) -> None:
    """Click the button with that text."""
    QTest.mouseClick(button(parent, text), Qt.MouseButton.LeftButton)


def checked(view: HistoryView) -> list[str]:
    """Return the texts of the checked interval buttons."""
    names = ("Hour", "Day", "Week", "Month", "Year", "Custom...")
    return [name for name in names if button(view, name).isChecked()]


def time_height(graph: HistoryGraph) -> float:
    """Return the room for the times below a graph, in pixels."""
    return graph.getPlotItem().getAxis("bottom").height()


def do_nothing(view: HistoryView) -> None:
    """Leave the view as it is."""


def move_earlier(view: HistoryView) -> None:
    """Move the view by one step to the past."""
    view.shift(-1)


def choose_old(view: HistoryView) -> None:
    """Choose a custom interval in the past."""
    view.choose_custom(OLD)


class TestFitInterval:
    """Tests for `fit_interval`."""

    @pytest.mark.parametrize(
        ("start", "end", "expected"),
        [
            (OLD.start, OLD.end, OLD),
            (NOW - HOUR + 7, NOW + 7, LAST_HOUR),
            (
                NOW - 2 * SUMMARIES_KEPT,
                NOW - 2 * SUMMARIES_KEPT + HOUR,
                Interval(NOW - SUMMARIES_KEPT, NOW - SUMMARIES_KEPT + HOUR),
            ),
            (
                NOW - 3 * SUMMARIES_KEPT,
                NOW + SUMMARIES_KEPT,
                Interval(NOW - SUMMARIES_KEPT, NOW),
            ),
            (
                NOW - HOUR,
                NOW - HOUR,
                Interval(
                    NOW - HOUR - MIN_SPAN // 2, NOW - HOUR + MIN_SPAN // 2
                ),
            ),
        ],
        ids=["possible", "future", "too old", "too long", "too short"],
    )
    def test_given_interval_when_fitting_then_history_can_contain_it(
        self, start: int, end: int, expected: Interval
    ) -> None:
        """Zooming and scrolling stop at the limits of the history."""
        assert fit_interval(start, end, NOW) == expected


class TestHistoryView:
    """Tests for `HistoryView`."""

    def test_given_new_view_when_refreshing_then_asks_for_last_hour(
        self, recorder: Recorder
    ) -> None:
        """The view starts with the most recent past."""
        assert recorder.requests == [LAST_HOUR]
        assert recorder.shows(LAST_HOUR)
        assert checked(recorder.view) == ["Hour"]

    @pytest.mark.parametrize(
        ("key", "name", "span"),
        [
            (Qt.Key.Key_F1, "Hour", HOUR),
            (Qt.Key.Key_F2, "Day", DAY),
            (Qt.Key.Key_F3, "Week", 7 * DAY),
            (Qt.Key.Key_F4, "Month", 30 * DAY),
            (Qt.Key.Key_F5, "Year", 365 * DAY),
        ],
    )
    def test_given_preset_when_choosing_then_asks_for_it(
        self, recorder: Recorder, key: Qt.Key, name: str, span: int
    ) -> None:
        """The key and the button do the same."""
        QTest.keyClick(recorder.view, key)
        click(recorder.view, name)

        assert recorder.requests[1:] == [Interval(NOW - span, NOW)] * 2
        assert checked(recorder.view) == [name]

    def test_given_answer_when_it_arrives_then_shows_statistics(
        self, recorder: Recorder
    ) -> None:
        """Average, lowest, and highest values are next to the graph."""
        recorder.answer(make_series(20.0, 40.0, spread=5.0))

        assert {"30%", "15%", "45%"} <= set(texts(recorder.view))

    def test_given_answer_when_it_arrives_then_shows_used_disk_space(
        self, recorder: Recorder
    ) -> None:
        """The disk has its used space next to its activity."""
        recorder.answer(make_series(20.0, 40.0, spread=5.0))

        shown = texts(recorder.view.findChildren(Panel)[2])
        assert "Used" in shown
        assert {"30%", "15%", "45%"} <= set(shown)
        assert {"30 B/s", "15 B/s", "45 B/s"} <= set(shown)

    def test_given_different_tables_when_looking_then_graphs_are_equal(
        self, recorder: Recorder
    ) -> None:
        """The same moment is at the same place in every graph."""
        recorder.answer(make_series(20.0))

        assert len({graph.width() for graph in recorder.graphs}) == 1

    def test_given_two_requests_when_old_answer_arrives_then_ignores_it(
        self, recorder: Recorder
    ) -> None:
        """Values never appear under the wrong interval."""
        click(recorder.view, "Day")

        recorder.view.show_series(LAST_HOUR, make_series(33.0))
        recorder.view.show_problem(LAST_HOUR, "disk error")

        shown = "\n".join(texts(recorder.view))
        assert "33%" not in shown
        assert "disk error" not in shown

    def test_given_empty_answer_when_it_arrives_then_says_so(
        self, recorder: Recorder
    ) -> None:
        """Empty graphs are explained, and have no invented zeros."""
        recorder.answer(make_series())

        assert "No data in this interval" in texts(recorder.view)
        assert "0%" not in texts(recorder.view)

    @pytest.mark.parametrize(
        ("width", "text"),
        [(1000, "Line: every sample"), (4000, "4 s average, area: range")],
    )
    def test_given_answer_when_it_arrives_then_explains_the_line(
        self, recorder: Recorder, width: int, text: str
    ) -> None:
        """The user learns whether a point is one sample or many."""
        recorder.answer(make_series(20.0, width=width))

        assert text in texts(recorder.view)

    def test_given_problem_when_answer_arrives_then_message_goes_away(
        self, recorder: Recorder
    ) -> None:
        """The reason is shown until reading works again."""
        recorder.view.show_problem(LAST_HOUR, "disk error")
        during = "\n".join(texts(recorder.view))

        recorder.view.refresh()
        recorder.answer(make_series(33.0))

        label = next(
            label
            for label in recorder.view.findChildren(QWidget)
            if "disk error" in str(label.property("text"))
        )
        assert "The history could not be read. disk error" in during
        assert not label.isVisible()
        assert "33%" in texts(recorder.view)

    def test_given_slow_answer_when_waiting_then_says_it_is_loading(
        self, recorder: Recorder, qtbot: QtBot
    ) -> None:
        """Old statistics do not stay next to a new interval."""
        recorder.answer(make_series(33.0))
        click(recorder.view, "Year")

        qtbot.waitUntil(lambda: "Loading..." in texts(recorder.view))
        during = texts(recorder.view)
        recorder.answer(make_series(44.0))

        assert "33%" not in during
        assert "Loading..." not in texts(recorder.view)
        assert "44%" in texts(recorder.view)

    def test_given_view_when_moving_earlier_and_later_then_shifts(
        self, recorder: Recorder
    ) -> None:
        """Each step is as long as the visible interval."""
        QTest.keyClick(recorder.view, Qt.Key.Key_PageUp)
        click(recorder.view, "Earlier")
        QTest.keyClick(recorder.view, Qt.Key.Key_PageDown)
        click(recorder.view, "Later")
        click(recorder.view, "Later")

        ends = [NOW - request.end for request in recorder.requests]
        assert ends == [0, HOUR, 2 * HOUR, HOUR, 0, 0]

    @pytest.mark.parametrize(
        ("key", "expected"),
        [
            (
                Qt.Key.Key_Plus,
                Interval(NOW - HOUR * 3 // 4, NOW - HOUR // 4),
            ),
            (
                Qt.Key.Key_Equal,
                Interval(NOW - HOUR * 3 // 4, NOW - HOUR // 4),
            ),
            (Qt.Key.Key_Minus, Interval(NOW - 2 * HOUR, NOW)),
        ],
    )
    def test_given_view_when_pressing_zoom_key_then_zooms(
        self, recorder: Recorder, key: Qt.Key, expected: Interval
    ) -> None:
        """Zooming works without a mouse, around the middle."""
        QTest.keyClick(recorder.view, key)

        assert recorder.requests[-1] == expected

    def test_given_reset_button_when_clicking_then_selects_no_other(
        self, recorder: Recorder
    ) -> None:
        """The button is disabled by its own click."""
        recorder.view.zoom(0.5)

        click(recorder.view, "Reset zoom")

        buttons = recorder.view.findChildren(QPushButton)
        assert not any(button.hasFocus() for button in buttons)

    def test_given_zoom_when_resetting_then_chosen_interval_is_back(
        self, recorder: Recorder
    ) -> None:
        """The button can be used only while there is a zoom."""
        reset = button(recorder.view, "Reset zoom")
        before = reset.isEnabled()
        recorder.view.zoom(0.5)
        during = reset.isEnabled()

        QTest.keyClick(recorder.view, Qt.Key.Key_0)

        assert (before, during, reset.isEnabled()) == (False, True, False)
        assert recorder.requests[-1] == LAST_HOUR

    def test_given_moved_graph_when_it_stops_then_asks_once(
        self, recorder: Recorder, qtbot: QtBot
    ) -> None:
        """All graphs follow at once, but reading waits for the end."""
        graph = recorder.graphs[2]

        graph.moved.emit(Interval(OLD.start + 5, OLD.end + 5))
        graph.moved.emit(OLD)
        during = list(recorder.requests)
        is_shown = recorder.shows(OLD)
        qtbot.waitUntil(lambda: len(recorder.requests) > 1)

        assert during == [LAST_HOUR]
        assert is_shown
        assert recorder.requests == [LAST_HOUR, OLD]

    def test_given_movement_when_old_answer_arrives_then_ignores_it(
        self, recorder: Recorder
    ) -> None:
        """An answer does not fit an interval that has moved on."""
        recorder.graphs[0].moved.emit(OLD)

        recorder.answer(make_series(33.0))

        assert "33%" not in texts(recorder.view)

    @pytest.mark.parametrize(
        ("prepare", "expected"),
        [
            (do_nothing, Interval(NOW, NOW + HOUR)),
            (move_earlier, Interval(NOW - 2 * HOUR, NOW - HOUR)),
            (choose_old, OLD),
        ],
        ids=["preset", "moved", "custom"],
    )
    def test_given_time_passed_when_refreshing_then_only_preset_follows(
        self,
        recorder: Recorder,
        prepare: Callable[[HistoryView], None],
        expected: Interval,
    ) -> None:
        """Coming back does not undo what the user has looked for."""
        prepare(recorder.view)
        recorder.now = NOW + HOUR

        recorder.view.refresh()

        assert recorder.requests[-1] == expected

    def test_given_metric_when_hiding_then_its_graph_disappears(
        self, recorder: Recorder
    ) -> None:
        """The key and the button both filter the metrics."""
        click(recorder.view, "Memory")
        QTest.keyClick(recorder.view, Qt.Key.Key_N)

        visible = [graph.isVisible() for graph in recorder.graphs]
        assert visible == [True, False, True, False]

    def test_given_hidden_cpu_when_showing_line_then_next_tells_time(
        self, recorder: Recorder
    ) -> None:
        """The time at the line is in the first visible graph."""
        click(recorder.view, "CPU")

        recorder.view.set_cursor(NOW - HOUR)

        cursor_texts = [graph.cursor_texts()[0] for graph in recorder.graphs]
        assert [text != "n/a" for text in cursor_texts] == [
            False,
            True,
            False,
            False,
        ]

    def test_given_hidden_network_when_looking_then_disk_shows_times(
        self, recorder: Recorder, qtbot: QtBot
    ) -> None:
        """Only the last visible graph has room for the times."""
        click(recorder.view, "Network")

        qtbot.waitUntil(lambda: time_height(recorder.graphs[2]) > 10)
        assert time_height(recorder.graphs[0]) < 10
        assert time_height(recorder.graphs[1]) < 10

    def test_given_no_metrics_when_looking_then_says_so(
        self, recorder: Recorder
    ) -> None:
        """An empty view explains itself, and recovers."""
        QTest.keyClicks(recorder.view, "cmdn")
        during = texts(recorder.view)

        QTest.keyClick(recorder.view, Qt.Key.Key_C)

        assert "All metrics are hidden" in during
        assert "All metrics are hidden" not in texts(recorder.view)

    def test_given_hovered_graph_when_moving_then_all_show_line(
        self, recorder: Recorder
    ) -> None:
        """The same moment is marked in every graph."""
        recorder.graphs[1].hovered.emit(NOW - MINUTE)

        assert all(graph.cursor_texts() for graph in recorder.graphs)

    @pytest.mark.parametrize(
        ("steps", "age"),
        [([1], 0), ([1, 1], 36), ([1, 1, 1, -1], 36), ([1, 200], 3600)],
    )
    def test_given_keyboard_when_moving_line_then_stays_inside(
        self, recorder: Recorder, steps: list[int], age: int
    ) -> None:
        """The line starts at the end, and stops at both ends."""
        expected = HistoryGraph.cursor_texts
        _ = [recorder.view.move_cursor(step) for step in steps]
        moved = expected(recorder.graphs[0])

        recorder.view.set_cursor(NOW - age * SECOND)

        assert moved == expected(recorder.graphs[0])

    def test_given_line_turned_off_when_hovering_then_stays_hidden(
        self, recorder: Recorder
    ) -> None:
        """The line can be turned off."""
        recorder.view.set_cursor(NOW)

        recorder.view.set_line_enabled(False)
        recorder.graphs[0].hovered.emit(NOW)

        assert recorder.graphs[0].cursor_texts() == []

    def test_given_dialog_when_accepting_then_shows_custom_interval(
        self, recorder: Recorder
    ) -> None:
        """Any interval can be entered."""
        QTest.keyClick(recorder.view, Qt.Key.Key_F6)
        dialog = recorder.view.findChildren(IntervalDialog)[0]
        enter(dialog, OLD)

        click(dialog, "Show interval")

        assert recorder.requests[-1] == OLD
        assert checked(recorder.view) == ["Custom..."]

    def test_given_dialog_when_canceling_then_nothing_changes(
        self, recorder: Recorder
    ) -> None:
        """The checked button still tells what is shown."""
        click(recorder.view, "Custom...")
        dialog = recorder.view.findChildren(IntervalDialog)[0]

        click(dialog, "Cancel")

        assert recorder.requests == [LAST_HOUR]
        assert checked(recorder.view) == ["Hour"]


def enter(dialog: IntervalDialog, interval: Interval) -> None:
    """Enter both limits of an interval."""
    start, end = dialog.findChildren(QDateTimeEdit)
    start.setDateTime(QDateTime.fromMSecsSinceEpoch(interval.start))
    end.setDateTime(QDateTime.fromMSecsSinceEpoch(interval.end))


@pytest.fixture
def dialog(qtbot: QtBot) -> Iterator[IntervalDialog]:
    """Return a visible dialog that offers an old interval."""
    parent = QWidget()
    qtbot.addWidget(parent)
    dialog = IntervalDialog(OLD, lambda: NOW, parent)
    with qtbot.waitExposed(dialog):
        dialog.show()
    dialog.activateWindow()
    yield dialog


class TestIntervalDialog:
    """Tests for `IntervalDialog`."""

    @pytest.mark.parametrize("span", [DAY, 20 * SECOND])
    def test_given_seconds_when_opening_then_minutes_match_the_view(
        self, qtbot: QtBot, span: int
    ) -> None:
        """The fields round like the view, but nothing is cut off."""
        parent = QWidget()
        qtbot.addWidget(parent)
        interval = Interval(OLD.start + 5000, OLD.start + 5000 + span)

        dialog = IntervalDialog(interval, lambda: NOW, parent)

        fields = dialog.findChildren(QDateTimeEdit)
        shown = [field.dateTime().toMSecsSinceEpoch() for field in fields]
        end = interval.end - interval.end % MINUTE
        assert shown == [OLD.start, end]
        assert dialog.interval() == interval
        assert button(dialog, "Show interval").isEnabled()

    def test_given_seconds_when_changing_field_then_uses_whole_minute(
        self, qtbot: QtBot
    ) -> None:
        """An entered time has no hidden seconds."""
        parent = QWidget()
        qtbot.addWidget(parent)
        offered = Interval(OLD.start + 5000, OLD.end + 5000)
        dialog = IntervalDialog(offered, lambda: NOW, parent)
        end = dialog.findChildren(QDateTimeEdit)[1]

        end.setCurrentSection(QDateTimeEdit.Section.MinuteSection)
        end.stepBy(1)

        assert dialog.interval() == Interval(offered.start, OLD.end + MINUTE)

    @pytest.mark.parametrize(
        ("start", "end", "problem"),
        [
            (NOW - DAY, NOW - DAY, '"To" must be later than "From".'),
            (NOW - DAY, NOW - 2 * DAY, '"To" must be later than "From".'),
            (NOW - DAY, NOW + DAY, '"To" is in the future.'),
            (NOW + DAY, NOW + 2 * DAY, '"From" is in the future.'),
            (NOW - 400 * DAY, NOW, '"From" is too early.'),
        ],
    )
    def test_given_impossible_interval_when_entering_then_explains_it(
        self, dialog: IntervalDialog, start: int, end: int, problem: str
    ) -> None:
        """Anything can be entered, but only possible ones chosen."""
        enter(dialog, Interval(start, end))
        dialog.accept()

        assert dialog.interval() == Interval(start, end)
        assert not button(dialog, "Show interval").isEnabled()
        assert any(text.startswith(problem) for text in texts(dialog))
        assert dialog.isVisible()

    def test_given_problem_when_correcting_then_it_disappears(
        self, dialog: IntervalDialog
    ) -> None:
        """The dialog can be used as soon as nothing is wrong."""
        enter(dialog, Interval(OLD.start, OLD.start))

        enter(dialog, OLD)

        assert button(dialog, "Show interval").isEnabled()
        assert texts(dialog) == ["From", "To"]

    def test_given_typing_when_field_is_unfinished_then_stays_quiet(
        self, dialog: IntervalDialog
    ) -> None:
        """The user is not interrupted before finishing a field."""
        start, end = dialog.findChildren(QDateTimeEdit)
        end.setFocus()
        end.setSelectedSection(QDateTimeEdit.Section.YearSection)

        QTest.keyClicks(end, "2020")
        during = texts(dialog)
        start.setFocus()

        assert during == ["From", "To"]
        assert '"To" must be later than "From".' in texts(dialog)
