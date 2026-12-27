"""Tests for exporting graphs as files."""

import re
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage
from pytestqt.qtbot import QtBot

from resource_monitor.export import (
    LegendMark,
    LiveReport,
    Report,
    ReportPage,
    draw_report,
    make_live_report,
    save_page,
    suggest_name,
)
from resource_monitor.sample import Details, Sample
from resource_monitor.storage import Interval, Series
from resource_monitor.ui.formatting import format_interval
from resource_monitor.ui.graph import DotGraph
from resource_monitor.ui.history_graph import HistoryGraph
from resource_monitor.ui.theme import LIGHT, PAPER, Metric, faded
from resource_monitor.ui.widgets import Panel
from tests.samples import (
    DETAILS,
    START,
    TOP,
    make_sample,
    make_series,
    texts,
)

MINUTES = Interval(START, START + 300_000)


def make_report(
    series: Series | None = None,
    metrics: tuple[Metric, ...] = tuple(Metric),
) -> Report:
    """Return a report of five minutes with the given content."""
    if series is None:
        series = make_series(*[40.0] * 300)
    return Report("Title", MINUTES, series, metrics, START)


def export_report(report: Report | LiveReport, path: Path) -> None:
    """Draw a report and save it, as the app does in two threads."""
    save_page(draw_report(report, path), path)


def make_live(
    *samples: Sample, details: Details = DETAILS, programs: bool = True
) -> LiveReport:
    """Return a report of the Live page, created at the start."""
    return make_live_report(
        samples, details, TOP if programs else None, START
    )


def draw_image(report: Report | LiveReport) -> QImage:
    """Return the page of a JPEG file."""
    image = draw_report(report, Path("a.jpg"))
    assert isinstance(image, QImage)
    return image


def make_page(qtbot: QtBot, report: Report | LiveReport) -> ReportPage:
    """Return the page of a report."""
    page = ReportPage(report)
    qtbot.addWidget(page)
    return page


def count_pixels(image: QImage, color: QColor) -> int:
    """Return how many pixels have exactly that color."""
    small = image.convertToFormat(QImage.Format.Format_RGB32)
    pixels = memoryview(small.constBits()).cast("B").cast("I")
    return pixels.tolist().count(color.rgb())


@pytest.mark.usefixtures("qapp")
class TestSavePage:
    """Tests for `save_page`."""

    @pytest.mark.parametrize("name", ["a.jpg", "a.jpeg", "a.JPG"])
    def test_given_jpeg_name_when_exporting_then_is_printable_image(
        self, tmp_path: Path, name: str
    ) -> None:
        """The image is an A4 page with 300 dots per inch."""
        path = tmp_path / name

        export_report(make_report(), path)

        image = QImage(str(path))
        assert path.read_bytes().startswith(b"\xff\xd8\xff")
        assert (image.width(), image.height()) == (3508, 2480)
        assert round(image.dotsPerMeterX() * 0.0254) == 300

    def test_given_pdf_name_when_exporting_then_is_one_a4_page(
        self, tmp_path: Path
    ) -> None:
        """The document has a single landscape page and a title."""
        path = tmp_path / "a.pdf"

        export_report(make_report(), path)

        content = path.read_bytes()
        assert content.startswith(b"%PDF")
        assert content.rstrip().endswith(b"%%EOF")
        assert b"/Count 1" in content
        assert b"/MediaBox [0 0 842" in content

    @pytest.mark.parametrize("is_live", [True, False])
    def test_given_pdf_name_when_exporting_then_has_no_images(
        self, tmp_path: Path, is_live: bool
    ) -> None:
        """Graphs are lines, which stay sharp at every size."""
        path = tmp_path / "a.pdf"
        reports = {True: make_live(make_sample()), False: make_report()}

        export_report(reports[is_live], path)

        assert re.search(rb"/Subtype\s*/Image", path.read_bytes()) is None

    def test_given_other_name_when_exporting_then_is_refused(
        self, tmp_path: Path
    ) -> None:
        """The name decides the kind of file, so it must be known."""
        path = tmp_path / "a.png"

        with pytest.raises(ValueError, match=r"\.pdf"):
            export_report(make_report(), path)

        assert not path.exists()

    def test_given_missing_folder_when_exporting_then_raises(
        self, tmp_path: Path
    ) -> None:
        """The reason is part of the error."""
        with pytest.raises(OSError, match=r"."):
            export_report(make_report(), tmp_path / "missing" / "a.pdf")

    def test_given_no_image_when_exporting_then_keeps_existing_file(
        self, tmp_path: Path
    ) -> None:
        """Without enough memory for the image, nothing is replaced."""
        path = tmp_path / "a.jpg"
        path.write_text("old", encoding="utf-8")

        with pytest.raises(OSError, match=r"."):
            save_page(QImage(), path)

        assert path.read_text(encoding="utf-8") == "old"

    def test_given_existing_file_when_exporting_then_is_replaced(
        self, tmp_path: Path
    ) -> None:
        """The save dialog has already asked the user."""
        path = tmp_path / "a.pdf"
        path.write_text("old", encoding="utf-8")

        export_report(make_report(), path)

        assert path.read_bytes().startswith(b"%PDF")
        assert list(tmp_path.iterdir()) == [path]


@pytest.mark.usefixtures("qapp")
class TestDrawReport:
    """Tests for `draw_report`."""

    def test_given_report_when_drawing_then_is_on_white_paper(self) -> None:
        """The background is white, whatever the window looks like."""
        image = draw_image(make_report())

        assert image.pixelColor(0, 0) == PAPER.background
        assert image.pixelColor(3507, 2479) == PAPER.background

    @pytest.mark.parametrize("metric", list(Metric))
    def test_given_values_when_drawing_then_line_is_visible(
        self, metric: Metric
    ) -> None:
        """A line is thick enough for the resolution of the image."""
        empty = draw_image(make_report(make_series(), (metric,)))
        color = LIGHT.metrics[metric]

        image = draw_image(make_report(metrics=(metric,)))

        added = count_pixels(image, color) - count_pixels(empty, color)
        assert added > 3 * 1500

    def test_given_ranges_when_drawing_then_areas_are_visible(self) -> None:
        """A paler area shows the lowest to the highest values."""
        metrics = (Metric.CPU,)
        series = make_series(*[40.0] * 75, width=4000, spread=20.0)
        color = faded(LIGHT.metrics[Metric.CPU], PAPER.background)

        image = draw_image(make_report(series, metrics))

        assert count_pixels(image, color) > 500_000


class TestReportPage:
    """Tests for `ReportPage`."""

    def test_given_samples_when_creating_then_has_all_texts(
        self, qtbot: QtBot
    ) -> None:
        """The title, both times, the statistics, and the legend."""
        created = datetime.fromtimestamp(START / 1000)

        shown = texts(make_page(qtbot, make_report()))

        assert {
            "Title",
            format_interval(MINUTES.start, MINUTES.end),
            f"Created {created:%d %b %Y %H:%M:%S}",
            "Lines: every sample",
            "Average",
            "40%",
            "Read (up)",
            "Write (down)",
            "Received (up)",
            "Sent (down)",
        } <= set(shown)
        assert "Lowest to highest" not in shown

    def test_given_disk_when_creating_then_has_used_space(
        self, qtbot: QtBot
    ) -> None:
        """The table has it, and the legend only what is drawn."""
        report = make_report(metrics=(Metric.DISK,))

        shown = texts(make_page(qtbot, report))

        assert shown.count("Used") == 1
        assert shown.count("40%") == 3

    def test_given_averages_when_creating_then_explains_areas(
        self, qtbot: QtBot
    ) -> None:
        """The legend names the areas, and the header the averages."""
        series = make_series(40.0, 50.0, width=4000, spread=5.0)

        shown = texts(make_page(qtbot, make_report(series)))

        assert "Lines: 4 s average" in shown
        assert shown.count("Lowest to highest") == 4

    def test_given_some_metrics_when_creating_then_shows_only_them(
        self, qtbot: QtBot
    ) -> None:
        """Hidden metrics are not in the file."""
        report = make_report(metrics=(Metric.CPU, Metric.DISK))

        page = make_page(qtbot, report)

        assert len(page.findChildren(Panel)) == 2
        assert len(page.findChildren(HistoryGraph)) == 2
        assert len(page.findChildren(LegendMark)) == 3


    def test_given_live_report_when_creating_then_has_the_live_page(
        self, qtbot: QtBot
    ) -> None:
        """Details, programs, and the system are in the file too."""
        page = make_page(qtbot, make_live(make_sample(cpu=37.0)))

        assert {
            "Resource usage, last 5 minutes",
            "Dots: highest value of each moment",
            "37%",
            "C1",
            "app.exe",
            "other.exe",
            "Battery",
            "plugged in",
        } <= set(texts(page))
        assert "8.0 GB of 16.0 GB" in [
            panel.note() for panel in page.findChildren(Panel)
        ]
        assert len(page.findChildren(DotGraph)) == 4

    def test_given_no_programs_when_creating_then_says_so(
        self, qtbot: QtBot
    ) -> None:
        """An unknown list is not shown as an empty one."""
        page = make_page(qtbot, make_live(make_sample(), programs=False))

        assert texts(page).count("Not available") == 2

    @pytest.mark.usefixtures("qapp")
    def test_given_very_many_cores_when_drawing_then_all_fit(self) -> None:
        """A page that is too long is made smaller, not cut."""
        details = replace(DETAILS, core_percents=(50.0,) * 512)

        image = draw_image(make_live(make_sample(), details=details))

        edge = image.copy(0, 2460, 3508, 20)
        assert (image.width(), image.height()) == (3508, 2480)
        assert count_pixels(edge, PAPER.background) == 3508 * 20


class TestMakeLiveReport:
    """Tests for `make_live_report`."""

    def test_given_samples_when_reporting_then_covers_five_minutes(
        self,
    ) -> None:
        """The interval ends at the newest sample."""
        report = make_live(make_sample(0), make_sample(9))

        end = START + 9000
        assert report.interval == Interval(end - 300_000, end)
        assert report.samples == (make_sample(0), make_sample(9))

    def test_given_break_when_reporting_then_leaves_out_old_samples(
        self,
    ) -> None:
        """Statistics describe only the printed interval."""
        report = make_live(make_sample(0), make_sample(301))

        assert report.samples == (make_sample(301),)


class TestSuggestName:
    """Tests for `suggest_name`."""

    def test_given_report_when_naming_then_has_creation_time(self) -> None:
        """The name is allowed on every system and has no ending."""
        created = datetime.fromtimestamp(START / 1000)

        name = suggest_name(make_report())

        assert name == f"Resource Monitor {created:%Y-%m-%d %H-%M-%S}"
        assert Path(name).suffix == ""
