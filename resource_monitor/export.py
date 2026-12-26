"""Save graphs and their statistics as a JPEG or PDF file.

A file has one landscape A4 page. The page is made of the same widgets
as the history, but always with the colors for paper. Use this module
from the main thread only.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QIODevice,
    QMarginsF,
    QPoint,
    QSaveFile,
    QSize,
)
from PySide6.QtGui import (
    QFont,
    QImage,
    QImageWriter,
    QPageLayout,
    QPageSize,
    QPainter,
    QPaintEvent,
    QPdfWriter,
)
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from resource_monitor.sample import Sample
from resource_monitor.storage import (
    METRICS,
    SECOND,
    Interval,
    MetricSummary,
    Point,
    Series,
)
from resource_monitor.ui.formatting import format_interval, format_width
from resource_monitor.ui.graph import SPAN_SECONDS
from resource_monitor.ui.history_graph import HistoryGraph
from resource_monitor.ui.history_view import (
    SECTIONS,
    Section,
    StatisticsTable,
)
from resource_monitor.ui.theme import (
    PAPER,
    Metric,
    faded,
    make_font,
    make_palette,
    theme_of,
)
from resource_monitor.ui.widgets import Panel, make_label

_CREATOR = "Resource Monitor"

# An A4 page at 300 dots per inch, and how many of these dots each pixel
# of the widgets gets. The widgets are laid out for 96 pixels per inch.
_DOTS_PER_INCH = 300
_IMAGE_SIZE = QSize(3508, 2480)
_SCALE = _DOTS_PER_INCH / 96
_PAGE_SIZE = QSize(1123, 794)
_DOTS_PER_METER = round(_DOTS_PER_INCH / 0.0254)
_JPEG_QUALITY = 95

_MARGIN = 40
_GAP = 8
_FONT_PIXELS = 13
_TITLE_PIXELS = 20
_MARK_CELLS = 3


@dataclass(frozen=True, slots=True)
class Report:
    """What an exported file shows.

    The series covers the interval, and `created` is a time in
    milliseconds since 1970, in UTC.
    """

    title: str
    interval: Interval
    series: Series
    metrics: tuple[Metric, ...]
    created: int


def make_live_report(samples: Sequence[Sample], created: int) -> Report:
    """Return a report of the last five minutes before the last sample.

    There must be at least one sample. Older ones are left out.
    """
    end = samples[-1].timestamp
    interval = Interval(end - SPAN_SECONDS * SECOND, end)
    points = [
        _to_point(sample)
        for sample in samples
        if interval.start <= sample.timestamp <= end
    ]
    # They are out of order if the clock was changed.
    points.sort(key=lambda point: point.timestamp)
    return Report(
        "Resource usage, last 5 minutes",
        interval,
        Series(SECOND, tuple(points)),
        tuple(Metric),
        created,
    )


def suggest_name(report: Report) -> str:
    """Return a file name with the creation time, without an ending."""
    created = datetime.fromtimestamp(report.created / SECOND)
    return f"{_CREATOR} {created:%Y-%m-%d %H-%M-%S}"


def export_report(report: Report, path: Path) -> None:
    """Save a report as the kind of file that the name ends with.

    An existing file is replaced only when the new one is complete.

    Raises:
        ValueError: The name does not end with .pdf, .jpg, or .jpeg.
        OSError: The file cannot be written.
    """
    kind = path.suffix.lower()
    if kind == ".pdf":
        content = _to_pdf(draw_report(report), report.title)
    elif kind in (".jpg", ".jpeg"):
        content = _to_jpeg(draw_report(report))
    else:
        raise ValueError('The name must end with ".pdf" or ".jpg".')
    file = QSaveFile(str(path))
    if (
        not file.open(QIODevice.OpenModeFlag.WriteOnly)
        or file.write(content) != content.size()
        or not file.commit()
    ):
        raise OSError(file.errorString())


def draw_report(report: Report) -> QImage:
    """Return the page as an image, ready to be printed."""
    page = ReportPage(report)
    page.resize(_PAGE_SIZE)
    image = QImage(_IMAGE_SIZE, QImage.Format.Format_RGB32)
    image.fill(PAPER.background)
    image.setDevicePixelRatio(_SCALE)
    page.render(image, QPoint())
    page.deleteLater()
    image.setDevicePixelRatio(1)
    image.setDotsPerMeterX(_DOTS_PER_METER)
    image.setDotsPerMeterY(_DOTS_PER_METER)
    return image


class ReportPage(QWidget):
    """The content of an exported file.

    It has a title, the interval, and the creation time, and below them
    a graph with a legend and statistics for each metric.
    """

    def __init__(self, report: Report) -> None:
        """Create the page for a report."""
        super().__init__()
        # The size on paper does not depend on the system's text size.
        font = make_font()
        font.setPixelSize(_FONT_PIXELS)
        self.setFont(font)
        self.setPalette(make_palette(PAPER))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN)
        layout.setSpacing(_GAP)
        layout.addLayout(self._make_header(report))
        sections = [s for s in SECTIONS if s.metric in report.metrics]
        for section in sections:
            graph = HistoryGraph(
                section.metric,
                section.description,
                section.graph_fields,
                section.format_value,
                section.limit,
                line_scale=round(_SCALE),
            )
            graph.set_place(
                first=section is sections[0], last=section is sections[-1]
            )
            graph.set_interval(report.interval)
            graph.set_series(report.series)
            layout.addWidget(self._make_panel(section, graph, report), 1)

    def _make_header(self, report: Report) -> QGridLayout:
        """Return the texts that apply to all graphs."""
        title = make_label(report.title)
        font = QFont()
        font.setPixelSize(_TITLE_PIXELS)
        font.setBold(True)
        title.setFont(font)
        interval = format_interval(report.interval.start, report.interval.end)
        created = datetime.fromtimestamp(report.created / SECOND)
        lines = "Lines: every sample"
        if report.series.width > SECOND:
            width = format_width(report.series.width)
            lines = f"Lines: {width} average"
        header = QGridLayout()
        header.setVerticalSpacing(0)
        header.setColumnStretch(0, 1)
        header.addWidget(title, 0, 0)
        header.addWidget(make_label(interval, bold=True), 1, 0)
        header.addWidget(
            make_label(
                f"Created {created:%d %b %Y %H:%M:%S}", muted=True, right=True
            ),
            0,
            1,
        )
        header.addWidget(make_label(lines, muted=True, right=True), 1, 1)
        return header

    def _make_panel(
        self, section: Section, graph: HistoryGraph, report: Report
    ) -> Panel:
        """Return a graph with its statistics and its legend."""
        table = StatisticsTable(
            section.names, section.fields, section.format_value
        )
        table.set_series(report.series)
        side = QVBoxLayout()
        side.setSpacing(_GAP // 2)
        side.addWidget(table)
        side.addLayout(_make_legend(section, report.series.width > SECOND))
        side.addStretch(1)
        panel = Panel(section.title, section.metric)
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2 * _GAP)
        layout.addWidget(graph, 1)
        layout.addLayout(side)
        return panel


class LegendMark(QWidget):
    """A short piece of a line, or of the area behind it."""

    def __init__(self, metric: Metric, *, is_area: bool) -> None:
        """Create a mark in the color of the metric."""
        super().__init__()
        self._metric = metric
        self._is_area = is_area

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return a size that fits next to a text."""
        metrics = self.fontMetrics()
        return QSize(
            metrics.horizontalAdvance("0" * _MARK_CELLS), metrics.height()
        )

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Draw the mark in the middle."""
        theme = theme_of(self)
        color = theme.metrics[self._metric]
        height = 2
        if self._is_area:
            color = faded(color, theme.background)
            height = self.height() // 2
        top = (self.height() - height) // 2
        QPainter(self).fillRect(0, top, self.width(), height, color)


def _make_legend(section: Section, has_areas: bool) -> QGridLayout:
    """Return an explanation of everything that a graph draws."""
    names = list(section.names[: len(section.graph_fields)])
    if len(names) == 2:
        names = [f"{names[0]} (up)", f"{names[1]} (down)"]
    entries = [(name, False) for name in names]
    if has_areas:
        entries.append(("Lowest to highest", True))
    legend = QGridLayout()
    legend.setHorizontalSpacing(_GAP)
    legend.setVerticalSpacing(0)
    legend.setColumnStretch(1, 1)
    for row, (name, is_area) in enumerate(entries):
        legend.addWidget(LegendMark(section.metric, is_area=is_area), row, 0)
        legend.addWidget(make_label(name), row, 1)
    return legend


def _to_point(sample: Sample) -> Point:
    """Return a point that stands for a single sample."""
    values: dict[str, float | None] = {
        name: getattr(sample, name) for name in METRICS
    }
    return Point(
        sample.timestamp,
        {
            name: MetricSummary(value, value, value, int(value is not None))
            for name, value in values.items()
        },
    )


def _to_jpeg(image: QImage) -> QByteArray:
    """Return the content of a JPEG file."""
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QImageWriter(buffer, QByteArray(b"jpeg"))
    writer.setQuality(_JPEG_QUALITY)
    if not writer.write(image):
        raise OSError(writer.errorString())
    return buffer.data()


def _to_pdf(image: QImage, title: str) -> QByteArray:
    """Return the content of a PDF file with the image as its page."""
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QPdfWriter(buffer)
    writer.setTitle(title)
    writer.setCreator(_CREATOR)
    writer.setResolution(_DOTS_PER_INCH)
    writer.setPageLayout(
        QPageLayout(
            QPageSize(QPageSize.PageSizeId.A4),
            QPageLayout.Orientation.Landscape,
            QMarginsF(),
        )
    )
    painter = QPainter(writer)
    # Without this, the texts would have the noise of a JPEG file.
    painter.setRenderHint(QPainter.RenderHint.LosslessImageRendering)
    painter.drawImage(painter.viewport(), image)
    painter.end()
    return buffer.data()
