"""Lightweight, non-blocking success feedback. Used in place of
QMessageBox.information() for routine confirmations (applied, exported,
saved) so the user isn't forced to dismiss a modal for good news;
QMessageBox stays in use for warnings and destructive confirmations,
which do need explicit acknowledgment."""

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QTimer, Qt
from PySide6.QtWidgets import QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QWidget

from ui.components.icon_glyph import IconGlyph
from ui.components.motion import is_motion_enabled

_ICON_BY_KIND = {"success": "attendance", "info": "help"}

_toasts_enabled = True


def set_toasts_enabled(enabled: bool) -> None:
    global _toasts_enabled
    _toasts_enabled = enabled


def is_toasts_enabled() -> bool:
    return _toasts_enabled


class Toast(QFrame):
    def __init__(self, parent: QWidget, message: str, kind: str = "success"):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setProperty("kind", kind)
        self.setAttribute(Qt.WA_StyledBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 20, 12)
        layout.setSpacing(10)

        # Toast#Toast backgrounds are fixed per-kind colors rather than
        # theme tokens (see style_template.qss), so the icon color is
        # fixed to match rather than following light/dark mode.
        icon = IconGlyph(_ICON_BY_KIND.get(kind, "help"), size=18, color="#0B1020" if kind == "success" else "#F8FAFC")
        layout.addWidget(icon)

        label = QLabel(message)
        label.setObjectName("ToastLabel")
        label.setWordWrap(True)
        label.setMaximumWidth(320)
        layout.addWidget(label)

        self.adjustSize()

        self._opacity_effect = QGraphicsOpacityEffect(self)
        self._opacity_effect.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity_effect)

        self._fade_in = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._fade_in.setDuration(220)
        self._fade_in.setStartValue(0.0)
        self._fade_in.setEndValue(1.0)
        self._fade_in.setEasingCurve(QEasingCurve.OutCubic)

        self._fade_out = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._fade_out.setDuration(220)
        self._fade_out.setStartValue(1.0)
        self._fade_out.setEndValue(0.0)
        self._fade_out.setEasingCurve(QEasingCurve.InCubic)
        self._fade_out.finished.connect(self.deleteLater)

    def show_for(self, duration_ms: int = 2600) -> None:
        parent_widget = self.parentWidget()
        if parent_widget is not None:
            parent_rect = parent_widget.rect()
            self.move(parent_rect.width() - self.width() - 28, parent_rect.height() - self.height() - 28)
        self.show()
        self.raise_()
        if is_motion_enabled():
            self._fade_in.start()
        else:
            self._opacity_effect.setOpacity(1.0)
        QTimer.singleShot(duration_ms, self._dismiss)

    def _dismiss(self) -> None:
        if is_motion_enabled():
            self._fade_out.start()
        else:
            self.deleteLater()


def show_toast(parent: QWidget, message: str, kind: str = "success") -> Toast | None:
    if not is_toasts_enabled():
        return None
    toast = Toast(parent, message, kind)
    toast.show_for()
    return toast
