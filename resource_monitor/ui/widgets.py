"""Small building blocks that give the window its terminal look."""

from PySide6.QtCore import QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QFont, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import QLabel, QPushButton, QSizePolicy, QWidget

from resource_monitor.ui.theme import Metric, faded, theme_of

_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


class RoomyLabel(QLabel):
    """A label with room for some characters, so that it is steady."""

    def __init__(self, text: str, characters: int) -> None:
        """Create a label that is at least that many characters wide."""
        super().__init__(text)
        self._characters = characters

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return the size of the text, or of the reserved room."""
        width = self.fontMetrics().horizontalAdvance("0" * self._characters)
        return super().minimumSizeHint().expandedTo(QSize(width, 0))

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return the size of the text, or of the reserved room."""
        return super().sizeHint().expandedTo(self.minimumSizeHint())


def make_label(
    text: str = "",
    *,
    bold: bool = False,
    muted: bool = False,
    right: bool = False,
    characters: int = 0,
) -> QLabel:
    """Return a one-line label with room for some characters."""
    label = RoomyLabel(text, characters)
    # A program may have a name that looks like HTML.
    label.setTextFormat(Qt.TextFormat.PlainText)
    if bold:
        font = QFont()
        font.setBold(True)
        label.setFont(font)
    if muted:
        label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
    if right:
        label.setAlignment(_RIGHT)
    return label


class ElidedLabel(QLabel):
    """A label that shortens its text when there is not enough room."""

    def __init__(self) -> None:
        """Create an empty label."""
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Draw as much of the text as fits."""
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        text = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, self.width()
        )
        painter.drawText(self.rect(), _LEFT, text)


class Panel(QWidget):
    """A box with its title, and maybe a note, set into the border."""

    def __init__(self, title: str, metric: Metric | None = None) -> None:
        """Create a panel, with the border in the metric's color."""
        super().__init__()
        self._title = title
        self._metric = metric
        self._note = ""
        self._update_margins()

    def note(self) -> str:
        """Return the text at the right end of the top border."""
        return self._note

    def set_note(self, note: str) -> None:
        """Change the text at the right end of the top border."""
        self._note = note
        self.update()

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        """Adjust the margins to a new font."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._update_margins()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Draw the border, and the texts over it."""
        theme = theme_of(self)
        color = theme.metrics[self._metric] if self._metric else theme.muted
        row = self.fontMetrics().height()
        cell = self.fontMetrics().horizontalAdvance("0")
        painter = QPainter(self)
        painter.setPen(QPen(faded(color, theme.background), 1))
        painter.drawRect(
            QRectF(0.5, row / 2, self.width() - 1, self.height() - row / 2 - 1)
        )

        painter.setPen(theme.muted)
        width = self.fontMetrics().horizontalAdvance(f" {self._note} ")
        if self._note:
            box = QRectF(self.width() - width - cell, 0, width, row)
            painter.fillRect(box, theme.background)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, self._note)

        font = self.font()
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(theme.text)
        width = painter.fontMetrics().horizontalAdvance(f" {self._title} ")
        box = QRectF(cell, 0, width, row)
        painter.fillRect(box, theme.background)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, self._title)

    def _update_margins(self) -> None:
        """Keep the content inside the border."""
        row = self.fontMetrics().height()
        side = 2 * self.fontMetrics().horizontalAdvance("0")
        self.setContentsMargins(side, row + 2, side, row // 2)


class Meter(QWidget):
    """A bar of segments that shows a percentage."""

    def __init__(self, metric: Metric | None = None, cells: int = 8) -> None:
        """Create an empty meter that is at least some segments long."""
        super().__init__()
        self._metric = metric
        self._cells = cells
        self._value: float | None = None
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )

    def value(self) -> float | None:
        """Return the percentage shown, or None if it is missing."""
        return self._value

    def set_value(self, value: float | None) -> None:
        """Show a percentage, or an empty bar if it is missing."""
        self._value = value
        self.update()

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return the size of the smallest number of segments."""
        metrics = self.fontMetrics()
        return QSize(
            metrics.horizontalAdvance("0") * self._cells, metrics.height()
        )

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return the smallest size, because the layout stretches it."""
        return self.minimumSizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Draw the segments. Any load above zero fills at least one."""
        theme = theme_of(self)
        color = theme.metrics[self._metric] if self._metric else theme.muted
        cell = max(3, self.fontMetrics().horizontalAdvance("0"))
        count = self.width() // cell
        filled = 0
        if self._value:
            filled = max(1, round(count * self._value / 100))
        painter = QPainter(self)
        height = self.fontMetrics().height() // 2
        top = (self.height() - height) // 2
        for index in range(count):
            painter.fillRect(
                index * cell,
                top,
                cell - 2,
                height,
                color if index < filled else theme.dim,
            )


class KeyButton(QPushButton):
    """A flat button that shows its shortcut key before its text."""

    def __init__(self, key: str, *texts: str) -> None:
        """Create a button. The caller connects the shortcut itself.

        Args:
            key: The shortcut, which is shown before the text.
            texts: Every text that the button can have, starting with
                the first one. It always has room for the longest, so
                that nothing moves when the text changes.
        """
        super().__init__(texts[0])
        self._key = key
        self._longest = max(texts, key=len)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setToolTip(f"Shortcut: {key}")

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return the size of the longest text with room around it."""
        metrics = self.fontMetrics()
        text = f"  {self._key} {self._longest}  "
        return QSize(
            metrics.horizontalAdvance(text), max(24, metrics.height() + 8)
        )

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Return the full size, so that the text is never cut."""
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Draw the button for its current state."""
        theme = theme_of(self)
        color = theme.button
        if self.isDown():
            color = theme.dim
        elif self.underMouse():
            color = theme.button_hover
        painter = QPainter(self)
        painter.fillRect(self.rect(), color)
        if self.hasFocus():
            # A thin line can fall between two pixels when the display
            # is scaled, so the frame is what remains of a filled box.
            painter.fillRect(self.rect(), theme.text)
            painter.fillRect(self.rect().adjusted(1, 1, -1, -1), color)

        cell = self.fontMetrics().horizontalAdvance("0")
        box = self.rect().adjusted(2 * cell, 0, 0, 0)
        painter.setPen(theme.text)
        painter.drawText(
            box.adjusted((len(self._key) + 1) * cell, 0, 0, 0),
            _LEFT,
            self.text(),
        )
        font = self.font()
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(theme.key)
        painter.drawText(box, _LEFT, self._key)
