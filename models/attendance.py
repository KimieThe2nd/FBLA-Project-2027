"""One attendance/hours record per approved Application. Hours are derived
from the opportunity's scheduled start/end time (there's no manual
check-in/out time editor yet - see DEVELOPMENT_PROGRESS.md), which keeps
durations always valid since they're validated when the opportunity is
created."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from core.enums import AttendanceStatus


@dataclass
class AttendanceRecord:
    attendance_id: str
    application_id: str
    opportunity_id: str
    volunteer_user_id: str
    organization_user_id: str
    created_at: str
    status: AttendanceStatus = AttendanceStatus.NOT_MARKED
    check_in_time: str | None = None
    check_out_time: str | None = None
    hours: float = 0.0
    verified: bool = False
    verified_at: str | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "AttendanceRecord":
        return cls(
            attendance_id=data["attendance_id"],
            application_id=data["application_id"],
            opportunity_id=data["opportunity_id"],
            volunteer_user_id=data["volunteer_user_id"],
            organization_user_id=data["organization_user_id"],
            created_at=data["created_at"],
            status=AttendanceStatus(data.get("status", AttendanceStatus.NOT_MARKED.value)),
            check_in_time=data.get("check_in_time"),
            check_out_time=data.get("check_out_time"),
            hours=data.get("hours", 0.0),
            verified=data.get("verified", False),
            verified_at=data.get("verified_at"),
        )
