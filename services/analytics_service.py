"""Advanced analytics for an organization: broader, filterable metrics than
Phase 6's Volunteer Insights, meant for reporting rather than day-to-day
staffing decisions. All numbers are computed from stored records, filtered
to a date range and/or category when the caller asks for one; rates are
None (not a misleading 0%) when there's no data to compute them from."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date

from core.enums import ApplicationStatus, AttendanceStatus, OpportunityStatus
from models.opportunity import Opportunity
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.opportunity_service import OpportunityService


@dataclass
class CategoryPerformance:
    category: str
    opportunities: int
    applications: int
    approved: int


@dataclass
class AnalyticsSnapshot:
    total_opportunities: int
    total_volunteers: int
    verified_hours: float
    approval_rate: float | None  # approved / (approved + rejected)
    attendance_rate: float | None  # present / (present + absent)
    retention_rate: float | None  # fraction of volunteers approved in >1 distinct month
    event_completion_rate: float | None  # past published events with at least one present record
    staffing_efficiency: float  # average approved/capacity across in-scope opportunities
    monthly_participation: list[tuple[str, int]] = field(default_factory=list)  # ("2027-05", count)
    category_performance: list[CategoryPerformance] = field(default_factory=list)
    status_breakdown: dict[str, int] = field(default_factory=dict)  # application status -> count


class AnalyticsService:
    def __init__(
        self,
        opportunity_service: OpportunityService | None = None,
        application_service: ApplicationService | None = None,
        attendance_service: AttendanceService | None = None,
    ):
        self._opportunities = opportunity_service or OpportunityService()
        self._applications = application_service or ApplicationService()
        self._attendance = attendance_service or AttendanceService()

    def compute(
        self,
        organization_user_id: str,
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
    ) -> AnalyticsSnapshot:
        opportunities = self._filter_opportunities(
            self._opportunities.list_by_organization(organization_user_id), start_date, end_date, category
        )
        opportunity_ids = {o.opportunity_id for o in opportunities}

        applications = [a for a in self._applications.list_for_organization(organization_user_id) if a.opportunity_id in opportunity_ids]
        attendance = [r for r in self._attendance.list_for_organization(organization_user_id) if r.opportunity_id in opportunity_ids]

        approved_applications = [a for a in applications if a.status == ApplicationStatus.APPROVED]
        rejected_applications = [a for a in applications if a.status == ApplicationStatus.REJECTED]
        decided = len(approved_applications) + len(rejected_applications)
        approval_rate = round(len(approved_applications) / decided, 2) if decided else None

        present = sum(1 for r in attendance if r.status == AttendanceStatus.PRESENT)
        absent = sum(1 for r in attendance if r.status == AttendanceStatus.ABSENT)
        attendance_rate = round(present / (present + absent), 2) if (present + absent) else None

        verified_hours = round(sum(r.hours for r in attendance if r.verified), 2)
        total_volunteers = len({a.volunteer_user_id for a in approved_applications})

        opportunity_by_id = {o.opportunity_id: o for o in opportunities}
        retention_rate = self._retention_rate(approved_applications, opportunity_by_id)
        event_completion_rate = self._event_completion_rate(opportunities, attendance)
        staffing_efficiency = self._staffing_efficiency(opportunities, approved_applications)
        monthly_participation = self._monthly_participation(approved_applications)
        category_performance = self._category_performance(opportunities, applications, approved_applications)
        status_breakdown = dict(Counter(a.status.value for a in applications))

        return AnalyticsSnapshot(
            total_opportunities=len(opportunities),
            total_volunteers=total_volunteers,
            verified_hours=verified_hours,
            approval_rate=approval_rate,
            attendance_rate=attendance_rate,
            retention_rate=retention_rate,
            event_completion_rate=event_completion_rate,
            staffing_efficiency=staffing_efficiency,
            monthly_participation=monthly_participation,
            category_performance=category_performance,
            status_breakdown=status_breakdown,
        )

    def _filter_opportunities(
        self, opportunities: list[Opportunity], start_date: str | None, end_date: str | None, category: str | None
    ) -> list[Opportunity]:
        result = opportunities
        if start_date:
            result = [o for o in result if o.event_date >= start_date]
        if end_date:
            result = [o for o in result if o.event_date <= end_date]
        if category:
            result = [o for o in result if o.category == category]
        return result

    def _retention_rate(self, approved_applications, opportunity_by_id) -> float | None:
        """Fraction of volunteers approved for events in more than one
        distinct calendar month - i.e. who came back, not just applied
        twice for the same event's sitting."""
        months_by_volunteer: dict[str, set[str]] = defaultdict(set)
        for application in approved_applications:
            opportunity = opportunity_by_id.get(application.opportunity_id)
            if opportunity is None:
                continue
            months_by_volunteer[application.volunteer_user_id].add(opportunity.event_date[:7])
        if not months_by_volunteer:
            return None
        returning = sum(1 for months in months_by_volunteer.values() if len(months) > 1)
        return round(returning / len(months_by_volunteer), 2)

    def _event_completion_rate(self, opportunities, attendance) -> float | None:
        today = date.today().isoformat()
        # Only past, published events count - a draft or cancelled event was
        # never meant to happen, and a future event hasn't had the chance to.
        past_published = [o for o in opportunities if o.status == OpportunityStatus.PUBLISHED and o.event_date < today]
        if not past_published:
            return None
        opportunities_with_presence = {r.opportunity_id for r in attendance if r.status == AttendanceStatus.PRESENT}
        completed = sum(1 for o in past_published if o.opportunity_id in opportunities_with_presence)
        return round(completed / len(past_published), 2)

    def _staffing_efficiency(self, opportunities, approved_applications) -> float:
        relevant = [o for o in opportunities if o.status != OpportunityStatus.CANCELLED]
        if not relevant:
            return 0.0
        approved_by_opportunity = Counter(a.opportunity_id for a in approved_applications)
        # Capped at 1.0: an opportunity that somehow ended up over capacity
        # (e.g. capacity was lowered after approvals) shouldn't be able to
        # drag the average above 100% "efficient".
        fill_rates = [min(1.0, approved_by_opportunity.get(o.opportunity_id, 0) / o.capacity) for o in relevant]
        return round(sum(fill_rates) / len(fill_rates), 2)

    def _monthly_participation(self, approved_applications) -> list[tuple[str, int]]:
        counts = Counter(a.applied_at[:7] for a in approved_applications)
        return sorted(counts.items())

    def _category_performance(self, opportunities, applications, approved_applications) -> list[CategoryPerformance]:
        opportunities_by_category = Counter(o.category for o in opportunities)
        opportunity_category = {o.opportunity_id: o.category for o in opportunities}

        applications_by_category = Counter(opportunity_category.get(a.opportunity_id, "") for a in applications)
        approved_by_category = Counter(opportunity_category.get(a.opportunity_id, "") for a in approved_applications)

        categories = sorted(opportunities_by_category.keys())
        return [
            CategoryPerformance(
                category=category,
                opportunities=opportunities_by_category[category],
                applications=applications_by_category.get(category, 0),
                approved=approved_by_category.get(category, 0),
            )
            for category in categories
        ]
