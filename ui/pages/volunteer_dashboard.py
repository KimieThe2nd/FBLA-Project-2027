"""Volunteer dashboard: sidebar navigation over Overview, Explore
Opportunities, My Applications, My Schedule, Volunteer Hours, Impact
Passport, Mission Milestones, Notifications, and Help Center - all
computed from real stored records. Sections that depend on later phases
(Settings) are present in the sidebar but route to an honest "coming
soon" page.

Global search (Ctrl+K) searches published opportunities and jumps to
Explore Opportunities with the match filled in."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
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
from services.help_center_service import HelpCenterService
from services.impact_match_service import ImpactMatchService, MatchResult
from services.impact_passport_service import ImpactPassportService
from services.notification_service import NotificationService
from services.opportunity_service import OpportunityService
from services.report_service import ReportService
from ui.components import CalendarView, ComingSoonPage, PillButton, Sidebar, SidebarItem, StatCard
from ui.dialogs.global_search_dialog import GlobalSearchDialog
from ui.pages.help_center_page import HelpCenterPage
from ui.pages.notifications_page import NotificationsPage

_WITHDRAWABLE_STATUSES = (ApplicationStatus.PENDING, ApplicationStatus.APPROVED, ApplicationStatus.WAITLISTED)

_SOON_SECTIONS = [
    ("settings", "Settings", "Phase 8"),
]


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


class VolunteerDashboard(QWidget):
    go_profile = Signal()
    log_out = Signal()
    show_onboarding = Signal()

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
        self._users = user_repository or UserRepository()
        self._user: User | None = None
        self._current_key = "overview"
        self._current_passport = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        items = [
            SidebarItem("overview", "Overview"),
            SidebarItem("explore", "Explore Opportunities"),
            SidebarItem("applications", "My Applications"),
            SidebarItem("schedule", "My Schedule"),
            SidebarItem("hours", "Volunteer Hours"),
            SidebarItem("impact_passport", "Impact Passport"),
            SidebarItem("achievements", "Mission Milestones"),
            SidebarItem("notifications", "Notifications"),
            SidebarItem("help", "Help Center"),
            SidebarItem("profile", "Profile"),
        ] + [SidebarItem(key, label, enabled=False) for key, label, _phase in _SOON_SECTIONS]

        self.sidebar = Sidebar("Volunteer Dashboard", items, on_log_out=self.log_out.emit)
        self.sidebar.item_selected.connect(self._handle_sidebar_selection)
        layout.addWidget(self.sidebar)

        QShortcut(QKeySequence("Ctrl+K"), self, activated=self._open_global_search)

        content_wrapper = QWidget()
        content_wrapper.setObjectName("DashboardContent")
        content_wrapper.setAttribute(Qt.WA_StyledBackground, True)
        content_layout = QVBoxLayout(content_wrapper)
        content_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(content_wrapper, stretch=1)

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
        self._register_page("notifications", self.notifications_page)
        help_page = HelpCenterPage("volunteer", help_service=self._help)
        help_page.replay_onboarding_requested.connect(self.show_onboarding.emit)
        self._register_page("help", help_page)
        for key, label, phase in _SOON_SECTIONS:
            self._register_page(key, ComingSoonPage(label, phase))

        self.sidebar.select("overview")
        self.content_stack.setCurrentWidget(self._pages["overview"])

    def _register_page(self, key: str, widget: QWidget) -> None:
        self._pages[key] = widget
        self.content_stack.addWidget(widget)

    # ---------- navigation ----------

    def _handle_sidebar_selection(self, key: str) -> None:
        if key == "profile":
            self.sidebar.select(self._current_key)
            self.go_profile.emit()
            return

        self._current_key = key
        self.content_stack.setCurrentWidget(self._pages[key])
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

    # ---------- public API ----------

    def set_user(self, user: User) -> None:
        self._user = user
        self._current_key = "overview"
        self.sidebar.select("overview")
        self.content_stack.setCurrentWidget(self._pages["overview"])
        self.notifications_page.set_user(user)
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
            self._handle_sidebar_selection("explore")
            self._explore_search.setText(opportunity.title)

    # ---------- Overview ----------

    def _build_overview_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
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
        explore_btn = PillButton("Explore Opportunities", variant="primary")
        explore_btn.clicked.connect(lambda: self._handle_sidebar_selection("explore"))
        actions_row.addWidget(explore_btn)
        profile_btn = PillButton("Edit Profile", variant="secondary")
        profile_btn.clicked.connect(lambda: self._handle_sidebar_selection("profile"))
        actions_row.addWidget(profile_btn)
        actions_row.addStretch()
        layout.addLayout(actions_row)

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

        _clear_layout(self._stats_row)
        self._stats_row.addWidget(StatCard("Pending Applications", pending))
        self._stats_row.addWidget(StatCard("Approved Applications", approved, "Opportunities you're confirmed for"))
        self._stats_row.addWidget(StatCard("Opportunities Open", len(published)))
        self._stats_row.addWidget(StatCard("Verified Hours", verified_hours))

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

        title = QLabel("Explore Opportunities")
        title.setObjectName("DashboardPageTitle")
        layout.addWidget(title)

        self._explore_search = QLineEdit()
        self._explore_search.setPlaceholderText("Search by title, category, or location...")
        self._explore_search.textChanged.connect(self._refresh_explore)
        layout.addWidget(self._explore_search)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        self._explore_list_layout = QVBoxLayout(container)
        self._explore_list_layout.setSpacing(12)
        self._explore_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_explore(self) -> None:
        if self._user is None:
            return
        query = self._explore_search.text().strip().lower()
        opportunities = self._opportunities.list_published()
        if query:
            opportunities = [
                o
                for o in opportunities
                if query in o.title.lower() or query in o.category.lower() or query in o.location.lower()
            ]

        _clear_layout(self._explore_list_layout)
        for opportunity in opportunities:
            self._explore_list_layout.addWidget(self._build_opportunity_row(opportunity, compact=False))
        if not opportunities:
            self._explore_list_layout.addWidget(self._empty_label("No opportunities match your search."))

    def _build_opportunity_row(self, opportunity: Opportunity, compact: bool) -> QFrame:
        row = QFrame()
        row.setObjectName("OpportunityRow")
        row.setAttribute(Qt.WA_StyledBackground, True)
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
        row = QFrame()
        row.setObjectName("OpportunityRow")
        row.setAttribute(Qt.WA_StyledBackground, True)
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
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        self._applications_list_layout = QVBoxLayout(container)
        self._applications_list_layout.setSpacing(12)
        self._applications_list_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_applications(self) -> None:
        if self._user is None:
            return
        applications = self._applications.list_for_volunteer(self._user.user_id)
        _clear_layout(self._applications_list_layout)
        for application in applications:
            self._applications_list_layout.addWidget(self._build_application_row(application, show_actions=True))
        if not applications:
            self._applications_list_layout.addWidget(self._empty_label("You haven't applied to any opportunities yet."))

    def _build_application_row(self, application: Application, show_actions: bool) -> QFrame:
        row = QFrame()
        row.setObjectName("ApplicationRow")
        row.setAttribute(Qt.WA_StyledBackground, True)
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
        scroll.setFrameShape(QFrame.NoFrame)
        right.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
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

        activity_title = QLabel("Hour History")
        activity_title.setObjectName("SectionHeading")
        layout.addWidget(activity_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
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
        QMessageBox.information(self, "Exported", f"Your volunteer hours were saved to:\n{path}")

    def _refresh_hours(self) -> None:
        if self._user is None:
            return
        verified = self._attendance.verified_hours(self._user.user_id)
        pending = self._attendance.pending_hours(self._user.user_id)

        _clear_layout(self._hours_stats_row)
        self._hours_stats_row.addWidget(StatCard("Verified Hours", verified))
        self._hours_stats_row.addWidget(StatCard("Pending Verification", pending, "Marked present, awaiting organization sign-off"))
        self._hours_stats_row.addWidget(StatCard("Total Hours", round(verified + pending, 2)))

        records = sorted(self._attendance.list_for_volunteer(self._user.user_id), key=lambda r: r.created_at, reverse=True)
        _clear_layout(self._hours_history_layout)
        for record in records:
            if record.status != AttendanceStatus.PRESENT:
                continue
            opportunity = self._opportunities.get_by_id(record.opportunity_id)
            row = QFrame()
            row.setObjectName("ApplicationRow")
            row.setAttribute(Qt.WA_StyledBackground, True)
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
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(24)

        header = QHBoxLayout()
        title = QLabel("Impact Passport")
        title.setObjectName("DashboardPageTitle")
        header.addWidget(title)
        header.addStretch()
        export_btn = PillButton("Export Report", variant="secondary")
        export_btn.clicked.connect(self._handle_export_passport)
        header.addWidget(export_btn)
        layout.addLayout(header)

        subtitle = QLabel("Built entirely from your organization-verified service - never from pending or self-reported hours.")
        subtitle.setObjectName("CardBody")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        self._passport_stats_row = QHBoxLayout()
        self._passport_stats_row.setSpacing(16)
        layout.addLayout(self._passport_stats_row)

        timeline_title = QLabel("Verified Service Timeline")
        timeline_title.setObjectName("SectionHeading")
        layout.addWidget(timeline_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
        self._passport_timeline_layout = QVBoxLayout(container)
        self._passport_timeline_layout.setSpacing(10)
        self._passport_timeline_layout.setAlignment(Qt.AlignTop)

        return page

    def _refresh_impact_passport(self) -> None:
        if self._user is None:
            return
        self._current_passport = self._passports.build(self._user)
        passport = self._current_passport

        _clear_layout(self._passport_stats_row)
        self._passport_stats_row.addWidget(StatCard("Verified Hours", passport.total_verified_hours))
        self._passport_stats_row.addWidget(StatCard("Completed Opportunities", passport.completed_opportunities))
        self._passport_stats_row.addWidget(StatCard("Causes Supported", len(passport.causes_supported)))
        self._passport_stats_row.addWidget(StatCard("Organizations Assisted", len(passport.organizations_assisted)))

        _clear_layout(self._passport_timeline_layout)
        for entry in passport.timeline:
            row = QFrame()
            row.setObjectName("ApplicationRow")
            row.setAttribute(Qt.WA_StyledBackground, True)
            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(16, 14, 16, 14)
            row_layout.setSpacing(4)

            title_label = QLabel(entry.title)
            title_label.setObjectName("CardTitle")
            row_layout.addWidget(title_label)

            meta = QLabel(f"{entry.organization} - {entry.category} - {entry.date} - {entry.hours} hours")
            meta.setObjectName("CardBody")
            meta.setWordWrap(True)
            row_layout.addWidget(meta)

            self._passport_timeline_layout.addWidget(row)

        if not passport.timeline:
            self._passport_timeline_layout.addWidget(self._empty_label("No verified service yet - it'll show up here once an organization verifies your hours."))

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
        QMessageBox.information(self, "Exported", f"Your Impact Passport was saved to:\n{path}")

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
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)
        container = QWidget()
        scroll.setWidget(container)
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
