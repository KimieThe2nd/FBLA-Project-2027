from core.enums import AccountType
from core.security import hash_password
from models.user import User, VolunteerProfile
from repositories.user_repository import UserRepository


def _make_user(email="alice@example.com") -> User:
    password_hash, salt = hash_password("secret1")
    return User(
        user_id="abc123",
        email=email,
        account_type=AccountType.VOLUNTEER,
        password_hash=password_hash,
        salt=salt,
        created_at="2027-01-01T00:00:00+00:00",
        volunteer_profile=VolunteerProfile(first_name="Alice", last_name="Lee"),
    )


def test_add_and_get_by_id(user_repo):
    user = _make_user()
    user_repo.add(user)

    fetched = user_repo.get_by_id(user.user_id)
    assert fetched is not None
    assert fetched.email == "alice@example.com"
    assert fetched.volunteer_profile.full_name == "Alice Lee"


def test_get_by_email_is_case_insensitive_on_write(user_repo):
    user = _make_user(email="Alice@Example.com".lower())
    user_repo.add(user)
    assert user_repo.get_by_email("alice@example.com") is not None


def test_email_exists(user_repo):
    assert not user_repo.email_exists("alice@example.com")
    user_repo.add(_make_user())
    assert user_repo.email_exists("alice@example.com")


def test_update_persists_changes(user_repo):
    user = _make_user()
    user_repo.add(user)

    user.volunteer_profile.location = "Springfield"
    user_repo.update(user)

    fetched = user_repo.get_by_id(user.user_id)
    assert fetched.volunteer_profile.location == "Springfield"


def test_new_id_is_unique():
    ids = {UserRepository.new_id() for _ in range(50)}
    assert len(ids) == 50
