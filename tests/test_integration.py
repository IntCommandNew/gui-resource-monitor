"""Tests of the whole app, from reading metrics to showing them."""

import signal
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest
from PySide6.QtCore import QSettings
from pytestqt.qtbot import QtBot

from resource_monitor import __main__ as app
from resource_monitor import workers
from resource_monitor.ui.history_view import HistoryView
from resource_monitor.ui.live_view import LiveView
from tests.samples import texts
from tests.test_main import FakeApp, close_window, find_window

type RunApp = Callable[[Callable[[], None]], None]

# How the window shows the used disk space, the only metric that is not
# the real one.
USED_SPACE = "61%"


def read_space(path: str) -> SimpleNamespace:
    """Return the same used space for every drive."""
    return SimpleNamespace(percent=61.0, free=39, total=100)


def count_samples(database: Path) -> int:
    """Return how many samples with the known value are saved."""
    try:
        with closing(sqlite3.connect(database)) as connection:
            return connection.execute(
                "SELECT count(*) FROM samples WHERE disk_percent = 61"
            ).fetchone()[0]
    except sqlite3.OperationalError:
        # The sampling thread has not created the table yet.
        return 0


def live_texts() -> list[str]:
    """Return the texts of the Live page."""
    return texts(find_window().findChildren(LiveView)[0])


def history_texts() -> list[str]:
    """Return the texts of the History page."""
    return texts(find_window().findChildren(HistoryView)[0])


@pytest.fixture
def database(tmp_path: Path) -> Path:
    """Return the path of the app's database, in an existing folder."""
    (tmp_path / "data").mkdir()
    return tmp_path / "data" / "history.db"


@pytest.fixture
def run_app(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, database: Path
) -> Iterator[RunApp]:
    """Return a function that runs the app with its real threads.

    It does something in the open window, then closes it. Samples are
    taken faster than usual, and the user's own data is not touched.
    """
    monkeypatch.setattr(psutil, "disk_usage", read_space)
    monkeypatch.setattr(workers, "SAMPLE_INTERVAL", 0.05)
    monkeypatch.setattr(app, "data_folder", lambda: database.parent)
    QSettings.setPath(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        str(tmp_path),
    )
    handler = signal.getsignal(signal.SIGINT)

    def run(action: Callable[[], None]) -> None:
        """Run the app until the action has ended or failed."""

        def act_and_close() -> None:
            """Close the window in any case, or the test never ends."""
            try:
                action()
            finally:
                close_window()

        monkeypatch.setattr(app, "QApplication", FakeApp(act_and_close))
        assert app.main() == 0

    yield run
    signal.signal(signal.SIGINT, handler)


class TestApp:
    """Tests for all parts of the app together."""

    def test_given_real_threads_when_running_then_values_reach_history(
        self, run_app: RunApp, database: Path, qtbot: QtBot
    ) -> None:
        """A value is read, shown live, saved, and found again."""
        steps: list[str] = []

        def follow_value() -> None:
            """Wait for the value at each place on its way."""
            qtbot.waitUntil(lambda: USED_SPACE in live_texts())
            steps.append("live")
            qtbot.waitUntil(lambda: count_samples(database) >= 3)
            steps.append("saved")
            find_window().open_history()
            # The average, the lowest, and the highest value.
            qtbot.waitUntil(lambda: history_texts().count(USED_SPACE) >= 3)
            steps.append("history")

        run_app(follow_value)

        assert steps == ["live", "saved", "history"]

    def test_given_earlier_run_when_opening_history_then_has_its_samples(
        self,
        run_app: RunApp,
        database: Path,
        monkeypatch: pytest.MonkeyPatch,
        qtbot: QtBot,
    ) -> None:
        """The history survives a restart of the app."""
        run_app(lambda: qtbot.waitUntil(lambda: count_samples(database) > 0))
        before = count_samples(database)
        monkeypatch.setattr(workers, "SAMPLE_INTERVAL", 60)
        shown: list[str] = []

        def look_at_history() -> None:
            """Open the history before there is any new sample."""
            find_window().open_history()
            qtbot.waitUntil(lambda: USED_SPACE in history_texts())
            shown.extend(history_texts())

        run_app(look_at_history)

        assert shown.count(USED_SPACE) >= 3
        assert count_samples(database) == before
