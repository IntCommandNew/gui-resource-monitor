"""Tests for the colors and fonts."""

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

from resource_monitor.ui.theme import (
    DARK,
    LIGHT,
    PAPER,
    Theme,
    faded,
    make_font,
    make_palette,
    theme_of,
)


def luminance(color: QColor) -> float:
    """Return the relative luminance as defined by WCAG."""
    red, green, blue = (
        part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4
        for part in (color.redF(), color.greenF(), color.blueF())
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: QColor, second: QColor) -> float:
    """Return the contrast ratio as defined by WCAG."""
    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("theme", [DARK, LIGHT, PAPER])
class TestTheme:
    """Tests for the instances of `Theme`."""

    @pytest.mark.parametrize("surface", ["background", "button"])
    @pytest.mark.parametrize("role", ["text", "muted", "key"])
    def test_given_theme_when_reading_text_then_contrast_is_enough(
        self, theme: Theme, role: str, surface: str
    ) -> None:
        """Every text has the contrast that accessibility rules ask."""
        ratio = contrast(getattr(theme, role), getattr(theme, surface))

        assert ratio >= 4.5

    def test_given_theme_when_reading_graphs_then_contrast_is_enough(
        self, theme: Theme
    ) -> None:
        """Every metric stands out from the background."""
        ratios = [
            contrast(color, theme.background)
            for color in theme.metrics.values()
        ]

        assert min(ratios) >= 3

    def test_given_palette_when_finding_theme_then_it_is_the_same(
        self, theme: Theme, qtbot: QtBot
    ) -> None:
        """Widgets find the theme that their window was given."""
        window = QWidget()
        qtbot.addWidget(window)
        child = QWidget(window)

        window.setPalette(make_palette(theme))

        assert theme_of(child) is theme


class TestFaded:
    """Tests for `faded`."""

    def test_given_color_when_fading_then_moves_toward_background(
        self,
    ) -> None:
        """The result lies between the color and the background."""
        result = faded(QColor(200, 100, 0), QColor(0, 0, 100))

        assert result.getRgb() == (120, 60, 40, 255)


class TestMakeFont:
    """Tests for `make_font`."""

    @pytest.mark.usefixtures("qapp")
    def test_given_system_font_when_making_font_then_has_equal_widths(
        self,
    ) -> None:
        """The terminal look needs characters of the same width."""
        font = make_font()

        assert font.families()[0] == "Cascadia Mono"
        assert font.pointSizeF() > 0
