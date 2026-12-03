"""A circular initials avatar - no image assets needed, works for every
account automatically."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget

_PALETTE = ["#5EEAD4", "#818CF8", "#F59E0B", "#34D399", "#F472B6", "#60A5FA"]


def initials_of(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def color_for(seed: str) -> str:
    # Deterministic, not random: the same name always lands on the same
    # palette color, so a given person's avatar doesn't change color on
    # every repaint/re-render.
    return _PALETTE[sum(ord(c) for c in seed) % len(_PALETTE)]


class Avatar(QWidget):
    def __init__(self, text: str = "?", size: int = 36, bg: str | None = None, parent=None):
        super().__init__(parent)
        self._text = text
        self._bg = bg or color_for(text)
        self.setFixedSize(size, size)

    def set_text(self, text: str) -> None:
        self._text = text
        self._bg = color_for(text)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(self._bg))
        painter.drawEllipse(QRectF(self.rect()))

        # Fixed dark ink regardless of the active theme - every _PALETTE
        # color is bright/pastel enough that dark text stays legible on
        # all of them, so this doesn't need to follow light/dark mode.
        painter.setPen(QColor("#0B1020"))
        font = QFont(painter.font())
        font.setPixelSize(max(10, int(self.height() * 0.4)))
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignCenter, initials_of(self._text))
