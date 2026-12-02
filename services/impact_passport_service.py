"""Impact Passport: a volunteer's service portfolio, built entirely from
verified attendance records. Only verified records ever appear here -
pending/unverified hours are intentionally excluded, since a passport is
meant to be a trustworthy record a volunteer could show someone else."""

from dataclasses import dataclass, field

from models.user import User
from repositories.user_repository import UserRepository
from services.achievement_service import Achievement, AchievementService
from services.attendance_service import AttendanceService
from services.opportunity_service import OpportunityService


@dataclass
class TimelineEntry:
    date: str
    title: str
    organization: str
    category: str
    hours: float


@dataclass
class ImpactPassport:
    volunteer_name: str
    total_verified_hours: float
    completed_opportunities: int
    causes_supported: list[str] = field(default_factory=list)
    organizations_assisted: list[str] = field(default_factory=list)
    earned_achievements: list[Achievement] = field(default_factory=list)
    timeline: list[TimelineEntry] = field(default_factory=list)


class ImpactPassportService:
    def __init__(
        self,
        attendance_service: AttendanceService | None = None,
        opportunity_service: OpportunityService | None = None,
        user_repository: UserRepository | None = None,
        achievement_service: AchievementService | None = None,
    ):
        self._attendance = attendance_service or AttendanceService()
        self._opportunities = opportunity_service or OpportunityService()
        self._users = user_repository or UserRepository()
        self._achievements = achievement_service or AchievementService()

    def build(self, volunteer: User) -> ImpactPassport:
        records = [r for r in self._attendance.list_for_volunteer(volunteer.user_id) if r.verified]

        causes: set[str] = set()
        organizations: set[str] = set()
        timeline: list[TimelineEntry] = []

        for record in sorted(records, key=lambda r: r.verified_at or "", reverse=True):
            opportunity = self._opportunities.get_by_id(record.opportunity_id)
            if opportunity is None:
                continue
            causes.add(opportunity.category)

            organization = self._users.get_by_id(record.organization_user_id)
            org_name = organization.display_name if organization else "Unknown Organization"
            organizations.add(org_name)

            timeline.append(
                TimelineEntry(
                    date=opportunity.event_date,
                    title=opportunity.title,
                    organization=org_name,
                    category=opportunity.category,
                    hours=record.hours,
                )
            )

        return ImpactPassport(
            volunteer_name=volunteer.display_name,
            total_verified_hours=round(sum(r.hours for r in records), 2),
            completed_opportunities=len({r.opportunity_id for r in records}),
            causes_supported=sorted(causes),
            organizations_assisted=sorted(organizations),
            earned_achievements=self._achievements.earned_achievements(volunteer.user_id),
            timeline=timeline,
        )

    def export_text(self, passport: ImpactPassport) -> str:
        lines = [
            "SERVESYNC IMPACT PASSPORT",
            "=" * 26,
            f"Volunteer: {passport.volunteer_name}",
            f"Total Verified Hours: {passport.total_verified_hours}",
            f"Completed Opportunities: {passport.completed_opportunities}",
            f"Causes Supported: {', '.join(passport.causes_supported) or 'None yet'}",
            f"Organizations Assisted: {', '.join(passport.organizations_assisted) or 'None yet'}",
            "",
            "Achievements Earned:",
        ]
        if passport.earned_achievements:
            lines.extend(f"  - {a.name}: {a.description}" for a in passport.earned_achievements)
        else:
            lines.append("  (none yet)")

        lines.append("")
        lines.append("Verified Service Timeline:")
        if passport.timeline:
            for entry in passport.timeline:
                lines.append(f"  {entry.date} | {entry.title} ({entry.organization}) | {entry.hours} hours")
        else:
            lines.append("  (no verified service yet)")

        lines.append("")
        lines.append("This report lists only organization-verified service hours.")
        return "\n".join(lines)
