"""A volunteer opportunity published by an organization.

Full opportunity management (search/filter/favorites) is Phase 4 - this
model is introduced now, a phase early, because Phase 3's dashboards need
real published records to compute their statistics from.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from core.enums import OpportunityStatus


@dataclass
class Opportunity:
    opportunity_id: str
    organization_user_id: str
    title: str
    description: str
    category: str
    location: str
    event_date: str  # ISO date, "YYYY-MM-DD"
    start_time: str  # "HH:MM", 24-hour
    end_time: str  # "HH:MM", 24-hour
    capacity: int
    created_at: str
    required_skills: list[str] = field(default_factory=list)
    min_age: int | None = None
    special_instructions: str = ""
    application_deadline: str = ""  # ISO date, optional
    status: OpportunityStatus = OpportunityStatus.DRAFT

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Opportunity":
        return cls(
            opportunity_id=data["opportunity_id"],
            organization_user_id=data["organization_user_id"],
            title=data["title"],
            description=data["description"],
            category=data["category"],
            location=data["location"],
            event_date=data["event_date"],
            start_time=data["start_time"],
            end_time=data["end_time"],
            capacity=data["capacity"],
            created_at=data["created_at"],
            required_skills=data.get("required_skills", []),
            min_age=data.get("min_age"),
            special_instructions=data.get("special_instructions", ""),
            application_deadline=data.get("application_deadline", ""),
            status=OpportunityStatus(data.get("status", OpportunityStatus.DRAFT.value)),
        )
