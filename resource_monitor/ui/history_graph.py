"""A graph of past values that can be zoomed and scrolled."""

from bisect import bisect_left
from collections.abc import Callable, Sequence
from functools import partial

import numpy as np
import pyqtgraph as pg
from numpy.typing import NDArray
from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPen

from resource_monitor.storage import (
    SECOND,
    Interval,
    MetricSummary,
    Point,
    Series,
)
from resource_monitor.ui.formatting import (
    MISSING,
    format_moment,
    format_rate_limit,
)
from resource_monitor.ui.graph import rate_limit
from resource_monitor.ui.theme import Metric, faded, theme_of

# Points that are further apart, in widths of the series, have missing
# samples between them. Neighbors can be up to two widths apart.
_MAX_DISTANCE = 2.5

_LABEL_CELLS = 10
_MIN_CELLS = 38
_LINE_WIDTH = 2
# Leaves more of the area behind the line visible.
_LINE_WIDTH_ON_AREA = 1
_MARK_RADIUS = 3
_GRID_OPACITY = 60


def middle_of(series: Series, point: Point) -> int:
    """Return the moment at which the graph shows a point.

    This is the middle of the time that the point covers, or the exact
    time if it is a single sample.
    """
    if series.width == SECOND:
        return point.timestamp
    return point.timestamp + series.width // 2


def to_line(
    series: Series, metric: str, sign: int = 1
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.int32]]:
    """Return a line through the averages of a metric.

    The line is interrupted where values are missing. Each part reaches
    from the start of its first point to the end of its last one, so
    that a single point is visible too.

    Args:
        series: The points.
        metric: The name of the metric.
        sign: -1 for a line that grows down.

    Returns:
        The times in seconds, the values, and for each of them whether
        it is joined to the next one.
    """
    times: list[float] = []
    values: list[float] = []
    joined: list[int] = []
    last: int | None = None

    def end_part() -> None:
        """Continue the line until the end of the last point."""
        if last is not None:
            times.append((last + series.width) / SECOND)
            values.append(values[-1])
            joined.append(0)

    for point in series.points:
        average = point.metrics[metric].average
        is_far = (
            last is not None
            and point.timestamp - last > _MAX_DISTANCE * series.width
        )
        if average is None or is_far:
            end_part()
            last = None
        if average is not None:
            middle = middle_of(series, point)
            if last is None and middle > point.timestamp:
                times.append(point.timestamp / SECOND)
                values.append(sign * average)
                joined.append(1)
            times.append(middle / SECOND)
            values.append(sign * average)
            joined.append(1)
            last = point.timestamp
    end_part()
    return (
        np.array(times, dtype=np.float64),
        np.array(values, dtype=np.float64),
        np.array(joined, dtype=np.int32),
    )


def to_ranges(
    series: Series, metric: str, sign: int = 1
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """Return where the values of each point differ.

    Args:
        series: The points.
        metric: The name of the metric.
        sign: -1 for a graph that grows down.

    Returns:
        The times in seconds, the lowest values, and the highest values.
        Points with only one value are left out.
    """
    times: list[float] = []
    lowest: list[float] = []
    highest: list[float] = []
    for point in series.points:
        summary = point.metrics[metric]
        low, high = summary.minimum, summary.maximum
        if low is None or high is None or low == high:
            continue
        times.append(point.timestamp / SECOND)
        lowest.append(sign * low)
        highest.append(sign * high)
    return (
        np.array(times, dtype=np.float64),
        np.array(lowest, dtype=np.float64),
        np.array(highest, dtype=np.float64),
    )


def _make_pen(color: QColor, width: int) -> QPen:
    """Return a pen with the same width at every zoom level."""
    pen = QPen(color, width)
    pen.setCosmetic(True)
    return pen


class HistoryGraph(pg.PlotWidget):
    """Shows an interval of one or two metrics as lines.

    A line shows the averages, and a paler area behind it reaches from
    the lowest to the highest values. With two metrics, the second one
    grows down. The mouse wheel zooms, and dragging scrolls.

    Signals:
        hovered: The time under the mouse in milliseconds, or None when
            the mouse leaves.
        moved: The new `Interval` after the user zoomed or scrolled.
    """

    hovered = Signal(object)
    moved = Signal(object)

    def __init__(
        self,
        metric: Metric,
        name: str,
        fields: Sequence[str],
        format_value: Callable[[float | None], str],
        limit: float | None = None,
        line_scale: int = 1,
    ) -> None:
        """Create an empty graph.

        Args:
            metric: Decides the color.
            name: Describes the graph to screen readers.
            fields: The names of one or two metrics of the samples.
            format_value: Turns a value into text for the cursor.
            limit: Top of the scale. If None, the values are rates and
                the scale follows them.
            line_scale: Makes the lines thicker, for an image with
                more pixels than the screen.
        """
        # PyQtGraph changes its palette while it is being created.
        self._is_built = False
        self._time_axis = pg.DateAxisItem()
        super().__init__(axisItems={"bottom": self._time_axis})
        self._metric = metric
        self._fields = tuple(fields)
        self._format_value = format_value
        self._fixed_limit = limit
        self._line_scale = line_scale
        self._limit = rate_limit(0) if limit is None else limit
        self._series = Series(SECOND, ())
        self._cursor: int | None = None
        self._is_first = True
        self._is_last = True
        self.setAccessibleName(name)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._plot = self.getPlotItem()
        self._box = self._plot.getViewBox()
        self._value_axis = self._plot.getAxis("left")
        # Otherwise, the background would be an image in a PDF file.
        self.setCacheMode(self.CacheModeFlag.CacheNone)
        self._plot.hideButtons()
        self._plot.setMenuEnabled(False)
        self._plot.setMouseEnabled(x=True, y=False)
        self._box.sigRangeChangedManually.connect(self._report_move)
        self._ranges = [
            pg.BarGraphItem(x0=[], x1=[], y0=[], y1=[]) for _ in fields
        ]
        self._lines = [pg.PlotCurveItem() for _ in fields]
        for item in (*self._ranges, *self._lines):
            self._plot.addItem(item)
        self._is_built = True
        self._show_scale()
        self._apply_font()
        self._apply_theme()

    @property
    def limit(self) -> float:
        """The value at the top of the scale."""
        return self._limit

    def set_interval(self, interval: Interval) -> None:
        """Show another interval. The values stay the same."""
        self._plot.setXRange(
            interval.start / SECOND, interval.end / SECOND, padding=0
        )
        # Otherwise, PyQtGraph would do this while it paints, which
        # makes Qt paint everything a second time.
        self._box.prepareForPaint()
        self.viewport().update()

    def set_series(self, series: Series) -> None:
        """Show other values."""
        self._series = series
        color = theme_of(self).metrics[self._metric]
        if self._fixed_limit is None:
            highest = (series.summarize(name).maximum for name in self._fields)
            self._limit = rate_limit(max(value or 0.0 for value in highest))
            self._show_scale()
        for name, sign, ranges, line in zip(
            self._fields, (1, -1), self._ranges, self._lines, strict=False
        ):
            times, values, joined = to_line(series, name, sign)
            line.setData(times, values, connect=joined)
            line.setPen(_make_pen(color, self._line_width()))
            times, lowest, highest = to_ranges(series, name, sign)
            ranges.setOpts(
                x0=times,
                x1=times + series.width / SECOND,
                y0=lowest,
                y1=highest,
            )
        self.viewport().update()

    def set_place(self, *, first: bool, last: bool) -> None:
        """Say where the graph is among others with the same interval.

        The first one shows the time at the cursor, and the last one the
        times below the graph.
        """
        self._is_first = first
        self._is_last = last
        self._apply_font()

    def set_cursor(self, timestamp: int | None) -> None:
        """Mark a moment, or no moment."""
        self._cursor = timestamp
        self.viewport().update()

    def cursor_texts(self, *, short: bool = False) -> list[str]:
        """Return one text per metric with its value at the cursor.

        The time is that of the cursor, so that it fits the times below
        the graph. The values are those of the nearest point. Without a
        cursor, there are no texts. The highest values are left out of
        short texts.
        """
        if self._cursor is None:
            return []
        point = self._point_at(self._cursor)
        if point is None:
            texts = [MISSING] * len(self._fields)
        else:
            texts = [
                self._format_value(point.metrics[name].average)
                if short
                else self._format_summary(point.metrics[name])
                for name in self._fields
            ]
        if self._is_first:
            texts[0] = f"{format_moment(self._cursor)}  {texts[0]}"
        return texts

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return a size that leaves room for the labels."""
        metrics = self.fontMetrics()
        cell, row = metrics.horizontalAdvance("0"), metrics.height()
        return QSize(cell * _MIN_CELLS, row * 5)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return the smallest size, because the layout stretches it."""
        return self.minimumSizeHint()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Scroll while dragging, and report the time at the mouse."""
        super().mouseMoveEvent(event)
        area = self._box.sceneBoundingRect()
        x = min(area.right(), max(area.left(), event.position().x()))
        moment = self._box.mapSceneToView(QPointF(x, area.top())).x()
        self.hovered.emit(round(moment * SECOND))

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        """Report that the mouse has left."""
        super().leaveEvent(event)
        self.hovered.emit(None)

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        """Follow a new theme or font."""
        super().changeEvent(event)
        if not self._is_built:
            return
        if event.type() == QEvent.Type.PaletteChange:
            self._apply_theme()
        elif event.type() == QEvent.Type.FontChange:
            self._apply_font()

    def drawBackground(  # noqa: N802 - Qt's name
        self, painter: QPainter, rect: QRectF | QRect
    ) -> None:
        """Draw lines at the top and in the middle of the scale.

        The grid of the vertical axis would cut the labels at its ends.
        """
        super().drawBackground(painter, rect)
        color = QColor(theme_of(self).muted)
        color.setAlpha(_GRID_OPACITY)
        painter.setPen(QPen(color, 1))
        area = self._box.sceneBoundingRect()
        for y in (area.top(), area.center().y()):
            painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))

    def drawForeground(  # noqa: N802 - Qt's name
        self, painter: QPainter, rect: QRectF | QRect
    ) -> None:
        """Draw a line at the cursor, with the values next to it.

        The values of a second metric are at the bottom. Dots mark the
        point that the values belong to.
        """
        if self._cursor is None:
            return
        area = self._box.sceneBoundingRect()
        x = self._box.mapViewToScene(QPointF(self._cursor / SECOND, 0)).x()
        if not area.left() <= x <= area.right() + 1:
            return
        x = min(x, area.right() - 1)
        theme = theme_of(self)
        painter.setPen(QPen(theme.text, 1, Qt.PenStyle.DotLine))
        painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
        self._draw_marks(painter, area)

        font = QFont(self.font())
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(theme.text)
        metrics = painter.fontMetrics()
        margin = metrics.horizontalAdvance("0")
        row = metrics.height()
        for text, short_text, top in zip(
            self.cursor_texts(),
            self.cursor_texts(short=True),
            (area.top(), area.bottom() - row),
            strict=False,
        ):
            width = metrics.horizontalAdvance(text) + margin
            if width > area.width():
                text = short_text
                width = metrics.horizontalAdvance(text) + margin
            left = x + margin / 2
            if left + width > area.right():
                left = max(area.left(), x - margin / 2 - width)
            box = QRectF(left, top, width, row)
            painter.fillRect(box, theme.background)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    def _draw_marks(self, painter: QPainter, area: QRectF) -> None:
        """Draw a dot on each line at the point next to the cursor."""
        point = None if self._cursor is None else self._point_at(self._cursor)
        if point is None:
            return
        painter.save()
        painter.setClipRect(area)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme_of(self).text)
        time = middle_of(self._series, point) / SECOND
        for name, sign in zip(self._fields, (1, -1), strict=False):
            average = point.metrics[name].average
            if average is not None:
                center = self._box.mapViewToScene(
                    QPointF(time, sign * average)
                )
                painter.drawEllipse(center, _MARK_RADIUS, _MARK_RADIUS)
        painter.restore()

    def _report_move(self) -> None:
        """Tell which interval the user has moved to."""
        start, end = self._box.viewRange()[0]
        self.moved.emit(Interval(round(start * SECOND), round(end * SECOND)))

    def _point_at(self, timestamp: int) -> Point | None:
        """Return the point next to a moment, or None in a gap."""
        points = self._series.points
        middle = partial(middle_of, self._series)
        index = bisect_left(points, timestamp, key=middle)
        near = points[max(0, index - 1) : index + 1]
        if not near:
            return None
        point = min(near, key=lambda p: abs(middle(p) - timestamp))
        distance = abs(middle(point) - timestamp)
        if distance > _MAX_DISTANCE / 2 * self._series.width:
            return None
        return point

    def _format_summary(self, summary: MetricSummary) -> str:
        """Return the average, and the highest value if it differs."""
        average = self._format_value(summary.average)
        highest = self._format_value(summary.maximum)
        if average == highest:
            return average
        return f"{average} (max {highest})"

    def _line_width(self) -> int:
        """Return a smaller width if an area is behind the line."""
        is_alone = self._series.width == SECOND
        width = _LINE_WIDTH if is_alone else _LINE_WIDTH_ON_AREA
        return width * self._line_scale

    def _show_scale(self) -> None:
        """Fit the vertical axis to the limit."""
        limit = self._limit
        if self._fixed_limit is None:
            end = format_rate_limit(limit)
            ticks = [(limit, end), (0.0, "0"), (-limit, end)]
        else:
            ticks = [
                (value, self._format_value(value))
                for value in (limit, limit / 2, 0.0)
            ]
        bottom = 0.0 if len(self._fields) == 1 else -limit
        self._value_axis.setTicks([ticks])
        self._plot.setYRange(bottom, limit, padding=0)

    def _apply_font(self) -> None:
        """Make room for the labels in the current font."""
        metrics = self.fontMetrics()
        cell, row = metrics.horizontalAdvance("0"), metrics.height()
        for axis in (self._value_axis, self._time_axis):
            axis.setTickFont(self.font())
            axis.setStyle(tickLength=0)
        # The same width in every graph keeps their times aligned.
        self._value_axis.setWidth(cell * _LABEL_CELLS)
        self._time_axis.setStyle(showValues=self._is_last)
        self._time_axis.setHeight(row + 4 if self._is_last else row / 2)
        # Half of the highest label is above the graph.
        self._plot.setContentsMargins(0, row / 2, cell, 0)

    def _apply_theme(self) -> None:
        """Take all colors from the current theme."""
        theme = theme_of(self)
        color = theme.metrics[self._metric]
        self.setBackground(theme.background)
        for axis in (self._value_axis, self._time_axis):
            axis.setPen(QPen(theme.muted, 1))
            axis.setTextPen(QPen(theme.muted, 1))
        self._time_axis.setGrid(_GRID_OPACITY)
        for line in self._lines:
            line.setPen(_make_pen(color, self._line_width()))
        quiet = faded(color, theme.background)
        for ranges in self._ranges:
            # The outline keeps bars visible that are less than a pixel
            # wide.
            ranges.setOpts(
                brush=quiet, pen=_make_pen(quiet, self._line_scale)
            )
