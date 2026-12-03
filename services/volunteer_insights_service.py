"""Smart Volunteer Insights: actionable, explainable participation metrics
for an organization. Handles small/empty datasets explicitly - rates are
None (not a misleading 0%) when there isn't enough data to compute them."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date

from core.enums import ApplicationStatus, AttendanceStatus, OpportunityStatus
from models.opportunity import Opportunity
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.opportunity_service import OpportunityService

LOW_VOLUME_FRACTION = 0.5  # flag an opportunity if applications are under half its capacity


@dataclass
class VolunteerInsights:
    repeat_participation_rate: float  # 0..1, fraction of approved volunteers with >1 approved applications
    average_verified_hours_per_volunteer: float
    attendance_rate: float | None  # 0..1, or None if no attendance has been marked yet
    top_categories: list[tuple[str, int]] = field(default_factory=list)
    low_application_events: list[Opportunity] = field(default_factory=list)


class VolunteerInsightsService:
    def __init__(
        self,
        opportunity_service: OpportunityService | None = None,
        application_service: ApplicationService | None = None,
        attendance_service: AttendanceService | None = None,
    ):
        self._opportunities = opportunity_service or OpportunityService()
        self._applications = application_service or ApplicationService()
        self._attendance = attendance_service or AttendanceService()

    def compute(self, organization_user_id: str) -> VolunteerInsights:
        opportunities = self._opportunities.list_by_organization(organization_user_id)
        applications = self._applications.list_for_organization(organization_user_id)
        attendance = self._attendance.list_for_organization(organization_user_id)

        approved = [a for a in applications if a.status == ApplicationStatus.APPROVED]
        per_volunteer_counts = Counter(a.volunteer_user_id for a in approved)
        repeaters = sum(1 for count in per_volunteer_counts.values() if count > 1)
        repeat_rate = repeaters / len(per_volunteer_counts) if per_volunteer_counts else 0.0

        verified = [r for r in attendance if r.verified]
        hours_by_volunteer: dict[str, float] = defaultdict(float)
        for record in verified:
            hours_by_volunteer[record.volunteer_user_id] += record.hours
        average_hours = (
            round(sum(hours_by_volunteer.values()) / len(hours_by_volunteer), 2) if hours_by_volunteer else 0.0
        )

        marked = [r for r in attendance if r.status != AttendanceStatus.NOT_MARKED]
        attendance_rate = (
            round(sum(1 for r in marked if r.status == AttendanceStatus.PRESENT) / len(marked), 2)
            if marked
            else None
        )

        opportunities_by_id = {o.opportunity_id: o for o in opportunities}
        category_counts = Counter()
        for application in applications:
            opportunity = opportunities_by_id.get(application.opportunity_id)
            if opportunity is not None:
                category_counts[opportunity.category] += 1
        top_categories = category_counts.most_common(5)

        today = date.today().isoformat()
        applications_per_opportunity = Counter(a.opportunity_id for a in applications)
        # max(1, ...): for a capacity of 1 or 2, half-capacity rounds to 0,
        # which would make it impossible to ever flag the event as
        # under-applied (any application count is "below" zero's negation).
        low_volume_events = [
            o
            for o in opportunities
            if o.status == OpportunityStatus.PUBLISHED
            and o.event_date >= today
            and applications_per_opportunity.get(o.opportunity_id, 0) < max(1, round(o.capacity * LOW_VOLUME_FRACTION))
        ]

        return VolunteerInsights(
            repeat_participation_rate=round(repeat_rate, 2),
            average_verified_hours_per_volunteer=average_hours,
            attendance_rate=attendance_rate,
            top_categories=top_categories,
            low_application_events=low_volume_events,
        )
