"""Atomic, crash-safe JSON file I/O.

Every write goes to a temporary file in the same directory and is then
moved into place with os.replace(), which is atomic on both Windows and
POSIX. A reader never observes a partially written file, and a crash mid-write
leaves the original file untouched.
"""

import json
import os
import tempfile
import time
from typing import Any


class CorruptedFileQuarantined(Exception):
    """Raised by quarantine_corrupted() so callers can log what happened."""

    def __init__(self, original_path: str, quarantine_path: str):
        self.original_path = original_path
        self.quarantine_path = quarantine_path
        super().__init__(f"Quarantined unreadable file {original_path} -> {quarantine_path}")


def read_json(path: str, default: Any) -> Any:
    """Read JSON from path, creating it with `default` if missing.

    If the file exists but isn't valid JSON, it is quarantined (renamed,
    never deleted) so no data is silently lost, and `default` is returned.
    """
    if not os.path.exists(path):
        write_json_atomic(path, default)
        return default

    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError, ValueError):
        quarantine_path = f"{path}.corrupted-{int(time.time())}"
        os.replace(path, quarantine_path)
        write_json_atomic(path, default)
        raise CorruptedFileQuarantined(path, quarantine_path)


_REPLACE_RETRY_ATTEMPTS = 8
_REPLACE_RETRY_DELAY_SECONDS = 0.05


def write_json_atomic(path: str, data: Any) -> None:
    """Write `data` as JSON to path atomically.

    On Windows, os.replace() can transiently fail with PermissionError if
    something else (antivirus, a search indexer, or - since this project
    lives in a synced folder - OneDrive) briefly has the destination file
    open right after it's written. That's not data corruption, just a race;
    a few short retries clear it almost immediately without ever risking
    a partially written file (the write always targets a separate temp
    file first).
    """
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)

        for attempt in range(_REPLACE_RETRY_ATTEMPTS):
            try:
                os.replace(tmp_path, path)
                break
            except PermissionError:
                if attempt == _REPLACE_RETRY_ATTEMPTS - 1:
                    raise
                time.sleep(_REPLACE_RETRY_DELAY_SECONDS)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
