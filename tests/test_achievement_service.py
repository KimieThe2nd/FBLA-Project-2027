import pytest

from core.enums import AttendanceStatus
from repositories.application_repository import ApplicationRepository
from repositories.attendance_repository import AttendanceRepository
from repositories.opportunity_repository import OpportunityRepository
from services.achievement_service import AchievementService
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
        attendance_repository=attendance_repo,
        application_repository=application_repo,
        opportunity_repository=opportunity_repo,
    )


@pytest.fixture
def achievements(attendance_repo, opportunity_repo):
    return AchievementService(attendance_repository=attendance_repo, opportunity_repository=opportunity_repo)


@pytest.fixture
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Green Coast Initiative", "Sam Rivera", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


@pytest.fixture
def volunteer_user(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    return user


def _complete_and_verify_event(
    opportunities, applications, attendance, org_user, volunteer_user, title, category, hours_minutes, event_date="2027-06-01"
):
    start, end = hours_minutes
    _, _, opp = opportunities.create(
        org_user,
        title=title,
        description="An event.",
        category=category,
        location="Somewhere",
        event_date=event_date,
        start_time=start,
        end_time=end,
        capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, application = applications.apply(volunteer_user, opp.opportunity_id)
    applications.approve(org_user, application)
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    record = attendance.get_for_application(application.application_id)
    ok, message = attendance.verify(org_user, record)
    assert ok, message
    return opp


def test_no_achievements_with_no_verified_hours(achievements, volunteer_user):
    assert achievements.earned_keys(volunteer_user.user_id) == set()


def test_first_step_earned_after_one_verified_event(opportunities, applications, attendance, achievements, org_user, volunteer_user):
    _complete_and_verify_event(opportunities, applications, attendance, org_user, volunteer_user, "Event 1", "Education", ("09:00", "11:00"))
    keys = achievements.earned_keys(volunteer_user.user_id)
    assert "first_step" in keys
    assert "community_builder" not in keys


def test_ten_hour_impact_earned_at_threshold(opportunities, applications, attendance, achievements, org_user, volunteer_user):
    _complete_and_verify_event(opportunities, applications, attendance, org_user, volunteer_user, "Long Event", "Education", ("09:00", "19:00"))
    keys = achievements.earned_keys(volunteer_user.user_id)
    assert "ten_hour_impact" in keys


def test_helping_hand_requires_three_categories(opportunities, applications, attendance, achievements, org_user, volunteer_user):
    _complete_and_verify_event(opportunities, applications, attendance, org_user, volunteer_user, "Event A", "Education", ("09:00", "10:00"), event_date="2027-06-01")
    _complete_and_verify_event(opportunities, applications, attendance, org_user, volunteer_user, "Event B", "Environment", ("09:00", "10:00"), event_date="2027-06-02")
    assert "helping_hand" not in achievements.earned_keys(volunteer_user.user_id)

    _complete_and_verify_event(opportunities, applications, attendance, org_user, volunteer_user, "Event C", "Animal Welfare", ("09:00", "10:00"), event_date="2027-06-03")
    assert "helping_hand" in achievements.earned_keys(volunteer_user.user_id)


def test_community_builder_requires_five_events(opportunities, applications, attendance, achievements, org_user, volunteer_user):
    for i in range(4):
        _complete_and_verify_event(
            opportunities, applications, attendance, org_user, volunteer_user, f"Event {i}", "Education", ("09:00", "10:00"), event_date=f"2027-06-{i + 1:02d}"
        )
    assert "community_builder" not in achievements.earned_keys(volunteer_user.user_id)

    _complete_and_verify_event(opportunities, applications, attendance, org_user, volunteer_user, "Event 5", "Education", ("09:00", "10:00"), event_date="2027-06-05")
    assert "community_builder" in achievements.earned_keys(volunteer_user.user_id)


def test_unverified_hours_never_count(opportunities, applications, attendance, achievements, org_user, volunteer_user):
    _, _, opp = opportunities.create(
        org_user,
        title="Unverified Event",
        description="Not yet verified.",
        category="Education",
        location="Somewhere",
        event_date="2027-06-01",
        start_time="09:00",
        end_time="19:00",
        capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, application = applications.apply(volunteer_user, opp.opportunity_id)
    applications.approve(org_user, application)
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    # Deliberately not verified.

    assert achievements.earned_keys(volunteer_user.user_id) == set()
