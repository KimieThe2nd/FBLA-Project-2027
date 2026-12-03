"""An original, minimal line-icon set drawn entirely with QPainter - no
bundled icon pack or external SVGs, so every glyph shares the exact same
stroke weight, color, and corner style as the rest of the UI and stays
crisp at any size or DPI.

`draw_icon()` is the single source of truth; IconGlyph (a static label) and
IconButton (a clickable, hoverable circle) both call it so the two never
drift apart visually.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QPushButton, QWidget

from ui.components.motion import apply_hover_elevation


def draw_icon(painter: QPainter, rect: QRectF, kind: str, color: str) -> None:
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.3, rect.width() / 10))
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    # Unknown kind -> a plain dot instead of a KeyError, so a typo'd icon
    # name degrades to a small visual glitch instead of crashing the page.
    drawer = _DRAWERS.get(kind, _draw_dot)
    drawer(painter, rect)
    painter.restore()


def _draw_overview(p, r):
    w, h = r.width() / 2 - 1.6, r.height() / 2 - 1.6
    p.drawRoundedRect(QRectF(r.left(), r.top(), w, h), 2, 2)
    p.drawRoundedRect(QRectF(r.right() - w, r.top(), w, h), 2, 2)
    p.drawRoundedRect(QRectF(r.left(), r.bottom() - h, w, h), 2, 2)
    p.drawRoundedRect(QRectF(r.right() - w, r.bottom() - h, w, h), 2, 2)


def _draw_explore(p, r):
    p.drawEllipse(r)
    cx, cy = r.center().x(), r.center().y()
    path = QPainterPath()
    path.moveTo(cx, r.top() + 2)
    path.lineTo(cx + 3.2, cy)
    path.lineTo(cx, r.bottom() - 2)
    path.lineTo(cx - 3.2, cy)
    path.closeSubpath()
    p.drawPath(path)


def _draw_opportunities(p, r):
    back = QRectF(r.left() + r.width() * 0.22, r.top(), r.width() * 0.78, r.height() * 0.78)
    front = QRectF(r.left(), r.top() + r.height() * 0.22, r.width() * 0.78, r.height() * 0.78)
    p.drawRoundedRect(back, 2, 2)
    p.drawRoundedRect(front, 2, 2)


def _draw_applications(p, r):
    p.drawRoundedRect(r, 2, 2)
    y1 = r.top() + r.height() * 0.38
    y2 = r.top() + r.height() * 0.62
    p.drawLine(QPointF(r.left() + 3, y1), QPointF(r.right() - 3, y1))
    p.drawLine(QPointF(r.left() + 3, y2), QPointF(r.right() - 4.5, y2))


def _draw_people(p, r):
    cx1 = r.left() + r.width() * 0.35
    cx2 = r.left() + r.width() * 0.68
    cy = r.top() + r.height() * 0.32
    rad = r.width() * 0.16
    p.drawEllipse(QPointF(cx1, cy), rad, rad)
    p.drawEllipse(QPointF(cx2, cy), rad * 0.8, rad * 0.8)
    body = QPainterPath()
    body.moveTo(r.left() + 1, r.bottom())
    body.cubicTo(r.left() + 1, r.top() + r.height() * 0.62, cx1 - rad, r.top() + r.height() * 0.55, cx1, r.top() + r.height() * 0.55)
    body.cubicTo(cx1 + rad, r.top() + r.height() * 0.55, r.right() * 0.72, r.top() + r.height() * 0.62, r.right() * 0.72, r.bottom())
    p.drawPath(body)


def _draw_calendar(p, r):
    p.drawRoundedRect(r, 2, 2)
    top_line_y = r.top() + r.height() * 0.3
    p.drawLine(QPointF(r.left(), top_line_y), QPointF(r.right(), top_line_y))
    p.drawLine(QPointF(r.left() + r.width() * 0.28, r.top() - 1), QPointF(r.left() + r.width() * 0.28, top_line_y + 1))
    p.drawLine(QPointF(r.right() - r.width() * 0.28, r.top() - 1), QPointF(r.right() - r.width() * 0.28, top_line_y + 1))


def _draw_attendance(p, r):
    p.drawRoundedRect(r, 2, 2)
    path = QPainterPath()
    path.moveTo(r.left() + r.width() * 0.26, r.top() + r.height() * 0.52)
    path.lineTo(r.left() + r.width() * 0.44, r.top() + r.height() * 0.7)
    path.lineTo(r.left() + r.width() * 0.76, r.top() + r.height() * 0.32)
    p.drawPath(path)


def _draw_hours(p, r):
    p.drawEllipse(r)
    cx, cy = r.center().x(), r.center().y()
    p.drawLine(QPointF(cx, cy), QPointF(cx, r.top() + 3))
    p.drawLine(QPointF(cx, cy), QPointF(cx + (r.width() / 2 - 4.5), cy + 1))


def _draw_passport(p, r):
    p.drawRoundedRect(r, 3, 3)
    p.drawEllipse(QRectF(r.center().x() - 2.6, r.top() + r.height() * 0.22, 5.2, 5.2))
    p.drawLine(
        QPointF(r.left() + r.width() * 0.22, r.bottom() - r.height() * 0.22),
        QPointF(r.right() - r.width() * 0.22, r.bottom() - r.height() * 0.22),
    )


def _draw_achievements(p, r):
    cx, cy = r.center().x(), r.center().y()
    outer = r.width() / 2 - 1
    inner = outer * 0.42
    path = QPainterPath()
    for i in range(10):
        angle = -math.pi / 2 + i * math.pi / 5
        radius = outer if i % 2 == 0 else inner
        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)
        if i == 0:
            path.moveTo(x, y)
        else:
            path.lineTo(x, y)
    path.closeSubpath()
    p.drawPath(path)


def _draw_pulse(p, r):
    cy = r.center().y()
    path = QPainterPath()
    path.moveTo(r.left(), cy)
    path.lineTo(r.left() + r.width() * 0.28, cy)
    path.lineTo(r.left() + r.width() * 0.4, r.top() + 1)
    path.lineTo(r.left() + r.width() * 0.56, r.bottom() - 1)
    path.lineTo(r.left() + r.width() * 0.68, cy)
    path.lineTo(r.right(), cy)
    p.drawPath(path)


def _draw_insights(p, r):
    base = r.bottom()
    bars = [0.35, 0.75, 0.5, 0.95]
    bar_w = r.width() / (len(bars) * 1.6)
    x = r.left()
    for frac in bars:
        h = r.height() * frac
        p.drawLine(QPointF(x, base), QPointF(x, base - h))
        x += bar_w * 1.6


def _draw_chart(p, r):
    p.drawLine(QPointF(r.left(), r.bottom()), QPointF(r.left(), r.top()))
    p.drawLine(QPointF(r.left(), r.bottom()), QPointF(r.right(), r.bottom()))
    path = QPainterPath()
    path.moveTo(r.left() + 1, r.bottom() - r.height() * 0.25)
    path.lineTo(r.left() + r.width() * 0.4, r.bottom() - r.height() * 0.55)
    path.lineTo(r.left() + r.width() * 0.65, r.bottom() - r.height() * 0.35)
    path.lineTo(r.right() - 1, r.top() + r.height() * 0.1)
    p.drawPath(path)


def _draw_report(p, r):
    path = QPainterPath()
    fold = r.width() * 0.28
    path.moveTo(r.left(), r.top())
    path.lineTo(r.right() - fold, r.top())
    path.lineTo(r.right(), r.top() + fold)
    path.lineTo(r.right(), r.bottom())
    path.lineTo(r.left(), r.bottom())
    path.closeSubpath()
    p.drawPath(path)
    p.drawLine(QPointF(r.right() - fold, r.top()), QPointF(r.right() - fold, r.top() + fold))
    p.drawLine(QPointF(r.right() - fold, r.top() + fold), QPointF(r.right(), r.top() + fold))


def _draw_bell(p, r):
    path = QPainterPath()
    cx = r.center().x()
    path.moveTo(cx, r.top())
    path.cubicTo(r.right() - 1, r.top() + 1, r.right() - 1, r.top() + r.height() * 0.55, r.right() - 1, r.top() + r.height() * 0.55)
    path.lineTo(r.right() - 1, r.bottom() - r.height() * 0.22)
    path.lineTo(r.left() + 1, r.bottom() - r.height() * 0.22)
    path.lineTo(r.left() + 1, r.top() + r.height() * 0.55)
    path.cubicTo(r.left() + 1, r.top() + r.height() * 0.55, r.left() + 1, r.top() + 1, cx, r.top())
    p.drawPath(path)
    bottom_y = r.bottom() - r.height() * 0.22
    p.drawLine(QPointF(r.left() + r.width() * 0.32, bottom_y), QPointF(r.right() - r.width() * 0.32, bottom_y))
    p.drawArc(QRectF(cx - r.width() * 0.16, bottom_y - 2, r.width() * 0.32, r.height() * 0.24), 180 * 16, 180 * 16)


def _draw_help(p, r):
    p.drawEllipse(r)
    cx = r.center().x()
    path = QPainterPath()
    path.moveTo(cx - r.width() * 0.14, r.top() + r.height() * 0.36)
    path.cubicTo(
        cx - r.width() * 0.14, r.top() + r.height() * 0.2, cx + r.width() * 0.18, r.top() + r.height() * 0.2,
        cx + r.width() * 0.08, r.top() + r.height() * 0.42,
    )
    path.cubicTo(cx, r.top() + r.height() * 0.5, cx, r.top() + r.height() * 0.5, cx, r.top() + r.height() * 0.6)
    p.drawPath(path)
    p.drawPoint(QPointF(cx, r.bottom() - r.height() * 0.14))


def _draw_profile(p, r):
    cx = r.center().x()
    rad = r.width() * 0.2
    p.drawEllipse(QPointF(cx, r.top() + r.height() * 0.3), rad, rad)
    body = QPainterPath()
    body.moveTo(r.left() + 1, r.bottom())
    body.cubicTo(r.left() + 1, r.top() + r.height() * 0.62, cx - rad * 1.3, r.top() + r.height() * 0.55, cx, r.top() + r.height() * 0.55)
    body.cubicTo(cx + rad * 1.3, r.top() + r.height() * 0.55, r.right() - 1, r.top() + r.height() * 0.62, r.right() - 1, r.bottom())
    p.drawPath(body)


def _draw_settings(p, r):
    cx, cy = r.center().x(), r.center().y()
    outer = r.width() / 2 - 1
    p.drawEllipse(QPointF(cx, cy), outer * 0.42, outer * 0.42)
    for i in range(8):
        angle = i * math.pi / 4
        x1 = cx + math.cos(angle) * outer * 0.62
        y1 = cy + math.sin(angle) * outer * 0.62
        x2 = cx + math.cos(angle) * outer
        y2 = cy + math.sin(angle) * outer
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _draw_search(p, r):
    circle = QRectF(r.left(), r.top(), r.width() * 0.68, r.height() * 0.68)
    p.drawEllipse(circle)
    p.drawLine(
        QPointF(circle.right() - 2, circle.bottom() - 2),
        QPointF(r.right(), r.bottom()),
    )


def _draw_logout(p, r):
    box = QRectF(r.left(), r.top(), r.width() * 0.55, r.height())
    p.drawRoundedRect(box, 2, 2)
    cy = r.center().y()
    p.drawLine(QPointF(box.right() - 2, cy), QPointF(r.right(), cy))
    path = QPainterPath()
    path.moveTo(r.right() - r.width() * 0.22, cy - r.height() * 0.2)
    path.lineTo(r.right(), cy)
    path.lineTo(r.right() - r.width() * 0.22, cy + r.height() * 0.2)
    p.drawPath(path)


def _draw_chevron_left(p, r):
    path = QPainterPath()
    path.moveTo(r.right() - 2, r.top() + 1)
    path.lineTo(r.left() + 1, r.center().y())
    path.lineTo(r.right() - 2, r.bottom() - 1)
    p.drawPath(path)


def _draw_chevron_right(p, r):
    path = QPainterPath()
    path.moveTo(r.left() + 2, r.top() + 1)
    path.lineTo(r.right() - 1, r.center().y())
    path.lineTo(r.left() + 2, r.bottom() - 1)
    p.drawPath(path)


def _draw_sun(p, r):
    cx, cy = r.center().x(), r.center().y()
    rad = r.width() * 0.22
    p.drawEllipse(QPointF(cx, cy), rad, rad)
    for i in range(8):
        angle = i * math.pi / 4
        x1 = cx + math.cos(angle) * (rad + 2)
        y1 = cy + math.sin(angle) * (rad + 2)
        x2 = cx + math.cos(angle) * (rad + 5)
        y2 = cy + math.sin(angle) * (rad + 5)
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _draw_moon(p, r):
    path = QPainterPath()
    path.addEllipse(r)
    cutout = QRectF(r.left() + r.width() * 0.3, r.top() - r.height() * 0.1, r.width(), r.height())
    cutout_path = QPainterPath()
    cutout_path.addEllipse(cutout)
    p.drawPath(path.subtracted(cutout_path))


def _draw_motion(p, r):
    cy = r.center().y()
    path = QPainterPath()
    path.moveTo(r.left(), cy)
    path.cubicTo(
        r.left() + r.width() * 0.25, r.top(),
        r.left() + r.width() * 0.25, r.bottom(),
        r.left() + r.width() * 0.5, cy,
    )
    path.cubicTo(
        r.left() + r.width() * 0.75, r.top(),
        r.left() + r.width() * 0.75, r.bottom(),
        r.right(), cy,
    )
    p.drawPath(path)


def _draw_dot(p, r):
    p.drawEllipse(r.center(), r.width() * 0.2, r.width() * 0.2)


_DRAWERS = {
    "overview": _draw_overview,
    "explore": _draw_explore,
    "opportunities": _draw_opportunities,
    "applications": _draw_applications,
    "people": _draw_people,
    "calendar": _draw_calendar,
    "attendance": _draw_attendance,
    "hours": _draw_hours,
    "passport": _draw_passport,
    "achievements": _draw_achievements,
    "pulse": _draw_pulse,
    "insights": _draw_insights,
    "chart": _draw_chart,
    "report": _draw_report,
    "bell": _draw_bell,
    "help": _draw_help,
    "profile": _draw_profile,
    "settings": _draw_settings,
    "search": _draw_search,
    "logout": _draw_logout,
    "chevron_left": _draw_chevron_left,
    "chevron_right": _draw_chevron_right,
    "sun": _draw_sun,
    "moon": _draw_moon,
    "motion": _draw_motion,
}


def icon_pixmap(kind: str, size: int, color: str) -> QPixmap:
    """Renders an icon to a QPixmap for use as a QIcon - needed wherever a
    Qt widget wants an icon (QPushButton.setIcon) rather than a child
    QWidget."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    inset = size * 0.14
    draw_icon(painter, QRectF(inset, inset, size - 2 * inset, size - 2 * inset), kind, color)
    painter.end()
    return pixmap


def icon(kind: str, size: int, color: str) -> QIcon:
    return QIcon(icon_pixmap(kind, size, color))


class IconGlyph(QWidget):
    """A small static icon, used inline next to text (stat cards, section
    headings, card titles)."""

    def __init__(self, kind: str, size: int = 18, color: str = "#94A3B8", parent=None):
        super().__init__(parent)
        self._kind = kind
        self._color = color
        self.setFixedSize(size, size)

    def set_color(self, color: str) -> None:
        self._color = color
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        draw_icon(painter, QRectF(self.rect()).adjusted(2, 2, -2, -2), self._kind, self._color)


class IconButton(QPushButton):
    """A clickable, hoverable circular icon button - used in the top bar
    and the sidebar's collapse toggle."""

    def __init__(self, kind: str, size: int = 36, color: str = "#94A3B8", tooltip: str = "", parent=None):
        super().__init__(parent)
        self._kind = kind
        self._color = color
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("IconButton")
        if tooltip:
            self.setToolTip(tooltip)
            self.setAccessibleName(tooltip)
        apply_hover_elevation(self, color=color, max_blur=16)

    def set_color(self, color: str) -> None:
        self._color = color
        self.update()

    def set_kind(self, kind: str) -> None:
        self._kind = kind
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        inset = self.width() * 0.22
        draw_icon(painter, QRectF(self.rect()).adjusted(inset, inset, -inset, -inset), self._kind, self._color)
