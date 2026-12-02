from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.components.buttons import PillButton

APP_NAME = "ServeSync"


class NavBar(QWidget):
    """Top navigation bar: logo, Home / Explore Opportunities / About links,
    and Log In / Get Started actions. Each parameter is a plain callable so
    the bar has no page-navigation logic of its own."""

    def __init__(self, on_home, on_explore, on_about, on_login, on_get_started, parent=None):
        super().__init__(parent)
        self.setObjectName("NavBar")
        self.setAttribute(Qt.WA_StyledBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(32, 16, 32, 16)
        layout.setSpacing(20)

        logo = QLabel(APP_NAME)
        logo.setObjectName("Logo")
        layout.addWidget(logo)
        layout.addStretch()

        for label, handler in (
            ("Home", on_home),
            ("Explore Opportunities", on_explore),
            ("About", on_about),
        ):
            link = PillButton(label, variant="link")
            link.clicked.connect(handler)
            layout.addWidget(link)

        login_btn = PillButton("Log In", variant="link")
        login_btn.clicked.connect(on_login)
        layout.addWidget(login_btn)

        get_started_btn = PillButton("Get Started", variant="primary")
        get_started_btn.clicked.connect(on_get_started)
        layout.addWidget(get_started_btn)


class Footer(QWidget):
    """Simple branding + navigation footer shown at the bottom of the
    homepage's scroll content."""

    def __init__(self, on_home, on_login, on_get_started, parent=None):
        super().__init__(parent)
        self.setObjectName("Footer")
        self.setAttribute(Qt.WA_StyledBackground, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(48, 32, 48, 32)
        outer.setSpacing(12)

        brand = QLabel(APP_NAME)
        brand.setObjectName("FooterBrand")
        outer.addWidget(brand)

        tagline = QLabel("Connecting volunteers and nonprofit organizations.")
        tagline.setObjectName("FooterText")
        outer.addWidget(tagline)

        links = QHBoxLayout()
        links.setSpacing(16)
        for label, handler in (("Home", on_home), ("Log In", on_login), ("Get Started", on_get_started)):
            link = PillButton(label, variant="link")
            link.clicked.connect(handler)
            links.addWidget(link)
        links.addStretch()
        outer.addLayout(links)

        copyright_label = QLabel("© 2027 ServeSync. Built for the FBLA Coding & Programming event.")
        copyright_label.setObjectName("FooterText")
        outer.addWidget(copyright_label)
