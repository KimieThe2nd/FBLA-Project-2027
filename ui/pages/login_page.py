"""Login page. The account-type toggle is shown for context only - once
authenticated, the role stored on the account (not the toggle) determines
which experience is shown."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

from core.enums import AccountType
from models.user import User
from services.auth_service import AuthService
from ui.components import Card, LabeledInput, PasswordField, PillButton


class LoginPage(QWidget):
    login_succeeded = Signal(object)  # User
    go_signup = Signal()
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
        card.setFixedWidth(440)
        form = QVBoxLayout(card)
        form.setContentsMargins(40, 40, 40, 40)
        form.setSpacing(16)

        heading = QLabel("Welcome Back")
        heading.setObjectName("FormHeading")
        heading.setAlignment(Qt.AlignCenter)
        form.addWidget(heading)

        form.addLayout(self._build_type_toggle())

        self.email_input = LabeledInput("Email", "you@example.com")
        form.addWidget(self.email_input)

        self.password_input = PasswordField("Password")
        form.addWidget(self.password_input)

        login_btn = PillButton("Log In", variant="primary")
        login_btn.setDefault(True)
        login_btn.clicked.connect(self._handle_login)
        form.addWidget(login_btn)

        self.email_input.field.returnPressed.connect(self._handle_login)
        self.password_input.field.returnPressed.connect(self._handle_login)

        signup_link = PillButton("Don't have an account? Sign up", variant="link")
        signup_link.clicked.connect(self.go_signup.emit)
        form.addWidget(signup_link)

        home_link = PillButton("Back to Home", variant="link")
        home_link.clicked.connect(self.go_home.emit)
        form.addWidget(home_link)

        outer.addWidget(card)

    def _build_type_toggle(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self.volunteer_btn = PillButton("Volunteer", variant="toggle")
        self.volunteer_btn.setCheckable(True)
        self.volunteer_btn.setChecked(True)
        self.volunteer_btn.clicked.connect(lambda: self._set_type(AccountType.VOLUNTEER))

        self.org_btn = PillButton("Organization Admin", variant="toggle")
        self.org_btn.setCheckable(True)
        self.org_btn.clicked.connect(lambda: self._set_type(AccountType.ORG_ADMIN))

        row.addWidget(self.volunteer_btn)
        row.addWidget(self.org_btn)
        return row

    def _set_type(self, account_type: AccountType) -> None:
        self._selected_type = account_type
        self.volunteer_btn.setChecked(account_type == AccountType.VOLUNTEER)
        self.org_btn.setChecked(account_type == AccountType.ORG_ADMIN)

    def _handle_login(self) -> None:
        success, message, user = self._auth.login(self.email_input.text(), self.password_input.text())
        if not success:
            QMessageBox.warning(self, "Login Failed", message)
            return

        if user.account_type != self._selected_type:
            # Permissions always come from the stored role, not the toggle -
            # just let the user know we're logging them in under their real role.
            role_label = "an Organization Admin" if user.account_type == AccountType.ORG_ADMIN else "a Volunteer"
            QMessageBox.information(
                self, "Logged In", f"This account is registered as {role_label}. Signing you in with that role."
            )

        self.reset_form()
        self.login_succeeded.emit(user)

    def reset_form(self) -> None:
        self.email_input.clear()
        self.password_input.clear()
