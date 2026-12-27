"""Tests for the main window."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QPushButton,
)
from pytestqt.qtbot import QtBot

from resource_monitor.export import LiveReport, Report
from resource_monitor.storage import Interval, Series
from resource_monitor.ui import main_window
from resource_monitor.ui.graph import DotGraph
from resource_monitor.ui.history_graph import HistoryGraph
from resource_monitor.ui.live_view import ProgramTable
from resource_monitor.ui.main_window import MainWindow
from resource_monitor.ui.theme import DARK, LIGHT, Metric, theme_of
from tests.samples import (
    DETAILS,
    NO_DETAILS,
    TOP,
    make_sample,
    make_series,
    texts,
)

type MakeWindow = Callable[[], MainWindow]
type Reports = list[Report | LiveReport]


@pytest.fixture
def settings(tmp_path: Path) -> QSettings:
    """Return empty settings in a temporary file."""
    path = str(tmp_path / "window.ini")
    return QSettings(path, QSettings.Format.IniFormat)


@pytest.fixture
def make_window(qtbot: QtBot, settings: QSettings) -> Iterator[MakeWindow]:
    """Return a function that opens a window with the same settings."""

    def make() -> MainWindow:
        """Open a window, and wait until it is visible."""
        window = MainWindow(settings)
        qtbot.addWidget(window)
        with qtbot.waitExposed(window):
            window.show()
        window.activateWindow()
        return window

    yield make
    QApplication.styleHints().unsetColorScheme()


@pytest.fixture
def window(make_window: MakeWindow) -> MainWindow:
    """Return a window that has not received any samples."""
    return make_window()


def button(window: MainWindow, text: str) -> QPushButton:
    """Return the button with that text."""
    buttons = window.findChildren(QPushButton)
    return next(button for button in buttons if button.text() == text)


def click(window: MainWindow, text: str) -> None:
    """Click the button with that text."""
    QTest.mouseClick(button(window, text), Qt.MouseButton.LeftButton)


def selected(window: MainWindow) -> list[str]:
    """Return the text of the button with the keyboard focus, if any."""
    buttons = window.findChildren(QPushButton)
    return [button.text() for button in buttons if button.hasFocus()]


def panel_position(window: MainWindow, metric: str) -> QPoint:
    """Return where the live graph of a metric is in the window.

    The description of the graph starts with the name of the metric.
    """
    QApplication.processEvents()
    graph = next(
        graph
        for graph in window.findChildren(DotGraph)
        if graph.accessibleName().startswith(metric)
    )
    return graph.mapTo(window, QPoint(0, 0))


def saving_label(window: MainWindow) -> QLabel:
    """Return the label that says that history is not saved."""
    labels = window.findChildren(QLabel)
    return next(label for label in labels if "History" in label.text())


def save_dialog(window: MainWindow) -> QFileDialog | None:
    """Return the open dialog that asks for a file name, if any."""
    dialogs = window.findChildren(QFileDialog)
    return next((dialog for dialog in dialogs if dialog.isVisible()), None)


def save_as(window: MainWindow, path: Path) -> None:
    """Enter a file name in the open dialog, and confirm it."""
    dialog = save_dialog(window)
    assert dialog is not None
    dialog.selectFile(str(path))
    dialog.accept()


def message(window: MainWindow, start: str) -> str:
    """Return the visible message that starts like that, or ""."""
    labels = window.findChildren(QLabel)
    found = [
        label.text()
        for label in labels
        if label.isVisible() and label.text().startswith(start)
    ]
    return "".join(found)


def wait_for_export(window: MainWindow, qtbot: QtBot) -> None:
    """Wait until the running export has ended."""
    qtbot.waitUntil(lambda: message(window, "Exporting to") == "")


@pytest.fixture
def reports(monkeypatch: pytest.MonkeyPatch) -> Reports:
    """Return the reports that are exported, with a tiny image each."""
    exported: Reports = []

    def draw(report: Report | LiveReport, path: Path) -> QImage:
        """Remember the report instead of drawing it."""
        exported.append(report)
        image = QImage(1, 1, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.white)
        return image

    monkeypatch.setattr(main_window, "draw_report", draw)
    return exported


def open_history(window: MainWindow, series: Series) -> Interval:
    """Open the history, answer its request, and return the interval."""
    requests: list[Interval] = []
    window.history_requested.connect(requests.append)
    window.open_history()
    window.show_history(requests[-1], series)
    return requests[-1]


class TestMainWindow:
    """Tests for `MainWindow`."""

    def test_given_no_samples_when_opening_then_says_it_is_starting(
        self, window: MainWindow
    ) -> None:
        """The first sample takes a moment."""
        assert "Starting..." in texts(window)

    def test_given_window_when_sample_arrives_then_shows_it(
        self, window: MainWindow
    ) -> None:
        """New values appear, and the window says that it is live."""
        window.add_sample(make_sample(cpu=37.0), DETAILS)

        assert "37%" in texts(window)
        assert "Live, last 5 minutes" in texts(window)

    def test_given_programs_when_they_arrive_then_shows_them(
        self, window: MainWindow
    ) -> None:
        """The top programs appear."""
        window.set_programs(TOP)

        assert "other.exe" in texts(window)

    def test_given_pause_when_sample_arrives_then_values_stay(
        self, window: MainWindow
    ) -> None:
        """Nothing changes while the window is paused."""
        window.add_sample(make_sample(0, cpu=37.0), DETAILS)
        click(window, "Pause")

        window.add_sample(make_sample(1, cpu=81.0), DETAILS)
        window.set_programs(TOP)

        assert "Paused" in texts(window)
        assert "37%" in texts(window)
        assert "81%" not in texts(window)
        assert "other.exe" not in texts(window)

    def test_given_pause_when_resuming_then_catches_up(
        self, window: MainWindow
    ) -> None:
        """Samples from the pause are shown after it."""
        click(window, "Pause")
        window.add_sample(make_sample(0, cpu=37.0), DETAILS)
        window.add_sample(make_sample(1, cpu=81.0), DETAILS)
        window.set_programs(TOP)

        click(window, "Resume")

        shown = texts(window)
        assert {"81%", "59%", "other.exe", "Live, last 5 minutes"} <= set(
            shown
        )

    def test_given_no_samples_when_resuming_then_is_still_starting(
        self, window: MainWindow
    ) -> None:
        """Pausing before the first sample does not fail."""
        window.toggle_pause()

        window.toggle_pause()

        assert "Starting..." in texts(window)
        assert "Reading programs..." in texts(window)

    def test_given_no_new_samples_when_waiting_then_says_so(
        self, settings: QSettings, qtbot: QtBot
    ) -> None:
        """Old values are not presented as live."""
        window = MainWindow(settings, stale_after=20)
        qtbot.addWidget(window)

        window.add_sample(make_sample(), DETAILS)

        qtbot.waitUntil(lambda: "No new data" in texts(window))

    def test_given_old_values_when_sample_arrives_then_is_live_again(
        self, settings: QSettings, qtbot: QtBot
    ) -> None:
        """The window recovers by itself, for example after sleep."""
        window = MainWindow(settings, stale_after=20)
        qtbot.addWidget(window)
        qtbot.waitUntil(lambda: "No new data" in texts(window))

        window.add_sample(make_sample(), DETAILS)

        assert "Live, last 5 minutes" in texts(window)

    def test_given_recovery_when_samples_stop_again_then_says_so_again(
        self, settings: QSettings, qtbot: QtBot
    ) -> None:
        """The window notices every break, not only the first."""
        window = MainWindow(settings, stale_after=20)
        qtbot.addWidget(window)
        qtbot.waitUntil(lambda: "No new data" in texts(window))

        window.add_sample(make_sample(), DETAILS)

        qtbot.waitUntil(lambda: "No new data" in texts(window))

    def test_given_saving_problem_when_reported_then_shows_reason(
        self, window: MainWindow
    ) -> None:
        """The user learns that history is missing, also when paused."""
        window.toggle_pause()

        window.show_saving_problem("history.db: disk full")

        label = saving_label(window)
        assert label.isVisible()
        assert label.text() == (
            "History is not being saved. history.db: disk full"
        )

    def test_given_saving_problem_when_solved_then_hides_it(
        self, window: MainWindow
    ) -> None:
        """The message disappears by itself."""
        window.show_saving_problem("history.db: disk full")
        label = saving_label(window)

        window.show_saving_problem("")

        assert not label.isVisible()

    def test_given_theme_when_clicking_button_then_switches_and_back(
        self, window: MainWindow
    ) -> None:
        """The button always offers the other theme."""
        QApplication.styleHints().colorSchemeChanged.emit(Qt.ColorScheme.Dark)

        click(window, "Light theme")
        after_first = theme_of(window)
        click(window, "Dark theme")

        assert after_first is LIGHT
        assert theme_of(window) is DARK

    def test_given_chosen_theme_when_opening_again_then_is_remembered(
        self, make_window: MakeWindow
    ) -> None:
        """The choice is kept for the next start."""
        first = make_window()
        first.toggle_theme()
        chosen = theme_of(first)
        first.close()
        QApplication.styleHints().unsetColorScheme()

        second = make_window()

        assert theme_of(second) is chosen

    @pytest.mark.parametrize(
        ("scheme", "theme"),
        [(Qt.ColorScheme.Dark, DARK), (Qt.ColorScheme.Light, LIGHT)],
    )
    def test_given_no_choice_when_system_changes_then_follows_it(
        self, window: MainWindow, scheme: Qt.ColorScheme, theme: object
    ) -> None:
        """The window follows the system until the user chooses."""
        QApplication.styleHints().colorSchemeChanged.emit(scheme)

        assert theme_of(window) is theme

    @pytest.mark.parametrize(
        "scheme", [Qt.ColorScheme.Dark, Qt.ColorScheme.Light]
    )
    def test_given_choice_when_system_changes_then_keeps_it(
        self, window: MainWindow, scheme: Qt.ColorScheme
    ) -> None:
        """A chosen theme wins over the system's."""
        window.toggle_theme()
        chosen = theme_of(window)

        QApplication.styleHints().colorSchemeChanged.emit(scheme)

        assert theme_of(window) is chosen

    def test_given_new_size_when_opening_again_then_is_remembered(
        self, make_window: MakeWindow
    ) -> None:
        """The window opens with its last size."""
        first = make_window()
        first.resize(800, 600)
        first.close()

        second = make_window()

        assert (second.width(), second.height()) == (800, 600)

    def test_given_wide_window_when_shrinking_then_panels_are_stacked(
        self, window: MainWindow
    ) -> None:
        """A small window does not cut off the panels at the side."""
        window.resize(2000, 900)
        wide = panel_position(window, "Network")

        window.resize(window.minimumSize())
        narrow = panel_position(window, "Network")

        assert wide.x() > panel_position(window, "Memory").x()
        assert narrow.x() == panel_position(window, "Memory").x()

    def test_given_narrow_window_when_growing_then_leaves_no_gap(
        self, window: MainWindow
    ) -> None:
        """The graphs reach down to the programs again."""
        window.resize(window.minimumSize())
        QApplication.processEvents()

        window.resize(2000, 2000)
        QApplication.processEvents()

        upper = window.findChildren(DotGraph)[-1].parentWidget()
        lower = window.findChildren(ProgramTable)[0].parentWidget()
        assert upper is not None
        assert lower is not None
        bottom = upper.mapTo(window, QPoint(0, upper.height())).y()
        assert lower.mapTo(window, QPoint(0, 0)).y() - bottom == 8

    def test_given_page_when_pressing_ctrl_tab_then_opens_the_other(
        self, window: MainWindow
    ) -> None:
        """The key that switches tabs in most programs works here."""
        control = Qt.KeyboardModifier.ControlModifier

        QTest.keyClick(window, Qt.Key.Key_Tab, control)
        first = button(window, "History").isChecked()
        QTest.keyClick(window, Qt.Key.Key_Tab, control)

        assert first
        assert button(window, "Live").isChecked()

    @pytest.mark.parametrize(
        ("key", "expected"),
        [(Qt.Key.Key_P, "Resume"), (Qt.Key.Key_Escape, "Pause")],
    )
    def test_given_keyboard_when_pressing_p_then_pauses(
        self, window: MainWindow, key: Qt.Key, expected: str
    ) -> None:
        """P does the same as the button, and other keys do not."""
        QTest.keyClick(window, key)

        assert button(window, expected).isVisible()

    def test_given_keyboard_when_pressing_arrows_then_moves_cursor(
        self, window: MainWindow
    ) -> None:
        """Values of earlier moments can be read without a mouse."""
        window.add_sample(make_sample(0, cpu=40.0), DETAILS)
        window.add_sample(make_sample(1), DETAILS)
        graph = window.findChildren(DotGraph)[0]

        QTest.keyClick(window, Qt.Key.Key_Left)
        QTest.keyClick(window, Qt.Key.Key_Left)
        earlier = graph.cursor_text()
        QTest.keyClick(window, Qt.Key.Key_Right)
        newest = graph.cursor_text()

        assert earlier == "1 s ago  40%"
        assert newest == "Now  12%"

    def test_given_hidden_line_when_pressing_arrows_then_does_nothing(
        self, window: MainWindow
    ) -> None:
        """The button turns the line off, for the arrow keys too."""
        window.add_sample(make_sample(), DETAILS)

        click(window, "Hide line")
        QTest.keyClick(window, Qt.Key.Key_Left)

        assert window.findChildren(DotGraph)[0].cursor_text() == ""

    def test_given_hidden_line_when_pressing_l_then_line_works_again(
        self, window: MainWindow
    ) -> None:
        """L does the same as the button."""
        window.add_sample(make_sample(), DETAILS)
        click(window, "Hide line")

        QTest.keyClick(window, Qt.Key.Key_L)
        QTest.keyClick(window, Qt.Key.Key_Left)

        assert window.findChildren(DotGraph)[0].cursor_text() == "Now  12%"

    @pytest.mark.parametrize(
        ("clicks", "offered"), [(1, "Show line"), (2, "Hide line")]
    )
    def test_given_line_setting_when_opening_again_then_is_remembered(
        self, make_window: MakeWindow, clicks: int, offered: str
    ) -> None:
        """The choice is kept for the next start."""
        first = make_window()
        _ = [first.toggle_line() for _ in range(clicks)]
        first.close()

        second = make_window()

        assert button(second, offered).isVisible()

    def test_given_keyboard_when_pressing_quit_then_closes(
        self, window: MainWindow
    ) -> None:
        """Ctrl+Q closes the window."""
        QTest.keyClick(
            window, Qt.Key.Key_Q, Qt.KeyboardModifier.ControlModifier
        )

        assert not window.isVisible()

    def test_given_live_page_when_opening_history_then_asks_for_it(
        self, window: MainWindow
    ) -> None:
        """The history is read only when somebody looks at it."""
        requests: list[Interval] = []
        window.history_requested.connect(requests.append)

        click(window, "History")

        assert [request.span for request in requests] == [3_600_000]
        assert window.findChildren(HistoryGraph)[0].isVisible()
        assert not window.findChildren(DotGraph)[0].isVisible()

    def test_given_history_when_pressing_v_then_live_page_is_back(
        self, window: MainWindow
    ) -> None:
        """Both pages can be opened with a key."""
        QTest.keyClick(window, Qt.Key.Key_H)
        in_history = button(window, "History").isChecked()

        QTest.keyClick(window, Qt.Key.Key_V)

        assert in_history
        assert button(window, "Live").isChecked()
        assert window.findChildren(DotGraph)[0].isVisible()

    def test_given_history_when_pressing_p_then_does_not_pause(
        self, window: MainWindow
    ) -> None:
        """Only the live page can be paused, and has the button."""
        window.open_history()
        QTest.keyClick(window, Qt.Key.Key_P)
        in_history = button(window, "Pause").isVisible()

        window.open_live()

        assert not in_history
        assert button(window, "Pause").isVisible()

    def test_given_pause_when_visiting_history_then_is_still_paused(
        self, window: MainWindow
    ) -> None:
        """The hidden button comes back as it was."""
        click(window, "Pause")

        window.open_history()
        window.open_live()

        assert button(window, "Resume").isVisible()
        assert "Paused" in texts(window)

    def test_given_live_page_when_pressing_history_key_then_nothing(
        self, window: MainWindow
    ) -> None:
        """The keys of the history work only there."""
        requests: list[Interval] = []
        window.history_requested.connect(requests.append)

        QTest.keyClick(window, Qt.Key.Key_F2)

        assert requests == []

    def test_given_history_when_pressing_left_then_moves_line_there(
        self, window: MainWindow
    ) -> None:
        """The arrow keys belong to the page that is open."""
        window.open_history()

        QTest.keyClick(window, Qt.Key.Key_Left)

        assert window.findChildren(HistoryGraph)[0].cursor_texts() != []
        assert window.findChildren(DotGraph)[0].cursor_text() == ""

    def test_given_history_when_hiding_line_then_is_hidden_there_too(
        self, window: MainWindow
    ) -> None:
        """The line button works for both pages."""
        window.open_history()
        click(window, "Hide line")

        QTest.keyClick(window, Qt.Key.Key_Left)

        assert window.findChildren(HistoryGraph)[0].cursor_texts() == []

    @pytest.mark.parametrize("text", ["Pause", "Hide line", "Live"])
    def test_given_click_when_continuing_with_keys_then_selects_nothing(
        self, window: MainWindow, text: str
    ) -> None:
        """No frame stays on a button that was only clicked."""
        click(window, text)

        QTest.keyClick(window, Qt.Key.Key_H)

        assert selected(window) == []

    def test_given_keyboard_when_pressing_tab_then_selects_until_click(
        self, window: MainWindow
    ) -> None:
        """All buttons can be reached without a mouse."""
        QTest.keyClick(window, Qt.Key.Key_Tab)
        before = selected(window)

        click(window, "Hide line")

        assert len(before) == 1
        assert selected(window) == []


class TestExport:
    """Tests for exporting from `MainWindow`."""

    @pytest.mark.parametrize(
        ("name", "start"), [("a.pdf", b"%PDF"), ("a.jpg", b"\xff\xd8\xff")]
    )
    def test_given_live_page_when_exporting_then_saves_file(
        self,
        window: MainWindow,
        qtbot: QtBot,
        tmp_path: Path,
        name: str,
        start: bytes,
    ) -> None:
        """The file is saved, and the window says where it is."""
        window.add_sample(make_sample(), DETAILS)
        path = tmp_path / name

        click(window, "Export...")
        save_as(window, path)
        wait_for_export(window, qtbot)

        assert path.read_bytes().startswith(start)
        assert message(window, "Exported") == f"Exported to {path}"

    def test_given_type_when_name_has_no_ending_then_adds_it(
        self, window: MainWindow, qtbot: QtBot, tmp_path: Path
    ) -> None:
        """The chosen type decides the ending."""
        window.add_sample(make_sample(), DETAILS)
        QTest.keyClick(window, Qt.Key.Key_E)
        dialog = save_dialog(window)
        assert dialog is not None

        dialog.filterSelected.emit("JPEG (*.jpg *.jpeg)")
        save_as(window, tmp_path / "graphs")
        wait_for_export(window, qtbot)

        assert (tmp_path / "graphs.jpg").exists()

    def test_given_pause_when_exporting_then_saves_what_is_visible(
        self, window: MainWindow, reports: Reports, tmp_path: Path
    ) -> None:
        """Samples that the window does not show are left out."""
        window.add_sample(make_sample(0), DETAILS)
        window.set_programs(TOP)
        window.toggle_pause()
        window.add_sample(make_sample(1), NO_DETAILS)
        window.set_programs(None)

        window.ask_export()
        save_as(window, tmp_path / "a.pdf")

        (report,) = reports
        assert isinstance(report, LiveReport)
        assert report.samples == (make_sample(0),)
        assert (report.details, report.programs) == (DETAILS, TOP)

    def test_given_new_sample_when_choosing_place_then_is_left_out(
        self, window: MainWindow, reports: Reports, tmp_path: Path
    ) -> None:
        """The file shows the moment when the user pressed Export."""
        window.add_sample(make_sample(0), DETAILS)

        window.ask_export()
        window.add_sample(make_sample(1), DETAILS)
        save_as(window, tmp_path / "a.pdf")

        assert reports[0].interval.end == make_sample(0).timestamp

    def test_given_history_when_exporting_then_has_visible_metrics(
        self, window: MainWindow, reports: Reports, tmp_path: Path
    ) -> None:
        """The history exports its interval, without hidden metrics."""
        series = make_series(10.0, 20.0)
        interval = open_history(window, series)
        click(window, "Memory")

        window.ask_export()
        save_as(window, tmp_path / "a.pdf")

        (report,) = reports
        assert isinstance(report, Report)
        assert report.interval == interval
        assert report.series == series
        assert report.metrics == (
            Metric.CPU,
            Metric.DISK,
            Metric.NETWORK,
        )

    def test_given_no_sample_when_exporting_then_explains(
        self, window: MainWindow
    ) -> None:
        """An empty file would be useless."""
        window.ask_export()

        assert save_dialog(window) is None
        assert "before the first sample" in message(window, "There is")

    def test_given_empty_interval_when_exporting_then_explains(
        self, window: MainWindow
    ) -> None:
        """An interval without data is not exported."""
        open_history(window, make_series())

        window.ask_export()

        assert save_dialog(window) is None
        assert "has no data" in message(window, "There is")

    def test_given_hidden_metrics_when_exporting_then_explains(
        self, window: MainWindow
    ) -> None:
        """At least one graph is needed."""
        open_history(window, make_series(1.0))
        _ = [click(window, n) for n in ("CPU", "Memory", "Disk", "Network")]

        window.ask_export()

        assert save_dialog(window) is None
        assert "at least one metric" in message(window, "There is")

    def test_given_unread_interval_when_exporting_then_explains(
        self, window: MainWindow
    ) -> None:
        """Values of an earlier interval are never exported as new."""
        open_history(window, make_series(1.0))
        click(window, "Day")

        window.ask_export()

        assert save_dialog(window) is None
        assert "not been read" in message(window, "This interval")

    def test_given_failed_reading_when_exporting_then_explains(
        self, window: MainWindow
    ) -> None:
        """After an error, the earlier values are gone."""
        interval = open_history(window, make_series(1.0))
        QTest.keyClick(window, Qt.Key.Key_Plus)
        click(window, "Reset zoom")
        window.show_history_problem(interval, "locked")

        window.ask_export()

        assert save_dialog(window) is None
        assert "not been read" in message(window, "This interval")

    @pytest.mark.parametrize("name", ["missing/a.pdf", "a.txt"])
    def test_given_bad_name_when_exporting_then_explains(
        self, window: MainWindow, qtbot: QtBot, tmp_path: Path, name: str
    ) -> None:
        """A failure is reported and does not close the window."""
        window.add_sample(make_sample(), DETAILS)
        window.ask_export()
        dialog = save_dialog(window)
        assert dialog is not None

        dialog.fileSelected.emit(str(tmp_path / name))
        wait_for_export(window, qtbot)

        shown = message(window, "The graphs could not be exported")
        assert str(tmp_path / name) in shown
        assert "If the file is open, close it." in shown

    def test_given_message_when_time_passes_then_disappears(
        self,
        make_window: MakeWindow,
        reports: Reports,
        monkeypatch: pytest.MonkeyPatch,
        qtbot: QtBot,
        tmp_path: Path,
    ) -> None:
        """Good news does not take up room forever."""
        monkeypatch.setattr(main_window, "_MESSAGE_TIME", 50)
        window = make_window()
        window.add_sample(make_sample(), DETAILS)
        window.ask_export()

        save_as(window, tmp_path / "a.pdf")

        qtbot.waitUntil(lambda: message(window, "Exported") != "")
        qtbot.waitUntil(lambda: message(window, "Exported") == "")
        assert len(reports) == 1

    def test_given_hint_when_time_passes_then_disappears(
        self,
        make_window: MakeWindow,
        monkeypatch: pytest.MonkeyPatch,
        qtbot: QtBot,
    ) -> None:
        """The reason for not exporting is soon outdated."""
        monkeypatch.setattr(main_window, "_MESSAGE_TIME", 50)
        window = make_window()

        window.ask_export()

        assert message(window, "There is") != ""
        qtbot.waitUntil(lambda: message(window, "There is") == "")

    def test_given_export_when_opening_again_then_offers_same_folder(
        self, make_window: MakeWindow, reports: Reports, tmp_path: Path
    ) -> None:
        """The last folder is remembered for the next start."""
        first = make_window()
        first.add_sample(make_sample(), DETAILS)
        first.ask_export()
        save_as(first, tmp_path / "a.pdf")
        first.close()

        second = make_window()
        second.add_sample(make_sample(), DETAILS)
        second.ask_export()
        dialog = save_dialog(second)

        assert len(reports) == 1
        assert dialog is not None
        assert Path(dialog.directory().absolutePath()) == tmp_path

    def test_given_running_export_when_exporting_again_then_waits(
        self, window: MainWindow, reports: Reports, tmp_path: Path
    ) -> None:
        """The window names the file, and saves one at a time."""
        window.add_sample(make_sample(), DETAILS)
        window.ask_export()
        path = tmp_path / "a.pdf"
        save_as(window, path)

        window.ask_export()

        assert message(window, "Exporting") == f"Exporting to {path}..."
        assert len(window.findChildren(QFileDialog)) == 1

    def test_given_running_export_when_closing_then_file_is_complete(
        self, window: MainWindow, tmp_path: Path
    ) -> None:
        """Closing the window waits for the file."""
        window.add_sample(make_sample(), DETAILS)
        window.ask_export()
        save_as(window, tmp_path / "a.pdf")

        window.close()

        content = (tmp_path / "a.pdf").read_bytes()
        assert content.rstrip().endswith(b"%%EOF")
        assert not window.isVisible()

    def test_given_failing_export_when_closing_then_explains_first(
        self, window: MainWindow, reports: Reports, tmp_path: Path
    ) -> None:
        """The user learns that there is no file, and can then close."""
        window.add_sample(make_sample(), DETAILS)
        window.ask_export()
        dialog = save_dialog(window)
        assert dialog is not None
        dialog.fileSelected.emit(str(tmp_path / "missing" / "a.pdf"))

        first = window.close()
        shown = message(window, "The graphs could not be exported")
        second = window.close()

        assert (first, second) == (False, True)
        assert shown != ""
