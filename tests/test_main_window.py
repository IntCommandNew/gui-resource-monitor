"""Tests for the main window."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton
from pytestqt.qtbot import QtBot

from resource_monitor.ui.graph import DotGraph
from resource_monitor.ui.main_window import MainWindow
from resource_monitor.ui.theme import DARK, LIGHT, theme_of
from tests.samples import DETAILS, TOP, make_sample, texts

type MakeWindow = Callable[[], MainWindow]


@pytest.fixture
def settings(tmp_path: Path) -> QSettings:
    """Return empty settings in a temporary file."""
    path = str(tmp_path / "window.ini")
    return QSettings(path, QSettings.Format.IniFormat)


@pytest.fixture
def make_window(qtbot: QtBot, settings: QSettings) -> Iterator[MakeWindow]:
    """Return a function that opens a window with the same settings."""

    def make() -> MainWindow:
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


def saving_label(window: MainWindow) -> QLabel:
    """Return the label that says that history is not saved."""
    labels = window.findChildren(QLabel)
    return next(label for label in labels if "History" in label.text())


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
        first.resize(700, 500)
        first.close()

        second = make_window()

        assert (second.width(), second.height()) == (700, 500)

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
