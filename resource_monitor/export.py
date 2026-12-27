"""Save graphs and their statistics as a JPEG or PDF file.

A file has one landscape A4 page. The page is made of the widgets of the
window, but always with the colors for paper. In a PDF file, the graphs
are lines and areas, and the text can be selected.

Only `save_page` may be called from any thread. Everything else needs
the main thread, because it uses widgets.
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

from resource_monitor.sample import Details, Sample, TopPrograms
from resource_monitor.storage import SECOND, Interval, Series
from resource_monitor.ui.formatting import format_interval, format_width
from resource_monitor.ui.graph import SPAN_SECONDS
from resource_monitor.ui.history_graph import HistoryGraph
from resource_monitor.ui.history_view import (
    SECTIONS,
    Section,
    StatisticsTable,
)
from resource_monitor.ui.live_view import LiveView
from resource_monitor.ui.theme import (
    PAPER,
    Metric,
    faded,
    make_palette,
    make_paper_font,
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
    """What a file of the History page shows.

    The series covers the interval, and `created` is a time in
    milliseconds since 1970, in UTC.
    """

    title: str
    interval: Interval
    series: Series
    metrics: tuple[Metric, ...]
    created: int


@dataclass(frozen=True, slots=True)
class LiveReport:
    """What a file of the Live page shows.

    The samples are those in the interval, from oldest to newest, and
    there is at least one. The programs are None if they are not known.
    """

    title: str
    interval: Interval
    samples: tuple[Sample, ...]
    details: Details
    programs: TopPrograms | None
    created: int


def make_live_report(
    samples: Sequence[Sample],
    details: Details,
    programs: TopPrograms | None,
    created: int,
) -> LiveReport:
    """Return a report of the last five minutes before the last sample.

    There must be at least one sample. Older ones are left out.
    """
    end = samples[-1].timestamp
    interval = Interval(end - SPAN_SECONDS * SECOND, end)
    return LiveReport(
        "Resource usage, last 5 minutes",
        interval,
        tuple(
            sample
            for sample in samples
            if interval.start <= sample.timestamp <= end
        ),
        details,
        programs,
        created,
    )


def suggest_name(report: Report | LiveReport) -> str:
    """Return a file name with the creation time, without an ending."""
    created = datetime.fromtimestamp(report.created / SECOND)
    return f"{_CREATOR} {created:%Y-%m-%d %H-%M-%S}"


def draw_report(
    report: Report | LiveReport, path: Path
) -> QByteArray | QImage:
    """Return the page for the kind of file that the name ends with.

    Returns:
        The content of a PDF file, or the image for a JPEG file.

    Raises:
        ValueError: The name does not end with .pdf, .jpg, or .jpeg.
    """
    kind = path.suffix.lower()
    if kind not in (".pdf", ".jpg", ".jpeg"):
        raise ValueError('The name must end with ".pdf" or ".jpg".')
    page = ReportPage(report)
    # The content of a very long page is made smaller to fit the paper.
    needed = page.minimumSizeHint()
    page.resize(
        _PAGE_SIZE
        * max(
            1,
            needed.width() / _PAGE_SIZE.width(),
            needed.height() / _PAGE_SIZE.height(),
        )
    )
    drawn = _to_pdf(page) if kind == ".pdf" else _to_image(page)
    page.deleteLater()
    return drawn


def save_page(page: QByteArray | QImage, path: Path) -> None:
    """Save the result of `draw_report`, from any thread.

    An existing file is replaced only when the new one is complete.

    Raises:
        OSError: The file cannot be written.
    """
    content = _to_jpeg(page) if isinstance(page, QImage) else page
    file = QSaveFile(str(path))
    if (
        not file.open(QIODevice.OpenModeFlag.WriteOnly)
        or file.write(content) != content.size()
        or not file.commit()
    ):
        raise OSError(file.errorString())


class ReportPage(QWidget):
    """The content of an exported file.

    It has a title, the interval, and the creation time. Below them is
    the content of the Live page, or a graph with a legend and
    statistics for each metric of the history.

    Attributes:
        title: The title of the document.
    """

    def __init__(self, report: Report | LiveReport) -> None:
        """Create the page for a report."""
        super().__init__()
        self.title = report.title
        self.setFont(make_paper_font(_FONT_PIXELS))
        self.setPalette(make_palette(PAPER))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN)
        layout.setSpacing(_GAP)
        layout.addLayout(self._make_header(report))
        if isinstance(report, LiveReport):
            view = LiveView()
            view.show_samples(report.samples, report.details)
            view.show_programs(report.programs)
            layout.addWidget(view, 1)
        else:
            self._add_history(layout, report)

    def _add_history(self, layout: QVBoxLayout, report: Report) -> None:
        """Add a panel for each metric of the report."""
        sections = [s for s in SECTIONS if s.metric in report.metrics]
        for section in sections:
            graph = section.make_graph(line_scale=round(_SCALE))
            graph.set_place(
                first=section is sections[0], last=section is sections[-1]
            )
            graph.set_interval(report.interval)
            graph.set_series(report.series)
            layout.addWidget(self._make_panel(section, graph, report), 1)

    def _make_header(self, report: Report | LiveReport) -> QGridLayout:
        """Return the texts that apply to all graphs."""
        title = make_label(report.title)
        font = QFont()
        font.setPixelSize(_TITLE_PIXELS)
        font.setBold(True)
        title.setFont(font)
        interval = format_interval(report.interval.start, report.interval.end)
        created = datetime.fromtimestamp(report.created / SECOND)
        lines = "Lines: every sample"
        if isinstance(report, LiveReport):
            lines = "Dots: highest value of each moment"
        elif report.series.width > SECOND:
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
        table = StatisticsTable(section.columns)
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
    names = [column.name for column in section.graph_columns]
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


def _to_image(page: QWidget) -> QImage:
    """Return the page as an image, ready to be printed."""
    image = QImage(_IMAGE_SIZE, QImage.Format.Format_RGB32)
    image.fill(PAPER.background)
    image.setDevicePixelRatio(_IMAGE_SIZE.width() / page.width())
    page.render(image, QPoint())
    image.setDevicePixelRatio(1)
    image.setDotsPerMeterX(_DOTS_PER_METER)
    image.setDotsPerMeterY(_DOTS_PER_METER)
    return image


def _to_jpeg(image: QImage) -> QByteArray:
    """Return the content of a JPEG file."""
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QImageWriter(buffer, QByteArray(b"jpeg"))
    writer.setQuality(_JPEG_QUALITY)
    if not writer.write(image):
        raise OSError(writer.errorString())
    return buffer.data()


def _to_pdf(page: ReportPage) -> QByteArray:
    """Return the content of a PDF file, with text and lines."""
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QPdfWriter(buffer)
    writer.setTitle(page.title)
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
    scale = painter.viewport().width() / page.width()
    painter.scale(scale, scale)
    page.render(painter, QPoint())
    painter.end()
    return buffer.data()
