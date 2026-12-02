"""JSON-backed repository for Opportunity records (data/opportunities.json,
keyed by opportunity_id)."""

import os
import uuid

from core.atomic_io import CorruptedFileQuarantined, read_json, write_json_atomic
from core.enums import OpportunityStatus
from core.paths import app_data_dir
from models.opportunity import Opportunity

DATA_DIR = app_data_dir()
OPPORTUNITIES_FILE = os.path.join(DATA_DIR, "opportunities.json")


class OpportunityRepository:
    def __init__(self, path: str = OPPORTUNITIES_FILE):
        self._path = path

    def _load_raw(self) -> dict:
        try:
            return read_json(self._path, {})
        except CorruptedFileQuarantined:
            return read_json(self._path, {})

    def all(self) -> list[Opportunity]:
        return [Opportunity.from_dict(record) for record in self._load_raw().values()]

    def get_by_id(self, opportunity_id: str) -> Opportunity | None:
        record = self._load_raw().get(opportunity_id)
        return Opportunity.from_dict(record) if record else None

    def list_by_organization(self, organization_user_id: str) -> list[Opportunity]:
        return [o for o in self.all() if o.organization_user_id == organization_user_id]

    def list_published(self) -> list[Opportunity]:
        return [o for o in self.all() if o.status == OpportunityStatus.PUBLISHED]

    def add(self, opportunity: Opportunity) -> None:
        raw = self._load_raw()
        raw[opportunity.opportunity_id] = opportunity.to_dict()
        write_json_atomic(self._path, raw)

    def update(self, opportunity: Opportunity) -> None:
        raw = self._load_raw()
        if opportunity.opportunity_id not in raw:
            raise KeyError(f"No opportunity with id {opportunity.opportunity_id}")
        raw[opportunity.opportunity_id] = opportunity.to_dict()
        write_json_atomic(self._path, raw)

    def delete(self, opportunity_id: str) -> None:
        raw = self._load_raw()
        if raw.pop(opportunity_id, None) is not None:
            write_json_atomic(self._path, raw)

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex
