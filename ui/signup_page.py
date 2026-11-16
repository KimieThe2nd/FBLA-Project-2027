"""Signup page. Account type is chosen here (and stored on the account) -
this is the only place a user's role is ever set."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from data.auth import signup
from ui.components import Card, PillButton


class SignupPage(QWidget):
    signup_succeeded = Signal(dict)
    go_login = Signal()
    go_home = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("AuthPage")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._selected_type = "volunteer"

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignCenter)

        card = Card()
        card.setFixedWidth(420)
        form = QVBoxLayout(card)
        form.setContentsMargins(40, 40, 40, 40)
        form.setSpacing(16)

        heading = QLabel("Create Your Account")
        heading.setObjectName("FormHeading")
        heading.setAlignment(Qt.AlignCenter)
        form.addWidget(heading)

        form.addLayout(self._build_type_toggle())

        self.name_label = QLabel("Name")
        self.name_label.setObjectName("FieldLabel")
        form.addWidget(self.name_label)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Your full name")
        form.addWidget(self.name_input)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Email")
        form.addWidget(self.email_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        form.addWidget(self.password_input)

        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("Confirm Password")
        self.confirm_input.setEchoMode(QLineEdit.Password)
        form.addWidget(self.confirm_input)

        signup_btn = PillButton("Sign Up", variant="primary")
        signup_btn.clicked.connect(self._handle_signup)
        form.addWidget(signup_btn)

        login_link = PillButton("Already have an account? Log in", variant="link")
        login_link.clicked.connect(self.go_login.emit)
        form.addWidget(login_link)

        home_link = PillButton("Back to Home", variant="link")
        home_link.clicked.connect(self.go_home.emit)
        form.addWidget(home_link)

        outer.addWidget(card)
        self._set_type("volunteer")

    def _build_type_toggle(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self.volunteer_btn = PillButton("Volunteer", variant="toggle")
        self.volunteer_btn.setCheckable(True)
        self.volunteer_btn.clicked.connect(lambda: self._set_type("volunteer"))

        self.org_btn = PillButton("Organization Admin", variant="toggle")
        self.org_btn.setCheckable(True)
        self.org_btn.clicked.connect(lambda: self._set_type("org_admin"))

        row.addWidget(self.volunteer_btn)
        row.addWidget(self.org_btn)
        return row

    def set_account_type(self, account_type: str) -> None:
        """Called by MainWindow when arriving from a homepage CTA button."""
        self._set_type(account_type)

    def _set_type(self, account_type: str) -> None:
        self._selected_type = account_type
        self.volunteer_btn.setChecked(account_type == "volunteer")
        self.org_btn.setChecked(account_type == "org_admin")
        if account_type == "org_admin":
            self.name_label.setText("Organization Name")
            self.name_input.setPlaceholderText("Your organization's name")
        else:
            self.name_label.setText("Name")
            self.name_input.setPlaceholderText("Your full name")

    def _handle_signup(self) -> None:
        success, message = signup(
            self.name_input.text(),
            self.email_input.text(),
            self.password_input.text(),
            self.confirm_input.text(),
            self._selected_type,
        )
        if not success:
            QMessageBox.warning(self, "Signup Failed", message)
            return

        QMessageBox.information(self, "Welcome", message)
        user = {
            "name": self.name_input.text().strip(),
            "email": self.email_input.text().strip().lower(),
            "account_type": self._selected_type,
        }
        self.reset_form()
        self.signup_succeeded.emit(user)

    def reset_form(self) -> None:
        self.name_input.clear()
        self.email_input.clear()
        self.password_input.clear()
        self.confirm_input.clear()
