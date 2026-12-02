from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton


class PillButton(QPushButton):
    """A rounded button. variant is "primary", "secondary", "ghost",
    "link", or "toggle" and is exposed as a QSS property so the active
    theme's stylesheet can color each one."""

    def __init__(self, text: str, variant: str = "primary", parent=None):
        super().__init__(text, parent)
        self.setProperty("variant", variant)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(40)
