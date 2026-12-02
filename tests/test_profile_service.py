import pytest

from services.auth_service import AuthService
from services.profile_service import ProfileService


@pytest.fixture
def auth(user_repo):
    return AuthService(repository=user_repo)


@pytest.fixture
def profiles(user_repo):
    return ProfileService(repository=user_repo)


def test_update_volunteer_profile_persists(auth, profiles, user_repo):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")

    profiles.update_volunteer_profile(
        user, location="Springfield", interests=["Education"], skills=["Tutoring"]
    )

    reloaded = user_repo.get_by_id(user.user_id)
    assert reloaded.volunteer_profile.location == "Springfield"
    assert reloaded.volunteer_profile.interests == ["Education"]
    assert reloaded.volunteer_profile.skills == ["Tutoring"]


def test_update_organization_profile_persists(auth, profiles, user_repo):
    _, _, user = auth.signup_organization(
        "Green Coast Initiative", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )

    profiles.update_organization_profile(user, mission="Protect our coastline.", location="Coastal City")

    reloaded = user_repo.get_by_id(user.user_id)
    assert reloaded.organization_profile.mission == "Protect our coastline."
    assert reloaded.organization_profile.location == "Coastal City"


def test_cannot_update_volunteer_fields_on_org_account(auth, profiles):
    _, _, user = auth.signup_organization(
        "Bright Futures Tutoring", "Jordan Lee", "org2@example.com", "orgpass1", "orgpass1"
    )
    with pytest.raises(ValueError):
        profiles.update_volunteer_profile(user, location="Somewhere")
