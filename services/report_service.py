"""Customizable report generation: CSV for spreadsheets, plain text for a
quick read. Both are generated outputs over the same JSON data store, not
a replacement for it.

PDF export was considered and deliberately cut: it would need a new
third-party dependency (reportlab or similar) for a format CSV and text
already cover for this project's purposes - see DEVELOPMENT_PROGRESS.md.
"""

import csv
import io

from models.opportunity import Opportunity
from models.user import User
from repositories.user_repository import UserRepository
from services.analytics_service import AnalyticsService
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.opportunity_service import OpportunityService

ORG_REPORT_TYPES = ("summary", "volunteer_list", "category_breakdown")


class ReportService:
    def __init__(
        self,
        analytics_service: AnalyticsService | None = None,
        opportunity_service: OpportunityService | None = None,
        application_service: ApplicationService | None = None,
        attendance_service: AttendanceService | None = None,
        user_repository: UserRepository | None = None,
    ):
        self._analytics = analytics_service or AnalyticsService()
        self._opportunities = opportunity_service or OpportunityService()
        self._applications = application_service or ApplicationService()
        self._attendance = attendance_service or AttendanceService()
        self._users = user_repository or UserRepository()

    # ---------- organization reports ----------

    def organization_csv(
        self,
        organization: User,
        report_type: str,
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
    ) -> str:
        if report_type not in ORG_REPORT_TYPES:
            raise ValueError(f"Unknown report type: {report_type}")

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        snapshot = self._analytics.compute(organization.user_id, start_date, end_date, category)

        if report_type == "summary":
            writer.writerow(["Metric", "Value"])
            writer.writerow(["Total Opportunities", snapshot.total_opportunities])
            writer.writerow(["Total Volunteers", snapshot.total_volunteers])
            writer.writerow(["Verified Hours", snapshot.verified_hours])
            writer.writerow(["Approval Rate", self._format_rate(snapshot.approval_rate)])
            writer.writerow(["Attendance Rate", self._format_rate(snapshot.attendance_rate)])
            writer.writerow(["Volunteer Retention Rate", self._format_rate(snapshot.retention_rate)])
            writer.writerow(["Event Completion Rate", self._format_rate(snapshot.event_completion_rate)])
            writer.writerow(["Staffing Efficiency", self._format_rate(snapshot.staffing_efficiency)])

        elif report_type == "volunteer_list":
            writer.writerow(["Volunteer Name", "Email", "Opportunity", "Event Date", "Status", "Verified Hours"])
            opportunity_ids = {o.opportunity_id for o in self._filtered_opportunities(organization, start_date, end_date, category)}
            for application in self._applications.list_for_organization(organization.user_id):
                if application.opportunity_id not in opportunity_ids:
                    continue
                opportunity = self._opportunities.get_by_id(application.opportunity_id)
                volunteer = self._users.get_by_id(application.volunteer_user_id)
                record = self._attendance.get_for_application(application.application_id)
                writer.writerow(
                    [
                        volunteer.display_name if volunteer else "Unknown",
                        volunteer.email if volunteer else "",
                        opportunity.title if opportunity else "",
                        opportunity.event_date if opportunity else "",
                        application.status.value,
                        record.hours if record and record.verified else 0,
                    ]
                )

        elif report_type == "category_breakdown":
            writer.writerow(["Category", "Opportunities", "Applications", "Approved"])
            for row in snapshot.category_performance:
                writer.writerow([row.category, row.opportunities, row.applications, row.approved])

        return buffer.getvalue()

    def organization_text_summary(
        self,
        organization: User,
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
    ) -> str:
        snapshot = self._analytics.compute(organization.user_id, start_date, end_date, category)
        scope = []
        if start_date or end_date:
            scope.append(f"{start_date or 'the beginning'} to {end_date or 'now'}")
        if category:
            scope.append(f'category "{category}"')
        scope_text = f" ({', '.join(scope)})" if scope else ""

        lines = [
            f"SERVESYNC ANALYTICS SUMMARY{scope_text}",
            "=" * 40,
            f"Organization: {organization.display_name}",
            f"Total Opportunities: {snapshot.total_opportunities}",
            f"Total Volunteers: {snapshot.total_volunteers}",
            f"Verified Hours: {snapshot.verified_hours}",
            f"Approval Rate: {self._format_rate(snapshot.approval_rate)}",
            f"Attendance Rate: {self._format_rate(snapshot.attendance_rate)}",
            f"Volunteer Retention Rate: {self._format_rate(snapshot.retention_rate)}",
            f"Event Completion Rate: {self._format_rate(snapshot.event_completion_rate)}",
            f"Staffing Efficiency: {self._format_rate(snapshot.staffing_efficiency)}",
            "",
            "Category Performance:",
        ]
        if snapshot.category_performance:
            for row in snapshot.category_performance:
                lines.append(f"  {row.category}: {row.opportunities} opportunities, {row.applications} applications, {row.approved} approved")
        else:
            lines.append("  (no opportunities in this scope)")

        lines.append("")
        lines.append("Monthly Participation (approved applications):")
        if snapshot.monthly_participation:
            for month, count in snapshot.monthly_participation:
                lines.append(f"  {month}: {count}")
        else:
            lines.append("  (no approved applications in this scope)")

        return "\n".join(lines)

    # ---------- volunteer reports ----------

    def opportunities_csv(self, opportunities: list[Opportunity]) -> str:
        """CSV export for a list of opportunities as the caller has already
        filtered/searched them (e.g. Explore Opportunities) - this doesn't
        re-filter anything itself, it just formats what it's given."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            ["Title", "Organization", "Category", "Location", "Event Date", "Start Time", "End Time", "Capacity", "Spots Remaining"]
        )
        for opportunity in opportunities:
            # The organization account could theoretically be deleted after
            # the opportunity was posted, so this is never assumed present.
            organization = self._users.get_by_id(opportunity.organization_user_id)
            # Spots remaining counts only approved applications (pending and
            # waitlisted volunteers haven't actually taken a seat yet), so
            # this can't just be capacity minus len(applications).
            remaining = self._applications.remaining_capacity(opportunity.opportunity_id)
            writer.writerow(
                [
                    opportunity.title,
                    organization.display_name if organization else "Unknown Organization",
                    opportunity.category,
                    opportunity.location,
                    opportunity.event_date,
                    opportunity.start_time,
                    opportunity.end_time,
                    opportunity.capacity,
                    remaining,
                ]
            )
        return buffer.getvalue()

    def volunteer_hours_csv(self, volunteer: User) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["Date", "Opportunity", "Organization", "Category", "Hours", "Verified"])
        for record in sorted(self._attendance.list_for_volunteer(volunteer.user_id), key=lambda r: r.created_at):
            opportunity = self._opportunities.get_by_id(record.opportunity_id)
            organization = self._users.get_by_id(record.organization_user_id)
            writer.writerow(
                [
                    opportunity.event_date if opportunity else "",
                    opportunity.title if opportunity else "",
                    organization.display_name if organization else "",
                    opportunity.category if opportunity else "",
                    record.hours,
                    "Yes" if record.verified else "No",
                ]
            )
        return buffer.getvalue()

    # ---------- helpers ----------

    def _filtered_opportunities(self, organization: User, start_date, end_date, category):
        opportunities = self._opportunities.list_by_organization(organization.user_id)
        if start_date:
            opportunities = [o for o in opportunities if o.event_date >= start_date]
        if end_date:
            opportunities = [o for o in opportunities if o.event_date <= end_date]
        if category:
            opportunities = [o for o in opportunities if o.category == category]
        return opportunities

    @staticmethod
    def _format_rate(value: float | None) -> str:
        if value is None:
            return "Not enough data"
        return f"{round(value * 100)}%"
