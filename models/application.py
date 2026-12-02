"""A volunteer's application to a single opportunity."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from core.enums import ApplicationStatus


@dataclass
class Application:
    application_id: str
    opportunity_id: str
    volunteer_user_id: str
    applied_at: str
    status: ApplicationStatus = ApplicationStatus.PENDING
    decided_at: str | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Application":
        return cls(
            application_id=data["application_id"],
            opportunity_id=data["opportunity_id"],
            volunteer_user_id=data["volunteer_user_id"],
            applied_at=data["applied_at"],
            status=ApplicationStatus(data.get("status", ApplicationStatus.PENDING.value)),
            decided_at=data.get("decided_at"),
        )
