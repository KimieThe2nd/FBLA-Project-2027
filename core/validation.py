"""Syntactic input validation shared by services and UI forms."""

import re


# Deliberately loose (not full RFC 5322) - this only needs to catch obvious
# typos in a signup form, not reject every technically-invalid address.
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 6


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_PATTERN.match(email.strip()))


def is_valid_password(password: str) -> bool:
    return len(password) >= MIN_PASSWORD_LENGTH


class ValidationError(Exception):
    """Raised by service-layer validation with a user-facing message."""
