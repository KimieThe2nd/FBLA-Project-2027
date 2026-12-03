"""ImpactMatch: an explainable, rule-based opportunity recommendation
engine for volunteers. This is NOT machine learning - it's a weighted sum
over five factors, documented below, so every score can be explained to
the volunteer with "Why This Match?"

Weights (sum to 100, tune here if the scoring feels off):
    category match      35  - opportunity.category is one of the volunteer's preferred_categories
    skill overlap        25  - fraction of the opportunity's required_skills the volunteer has
                               (full credit if the opportunity requires no specific skills)
    interest overlap     20  - any of the volunteer's interests appears in the opportunity's
                               title/description/category
    availability match   10  - the opportunity's weekday appears in the volunteer's availability
    location match       10  - the volunteer's location and the opportunity's location share text

Eligibility is checked separately from preference: an opportunity with a
minimum age the volunteer doesn't meet is excluded from recommendations
entirely, rather than being shown with a misleadingly high score.
"""

from dataclasses import dataclass, field
from datetime import datetime

from models.opportunity import Opportunity
from models.user import User
from services.opportunity_service import OpportunityService

WEIGHTS = {
    "category": 35,
    "skills": 25,
    "interests": 20,
    "availability": 10,
    "location": 10,
}


@dataclass
class MatchResult:
    opportunity: Opportunity
    score: int
    reasons: list[str] = field(default_factory=list)
    eligible: bool = True
    ineligible_reason: str | None = None


class ImpactMatchService:
    def __init__(self, opportunity_service: OpportunityService | None = None):
        self._opportunities = opportunity_service or OpportunityService()

    def score(self, volunteer: User, opportunity: Opportunity) -> MatchResult:
        profile = volunteer.volunteer_profile
        if profile is None:
            return MatchResult(opportunity, 0, ["No volunteer profile on file."], eligible=True)

        eligible = True
        ineligible_reason = None
        if opportunity.min_age is not None and profile.age is not None and profile.age < opportunity.min_age:
            eligible = False
            ineligible_reason = f"Requires a minimum age of {opportunity.min_age}."

        total = 0
        reasons: list[str] = []

        if opportunity.category and opportunity.category in profile.preferred_categories:
            total += WEIGHTS["category"]
            reasons.append(f'Matches your preferred category: "{opportunity.category}".')

        if opportunity.required_skills:
            volunteer_skills = {s.lower() for s in profile.skills}
            required = {s.lower() for s in opportunity.required_skills}
            overlap = volunteer_skills & required
            if overlap:
                points = round(WEIGHTS["skills"] * (len(overlap) / len(required)))
                total += points
                reasons.append(f"You have {len(overlap)} of {len(required)} required skills.")
        else:
            total += WEIGHTS["skills"]
            reasons.append("No specific skills required.")

        searchable_text = f"{opportunity.title} {opportunity.description} {opportunity.category}".lower()
        matched_interests = [i for i in profile.interests if i.lower() in searchable_text]
        if matched_interests:
            total += WEIGHTS["interests"]
            reasons.append(f"Matches your interest in {', '.join(matched_interests)}.")

        try:
            weekday_name = datetime.strptime(opportunity.event_date, "%Y-%m-%d").strftime("%A")
        except ValueError:
            weekday_name = ""
        availability_text = " ".join(profile.availability).lower()
        if weekday_name and (weekday_name.lower() in availability_text or "any day" in availability_text):
            total += WEIGHTS["availability"]
            reasons.append(f"You're available on {weekday_name}s.")

        if profile.location and opportunity.location and (
            profile.location.lower() in opportunity.location.lower()
            or opportunity.location.lower() in profile.location.lower()
        ):
            total += WEIGHTS["location"]
            reasons.append(f"Close to your listed location: {opportunity.location}.")

        if not reasons:
            reasons.append(
                "No strong overlap with your profile yet - add interests, skills, availability, or "
                "preferred categories for better matches."
            )

        # Weights sum to 100 by design, but the skills category awards
        # rounded partial credit - capping here is a defensive guard
        # against rounding ever pushing the total just over 100.
        return MatchResult(opportunity, min(100, total), reasons, eligible, ineligible_reason)

    def recommended_for(self, volunteer: User, limit: int = 5) -> list[MatchResult]:
        if volunteer.volunteer_profile is None:
            return []
        results = [self.score(volunteer, o) for o in self._opportunities.list_published()]
        eligible_results = [r for r in results if r.eligible]
        eligible_results.sort(key=lambda r: r.score, reverse=True)
        return eligible_results[:limit]
