import pytest

from core.enums import AttendanceStatus
from repositories.application_repository import ApplicationRepository
from repositories.attendance_repository import AttendanceRepository
from repositories.opportunity_repository import OpportunityRepository
from services.achievement_service import AchievementService
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from services.impact_passport_service import ImpactPassportService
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
def passports(attendance_repo, opportunity_repo, user_repo, application_repo):
    return ImpactPassportService(
        attendance_service=AttendanceService(
            attendance_repository=attendance_repo, application_repository=application_repo, opportunity_repository=opportunity_repo
        ),
        opportunity_service=OpportunityService(repository=opportunity_repo),
        user_repository=user_repo,
        achievement_service=AchievementService(attendance_repository=attendance_repo, opportunity_repository=opportunity_repo),
    )


@pytest.fixture
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Paws & Care Rescue", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


@pytest.fixture
def volunteer_user(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    return user


def test_passport_empty_for_new_volunteer(passports, volunteer_user):
    passport = passports.build(volunteer_user)
    assert passport.total_verified_hours == 0
    assert passport.completed_opportunities == 0
    assert passport.causes_supported == []
    assert passport.earned_achievements == []


def test_passport_reflects_verified_service_only(opportunities, applications, attendance, passports, org_user, volunteer_user):
    _, _, opp = opportunities.create(
        org_user,
        title="Animal Shelter Assistance",
        description="Walk dogs and clean kennels.",
        category="Animal Welfare",
        location="Paws & Care Shelter",
        event_date="2027-06-01",
        start_time="09:00",
        end_time="12:00",
        capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, application = applications.apply(volunteer_user, opp.opportunity_id)
    applications.approve(org_user, application)
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    record = attendance.get_for_application(application.application_id)

    # Before verification, the passport shows nothing yet.
    assert passports.build(volunteer_user).total_verified_hours == 0

    attendance.verify(org_user, record)
    passport = passports.build(volunteer_user)
    assert passport.total_verified_hours == 3.0
    assert passport.completed_opportunities == 1
    assert passport.causes_supported == ["Animal Welfare"]
    assert passport.organizations_assisted == ["Paws & Care Rescue"]
    assert len(passport.timeline) == 1
    assert passport.timeline[0].title == "Animal Shelter Assistance"


def test_export_text_contains_key_facts(opportunities, applications, attendance, passports, org_user, volunteer_user):
    _, _, opp = opportunities.create(
        org_user,
        title="Animal Shelter Assistance",
        description="Walk dogs.",
        category="Animal Welfare",
        location="Shelter",
        event_date="2027-06-01",
        start_time="09:00",
        end_time="12:00",
        capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, application = applications.apply(volunteer_user, opp.opportunity_id)
    applications.approve(org_user, application)
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    attendance.verify(org_user, attendance.get_for_application(application.application_id))

    passport = passports.build(volunteer_user)
    text = passports.export_text(passport)
    assert "Alice Lee" in text
    assert "3.0" in text
    assert "Animal Shelter Assistance" in text
    assert "verified" in text.lower()
