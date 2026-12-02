import pytest

from core.enums import OpportunityStatus
from repositories.opportunity_repository import OpportunityRepository
from services.auth_service import AuthService
from services.opportunity_service import OpportunityService, PermissionDenied


@pytest.fixture
def auth(user_repo):
    return AuthService(repository=user_repo)


@pytest.fixture
def opportunity_repo(tmp_path):
    return OpportunityRepository(path=str(tmp_path / "opportunities.json"))


@pytest.fixture
def opportunities(opportunity_repo):
    return OpportunityService(repository=opportunity_repo)


@pytest.fixture
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Community Food Network", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


@pytest.fixture
def volunteer_user(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    return user


def _valid_kwargs(**overrides):
    base = dict(
        title="Weekend Food Distribution",
        description="Help pack and distribute food boxes.",
        category="Hunger Relief",
        location="Riverside Community Center",
        event_date="2027-03-20",
        start_time="09:00",
        end_time="12:00",
        capacity=5,
    )
    base.update(overrides)
    return base


def test_create_opportunity_starts_as_draft(opportunities, org_user):
    ok, message, opp = opportunities.create(org_user, **_valid_kwargs())
    assert ok, message
    assert opp.status == OpportunityStatus.DRAFT


def test_volunteer_cannot_create_opportunity(opportunities, volunteer_user):
    ok, message, opp = opportunities.create(volunteer_user, **_valid_kwargs())
    assert not ok and opp is None


def test_create_rejects_invalid_date(opportunities, org_user):
    ok, message, _ = opportunities.create(org_user, **_valid_kwargs(event_date="not-a-date"))
    assert not ok
    assert "date" in message.lower()


def test_create_rejects_end_before_start(opportunities, org_user):
    ok, message, _ = opportunities.create(org_user, **_valid_kwargs(start_time="12:00", end_time="09:00"))
    assert not ok
    assert "end time" in message.lower()


def test_create_rejects_zero_capacity(opportunities, org_user):
    ok, message, _ = opportunities.create(org_user, **_valid_kwargs(capacity=0))
    assert not ok
    assert "capacity" in message.lower()


def test_publish_then_list_published(opportunities, org_user):
    _, _, opp = opportunities.create(org_user, **_valid_kwargs())
    assert opportunities.list_published() == []

    opportunities.publish(org_user, opp)
    published = opportunities.list_published()
    assert len(published) == 1
    assert published[0].opportunity_id == opp.opportunity_id


def test_other_organization_cannot_manage_opportunity(opportunities, org_user, auth):
    _, _, opp = opportunities.create(org_user, **_valid_kwargs())
    _, _, other_org = auth.signup_organization(
        "Green Coast Initiative", "Sam Rivera", "other-org@example.com", "orgpass1", "orgpass1"
    )
    with pytest.raises(PermissionDenied):
        opportunities.publish(other_org, opp)


def test_cancelled_opportunity_cannot_be_published(opportunities, org_user):
    _, _, opp = opportunities.create(org_user, **_valid_kwargs())
    opportunities.cancel(org_user, opp)
    ok, message = opportunities.publish(org_user, opp)
    assert not ok
    assert "cancelled" in message.lower()


def test_update_rejects_invalid_min_age_without_mutating_other_fields(opportunities, org_user):
    _, _, opp = opportunities.create(org_user, **_valid_kwargs())
    original_title = opp.title

    ok, message = opportunities.update_details(org_user, opp, title="Renamed", min_age="not-a-number")
    assert not ok
    assert "minimum age" in message.lower()
    # The in-memory object must not be left half-mutated after a failed update.
    assert opp.title == original_title
