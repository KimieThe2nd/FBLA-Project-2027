"""An animated circular progress ring, drawn with QPainter and driven by a
real QPropertyAnimation (not a QSS trick) - used for the volunteer
dashboard's impact overview and the Impact Passport's signature hours ring."""

from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from styles.theme import tokens
from ui.components.motion import is_motion_enabled


class CircularProgress(QWidget):
    """track_color/progress_color default to the active theme's border and
    accent colors, read fresh on every paint - not cached at construction -
    so the ring (and its text) stays legible after a light/dark toggle
    instead of keeping whichever theme was active when it was built."""

    def __init__(
        self,
        size: int = 132,
        thickness: int = 11,
        track_color: str | None = None,
        progress_color: str | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._thickness = thickness
        self._track_color_override = track_color
        self._progress_color_override = progress_color
        self._display_value = 0.0
        self._label = ""
        self._sublabel = ""

        self._animation = QPropertyAnimation(self, b"displayValue", self)
        self._animation.setDuration(700)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)

    def _get_display_value(self) -> float:
        return self._display_value

    def _set_display_value(self, value: float) -> None:
        self._display_value = value
        self.update()

    displayValue = Property(float, _get_display_value, _set_display_value)

    def set_value(self, value: float, label: str = "", sublabel: str = "") -> None:
        value = max(0.0, min(1.0, value))
        self._label = label
        self._sublabel = sublabel
        if not is_motion_enabled():
            self._set_display_value(value)
            return
        self._animation.stop()
        self._animation.setStartValue(self._display_value)
        self._animation.setEndValue(value)
        self._animation.start()

    def paintEvent(self, event) -> None:
        t = tokens()
        track_color = self._track_color_override or t["border"]
        progress_color = self._progress_color_override or t["accent"]

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(
            self._thickness / 2, self._thickness / 2, self.width() - self._thickness, self.height() - self._thickness
        )

        track_pen = QPen(QColor(track_color))
        track_pen.setWidthF(self._thickness)
        track_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(track_pen)
        painter.drawArc(rect, 0, 360 * 16)

        if self._display_value > 0:
            progress_pen = QPen(QColor(progress_color))
            progress_pen.setWidthF(self._thickness)
            progress_pen.setCapStyle(Qt.RoundCap)
            painter.setPen(progress_pen)
            span = int(self._display_value * 360 * 16)
            painter.drawArc(rect, 90 * 16, -span)

        if self._label:
            painter.setPen(QColor(t["text_primary"]))
            font = QFont(painter.font())
            font.setPixelSize(max(14, int(self.height() * 0.19)))
            font.setWeight(QFont.Bold)
            painter.setFont(font)
            label_rect = self.rect().adjusted(0, -int(self.height() * 0.06), 0, -int(self.height() * 0.06))
            painter.drawText(label_rect, Qt.AlignCenter, self._label)

        if self._sublabel:
            painter.setPen(QColor(t["text_secondary"]))
            font2 = QFont(painter.font())
            font2.setPixelSize(max(10, int(self.height() * 0.09)))
            font2.setWeight(QFont.Normal)
            painter.setFont(font2)
            sub_rect = self.rect().adjusted(0, int(self.height() * 0.2), 0, int(self.height() * 0.2))
            painter.drawText(sub_rect, Qt.AlignCenter, self._sublabel)
