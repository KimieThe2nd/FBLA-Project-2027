"""Shared animation infrastructure.

Qt Style Sheets have no `transition` property - QSS can only swap colors
instantly on :hover/:pressed. Real smooth motion requires QPropertyAnimation
in Python, which is what everything in this module (and the custom-painted
widgets that use it) does.

`is_motion_enabled()` is the single reduced-motion switch every animated
widget in the app checks before starting an animation - when disabled,
widgets jump straight to their end state instead.
"""

from PySide6.QtCore import QEasingCurve, QEvent, QObject, QPropertyAnimation
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QWidget

_motion_enabled = True


def set_motion_enabled(enabled: bool) -> None:
    global _motion_enabled
    _motion_enabled = enabled


def is_motion_enabled() -> bool:
    return _motion_enabled


class HoverElevation(QObject):
    """A soft drop shadow that grows on hover and briefly flattens on
    press - animated elevation, applied to cards and prominent buttons."""

    def __init__(self, widget: QWidget, color: str = "#5EEAD4", max_blur: int = 28, rest_blur: int = 0):
        super().__init__(widget)
        self._max_blur = max_blur
        self._rest_blur = rest_blur

        # Zero offset (a centered glow, not a directional drop-shadow): at
        # blurRadius=0 a shadow with any offset renders as a hard-edged
        # duplicate silhouette of the whole widget (text included) peeking
        # out from behind it, since there's no blur to soften/hide it. Zero
        # offset means the shadow is perfectly hidden behind the opaque
        # widget until blur actually grows on hover.
        self.effect = QGraphicsDropShadowEffect(widget)
        self.effect.setBlurRadius(rest_blur)
        self.effect.setOffset(0, 0)
        self.effect.setColor(QColor(color))
        widget.setGraphicsEffect(self.effect)

        self.animation = QPropertyAnimation(self.effect, b"blurRadius", self)
        widget.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:
        if not is_motion_enabled():
            return False
        if event.type() == QEvent.Enter:
            self._animate_to(self._max_blur, 180)
        elif event.type() == QEvent.Leave:
            self._animate_to(self._rest_blur, 180)
        elif event.type() == QEvent.MouseButtonPress:
            self._animate_to(self._rest_blur, 80)
        elif event.type() == QEvent.MouseButtonRelease:
            self._animate_to(self._max_blur, 140)
        return False

    def _animate_to(self, value: int, duration: int) -> None:
        self.animation.stop()
        self.animation.setDuration(duration)
        self.animation.setStartValue(self.effect.blurRadius())
        self.animation.setEndValue(value)
        self.animation.start()


def apply_hover_elevation(widget: QWidget, color: str = "#5EEAD4", max_blur: int = 28) -> HoverElevation:
    return HoverElevation(widget, color=color, max_blur=max_blur)


_fade_registry: dict[int, tuple[QGraphicsOpacityEffect, QPropertyAnimation]] = {}


def fade_in(widget: QWidget, duration: int = 160) -> None:
    """A gentle opacity transition for page navigation - call right after
    showing new content. Reuses one effect/animation pair per widget
    (keyed by id) so repeated navigation doesn't leak QObjects.

    The opacity effect is removed again once the fade finishes instead of
    staying attached forever: Qt mis-positions a descendant widget that has
    its own QGraphicsEffect (e.g. a hover-elevated button or row, via
    apply_hover_elevation) when an ancestor also keeps one permanently
    installed - it can render far outside its actual layout position. Kept
    only for the duration of the animation, this never shows up."""
    if not is_motion_enabled():
        return

    key = id(widget)
    pair = _fade_registry.get(key)
    if pair is None:
        effect = QGraphicsOpacityEffect(widget)
        animation = QPropertyAnimation(effect, b"opacity", widget)
        animation.setEasingCurve(QEasingCurve.OutCubic)

        def _remove_effect() -> None:
            if widget.graphicsEffect() is effect:
                widget.setGraphicsEffect(None)

        animation.finished.connect(_remove_effect)
        _fade_registry[key] = (effect, animation)
    else:
        effect, animation = pair

    animation.stop()
    widget.setGraphicsEffect(effect)
    effect.setOpacity(0.0)
    animation.setDuration(duration)
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    animation.start()
