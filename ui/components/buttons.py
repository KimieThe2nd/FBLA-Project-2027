from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QPushButton

from styles.theme import tokens
from ui.components.motion import apply_hover_elevation


class PillButton(QPushButton):
    """A rounded button. variant is "primary", "secondary", "ghost",
    "link", "toggle", or "sidebar" and is exposed as a QSS property so the
    active theme's stylesheet can color each one. Prominent variants
    (primary/secondary) get an animated hover-elevation shadow - QSS alone
    can't animate, so that part is Python (ui/components/motion.py)."""

    def __init__(
        self,
        text: str,
        variant: str = "primary",
        parent=None,
        icon=None,
        icon_size: int = 16,
        elevated: bool | None = None,
    ):
        super().__init__(text, parent)
        self.setProperty("variant", variant)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(40)

        if icon is not None:
            self.setIcon(icon)
            self.setIconSize(QSize(icon_size, icon_size))

        should_elevate = elevated if elevated is not None else variant in ("primary", "secondary")
        if should_elevate:
            apply_hover_elevation(self, color=tokens()["accent"], max_blur=20)
