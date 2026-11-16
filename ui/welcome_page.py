"""Post-login landing spot. Shows a role-specific greeting - the real
dashboards for each role are built in later phases."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ui.components import Card, PillButton

ROLE_LABELS = {
    "volunteer": "Volunteer",
    "org_admin": "Organization Admin",
}

ROLE_MESSAGES = {
    "volunteer": "Soon you'll be able to browse opportunities and track your service hours here.",
    "org_admin": "Soon you'll be able to post opportunities and manage your volunteers here.",
}


class WelcomePage(QWidget):
    log_out = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("AuthPage")
        self.setAttribute(Qt.WA_StyledBackground, True)

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignCenter)

        card = Card()
        card.setFixedWidth(420)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(16)

        self.greeting_label = QLabel()
        self.greeting_label.setObjectName("FormHeading")
        self.greeting_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.greeting_label)

        self.role_label = QLabel()
        self.role_label.setObjectName("RoleBadge")
        self.role_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.role_label)

        self.message_label = QLabel()
        self.message_label.setObjectName("CardBody")
        self.message_label.setAlignment(Qt.AlignCenter)
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)

        logout_btn = PillButton("Log Out", variant="secondary")
        logout_btn.clicked.connect(self.log_out.emit)
        layout.addWidget(logout_btn)

        outer.addWidget(card)

    def set_user(self, user: dict) -> None:
        self.greeting_label.setText(f"Welcome, {user.get('name', 'there')}!")
        account_type = user.get("account_type", "volunteer")
        self.role_label.setText(ROLE_LABELS.get(account_type, account_type))
        self.message_label.setText(ROLE_MESSAGES.get(account_type, ""))
