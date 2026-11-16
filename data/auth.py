"""
Authentication: password hashing, validation, signup, and login.

Account roles are "volunteer" or "org_admin". Whatever role is stored on the
account at signup time is the one that governs permissions after login -
the account-type toggle on the login screen is only used to pre-fill the
signup flow, never to grant access.
"""

import hashlib
import os
import re

from data.storage import load_users, save_users

ACCOUNT_TYPES = ("volunteer", "org_admin")
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PBKDF2_ITERATIONS = 200_000


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_PATTERN.match(email.strip()))


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """Return (hash_hex, salt_hex) for the given password, generating a new
    random salt if one isn't supplied (verification path reuses the stored
    salt)."""
    salt_bytes = bytes.fromhex(salt) if salt else os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt_bytes, _PBKDF2_ITERATIONS
    )
    return digest.hex(), salt_bytes.hex()


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    candidate_hash, _ = hash_password(password, salt=salt)
    return candidate_hash == password_hash


def signup(name: str, email: str, password: str, confirm_password: str, account_type: str):
    """Create a new account.

    Returns (success: bool, message: str).
    """
    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password or not confirm_password:
        return False, "Please fill out every field."

    if account_type not in ACCOUNT_TYPES:
        return False, "Please choose a valid account type."

    if not is_valid_email(email):
        return False, "Please enter a valid email address."

    if password != confirm_password:
        return False, "Passwords do not match."

    if len(password) < 6:
        return False, "Password must be at least 6 characters."

    users = load_users()
    if email in users:
        return False, "An account with this email already exists."

    password_hash, salt = hash_password(password)
    users[email] = {
        "name": name,
        "email": email,
        "account_type": account_type,
        "password_hash": password_hash,
        "salt": salt,
    }
    save_users(users)
    return True, "Account created successfully."


def login(email: str, password: str):
    """Authenticate a user.

    Returns (success: bool, message: str, user: dict | None). The returned
    user's "account_type" is always the one stored on the account, regardless
    of which account-type tab was selected on the login screen.
    """
    email = email.strip().lower()

    if not email or not password:
        return False, "Please enter both email and password.", None

    users = load_users()
    user = users.get(email)
    if user is None:
        return False, "No account found with that email.", None

    if not verify_password(password, user["password_hash"], user["salt"]):
        return False, "Incorrect password.", None

    return True, "Login successful.", user
