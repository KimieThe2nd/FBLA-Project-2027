"""JSON-backed repository for Notification records
(data/notifications.json, keyed by notification_id)."""

import os
import uuid

from core.atomic_io import CorruptedFileQuarantined, read_json, write_json_atomic
from core.paths import app_data_dir
from models.notification import Notification

DATA_DIR = app_data_dir()
NOTIFICATIONS_FILE = os.path.join(DATA_DIR, "notifications.json")


class NotificationRepository:
    def __init__(self, path: str = NOTIFICATIONS_FILE):
        self._path = path

    def _load_raw(self) -> dict:
        try:
            return read_json(self._path, {})
        except CorruptedFileQuarantined:
            return read_json(self._path, {})

    def list_for_user(self, user_id: str) -> list[Notification]:
        return [Notification.from_dict(r) for r in self._load_raw().values() if r.get("user_id") == user_id]

    def add(self, notification: Notification) -> None:
        raw = self._load_raw()
        raw[notification.notification_id] = notification.to_dict()
        write_json_atomic(self._path, raw)

    def update(self, notification: Notification) -> None:
        raw = self._load_raw()
        if notification.notification_id not in raw:
            raise KeyError(f"No notification with id {notification.notification_id}")
        raw[notification.notification_id] = notification.to_dict()
        write_json_atomic(self._path, raw)

    def delete(self, notification_id: str) -> None:
        raw = self._load_raw()
        if raw.pop(notification_id, None) is not None:
            write_json_atomic(self._path, raw)

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex
