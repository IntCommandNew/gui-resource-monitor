"""Tests for the building blocks of the window."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QHBoxLayout, QWidget
from pytestqt.qtbot import QtBot

from resource_monitor.ui.theme import DARK, Metric, faded, make_palette
from resource_monitor.ui.widgets import (
    ElidedLabel,
    KeyButton,
    Meter,
    Panel,
    TabButton,
    TabRow,
    make_label,
)


def prepare[T: QWidget](widget: T, qtbot: QtBot) -> T:
    """Give the widget the dark theme and a size."""
    qtbot.addWidget(widget)
    widget.setPalette(make_palette(DARK))
    widget.resize(200, 40)
    return widget


def count_pixels(widget: QWidget, color: QColor) -> int:
    """Return how many pixels of the widget have the color."""
    image = widget.grab().toImage()
    return sum(
        image.pixelColor(x, y) == color
        for x in range(image.width())
        for y in range(image.height())
    )


def render(widget: QWidget, x: int, scaling: float) -> QImage:
    """Draw the widget at a position, on a screen with that scaling."""
    parent = QWidget()
    parent.setPalette(make_palette(DARK))
    parent.resize(200, 80)
    widget.setParent(parent)
    widget.setGeometry(x, 0, 100, 60)
    image = QImage(parent.size() * scaling, QImage.Format.Format_RGB32)
    image.setDevicePixelRatio(scaling)
    parent.render(image)
    widget.setParent(None)
    return image


def has_sides(image: QImage, color: QColor, scaling: float) -> bool:
    """Return whether the left and right lines have the color."""
    y = round(45 * scaling)
    found = [
        x
        for x in range(image.width())
        if image.pixelColor(x, y).rgb() == color.rgb()
    ]
    middle = 60 * scaling
    return min(found, default=middle) < middle < max(found, default=middle)


SCALINGS = pytest.mark.parametrize("scaling", [1.0, 1.25, 1.5, 1.75, 2.0])


class TestMakeLabel:
    """Tests for `make_label`."""

    def test_given_markup_when_showing_then_it_stays_plain(
        self, qtbot: QtBot
    ) -> None:
        """A name that looks like HTML is not interpreted."""
        plain = make_label("<b></b>")
        qtbot.addWidget(plain)

        assert plain.sizeHint().width() > 0

    def test_given_reserved_room_when_text_is_short_then_width_stays(
        self, qtbot: QtBot
    ) -> None:
        """A label keeps its width while its text changes."""
        label = make_label("1%", characters=9)
        qtbot.addWidget(label)
        width = label.sizeHint().width()

        label.setText("100%")

        assert label.sizeHint().width() == width


class TestElidedLabel:
    """Tests for `ElidedLabel`."""

    def test_given_long_text_when_drawing_then_shortens_it(
        self, qtbot: QtBot
    ) -> None:
        """Two long texts with the same beginning look the same."""
        label = prepare(ElidedLabel(), qtbot)
        label.setText("a" * 200 + "b")
        first = label.grab().toImage()

        label.setText("a" * 200 + "c")

        assert label.grab().toImage() == first


class TestPanel:
    """Tests for `Panel`."""

    def test_given_new_note_when_drawing_then_changes(
        self, qtbot: QtBot
    ) -> None:
        """The note is part of the border."""
        panel = prepare(Panel("CPU", Metric.CPU), qtbot)
        before = panel.grab().toImage()

        panel.set_note("up 1 d")

        assert panel.note() == "up 1 d"
        assert panel.grab().toImage() != before

    @SCALINGS
    def test_given_scaling_when_drawing_then_border_is_complete(
        self, qtbot: QtBot, scaling: float
    ) -> None:
        """No side of the border falls between two pixels."""
        panel = prepare(Panel(""), qtbot)
        color = faded(DARK.muted, DARK.background)

        images = [render(panel, x, scaling) for x in range(8)]

        assert all(has_sides(image, color, scaling) for image in images)

    def test_given_larger_font_when_changing_then_margins_grow(
        self, qtbot: QtBot
    ) -> None:
        """The content stays inside the border with larger text."""
        panel = prepare(Panel("CPU"), qtbot)
        margin = panel.contentsMargins().top()
        font = QFont()
        font.setPointSize(40)

        panel.setFont(font)

        assert panel.contentsMargins().top() > margin


class TestMeter:
    """Tests for `Meter`."""

    @pytest.mark.parametrize("value", [None, 0.0])
    def test_given_nothing_to_show_when_drawing_then_bar_is_empty(
        self, qtbot: QtBot, value: float | None
    ) -> None:
        """Zero and missing values fill no segments."""
        meter = prepare(Meter(Metric.CPU), qtbot)

        meter.set_value(value)

        assert count_pixels(meter, DARK.metrics[Metric.CPU]) == 0
        assert count_pixels(meter, DARK.dim) > 0

    def test_given_small_value_when_drawing_then_fills_one_segment(
        self, qtbot: QtBot
    ) -> None:
        """A small load is still visible."""
        meter = prepare(Meter(Metric.CPU), qtbot)

        meter.set_value(0.1)

        assert count_pixels(meter, DARK.metrics[Metric.CPU]) > 0

    def test_given_full_value_when_drawing_then_fills_all_segments(
        self, qtbot: QtBot
    ) -> None:
        """At 100%, no empty segment is left."""
        meter = prepare(Meter(Metric.CPU), qtbot)

        meter.set_value(100.0)

        assert count_pixels(meter, DARK.dim) == 0


class TestKeyButton:
    """Tests for `KeyButton`."""

    def test_given_button_when_measuring_then_is_large_enough(
        self, qtbot: QtBot
    ) -> None:
        """The button is easy to hit."""
        button = prepare(KeyButton("P", "Pause", "Resume"), qtbot)

        assert button.sizeHint().height() >= 24
        assert button.sizeHint().width() >= 24

    def test_given_shorter_text_when_changing_then_size_stays(
        self, qtbot: QtBot
    ) -> None:
        """The key does not move when the text of the button changes."""
        button = prepare(KeyButton("P", "Pause", "Resume"), qtbot)
        size = button.sizeHint()

        button.setText("Resume")

        assert button.sizeHint() == size

    @SCALINGS
    def test_given_scaling_when_focused_then_frame_is_complete(
        self, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, scaling: float
    ) -> None:
        """No side of the frame falls between two pixels."""
        button = prepare(KeyButton("P", ""), qtbot)
        monkeypatch.setattr(button, "hasFocus", lambda: True)

        images = [render(button, x, scaling) for x in range(8)]

        assert all(has_sides(image, DARK.text, scaling) for image in images)

    def test_given_pressed_button_when_drawing_then_looks_different(
        self, qtbot: QtBot
    ) -> None:
        """The button reacts when it is pressed."""
        button = prepare(KeyButton("P", "Pause", "Resume"), qtbot)
        before = button.grab().toImage()

        button.setDown(True)

        assert button.grab().toImage() != before

    def test_given_mouse_when_over_button_then_looks_different(
        self, qtbot: QtBot
    ) -> None:
        """The button shows that it can be clicked."""
        button = prepare(KeyButton("P", "Pause", "Resume"), qtbot)
        before = button.grab().toImage()

        button.setAttribute(Qt.WidgetAttribute.WA_UnderMouse)

        assert button.grab().toImage() != before

    def test_given_focus_when_drawing_then_shows_frame(
        self, qtbot: QtBot
    ) -> None:
        """Keyboard users see which button is selected."""
        button = prepare(KeyButton("P", "Pause", "Resume"), qtbot)
        before = button.grab().toImage()

        with qtbot.waitExposed(button):
            button.show()
        button.activateWindow()
        button.setFocus()
        qtbot.waitUntil(button.hasFocus)

        assert button.grab().toImage() != before

    @pytest.mark.parametrize("action", ["setChecked", "setDisabled"])
    def test_given_state_when_drawing_then_looks_different(
        self, qtbot: QtBot, action: str
    ) -> None:
        """Checked and disabled buttons can be recognized."""
        button = prepare(KeyButton("C", "CPU"), qtbot)
        button.setCheckable(True)
        before = button.grab().toImage()

        getattr(button, action)(True)

        assert button.grab().toImage() != before

    @pytest.mark.parametrize(
        ("key", "clicks"),
        [
            (Qt.Key.Key_Return, 1),
            (Qt.Key.Key_Enter, 1),
            (Qt.Key.Key_Space, 1),
            (Qt.Key.Key_A, 0),
        ],
    )
    def test_given_selected_button_when_pressing_key_then_clicks(
        self, qtbot: QtBot, key: Qt.Key, clicks: int
    ) -> None:
        """Both Enter keys and Space use the button."""
        button = prepare(KeyButton("P", "Pause"), qtbot)
        received: list[bool] = []
        button.clicked.connect(lambda: received.append(True))

        QTest.keyClick(button, key)

        assert len(received) == clicks


def make_tabs(qtbot: QtBot) -> tuple[TabRow, TabButton, TabButton]:
    """Return a row with an open tab, and one that is not open."""
    row = prepare(TabRow(), qtbot)
    tabs = TabButton("V", "Live"), TabButton("H", "History")
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    for tab in tabs:
        layout.addWidget(tab)
    tabs[0].setChecked(True)
    row.adjustSize()
    return row, *tabs


class TestTabButton:
    """Tests for `TabButton` and `TabRow`."""

    def test_given_tabs_when_drawing_then_only_open_one_joins_page(
        self, qtbot: QtBot
    ) -> None:
        """The line below the tabs is interrupted at the open one."""
        row, first, second = make_tabs(qtbot)

        image = row.grab().toImage()

        bottom = image.height() - 1
        colors = [
            image.pixelColor(tab.geometry().center().x(), bottom)
            for tab in (first, second)
        ]
        assert colors == [DARK.background, DARK.muted]

    @pytest.mark.parametrize("is_open", [True, False])
    def test_given_focus_when_drawing_then_shows_frame(
        self, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, is_open: bool
    ) -> None:
        """Keyboard users see which tab is selected."""
        tab = prepare(TabButton("V", ""), qtbot)
        tab.setChecked(is_open)
        before = count_pixels(tab, DARK.text)

        monkeypatch.setattr(tab, "hasFocus", lambda: True)

        assert count_pixels(tab, DARK.text) > before + 200

    def test_given_mouse_when_over_closed_tab_then_looks_different(
        self, qtbot: QtBot
    ) -> None:
        """The tab shows that it can be clicked."""
        tab = prepare(TabButton("V", "Live"), qtbot)
        before = tab.grab().toImage()

        tab.setAttribute(Qt.WidgetAttribute.WA_UnderMouse)

        assert tab.grab().toImage() != before
