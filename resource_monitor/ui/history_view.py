"""The view of past values in an interval that the user chooses."""

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial

from PySide6.QtCore import QDateTime, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from resource_monitor.storage import (
    DAY,
    MINUTE,
    SECOND,
    SUMMARIES_KEPT,
    Interval,
    Series,
)
from resource_monitor.ui.formatting import (
    format_interval,
    format_percent,
    format_rate,
    format_width,
)
from resource_monitor.ui.history_graph import HistoryGraph
from resource_monitor.ui.theme import Metric
from resource_monitor.ui.widgets import KeyButton, Panel, make_label

# Intervals up to now, with the key and the text of their button.
PRESETS = (
    ("F1", "Hour", 60 * MINUTE),
    ("F2", "Day", DAY),
    ("F3", "Week", 7 * DAY),
    ("F4", "Month", 30 * DAY),
    ("F5", "Year", 365 * DAY),
)
MIN_SPAN = 10 * SECOND

# Milliseconds without movement before the visible interval is read.
_MOVEMENT_DELAY = 200
# Reading that takes longer than this is announced.
_LOADING_DELAY = 300

_ZOOM_FACTOR = 2
_CURSOR_STEPS = 100
_GAP = 8
_AREA_HELP = (
    "The line shows the average of each part. The area behind it reaches"
    " from the lowest to the highest value.\nZoom in to see every sample."
)
_PROBLEM_CELLS = 34
_PROBLEM_LINES = 3


def current_time() -> int:
    """Return the milliseconds since 1970, in UTC."""
    return round(time.time() * SECOND)


def fit_interval(start: int, end: int, now: int) -> Interval:
    """Return the closest interval that the history can contain.

    It keeps its length if possible, is not in the future, and does not
    begin before the oldest summary that is kept.
    """
    span = min(SUMMARIES_KEPT, max(MIN_SPAN, end - start))
    # A short interval grows around its middle.
    start = (start + end - span) // 2
    start = min(now - span, max(now - SUMMARIES_KEPT, start))
    return Interval(start, start + span)


def _to_minute(timestamp: int) -> int:
    """Return the start of the minute, which is what the user sees."""
    return timestamp - timestamp % MINUTE


def find_problem(interval: Interval, now: int) -> str:
    """Return why the user cannot choose an interval, or "".

    The start can be a minute too early, because time passes while the
    user enters the interval.
    """
    if interval.start > now:
        return '"From" is in the future. Enter a time that has passed.'
    if interval.start < now - SUMMARIES_KEPT - MINUTE:
        return '"From" is too early. The history is kept for one year.'
    if interval.end <= interval.start:
        return '"To" must be later than "From".'
    if interval.end > now:
        return '"To" is in the future. The latest possible time is now.'
    return ""


@dataclass(frozen=True, slots=True)
class Column:
    """A metric of the samples, with its name for the user."""

    name: str
    field: str
    format_value: Callable[[float | None], str]


@dataclass(frozen=True, slots=True)
class Section:
    """What one graph of the history and its statistics show.

    The graph shows one or two columns with the same unit. The table
    also shows the others.
    """

    metric: Metric
    key: str
    title: str
    description: str
    graph_columns: tuple[Column, ...]
    other_columns: tuple[Column, ...] = ()
    limit: float | None = None
    note: str = ""

    @property
    def columns(self) -> tuple[Column, ...]:
        """All columns of the table."""
        return self.graph_columns + self.other_columns

    def make_graph(self, line_scale: int = 1) -> HistoryGraph:
        """Return an empty graph for this section."""
        return HistoryGraph(
            self.metric,
            self.description,
            [column.field for column in self.graph_columns],
            self.graph_columns[0].format_value,
            self.limit,
            line_scale,
        )


SECTIONS = (
    Section(
        Metric.CPU,
        "C",
        "CPU",
        "CPU load in the chosen interval",
        (Column("Total", "cpu_percent", format_percent),),
        limit=100,
    ),
    Section(
        Metric.MEMORY,
        "M",
        "Memory",
        "Memory use in the chosen interval",
        (Column("Used", "memory_percent", format_percent),),
        (Column("Page file", "swap_percent", format_percent),),
        limit=100,
        note="Graph: used",
    ),
    Section(
        Metric.DISK,
        "D",
        "Disk",
        "Disk activity in the chosen interval",
        (
            Column("Read", "disk_read_rate", format_rate),
            Column("Write", "disk_write_rate", format_rate),
        ),
        (Column("Used", "disk_percent", format_percent),),
        note="Up: read   Down: write",
    ),
    Section(
        Metric.NETWORK,
        "N",
        "Network",
        "Network traffic in the chosen interval",
        (
            Column("Received", "network_received_rate", format_rate),
            Column("Sent", "network_sent_rate", format_rate),
        ),
        note="Up: received   Down: sent",
    ),
)

# Every table has room for this many columns, so that all graphs have
# the same width.
_TABLE_COLUMNS = max(len(section.columns) for section in SECTIONS)


class StatisticsTable(QWidget):
    """Average, lowest, and highest values, with a column per metric."""

    def __init__(self, columns: Sequence[Column]) -> None:
        """Create an empty table."""
        super().__init__()
        self._columns = tuple(columns)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(_GAP)
        grid.setVerticalSpacing(0)
        for row, text in enumerate(("Average", "Lowest", "Highest"), 1):
            grid.addWidget(make_label(text, muted=True), row, 0)
        self._labels: list[tuple[QLabel, QLabel, QLabel]] = []
        names = [column.name for column in columns]
        names += [""] * (_TABLE_COLUMNS - len(names))
        for position, name in enumerate(names, 1):
            grid.addWidget(
                make_label(name, bold=True, right=True, characters=10),
                0,
                position,
            )
        for position in range(1, len(columns) + 1):
            labels = (
                make_label(bold=True, right=True),
                make_label(right=True),
                make_label(right=True),
            )
            for row, label in enumerate(labels, 1):
                grid.addWidget(label, row, position)
            self._labels.append(labels)
        grid.setRowStretch(4, 1)

    def set_series(self, series: Series) -> None:
        """Show the statistics of a series."""
        for labels, column in zip(self._labels, self._columns, strict=True):
            summary = series.summarize(column.field)
            for label, value in zip(
                labels,
                (summary.average, summary.minimum, summary.maximum),
                strict=True,
            ):
                label.setText(column.format_value(value))

    def clear(self) -> None:
        """Remove the values, because they are of another interval."""
        for labels in self._labels:
            for label in labels:
                label.clear()


class IntervalDialog(QDialog):
    """Asks for the start and the end of an interval."""

    def __init__(
        self, interval: Interval, now: Callable[[], int], parent: QWidget
    ) -> None:
        """Create the dialog.

        Args:
            interval: The interval that is offered first.
            now: Returns the current time in milliseconds.
            parent: The widget that the dialog belongs to.
        """
        super().__init__(parent)
        self.setWindowTitle("Custom interval")
        self._now = now
        self._offered = interval
        self._start = self._make_field(interval.start, "From")
        self._end = self._make_field(interval.end, "To")
        self._problem = make_label(characters=_PROBLEM_CELLS)
        self._problem.setWordWrap(True)
        self._problem.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        # Room for the longest problem, so that nothing moves.
        self._problem.setMinimumHeight(
            _PROBLEM_LINES * self.fontMetrics().lineSpacing()
        )
        self._buttons = QDialogButtonBox()
        self._show_button = self._buttons.addButton(
            "Show interval", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self._buttons.addButton(QDialogButtonBox.StandardButton.Cancel)
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)

        grid = QGridLayout(self)
        grid.setContentsMargins(12, 12, 12, 12)
        grid.setSpacing(_GAP)
        grid.setColumnStretch(1, 1)
        grid.addWidget(make_label("From"), 0, 0)
        grid.addWidget(self._start, 0, 1)
        grid.addWidget(make_label("To"), 1, 0)
        grid.addWidget(self._end, 1, 1)
        grid.addWidget(self._problem, 2, 0, 1, 2)
        grid.addWidget(self._buttons, 3, 0, 1, 2)
        for field in (self._start, self._end):
            field.dateTimeChanged.connect(self._check)
        self._check()

    def interval(self) -> Interval:
        """Return the entered interval, which can be impossible.

        A field that still shows the offered minute stands for the exact
        time that was offered, so that nothing is lost by opening the
        dialog.
        """
        return Interval(
            self._read_field(self._start, self._offered.start),
            self._read_field(self._end, self._offered.end),
        )

    def accept(self) -> None:
        """Close the dialog, unless there is a problem to solve."""
        if self._check():
            super().accept()

    def _make_field(self, value: int, name: str) -> QDateTimeEdit:
        """Return a field for a local date and time."""
        field = QDateTimeEdit()
        field.setAccessibleName(name)
        field.setDisplayFormat("dd MMM yyyy HH:mm")
        field.setCalendarPopup(True)
        # Typing is checked only when the user has finished a field.
        field.setKeyboardTracking(False)
        field.setDateTime(QDateTime.fromMSecsSinceEpoch(_to_minute(value)))
        return field

    def _read_field(self, field: QDateTimeEdit, offered: int) -> int:
        """Return the time in a field, exact if it was not changed."""
        value = field.dateTime().toMSecsSinceEpoch()
        return offered if value == _to_minute(offered) else value

    def _check(self) -> bool:
        """Explain what is wrong, and return whether nothing is."""
        problem = find_problem(self.interval(), self._now())
        self._problem.setText(problem)
        self._show_button.setEnabled(not problem)
        return not problem


class HistoryView(QWidget):
    """Graphs and statistics of an interval, with zoom and scrolling.

    The view does not read the history itself. It asks for an interval
    with a signal, and ignores answers to earlier requests.

    Signals:
        requested: The `Interval` to read.
    """

    requested = Signal(object)

    def __init__(self, now: Callable[[], int] = current_time) -> None:
        """Create the view without any values.

        Args:
            now: Returns the current time in milliseconds.
        """
        super().__init__()
        self._now = now
        end = now()
        # The length of the chosen preset, or None for a custom one.
        self._preset: int | None = PRESETS[0][2]
        self._chosen = Interval(end - PRESETS[0][2], end)
        self._visible = self._chosen
        self._awaited: Interval | None = None
        # The last answer, with its interval.
        self._shown: tuple[Interval, Series] | None = None
        self._is_empty = False
        self._is_slow = False
        self._explanation = ""
        self._cursor: int | None = None
        self._line_enabled = True
        self._movement_timer = QTimer(
            self, singleShot=True, interval=_MOVEMENT_DELAY
        )
        self._movement_timer.timeout.connect(self._request)
        self._loading_timer = QTimer(
            self, singleShot=True, interval=_LOADING_DELAY
        )
        self._loading_timer.timeout.connect(self._announce_loading)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(_GAP)
        layout.addLayout(self._make_preset_row())
        layout.addLayout(self._make_range_row())
        layout.addLayout(self._make_metric_row())
        self._problem = make_label(bold=True)
        self._problem.setWordWrap(True)
        self._problem.hide()
        layout.addWidget(self._problem)
        self._graphs: list[HistoryGraph] = []
        self._tables: list[StatisticsTable] = []
        self._panels: list[Panel] = []
        for section in SECTIONS:
            layout.addWidget(self._make_panel(section), 1)
        # Keeps the controls at the top when all metrics are hidden.
        layout.addStretch()
        self._add_shortcuts()
        self._place_graphs()
        self._show_interval()

    def visible_series(self) -> Series | None:
        """Return what the graphs show in the visible interval.

        The result is None while the interval has not been read.
        """
        if self._shown is None or self._shown[0] != self._visible:
            return None
        return self._shown[1]

    def visible_interval(self) -> Interval:
        """Return the interval that the graphs show."""
        return self._visible

    def visible_metrics(self) -> tuple[Metric, ...]:
        """Return the metrics that are not hidden, from the top."""
        return tuple(
            section.metric
            for section, button in zip(
                SECTIONS, self._metric_buttons, strict=True
            )
            if button.isChecked()
        )

    def refresh(self) -> None:
        """Read the history up to now.

        If the user has zoomed, scrolled, or chosen an own interval, the
        view stays there.
        """
        if self._preset is not None and self._visible == self._chosen:
            self.choose_preset(self._preset)
        else:
            self._request()

    def choose_preset(self, span: int) -> None:
        """Show the last part of the history, of that length."""
        now = self._now()
        self._preset = span
        self._choose(Interval(now - span, now))

    def choose_custom(self, interval: Interval) -> None:
        """Show an interval of the user."""
        self._preset = None
        self._choose(fit_interval(interval.start, interval.end, self._now()))

    def ask_interval(self) -> None:
        """Let the user enter an interval, starting from this one."""
        self._mark_preset()
        dialog = IntervalDialog(self._visible, self._now, self)
        dialog.accepted.connect(lambda: self.choose_custom(dialog.interval()))
        dialog.finished.connect(dialog.deleteLater)
        dialog.open()

    def shift(self, direction: int) -> None:
        """Move by the visible length, to the past if negative."""
        distance = direction * self._visible.span
        self._move_to(
            self._visible.start + distance, self._visible.end + distance
        )
        self._request()

    def zoom(self, factor: float) -> None:
        """Show a longer or shorter interval around the same middle."""
        middle = (self._visible.start + self._visible.end) // 2
        half = round(self._visible.span * factor / 2)
        self._move_to(middle - half, middle + half)
        self._request()

    def reset_zoom(self) -> None:
        """Return to the interval that was chosen last."""
        self._visible = self._chosen
        self._show_interval()
        self._request()

    def show_series(self, interval: Interval, series: Series) -> None:
        """Show the answer to a request, unless it is outdated."""
        if not self._finish(interval):
            return
        self._shown = (interval, series)
        self._is_empty = not series.points
        self._explanation = "Line: every sample"
        if series.width > SECOND:
            width = format_width(series.width)
            self._explanation = f"{width} average, area: range"
        for graph, table in zip(self._graphs, self._tables, strict=True):
            graph.set_series(series)
            table.set_series(series)
        self._problem.hide()
        self._show_state()

    def show_problem(self, interval: Interval, problem: str) -> None:
        """Say why a request failed, unless it is outdated."""
        if not self._finish(interval):
            return
        self._shown = None
        self._is_empty = False
        self._explanation = ""
        for graph, table in zip(self._graphs, self._tables, strict=True):
            graph.set_series(Series(SECOND, ()))
            table.clear()
        self._problem.setText(
            f"The history could not be read. {problem}\n"
            "Choose an interval to try again."
        )
        self._problem.show()
        self._show_state()

    def set_cursor(self, timestamp: int | None) -> None:
        """Mark the same moment in every graph.

        This does nothing while the line is turned off.
        """
        if not self._line_enabled:
            return
        self._cursor = timestamp
        for graph in self._graphs:
            graph.set_cursor(timestamp)

    def set_line_enabled(self, enabled: bool) -> None:
        """Turn the line that marks a moment on, or hide it."""
        self.set_cursor(None)
        self._line_enabled = enabled

    def move_cursor(self, steps: int) -> None:
        """Move the line into the past, or back if negative.

        Without a line, it starts at the end of the interval.
        """
        start, end = self._visible.start, self._visible.end
        moment = end
        if self._cursor is not None:
            step = max(SECOND, self._visible.span // _CURSOR_STEPS)
            moment = self._cursor - steps * step
        self.set_cursor(min(end, max(start, moment)))

    def _make_preset_row(self) -> QHBoxLayout:
        """Return the buttons that choose an interval."""
        row = QHBoxLayout()
        row.setSpacing(_GAP)
        self._preset_buttons: dict[int | None, KeyButton] = {}
        for key, text, span in PRESETS:
            button = KeyButton(key, text)
            button.clicked.connect(partial(self.choose_preset, span))
            self._preset_buttons[span] = button
        custom = KeyButton("F6", "Custom...")
        custom.clicked.connect(self.ask_interval)
        self._preset_buttons[None] = custom
        for button in self._preset_buttons.values():
            button.setCheckable(True)
            row.addWidget(button)
        row.addStretch()
        return row

    def _make_range_row(self) -> QHBoxLayout:
        """Return the visible interval, and the buttons that move it."""
        self._range = make_label(bold=True)
        self._earlier = KeyButton("PgUp", "Earlier")
        self._earlier.clicked.connect(lambda: self.shift(-1))
        self._later = KeyButton("PgDn", "Later")
        self._later.clicked.connect(lambda: self.shift(1))
        self._reset = KeyButton("0", "Reset zoom")
        self._reset.clicked.connect(self.reset_zoom)
        row = QHBoxLayout()
        row.setSpacing(_GAP)
        row.addWidget(self._range)
        row.addStretch()
        row.addWidget(self._earlier)
        row.addWidget(self._later)
        row.addWidget(self._reset)
        return row

    def _make_metric_row(self) -> QHBoxLayout:
        """Return the buttons that show or hide each metric."""
        row = QHBoxLayout()
        row.setSpacing(_GAP)
        row.addWidget(make_label("Show", muted=True))
        self._metric_buttons: list[KeyButton] = []
        for section in SECTIONS:
            button = KeyButton(section.key, section.title)
            button.setCheckable(True)
            button.setChecked(True)
            button.toggled.connect(self._place_graphs)
            self._metric_buttons.append(button)
            row.addWidget(button)
        row.addStretch()
        self._state = make_label(bold=True)
        row.addWidget(self._state)
        return row

    def _make_panel(self, section: Section) -> Panel:
        """Return the graph and the statistics of a metric."""
        graph = section.make_graph()
        graph.hovered.connect(self.set_cursor)
        graph.moved.connect(self._follow)
        table = StatisticsTable(section.columns)
        panel = Panel(section.title, section.metric)
        panel.set_note(section.note)
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2 * _GAP)
        layout.addWidget(graph, 1)
        layout.addWidget(table)
        self._graphs.append(graph)
        self._tables.append(table)
        self._panels.append(panel)
        return panel

    def _add_shortcuts(self) -> None:
        """Connect the keys, which work only while the view is shown."""
        buttons = [
            (key, self._preset_buttons[span]) for key, _, span in PRESETS
        ]
        buttons += [
            ("F6", self._preset_buttons[None]),
            ("PgUp", self._earlier),
            ("PgDown", self._later),
            ("0", self._reset),
        ]
        buttons += [
            (section.key, button)
            for section, button in zip(
                SECTIONS, self._metric_buttons, strict=True
            )
        ]
        for key, button in buttons:
            QShortcut(QKeySequence(key), self).activated.connect(button.click)
        # On many keyboards, plus needs Shift and shares a key with "=".
        for key, factor in (
            ("+", 1 / _ZOOM_FACTOR),
            ("=", 1 / _ZOOM_FACTOR),
            ("-", _ZOOM_FACTOR),
        ):
            QShortcut(QKeySequence(key), self).activated.connect(
                partial(self.zoom, factor)
            )

    def _choose(self, interval: Interval) -> None:
        """Show an interval that "Reset zoom" returns to."""
        self._chosen = self._visible = interval
        self._show_interval()
        self._request()

    def _follow(self, interval: Interval) -> None:
        """Take over the interval that the user moved a graph to.

        It is read when the movement stops.
        """
        self._move_to(interval.start, interval.end)
        self._movement_timer.start()

    def _move_to(self, start: int, end: int) -> None:
        """Show another interval, as far as the history allows it."""
        self._visible = fit_interval(start, end, self._now())
        self._show_interval()

    def _show_interval(self) -> None:
        """Show the visible interval in the graphs and the controls."""
        # Until it is read, an earlier answer would not fit.
        self._awaited = None
        for graph in self._graphs:
            graph.set_interval(self._visible)
        self._range.setText(
            format_interval(self._visible.start, self._visible.end)
        )
        self._reset.setEnabled(self._visible != self._chosen)
        self._mark_preset()

    def _mark_preset(self) -> None:
        """Check only the button of the chosen interval."""
        for span, button in self._preset_buttons.items():
            button.setChecked(span == self._preset)

    def _request(self) -> None:
        """Ask for the visible interval."""
        self._movement_timer.stop()
        self._awaited = self._visible
        if not self._loading_timer.isActive():
            self._loading_timer.start()
        self.requested.emit(self._visible)

    def _finish(self, interval: Interval) -> bool:
        """Return whether this is the awaited answer, and note it."""
        if interval != self._awaited:
            return False
        self._awaited = None
        self._loading_timer.stop()
        self._is_slow = False
        return True

    def _announce_loading(self) -> None:
        """Say that reading takes a while, and hide old statistics."""
        self._is_slow = True
        for table in self._tables:
            table.clear()
        self._show_state()

    def _place_graphs(self) -> None:
        """Show the chosen metrics, with the times below the last."""
        shown = [
            index
            for index, button in enumerate(self._metric_buttons)
            if button.isChecked()
        ]
        for index, (panel, graph) in enumerate(
            zip(self._panels, self._graphs, strict=True)
        ):
            panel.setVisible(index in shown)
            graph.set_place(
                first=index == min(shown, default=-1),
                last=index == max(shown, default=-1),
            )
        self._show_state()

    def _show_state(self) -> None:
        """Explain the graphs, or why there is nothing to see."""
        if self._is_slow:
            text = "Loading..."
        elif not any(button.isChecked() for button in self._metric_buttons):
            text = "All metrics are hidden"
        elif self._is_empty:
            text = "No data in this interval"
        else:
            text = self._explanation
        self._state.setToolTip(_AREA_HELP if "area" in text else "")
        self._state.setText(text)
