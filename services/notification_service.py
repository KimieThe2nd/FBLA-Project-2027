"""Creates and manages in-app notifications. Called from the application/
attendance services' UI-facing handlers (not from the services themselves,
to keep those focused on business rules) whenever something notification-
worthy happens: a new application, a decision, a waitlist promotion, or
verified hours."""

from datetime import datetime, timezone

from models.notification import Notification
from repositories.notification_repository import NotificationRepository


class NotificationService:
    def __init__(self, repository: NotificationRepository | None = None):
        self._repo = repository or NotificationRepository()

    def notify(self, user_id: str, title: str, message: str, category: str) -> Notification:
        notification = Notification(
            notification_id=NotificationRepository.new_id(),
            user_id=user_id,
            title=title,
            message=message,
            created_at=datetime.now(timezone.utc).isoformat(),
            category=category,
        )
        self._repo.add(notification)
        return notification

    def list_for_user(self, user_id: str) -> list[Notification]:
        return sorted(self._repo.list_for_user(user_id), key=lambda n: n.created_at, reverse=True)

    def unread_count(self, user_id: str) -> int:
        return sum(1 for n in self._repo.list_for_user(user_id) if not n.read)

    def mark_read(self, notification: Notification) -> None:
        notification.read = True
        self._repo.update(notification)

    def mark_all_read(self, user_id: str) -> None:
        for notification in self._repo.list_for_user(user_id):
            if not notification.read:
                notification.read = True
                self._repo.update(notification)
