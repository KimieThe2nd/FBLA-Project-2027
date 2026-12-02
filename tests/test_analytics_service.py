import pytest

from core.enums import AttendanceStatus
from repositories.application_repository import ApplicationRepository
from repositories.attendance_repository import AttendanceRepository
from repositories.opportunity_repository import OpportunityRepository
from services.analytics_service import AnalyticsService
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from services.opportunity_service import OpportunityService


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
def analytics(opportunity_repo, application_repo, attendance_repo):
    return AnalyticsService(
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


def test_empty_org_has_no_misleading_rates(analytics, org_user):
    snapshot = analytics.compute(org_user.user_id)
    assert snapshot.total_opportunities == 0
    assert snapshot.approval_rate is None
    assert snapshot.attendance_rate is None
    assert snapshot.retention_rate is None
    assert snapshot.event_completion_rate is None
    assert snapshot.staffing_efficiency == 0.0


def test_approval_rate_and_category_breakdown(opportunities, applications, analytics, org_user, auth):
    _, _, vol1 = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    _, _, vol2 = auth.signup_volunteer("Sam", "Rivera", "sam@example.com", "secret1", "secret1")

    _, _, opp = opportunities.create(
        org_user, title="Food Drive", description="d", category="Hunger Relief", location="Center",
        event_date="2027-06-01", start_time="09:00", end_time="10:00", capacity=5,
    )
    opportunities.publish(org_user, opp)

    _, _, app1 = applications.apply(vol1, opp.opportunity_id)
    applications.approve(org_user, app1)
    _, _, app2 = applications.apply(vol2, opp.opportunity_id)
    applications.reject(org_user, app2)

    snapshot = analytics.compute(org_user.user_id)
    assert snapshot.approval_rate == 0.5
    assert snapshot.total_volunteers == 1
    assert len(snapshot.category_performance) == 1
    assert snapshot.category_performance[0].category == "Hunger Relief"
    assert snapshot.category_performance[0].applications == 2
    assert snapshot.category_performance[0].approved == 1
    assert snapshot.status_breakdown == {"approved": 1, "rejected": 1}


def test_date_range_filter_excludes_outside_opportunities(opportunities, analytics, org_user):
    opportunities.create(
        org_user, title="January Event", description="d", category="Education", location="Center",
        event_date="2027-01-15", start_time="09:00", end_time="10:00", capacity=5,
    )
    opportunities.create(
        org_user, title="June Event", description="d", category="Education", location="Center",
        event_date="2027-06-15", start_time="09:00", end_time="10:00", capacity=5,
    )

    full_snapshot = analytics.compute(org_user.user_id)
    assert full_snapshot.total_opportunities == 2

    filtered_snapshot = analytics.compute(org_user.user_id, start_date="2027-06-01", end_date="2027-06-30")
    assert filtered_snapshot.total_opportunities == 1


def test_category_filter(opportunities, analytics, org_user):
    opportunities.create(
        org_user, title="Food Drive", description="d", category="Hunger Relief", location="Center",
        event_date="2027-06-01", start_time="09:00", end_time="10:00", capacity=5,
    )
    opportunities.create(
        org_user, title="Cleanup", description="d", category="Environment", location="Park",
        event_date="2027-06-02", start_time="09:00", end_time="10:00", capacity=5,
    )

    snapshot = analytics.compute(org_user.user_id, category="Environment")
    assert snapshot.total_opportunities == 1
    assert snapshot.category_performance[0].category == "Environment"


def test_staffing_efficiency_reflects_fill_rate(opportunities, applications, analytics, org_user, auth):
    _, _, vol = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    _, _, opp = opportunities.create(
        org_user, title="Small Event", description="d", category="Education", location="Center",
        event_date="2027-06-01", start_time="09:00", end_time="10:00", capacity=2,
    )
    opportunities.publish(org_user, opp)
    _, _, app = applications.apply(vol, opp.opportunity_id)
    applications.approve(org_user, app)

    snapshot = analytics.compute(org_user.user_id)
    assert snapshot.staffing_efficiency == 0.5  # 1 of 2 spots filled


def test_retention_rate_requires_multiple_distinct_event_months(opportunities, applications, analytics, org_user, auth):
    _, _, returning_vol = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    _, _, one_time_vol = auth.signup_volunteer("Sam", "Rivera", "sam@example.com", "secret1", "secret1")

    for i, event_date in enumerate(["2027-01-10", "2027-02-10"]):
        _, _, opp = opportunities.create(
            org_user, title=f"Event {i}", description="d", category="Education", location="Center",
            event_date=event_date, start_time="09:00", end_time="10:00", capacity=5,
        )
        opportunities.publish(org_user, opp)
        _, _, app = applications.apply(returning_vol, opp.opportunity_id)
        applications.approve(org_user, app)

    _, _, single_opp = opportunities.create(
        org_user, title="Single Event", description="d", category="Education", location="Center",
        event_date="2027-03-10", start_time="09:00", end_time="10:00", capacity=5,
    )
    opportunities.publish(org_user, single_opp)
    _, _, single_app = applications.apply(one_time_vol, single_opp.opportunity_id)
    applications.approve(org_user, single_app)

    snapshot = analytics.compute(org_user.user_id)
    # returning_vol was approved for events in Jan and Feb (2 distinct months);
    # one_time_vol only in March. 1 of 2 volunteers returned.
    assert snapshot.retention_rate == 0.5
