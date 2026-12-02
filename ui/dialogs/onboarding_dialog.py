"""A short, role-specific first-time walkthrough. Shown once per role
automatically (MainWindow checks PreferencesService.has_seen_onboarding),
and replayable anytime from the Help Center page."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout

from ui.components import PillButton

_VOLUNTEER_STEPS = [
    (
        "Welcome to ServeSync",
        "Discover volunteer opportunities, apply in a click, and build a verified record of your community impact.",
    ),
    (
        "Explore & Apply",
        "Use Explore Opportunities to browse what's published, or press Ctrl+K anywhere to search instantly.",
    ),
    (
        "Track Your Impact",
        "My Schedule, Volunteer Hours, Impact Passport, and Mission Milestones fill in automatically as "
        "organizations verify your service - nothing to fill out by hand.",
    ),
]

_ORG_STEPS = [
    (
        "Welcome to ServeSync",
        "Publish volunteer opportunities, review applicants, and track your organization's impact - all in one place.",
    ),
    (
        "Create & Manage",
        "Use Opportunities to publish a new listing, then Applications to approve, waitlist, or reject who applies.",
    ),
    (
        "See the Big Picture",
        "Community Pulse flags understaffed events, Volunteer Insights and Analytics show your real participation "
        "trends, and Reports export everything to CSV or a text summary.",
    ),
]


class OnboardingDialog(QDialog):
    def __init__(self, role: str, parent=None):
        super().__init__(parent)
        self._steps = _VOLUNTEER_STEPS if role == "volunteer" else _ORG_STEPS
        self._index = 0

        self.setWindowTitle("Welcome to ServeSync")
        self.setMinimumSize(420, 260)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(12)

        self._step_label = QLabel()
        self._step_label.setObjectName("CardMeta")
        layout.addWidget(self._step_label)

        self._title_label = QLabel()
        self._title_label.setObjectName("FormHeading")
        layout.addWidget(self._title_label)

        self._body_label = QLabel()
        self._body_label.setObjectName("CardBody")
        self._body_label.setWordWrap(True)
        layout.addWidget(self._body_label)

        layout.addStretch()

        nav_row = QHBoxLayout()
        self._back_btn = PillButton("Back", variant="ghost")
        self._back_btn.clicked.connect(lambda: self._move(-1))
        nav_row.addWidget(self._back_btn)

        skip_btn = PillButton("Skip", variant="ghost")
        skip_btn.clicked.connect(self.accept)
        nav_row.addWidget(skip_btn)
        nav_row.addStretch()

        self._next_btn = PillButton("Next", variant="primary")
        self._next_btn.setDefault(True)
        self._next_btn.clicked.connect(lambda: self._move(1))
        nav_row.addWidget(self._next_btn)
        layout.addLayout(nav_row)

        self._render()

    def _move(self, delta: int) -> None:
        new_index = self._index + delta
        if new_index >= len(self._steps):
            self.accept()
            return
        self._index = max(0, new_index)
        self._render()

    def _render(self) -> None:
        title, body = self._steps[self._index]
        self._step_label.setText(f"Step {self._index + 1} of {len(self._steps)}")
        self._title_label.setText(title)
        self._body_label.setText(body)
        self._back_btn.setEnabled(self._index > 0)
        self._next_btn.setText("Finish" if self._index == len(self._steps) - 1 else "Next")
