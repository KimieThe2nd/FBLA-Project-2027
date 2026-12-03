"""Signature visual #1: a gently animated network of connected nodes,
representing volunteers and organizations linked into one community.
Deterministic layout (seeded), ~30fps repaint of a few dozen points -
lightweight and original, not a stock animation.

Respects reduced motion: with motion disabled, it renders one static frame
instead of starting the repaint timer."""

import math
import random

from PySide6.QtCore import QPointF, QTimer, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ui.components.motion import is_motion_enabled


class LivingImpactVisual(QWidget):
    def __init__(self, node_count: int = 16, accent: str = "#5EEAD4", parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        # Purely decorative - let clicks pass through rather than treat this
        # as an opaque widget that could steal focus/hover from whatever
        # it's layered near.
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._accent = accent
        self._t = 0.0
        self._nodes = []

        rng = random.Random(42)
        for _ in range(node_count):
            self._nodes.append(
                {
                    "x": rng.uniform(0.08, 0.92),
                    "y": rng.uniform(0.08, 0.92),
                    "r": rng.uniform(3.0, 6.5),
                    "phase": rng.uniform(0, 2 * math.pi),
                    "speed": rng.uniform(0.5, 1.3),
                }
            )

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        if is_motion_enabled():
            self._timer.start(33)

    def _tick(self) -> None:
        self._t += 0.02
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        points = []
        for node in self._nodes:
            pulse = 0.5 + 0.5 * math.sin(self._t * node["speed"] + node["phase"])
            x = node["x"] * w
            y = node["y"] * h + math.sin(self._t * 0.5 + node["phase"]) * 7
            points.append((x, y, node["r"] + pulse * 2.2, pulse))

        accent = QColor(self._accent)
        pen = QPen()
        pen.setWidthF(1.1)
        painter.setPen(pen)
        max_dist = w * 0.3
        for i in range(len(points)):
            x1, y1, _, _ = points[i]
            for j in range(i + 1, len(points)):
                x2, y2, _, _ = points[j]
                dist = math.hypot(x1 - x2, y1 - y2)
                if dist < max_dist:
                    alpha = max(0, 60 - int(dist / max_dist * 60))
                    if alpha <= 2:
                        continue
                    line_color = QColor(accent)
                    line_color.setAlpha(alpha)
                    pen.setColor(line_color)
                    painter.setPen(pen)
                    painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        painter.setPen(Qt.NoPen)
        for x, y, r, pulse in points:
            dot_color = QColor(accent)
            dot_color.setAlpha(150 + int(pulse * 70))
            painter.setBrush(dot_color)
            painter.drawEllipse(QPointF(x, y), r, r)
