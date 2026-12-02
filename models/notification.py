"""An in-app notification for one user (new application, a decision on
one of theirs, an upcoming event, a waitlist promotion, verified hours)."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class Notification:
    notification_id: str
    user_id: str
    title: str
    message: str
    created_at: str
    category: str
    read: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Notification":
        return cls(
            notification_id=data["notification_id"],
            user_id=data["user_id"],
            title=data["title"],
            message=data["message"],
            created_at=data["created_at"],
            category=data["category"],
            read=data.get("read", False),
        )
