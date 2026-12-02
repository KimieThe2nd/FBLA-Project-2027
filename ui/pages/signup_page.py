"""Signup page. Account type is chosen here (and stored on the account) -
this is the only place a user's role is ever set. Volunteers register with
first/last name; organizations register with an organization name and a
contact person's name."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

from core.enums import AccountType
from models.user import User
from services.auth_service import AuthService
from ui.components import Card, LabeledInput, PasswordField, PillButton


class SignupPage(QWidget):
    signup_succeeded = Signal(object)  # User
    go_login = Signal()
    go_home = Signal()

    def __init__(self, auth_service: AuthService | None = None, parent=None):
        super().__init__(parent)
        self._auth = auth_service or AuthService()
        self.setObjectName("AuthPage")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._selected_type = AccountType.VOLUNTEER

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignCenter)

        card = Card()
        card.setFixedWidth(460)
        form = QVBoxLayout(card)
        form.setContentsMargins(40, 40, 40, 40)
        form.setSpacing(16)

        heading = QLabel("Create Your Account")
        heading.setObjectName("FormHeading")
        heading.setAlignment(Qt.AlignCenter)
        form.addWidget(heading)

        form.addLayout(self._build_type_toggle())

        # Volunteer fields
        self.first_name_input = LabeledInput("First Name", "Jordan")
        form.addWidget(self.first_name_input)
        self.last_name_input = LabeledInput("Last Name", "Lee")
        form.addWidget(self.last_name_input)

        # Organization fields
        self.org_name_input = LabeledInput("Organization Name", "Community Food Network")
        form.addWidget(self.org_name_input)
        self.contact_name_input = LabeledInput("Contact Person's Name", "Jordan Lee")
        form.addWidget(self.contact_name_input)

        self.email_input = LabeledInput("Email", "you@example.com")
        form.addWidget(self.email_input)

        self.password_input = PasswordField("Password")
        form.addWidget(self.password_input)

        self.confirm_input = PasswordField("Confirm Password", "Confirm Password")
        form.addWidget(self.confirm_input)

        signup_btn = PillButton("Sign Up", variant="primary")
        signup_btn.setDefault(True)
        signup_btn.clicked.connect(self._handle_signup)
        form.addWidget(signup_btn)

        self.confirm_input.field.returnPressed.connect(self._handle_signup)

        login_link = PillButton("Already have an account? Log in", variant="link")
        login_link.clicked.connect(self.go_login.emit)
        form.addWidget(login_link)

        home_link = PillButton("Back to Home", variant="link")
        home_link.clicked.connect(self.go_home.emit)
        form.addWidget(home_link)

        outer.addWidget(card)
        self._set_type(AccountType.VOLUNTEER)

    def _build_type_toggle(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self.volunteer_btn = PillButton("Volunteer", variant="toggle")
        self.volunteer_btn.setCheckable(True)
        self.volunteer_btn.clicked.connect(lambda: self._set_type(AccountType.VOLUNTEER))

        self.org_btn = PillButton("Organization Admin", variant="toggle")
        self.org_btn.setCheckable(True)
        self.org_btn.clicked.connect(lambda: self._set_type(AccountType.ORG_ADMIN))

        row.addWidget(self.volunteer_btn)
        row.addWidget(self.org_btn)
        return row

    def set_account_type(self, account_type: str) -> None:
        """Called by MainWindow when arriving from a homepage CTA button."""
        self._set_type(AccountType(account_type))

    def _set_type(self, account_type: AccountType) -> None:
        self._selected_type = account_type
        self.volunteer_btn.setChecked(account_type == AccountType.VOLUNTEER)
        self.org_btn.setChecked(account_type == AccountType.ORG_ADMIN)

        is_volunteer = account_type == AccountType.VOLUNTEER
        self.first_name_input.setVisible(is_volunteer)
        self.last_name_input.setVisible(is_volunteer)
        self.org_name_input.setVisible(not is_volunteer)
        self.contact_name_input.setVisible(not is_volunteer)

    def _handle_signup(self) -> None:
        if self._selected_type == AccountType.VOLUNTEER:
            success, message, user = self._auth.signup_volunteer(
                self.first_name_input.text(),
                self.last_name_input.text(),
                self.email_input.text(),
                self.password_input.text(),
                self.confirm_input.text(),
            )
        else:
            success, message, user = self._auth.signup_organization(
                self.org_name_input.text(),
                self.contact_name_input.text(),
                self.email_input.text(),
                self.password_input.text(),
                self.confirm_input.text(),
            )

        if not success:
            QMessageBox.warning(self, "Signup Failed", message)
            return

        QMessageBox.information(self, "Welcome", message)
        self.reset_form()
        self.signup_succeeded.emit(user)

    def reset_form(self) -> None:
        self.first_name_input.clear()
        self.last_name_input.clear()
        self.org_name_input.clear()
        self.contact_name_input.clear()
        self.email_input.clear()
        self.password_input.clear()
        self.confirm_input.clear()
