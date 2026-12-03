"""Stores lightweight app-wide preferences (theme, which roles have seen
the onboarding walkthrough) separately from account data, so they persist
across sessions without requiring a logged-in user."""

import os

from core.atomic_io import read_json, write_json_atomic
from core.enums import AccountType, Theme
from core.paths import app_data_dir

DATA_DIR = app_data_dir()
PREFERENCES_FILE = os.path.join(DATA_DIR, "preferences.json")

_DEFAULTS = {"theme": Theme.LIGHT.value, "onboarding_seen": {}, "reduced_motion": False, "show_toasts": True}


class PreferencesService:
    def __init__(self, path: str = PREFERENCES_FILE):
        self._path = path

    def get_theme(self) -> Theme:
        data = read_json(self._path, dict(_DEFAULTS))
        try:
            return Theme(data.get("theme", Theme.LIGHT.value))
        except ValueError:
            return Theme.LIGHT

    def set_theme(self, theme: Theme) -> None:
        # Every setter here reads the whole file, changes one key, and
        # writes the whole file back - there's no in-memory cache, so each
        # setting's own change never clobbers a different setting someone
        # else just saved to the same file.
        data = read_json(self._path, dict(_DEFAULTS))
        data["theme"] = theme.value
        write_json_atomic(self._path, data)

    def has_seen_onboarding(self, role: AccountType) -> bool:
        data = read_json(self._path, dict(_DEFAULTS))
        return bool(data.get("onboarding_seen", {}).get(role.value, False))

    def mark_onboarding_seen(self, role: AccountType) -> None:
        data = read_json(self._path, dict(_DEFAULTS))
        data.setdefault("onboarding_seen", {})[role.value] = True
        write_json_atomic(self._path, data)

    def get_reduced_motion(self) -> bool:
        data = read_json(self._path, dict(_DEFAULTS))
        return bool(data.get("reduced_motion", False))

    def set_reduced_motion(self, reduced: bool) -> None:
        data = read_json(self._path, dict(_DEFAULTS))
        data["reduced_motion"] = reduced
        write_json_atomic(self._path, data)

    def get_show_toasts(self) -> bool:
        data = read_json(self._path, dict(_DEFAULTS))
        return bool(data.get("show_toasts", True))

    def set_show_toasts(self, show: bool) -> None:
        data = read_json(self._path, dict(_DEFAULTS))
        data["show_toasts"] = show
        write_json_atomic(self._path, data)
