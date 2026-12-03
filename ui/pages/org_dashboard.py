"""Organization dashboard: sidebar navigation over Overview, Opportunities,
Applications, Volunteers, Calendar, Attendance, Community Pulse, Volunteer
Insights, Analytics, Reports, Notifications, Help Center, and Organization
Settings - all computed from real stored records.

Global search (Ctrl+K) searches this organization's own opportunities and
jumps to the Opportunities tab."""

import os
from collections import defaultdict
from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QScrollArea,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.enums import ApplicationStatus, AttendanceStatus, OpportunityStatus
from models.application import Application
from models.opportunity import Opportunity
from models.user import User
from repositories.user_repository import UserRepository
from services.analytics_service import AnalyticsService
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from services.community_pulse_service import CommunityPulseService
from services.help_center_service import HelpCenterService
from services.notification_service import NotificationService
from services.opportunity_service import OpportunityService
from services.preferences_service import PreferencesService
from services.report_service import ORG_REPORT_TYPES, ReportService
from services.volunteer_insights_service import VolunteerInsightsService
from styles.theme import tokens
from ui.components import (
    Avatar,
    CalendarView,
    LabeledInput,
    PillButton,
    Sidebar,
    SidebarItem,
    StatCard,
    TopBar,
    apply_hover_elevation,
    fade_in,
    show_toast,
)
from ui.components.charts import build_bar_chart, build_line_chart, build_pie_chart
from ui.dialogs.global_search_dialog import GlobalSearchDialog
from ui.dialogs.opportunity_dialog import OpportunityDialog
from ui.pages.help_center_page import HelpCenterPage
from ui.pages.notifications_page import NotificationsPage
from ui.pages.settings_page import SettingsPage

_APPLICATION_SECTION_ORDER = [
    (ApplicationStatus.PENDING, "Pending"),
    (ApplicationStatus.APPROVED, "Approved"),
    (ApplicationStatus.WAITLISTED, "Waitlisted"),
    (ApplicationStatus.REJECTED, "Rejected"),
    (ApplicationStatus.WITHDRAWN, "Withdrawn"),
]

_PAGE_TITLES = {
    "overview": ("Overview", ""),
    "opportunities": ("Opportunities", "Create, publish, and manage your listings"),
    "applications": ("Applications", "Approve, waitlist, or reject applicants"),
    "volunteers": ("Volunteers", "Everyone confirmed for one of your opportunities"),
    "calendar": ("Calendar", "Your organization's scheduled events"),
    "attendance": ("Attendance", "Mark presence and verify service hours"),
    "community_pulse": ("Community Pulse", "Which events most need volunteers right now"),
    "insights": ("Volunteer Insights", "Participation trends across your opportunities"),
    "analytics": ("Analytics", "Filterable metrics and charts"),
    "reports": ("Reports", "Export CSV or text summaries"),
    "notifications": ("Notifications", ""),
    "help": ("Help Center", "Search for answers or replay the welcome walkthrough"),
    "org_settings": ("Organization Settings", "Appearance, notifications, and account security"),
}

_REPORT_TYPE_LABELS = {
    "summary": "Summary",
    "volunteer_list": "Volunteer List",
    "category_breakdown": "Category Breakdown",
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


class OrganizationDashboard(QWidget):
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
        community_pulse_service: CommunityPulseService | None = None,
        volunteer_insights_service: VolunteerInsightsService | None = None,
        analytics_service: AnalyticsService | None = None,
        report_service: ReportService | None = None,
        help_center_service: HelpCenterService | None = None,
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
        self._pulse = community_pulse_service or CommunityPulseService()
        self._insights = volunteer_insights_service or VolunteerInsightsService()
        self._analytics = analytics_service or AnalyticsService()
        self._reports = report_service or ReportService()
        self._help = help_center_service or HelpCenterService()
        self._notifications = notification_service or NotificationService()
        self._auth = auth_service or AuthService()
        self._preferences = preferences_service or PreferencesService()
        self._users = user_repository or UserRepository()
        self._user: User | None = None
        self._current_key = "overview"

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        items = [
            SidebarItem("overview", "Overview", icon="overview"),
            SidebarItem("opportunities", "Opportunities", icon="opportunities"),
            SidebarItem("applications", "Applications", icon="applications"),
            SidebarItem("volunteers", "Volunteers", icon="people"),
            SidebarItem("calendar", "Calendar", icon="calendar"),
            SidebarItem("attendance", "Attendance", icon="attendance"),
            SidebarItem("community_pulse", "Community Pulse", icon="pulse"),
            SidebarItem("insights", "Volunteer Insights", icon="insights"),
            SidebarItem("analytics", "Analytics", icon="chart"),
            SidebarItem("reports", "Reports", icon="report"),
            SidebarItem("notifications", "Notifications", icon="bell"),
            SidebarItem("help", "Help Center", icon="help"),
            SidebarItem("profile", "Profile", icon="profile"),
            SidebarItem("org_settings", "Organization Settings", icon="settings"),
        ]

        self.sidebar = Sidebar("Organization Dashboard", items, on_log_out=self.log_out.emit)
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
        self._register_page("opportunities", self._build_opportunities_page())
        self._register_page("applications", self._build_applications_page())
        self._register_page("volunteers", self._build_volunteers_page())
        self._register_page("calendar", self._build_calendar_page())
        self._register_page("attendance", self._build_attendance_page())
        self._register_page("community_pulse", self._build_community_pulse_page())
        self._register_page("insights", self._build_insights_page())
        self._register_page("analytics", self._build_analytics_page())
        self._register_page("reports", self._build_reports_page())
        self.notifications_page = NotificationsPage(notification_service=self._notifications)
        self.notifications_page.unread_count_changed.connect(lambda count: self.sidebar.set_badge("notifications", count))
        self.notifications_page.unread_count_changed.connect(self.topbar.set_unread_count)
        self._register_page("notifications", self.notifications_page)
        help_page = HelpCenterPage("org_admin", help_service=self._help)
        help_page.replay_onboarding_requested.connect(self.show_onboarding.emit)
        self._register_page("help", help_page)
        self.settings_page = SettingsPage(auth_service=self._auth, preferences_service=self._preferences)
        self.settings_page.theme_toggle_requested.connect(self.theme_toggle_requested.emit)
        self.settings_page.motion_toggle_requested.connect(self.motion_toggle_requested.emit)
        self._register_page("org_settings", self.settings_page)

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
        elif key == "opportunities":
            self._refresh_opportunities()
        elif key == "applications":
            self._refresh_applications()
        elif key == "volunteers":
            self._refresh_volunteers()
        elif key == "calendar":
            self._refresh_calendar()
        elif key == "attendance":
            self._refresh_attendance()
        elif key == "community_pulse":
            self._refresh_community_pulse()
        elif key == "insights":
            self._refresh_insights()
        elif key == "analytics":
            self._refresh_analytics()
        elif key == "reports":
            self._refresh_report_category_options()
        elif key == "notifications":
            self.notifications_page.refresh()
        elif key == "org_settings":
            self.settings_page.refresh()

    # ---------- public API ----------

    def set_user(self, user: User) -> None:
        self._user = user
        self._current_key = "overview"
        self.sidebar.select("overview")
        self.sidebar.set_user(user.display_name, "Organization Admin")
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
            for opportunity in self._opportunities.list_by_organization(self._user.user_id):
                haystack = f"{opportunity.title} {opportunity.category} {opportunity.location}".lower()
                if query_lower and query_lower not in haystack:
                    continue
                results.append(
                    (opportunity.title, f"{opportunity.status.value.title()} - {opportunity.category} - {opportunity.event_date}", opportunity)
                )
            return results[:20]

        dialog = GlobalSearchDialog("Search your opportunities...", search, parent=self)
        if dialog.exec() and dialog.selected_payload is not None:
            self._navigate("opportunities")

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

        self._overview_greeting = QLabel()
        self._overview_greeting.setObjectName("DashboardPageTitle")
        layout.addWidget(self._overview_greeting)

        self._stats_row = QHBoxLayout()
        self._stats_row.setSpacing(16)
        layout.addLayout(self._stats_row)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(12)
        create_btn = PillButton("Create Opportunity", variant="primary")
        create_btn.clicked.connect(self._handle_create_opportunity)
        actions_row.addWidget(create_btn)
        applications_btn = PillButton("Review Applications", variant="secondary")
        applications_btn.clicked.connect(lambda: self._navigate("applications"))
        actions_row.addWidget(applications_btn)
        actions_row.addStretch()
        layout.addLayout(actions_row)

        insights_row = QHBoxLayout()
        insights_row.setSpacing(24)
        layout.addLayout(insights_row)

        staffing_frame = QFrame()
        staffing_frame.setObjectName("Card")
        staffing_frame.setAttribute(Qt.WA_StyledBackground, True)
        staffing_col = QVBoxLayout(staffing_frame)
        staffing_col.setContentsMargins(20, 18, 20, 18)
        staffing_col.setSpacing(10)
        staffing_header = QHBoxLayout()
        staffing_title = QLabel("Staffing Overview")
        staffing_title.setObjectName("SectionHeading")
        staffing_header.addWidget(staffing_title)
        staffing_header.addStretch()
        view_pulse_btn = PillButton("View Community Pulse", variant="link")
        view_pulse_btn.clicked.connect(lambda: self._navigate("community_pulse"))
        staffing_header.addWidget(view_pulse_btn)
        staffing_col.addLayout(staffing_header)
        self._overview_staffing_layout = QVBoxLayout()
        self._overview_staffing_layout.setSpacing(8)
        staffing_col.addLayout(self._overview_staffing_layout)
        insights_row.addWidget(staffing_frame, 1)

        chart_frame = QFrame()
        chart_frame.setObjectName("Card")
        chart_frame.setAttribute(Qt.WA_StyledBackground, True)
        chart_frame.setFixedWidth(320)
        self._overview_chart_layout = QVBoxLayout(chart_frame)
        self._overview_chart_layout.setContentsMargins(16, 16, 16, 16)
        insights_row.addWidget(chart_frame)

        activity_title = QLabel("Recent Applications")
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

        opportunities = self._opportunities.list_by_organization(self._user.user_id)
        applications = self._applications.list_for_organization(self._user.user_id)

        published = [o for o in opportunities if o.status == OpportunityStatus.PUBLISHED]
        today = date.today().isoformat()
        upcoming = [o for o in published if o.event_date >= today]
        pending = sum(1 for a in applications if a.status == ApplicationStatus.PENDING)
        approved = sum(1 for a in applications if a.status == ApplicationStatus.APPROVED)
        waitlisted = sum(1 for a in applications if a.status == ApplicationStatus.WAITLISTED)
        rejected = sum(1 for a in applications if a.status == ApplicationStatus.REJECTED)
        active_volunteers = {a.volunteer_user_id for a in applications if a.status == ApplicationStatus.APPROVED}

        _clear_layout(self._stats_row)
        self._stats_row.addWidget(StatCard("Active Volunteers", len(active_volunteers)), 1)
        self._stats_row.addWidget(StatCard("Published Opportunities", len(published)), 1)
        self._stats_row.addWidget(StatCard("Upcoming Events", len(upcoming)), 1)
        self._stats_row.addWidget(StatCard("Pending Applications", pending), 1)
        self._stats_row.addWidget(
            StatCard("Verified Hours", self._attendance.verified_hours_for_organization(self._user.user_id)), 1
        )

        _clear_layout(self._overview_staffing_layout)
        insights = self._pulse.staffing_insights(self._user.user_id)
        for insight in insights[:3]:
            priority_value = insight.priority_label.lower()
            row = _row_frame("PulseRow")
            row.setProperty("priority", priority_value)
            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(14, 10, 14, 10)
            row_layout.setSpacing(6)

            header = QHBoxLayout()
            title_label = QLabel(insight.opportunity.title)
            title_label.setObjectName("CardBody")
            header.addWidget(title_label)
            header.addStretch()
            header.addWidget(_status_badge(insight.priority_label, priority_value))
            row_layout.addLayout(header)

            bar = QProgressBar()
            bar.setObjectName("PulseBar")
            bar.setProperty("priority", priority_value)
            bar.setTextVisible(False)
            bar.setRange(0, insight.opportunity.capacity)
            bar.setValue(insight.opportunity.capacity - insight.remaining)
            row_layout.addWidget(bar)

            self._overview_staffing_layout.addWidget(row)
        if not insights:
            self._overview_staffing_layout.addWidget(self._empty_label("No published opportunities currently need more volunteers."))

        _clear_layout(self._overview_chart_layout)
        self._overview_chart_layout.addWidget(
            build_pie_chart(
                "Applications",
                [("Pending", pending), ("Approved", approved), ("Waitlisted", waitlisted), ("Rejected", rejected)],
            )
        )

        _clear_layout(self._recent_applications_layout)
        for application in applications[-5:][::-1]:
            self._recent_applications_layout.addWidget(self._build_application_row(application))
        if not applications:
            self._recent_applications_layout.addWidget(self._empty_label("No one has applied to your opportunities yet."))

    # ---------- Opportunities ----------

    def _build_opportunities_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Opportunities")
        title.setObjectName("DashboardPageTitle")
        header.addWidget(title)
        header.addStretch()
        create_btn = PillButton("+ New Opportunity", variant="primary")
        create_btn.clicked.connect(self._handle_create_opportunity)
        header.addWidget(create_btn)
        layout.addLayout(header)

        self._opportunities_status_filter = "All"
        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        self._opportunities_filter_group = QButtonGroup(page)
        self._opportunities_filter_group.setExclusive(True)
        for label in ["All", "Draft", "Published", "Cancelled"]:
            chip = PillButton(label, variant="toggle")
            chip.setCheckable(True)
            chip.setChecked(label == "All")
            chip.clicked.connect(lambda _=False, c=label: self._set_opportunities_status_filter(c))
            self._opportunities_filter_group.addButton(chip)
            filter_row.addWidget(chip)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._opportunities_list_layout = QVBoxLayout(container)
        self._opportunities_list_layout.setSpacing(12)
        self._opportunities_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _set_opportunities_status_filter(self, status: str) -> None:
        self._opportunities_status_filter = status
        self._refresh_opportunities()

    def _refresh_opportunities(self) -> None:
        if self._user is None:
            return
        opportunities = self._opportunities.list_by_organization(self._user.user_id)
        if self._opportunities_status_filter != "All":
            opportunities = [
                o for o in opportunities if o.status.value.title() == self._opportunities_status_filter
            ]
        _clear_layout(self._opportunities_list_layout)
        for opportunity in opportunities:
            self._opportunities_list_layout.addWidget(self._build_opportunity_row(opportunity))
        if not opportunities:
            self._opportunities_list_layout.addWidget(self._empty_label("You haven't created any opportunities yet."))

    def _build_opportunity_row(self, opportunity: Opportunity) -> QFrame:
        row = _row_frame("OpportunityRow")
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        header = QHBoxLayout()
        title_label = QLabel(opportunity.title)
        title_label.setObjectName("CardTitle")
        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(_status_badge(opportunity.status.value.title(), opportunity.status.value))
        layout.addLayout(header)

        meta = QLabel(f"{opportunity.category} - {opportunity.location}")
        meta.setObjectName("CardBody")
        meta.setWordWrap(True)
        layout.addWidget(meta)

        approved = self._applications.list_for_opportunity(opportunity.opportunity_id)
        approved_count = sum(1 for a in approved if a.status == ApplicationStatus.APPROVED)
        schedule = QLabel(
            f"{opportunity.event_date} - {opportunity.start_time} to {opportunity.end_time} "
            f"- {approved_count} of {opportunity.capacity} filled"
        )
        schedule.setObjectName("CardMeta")
        layout.addWidget(schedule)

        if opportunity.status != OpportunityStatus.CANCELLED:
            action_row = QHBoxLayout()
            edit_btn = PillButton("Edit", variant="ghost")
            edit_btn.clicked.connect(lambda _=False, o=opportunity: self._handle_edit_opportunity(o))
            action_row.addWidget(edit_btn)

            if opportunity.status == OpportunityStatus.DRAFT:
                publish_btn = PillButton("Publish", variant="primary")
                publish_btn.clicked.connect(lambda _=False, o=opportunity: self._handle_publish(o))
                action_row.addWidget(publish_btn)
            else:
                unpublish_btn = PillButton("Unpublish", variant="secondary")
                unpublish_btn.clicked.connect(lambda _=False, o=opportunity: self._handle_unpublish(o))
                action_row.addWidget(unpublish_btn)

            cancel_btn = PillButton("Cancel", variant="ghost")
            cancel_btn.clicked.connect(lambda _=False, o=opportunity: self._handle_cancel(o))
            action_row.addWidget(cancel_btn)
            action_row.addStretch()
            layout.addLayout(action_row)

        return row

    def _handle_create_opportunity(self) -> None:
        dialog = OpportunityDialog(self._user, self._opportunities, parent=self)
        if dialog.exec():
            self._refresh_opportunities()
            self._refresh_overview()
            self._navigate("opportunities")

    def _handle_edit_opportunity(self, opportunity: Opportunity) -> None:
        dialog = OpportunityDialog(self._user, self._opportunities, opportunity=opportunity, parent=self)
        if dialog.exec():
            self._refresh_opportunities()
            self._refresh_overview()

    def _handle_publish(self, opportunity: Opportunity) -> None:
        ok, message = self._opportunities.publish(self._user, opportunity)
        if not ok:
            QMessageBox.warning(self, "Could Not Publish", message)
            return
        self._refresh_opportunities()
        self._refresh_overview()

    def _handle_unpublish(self, opportunity: Opportunity) -> None:
        ok, message = self._opportunities.unpublish(self._user, opportunity)
        if not ok:
            QMessageBox.warning(self, "Could Not Unpublish", message)
            return
        self._refresh_opportunities()
        self._refresh_overview()

    def _handle_cancel(self, opportunity: Opportunity) -> None:
        confirmation = QMessageBox.question(
            self,
            "Cancel Opportunity",
            f"Cancel \"{opportunity.title}\"? This cannot be undone.",
        )
        if confirmation != QMessageBox.Yes:
            return
        ok, message = self._opportunities.cancel(self._user, opportunity)
        if not ok:
            QMessageBox.warning(self, "Could Not Cancel", message)
            return
        self._refresh_opportunities()
        self._refresh_overview()

    # ---------- Applications ----------

    def _build_applications_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        title = QLabel("Applications")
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
        applications = list(reversed(self._applications.list_for_organization(self._user.user_id)))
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
            self._applications_list_layout.addWidget(self._empty_label("No one has applied to your opportunities yet."))

    def _build_application_row(self, application: Application, show_actions: bool = False) -> QFrame:
        row = _row_frame("ApplicationRow")
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        opportunity = self._opportunities.get_by_id(application.opportunity_id)
        volunteer = self._users.get_by_id(application.volunteer_user_id)
        volunteer_name = volunteer.display_name if volunteer else "Unknown Volunteer"
        opportunity_title = opportunity.title if opportunity else "(opportunity no longer available)"

        header = QHBoxLayout()
        title_label = QLabel(f"{volunteer_name} -> {opportunity_title}")
        title_label.setObjectName("CardTitle")
        title_label.setWordWrap(True)
        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(_status_badge(application.status.value.title(), application.status.value))
        layout.addLayout(header)

        if opportunity is not None:
            remaining = self._applications.remaining_capacity(opportunity.opportunity_id)
            meta = QLabel(f"Event date: {opportunity.event_date} - {remaining} of {opportunity.capacity} spots remaining")
            meta.setObjectName("CardMeta")
            layout.addWidget(meta)

        if show_actions and application.status == ApplicationStatus.PENDING:
            action_row = QHBoxLayout()
            approve_btn = PillButton("Approve", variant="primary")
            approve_btn.clicked.connect(lambda _=False, a=application: self._handle_approve(a))
            action_row.addWidget(approve_btn)
            waitlist_btn = PillButton("Waitlist", variant="secondary")
            waitlist_btn.clicked.connect(lambda _=False, a=application: self._handle_waitlist(a))
            action_row.addWidget(waitlist_btn)
            reject_btn = PillButton("Reject", variant="ghost")
            reject_btn.clicked.connect(lambda _=False, a=application: self._handle_reject(a))
            action_row.addWidget(reject_btn)
            action_row.addStretch()
            layout.addLayout(action_row)

        return row

    def _handle_approve(self, application: Application) -> None:
        ok, message = self._applications.approve(self._user, application)
        if not ok:
            QMessageBox.warning(self, "Could Not Approve", message)
            return
        if "warning" in message.lower():
            QMessageBox.information(self, "Application Approved", message)
        else:
            show_toast(self.window(), "Application approved.")
        self._notify_volunteer(application, "Application Approved", lambda title: f'You\'re confirmed for "{title}".')
        self._refresh_applications()
        self._refresh_overview()
        self._refresh_volunteers()

    def _handle_waitlist(self, application: Application) -> None:
        ok, message = self._applications.waitlist(self._user, application)
        if not ok:
            QMessageBox.warning(self, "Could Not Waitlist", message)
            return
        self._notify_volunteer(
            application, "You've Been Waitlisted", lambda title: f'"{title}" is full, but you\'re on the waitlist.'
        )
        self._refresh_applications()
        self._refresh_overview()

    def _handle_reject(self, application: Application) -> None:
        ok, message = self._applications.reject(self._user, application)
        if not ok:
            QMessageBox.warning(self, "Could Not Reject", message)
            return
        self._notify_volunteer(application, "Application Update", lambda title: f'Your application to "{title}" was not accepted this time.')
        self._refresh_applications()
        self._refresh_overview()

    def _notify_volunteer(self, application: Application, title: str, message_fn) -> None:
        opportunity = self._opportunities.get_by_id(application.opportunity_id)
        if opportunity is None:
            return
        self._notifications.notify(application.volunteer_user_id, title, message_fn(opportunity.title), "application")

    # ---------- Volunteers ----------

    def _build_volunteers_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        title = QLabel("Volunteers")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Volunteers with at least one approved application to one of your opportunities.")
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
        self._volunteers_list_layout = QVBoxLayout(container)
        self._volunteers_list_layout.setSpacing(12)
        self._volunteers_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_volunteers(self) -> None:
        if self._user is None:
            return
        applications = self._applications.list_for_organization(self._user.user_id)
        approved = [a for a in applications if a.status == ApplicationStatus.APPROVED]

        by_volunteer: dict[str, list[Application]] = defaultdict(list)
        for application in approved:
            by_volunteer[application.volunteer_user_id].append(application)

        _clear_layout(self._volunteers_list_layout)
        for volunteer_id, volunteer_applications in by_volunteer.items():
            self._volunteers_list_layout.addWidget(self._build_volunteer_row(volunteer_id, volunteer_applications))
        if not by_volunteer:
            self._volunteers_list_layout.addWidget(self._empty_label("No approved volunteers yet."))

    def _build_volunteer_row(self, volunteer_id: str, applications: list[Application]) -> QFrame:
        row = _row_frame("ApplicationRow")
        outer = QHBoxLayout(row)
        outer.setContentsMargins(16, 14, 16, 14)
        outer.setSpacing(14)

        volunteer = self._users.get_by_id(volunteer_id)
        name = volunteer.display_name if volunteer else "Unknown Volunteer"
        email = volunteer.email if volunteer else ""

        outer.addWidget(Avatar(name, size=40), 0, Qt.AlignTop)

        text_col = QVBoxLayout()
        text_col.setSpacing(4)

        title_label = QLabel(f"{name} ({email})")
        title_label.setObjectName("CardTitle")
        text_col.addWidget(title_label)

        titles = []
        for application in applications:
            opportunity = self._opportunities.get_by_id(application.opportunity_id)
            if opportunity is not None:
                titles.append(f"{opportunity.title} ({opportunity.event_date})")
        confirmed = QLabel("Confirmed for: " + "; ".join(titles))
        confirmed.setObjectName("CardBody")
        confirmed.setWordWrap(True)
        text_col.addWidget(confirmed)

        outer.addLayout(text_col, 1)

        verified_hours = self._attendance.verified_hours(volunteer_id)
        hours_badge = _status_badge(f"{verified_hours}h verified", "approved")
        outer.addWidget(hours_badge, 0, Qt.AlignTop)

        return row

    # ---------- Calendar ----------

    def _build_calendar_page(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(24)

        left = QVBoxLayout()
        left.setSpacing(12)
        title = QLabel("Calendar")
        title.setObjectName("DashboardPageTitle")
        left.addWidget(title)

        self._calendar_view = CalendarView()
        self._calendar_view.date_selected.connect(self._handle_calendar_date_selected)
        left.addWidget(self._calendar_view)
        layout.addLayout(left)

        right = QVBoxLayout()
        right.setSpacing(10)
        self._calendar_day_title = QLabel()
        self._calendar_day_title.setObjectName("SectionHeading")
        right.addWidget(self._calendar_day_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        right.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._calendar_day_layout = QVBoxLayout(container)
        self._calendar_day_layout.setSpacing(10)
        self._calendar_day_layout.setAlignment(Qt.AlignTop)

        layout.addLayout(right, stretch=1)
        return page

    def _refresh_calendar(self) -> None:
        if self._user is None:
            return
        opportunities = [
            o for o in self._opportunities.list_by_organization(self._user.user_id) if o.status != OpportunityStatus.CANCELLED
        ]
        self._calendar_view.highlight_dates({o.event_date for o in opportunities})
        self._render_calendar_day(self._calendar_view.selected_date())

    def _handle_calendar_date_selected(self, iso_date: str) -> None:
        self._render_calendar_day(iso_date)

    def _render_calendar_day(self, iso_date: str) -> None:
        self._calendar_day_title.setText(f"Events on {iso_date}")
        _clear_layout(self._calendar_day_layout)

        opportunities = [
            o
            for o in self._opportunities.list_by_organization(self._user.user_id)
            if o.status != OpportunityStatus.CANCELLED and o.event_date == iso_date
        ]
        for opportunity in opportunities:
            self._calendar_day_layout.addWidget(self._build_opportunity_row(opportunity))
        if not opportunities:
            self._calendar_day_layout.addWidget(self._empty_label("No events scheduled on this date."))

    # ---------- Attendance ----------

    def _build_attendance_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        title = QLabel("Attendance")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Mark attendance for approved volunteers, then verify hours once an event has happened.")
        subtitle.setObjectName("CardBody")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._attendance_list_layout = QVBoxLayout(container)
        self._attendance_list_layout.setSpacing(12)
        self._attendance_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_attendance(self) -> None:
        if self._user is None:
            return
        applications = [
            a
            for a in self._applications.list_for_organization(self._user.user_id)
            if a.status == ApplicationStatus.APPROVED
        ]
        _clear_layout(self._attendance_list_layout)
        for application in applications:
            self._attendance_list_layout.addWidget(self._build_attendance_row(application))
        if not applications:
            self._attendance_list_layout.addWidget(self._empty_label("No approved volunteers to mark attendance for yet."))

    def _build_attendance_row(self, application: Application) -> QFrame:
        row = _row_frame("ApplicationRow")
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        opportunity = self._opportunities.get_by_id(application.opportunity_id)
        volunteer = self._users.get_by_id(application.volunteer_user_id)
        volunteer_name = volunteer.display_name if volunteer else "Unknown Volunteer"
        opportunity_title = opportunity.title if opportunity else "(opportunity no longer available)"
        record = self._attendance.get_for_application(application.application_id)

        header = QHBoxLayout()
        title_label = QLabel(f"{volunteer_name} -> {opportunity_title}")
        title_label.setObjectName("CardTitle")
        title_label.setWordWrap(True)
        header.addWidget(title_label)
        header.addStretch()
        if record is not None and record.status != AttendanceStatus.NOT_MARKED:
            status_text = record.status.value.title()
            if record.verified:
                status_text += " (Verified)"
            header.addWidget(_status_badge(status_text, "approved" if record.status == AttendanceStatus.PRESENT else "rejected"))
        layout.addLayout(header)

        if opportunity is not None:
            meta = QLabel(f"{opportunity.event_date} - {opportunity.start_time} to {opportunity.end_time}")
            meta.setObjectName("CardMeta")
            layout.addWidget(meta)

        action_row = QHBoxLayout()
        if record is None or not record.verified:
            present_btn = PillButton("Mark Present", variant="primary")
            present_btn.clicked.connect(lambda _=False, a=application: self._handle_mark_attendance(a, AttendanceStatus.PRESENT))
            action_row.addWidget(present_btn)
            absent_btn = PillButton("Mark Absent", variant="ghost")
            absent_btn.clicked.connect(lambda _=False, a=application: self._handle_mark_attendance(a, AttendanceStatus.ABSENT))
            action_row.addWidget(absent_btn)

        if record is not None and record.status == AttendanceStatus.PRESENT and not record.verified:
            verify_btn = PillButton(f"Verify {record.hours}h", variant="secondary")
            verify_btn.clicked.connect(lambda _=False, r=record: self._handle_verify_attendance(r))
            action_row.addWidget(verify_btn)

        action_row.addStretch()
        layout.addLayout(action_row)

        return row

    def _handle_mark_attendance(self, application: Application, status: AttendanceStatus) -> None:
        ok, message, _ = self._attendance.mark(self._user, application, status)
        if not ok:
            QMessageBox.warning(self, "Could Not Record Attendance", message)
            return
        self._refresh_attendance()
        self._refresh_overview()

    def _handle_verify_attendance(self, record) -> None:
        ok, message = self._attendance.verify(self._user, record)
        if not ok:
            QMessageBox.warning(self, "Could Not Verify Hours", message)
            return
        opportunity = self._opportunities.get_by_id(record.opportunity_id)
        if opportunity is not None:
            self._notifications.notify(
                record.volunteer_user_id,
                "Hours Verified",
                f'{record.hours} hours for "{opportunity.title}" have been verified.',
                "hours",
            )
        show_toast(self.window(), f"Verified {record.hours} hours.")
        self._refresh_attendance()
        self._refresh_overview()

    # ---------- Community Pulse ----------

    def _build_community_pulse_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(20)

        title = QLabel("Community Pulse")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        subtitle = QLabel(
            "Priority score = 60% how many spots are still open + 40% how soon the event starts "
            "(maxed out inside 14 days). Fully staffed, past, and unpublished events aren't shown."
        )
        subtitle.setObjectName("CardBody")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        self._pulse_stats_row = QHBoxLayout()
        self._pulse_stats_row.setSpacing(16)
        layout.addLayout(self._pulse_stats_row)

        body = QHBoxLayout()
        body.setSpacing(24)
        layout.addLayout(body, 1)

        chart_frame = QFrame()
        chart_frame.setObjectName("Card")
        chart_frame.setAttribute(Qt.WA_StyledBackground, True)
        chart_frame.setFixedWidth(340)
        self._pulse_chart_layout = QVBoxLayout(chart_frame)
        self._pulse_chart_layout.setContentsMargins(16, 16, 16, 16)
        body.addWidget(chart_frame)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        body.addWidget(scroll, 1)
        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._pulse_list_layout = QVBoxLayout(container)
        self._pulse_list_layout.setSpacing(12)
        self._pulse_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_community_pulse(self) -> None:
        if self._user is None:
            return
        insights = self._pulse.staffing_insights(self._user.user_id)

        high = sum(1 for i in insights if i.priority_label == "High")
        medium = sum(1 for i in insights if i.priority_label == "Medium")
        low = sum(1 for i in insights if i.priority_label == "Low")
        volunteers_needed = sum(i.remaining for i in insights)
        most_urgent = min(insights, key=lambda i: i.days_until_event) if insights else None

        _clear_layout(self._pulse_stats_row)
        self._pulse_stats_row.addWidget(StatCard("Needs Attention", len(insights)), 1)
        self._pulse_stats_row.addWidget(StatCard("High Priority", high), 1)
        self._pulse_stats_row.addWidget(StatCard("Volunteers Still Needed", volunteers_needed), 1)
        if most_urgent is not None:
            urgent_value = "Today" if most_urgent.days_until_event == 0 else f"{most_urgent.days_until_event}d"
            self._pulse_stats_row.addWidget(StatCard("Most Urgent", urgent_value, most_urgent.opportunity.title), 1)
        else:
            self._pulse_stats_row.addWidget(StatCard("Most Urgent", "—"), 1)

        _clear_layout(self._pulse_chart_layout)
        self._pulse_chart_layout.addWidget(
            build_pie_chart("By Priority", [("High", high), ("Medium", medium), ("Low", low)])
        )

        _clear_layout(self._pulse_list_layout)
        for insight in insights:
            priority_value = insight.priority_label.lower()
            row = _row_frame("PulseRow")
            row.setProperty("priority", priority_value)
            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(18, 14, 18, 14)
            row_layout.setSpacing(8)

            header = QHBoxLayout()
            title_label = QLabel(insight.opportunity.title)
            title_label.setObjectName("CardTitle")
            header.addWidget(title_label)
            header.addStretch()
            header.addWidget(_status_badge(f"{insight.priority_label} Priority ({insight.priority_score})", priority_value))
            row_layout.addLayout(header)

            bar = QProgressBar()
            bar.setObjectName("PulseBar")
            bar.setProperty("priority", priority_value)
            bar.setTextVisible(False)
            bar.setRange(0, insight.opportunity.capacity)
            bar.setValue(insight.opportunity.capacity - insight.remaining)
            row_layout.addWidget(bar)

            explanation = QLabel(insight.explanation)
            explanation.setObjectName("CardBody")
            explanation.setWordWrap(True)
            row_layout.addWidget(explanation)

            self._pulse_list_layout.addWidget(row)

        if not insights:
            self._pulse_list_layout.addWidget(self._empty_label("No published opportunities currently need more volunteers."))

    # ---------- Volunteer Insights ----------

    def _build_insights_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(24)

        title = QLabel("Volunteer Insights")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        self._insights_stats_row = QHBoxLayout()
        self._insights_stats_row.setSpacing(16)
        layout.addLayout(self._insights_stats_row)

        categories_title = QLabel("Most Popular Categories")
        categories_title.setObjectName("SectionHeading")
        layout.addWidget(categories_title)
        self._insights_categories_layout = QVBoxLayout()
        self._insights_categories_layout.setSpacing(6)
        layout.addLayout(self._insights_categories_layout)

        low_volume_title = QLabel("Needs More Visibility")
        low_volume_title.setObjectName("SectionHeading")
        layout.addWidget(low_volume_title)
        self._insights_low_volume_layout = QVBoxLayout()
        self._insights_low_volume_layout.setSpacing(8)
        layout.addLayout(self._insights_low_volume_layout)

        layout.addStretch()
        return page

    def _refresh_insights(self) -> None:
        if self._user is None:
            return
        result = self._insights.compute(self._user.user_id)

        _clear_layout(self._insights_stats_row)
        self._insights_stats_row.addWidget(
            StatCard("Repeat Participation", f"{round(result.repeat_participation_rate * 100)}%"), 1
        )
        self._insights_stats_row.addWidget(
            StatCard("Avg. Verified Hours / Volunteer", result.average_verified_hours_per_volunteer), 1
        )
        attendance_display = f"{round(result.attendance_rate * 100)}%" if result.attendance_rate is not None else "Not enough data"
        self._insights_stats_row.addWidget(StatCard("Attendance Rate", attendance_display), 1)

        _clear_layout(self._insights_categories_layout)
        if result.top_categories:
            for category, count in result.top_categories:
                label = QLabel(f"{category}: {count} application{'s' if count != 1 else ''}")
                label.setObjectName("CardBody")
                self._insights_categories_layout.addWidget(label)
        else:
            self._insights_categories_layout.addWidget(self._empty_label("No applications yet."))

        _clear_layout(self._insights_low_volume_layout)
        if result.low_application_events:
            for opportunity in result.low_application_events:
                label = QLabel(f'"{opportunity.title}" ({opportunity.event_date}) has low application volume for its capacity of {opportunity.capacity}.')
                label.setObjectName("CardBody")
                label.setWordWrap(True)
                self._insights_low_volume_layout.addWidget(label)
        else:
            self._insights_low_volume_layout.addWidget(self._empty_label("No upcoming events are under-applied right now."))

    # ---------- Analytics ----------

    def _build_analytics_page(self) -> QWidget:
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
        layout.setSpacing(20)

        title = QLabel("Analytics")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        filters_row = QHBoxLayout()
        filters_row.setSpacing(12)
        self._analytics_start = LabeledInput("From (optional)", "YYYY-MM-DD")
        self._analytics_end = LabeledInput("To (optional)", "YYYY-MM-DD")
        filters_row.addWidget(self._analytics_start)
        filters_row.addWidget(self._analytics_end)

        category_wrapper = QVBoxLayout()
        category_label = QLabel("Category")
        category_label.setObjectName("FieldLabel")
        category_wrapper.addWidget(category_label)
        self._analytics_category = QComboBox()
        category_wrapper.addWidget(self._analytics_category)
        filters_row.addLayout(category_wrapper)

        apply_btn = PillButton("Apply Filters", variant="primary")
        apply_btn.clicked.connect(self._refresh_analytics)
        filters_row.addWidget(apply_btn)
        filters_row.addStretch()
        layout.addLayout(filters_row)

        self._analytics_stats_row_1 = QHBoxLayout()
        self._analytics_stats_row_1.setSpacing(16)
        layout.addLayout(self._analytics_stats_row_1)
        self._analytics_stats_row_2 = QHBoxLayout()
        self._analytics_stats_row_2.setSpacing(16)
        layout.addLayout(self._analytics_stats_row_2)

        self._analytics_charts_layout = QHBoxLayout()
        self._analytics_charts_layout.setSpacing(16)
        layout.addLayout(self._analytics_charts_layout)

        self._analytics_line_chart_slot = QVBoxLayout()
        layout.addLayout(self._analytics_line_chart_slot)

        layout.addStretch()
        return page

    def _refresh_analytics(self) -> None:
        if self._user is None:
            return
        self._populate_category_combo(self._analytics_category)

        start_date = self._analytics_start.text().strip() or None
        end_date = self._analytics_end.text().strip() or None
        category = self._analytics_category.currentText()
        category = None if category in ("", "All Categories") else category

        snapshot = self._analytics.compute(self._user.user_id, start_date, end_date, category)

        _clear_layout(self._analytics_stats_row_1)
        self._analytics_stats_row_1.addWidget(StatCard("Total Opportunities", snapshot.total_opportunities))
        self._analytics_stats_row_1.addWidget(StatCard("Total Volunteers", snapshot.total_volunteers))
        self._analytics_stats_row_1.addWidget(StatCard("Verified Hours", snapshot.verified_hours))
        self._analytics_stats_row_1.addWidget(StatCard("Approval Rate", self._format_rate(snapshot.approval_rate)))

        _clear_layout(self._analytics_stats_row_2)
        self._analytics_stats_row_2.addWidget(StatCard("Attendance Rate", self._format_rate(snapshot.attendance_rate)))
        self._analytics_stats_row_2.addWidget(StatCard("Volunteer Retention", self._format_rate(snapshot.retention_rate)))
        self._analytics_stats_row_2.addWidget(StatCard("Event Completion", self._format_rate(snapshot.event_completion_rate)))
        self._analytics_stats_row_2.addWidget(StatCard("Staffing Efficiency", self._format_rate(snapshot.staffing_efficiency)))

        _clear_layout(self._analytics_charts_layout)
        categories = [row.category for row in snapshot.category_performance]
        application_counts = [row.applications for row in snapshot.category_performance]
        self._analytics_charts_layout.addWidget(
            build_bar_chart("Applications by Category", categories, "Applications", application_counts)
        )
        status_slices = [(status.title(), count) for status, count in snapshot.status_breakdown.items()]
        self._analytics_charts_layout.addWidget(build_pie_chart("Application Status Breakdown", status_slices))

        _clear_layout(self._analytics_line_chart_slot)
        months = [month for month, _ in snapshot.monthly_participation]
        month_counts = [count for _, count in snapshot.monthly_participation]
        self._analytics_line_chart_slot.addWidget(
            build_line_chart("Monthly Participation (Approved Applications)", months, "Approved", month_counts)
        )

    def _populate_category_combo(self, combo: QComboBox) -> None:
        if self._user is None:
            return
        current = combo.currentText()
        categories = sorted({o.category for o in self._opportunities.list_by_organization(self._user.user_id)})
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("All Categories")
        combo.addItems(categories)
        index = combo.findText(current)
        combo.setCurrentIndex(index if index >= 0 else 0)
        combo.blockSignals(False)

    @staticmethod
    def _format_rate(value) -> str:
        if value is None:
            return "Not enough data"
        if isinstance(value, str):
            return value
        return f"{round(value * 100)}%"

    # ---------- Reports ----------

    def _build_reports_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        title = QLabel("Reports")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        filters_row = QHBoxLayout()
        filters_row.setSpacing(12)

        type_wrapper = QVBoxLayout()
        type_label = QLabel("Report Type")
        type_label.setObjectName("FieldLabel")
        type_wrapper.addWidget(type_label)
        self._report_type = QComboBox()
        for key in ORG_REPORT_TYPES:
            self._report_type.addItem(_REPORT_TYPE_LABELS[key], key)
        type_wrapper.addWidget(self._report_type)
        filters_row.addLayout(type_wrapper)

        self._report_start = LabeledInput("From (optional)", "YYYY-MM-DD")
        self._report_end = LabeledInput("To (optional)", "YYYY-MM-DD")
        filters_row.addWidget(self._report_start)
        filters_row.addWidget(self._report_end)

        category_wrapper = QVBoxLayout()
        category_label = QLabel("Category")
        category_label.setObjectName("FieldLabel")
        category_wrapper.addWidget(category_label)
        self._report_category = QComboBox()
        category_wrapper.addWidget(self._report_category)
        filters_row.addLayout(category_wrapper)
        layout.addLayout(filters_row)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(12)
        preview_btn = PillButton("Preview Summary", variant="secondary")
        preview_btn.clicked.connect(self._handle_preview_report)
        actions_row.addWidget(preview_btn)
        export_csv_btn = PillButton("Export CSV", variant="primary")
        export_csv_btn.clicked.connect(self._handle_export_report_csv)
        actions_row.addWidget(export_csv_btn)
        export_text_btn = PillButton("Export Text Summary", variant="primary")
        export_text_btn.clicked.connect(self._handle_export_report_text)
        actions_row.addWidget(export_text_btn)
        actions_row.addStretch()
        layout.addLayout(actions_row)

        self._report_preview = QTextEdit()
        self._report_preview.setReadOnly(True)
        self._report_preview.setPlaceholderText("Click Preview Summary to see a text summary before exporting.")
        layout.addWidget(self._report_preview)

        return page

    def _refresh_report_category_options(self) -> None:
        self._populate_category_combo(self._report_category)

    def _report_filters(self):
        start_date = self._report_start.text().strip() or None
        end_date = self._report_end.text().strip() or None
        category = self._report_category.currentText()
        category = None if category in ("", "All Categories") else category
        report_type = self._report_type.currentData()
        return report_type, start_date, end_date, category

    def _handle_preview_report(self) -> None:
        if self._user is None:
            return
        _, start_date, end_date, category = self._report_filters()
        self._report_preview.setPlainText(self._reports.organization_text_summary(self._user, start_date, end_date, category))

    def _handle_export_report_csv(self) -> None:
        if self._user is None:
            return
        report_type, start_date, end_date, category = self._report_filters()
        path, _ = QFileDialog.getSaveFileName(self, "Export Report", f"{report_type}_report.csv", "CSV Files (*.csv)")
        if not path:
            return
        csv_text = self._reports.organization_csv(self._user, report_type, start_date, end_date, category)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(csv_text)
        show_toast(self.window(), f"Saved to {os.path.basename(path)}")

    def _handle_export_report_text(self) -> None:
        if self._user is None:
            return
        _, start_date, end_date, category = self._report_filters()
        path, _ = QFileDialog.getSaveFileName(self, "Export Report", "analytics_summary.txt", "Text Files (*.txt)")
        if not path:
            return
        text = self._reports.organization_text_summary(self._user, start_date, end_date, category)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        show_toast(self.window(), f"Saved to {os.path.basename(path)}")

    # ---------- helpers ----------

    def _empty_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("CardBody")
        label.setWordWrap(True)
        return label
