import pytest

from core.enums import AttendanceStatus
from repositories.application_repository import ApplicationRepository
from repositories.attendance_repository import AttendanceRepository
from repositories.opportunity_repository import OpportunityRepository
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from services.opportunity_service import OpportunityService
from services.volunteer_insights_service import VolunteerInsightsService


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
def attendance_repo(tmp_path):
    return AttendanceRepository(path=str(tmp_path / "attendance.json"))


@pytest.fixture
def opportunities(opportunity_repo):
    return OpportunityService(repository=opportunity_repo)


@pytest.fixture
def applications(application_repo, opportunity_repo):
    return ApplicationService(application_repository=application_repo, opportunity_repository=opportunity_repo)


@pytest.fixture
def attendance(attendance_repo, application_repo, opportunity_repo):
    return AttendanceService(
        attendance_repository=attendance_repo, application_repository=application_repo, opportunity_repository=opportunity_repo
    )


@pytest.fixture
def insights(opportunity_repo, application_repo, attendance_repo):
    return VolunteerInsightsService(
        opportunity_service=OpportunityService(repository=opportunity_repo),
        application_service=ApplicationService(application_repository=application_repo, opportunity_repository=opportunity_repo),
        attendance_service=AttendanceService(
            attendance_repository=attendance_repo, application_repository=application_repo, opportunity_repository=opportunity_repo
        ),
    )


@pytest.fixture
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Community Food Network", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


def test_empty_org_has_no_misleading_rates(insights, org_user):
    result = insights.compute(org_user.user_id)
    assert result.repeat_participation_rate == 0.0
    assert result.average_verified_hours_per_volunteer == 0.0
    assert result.attendance_rate is None
    assert result.top_categories == []
    assert result.low_application_events == []


def test_repeat_participation_rate(opportunities, applications, insights, org_user, auth):
    _, _, vol1 = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    _, _, vol2 = auth.signup_volunteer("Sam", "Rivera", "sam@example.com", "secret1", "secret1")

    for i, date_str in enumerate(["2027-06-01", "2027-06-02"]):
        _, _, opp = opportunities.create(
            org_user, title=f"Event {i}", description="d", category="Hunger Relief", location="Center",
            event_date=date_str, start_time="09:00", end_time="10:00", capacity=5,
        )
        opportunities.publish(org_user, opp)
        _, _, app1 = applications.apply(vol1, opp.opportunity_id)
        applications.approve(org_user, app1)

    _, _, opp3 = opportunities.create(
        org_user, title="Event 3", description="d", category="Hunger Relief", location="Center",
        event_date="2027-06-03", start_time="09:00", end_time="10:00", capacity=5,
    )
    opportunities.publish(org_user, opp3)
    _, _, app2 = applications.apply(vol2, opp3.opportunity_id)
    applications.approve(org_user, app2)

    result = insights.compute(org_user.user_id)
    # vol1 approved twice (repeater), vol2 approved once -> 1 of 2 volunteers is a repeater
    assert result.repeat_participation_rate == 0.5


def test_attendance_rate_computed_from_marked_records(
    opportunities, applications, attendance, insights, org_user, auth
):
    _, _, vol = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    _, _, opp = opportunities.create(
        org_user, title="Event", description="d", category="Education", location="Center",
        event_date="2027-06-01", start_time="09:00", end_time="10:00", capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, app = applications.apply(vol, opp.opportunity_id)
    applications.approve(org_user, app)
    attendance.mark(org_user, app, AttendanceStatus.PRESENT)

    result = insights.compute(org_user.user_id)
    assert result.attendance_rate == 1.0


def test_low_application_events_flagged(opportunities, applications, insights, org_user, auth):
    _, _, opp = opportunities.create(
        org_user, title="Big Event", description="d", category="Environment", location="Park",
        event_date="2099-01-01", start_time="09:00", end_time="10:00", capacity=10,
    )
    opportunities.publish(org_user, opp)
    # Only one application against a capacity of 10 - well under the 50% threshold.
    _, _, vol = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    applications.apply(vol, opp.opportunity_id)

    result = insights.compute(org_user.user_id)
    assert opp.opportunity_id in {o.opportunity_id for o in result.low_application_events}
