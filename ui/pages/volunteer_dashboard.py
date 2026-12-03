"""Volunteer dashboard: sidebar navigation over Overview, Explore
Opportunities, My Applications, My Schedule, Volunteer Hours, Impact
Passport, Mission Milestones, Notifications, Help Center, and Settings -
all computed from real stored records.

Global search (Ctrl+K) searches published opportunities and jumps to
Explore Opportunities with the match filled in."""

import os
from collections import defaultdict

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.enums import ApplicationStatus, AttendanceStatus
from models.application import Application
from models.opportunity import Opportunity
from models.user import User
from repositories.user_repository import UserRepository
from services.achievement_service import AchievementService
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from services.help_center_service import HelpCenterService
from services.impact_match_service import ImpactMatchService, MatchResult
from services.impact_passport_service import ImpactPassportService
from services.notification_service import NotificationService
from services.opportunity_service import OpportunityService
from services.preferences_service import PreferencesService
from services.report_service import ReportService
from styles.theme import tokens
from ui.components import (
    CalendarView,
    CircularProgress,
    IconGlyph,
    PillButton,
    Sidebar,
    SidebarItem,
    StatCard,
    TopBar,
    apply_hover_elevation,
    fade_in,
    show_toast,
)
from ui.components.charts import build_bar_chart
from ui.dialogs.global_search_dialog import GlobalSearchDialog
from ui.pages.help_center_page import HelpCenterPage
from ui.pages.notifications_page import NotificationsPage
from ui.pages.settings_page import SettingsPage

_WITHDRAWABLE_STATUSES = (ApplicationStatus.PENDING, ApplicationStatus.APPROVED, ApplicationStatus.WAITLISTED)

_APPLICATION_SECTION_ORDER = [
    (ApplicationStatus.APPROVED, "Approved"),
    (ApplicationStatus.PENDING, "Pending"),
    (ApplicationStatus.WAITLISTED, "Waitlisted"),
    (ApplicationStatus.REJECTED, "Rejected"),
    (ApplicationStatus.WITHDRAWN, "Withdrawn"),
]

_PAGE_TITLES = {
    "overview": ("Overview", ""),
    "explore": ("Explore Opportunities", "Search and apply to published opportunities"),
    "applications": ("My Applications", "Track where each application stands"),
    "schedule": ("My Schedule", "Your confirmed and waitlisted events"),
    "hours": ("Volunteer Hours", "Verified and pending service hours"),
    "impact_passport": ("Impact Passport", "Your verified service portfolio"),
    "achievements": ("Mission Milestones", "Earned automatically from verified service"),
    "notifications": ("Notifications", ""),
    "help": ("Help Center", "Search for answers or replay the welcome walkthrough"),
    "settings": ("Settings", "Appearance, notifications, and account security"),
}


def _clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()


def _status_badge(text: str, status_value: str) -> QLabel:
    badge = QLabel(text)
    badge.setObjectName("StatusBadge")
    badge.setProperty("status", status_value)
    return badge


def _row_frame(object_name: str) -> QFrame:
    """A list-row QFrame with the standard styled background and a subtle
    hover elevation, shared by every row-builder in this file."""
    row = QFrame()
    row.setObjectName(object_name)
    row.setAttribute(Qt.WA_StyledBackground, True)
    apply_hover_elevation(row, color=tokens()["border"], max_blur=14)
    return row


class VolunteerDashboard(QWidget):
    go_profile = Signal()
    log_out = Signal()
    show_onboarding = Signal()
    theme_toggle_requested = Signal()
    motion_toggle_requested = Signal()

    def __init__(
        self,
        opportunity_service: OpportunityService | None = None,
        application_service: ApplicationService | None = None,
        attendance_service: AttendanceService | None = None,
        impact_match_service: ImpactMatchService | None = None,
        achievement_service: AchievementService | None = None,
        impact_passport_service: ImpactPassportService | None = None,
        help_center_service: HelpCenterService | None = None,
        report_service: ReportService | None = None,
        notification_service: NotificationService | None = None,
        auth_service: AuthService | None = None,
        preferences_service: PreferencesService | None = None,
        user_repository: UserRepository | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self._opportunities = opportunity_service or OpportunityService()
        self._applications = application_service or ApplicationService()
        self._attendance = attendance_service or AttendanceService()
        self._impact_match = impact_match_service or ImpactMatchService()
        self._achievements = achievement_service or AchievementService()
        self._passports = impact_passport_service or ImpactPassportService()
        self._help = help_center_service or HelpCenterService()
        self._reports = report_service or ReportService()
        self._notifications = notification_service or NotificationService()
        self._auth = auth_service or AuthService()
        self._preferences = preferences_service or PreferencesService()
        self._users = user_repository or UserRepository()
        self._user: User | None = None
        self._current_key = "overview"
        self._current_passport = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        items = [
            SidebarItem("overview", "Overview", icon="overview"),
            SidebarItem("explore", "Explore Opportunities", icon="explore"),
            SidebarItem("applications", "My Applications", icon="applications"),
            SidebarItem("schedule", "My Schedule", icon="calendar"),
            SidebarItem("hours", "Volunteer Hours", icon="hours"),
            SidebarItem("impact_passport", "Impact Passport", icon="passport"),
            SidebarItem("achievements", "Mission Milestones", icon="achievements"),
            SidebarItem("notifications", "Notifications", icon="bell"),
            SidebarItem("help", "Help Center", icon="help"),
            SidebarItem("profile", "Profile", icon="profile"),
            SidebarItem("settings", "Settings", icon="settings"),
        ]

        self.sidebar = Sidebar("Volunteer Dashboard", items, on_log_out=self.log_out.emit)
        self.sidebar.item_selected.connect(self._handle_sidebar_selection)
        layout.addWidget(self.sidebar)

        QShortcut(QKeySequence("Ctrl+K"), self, activated=self._open_global_search)

        content_wrapper = QWidget()
        content_wrapper.setObjectName("DashboardContent")
        content_wrapper.setAttribute(Qt.WA_StyledBackground, True)
        content_layout = QVBoxLayout(content_wrapper)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        layout.addWidget(content_wrapper, stretch=1)

        self.topbar = TopBar()
        self.topbar.search_requested.connect(self._open_global_search)
        self.topbar.notifications_requested.connect(lambda: self._navigate("notifications"))
        self.topbar.avatar_requested.connect(self.go_profile.emit)
        content_layout.addWidget(self.topbar)

        self.content_stack = QStackedWidget()
        content_layout.addWidget(self.content_stack)

        self._pages: dict[str, QWidget] = {}
        self._register_page("overview", self._build_overview_page())
        self._register_page("explore", self._build_explore_page())
        self._register_page("applications", self._build_applications_page())
        self._register_page("schedule", self._build_schedule_page())
        self._register_page("hours", self._build_hours_page())
        self._register_page("impact_passport", self._build_impact_passport_page())
        self._register_page("achievements", self._build_achievements_page())
        self.notifications_page = NotificationsPage(notification_service=self._notifications)
        self.notifications_page.unread_count_changed.connect(lambda count: self.sidebar.set_badge("notifications", count))
        self.notifications_page.unread_count_changed.connect(self.topbar.set_unread_count)
        self._register_page("notifications", self.notifications_page)
        help_page = HelpCenterPage("volunteer", help_service=self._help)
        help_page.replay_onboarding_requested.connect(self.show_onboarding.emit)
        self._register_page("help", help_page)
        self.settings_page = SettingsPage(auth_service=self._auth, preferences_service=self._preferences)
        self.settings_page.theme_toggle_requested.connect(self.theme_toggle_requested.emit)
        self.settings_page.motion_toggle_requested.connect(self.motion_toggle_requested.emit)
        self._register_page("settings", self.settings_page)

        self.sidebar.select("overview")
        self.content_stack.setCurrentWidget(self._pages["overview"])
        title, subtitle = _PAGE_TITLES["overview"]
        self.topbar.set_title(title, subtitle)

    def _register_page(self, key: str, widget: QWidget) -> None:
        self._pages[key] = widget
        self.content_stack.addWidget(widget)

    # ---------- navigation ----------

    def _navigate(self, key: str) -> None:
        """Programmatic navigation (quick-action buttons, the top bar's
        bell/avatar) - keeps the sidebar's checked state in sync, unlike
        calling _handle_sidebar_selection directly."""
        self.sidebar.select(key)
        self._handle_sidebar_selection(key)

    def _handle_sidebar_selection(self, key: str) -> None:
        if key == "profile":
            self.sidebar.select(self._current_key)
            self.go_profile.emit()
            return

        self._current_key = key
        self.content_stack.setCurrentWidget(self._pages[key])
        fade_in(self._pages[key])
        title, subtitle = _PAGE_TITLES.get(key, (key.title(), ""))
        self.topbar.set_title(title, subtitle)
        if key == "overview":
            self._refresh_overview()
        elif key == "explore":
            self._refresh_explore()
        elif key == "applications":
            self._refresh_applications()
        elif key == "schedule":
            self._refresh_schedule()
        elif key == "hours":
            self._refresh_hours()
        elif key == "impact_passport":
            self._refresh_impact_passport()
        elif key == "achievements":
            self._refresh_achievements()
        elif key == "notifications":
            self.notifications_page.refresh()
        elif key == "settings":
            self.settings_page.refresh()

    # ---------- public API ----------

    def set_user(self, user: User) -> None:
        self._user = user
        self._current_key = "overview"
        self.sidebar.select("overview")
        self.sidebar.set_user(user.display_name, "Volunteer")
        self.topbar.set_user(user.display_name)
        title, subtitle = _PAGE_TITLES["overview"]
        self.topbar.set_title(title, subtitle)
        self.content_stack.setCurrentWidget(self._pages["overview"])
        self.notifications_page.set_user(user)
        self.settings_page.set_user(user)
        self._refresh_overview()

    # ---------- global search ----------

    def _open_global_search(self) -> None:
        if self._user is None:
            return

        def search(query: str):
            query_lower = query.lower()
            results = []
            for opportunity in self._opportunities.list_published():
                haystack = f"{opportunity.title} {opportunity.category} {opportunity.location}".lower()
                if query_lower and query_lower not in haystack:
                    continue
                org_name = self._organization_name(opportunity.organization_user_id)
                results.append((opportunity.title, f"{org_name} - {opportunity.category} - {opportunity.event_date}", opportunity))
            return results[:20]

        dialog = GlobalSearchDialog("Search opportunities...", search, parent=self)
        if dialog.exec() and dialog.selected_payload is not None:
            opportunity = dialog.selected_payload
            self._navigate("explore")
            self._explore_search.setText(opportunity.title)

    # ---------- Overview ----------

    def _build_overview_page(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.viewport().setAutoFillBackground(False)
        outer.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(24)

        welcome_frame = QFrame()
        welcome_frame.setObjectName("Card")
        welcome_frame.setAttribute(Qt.WA_StyledBackground, True)
        welcome_row = QHBoxLayout(welcome_frame)
        welcome_row.setContentsMargins(28, 24, 28, 24)
        welcome_row.setSpacing(24)

        text_col = QVBoxLayout()
        text_col.setSpacing(12)

        self._overview_greeting = QLabel()
        self._overview_greeting.setObjectName("DashboardPageTitle")
        text_col.addWidget(self._overview_greeting)

        self._overview_subtitle = QLabel()
        self._overview_subtitle.setObjectName("CardBody")
        self._overview_subtitle.setWordWrap(True)
        text_col.addWidget(self._overview_subtitle)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(12)
        explore_btn = PillButton("Explore Opportunities", variant="primary")
        explore_btn.clicked.connect(lambda: self._navigate("explore"))
        actions_row.addWidget(explore_btn)
        profile_btn = PillButton("Edit Profile", variant="secondary")
        profile_btn.clicked.connect(self.go_profile.emit)
        actions_row.addWidget(profile_btn)
        actions_row.addStretch()
        text_col.addLayout(actions_row)

        welcome_row.addLayout(text_col, 1)

        self._overview_ring = CircularProgress(size=120, thickness=10)
        welcome_row.addWidget(self._overview_ring)

        layout.addWidget(welcome_frame)

        self._stats_row = QHBoxLayout()
        self._stats_row.setSpacing(16)
        layout.addLayout(self._stats_row)

        recent_title = QLabel("Recommended For You (ImpactMatch)")
        recent_title.setObjectName("SectionHeading")
        layout.addWidget(recent_title)

        recent_note = QLabel(
            "Ranked by category, skill, interest, availability, and location overlap with your profile. "
            "Opportunities you're ineligible for (e.g. a minimum age you don't meet) are never recommended."
        )
        recent_note.setObjectName("CardMeta")
        recent_note.setWordWrap(True)
        layout.addWidget(recent_note)

        self._recent_opportunities_layout = QVBoxLayout()
        self._recent_opportunities_layout.setSpacing(10)
        layout.addLayout(self._recent_opportunities_layout)

        activity_title = QLabel("Your Recent Applications")
        activity_title.setObjectName("SectionHeading")
        layout.addWidget(activity_title)

        self._recent_applications_layout = QVBoxLayout()
        self._recent_applications_layout.setSpacing(10)
        layout.addLayout(self._recent_applications_layout)

        layout.addStretch()
        return page

    def _refresh_overview(self) -> None:
        if self._user is None:
            return
        self._overview_greeting.setText(f"Welcome back, {self._user.display_name}")

        applications = self._applications.list_for_volunteer(self._user.user_id)
        pending = sum(1 for a in applications if a.status == ApplicationStatus.PENDING)
        approved = sum(1 for a in applications if a.status == ApplicationStatus.APPROVED)
        published = self._opportunities.list_published()

        verified_hours = self._attendance.verified_hours(self._user.user_id)

        self._overview_subtitle.setText(
            f"You've logged {verified_hours} verified hour{'s' if verified_hours != 1 else ''} of service. "
            "Here's what's happening with your volunteering."
        )
        milestone = 10
        ratio = min(verified_hours / milestone, 1.0) if verified_hours else 0.0
        self._overview_ring.set_value(ratio, f"{verified_hours}h", f"toward {milestone}h milestone")

        _clear_layout(self._stats_row)
        self._stats_row.addWidget(StatCard("Pending Applications", pending), 1)
        self._stats_row.addWidget(StatCard("Approved Applications", approved, "Opportunities you're confirmed for"), 1)
        self._stats_row.addWidget(StatCard("Opportunities Open", len(published)), 1)
        self._stats_row.addWidget(StatCard("Verified Hours", verified_hours), 1)

        _clear_layout(self._recent_opportunities_layout)
        recommendations = self._impact_match.recommended_for(self._user, limit=3)
        for match in recommendations:
            self._recent_opportunities_layout.addWidget(self._build_recommendation_row(match))
        if not recommendations:
            if not published:
                message = "No opportunities have been published yet."
            else:
                message = "No eligible matches yet - add interests, skills, or availability to your profile for personalized recommendations."
            self._recent_opportunities_layout.addWidget(self._empty_label(message))

        _clear_layout(self._recent_applications_layout)
        for application in applications[:5]:
            self._recent_applications_layout.addWidget(self._build_application_row(application, show_actions=False))
        if not applications:
            self._recent_applications_layout.addWidget(self._empty_label("You haven't applied to anything yet."))

    # ---------- Explore Opportunities ----------

    def _build_explore_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Explore Opportunities")
        title.setObjectName("DashboardPageTitle")
        header.addWidget(title)
        header.addStretch()
        export_btn = PillButton("Export CSV", variant="secondary")
        export_btn.clicked.connect(self._handle_export_explore_csv)
        header.addWidget(export_btn)
        layout.addLayout(header)

        self._explore_search = QLineEdit()
        self._explore_search.setPlaceholderText("Search by title, category, or location...")
        self._explore_search.textChanged.connect(self._refresh_explore)
        layout.addWidget(self._explore_search)

        self._explore_category = "All"
        self._explore_chip_categories: list[str] | None = None
        self._explore_filtered_opportunities: list[Opportunity] = []
        self._explore_filter_row = QHBoxLayout()
        self._explore_filter_row.setSpacing(8)
        self._explore_filter_group = QButtonGroup(page)
        self._explore_filter_group.setExclusive(True)
        layout.addLayout(self._explore_filter_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._explore_list_layout = QVBoxLayout(container)
        self._explore_list_layout.setSpacing(12)
        self._explore_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_explore(self) -> None:
        if self._user is None:
            return
        all_opportunities = self._opportunities.list_published()

        categories = sorted({o.category for o in all_opportunities})
        if categories != self._explore_chip_categories:
            self._explore_chip_categories = categories
            if self._explore_category != "All" and self._explore_category not in categories:
                self._explore_category = "All"
            _clear_layout(self._explore_filter_row)
            for button in self._explore_filter_group.buttons():
                self._explore_filter_group.removeButton(button)
            for label in ["All"] + categories:
                chip = PillButton(label, variant="toggle")
                chip.setCheckable(True)
                chip.setChecked(label == self._explore_category)
                chip.clicked.connect(lambda _=False, c=label: self._set_explore_category(c))
                self._explore_filter_group.addButton(chip)
                self._explore_filter_row.addWidget(chip)
            self._explore_filter_row.addStretch()

        opportunities = all_opportunities
        if self._explore_category != "All":
            opportunities = [o for o in opportunities if o.category == self._explore_category]

        query = self._explore_search.text().strip().lower()
        if query:
            opportunities = [
                o
                for o in opportunities
                if query in o.title.lower() or query in o.category.lower() or query in o.location.lower()
            ]

        # Cached so Export CSV always matches exactly what's on screen right
        # now, without re-running the search/category filtering a second time.
        self._explore_filtered_opportunities = opportunities

        _clear_layout(self._explore_list_layout)
        for opportunity in opportunities:
            self._explore_list_layout.addWidget(self._build_opportunity_row(opportunity, compact=False))
        if not opportunities:
            self._explore_list_layout.addWidget(self._empty_label("No opportunities match your search."))

    def _set_explore_category(self, category: str) -> None:
        self._explore_category = category
        self._refresh_explore()

    def _handle_export_explore_csv(self) -> None:
        if not self._explore_filtered_opportunities:
            QMessageBox.information(self, "Nothing to Export", "No opportunities match the current search and filters.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Opportunities", "opportunities.csv", "CSV Files (*.csv)")
        if not path:
            return
        csv_text = self._reports.opportunities_csv(self._explore_filtered_opportunities)
        # newline="" hands the csv module's own line endings straight to the
        # file - without it, Windows' text-mode translation would double up
        # the \r\n it already writes, leaving a blank row between every line.
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(csv_text)
        show_toast(self.window(), f"Saved to {os.path.basename(path)}")

    def _build_opportunity_row(self, opportunity: Opportunity, compact: bool) -> QFrame:
        row = _row_frame("OpportunityRow")
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        org_name = self._organization_name(opportunity.organization_user_id)

        header = QHBoxLayout()
        title_label = QLabel(opportunity.title)
        title_label.setObjectName("CardTitle")
        header.addWidget(title_label)
        header.addStretch()
        layout.addLayout(header)

        meta = QLabel(f"{org_name} - {opportunity.category} - {opportunity.location}")
        meta.setObjectName("CardBody")
        meta.setWordWrap(True)
        layout.addWidget(meta)

        schedule = QLabel(f"{opportunity.event_date} - {opportunity.start_time} to {opportunity.end_time}")
        schedule.setObjectName("CardMeta")
        layout.addWidget(schedule)

        if not compact:
            remaining = self._applications.remaining_capacity(opportunity.opportunity_id)
            capacity_label = QLabel(f"{remaining} of {opportunity.capacity} spots remaining")
            capacity_label.setObjectName("CardMeta")
            layout.addWidget(capacity_label)

            action_row = QHBoxLayout()
            existing = self._active_application_for(opportunity.opportunity_id)
            if existing is not None:
                action_row.addWidget(_status_badge(f"Status: {existing.status.value.title()}", existing.status.value))
                if existing.status in _WITHDRAWABLE_STATUSES:
                    withdraw_btn = PillButton("Withdraw", variant="ghost")
                    withdraw_btn.clicked.connect(lambda _=False, a=existing: self._handle_withdraw(a))
                    action_row.addWidget(withdraw_btn)
            elif remaining > 0:
                apply_btn = PillButton("Apply", variant="primary")
                apply_btn.clicked.connect(lambda _=False, o=opportunity: self._handle_apply(o))
                action_row.addWidget(apply_btn)
            else:
                action_row.addWidget(_status_badge("No spots remaining", "waitlisted"))
            action_row.addStretch()
            layout.addLayout(action_row)

        return row

    def _build_recommendation_row(self, match: MatchResult) -> QFrame:
        row = _row_frame("OpportunityRow")
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        opportunity = match.opportunity
        org_name = self._organization_name(opportunity.organization_user_id)

        header = QHBoxLayout()
        title_label = QLabel(opportunity.title)
        title_label.setObjectName("CardTitle")
        header.addWidget(title_label)
        header.addStretch()
        score_label = QLabel(f"{match.score}% Match")
        score_label.setObjectName("StatusBadge")
        score_label.setProperty("status", "published")
        header.addWidget(score_label)
        layout.addLayout(header)

        meta = QLabel(f"{org_name} - {opportunity.category} - {opportunity.event_date}")
        meta.setObjectName("CardBody")
        meta.setWordWrap(True)
        layout.addWidget(meta)

        why_btn = PillButton("Why This Match?", variant="ghost")
        why_btn.clicked.connect(lambda _=False, m=match: self._show_why_match(m))
        action_row = QHBoxLayout()
        action_row.addWidget(why_btn)
        action_row.addStretch()
        layout.addLayout(action_row)

        return row

    def _show_why_match(self, match: MatchResult) -> None:
        reasons = "\n".join(f"- {reason}" for reason in match.reasons)
        QMessageBox.information(
            self,
            f"{match.score}% Match: {match.opportunity.title}",
            f"This opportunity scored {match.score}/100 for you because:\n\n{reasons}",
        )

    def _active_application_for(self, opportunity_id: str) -> Application | None:
        for application in self._applications.list_for_volunteer(self._user.user_id):
            if application.opportunity_id == opportunity_id and application.status != ApplicationStatus.WITHDRAWN:
                return application
        return None

    def _handle_apply(self, opportunity: Opportunity) -> None:
        ok, message, _ = self._applications.apply(self._user, opportunity.opportunity_id)
        if not ok:
            QMessageBox.warning(self, "Could Not Apply", message)
            return
        self._notifications.notify(
            opportunity.organization_user_id,
            "New Application",
            f'{self._user.display_name} applied to "{opportunity.title}".',
            "application",
        )
        show_toast(self.window(), f'Applied to "{opportunity.title}".')
        self._refresh_explore()
        self._refresh_overview()

    def _handle_withdraw(self, application: Application) -> None:
        opportunity = self._opportunities.get_by_id(application.opportunity_id)
        ok, message = self._applications.withdraw(self._user, application)
        if ok and opportunity is not None:
            self._notifications.notify(
                opportunity.organization_user_id,
                "Application Withdrawn",
                f'{self._user.display_name} withdrew their application to "{opportunity.title}".',
                "application",
            )
        if not ok:
            QMessageBox.warning(self, "Could Not Withdraw", message)
            return
        show_toast(self.window(), "Application withdrawn.")
        self._refresh_explore()
        self._refresh_applications()
        self._refresh_overview()

    # ---------- My Applications ----------

    def _build_applications_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        title = QLabel("My Applications")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._applications_list_layout = QVBoxLayout(container)
        self._applications_list_layout.setSpacing(12)
        self._applications_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_applications(self) -> None:
        if self._user is None:
            return
        applications = self._applications.list_for_volunteer(self._user.user_id)
        _clear_layout(self._applications_list_layout)
        for status, section_label in _APPLICATION_SECTION_ORDER:
            section_applications = [a for a in applications if a.status == status]
            if not section_applications:
                continue
            heading = QLabel(f"{section_label} ({len(section_applications)})")
            heading.setObjectName("SectionHeading")
            self._applications_list_layout.addWidget(heading)
            for application in section_applications:
                self._applications_list_layout.addWidget(self._build_application_row(application, show_actions=True))
        if not applications:
            self._applications_list_layout.addWidget(self._empty_label("You haven't applied to any opportunities yet."))

    def _build_application_row(self, application: Application, show_actions: bool) -> QFrame:
        row = _row_frame("ApplicationRow")
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        opportunity = self._opportunities.get_by_id(application.opportunity_id)
        title_text = opportunity.title if opportunity else "(opportunity no longer available)"

        header = QHBoxLayout()
        title_label = QLabel(title_text)
        title_label.setObjectName("CardTitle")
        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(_status_badge(application.status.value.title(), application.status.value))
        layout.addLayout(header)

        if opportunity is not None:
            org_name = self._organization_name(opportunity.organization_user_id)
            meta = QLabel(f"{org_name} - {opportunity.event_date}")
            meta.setObjectName("CardBody")
            layout.addWidget(meta)

        if show_actions and application.status in _WITHDRAWABLE_STATUSES:
            action_row = QHBoxLayout()
            withdraw_btn = PillButton("Withdraw", variant="ghost")
            withdraw_btn.clicked.connect(lambda _=False, a=application: self._handle_withdraw(a))
            action_row.addWidget(withdraw_btn)
            action_row.addStretch()
            layout.addLayout(action_row)

        return row

    # ---------- My Schedule ----------

    def _build_schedule_page(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(24)

        left = QVBoxLayout()
        left.setSpacing(12)
        title = QLabel("My Schedule")
        title.setObjectName("DashboardPageTitle")
        left.addWidget(title)

        self._schedule_calendar = CalendarView()
        self._schedule_calendar.date_selected.connect(self._handle_schedule_date_selected)
        left.addWidget(self._schedule_calendar)
        layout.addLayout(left)

        right = QVBoxLayout()
        right.setSpacing(10)
        self._schedule_day_title = QLabel()
        self._schedule_day_title.setObjectName("SectionHeading")
        right.addWidget(self._schedule_day_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        right.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._schedule_day_layout = QVBoxLayout(container)
        self._schedule_day_layout.setSpacing(10)
        self._schedule_day_layout.setAlignment(Qt.AlignTop)

        layout.addLayout(right, stretch=1)
        return page

    def _refresh_schedule(self) -> None:
        if self._user is None:
            return
        confirmed = self._confirmed_schedule_applications()
        self._schedule_calendar.highlight_dates(
            {self._opportunities.get_by_id(a.opportunity_id).event_date for a in confirmed if self._opportunities.get_by_id(a.opportunity_id)}
        )
        self._render_schedule_day(self._schedule_calendar.selected_date())

    def _handle_schedule_date_selected(self, iso_date: str) -> None:
        self._render_schedule_day(iso_date)

    def _render_schedule_day(self, iso_date: str) -> None:
        self._schedule_day_title.setText(f"Events on {iso_date}")
        _clear_layout(self._schedule_day_layout)

        confirmed = self._confirmed_schedule_applications()
        day_applications = [
            a
            for a in confirmed
            if self._opportunities.get_by_id(a.opportunity_id)
            and self._opportunities.get_by_id(a.opportunity_id).event_date == iso_date
        ]

        for application in day_applications:
            opportunity = self._opportunities.get_by_id(application.opportunity_id)
            conflict = self._applications.find_schedule_conflict(self._user.user_id, opportunity)
            row = self._build_opportunity_row(opportunity, compact=True)
            if conflict is not None and application.status == ApplicationStatus.APPROVED:
                row.layout().addWidget(_status_badge(f'Schedule conflict with "{conflict.title}"', "rejected"))
            self._schedule_day_layout.addWidget(row)

        if not day_applications:
            self._schedule_day_layout.addWidget(self._empty_label("Nothing scheduled on this date."))

    def _confirmed_schedule_applications(self) -> list[Application]:
        return [
            a
            for a in self._applications.list_for_volunteer(self._user.user_id)
            if a.status in (ApplicationStatus.APPROVED, ApplicationStatus.WAITLISTED)
        ]

    # ---------- Volunteer Hours ----------

    def _build_hours_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(24)

        header = QHBoxLayout()
        title = QLabel("Volunteer Hours")
        title.setObjectName("DashboardPageTitle")
        header.addWidget(title)
        header.addStretch()
        export_btn = PillButton("Export CSV", variant="secondary")
        export_btn.clicked.connect(self._handle_export_hours_csv)
        header.addWidget(export_btn)
        layout.addLayout(header)

        self._hours_stats_row = QHBoxLayout()
        self._hours_stats_row.setSpacing(16)
        layout.addLayout(self._hours_stats_row)

        chart_frame = QFrame()
        chart_frame.setObjectName("Card")
        chart_frame.setAttribute(Qt.WA_StyledBackground, True)
        self._hours_chart_layout = QVBoxLayout(chart_frame)
        self._hours_chart_layout.setContentsMargins(16, 16, 16, 16)
        layout.addWidget(chart_frame)

        activity_title = QLabel("Hour History")
        activity_title.setObjectName("SectionHeading")
        layout.addWidget(activity_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._hours_history_layout = QVBoxLayout(container)
        self._hours_history_layout.setSpacing(10)
        self._hours_history_layout.setAlignment(Qt.AlignTop)

        return page

    def _handle_export_hours_csv(self) -> None:
        if self._user is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Volunteer Hours", "volunteer_hours.csv", "CSV Files (*.csv)")
        if not path:
            return
        csv_text = self._reports.volunteer_hours_csv(self._user)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(csv_text)
        show_toast(self.window(), f"Saved to {os.path.basename(path)}")

    def _refresh_hours(self) -> None:
        if self._user is None:
            return
        verified = self._attendance.verified_hours(self._user.user_id)
        pending = self._attendance.pending_hours(self._user.user_id)

        _clear_layout(self._hours_stats_row)
        self._hours_stats_row.addWidget(StatCard("Verified Hours", verified), 1)
        self._hours_stats_row.addWidget(StatCard("Pending Verification", pending, "Marked present, awaiting organization sign-off"), 1)
        self._hours_stats_row.addWidget(StatCard("Total Hours", round(verified + pending, 2)), 1)

        all_records = self._attendance.list_for_volunteer(self._user.user_id)
        verified_records = [r for r in all_records if r.status == AttendanceStatus.PRESENT and r.verified]

        hours_by_month: dict[str, float] = defaultdict(float)
        for record in verified_records:
            opportunity = self._opportunities.get_by_id(record.opportunity_id)
            month_key = (opportunity.event_date if opportunity else record.created_at)[:7]
            hours_by_month[month_key] += record.hours

        _clear_layout(self._hours_chart_layout)
        months = sorted(hours_by_month)
        self._hours_chart_layout.addWidget(
            build_bar_chart("Verified Hours by Month", months, "Hours", [hours_by_month[m] for m in months])
        )

        records = sorted(all_records, key=lambda r: r.created_at, reverse=True)
        _clear_layout(self._hours_history_layout)
        for record in records:
            if record.status != AttendanceStatus.PRESENT:
                continue
            opportunity = self._opportunities.get_by_id(record.opportunity_id)
            row = _row_frame("ApplicationRow")
            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(16, 14, 16, 14)
            row_layout.setSpacing(4)

            org_name = self._organization_name(record.organization_user_id)
            title_text = opportunity.title if opportunity else "(opportunity no longer available)"
            header = QHBoxLayout()
            title_label = QLabel(title_text)
            title_label.setObjectName("CardTitle")
            header.addWidget(title_label)
            header.addStretch()
            status_text = "Verified" if record.verified else "Pending Verification"
            header.addWidget(_status_badge(status_text, "approved" if record.verified else "pending"))
            row_layout.addLayout(header)

            meta = QLabel(f"{org_name} - {record.hours} hours")
            meta.setObjectName("CardBody")
            row_layout.addWidget(meta)

            self._hours_history_layout.addWidget(row)

        if not any(r.status == AttendanceStatus.PRESENT for r in records):
            self._hours_history_layout.addWidget(self._empty_label("No attendance has been recorded yet."))

    # ---------- Impact Passport ----------

    def _build_impact_passport_page(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(28)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("Impact Passport")
        title.setObjectName("DashboardPageTitle")
        title_col.addWidget(title)
        subtitle = QLabel("Built entirely from your organization-verified service - never from pending or self-reported hours.")
        subtitle.setObjectName("CardBody")
        subtitle.setWordWrap(True)
        title_col.addWidget(subtitle)
        header.addLayout(title_col, stretch=1)
        export_btn = PillButton("Export Report", variant="secondary")
        export_btn.clicked.connect(self._handle_export_passport)
        header.addWidget(export_btn)
        layout.addLayout(header)

        hero_row = QHBoxLayout()
        hero_row.setSpacing(28)

        self._passport_ring = CircularProgress(size=148, thickness=12)
        hero_row.addWidget(self._passport_ring)

        self._passport_stats_row = QHBoxLayout()
        self._passport_stats_row.setSpacing(16)
        hero_row.addLayout(self._passport_stats_row, stretch=1)
        layout.addLayout(hero_row)

        achievements_title = QLabel("Achievements")
        achievements_title.setObjectName("SectionHeading")
        layout.addWidget(achievements_title)

        self._passport_badges_row = QHBoxLayout()
        self._passport_badges_row.setSpacing(14)
        layout.addLayout(self._passport_badges_row)

        timeline_title = QLabel("Verified Service Timeline")
        timeline_title.setObjectName("SectionHeading")
        layout.addWidget(timeline_title)

        self._passport_timeline_layout = QVBoxLayout()
        self._passport_timeline_layout.setSpacing(0)
        layout.addLayout(self._passport_timeline_layout)
        layout.addStretch()

        return page

    def _refresh_impact_passport(self) -> None:
        if self._user is None:
            return
        self._current_passport = self._passports.build(self._user)
        passport = self._current_passport

        hours = passport.total_verified_hours
        self._passport_ring.set_value(min(1.0, hours / 10), f"{hours}h", "toward 10h milestone")

        _clear_layout(self._passport_stats_row)
        self._passport_stats_row.addWidget(StatCard("Completed Opportunities", passport.completed_opportunities), 1)
        self._passport_stats_row.addWidget(StatCard("Causes Supported", len(passport.causes_supported)), 1)
        self._passport_stats_row.addWidget(StatCard("Organizations Assisted", len(passport.organizations_assisted)), 1)

        earned_keys = {a.key for a in passport.earned_achievements}
        _clear_layout(self._passport_badges_row)
        for achievement in self._achievements.all_achievements():
            self._passport_badges_row.addWidget(self._build_achievement_badge(achievement, achievement.key in earned_keys))
        self._passport_badges_row.addStretch()

        _clear_layout(self._passport_timeline_layout)
        entries = passport.timeline
        for index, entry in enumerate(entries):
            self._passport_timeline_layout.addWidget(self._build_timeline_row(entry, is_last=(index == len(entries) - 1)))

        if not entries:
            self._passport_timeline_layout.addWidget(
                self._empty_label("No verified service yet - it'll show up here once an organization verifies your hours.")
            )

    def _build_achievement_badge(self, achievement, earned: bool) -> QWidget:
        wrapper = QWidget()
        col = QVBoxLayout(wrapper)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(4)
        col.setAlignment(Qt.AlignHCenter)

        circle = QFrame()
        circle.setObjectName("AchievementCard")
        circle.setProperty("earned", "true" if earned else "false")
        circle.setAttribute(Qt.WA_StyledBackground, True)
        circle.setFixedSize(52, 52)
        circle.setToolTip(f"{achievement.name}: {achievement.description}")
        circle_layout = QVBoxLayout(circle)
        circle_layout.setContentsMargins(0, 0, 0, 0)
        circle_layout.setAlignment(Qt.AlignCenter)
        icon_color = tokens()["accent"] if earned else tokens()["text_muted"]
        circle_layout.addWidget(IconGlyph("achievements", size=22, color=icon_color))
        col.addWidget(circle, 0, Qt.AlignHCenter)

        label = QLabel(achievement.name)
        label.setObjectName("CardMeta")
        label.setWordWrap(True)
        label.setMaximumWidth(80)
        label.setAlignment(Qt.AlignCenter)
        col.addWidget(label)

        return wrapper

    def _build_timeline_row(self, entry, is_last: bool) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        rail = QWidget()
        rail.setFixedWidth(16)
        rail_layout = QVBoxLayout(rail)
        rail_layout.setContentsMargins(0, 6, 0, 0)
        rail_layout.setSpacing(0)
        dot = QFrame()
        dot.setFixedSize(10, 10)
        dot.setAttribute(Qt.WA_StyledBackground, True)
        dot.setStyleSheet(f"background-color: {tokens()['accent']}; border-radius: 5px;")
        rail_layout.addWidget(dot, 0, Qt.AlignHCenter)
        if not is_last:
            line = QFrame()
            line.setFixedWidth(2)
            line.setAttribute(Qt.WA_StyledBackground, True)
            line.setStyleSheet(f"background-color: {tokens()['border']};")
            rail_layout.addWidget(line, 1, Qt.AlignHCenter)
        else:
            rail_layout.addStretch()
        layout.addWidget(rail)

        card = QFrame()
        card.setObjectName("ApplicationRow")
        card.setAttribute(Qt.WA_StyledBackground, True)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(4)

        title_label = QLabel(entry.title)
        title_label.setObjectName("CardTitle")
        card_layout.addWidget(title_label)

        meta = QLabel(f"{entry.organization} - {entry.category} - {entry.date} - {entry.hours} hours")
        meta.setObjectName("CardBody")
        meta.setWordWrap(True)
        card_layout.addWidget(meta)

        layout.addWidget(card, stretch=1)
        row.setContentsMargins(0, 0, 0, 14 if not is_last else 0)
        return row

    def _handle_export_passport(self) -> None:
        if self._user is None or self._current_passport is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Impact Passport", f"{self._user.display_name.replace(' ', '_')}_impact_passport.txt", "Text Files (*.txt)"
        )
        if not path:
            return
        text = self._passports.export_text(self._current_passport)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        show_toast(self.window(), f"Saved to {os.path.basename(path)}")

    # ---------- Mission Milestones (Achievements) ----------

    def _build_achievements_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        title = QLabel("Mission Milestones")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Earned automatically from your verified service history - never awarded manually.")
        subtitle.setObjectName("CardBody")
        layout.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._achievements_list_layout = QVBoxLayout(container)
        self._achievements_list_layout.setSpacing(12)
        self._achievements_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_achievements(self) -> None:
        if self._user is None:
            return
        earned_keys = self._achievements.earned_keys(self._user.user_id)
        _clear_layout(self._achievements_list_layout)
        for achievement in self._achievements.all_achievements():
            is_earned = achievement.key in earned_keys
            card = QFrame()
            card.setObjectName("AchievementCard")
            card.setProperty("earned", "true" if is_earned else "false")
            card.setAttribute(Qt.WA_StyledBackground, True)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(16, 14, 16, 14)
            card_layout.setSpacing(4)

            header = QHBoxLayout()
            name_label = QLabel(achievement.name)
            name_label.setObjectName("CardTitle")
            header.addWidget(name_label)
            header.addStretch()
            header.addWidget(_status_badge("Earned" if is_earned else "Locked", "approved" if is_earned else "waitlisted"))
            card_layout.addLayout(header)

            description_label = QLabel(achievement.description)
            description_label.setObjectName("CardBody")
            description_label.setWordWrap(True)
            card_layout.addWidget(description_label)

            self._achievements_list_layout.addWidget(card)

    # ---------- helpers ----------

    def _organization_name(self, organization_user_id: str) -> str:
        organization = self._users.get_by_id(organization_user_id)
        if organization is not None:
            return organization.display_name
        return "Unknown Organization"

    def _empty_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("CardBody")
        label.setWordWrap(True)
        return label
