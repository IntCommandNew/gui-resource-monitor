"""Tests for starting and closing the app."""

import importlib
import logging
import os
import signal
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QLoggingCategory, QObject, QSettings, QTimer, Signal
from PySide6.QtWidgets import QApplication

import resource_monitor
from resource_monitor import __main__ as app
from resource_monitor.storage import Interval
from resource_monitor.ui.main_window import MainWindow
from tests.samples import DETAILS, TOP, make_sample, make_series, texts


class FakeThread(QObject):
    """Sends one sample when started, and remembers being stopped."""

    sampled = Signal(object, object)
    programs_updated = Signal(object)
    saving_changed = Signal(str)

    def __init__(self) -> None:
        """Create a thread that was not stopped."""
        super().__init__()
        self.stopped = False
        self.database_path = Path()

    def start(self) -> None:
        """Send one sample, the programs, and a problem."""
        self.sampled.emit(make_sample(cpu=37.0), DETAILS)
        self.programs_updated.emit(TOP)
        self.saving_changed.emit("disk full")

    def stop(self) -> None:
        """Remember the call."""
        self.stopped = True


class FakeHistoryThread(QObject):
    """Answers every request at once, and remembers being stopped."""

    loaded = Signal(object, object)
    failed = Signal(object, str)

    def __init__(self) -> None:
        """Create a thread that finds data."""
        super().__init__()
        self.stopped = False
        self.problem = ""
        self.database_path = Path()

    def start(self) -> None:
        """Do nothing until a request arrives."""

    def request(self, interval: Interval) -> None:
        """Send one point, or the problem if there is one."""
        if self.problem:
            self.failed.emit(interval, self.problem)
        else:
            self.loaded.emit(interval, make_series(43.0))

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

    def make_thread(database_path: Path) -> FakeThread:
        """Remember the path, and return the fake thread."""
        fake.database_path = database_path
        return fake

    monkeypatch.setattr(app, "SamplingThread", make_thread)
    monkeypatch.setattr(app, "data_folder", lambda: tmp_path / "data")
    QSettings.setPath(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        str(tmp_path),
    )
    handler = signal.getsignal(signal.SIGINT)
    yield fake
    signal.signal(signal.SIGINT, handler)


@pytest.fixture(autouse=True)
def history_thread(
    monkeypatch: pytest.MonkeyPatch, qapp: QApplication
) -> FakeHistoryThread:
    """Replace the thread that reads the history."""
    fake = FakeHistoryThread()

    def make_thread(database_path: Path) -> FakeHistoryThread:
        """Remember the path, and return the fake thread."""
        fake.database_path = database_path
        return fake

    monkeypatch.setattr(app, "HistoryThread", make_thread)
    return fake


class TestMain:
    """Tests for `main`."""

    @pytest.mark.parametrize("action", [close_window, press_ctrl_c])
    def test_given_running_app_when_closing_then_stops_thread(
        self,
        thread: FakeThread,
        history_thread: FakeHistoryThread,
        monkeypatch: pytest.MonkeyPatch,
        action: Callable[[], None],
    ) -> None:
        """Closing the window and Ctrl+C both end the app cleanly."""
        monkeypatch.setattr(app, "QApplication", FakeApp(action))

        code = app.main()

        assert code == 0
        assert thread.stopped
        assert history_thread.stopped

    def test_given_started_thread_when_it_sends_then_window_shows_it(
        self, thread: FakeThread, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The thread's values arrive in the window."""
        fake_app = FakeApp(close_window)
        monkeypatch.setattr(app, "QApplication", fake_app)

        app.main()

        assert {
            "37%",
            "other.exe",
            "History is not being saved. disk full",
        } <= set(fake_app.window_texts)

    @pytest.mark.parametrize(
        ("problem", "expected"),
        [("", "43%"), ("disk error", "The history could not be read.")],
    )
    def test_given_history_when_opening_it_then_window_shows_answer(
        self,
        thread: FakeThread,
        history_thread: FakeHistoryThread,
        monkeypatch: pytest.MonkeyPatch,
        problem: str,
        expected: str,
    ) -> None:
        """Requests reach the thread, and its answers the window."""
        history_thread.problem = problem
        shown: list[str] = []

        def look_at_history() -> None:
            """Remember what the history shows, then close."""
            find_window().open_history()
            shown.extend(texts(find_window()))
            close_window()

        monkeypatch.setattr(app, "QApplication", FakeApp(look_at_history))

        app.main()

        assert expected in "\n".join(shown)

    def test_given_data_folder_when_starting_then_database_is_there(
        self,
        thread: FakeThread,
        history_thread: FakeHistoryThread,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """Both threads use the file in the user's data folder."""
        monkeypatch.setattr(app, "QApplication", FakeApp(close_window))

        app.main()

        assert thread.database_path == tmp_path / "data" / "history.db"
        assert history_thread.database_path == thread.database_path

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


class TestLogToFile:
    """Tests for `log_to_file`."""

    def test_given_warning_when_logging_then_file_has_it(
        self, tmp_path: Path
    ) -> None:
        """The file and its folder are created when needed."""
        path = tmp_path / "data" / "app.log"

        with app.log_to_file(path):
            logging.getLogger("test").warning("Cannot read %s", "memory")

        assert "WARNING test: Cannot read memory" in path.read_text("utf-8")

    def test_given_unexpected_error_when_logging_then_file_has_details(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Errors that nothing handles are logged, and still printed."""
        # pytest-qt would treat the error as a failure of this test.
        monkeypatch.setattr(sys, "excepthook", sys.__excepthook__)
        path = tmp_path / "app.log"
        error = ValueError("unexpected")

        with app.log_to_file(path):
            sys.excepthook(ValueError, error, None)

        assert "ValueError: unexpected" in path.read_text("utf-8")
        assert "ValueError: unexpected" in capsys.readouterr().err

    def test_given_end_when_logging_then_file_is_closed(
        self, tmp_path: Path
    ) -> None:
        """Nothing is written afterwards, and the settings are back."""
        path = tmp_path / "app.log"
        before = (logging.root.level, sys.excepthook)
        with app.log_to_file(path):
            logging.getLogger("test").warning("during")

        logging.getLogger("test").warning("after")

        assert "after" not in path.read_text("utf-8")
        assert (logging.root.level, sys.excepthook) == before

    def test_given_file_as_folder_when_logging_then_app_continues(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The app also works without a log file."""
        (tmp_path / "file").touch()

        with app.log_to_file(tmp_path / "file" / "app.log"):
            logging.getLogger("test").warning("during")

        assert caplog.messages[0].startswith("Cannot create the log file")
        assert caplog.messages[1] == "during"


class TestDataFolder:
    """Tests for `data_folder`."""

    def test_given_user_when_asking_then_is_outside_the_project(self) -> None:
        """Private data never ends up in the repository."""
        project = Path(app.__file__).parents[1]

        folder = app.data_folder()

        assert folder.is_absolute()
        assert not folder.is_relative_to(project)


class TestPackage:
    """Tests for importing the package."""

    @pytest.mark.parametrize(
        ("environment", "expected"),
        [({}, "1"), ({"OPENBLAS_NUM_THREADS": "4"}, "4")],
    )
    def test_given_environment_when_importing_then_limits_numpy(
        self,
        monkeypatch: pytest.MonkeyPatch,
        environment: dict[str, str],
        expected: str,
    ) -> None:
        """NumPy reserves little memory, unless the user decides."""
        monkeypatch.setattr(os, "environ", environment)

        importlib.reload(resource_monitor)

        assert environment["OPENBLAS_NUM_THREADS"] == expected
