"""
JSON-backed storage for user accounts.

Accounts are stored in data/users.json as a dict keyed by lowercased email:
    {
        "person@example.com": {
            "name": "...",
            "email": "person@example.com",
            "account_type": "volunteer" | "org_admin",
            "password_hash": "...",
            "salt": "..."
        }
    }
"""

import json
import os
import time

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(DATA_DIR, "users.json")


def _quarantine_corrupted_file() -> None:
    """Rename an unreadable users.json instead of deleting it, so no
    existing account data is silently lost."""
    if os.path.exists(USERS_FILE):
        backup_path = f"{USERS_FILE}.corrupted-{int(time.time())}"
        os.replace(USERS_FILE, backup_path)


def load_users() -> dict:
    """Load all user accounts, creating the storage file if needed.

    If the file exists but cannot be parsed as valid JSON, it is quarantined
    (renamed) rather than overwritten, and an empty account dict is returned.
    """
    if not os.path.exists(USERS_FILE):
        save_users({})
        return {}

    try:
        with open(USERS_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("users.json does not contain an object")
        return data
    except (json.JSONDecodeError, ValueError, OSError):
        _quarantine_corrupted_file()
        save_users({})
        return {}


def save_users(users: dict) -> None:
    """Persist the full account dict back to disk."""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as fh:
        json.dump(users, fh, indent=2)
