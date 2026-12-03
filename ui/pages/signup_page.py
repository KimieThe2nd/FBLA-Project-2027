"""Signup page. Account type is chosen here (and stored on the account) -
this is the only place a user's role is ever set. Volunteers register with
first/last name; organizations register with an organization name and a
contact person's name."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMessageBox, QScrollArea, QVBoxLayout, QWidget

from core.enums import AccountType
from models.user import User
from services.auth_service import AuthService
from ui.components import LabeledInput, LivingImpactVisual, PasswordField, PillButton, RoleSelector, show_toast


class SignupPage(QWidget):
    signup_succeeded = Signal(object)  # User
    go_login = Signal()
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

        heading = QLabel("Join the ServeSync community")
        heading.setObjectName("AuthBrandHeading")
        heading.setWordWrap(True)
        layout.addWidget(heading)

        body = QLabel("Whether you're giving time or giving opportunities, it starts with one account.")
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
        scroll.setFixedWidth(460)
        outer.addWidget(scroll)

        form_host = QWidget()
        scroll.setWidget(form_host)
        form_host.setAutoFillBackground(False)
        form = QVBoxLayout(form_host)
        form.setContentsMargins(40, 48, 40, 48)
        form.setSpacing(16)

        heading = QLabel("Create Your Account")
        heading.setObjectName("FormHeading")
        form.addWidget(heading)

        subheading = QLabel("Choose how you'll use ServeSync to get started.")
        subheading.setObjectName("FormSubheading")
        subheading.setWordWrap(True)
        form.addWidget(subheading)

        form.addSpacing(4)
        self.role_selector = RoleSelector()
        self.role_selector.type_selected.connect(self._set_type)
        form.addWidget(self.role_selector)
        form.addSpacing(4)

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

        self._set_type(AccountType.VOLUNTEER)
        return panel

    def set_account_type(self, account_type: str) -> None:
        """Called by MainWindow when arriving from a homepage CTA button."""
        self.role_selector.set_selected(AccountType(account_type))

    def _set_type(self, account_type: AccountType) -> None:
        is_volunteer = account_type == AccountType.VOLUNTEER
        self.first_name_input.setVisible(is_volunteer)
        self.last_name_input.setVisible(is_volunteer)
        self.org_name_input.setVisible(not is_volunteer)
        self.contact_name_input.setVisible(not is_volunteer)

    def _handle_signup(self) -> None:
        if self.role_selector.selected_type() == AccountType.VOLUNTEER:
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

        self.reset_form()
        self.signup_succeeded.emit(user)
        show_toast(self.window(), message)

    def reset_form(self) -> None:
        self.first_name_input.clear()
        self.last_name_input.clear()
        self.org_name_input.clear()
        self.contact_name_input.clear()
        self.email_input.clear()
        self.password_input.clear()
        self.confirm_input.clear()
