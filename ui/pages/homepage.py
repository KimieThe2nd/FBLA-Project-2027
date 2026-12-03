"""Landing page: nav bar, a full-bleed dark hero (with the Living Impact
signature visual), how-it-works, two pathway cards, a featured-
opportunities preview, and a footer. Navigation is done entirely through
signals - MainWindow owns the decision of which page to show."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from repositories.sample_data_repository import get_featured_opportunities
from ui.components import Card, Footer, LivingImpactVisual, NavBar, PathwayCard, PillButton
from ui.components.cards import FeaturedOpportunityCard


class HomePage(QWidget):
    go_login = Signal()
    go_signup = Signal()
    # Carries the account type ("volunteer" or "org_admin") so the signup
    # page can pre-select the right tab.
    go_signup_as = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(
            NavBar(
                on_home=self._scroll_to_top,
                on_explore=self._scroll_to_opportunities,
                on_about=self._scroll_to_how_it_works,
                on_login=self.go_login.emit,
                on_get_started=lambda: self.go_signup_as.emit("volunteer"),
            )
        )

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll)
        self._scroll_area = scroll

        content = QWidget()
        content.setObjectName("HomeContent")
        content.setAttribute(Qt.WA_StyledBackground, True)
        scroll.setWidget(content)
        # setAutoFillBackground(False) here and on the viewport above lets
        # #HomeContent's own styled background show through the scroll area
        # instead of Qt's default palette fill - see style_template.qss for
        # why this uses autofill rather than a stylesheet on the scroll area.
        content.setAutoFillBackground(False)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(64)
        content_layout.setAlignment(Qt.AlignTop)

        content_layout.addWidget(self._build_hero())

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(48, 0, 48, 0)
        body_layout.setSpacing(64)

        self._how_it_works_section = self._build_how_it_works()
        body_layout.addWidget(self._how_it_works_section)

        body_layout.addLayout(self._build_pathways())

        self._opportunities_section = self._build_featured_opportunities()
        body_layout.addWidget(self._opportunities_section)

        content_layout.addWidget(body)

        content_layout.addWidget(
            Footer(
                on_home=self._scroll_to_top,
                on_login=self.go_login.emit,
                on_get_started=lambda: self.go_signup_as.emit("volunteer"),
            )
        )

    # ---------- sections ----------

    def _build_hero(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("HeroPanel")
        panel.setAttribute(Qt.WA_StyledBackground, True)

        row = QHBoxLayout(panel)
        row.setContentsMargins(48, 72, 48, 72)
        row.setSpacing(48)

        text_col = QVBoxLayout()
        text_col.setSpacing(16)

        eyebrow = QLabel("VOLUNTEER MANAGEMENT, REIMAGINED")
        eyebrow.setObjectName("HeroEyebrow")
        text_col.addWidget(eyebrow)

        heading = QLabel("Your Time. Their Mission. Our Community.")
        heading.setObjectName("HeroHeading")
        heading.setWordWrap(True)
        text_col.addWidget(heading)

        subheading = QLabel(
            "Discover meaningful volunteer opportunities, empower local organizations, "
            "and turn everyday actions into lasting community impact."
        )
        subheading.setObjectName("HeroSubheading")
        subheading.setWordWrap(True)
        subheading.setMaximumWidth(520)
        text_col.addWidget(subheading)

        buttons = QHBoxLayout()
        buttons.setSpacing(16)

        find_btn = PillButton("Find Opportunities", variant="primary")
        find_btn.clicked.connect(lambda: self.go_signup_as.emit("volunteer"))
        buttons.addWidget(find_btn)

        give_btn = PillButton("Give Opportunities", variant="secondary")
        give_btn.clicked.connect(lambda: self.go_signup_as.emit("org_admin"))
        buttons.addWidget(give_btn)
        buttons.addStretch()

        text_col.addSpacing(8)
        text_col.addLayout(buttons)
        text_col.addStretch()

        row.addLayout(text_col, stretch=3)

        visual = LivingImpactVisual()
        visual_wrapper = QVBoxLayout()
        visual_wrapper.addStretch()
        visual_wrapper.addWidget(visual)
        visual_wrapper.addStretch()
        row.addLayout(visual_wrapper, stretch=2)

        return panel

    def _build_how_it_works(self) -> QWidget:
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setSpacing(24)

        eyebrow = QLabel("THE PROCESS")
        eyebrow.setObjectName("SectionEyebrow")
        eyebrow.setAlignment(Qt.AlignCenter)
        layout.addWidget(eyebrow)

        title = QLabel("How It Works")
        title.setObjectName("SectionHeading")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        steps = QHBoxLayout()
        steps.setSpacing(24)

        step_copy = [
            ("1", "Discover or Create Opportunities", "Volunteers browse causes they care about; organizations publish the help they need."),
            ("2", "Connect with Your Community", "Applications, approvals, and schedules keep volunteers and organizations in sync."),
            ("3", "Serve and Make an Impact", "Verified hours and achievements turn service into a lasting record of impact."),
        ]
        for number, title_text, body_text in step_copy:
            steps.addWidget(self._build_step_card(number, title_text, body_text))

        layout.addLayout(steps)
        return section

    def _build_pathways(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(24)

        volunteer_card = PathwayCard(
            "Make a Difference",
            "Find volunteer opportunities that match your interests, skills, and schedule, "
            "and build a verified record of your community impact.",
            "Join as a Volunteer",
        )
        volunteer_card.activated.connect(lambda: self.go_signup_as.emit("volunteer"))
        row.addWidget(volunteer_card)

        org_card = PathwayCard(
            "Grow Your Impact",
            "Publish opportunities, manage applicants and schedules, and track the "
            "difference your organization is making in the community.",
            "Join as an Organization",
        )
        org_card.activated.connect(lambda: self.go_signup_as.emit("org_admin"))
        row.addWidget(org_card)

        return row

    def _build_featured_opportunities(self) -> QWidget:
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setSpacing(24)

        eyebrow = QLabel("OPEN RIGHT NOW")
        eyebrow.setObjectName("SectionEyebrow")
        eyebrow.setAlignment(Qt.AlignCenter)
        layout.addWidget(eyebrow)

        title = QLabel("Featured Community Opportunities")
        title.setObjectName("SectionHeading")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("A preview of the kinds of opportunities you'll find on ServeSync.")
        subtitle.setObjectName("SectionSubheading")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        grid = QGridLayout()
        grid.setSpacing(20)
        opportunities = get_featured_opportunities()
        columns = 2
        for index, opportunity in enumerate(opportunities):
            card = FeaturedOpportunityCard(
                opportunity["title"],
                opportunity["organization"],
                opportunity["category"],
                opportunity["location"],
            )
            grid.addWidget(card, index // columns, index % columns)
        layout.addLayout(grid)
        return section

    def _build_step_card(self, number: str, title_text: str, body_text: str) -> Card:
        card = Card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(10)

        badge = QLabel(number)
        badge.setObjectName("SidebarMark")
        badge.setFixedSize(32, 32)
        badge.setAttribute(Qt.WA_StyledBackground, True)
        badge.setAlignment(Qt.AlignCenter)
        layout.addWidget(badge)

        title = QLabel(title_text)
        title.setObjectName("CardTitle")
        title.setWordWrap(True)
        layout.addWidget(title)

        body = QLabel(body_text)
        body.setObjectName("CardBody")
        body.setWordWrap(True)
        layout.addWidget(body)

        return card

    # ---------- scroll helpers ----------

    def _scroll_to_top(self) -> None:
        self._scroll_area.verticalScrollBar().setValue(0)

    def _scroll_to_how_it_works(self) -> None:
        self._scroll_area.ensureWidgetVisible(self._how_it_works_section)

    def _scroll_to_opportunities(self) -> None:
        self._scroll_area.ensureWidgetVisible(self._opportunities_section)
