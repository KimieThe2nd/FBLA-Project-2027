"""Mission Milestones: achievements computed from real verified attendance
records only - never awarded randomly or for unverified hours."""

from dataclasses import dataclass
from datetime import datetime

from core.enums import AttendanceStatus
from repositories.attendance_repository import AttendanceRepository
from repositories.opportunity_repository import OpportunityRepository


@dataclass(frozen=True)
class Achievement:
    key: str
    name: str
    description: str


ACHIEVEMENTS: tuple[Achievement, ...] = (
    Achievement("first_step", "First Step", "Complete your first verified volunteer event."),
    Achievement("community_builder", "Community Builder", "Complete five verified volunteer events."),
    Achievement("ten_hour_impact", "Ten-Hour Impact", "Reach ten verified volunteer hours."),
    Achievement("helping_hand", "Helping Hand", "Volunteer in three different cause categories."),
    Achievement("consistency_champion", "Consistency Champion", "Have verified hours in at least three different weeks."),
)


class AchievementService:
    def __init__(
        self,
        attendance_repository: AttendanceRepository | None = None,
        opportunity_repository: OpportunityRepository | None = None,
    ):
        self._attendance = attendance_repository or AttendanceRepository()
        self._opportunities = opportunity_repository or OpportunityRepository()

    def earned_keys(self, volunteer_user_id: str) -> set[str]:
        records = [r for r in self._attendance.list_by_volunteer(volunteer_user_id) if r.verified]
        if not records:
            return set()

        completed_opportunity_ids = {r.opportunity_id for r in records}
        total_hours = sum(r.hours for r in records)

        categories = set()
        weeks = set()
        for record in records:
            opportunity = self._opportunities.get_by_id(record.opportunity_id)
            if opportunity is not None:
                categories.add(opportunity.category)
            if record.verified_at:
                try:
                    verified_dt = datetime.fromisoformat(record.verified_at)
                    # (iso_year, iso_week), not just the week number - week 1
                    # of two different years would otherwise collide and
                    # under-count distinct weeks near a year boundary.
                    iso = verified_dt.isocalendar()
                    weeks.add((iso[0], iso[1]))
                except ValueError:
                    pass

        earned = set()
        if len(completed_opportunity_ids) >= 1:
            earned.add("first_step")
        if len(completed_opportunity_ids) >= 5:
            earned.add("community_builder")
        if total_hours >= 10:
            earned.add("ten_hour_impact")
        if len(categories) >= 3:
            earned.add("helping_hand")
        if len(weeks) >= 3:
            earned.add("consistency_champion")
        return earned

    def earned_achievements(self, volunteer_user_id: str) -> list[Achievement]:
        keys = self.earned_keys(volunteer_user_id)
        return [a for a in ACHIEVEMENTS if a.key in keys]

    @staticmethod
    def all_achievements() -> tuple[Achievement, ...]:
        return ACHIEVEMENTS
