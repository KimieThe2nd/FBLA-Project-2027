import pytest

from core.enums import ApplicationStatus
from repositories.application_repository import ApplicationRepository
from repositories.opportunity_repository import OpportunityRepository
from services.application_service import ApplicationService
from services.auth_service import AuthService
from services.opportunity_service import OpportunityService, PermissionDenied


@pytest.fixture
def auth(user_repo):
    return AuthService(repository=user_repo)


@pytest.fixture
def opportunity_repo(tmp_path):
    return OpportunityRepository(path=str(tmp_path / "opportunities.json"))


@pytest.fixture
def application_repo(tmp_path):
    return ApplicationRepository(path=str(tmp_path / "applications.json"))


@pytest.fixture
def opportunities(opportunity_repo):
    return OpportunityService(repository=opportunity_repo)


@pytest.fixture
def applications(application_repo, opportunity_repo):
    return ApplicationService(application_repository=application_repo, opportunity_repository=opportunity_repo)


@pytest.fixture
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Paws & Care Rescue", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


def _make_volunteer(auth, suffix="1"):
    _, _, user = auth.signup_volunteer("Alice", "Lee", f"alice{suffix}@example.com", "secret1", "secret1")
    return user


@pytest.fixture
def published_opportunity(opportunities, org_user):
    _, _, opp = opportunities.create(
        org_user,
        title="Animal Shelter Assistance",
        description="Clean kennels and walk dogs.",
        category="Animal Welfare",
        location="Paws & Care Shelter",
        event_date="2027-04-10",
        start_time="10:00",
        end_time="13:00",
        capacity=1,
    )
    opportunities.publish(org_user, opp)
    return opp


def test_apply_success(applications, auth, published_opportunity):
    volunteer = _make_volunteer(auth)
    ok, message, application = applications.apply(volunteer, published_opportunity.opportunity_id)
    assert ok, message
    assert application.status == ApplicationStatus.PENDING


def test_cannot_apply_twice(applications, auth, published_opportunity):
    volunteer = _make_volunteer(auth)
    applications.apply(volunteer, published_opportunity.opportunity_id)
    ok, message, _ = applications.apply(volunteer, published_opportunity.opportunity_id)
    assert not ok
    assert "already applied" in message.lower()


def test_cannot_apply_to_draft_opportunity(applications, auth, opportunities, org_user):
    _, _, draft_opp = opportunities.create(
        org_user,
        title="Community Garden Restoration",
        description="Weed and replant garden beds.",
        category="Environment",
        location="Lakeside Park",
        event_date="2027-05-01",
        start_time="09:00",
        end_time="11:00",
        capacity=3,
    )
    volunteer = _make_volunteer(auth)
    ok, message, _ = applications.apply(volunteer, draft_opp.opportunity_id)
    assert not ok
    assert "not currently accepting" in message.lower()


def test_approve_respects_capacity(applications, auth, published_opportunity):
    # capacity is 1
    volunteer_a = _make_volunteer(auth, "a")
    volunteer_b = _make_volunteer(auth, "b")
    _, _, app_a = applications.apply(volunteer_a, published_opportunity.opportunity_id)
    _, _, app_b = applications.apply(volunteer_b, published_opportunity.opportunity_id)

    org_admin = auth.login("org@example.com", "orgpass1")[2]

    ok, message = applications.approve(org_admin, app_a)
    assert ok, message

    ok, message = applications.approve(org_admin, app_b)
    assert not ok
    assert "capacity" in message.lower()


def test_volunteer_cannot_approve_applications(applications, auth, published_opportunity):
    volunteer = _make_volunteer(auth)
    _, _, application = applications.apply(volunteer, published_opportunity.opportunity_id)
    with pytest.raises(PermissionDenied):
        applications.approve(volunteer, application)


def test_organization_cannot_decide_on_other_orgs_application(applications, auth, published_opportunity):
    volunteer = _make_volunteer(auth)
    _, _, application = applications.apply(volunteer, published_opportunity.opportunity_id)

    _, _, other_org = auth.signup_organization(
        "Bright Futures Tutoring", "Sam Rivera", "other-org@example.com", "orgpass1", "orgpass1"
    )
    with pytest.raises(PermissionDenied):
        applications.approve(other_org, application)


def test_withdraw_only_own_pending_application(applications, auth, published_opportunity):
    volunteer = _make_volunteer(auth)
    _, _, application = applications.apply(volunteer, published_opportunity.opportunity_id)

    other_volunteer = _make_volunteer(auth, "2")
    with pytest.raises(PermissionDenied):
        applications.withdraw(other_volunteer, application)

    ok, message = applications.withdraw(volunteer, application)
    assert ok, message
    assert application.status == ApplicationStatus.WITHDRAWN


def test_can_reapply_after_withdrawal(applications, auth, published_opportunity):
    volunteer = _make_volunteer(auth)
    _, _, application = applications.apply(volunteer, published_opportunity.opportunity_id)
    applications.withdraw(volunteer, application)

    ok, message, new_application = applications.apply(volunteer, published_opportunity.opportunity_id)
    assert ok, message
    assert new_application.status == ApplicationStatus.PENDING


def test_waitlist_then_withdraw_approved_promotes_oldest_waitlisted(applications, auth, published_opportunity):
    # capacity is 1
    volunteer_a = _make_volunteer(auth, "a")
    volunteer_b = _make_volunteer(auth, "b")
    volunteer_c = _make_volunteer(auth, "c")

    _, _, app_a = applications.apply(volunteer_a, published_opportunity.opportunity_id)
    _, _, app_b = applications.apply(volunteer_b, published_opportunity.opportunity_id)
    _, _, app_c = applications.apply(volunteer_c, published_opportunity.opportunity_id)

    org_admin = auth.login("org@example.com", "orgpass1")[2]
    applications.approve(org_admin, app_a)
    applications.waitlist(org_admin, app_b)
    applications.waitlist(org_admin, app_c)

    ok, message = applications.withdraw(volunteer_a, app_a)
    assert ok, message

    # app_b/app_c are the caller's original in-memory objects, which the
    # promotion logic (operating on its own freshly-loaded copies) never
    # mutates directly - re-fetch to see the persisted result, the same way
    # the dashboards always do.
    by_id = {a.application_id: a for a in applications.list_for_opportunity(published_opportunity.opportunity_id)}
    assert by_id[app_b.application_id].status == ApplicationStatus.APPROVED, "oldest waitlisted application should be promoted"
    assert by_id[app_c.application_id].status == ApplicationStatus.WAITLISTED, "later waitlisted application should stay waitlisted"


def test_approve_warns_on_schedule_conflict(applications, auth, opportunities, org_user, published_opportunity):
    volunteer = _make_volunteer(auth)
    org_admin = auth.login("org@example.com", "orgpass1")[2]

    # Approve the volunteer for the first (published_opportunity: 2027-04-10, 10:00-13:00)
    _, _, app1 = applications.apply(volunteer, published_opportunity.opportunity_id)
    applications.approve(org_admin, app1)

    # A second, overlapping opportunity from the same org
    _, _, overlapping_opp = opportunities.create(
        org_user,
        title="Overlapping Shift",
        description="Happens at the same time as the shelter shift.",
        category="Animal Welfare",
        location="Paws & Care Shelter",
        event_date="2027-04-10",
        start_time="11:00",
        end_time="14:00",
        capacity=5,
    )
    opportunities.publish(org_user, overlapping_opp)

    _, _, app2 = applications.apply(volunteer, overlapping_opp.opportunity_id)
    ok, message = applications.approve(org_admin, app2)
    assert ok
    assert "warning" in message.lower()
    assert "overlaps" in message.lower()
