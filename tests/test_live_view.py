"""Tests for the live view."""

from dataclasses import replace

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from pytestqt.qtbot import QtBot

from resource_monitor.sample import ProgramUsage, TopPrograms
from resource_monitor.ui.formatting import format_percent
from resource_monitor.ui.graph import DotGraph
from resource_monitor.ui.live_view import (
    CoreGrid,
    LiveView,
    ProgramTable,
    ValueTable,
)
from resource_monitor.ui.widgets import Meter, Panel
from tests.samples import (
    DETAILS,
    NO_DETAILS,
    PROGRAM,
    TOP,
    make_missing_sample,
    make_sample,
    texts,
)


@pytest.fixture
def view(qtbot: QtBot) -> LiveView:
    """Return a view without values."""
    live_view = LiveView()
    qtbot.addWidget(live_view)
    return live_view


def cursor_texts(view: LiveView) -> list[str]:
    """Return the text at the cursor of each graph."""
    return [graph.cursor_text() for graph in view.findChildren(DotGraph)]


class TestCoreGrid:
    """Tests for `CoreGrid`."""

    def test_given_loads_when_showing_then_each_core_has_a_meter(
        self, qtbot: QtBot
    ) -> None:
        """Every core has its name, load, and meter."""
        grid = CoreGrid()
        qtbot.addWidget(grid)

        grid.set_loads((5.0, 20.0))

        assert sorted(texts(grid)) == ["20%", "5%", "C0", "C1"]
        assert [m.value() for m in grid.findChildren(Meter)] == [5.0, 20.0]

    def test_given_many_cores_when_showing_then_leaves_out_meters(
        self, qtbot: QtBot
    ) -> None:
        """Computers with many cores get a compact list."""
        grid = CoreGrid()
        qtbot.addWidget(grid)

        grid.set_loads([50.0] * 64)

        assert texts(grid).count("50%") == 64
        assert grid.findChildren(Meter) == []

    def test_given_new_number_of_cores_when_showing_then_replaces_all(
        self, qtbot: QtBot
    ) -> None:
        """Cores can be added or removed while the app is running."""
        grid = CoreGrid()
        qtbot.addWidget(grid)
        grid.set_loads([50.0] * 20)

        grid.set_loads((5.0, 20.0))
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

        assert sorted(texts(grid)) == ["20%", "5%", "C0", "C1"]

    def test_given_earlier_loads_when_missing_then_marks_them(
        self, qtbot: QtBot
    ) -> None:
        """Old loads do not stay when new ones cannot be read."""
        grid = CoreGrid()
        qtbot.addWidget(grid)
        grid.set_loads((5.0, 20.0))

        grid.set_loads(None)

        assert texts(grid).count("n/a") == 2
        assert [m.value() for m in grid.findChildren(Meter)] == [None, None]


class TestValueTable:
    """Tests for `ValueTable`."""

    def test_given_values_when_showing_then_has_statistics(
        self, qtbot: QtBot
    ) -> None:
        """Each row shows the current, average, and highest value."""
        table = ValueTable(("Used",), format_percent)
        qtbot.addWidget(table)

        table.set_values([10.0, None, 60.0, 20.0])

        assert texts(table)[-4:] == ["Used", "20%", "30%", "60%"]


class TestProgramTable:
    """Tests for `ProgramTable`."""

    def test_given_no_update_when_created_then_says_it_is_reading(
        self, qtbot: QtBot
    ) -> None:
        """The first programs arrive only after two seconds."""
        table = ProgramTable()
        qtbot.addWidget(table)

        assert "Reading programs..." in texts(table)

    def test_given_programs_when_showing_then_has_their_values(
        self, qtbot: QtBot
    ) -> None:
        """Each row shows the name, processes, CPU, and memory."""
        table = ProgramTable()
        qtbot.addWidget(table)

        table.set_programs((PROGRAM,))

        assert texts(table)[4:] == ["app.exe", "3", "7.5%", "200 MB"]

    def test_given_fewer_programs_when_showing_then_clears_old_rows(
        self, qtbot: QtBot
    ) -> None:
        """Programs that are no longer in the list disappear."""
        table = ProgramTable()
        qtbot.addWidget(table)
        table.set_programs((ProgramUsage("old.exe", 1, 1.0, 1),) * 5)

        table.set_programs((PROGRAM,))

        assert "old.exe" not in texts(table)

    def test_given_no_list_when_showing_then_says_so(
        self, qtbot: QtBot
    ) -> None:
        """The table says when the processes cannot be read."""
        table = ProgramTable()
        qtbot.addWidget(table)

        table.set_programs(None)

        assert "Not available" in texts(table)


class TestLiveView:
    """Tests for `LiveView`."""

    def test_given_samples_when_showing_then_has_values_with_units(
        self, view: LiveView
    ) -> None:
        """Every metric of the newest sample is visible."""
        view.show_samples([make_sample(0), make_sample(1)], DETAILS)

        shown = texts(view)
        assert {"12%", "50%", "1.5 KB/s", "2.5 MB/s", "100 B/s"} <= set(shown)
        assert {"75%", "80%", "plugged in", "0 B of 1.0 GB"} <= set(shown)

    def test_given_details_when_showing_then_panels_have_notes(
        self, view: LiveView
    ) -> None:
        """Sizes and totals are in the borders of the panels."""
        view.show_samples([make_sample()], DETAILS)

        notes = [p.note() for p in view.findChildren(Panel) if p.note()]
        assert sorted(notes) == [
            "1.0 GB free of 2.0 TB",
            "1.0 GB in, 2.0 KB out",
            "8.0 GB of 16.0 GB",
            "up 1 d 2 h 3 min",
        ]

    def test_given_missing_values_when_showing_then_marks_them(
        self, view: LiveView
    ) -> None:
        """Values that could not be read never look like zero."""
        view.show_samples([make_missing_sample()], NO_DETAILS)

        shown = texts(view)
        assert "n/a" in shown
        assert "0%" not in shown
        assert "0 B/s" not in shown

    def test_given_unplugged_computer_when_showing_then_says_so(
        self, view: LiveView
    ) -> None:
        """The view says when the computer runs on battery."""
        details = replace(DETAILS, power_plugged=False)

        view.show_samples([make_sample()], details)

        assert "on battery" in texts(view)

    def test_given_programs_when_showing_then_fills_both_tables(
        self, view: LiveView
    ) -> None:
        """One table is ranked by CPU and the other by memory."""
        view.show_programs(TOP)

        assert texts(view).count("app.exe") == 2
        assert texts(view).count("other.exe") == 1

    def test_given_no_programs_when_showing_then_both_tables_say_so(
        self, view: LiveView
    ) -> None:
        """Failing to read processes is visible in both tables."""
        view.show_programs(None)

        assert texts(view).count("Not available") == 2

    def test_given_empty_lists_when_showing_then_tables_are_empty(
        self, view: LiveView
    ) -> None:
        """An empty list is not the same as an unavailable one."""
        view.show_programs(TopPrograms((), ()))

        assert "Not available" not in texts(view)

    def test_given_hover_when_over_one_graph_then_all_show_the_moment(
        self, view: LiveView
    ) -> None:
        """The cursor marks the same moment in all four graphs."""
        view.show_samples([make_sample(0, cpu=40.0), make_sample(1)], DETAILS)

        view.findChildren(DotGraph)[2].hovered.emit(1)

        assert sorted(cursor_texts(view)) == [
            "1 s ago  40%",
            "1.5 KB/s / 0 B/s",
            "2.5 MB/s / 100 B/s",
            "50%",
        ]

    def test_given_line_turned_off_when_moving_then_stays_hidden(
        self, view: LiveView
    ) -> None:
        """Neither the mouse nor the keys bring the line back."""
        view.show_samples([make_sample()], DETAILS)
        view.set_cursor(0)

        view.set_line_enabled(False)
        after_turning_off = cursor_texts(view)
        view.findChildren(DotGraph)[0].hovered.emit(0)
        view.move_cursor(1)

        assert after_turning_off == [""] * 4
        assert cursor_texts(view) == [""] * 4

    def test_given_line_turned_on_again_when_hovering_then_is_shown(
        self, view: LiveView
    ) -> None:
        """The line works as before after turning it on."""
        view.show_samples([make_sample()], DETAILS)
        view.set_line_enabled(False)

        view.set_line_enabled(True)
        view.findChildren(DotGraph)[0].hovered.emit(0)

        assert "Now  12%" in cursor_texts(view)

    @pytest.mark.parametrize(
        ("steps", "expected"),
        [
            ([1], "Now  12%"),
            ([1, 1], "1 s ago  40%"),
            ([1, 1, -1], "Now  12%"),
            ([1, -1], "Now  12%"),
            ([1, 1000], "5 min ago  n/a"),
        ],
    )
    def test_given_keys_when_moving_cursor_then_stays_in_graph(
        self, view: LiveView, steps: list[int], expected: str
    ) -> None:
        """The cursor starts at the newest sample and has limits."""
        view.show_samples([make_sample(0, cpu=40.0), make_sample(1)], DETAILS)

        _ = [view.move_cursor(step) for step in steps]

        assert expected in cursor_texts(view)

    def test_given_little_room_when_fitting_then_needs_less_width(
        self, view: LiveView
    ) -> None:
        """The panels change places exactly when they do not fit."""
        wide = view.minimumSizeHint().width()

        view.fit_width(wide - 1)
        narrow = view.minimumSizeHint().width()
        view.fit_width(wide)

        assert narrow < wide
        assert view.minimumSizeHint().width() == wide
