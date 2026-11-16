"""Small reusable widgets shared across pages, styled via styles/style.qss."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget


class PillButton(QPushButton):
    """A rounded button. variant is "primary", "secondary", or "link" and
    is exposed as a QSS property so style.qss can color each one."""

    def __init__(self, text: str, variant: str = "primary", parent=None):
        super().__init__(text, parent)
        self.setProperty("variant", variant)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(40)


class Card(QFrame):
    """A white, rounded-corner panel used to group content."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setAttribute(Qt.WA_StyledBackground, True)


class NavBar(QWidget):
    """Top navigation bar with the app logo and Home/About/Login/Sign Up links."""

    def __init__(self, on_home, on_about, on_login, on_signup, parent=None):
        super().__init__(parent)
        self.setObjectName("NavBar")
        self.setAttribute(Qt.WA_StyledBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(32, 16, 32, 16)
        layout.setSpacing(24)

        logo = QLabel("ServeSync")
        logo.setObjectName("Logo")
        layout.addWidget(logo)
        layout.addStretch()

        for label, handler in (
            ("Home", on_home),
            ("About", on_about),
            ("Login", on_login),
            ("Sign Up", on_signup),
        ):
            link = PillButton(label, variant="link")
            link.clicked.connect(handler)
            layout.addWidget(link)
