"""Top-level window: hosts every page in a QStackedWidget so navigation
never opens a new window, and wires up the signals each page emits."""

import os

from PySide6.QtWidgets import QMainWindow, QStackedWidget

from ui.homepage import HomePage
from ui.login_page import LoginPage
from ui.signup_page import SignupPage
from ui.welcome_page import WelcomePage

STYLE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "styles", "style.qss")


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ServeSync")
        self.resize(1100, 720)
        self.current_user: dict | None = None

        self._load_styles()

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.home_page = HomePage()
        self.login_page = LoginPage()
        self.signup_page = SignupPage()
        self.welcome_page = WelcomePage()

        for page in (self.home_page, self.login_page, self.signup_page, self.welcome_page):
            self.stack.addWidget(page)

        self._connect_signals()
        self.stack.setCurrentWidget(self.home_page)

    def _connect_signals(self) -> None:
        self.home_page.go_login.connect(self._show_login)
        self.home_page.go_signup.connect(self._show_signup)
        self.home_page.go_signup_as.connect(self._show_signup_as)

        self.login_page.go_signup.connect(self._show_signup)
        self.login_page.go_home.connect(self._show_home)
        self.login_page.login_succeeded.connect(self._handle_authenticated)

        self.signup_page.go_login.connect(self._show_login)
        self.signup_page.go_home.connect(self._show_home)
        self.signup_page.signup_succeeded.connect(self._handle_authenticated)

        self.welcome_page.log_out.connect(self._handle_logout)

    def _show_home(self) -> None:
        self.stack.setCurrentWidget(self.home_page)

    def _show_login(self) -> None:
        self.login_page.reset_form()
        self.stack.setCurrentWidget(self.login_page)

    def _show_signup(self) -> None:
        self.stack.setCurrentWidget(self.signup_page)

    def _show_signup_as(self, account_type: str) -> None:
        self.signup_page.set_account_type(account_type)
        self.stack.setCurrentWidget(self.signup_page)

    def _handle_authenticated(self, user: dict) -> None:
        self.current_user = user
        self.welcome_page.set_user(user)
        self.stack.setCurrentWidget(self.welcome_page)

    def _handle_logout(self) -> None:
        self.current_user = None
        self._show_home()

    def _load_styles(self) -> None:
        if os.path.exists(STYLE_PATH):
            try:
                with open(STYLE_PATH, "r", encoding="utf-8") as fh:
                    self.setStyleSheet(fh.read())
            except OSError:
                self.setStyleSheet("")
        else:
            self.setStyleSheet("")
