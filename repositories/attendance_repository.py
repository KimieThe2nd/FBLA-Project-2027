"""JSON-backed repository for AttendanceRecord records
(data/attendance.json, keyed by attendance_id)."""

import os
import uuid

from core.atomic_io import CorruptedFileQuarantined, read_json, write_json_atomic
from core.paths import app_data_dir
from models.attendance import AttendanceRecord

DATA_DIR = app_data_dir()
ATTENDANCE_FILE = os.path.join(DATA_DIR, "attendance.json")


class AttendanceRepository:
    def __init__(self, path: str = ATTENDANCE_FILE):
        self._path = path

    def _load_raw(self) -> dict:
        try:
            return read_json(self._path, {})
        except CorruptedFileQuarantined:
            return read_json(self._path, {})

    def all(self) -> list[AttendanceRecord]:
        return [AttendanceRecord.from_dict(record) for record in self._load_raw().values()]

    def get_by_id(self, attendance_id: str) -> AttendanceRecord | None:
        record = self._load_raw().get(attendance_id)
        return AttendanceRecord.from_dict(record) if record else None

    def get_by_application(self, application_id: str) -> AttendanceRecord | None:
        # Assumes at most one attendance record per application (enforced by
        # AttendanceService, which only ever creates one when marking
        # presence) - this returns the first match without deduplicating.
        for record in self.all():
            if record.application_id == application_id:
                return record
        return None

    def list_by_volunteer(self, volunteer_user_id: str) -> list[AttendanceRecord]:
        return [r for r in self.all() if r.volunteer_user_id == volunteer_user_id]

    def list_by_organization(self, organization_user_id: str) -> list[AttendanceRecord]:
        return [r for r in self.all() if r.organization_user_id == organization_user_id]

    def add(self, record: AttendanceRecord) -> None:
        raw = self._load_raw()
        raw[record.attendance_id] = record.to_dict()
        write_json_atomic(self._path, raw)

    def update(self, record: AttendanceRecord) -> None:
        raw = self._load_raw()
        if record.attendance_id not in raw:
            raise KeyError(f"No attendance record with id {record.attendance_id}")
        raw[record.attendance_id] = record.to_dict()
        write_json_atomic(self._path, raw)

    def delete(self, attendance_id: str) -> None:
        raw = self._load_raw()
        if raw.pop(attendance_id, None) is not None:
            write_json_atomic(self._path, raw)

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex
