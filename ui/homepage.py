"""Landing page: hero section, call-to-action buttons, and a How It Works
section. All navigation is done by emitting signals - MainWindow decides
which page to switch to."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ui.components import Card, NavBar, PillButton


class HomePage(QWidget):
    go_login = Signal()
    go_signup = Signal()
    # Carries the account type ("volunteer" or "org_admin") the user wants
    # to sign up as, so the signup page can pre-select the right tab.
    go_signup_as = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(
            NavBar(
                on_home=lambda: None,
                on_about=self._scroll_to_about,
                on_login=self.go_login.emit,
                on_signup=self.go_signup.emit,
            )
        )

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll)

        content = QWidget()
        content.setObjectName("HomeContent")
        content.setAttribute(Qt.WA_StyledBackground, True)
        scroll.setWidget(content)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(48, 64, 48, 64)
        content_layout.setSpacing(48)
        content_layout.setAlignment(Qt.AlignTop)

        content_layout.addLayout(self._build_hero())
        self._about_section = self._build_how_it_works()
        content_layout.addWidget(self._about_section)
        content_layout.addStretch()

        self._scroll_area = scroll

    def _build_hero(self) -> QVBoxLayout:
        hero = QVBoxLayout()
        hero.setSpacing(16)
        hero.setAlignment(Qt.AlignHCenter)

        heading = QLabel("Your Time. Their Mission. Our Community.")
        heading.setObjectName("HeroHeading")
        heading.setAlignment(Qt.AlignCenter)
        heading.setWordWrap(True)
        hero.addWidget(heading)

        subheading = QLabel(
            "ServeSync connects volunteers with nonprofit organizations - "
            "making it simple to discover meaningful opportunities, give back, "
            "and track your impact, all in one place."
        )
        subheading.setObjectName("HeroSubheading")
        subheading.setAlignment(Qt.AlignCenter)
        subheading.setWordWrap(True)
        subheading.setMaximumWidth(700)
        hero.addWidget(subheading, 0, Qt.AlignHCenter)

        buttons = QHBoxLayout()
        buttons.setSpacing(16)
        buttons.setAlignment(Qt.AlignCenter)

        find_btn = PillButton("Find Opportunities", variant="primary")
        find_btn.clicked.connect(lambda: self.go_signup_as.emit("volunteer"))
        buttons.addWidget(find_btn)

        give_btn = PillButton("Give Opportunities", variant="secondary")
        give_btn.clicked.connect(lambda: self.go_signup_as.emit("org_admin"))
        buttons.addWidget(give_btn)

        hero.addSpacing(8)
        hero.addLayout(buttons)
        return hero

    def _build_how_it_works(self) -> QWidget:
        section = QWidget()
        section.setObjectName("AboutSection")
        layout = QVBoxLayout(section)
        layout.setSpacing(24)

        title = QLabel("How It Works")
        title.setObjectName("SectionHeading")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        steps = QHBoxLayout()
        steps.setSpacing(24)

        step_copy = [
            ("1. Create an Account", "Sign up as a volunteer or a nonprofit organization in just a minute."),
            ("2. Connect", "Volunteers discover opportunities; organizations share their mission and needs."),
            ("3. Make an Impact", "Track your service hours and grow a community built around giving back."),
        ]
        for title_text, body_text in step_copy:
            steps.addWidget(self._build_step_card(title_text, body_text))

        layout.addLayout(steps)
        return section

    def _build_step_card(self, title_text: str, body_text: str) -> Card:
        card = Card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(8)

        title = QLabel(title_text)
        title.setObjectName("CardTitle")
        title.setWordWrap(True)
        layout.addWidget(title)

        body = QLabel(body_text)
        body.setObjectName("CardBody")
        body.setWordWrap(True)
        layout.addWidget(body)

        return card

    def _scroll_to_about(self) -> None:
        self._scroll_area.ensureWidgetVisible(self._about_section)
