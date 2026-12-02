"""Community Pulse: an explainable understaffing-priority score for
organizations, over their own published, upcoming, not-yet-full
opportunities.

priority_score (0-100) = round(100 * (0.6 * vacancy_rate + 0.4 * urgency))
    vacancy_rate = remaining_capacity / capacity                 (0..1)
    urgency      = max(0, 1 - days_until_event / 14)             (0..1, maxed out inside two weeks)

High >= 66, Medium >= 33, else Low. These weights and the 14-day urgency
window are tunable constants below, not a black box.
"""

from dataclasses import dataclass
from datetime import date, datetime

from core.enums import OpportunityStatus
from models.opportunity import Opportunity
from services.application_service import ApplicationService
from services.opportunity_service import OpportunityService

VACANCY_WEIGHT = 0.6
URGENCY_WEIGHT = 0.4
URGENCY_WINDOW_DAYS = 14


@dataclass
class StaffingInsight:
    opportunity: Opportunity
    remaining: int
    days_until_event: int
    priority_score: int
    priority_label: str
    explanation: str


class CommunityPulseService:
    def __init__(
        self,
        opportunity_service: OpportunityService | None = None,
        application_service: ApplicationService | None = None,
    ):
        self._opportunities = opportunity_service or OpportunityService()
        self._applications = application_service or ApplicationService()

    def staffing_insights(self, organization_user_id: str) -> list[StaffingInsight]:
        today = date.today()
        insights: list[StaffingInsight] = []

        for opportunity in self._opportunities.list_by_organization(organization_user_id):
            if opportunity.status != OpportunityStatus.PUBLISHED:
                continue
            try:
                event_day = datetime.strptime(opportunity.event_date, "%Y-%m-%d").date()
            except ValueError:
                continue
            days_until = (event_day - today).days
            if days_until < 0:
                continue

            remaining = self._applications.remaining_capacity(opportunity.opportunity_id)
            if remaining <= 0:
                continue

            vacancy_rate = remaining / opportunity.capacity
            urgency = max(0.0, 1 - days_until / URGENCY_WINDOW_DAYS)
            score = round(100 * (VACANCY_WEIGHT * vacancy_rate + URGENCY_WEIGHT * urgency))
            label = "High" if score >= 66 else "Medium" if score >= 33 else "Low"

            explanation = (
                f'Needs {remaining} more volunteer{"s" if remaining != 1 else ""} and starts in '
                f'{days_until} day{"s" if days_until != 1 else ""}.'
            )
            insights.append(StaffingInsight(opportunity, remaining, days_until, score, label, explanation))

        insights.sort(key=lambda i: i.priority_score, reverse=True)
        return insights
