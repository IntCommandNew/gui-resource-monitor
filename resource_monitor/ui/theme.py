"""Colors and fonts of the interface, as described in DESIGN.md.

The palette of the window carries the current theme, so widgets that
paint themselves find their colors with `theme_of`.
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import Enum, auto

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QWidget

FONT_FAMILIES = ("Cascadia Mono", "Consolas", "DejaVu Sans Mono")

# Makes the text 13 pixels high at the default Windows text size, and
# larger when the user chooses larger text in the system settings.
_FONT_SCALE = 13 / 12

# Regular and bold text need separate font files in a PDF file. Cascadia
# Mono has only one, so that all text there would be bold.
PAPER_FONT_FAMILIES = ("Consolas", "Menlo", "DejaVu Sans Mono")


class Metric(Enum):
    """The metrics that have their own color."""

    CPU = auto()
    MEMORY = auto()
    DISK = auto()
    NETWORK = auto()


@dataclass(frozen=True, slots=True)
class Theme:
    """The colors of one theme, named by their role."""

    background: QColor
    text: QColor
    muted: QColor
    dim: QColor
    key: QColor
    button: QColor
    button_hover: QColor
    metrics: Mapping[Metric, QColor]


DARK = Theme(
    background=QColor("#101213"),
    text=QColor("#e4e6e4"),
    muted=QColor("#9aa09f"),
    dim=QColor("#3a3f40"),
    key=QColor("#f0c674"),
    button=QColor("#2b3031"),
    button_hover=QColor("#363c3e"),
    metrics={
        Metric.CPU: QColor("#3c8ff4"),
        Metric.MEMORY: QColor("#ec7c0e"),
        Metric.DISK: QColor("#22b988"),
        Metric.NETWORK: QColor("#ab4a7d"),
    },
)

LIGHT = Theme(
    background=QColor("#f7f7f3"),
    text=QColor("#1c1f1f"),
    muted=QColor("#5a605f"),
    dim=QColor("#cfd3d0"),
    key=QColor("#7d5200"),
    button=QColor("#e0e3df"),
    button_hover=QColor("#d3d7d2"),
    metrics={
        Metric.CPU: QColor("#255691"),
        Metric.MEMORY: QColor("#be6517"),
        Metric.DISK: QColor("#2d9570"),
        Metric.NETWORK: QColor("#941862"),
    },
)

# Exported files have the same colors on white paper.
PAPER = replace(LIGHT, background=QColor("#ffffff"))


def make_palette(theme: Theme) -> QPalette:
    """Return a palette that gives standard widgets the theme's colors.

    Muted labels use the role `PlaceholderText`.
    """
    palette = QPalette()
    role = QPalette.ColorRole
    for color_role, color in (
        (role.Window, theme.background),
        (role.Base, theme.background),
        (role.WindowText, theme.text),
        (role.Text, theme.text),
        (role.PlaceholderText, theme.muted),
        (role.Button, theme.button),
        (role.ButtonText, theme.text),
        (role.ToolTipBase, theme.button),
        (role.ToolTipText, theme.text),
    ):
        palette.setColor(color_role, color)
    return palette


def theme_of(widget: QWidget) -> Theme:
    """Return the theme that the widget's palette belongs to."""
    background = widget.palette().color(QPalette.ColorRole.Window)
    if background == PAPER.background:
        return PAPER
    return LIGHT if background.lightness() > 127 else DARK


def make_font() -> QFont:
    """Return the font of the window, sized after the system's font."""
    font = QFont(list(FONT_FAMILIES))
    font.setStyleHint(QFont.StyleHint.Monospace)
    system_size = QApplication.font().pointSizeF()
    font.setPointSizeF(system_size * _FONT_SCALE)
    return font


def make_paper_font(pixels: int) -> QFont:
    """Return the font of exported pages.

    Its size does not depend on the text size of the system.
    """
    font = QFont(list(PAPER_FONT_FAMILIES))
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPixelSize(pixels)
    return font


def faded(color: QColor, background: QColor) -> QColor:
    """Return a color mixed with the background, for quieter parts."""
    share = 0.6
    return QColor.fromRgbF(
        color.redF() * share + background.redF() * (1 - share),
        color.greenF() * share + background.greenF() * (1 - share),
        color.blueF() * share + background.blueF() * (1 - share),
    )
