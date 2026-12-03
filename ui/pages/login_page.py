"""Login page. The account-type selector is shown for context only - once
authenticated, the role stored on the account (not the selector) determines
which experience is shown."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMessageBox, QScrollArea, QVBoxLayout, QWidget

from core.enums import AccountType
from models.user import User
from services.auth_service import AuthService
from ui.components import LabeledInput, LivingImpactVisual, PasswordField, PillButton, RoleSelector


class LoginPage(QWidget):
    login_succeeded = Signal(object)  # User
    go_signup = Signal()
    go_home = Signal()

    def __init__(self, auth_service: AuthService | None = None, parent=None):
        super().__init__(parent)
        self._auth = auth_service or AuthService()
        self.setObjectName("AuthPage")
        self.setAttribute(Qt.WA_StyledBackground, True)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._build_brand_panel(), stretch=2)
        outer.addWidget(self._build_form_panel(), stretch=3)

    def _build_brand_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("AuthBrandPanel")
        panel.setAttribute(Qt.WA_StyledBackground, True)
        panel.setMinimumWidth(320)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(48, 56, 48, 56)
        layout.setSpacing(16)
        layout.addStretch()

        heading = QLabel("Welcome back to ServeSync")
        heading.setObjectName("AuthBrandHeading")
        heading.setWordWrap(True)
        layout.addWidget(heading)

        body = QLabel("Pick up right where you left off - your opportunities, applications, and impact are all here.")
        body.setObjectName("AuthBrandBody")
        body.setWordWrap(True)
        layout.addWidget(body)

        layout.addSpacing(16)
        visual = LivingImpactVisual(node_count=10)
        visual.setFixedSize(220, 220)
        layout.addWidget(visual)
        layout.addStretch()

        return panel

    def _build_form_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("AuthFormPanel")
        panel.setAttribute(Qt.WA_StyledBackground, True)

        outer = QVBoxLayout(panel)
        outer.setAlignment(Qt.AlignCenter)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setFixedWidth(440)
        outer.addWidget(scroll)

        form_host = QWidget()
        scroll.setWidget(form_host)
        form_host.setAutoFillBackground(False)
        form = QVBoxLayout(form_host)
        form.setContentsMargins(40, 56, 40, 56)
        form.setSpacing(16)

        heading = QLabel("Log In")
        heading.setObjectName("FormHeading")
        form.addWidget(heading)

        subheading = QLabel("Choose your account type and enter your credentials.")
        subheading.setObjectName("FormSubheading")
        subheading.setWordWrap(True)
        form.addWidget(subheading)

        form.addSpacing(4)
        self.role_selector = RoleSelector()
        form.addWidget(self.role_selector)
        form.addSpacing(4)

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

        return panel

    def _handle_login(self) -> None:
        success, message, user = self._auth.login(self.email_input.text(), self.password_input.text())
        if not success:
            QMessageBox.warning(self, "Login Failed", message)
            return

        if user.account_type != self.role_selector.selected_type():
            # Permissions always come from the stored role, not the selector -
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
