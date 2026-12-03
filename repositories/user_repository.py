"""JSON-backed repository for User records.

Stores data/users.json as {user_id: user_dict}. This is the only module
that touches that file directly - services and UI go through here so the
storage format can change without rippling through the app.
"""

import os
import uuid

from core.atomic_io import CorruptedFileQuarantined, read_json, write_json_atomic
from core.paths import app_data_dir
from models.user import User

DATA_DIR = app_data_dir()
USERS_FILE = os.path.join(DATA_DIR, "users.json")


class UserRepository:
    def __init__(self, path: str = USERS_FILE):
        self._path = path

    def _load_raw(self) -> dict:
        try:
            return read_json(self._path, {})
        except CorruptedFileQuarantined:
            # The bad file has been preserved alongside the fresh empty one;
            # callers just see an empty store and the app keeps working.
            return read_json(self._path, {})

    def all(self) -> list[User]:
        return [User.from_dict(record) for record in self._load_raw().values()]

    def get_by_id(self, user_id: str) -> User | None:
        record = self._load_raw().get(user_id)
        return User.from_dict(record) if record else None

    def get_by_email(self, email: str) -> User | None:
        email = email.strip().lower()
        for record in self._load_raw().values():
            if record.get("email") == email:
                return User.from_dict(record)
        return None

    def email_exists(self, email: str) -> bool:
        return self.get_by_email(email) is not None

    def add(self, user: User) -> None:
        # Every write loads the whole dict and rewrites the whole file -
        # simple and safe (atomic_io handles the actual crash-safety), and
        # fine at this project's scale; it would need to change for a
        # dataset too large to hold in memory.
        raw = self._load_raw()
        raw[user.user_id] = user.to_dict()
        write_json_atomic(self._path, raw)

    def update(self, user: User) -> None:
        raw = self._load_raw()
        if user.user_id not in raw:
            raise KeyError(f"No user with id {user.user_id}")
        raw[user.user_id] = user.to_dict()
        write_json_atomic(self._path, raw)

    def delete(self, user_id: str) -> None:
        # Deleting an id that isn't there is a silent no-op, not an error -
        # callers never need to check existence first.
        raw = self._load_raw()
        if raw.pop(user_id, None) is not None:
            write_json_atomic(self._path, raw)

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex
