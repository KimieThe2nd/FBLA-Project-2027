"""JSON-backed repository for Application records (data/applications.json,
keyed by application_id)."""

import os
import uuid

from core.atomic_io import CorruptedFileQuarantined, read_json, write_json_atomic
from core.enums import ApplicationStatus
from core.paths import app_data_dir
from models.application import Application

DATA_DIR = app_data_dir()
APPLICATIONS_FILE = os.path.join(DATA_DIR, "applications.json")

# Rejected/withdrawn are deliberately excluded: a volunteer who withdrew or
# was turned down can apply again, so those statuses never block a new one.
_ACTIVE_STATUSES = (ApplicationStatus.PENDING, ApplicationStatus.APPROVED, ApplicationStatus.WAITLISTED)


class ApplicationRepository:
    def __init__(self, path: str = APPLICATIONS_FILE):
        self._path = path

    def _load_raw(self) -> dict:
        try:
            return read_json(self._path, {})
        except CorruptedFileQuarantined:
            return read_json(self._path, {})

    def all(self) -> list[Application]:
        return [Application.from_dict(record) for record in self._load_raw().values()]

    def get_by_id(self, application_id: str) -> Application | None:
        record = self._load_raw().get(application_id)
        return Application.from_dict(record) if record else None

    def list_by_volunteer(self, volunteer_user_id: str) -> list[Application]:
        return [a for a in self.all() if a.volunteer_user_id == volunteer_user_id]

    def list_by_opportunity(self, opportunity_id: str) -> list[Application]:
        return [a for a in self.all() if a.opportunity_id == opportunity_id]

    def has_active_application(self, opportunity_id: str, volunteer_user_id: str) -> bool:
        return any(
            a.opportunity_id == opportunity_id
            and a.volunteer_user_id == volunteer_user_id
            and a.status in _ACTIVE_STATUSES
            for a in self.all()
        )

    def count_approved(self, opportunity_id: str) -> int:
        return sum(
            1
            for a in self.all()
            if a.opportunity_id == opportunity_id and a.status == ApplicationStatus.APPROVED
        )

    def add(self, application: Application) -> None:
        raw = self._load_raw()
        raw[application.application_id] = application.to_dict()
        write_json_atomic(self._path, raw)

    def update(self, application: Application) -> None:
        raw = self._load_raw()
        if application.application_id not in raw:
            raise KeyError(f"No application with id {application.application_id}")
        raw[application.application_id] = application.to_dict()
        write_json_atomic(self._path, raw)

    def delete(self, application_id: str) -> None:
        raw = self._load_raw()
        if raw.pop(application_id, None) is not None:
            write_json_atomic(self._path, raw)

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex
