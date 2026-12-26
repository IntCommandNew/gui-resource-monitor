"""Tests for starting and closing the app."""

import signal
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QLoggingCategory, QObject, QSettings, QTimer, Signal
from PySide6.QtWidgets import QApplication

from resource_monitor import __main__ as app
from resource_monitor.ui.main_window import MainWindow
from tests.samples import DETAILS, TOP, make_sample, texts


class FakeThread(QObject):
    """Sends one sample when started, and remembers being stopped."""

    sampled = Signal(object, object)
    programs_updated = Signal(object)

    def __init__(self) -> None:
        """Create a thread that was not stopped."""
        super().__init__()
        self.stopped = False

    def start(self) -> None:
        """Send one sample and the programs."""
        self.sampled.emit(make_sample(cpu=37.0), DETAILS)
        self.programs_updated.emit(TOP)

    def stop(self) -> None:
        """Remember the call."""
        self.stopped = True


class FakeApp:
    """Gives `main` the application that already exists in tests."""

    def __init__(self, action: Callable[[], None]) -> None:
        """Remember what to do once the app is running."""
        self._action = action
        self.window_texts: list[str] = []

    def __call__(self, arguments: list[str]) -> "FakeApp":
        """Return this object instead of a second application."""
        return self

    def setApplicationName(self, name: str) -> None:  # noqa: N802
        """Ignore the name."""

    def quit(self) -> None:
        """Close the app."""
        QApplication.quit()

    def exec(self) -> int:
        """Run until the action closes the app."""
        QTimer.singleShot(0, self._run_action)
        return QApplication.exec()

    def _run_action(self) -> None:
        """Remember the window's texts, then do the action."""
        self.window_texts = texts(find_window())
        self._action()


def find_window() -> MainWindow:
    """Return the visible main window."""
    return next(
        widget
        for widget in QApplication.topLevelWidgets()
        if isinstance(widget, MainWindow) and widget.isVisible()
    )


def close_window() -> None:
    """Close the window, as the user does."""
    find_window().close()


def press_ctrl_c() -> None:
    """Send the signal of Ctrl+C to this process."""
    signal.raise_signal(signal.SIGINT)


def shows_warnings(category: str) -> bool:
    """Return whether Qt prints warnings of that category."""
    # The type stubs ask for bytes, but PySide6 only accepts a string.
    return QLoggingCategory(
        category  # pyright: ignore[reportArgumentType]
    ).isWarningEnabled()


@pytest.fixture
def thread(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, qapp: QApplication
) -> Iterator[FakeThread]:
    """Replace the thread, and keep the user's own settings unused."""
    fake = FakeThread()
    monkeypatch.setattr(app, "SamplingThread", lambda: fake)
    QSettings.setPath(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        str(tmp_path),
    )
    handler = signal.getsignal(signal.SIGINT)
    yield fake
    signal.signal(signal.SIGINT, handler)


class TestMain:
    """Tests for `main`."""

    @pytest.mark.parametrize("action", [close_window, press_ctrl_c])
    def test_given_running_app_when_closing_then_stops_thread(
        self,
        thread: FakeThread,
        monkeypatch: pytest.MonkeyPatch,
        action: Callable[[], None],
    ) -> None:
        """Closing the window and Ctrl+C both end the app cleanly."""
        monkeypatch.setattr(app, "QApplication", FakeApp(action))

        code = app.main()

        assert code == 0
        assert thread.stopped

    def test_given_started_thread_when_it_sends_then_window_shows_it(
        self, thread: FakeThread, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The thread's values arrive in the window."""
        fake_app = FakeApp(close_window)
        monkeypatch.setattr(app, "QApplication", fake_app)

        app.main()

        assert {"37%", "other.exe"} <= set(fake_app.window_texts)

    def test_given_unreadable_screen_profile_when_starting_then_is_quiet(
        self,
        thread: FakeThread,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Qt does not complain about the color profile of a screen."""
        monkeypatch.setattr(app, "QApplication", FakeApp(close_window))

        app.main()

        assert not shows_warnings("qt.gui.icc")
        assert shows_warnings("qt.gui.other")
