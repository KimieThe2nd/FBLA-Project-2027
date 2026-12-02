import json
import os
from unittest.mock import patch

from core.atomic_io import CorruptedFileQuarantined, read_json, write_json_atomic
from core.security import hash_password, verify_password
from core.validation import is_valid_email, is_valid_password


def test_write_then_read_round_trips(tmp_path):
    path = str(tmp_path / "data.json")
    write_json_atomic(path, {"a": 1})
    assert read_json(path, {}) == {"a": 1}


def test_read_missing_file_creates_default(tmp_path):
    path = str(tmp_path / "missing.json")
    assert not os.path.exists(path)
    result = read_json(path, {"default": True})
    assert result == {"default": True}
    assert os.path.exists(path)


def test_corrupted_file_is_quarantined_not_deleted(tmp_path):
    path = str(tmp_path / "data.json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("{not valid json")

    try:
        read_json(path, {})
        assert False, "expected CorruptedFileQuarantined"
    except CorruptedFileQuarantined as exc:
        assert os.path.exists(exc.quarantine_path)
        with open(exc.quarantine_path, "r", encoding="utf-8") as fh:
            assert fh.read() == "{not valid json"
    # A fresh, valid file now exists in its place.
    assert read_json(path, {}) == {}


def test_atomic_write_leaves_no_temp_files_on_success(tmp_path):
    path = str(tmp_path / "data.json")
    write_json_atomic(path, {"x": 1})
    leftovers = [f for f in os.listdir(tmp_path) if f.startswith(".tmp-")]
    assert leftovers == []


def test_atomic_write_retries_through_transient_permission_error(tmp_path):
    """Simulates the real Windows/OneDrive failure this project hit: the
    first couple of os.replace() calls fail with PermissionError (another
    process briefly has the file open), then it succeeds."""
    path = str(tmp_path / "data.json")
    real_replace = os.replace
    calls = {"count": 0}

    def flaky_replace(src, dst):
        calls["count"] += 1
        if calls["count"] <= 2:
            raise PermissionError("simulated transient lock")
        return real_replace(src, dst)

    with patch("core.atomic_io.os.replace", side_effect=flaky_replace):
        write_json_atomic(path, {"x": 1})

    assert calls["count"] == 3
    assert read_json(path, {}) == {"x": 1}


def test_atomic_write_gives_up_after_exhausting_retries(tmp_path):
    path = str(tmp_path / "data.json")

    def always_fails(src, dst):
        raise PermissionError("simulated persistent lock")

    with patch("core.atomic_io.os.replace", side_effect=always_fails):
        try:
            write_json_atomic(path, {"x": 1})
            assert False, "expected PermissionError to propagate"
        except PermissionError:
            pass

    # The temp file must be cleaned up, and the destination must be untouched.
    leftovers = [f for f in os.listdir(tmp_path) if f.startswith(".tmp-")]
    assert leftovers == []
    assert not os.path.exists(path)


def test_password_hash_uses_random_salt_and_verifies():
    hash1, salt1 = hash_password("correct-password")
    hash2, salt2 = hash_password("correct-password")
    assert salt1 != salt2
    assert hash1 != hash2
    assert verify_password("correct-password", hash1, salt1)
    assert not verify_password("wrong-password", hash1, salt1)


def test_email_validation():
    assert is_valid_email("person@example.com")
    assert not is_valid_email("not-an-email")
    assert not is_valid_email("missing@domain")


def test_password_length_validation():
    assert is_valid_password("abcdef")
    assert not is_valid_password("abc")
