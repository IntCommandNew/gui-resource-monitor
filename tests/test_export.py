"""Tests for exporting graphs as files."""

from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage
from pytestqt.qtbot import QtBot

from resource_monitor import export
from resource_monitor.export import (
    LegendMark,
    Report,
    ReportPage,
    draw_report,
    export_report,
    make_live_report,
    suggest_name,
)
from resource_monitor.storage import Interval, Series
from resource_monitor.ui.formatting import format_interval
from resource_monitor.ui.history_graph import HistoryGraph
from resource_monitor.ui.theme import LIGHT, PAPER, Metric, faded
from resource_monitor.ui.widgets import Panel
from tests.samples import (
    START,
    make_missing_sample,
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


def make_page(qtbot: QtBot, report: Report) -> ReportPage:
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
class TestExportReport:
    """Tests for `export_report`."""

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
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without enough memory for the image, nothing is replaced."""
        path = tmp_path / "a.jpg"
        path.write_text("old", encoding="utf-8")

        def draw_nothing(report: Report) -> QImage:
            return QImage()

        monkeypatch.setattr(export, "draw_report", draw_nothing)

        with pytest.raises(OSError, match=r"."):
            export_report(make_report(), path)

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
        image = draw_report(make_report())

        assert image.pixelColor(0, 0) == PAPER.background
        assert image.pixelColor(3507, 2479) == PAPER.background

    @pytest.mark.parametrize("metric", list(Metric))
    def test_given_values_when_drawing_then_line_is_visible(
        self, metric: Metric
    ) -> None:
        """A line is thick enough for the resolution of the image."""
        empty = draw_report(make_report(make_series(), (metric,)))
        color = LIGHT.metrics[metric]

        image = draw_report(make_report(metrics=(metric,)))

        added = count_pixels(image, color) - count_pixels(empty, color)
        assert added > 3 * 1500

    def test_given_ranges_when_drawing_then_areas_are_visible(self) -> None:
        """A paler area shows the lowest to the highest values."""
        metrics = (Metric.CPU,)
        series = make_series(*[40.0] * 75, width=4000, spread=20.0)
        color = faded(LIGHT.metrics[Metric.CPU], PAPER.background)

        image = draw_report(make_report(series, metrics))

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


class TestMakeLiveReport:
    """Tests for `make_live_report`."""

    def test_given_samples_when_reporting_then_covers_five_minutes(
        self,
    ) -> None:
        """The interval ends at the newest sample."""
        report = make_live_report([make_sample(0), make_sample(9)], START)

        end = START + 9000
        assert report.interval == Interval(end - 300_000, end)
        assert report.metrics == tuple(Metric)
        assert report.series.summarize("cpu_percent").average == 12.0
        assert report.series.summarize("cpu_percent").count == 2

    def test_given_break_when_reporting_then_leaves_out_old_samples(
        self,
    ) -> None:
        """Statistics describe only the printed interval."""
        samples = [make_sample(0, cpu=99.0), make_sample(301, cpu=5.0)]

        report = make_live_report(samples, START)

        assert report.series.summarize("cpu_percent").maximum == 5.0

    def test_given_changed_clock_when_reporting_then_times_are_sorted(
        self,
    ) -> None:
        """Samples from before the change can be out of order."""
        samples = [make_sample(5), make_sample(50), make_sample(4)]
        samples.append(make_sample(6))

        report = make_live_report(samples, START)

        times = [point.timestamp - START for point in report.series.points]
        assert times == [4000, 5000, 6000]

    def test_given_missing_values_when_reporting_then_stay_missing(
        self,
    ) -> None:
        """A value that could not be read does not become zero."""
        report = make_live_report([make_missing_sample()], START)

        summary = report.series.summarize("cpu_percent")
        assert (summary.average, summary.count) == (None, 0)


class TestSuggestName:
    """Tests for `suggest_name`."""

    def test_given_report_when_naming_then_has_creation_time(self) -> None:
        """The name is allowed on every system and has no ending."""
        created = datetime.fromtimestamp(START / 1000)

        name = suggest_name(make_report())

        assert name == f"Resource Monitor {created:%Y-%m-%d %H-%M-%S}"
        assert Path(name).suffix == ""
