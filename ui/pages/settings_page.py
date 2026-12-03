"""Account and app preferences shared by both dashboards: appearance
(theme, motion), toast notifications, and password changes. None of this
content is role-specific, so one page class serves both account types.

Theme and reduced-motion actually live at the application level (shared
QApplication stylesheet, both dashboards' sidebar icons), so toggling
them here only requests the change via a signal - MainWindow owns the
real toggle logic, exactly as it already does for the sidebar's own
theme/motion buttons. This page just reflects PreferencesService's
stored value and re-syncs after every toggle."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from core.enums import Theme
from models.user import User
from services.auth_service import AuthService
from services.preferences_service import PreferencesService
from ui.components import PasswordField, PillButton, show_toast
from ui.components.toast import set_toasts_enabled


class SettingsPage(QWidget):
    theme_toggle_requested = Signal()
    motion_toggle_requested = Signal()

    def __init__(
        self,
        auth_service: AuthService | None = None,
        preferences_service: PreferencesService | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self._auth = auth_service or AuthService()
        self._preferences = preferences_service or PreferencesService()
        self._user: User | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 36, 40, 36)
        outer.setSpacing(16)

        title = QLabel("Settings")
        title.setObjectName("DashboardPageTitle")
        outer.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        content = QVBoxLayout(container)
        content.setSpacing(20)
        content.setAlignment(Qt.AlignTop)

        content.addWidget(self._build_appearance_section())
        content.addWidget(self._build_notifications_section())
        content.addWidget(self._build_security_section())

        self.refresh()

    # ---------- sections ----------

    def _build_appearance_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        card.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        heading = QLabel("Appearance")
        heading.setObjectName("SectionHeading")
        layout.addWidget(heading)

        self._theme_toggle = self._build_toggle_row(
            layout,
            "Dark Mode",
            "Switch between light and dark across the whole app.",
            self._handle_theme_toggle,
        )
        self._motion_toggle = self._build_toggle_row(
            layout,
            "Reduced Motion",
            "Turn off hover and page-transition animations.",
            self._handle_motion_toggle,
        )
        return card

    def _build_notifications_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        card.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        heading = QLabel("Notifications")
        heading.setObjectName("SectionHeading")
        layout.addWidget(heading)

        self._toast_toggle = self._build_toggle_row(
            layout,
            "Toast Notifications",
            "Show a brief confirmation after actions like applying or saving.",
            self._handle_toast_toggle,
        )
        return card

    def _build_security_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        card.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        heading = QLabel("Account & Security")
        heading.setObjectName("SectionHeading")
        layout.addWidget(heading)

        self._email_label = QLabel()
        self._email_label.setObjectName("CardBody")
        layout.addWidget(self._email_label)

        self._current_password = PasswordField("Current Password")
        layout.addWidget(self._current_password)
        self._new_password = PasswordField("New Password")
        layout.addWidget(self._new_password)
        self._confirm_password = PasswordField("Confirm New Password")
        layout.addWidget(self._confirm_password)

        self._password_error = QLabel()
        self._password_error.setObjectName("ErrorText")
        self._password_error.setWordWrap(True)
        self._password_error.hide()
        layout.addWidget(self._password_error)

        save_btn = PillButton("Change Password", variant="primary")
        save_btn.clicked.connect(self._handle_change_password)
        layout.addWidget(save_btn, 0, Qt.AlignLeft)

        return card

    def _build_toggle_row(self, parent_layout: QVBoxLayout, label: str, description: str, on_click) -> PillButton:
        row = QHBoxLayout()
        row.setSpacing(16)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        label_widget = QLabel(label)
        label_widget.setObjectName("CardTitle")
        text_col.addWidget(label_widget)
        desc_widget = QLabel(description)
        desc_widget.setObjectName("CardMeta")
        desc_widget.setWordWrap(True)
        text_col.addWidget(desc_widget)
        row.addLayout(text_col, 1)

        toggle_btn = PillButton("Off", variant="toggle")
        toggle_btn.setCheckable(True)
        toggle_btn.setFixedWidth(64)
        toggle_btn.clicked.connect(on_click)
        row.addWidget(toggle_btn, 0, Qt.AlignVCenter)

        parent_layout.addLayout(row)
        return toggle_btn

    # ---------- handlers ----------

    def _handle_theme_toggle(self) -> None:
        self.theme_toggle_requested.emit()
        self.refresh()

    def _handle_motion_toggle(self) -> None:
        self.motion_toggle_requested.emit()
        self.refresh()

    def _handle_toast_toggle(self) -> None:
        enabled = not self._preferences.get_show_toasts()
        self._preferences.set_show_toasts(enabled)
        set_toasts_enabled(enabled)
        self.refresh()
        if enabled:
            show_toast(self.window(), "Toast notifications are back on.")

    def _handle_change_password(self) -> None:
        if self._user is None:
            return
        ok, message = self._auth.change_password(
            self._user,
            self._current_password.text(),
            self._new_password.text(),
            self._confirm_password.text(),
        )
        if not ok:
            self._password_error.setText(message)
            self._password_error.show()
            return

        self._password_error.hide()
        self._current_password.clear()
        self._new_password.clear()
        self._confirm_password.clear()
        show_toast(self.window(), "Password changed.")

    # ---------- public API ----------

    def set_user(self, user: User) -> None:
        self._user = user
        self._email_label.setText(f"Signed in as {user.email}")
        self._current_password.clear()
        self._new_password.clear()
        self._confirm_password.clear()
        self._password_error.hide()

    def refresh(self) -> None:
        self._set_toggle_state(self._theme_toggle, self._preferences.get_theme() == Theme.DARK)
        self._set_toggle_state(self._motion_toggle, self._preferences.get_reduced_motion())
        self._set_toggle_state(self._toast_toggle, self._preferences.get_show_toasts())

    @staticmethod
    def _set_toggle_state(button: PillButton, is_on: bool) -> None:
        button.setChecked(is_on)
        button.setText("On" if is_on else "Off")
