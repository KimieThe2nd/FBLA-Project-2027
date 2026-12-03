"""Password hashing. Uses PBKDF2-HMAC-SHA256 from the standard library -
no third-party crypto dependency needed for this threat model."""

import hashlib
import os

_PBKDF2_ITERATIONS = 200_000


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Return (hash_hex, salt_hex). Generates a new random salt unless one
    is supplied (the verification path reuses the stored salt)."""
    salt_bytes = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt_bytes, _PBKDF2_ITERATIONS
    )
    return digest.hex(), salt_bytes.hex()


def verify_password(password: str, password_hash: str, salt_hex: str) -> bool:
    candidate_hash, _ = hash_password(password, salt_hex=salt_hex)
    # Plain == (not hmac.compare_digest) is fine here: this is a local
    # single-user desktop app, not a network-facing auth endpoint, so
    # there's no remote attacker in a position to measure comparison timing.
    return candidate_hash == password_hash
