import pytest

from repositories.notification_repository import NotificationRepository
from services.notification_service import NotificationService


@pytest.fixture
def notifications(tmp_path):
    return NotificationService(repository=NotificationRepository(path=str(tmp_path / "notifications.json")))


def test_notify_creates_unread_notification(notifications):
    notification = notifications.notify("user-1", "Application Approved", "You're in!", "application")
    assert not notification.read
    assert notifications.unread_count("user-1") == 1


def test_list_for_user_only_returns_that_users_notifications(notifications):
    notifications.notify("user-1", "Hi", "msg", "application")
    notifications.notify("user-2", "Hi", "msg", "application")
    assert len(notifications.list_for_user("user-1")) == 1
    assert len(notifications.list_for_user("user-2")) == 1


def test_mark_read_updates_unread_count(notifications):
    notification = notifications.notify("user-1", "Hi", "msg", "application")
    assert notifications.unread_count("user-1") == 1
    notifications.mark_read(notification)
    assert notifications.unread_count("user-1") == 0


def test_mark_all_read(notifications):
    notifications.notify("user-1", "A", "a", "application")
    notifications.notify("user-1", "B", "b", "application")
    assert notifications.unread_count("user-1") == 2
    notifications.mark_all_read("user-1")
    assert notifications.unread_count("user-1") == 0


def test_list_sorted_newest_first(notifications):
    notifications.notify("user-1", "First", "a", "application")
    second = notifications.notify("user-1", "Second", "b", "application")
    results = notifications.list_for_user("user-1")
    assert results[0].notification_id == second.notification_id


def test_repository_delete(tmp_path):
    from repositories.notification_repository import NotificationRepository

    repo = NotificationRepository(path=str(tmp_path / "notifications.json"))
    service = NotificationService(repository=repo)
    notification = service.notify("user-1", "Hi", "msg", "application")
    assert len(repo.list_for_user("user-1")) == 1

    repo.delete(notification.notification_id)
    assert repo.list_for_user("user-1") == []

    # Deleting an id that doesn't exist is a safe no-op.
    repo.delete("not-a-real-id")
