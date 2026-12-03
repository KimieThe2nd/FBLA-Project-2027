"""Top-level window: hosts every page in a QStackedWidget so navigation
never opens a new window, applies the active theme, and wires up the
signals each page emits.

All repositories and services are constructed once here and shared across
pages, so every page reads and writes the same JSON-backed store."""

from PySide6.QtWidgets import QMainWindow, QStackedWidget

from core.enums import AccountType, Theme
from models.user import User
from repositories.application_repository import ApplicationRepository
from repositories.attendance_repository import AttendanceRepository
from repositories.notification_repository import NotificationRepository
from repositories.opportunity_repository import OpportunityRepository
from repositories.user_repository import UserRepository
from services.achievement_service import AchievementService
from services.analytics_service import AnalyticsService
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from services.community_pulse_service import CommunityPulseService
from services.help_center_service import HelpCenterService
from services.impact_match_service import ImpactMatchService
from services.impact_passport_service import ImpactPassportService
from services.notification_service import NotificationService
from services.opportunity_service import OpportunityService
from services.preferences_service import PreferencesService
from services.profile_service import ProfileService
from services.report_service import ReportService
from services.volunteer_insights_service import VolunteerInsightsService
from styles.theme import build_stylesheet
from ui.components.motion import fade_in, set_motion_enabled
from ui.components.toast import set_toasts_enabled
from ui.dialogs.onboarding_dialog import OnboardingDialog
from ui.pages.homepage import HomePage
from ui.pages.login_page import LoginPage
from ui.pages.org_dashboard import OrganizationDashboard
from ui.pages.profile_page import ProfilePage
from ui.pages.signup_page import SignupPage
from ui.pages.volunteer_dashboard import VolunteerDashboard


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ServeSync")
        self.resize(1200, 800)
        self.setMinimumSize(900, 600)
        self.current_user: User | None = None

        # Shared data layer
        self._user_repo = UserRepository()
        self._opportunity_repo = OpportunityRepository()
        self._application_repo = ApplicationRepository()
        self._attendance_repo = AttendanceRepository()

        self._auth = AuthService(repository=self._user_repo)
        self._profiles = ProfileService(repository=self._user_repo)
        self._opportunities = OpportunityService(repository=self._opportunity_repo)
        self._applications = ApplicationService(
            application_repository=self._application_repo, opportunity_repository=self._opportunity_repo
        )
        self._attendance = AttendanceService(
            attendance_repository=self._attendance_repo,
            application_repository=self._application_repo,
            opportunity_repository=self._opportunity_repo,
        )
        self._impact_match = ImpactMatchService(opportunity_service=self._opportunities)
        self._achievements = AchievementService(
            attendance_repository=self._attendance_repo, opportunity_repository=self._opportunity_repo
        )
        self._passports = ImpactPassportService(
            attendance_service=self._attendance,
            opportunity_service=self._opportunities,
            user_repository=self._user_repo,
            achievement_service=self._achievements,
        )
        self._help_center = HelpCenterService()
        self._community_pulse = CommunityPulseService(
            opportunity_service=self._opportunities, application_service=self._applications
        )
        self._volunteer_insights = VolunteerInsightsService(
            opportunity_service=self._opportunities, application_service=self._applications, attendance_service=self._attendance
        )
        self._analytics = AnalyticsService(
            opportunity_service=self._opportunities, application_service=self._applications, attendance_service=self._attendance
        )
        self._reports = ReportService(
            analytics_service=self._analytics,
            opportunity_service=self._opportunities,
            application_service=self._applications,
            attendance_service=self._attendance,
            user_repository=self._user_repo,
        )
        self._notification_repo = NotificationRepository()
        self._notifications = NotificationService(repository=self._notification_repo)

        self._preferences = PreferencesService()
        self._theme = self._preferences.get_theme()
        # Reduced-motion/toasts are read here once and pushed into module-level
        # switches (ui.components.motion / toast) rather than threaded through
        # every widget's constructor - there's only one QApplication, so a
        # single process-wide flag each is simpler than plumbing a setting
        # through every custom-painted widget and dialog that checks it.
        set_motion_enabled(not self._preferences.get_reduced_motion())
        set_toasts_enabled(self._preferences.get_show_toasts())
        self.apply_theme(self._theme)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.home_page = HomePage()
        self.login_page = LoginPage(auth_service=self._auth)
        self.signup_page = SignupPage(auth_service=self._auth)
        self.profile_page = ProfilePage(profile_service=self._profiles)
        self.volunteer_dashboard = VolunteerDashboard(
            opportunity_service=self._opportunities,
            application_service=self._applications,
            attendance_service=self._attendance,
            impact_match_service=self._impact_match,
            achievement_service=self._achievements,
            impact_passport_service=self._passports,
            help_center_service=self._help_center,
            report_service=self._reports,
            notification_service=self._notifications,
            auth_service=self._auth,
            preferences_service=self._preferences,
            user_repository=self._user_repo,
        )
        self.organization_dashboard = OrganizationDashboard(
            opportunity_service=self._opportunities,
            application_service=self._applications,
            attendance_service=self._attendance,
            community_pulse_service=self._community_pulse,
            volunteer_insights_service=self._volunteer_insights,
            analytics_service=self._analytics,
            report_service=self._reports,
            help_center_service=self._help_center,
            notification_service=self._notifications,
            auth_service=self._auth,
            preferences_service=self._preferences,
            user_repository=self._user_repo,
        )

        for page in (
            self.home_page,
            self.login_page,
            self.signup_page,
            self.profile_page,
            self.volunteer_dashboard,
            self.organization_dashboard,
        ):
            self.stack.addWidget(page)

        self._connect_signals()
        self._update_shell_toggle_icons()
        self.stack.setCurrentWidget(self.home_page)

    def _toggle_theme(self) -> None:
        self._theme = Theme.DARK if self._theme == Theme.LIGHT else Theme.LIGHT
        self._preferences.set_theme(self._theme)
        self.apply_theme(self._theme)
        self._update_shell_toggle_icons()

    def _toggle_motion(self) -> None:
        reduced = not self._preferences.get_reduced_motion()
        self._preferences.set_reduced_motion(reduced)
        set_motion_enabled(not reduced)
        self._update_shell_toggle_icons()

    def _update_shell_toggle_icons(self) -> None:
        # Both dashboards are updated even though only one is ever visible at
        # a time: they're long-lived QStackedWidget pages built once at
        # startup, so whichever one the user switches to next must already
        # reflect the current theme/motion state rather than going stale.
        theme_icon = "sun" if self._theme == Theme.LIGHT else "moon"
        theme_tooltip = "Switch to dark mode" if self._theme == Theme.LIGHT else "Switch to light mode"
        reduced = self._preferences.get_reduced_motion()
        for dashboard in (self.volunteer_dashboard, self.organization_dashboard):
            dashboard.sidebar.set_theme_icon(theme_icon, theme_tooltip)
            dashboard.sidebar.set_motion_icon_state(reduced)
            dashboard.settings_page.refresh()

    def apply_theme(self, theme: Theme) -> None:
        self.setStyleSheet(build_stylesheet(theme))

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

        self.profile_page.go_back.connect(self._show_current_dashboard)
        self.profile_page.saved.connect(self._handle_profile_saved)

        self.volunteer_dashboard.go_profile.connect(self._show_profile)
        self.volunteer_dashboard.log_out.connect(self._handle_logout)
        self.volunteer_dashboard.show_onboarding.connect(lambda: self._show_onboarding(AccountType.VOLUNTEER))
        # Theme/motion can be toggled from two places - the sidebar's icon
        # buttons and the Settings page - so both wire to the same methods
        # here rather than duplicating the toggle logic in SettingsPage.
        self.volunteer_dashboard.sidebar.theme_btn.clicked.connect(self._toggle_theme)
        self.volunteer_dashboard.sidebar.motion_btn.clicked.connect(self._toggle_motion)
        self.volunteer_dashboard.theme_toggle_requested.connect(self._toggle_theme)
        self.volunteer_dashboard.motion_toggle_requested.connect(self._toggle_motion)
        self.organization_dashboard.go_profile.connect(self._show_profile)
        self.organization_dashboard.log_out.connect(self._handle_logout)
        self.organization_dashboard.show_onboarding.connect(lambda: self._show_onboarding(AccountType.ORG_ADMIN))
        self.organization_dashboard.sidebar.theme_btn.clicked.connect(self._toggle_theme)
        self.organization_dashboard.sidebar.motion_btn.clicked.connect(self._toggle_motion)
        self.organization_dashboard.theme_toggle_requested.connect(self._toggle_theme)
        self.organization_dashboard.motion_toggle_requested.connect(self._toggle_motion)

    def _show_home(self) -> None:
        self.stack.setCurrentWidget(self.home_page)
        fade_in(self.home_page)

    def _show_login(self) -> None:
        self.login_page.reset_form()
        self.stack.setCurrentWidget(self.login_page)
        fade_in(self.login_page)

    def _show_signup(self) -> None:
        self.stack.setCurrentWidget(self.signup_page)
        fade_in(self.signup_page)

    def _show_signup_as(self, account_type: str) -> None:
        self.signup_page.set_account_type(account_type)
        self.stack.setCurrentWidget(self.signup_page)
        fade_in(self.signup_page)

    def _dashboard_for(self, user: User):
        return self.volunteer_dashboard if user.account_type == AccountType.VOLUNTEER else self.organization_dashboard

    def _show_current_dashboard(self) -> None:
        if self.current_user is None:
            self._show_home()
            return
        dashboard = self._dashboard_for(self.current_user)
        dashboard.set_user(self.current_user)
        self.stack.setCurrentWidget(dashboard)
        fade_in(dashboard)

    def _show_profile(self) -> None:
        if self.current_user is not None:
            self.profile_page.load_user(self.current_user)
        self.stack.setCurrentWidget(self.profile_page)
        fade_in(self.profile_page)

    def _handle_authenticated(self, user: User) -> None:
        self.current_user = user
        # The dashboard is shown first so the onboarding dialog (if any)
        # appears parented on top of it, not on top of the login/signup page
        # the user is leaving.
        self._show_current_dashboard()
        if not self._preferences.has_seen_onboarding(user.account_type):
            self._show_onboarding(user.account_type)
            self._preferences.mark_onboarding_seen(user.account_type)

    def _show_onboarding(self, role: AccountType) -> None:
        # .exec() is intentional here: this is a one-time walkthrough, and
        # blocking until it's dismissed keeps a first-time user from
        # interacting with the dashboard underneath mid-tour.
        OnboardingDialog(role.value, parent=self).exec()

    def _handle_profile_saved(self, user: User) -> None:
        self.current_user = user
        self._show_current_dashboard()

    def _handle_logout(self) -> None:
        self.current_user = None
        self._show_home()
