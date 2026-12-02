import pytest

from core.enums import AccountType
from services.auth_service import AuthService


@pytest.fixture
def auth(user_repo):
    return AuthService(repository=user_repo)


def test_signup_volunteer_success(auth):
    ok, message, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    assert ok, message
    assert user.account_type == AccountType.VOLUNTEER
    assert user.volunteer_profile.full_name == "Alice Lee"


def test_signup_rejects_empty_fields(auth):
    ok, message, user = auth.signup_volunteer("", "Lee", "alice@example.com", "secret1", "secret1")
    assert not ok and user is None
    assert "fill out" in message.lower()


def test_signup_rejects_invalid_email(auth):
    ok, message, _ = auth.signup_volunteer("Alice", "Lee", "not-an-email", "secret1", "secret1")
    assert not ok
    assert "valid email" in message.lower()


def test_signup_rejects_password_mismatch(auth):
    ok, message, _ = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret2")
    assert not ok
    assert "match" in message.lower()


def test_signup_rejects_short_password(auth):
    ok, message, _ = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "abc", "abc")
    assert not ok
    assert "6 characters" in message


def test_signup_rejects_duplicate_email(auth):
    auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    ok, message, _ = auth.signup_volunteer("Alice", "Other", "alice@example.com", "secret1", "secret1")
    assert not ok
    assert "already exists" in message.lower()


def test_signup_organization_success(auth):
    ok, message, user = auth.signup_organization(
        "Community Food Network", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    assert ok, message
    assert user.account_type == AccountType.ORG_ADMIN
    assert user.organization_profile.organization_name == "Community Food Network"


def test_login_success(auth):
    auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    ok, message, user = auth.login("alice@example.com", "secret1")
    assert ok, message
    assert user.email == "alice@example.com"


def test_login_wrong_password(auth):
    auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    ok, message, user = auth.login("alice@example.com", "wrong")
    assert not ok and user is None
    assert "incorrect password" in message.lower()


def test_login_unknown_email(auth):
    ok, message, user = auth.login("nobody@example.com", "whatever")
    assert not ok and user is None
    assert "no account" in message.lower()


def test_login_role_comes_from_storage_not_caller(auth):
    """The account's stored role is authoritative - a caller cannot assert
    a different role at login time just by asking for one."""
    auth.signup_organization("Paws & Care Rescue", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1")
    ok, _, user = auth.login("org@example.com", "orgpass1")
    assert ok
    assert user.account_type == AccountType.ORG_ADMIN


def test_change_password_success(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    ok, message = auth.change_password(user, "secret1", "newpass1", "newpass1")
    assert ok, message
    ok, _, _ = auth.login("alice@example.com", "newpass1")
    assert ok
    ok, _, _ = auth.login("alice@example.com", "secret1")
    assert not ok


def test_change_password_rejects_wrong_current_password(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    ok, message = auth.change_password(user, "wrong", "newpass1", "newpass1")
    assert not ok
    assert "current password" in message.lower()
    ok, _, _ = auth.login("alice@example.com", "secret1")
    assert ok


def test_change_password_rejects_mismatched_confirmation(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    ok, message = auth.change_password(user, "secret1", "newpass1", "newpass2")
    assert not ok
    assert "match" in message.lower()


def test_change_password_rejects_short_new_password(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    ok, message = auth.change_password(user, "secret1", "abc", "abc")
    assert not ok
    assert "6 characters" in message
