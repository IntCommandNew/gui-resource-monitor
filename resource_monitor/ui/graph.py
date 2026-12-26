"""A time graph made of dots, in the style of terminal monitors."""

import math
from collections.abc import Callable, Sequence
from itertools import count

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from resource_monitor.ui.formatting import (
    MISSING,
    format_age,
    format_rate_limit,
)
from resource_monitor.ui.theme import Metric, faded, theme_of

SPAN_SECONDS = 300

# Each value describes the time since the previous sample. After a
# longer break, it describes only the last second.
_MAX_STEP = 2500
_DEFAULT_STEP = 1000

_SPAN = SPAN_SECONDS * 1000
_DOTS_PER_CELL = 2
_DOTS_PER_ROW = 4
_BRIGHT_DOTS = 2
_RATE_LABEL_CELLS = 9
_PERCENT_LABEL_CELLS = 5
_MIN_RATE_LIMIT = 100 * 1024
_MINUTE_CELLS = 11

type Values = Sequence[float | None]


def to_columns(
    timestamps: Sequence[int], values: Values, size: int
) -> list[float | None]:
    """Return the highest value in each of the graph's columns.

    The columns divide the last `SPAN_SECONDS` before the newest sample.
    Their limits are fixed in time, so a column keeps its height while
    it moves to the left. A column without values is None.
    """
    columns: list[float | None] = [None] * size
    if not timestamps or size == 0:
        return columns
    width = _SPAN / size
    first = math.ceil(timestamps[-1] / width) - size
    previous = None
    for timestamp, value in zip(timestamps, values, strict=True):
        step = _DEFAULT_STEP
        if previous is not None and 0 < timestamp - previous <= _MAX_STEP:
            step = timestamp - previous
        previous = timestamp
        if value is None:
            continue
        begin = math.floor((timestamp - step) / width) - first
        end = math.ceil(timestamp / width) - first
        for index in range(max(0, begin), min(size, end)):
            column = columns[index]
            columns[index] = value if column is None else max(column, value)
    return columns


def rate_limit(highest: float) -> float:
    """Return a round upper limit for a graph of bytes per second.

    It is at least 100 KB, so that tiny traffic does not look large.
    """
    limits = (
        float(number * 1024**power)
        for power in count(1)
        for number in (1, 2, 5, 10, 20, 50, 100, 200, 500)
    )
    needed = max(highest, _MIN_RATE_LIMIT)
    return next(limit for limit in limits if limit >= needed)


class DotGraph(QWidget):
    """Shows the last five minutes of one or two series.

    With two series, the first one grows up from the middle and the
    second one down, both on the same scale. Missing values stay empty,
    while a zero is shown as a single dot.

    Signals:
        hovered: The age in seconds of the moment under the mouse, or
            None when the mouse leaves.
    """

    hovered = Signal(object)

    def __init__(
        self,
        metric: Metric,
        name: str,
        format_value: Callable[[float | None], str],
        limit: float | None = None,
        *,
        shows_age: bool = False,
    ) -> None:
        """Create an empty graph.

        Args:
            metric: Decides the color.
            name: Describes the graph to screen readers.
            format_value: Turns a value into text for the cursor.
            limit: Top of the scale. If None, the values are rates and
                the scale follows them.
            shows_age: Whether the cursor also tells the time.
        """
        super().__init__()
        self._metric = metric
        self._format_value = format_value
        self._fixed_limit = limit
        self._limit = rate_limit(0) if limit is None else limit
        self._shows_age = shows_age
        self._timestamps: Sequence[int] = ()
        self._series: tuple[Values, ...] = ((),)
        self._cursor: int | None = None
        self.setAccessibleName(name)
        self.setMouseTracking(True)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )

    @property
    def limit(self) -> float:
        """The value at the top of the scale."""
        return self._limit

    def scale_labels(self) -> tuple[str, str, str]:
        """Return the texts at the top, middle, and bottom."""
        if self._fixed_limit is None:
            end = format_rate_limit(self._limit)
            return end, "0", end
        return (
            self._format_value(self._limit),
            self._format_value(self._limit / 2),
            self._format_value(0),
        )

    def set_samples(self, timestamps: Sequence[int], *series: Values) -> None:
        """Show one or two series, ordered from oldest to newest."""
        self._timestamps = timestamps
        self._series = series
        if self._fixed_limit is None:
            known = (
                value
                for values in series
                for value in values
                if value is not None
            )
            self._limit = rate_limit(max(known, default=0.0))
        self.update()

    def set_cursor(self, age: int | None) -> None:
        """Mark the moment that many seconds ago, or no moment."""
        self._cursor = age
        self.update()

    def cursor_text(self) -> str:
        """Return the values at the cursor, or "" without a cursor."""
        if self._cursor is None or not self._timestamps:
            return ""
        target = self._timestamps[-1] - self._cursor * 1000
        index = min(
            range(len(self._timestamps)),
            key=lambda i: abs(self._timestamps[i] - target),
        )
        if abs(self._timestamps[index] - target) > _DEFAULT_STEP:
            text = MISSING
        else:
            text = " / ".join(
                self._format_value(values[index]) for values in self._series
            )
        if self._shows_age:
            return f"{format_age(self._cursor)}  {text}"
        return text

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return a size that leaves room for the labels."""
        return QSize(self._cell() * 34, self.fontMetrics().height() * 6)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Report the moment under the mouse."""
        area = self._area()
        share = (area.right() - event.position().x()) / area.width()
        self.hovered.emit(round(min(1.0, max(0.0, share)) * SPAN_SECONDS))

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        """Report that the mouse has left."""
        self.hovered.emit(None)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Draw the dots, the labels, and the cursor."""
        painter = QPainter(self)
        area = self._area()
        if len(self._series) == 1:
            self._draw_dots(painter, area, self._series[0], down=False)
        else:
            upper, lower = QRectF(area), QRectF(area)
            upper.setBottom(area.center().y())
            lower.setTop(area.center().y())
            self._draw_dots(painter, upper, self._series[0], down=False)
            self._draw_dots(painter, lower, self._series[1], down=True)
        self._draw_labels(painter, area)
        self._draw_cursor(painter, area)

    def _cell(self) -> int:
        """Return the width of one character."""
        return max(1, self.fontMetrics().horizontalAdvance("0"))

    def _area(self) -> QRectF:
        """Return the part of the widget that holds the dots."""
        is_rate = self._fixed_limit is None
        cells = _RATE_LABEL_CELLS if is_rate else _PERCENT_LABEL_CELLS
        left = self._cell() * cells
        return QRectF(
            left,
            0,
            max(1, self.width() - left),
            max(1, self.height() - self.fontMetrics().height()),
        )

    def _draw_dots(
        self, painter: QPainter, area: QRectF, values: Values, *, down: bool
    ) -> None:
        """Draw one series from the bottom up, or from the top down.

        Whole columns are filled first and then cut into dots by lines,
        which takes far fewer steps than drawing every dot.
        """
        theme = theme_of(self)
        color = theme.metrics[self._metric]
        quiet = faded(color, theme.background)
        # Whole pixels of the screen keep all dots the same size.
        ratio = self.devicePixelRatioF()
        row = self.fontMetrics().height()
        pitch_x = max(2, round(self._cell() * ratio / _DOTS_PER_CELL)) / ratio
        pitch_y = max(2, round(row * ratio / _DOTS_PER_ROW)) / ratio
        gap = max(1, round(pitch_x * ratio * 0.35)) / ratio
        rows = max(1, int(area.height() / pitch_y))
        columns = to_columns(
            self._timestamps, values, int(area.width() / pitch_x)
        )
        left = area.right() - len(columns) * pitch_x
        base = area.top() if down else area.bottom()

        for index, value in enumerate(columns):
            if value is None:
                continue
            dots = round(value / self._limit * rows)
            height = min(rows, max(1, dots)) * pitch_y
            bright = min(height, _BRIGHT_DOTS * pitch_y)
            x = left + index * pitch_x
            top = base if down else base - height
            bright_top = base + height - bright if down else top
            width = pitch_x - gap
            painter.fillRect(QRectF(x, top, width, height), quiet)
            painter.fillRect(QRectF(x, bright_top, width, bright), color)
        for index in range(rows):
            y = base + index * pitch_y if down else base - index * pitch_y
            painter.fillRect(
                QRectF(left, y if down else y - gap, area.right() - left, gap),
                theme.background,
            )

    def _draw_labels(self, painter: QPainter, area: QRectF) -> None:
        """Draw the scale on the left and the time below."""
        painter.setPen(theme_of(self).muted)
        row = self.fontMetrics().height()
        middle = area.center().y() - row / 2
        for label, y in zip(
            self.scale_labels(),
            (area.top(), middle, area.bottom() - row),
            strict=True,
        ):
            painter.drawText(
                QRectF(0, y, area.left() - self._cell(), row),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                label,
            )

        minutes = SPAN_SECONDS // 60
        minute_width = area.width() / minutes
        step = 1 if minute_width >= _MINUTE_CELLS * self._cell() else 2
        for minute in range(step, minutes, step):
            x = area.right() - minute * minute_width
            painter.drawText(
                QRectF(x - 100, area.bottom(), 200, row),
                Qt.AlignmentFlag.AlignCenter,
                format_age(minute * 60),
            )
        painter.drawText(
            QRectF(area.right() - 100, area.bottom(), 100, row),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            format_age(0),
        )

    def _draw_cursor(self, painter: QPainter, area: QRectF) -> None:
        """Draw a line at the cursor, with the values next to it."""
        text = self.cursor_text()
        if self._cursor is None or not text:
            return
        theme = theme_of(self)
        x = area.right() - self._cursor / SPAN_SECONDS * area.width()
        x = min(x, area.right() - 1)
        painter.setPen(QPen(theme.text, 1, Qt.PenStyle.DotLine))
        painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))

        font = self.font()
        font.setBold(True)
        painter.setFont(font)
        margin = self._cell()
        width = painter.fontMetrics().horizontalAdvance(text) + margin
        left = x + margin / 2
        if left + width > area.right():
            left = x - margin / 2 - width
        box = QRectF(left, area.top(), width, self.fontMetrics().height())
        painter.fillRect(box, theme.background)
        painter.setPen(theme.text)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)
