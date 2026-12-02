import pytest

from core.enums import AttendanceStatus
from repositories.application_repository import ApplicationRepository
from repositories.attendance_repository import AttendanceRepository
from repositories.opportunity_repository import OpportunityRepository
from services.application_service import ApplicationService
from services.attendance_service import AttendanceService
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
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Bright Futures Tutoring", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


@pytest.fixture
def volunteer_user(auth):
    _, _, user = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    return user


@pytest.fixture
def approved_application(opportunities, applications, org_user, volunteer_user):
    _, _, opp = opportunities.create(
        org_user,
        title="Elementary School Tutoring",
        description="Tutor 3rd graders in reading.",
        category="Education",
        location="Maple Street Elementary",
        event_date="2027-05-01",
        start_time="14:00",
        end_time="16:00",
        capacity=3,
    )
    opportunities.publish(org_user, opp)
    _, _, app = applications.apply(volunteer_user, opp.opportunity_id)
    applications.approve(org_user, app)
    return app, opp


def test_mark_present_computes_hours_from_schedule(attendance, org_user, approved_application):
    application, opportunity = approved_application
    ok, message, record = attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    assert ok, message
    assert record.hours == 2.0
    assert record.check_in_time is not None and record.check_out_time is not None


def test_mark_absent_zeroes_hours(attendance, org_user, approved_application):
    application, _ = approved_application
    ok, message, record = attendance.mark(org_user, application, AttendanceStatus.ABSENT)
    assert ok, message
    assert record.hours == 0.0
    assert record.check_in_time is None


def test_marking_again_updates_same_record_not_a_duplicate(attendance, org_user, approved_application):
    application, _ = approved_application
    attendance.mark(org_user, application, AttendanceStatus.ABSENT)
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)

    records = attendance.list_for_volunteer(application.volunteer_user_id)
    assert len(records) == 1
    assert records[0].status == AttendanceStatus.PRESENT


def test_cannot_mark_attendance_for_pending_application(attendance, org_user, opportunities, applications, volunteer_user):
    _, _, opp = opportunities.create(
        org_user,
        title="Weekend Food Distribution",
        description="Pack boxes.",
        category="Hunger Relief",
        location="Community Center",
        event_date="2027-05-02",
        start_time="09:00",
        end_time="12:00",
        capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, pending_app = applications.apply(volunteer_user, opp.opportunity_id)

    ok, message, record = attendance.mark(org_user, pending_app, AttendanceStatus.PRESENT)
    assert not ok and record is None
    assert "approved" in message.lower()


def test_other_organization_cannot_mark_attendance(attendance, auth, approved_application):
    application, _ = approved_application
    _, _, other_org = auth.signup_organization(
        "Green Coast Initiative", "Sam Rivera", "other-org@example.com", "orgpass1", "orgpass1"
    )
    with pytest.raises(PermissionDenied):
        attendance.mark(other_org, application, AttendanceStatus.PRESENT)


def test_verify_requires_present_status(attendance, org_user, approved_application):
    application, _ = approved_application
    attendance.mark(org_user, application, AttendanceStatus.ABSENT)
    record = attendance.get_for_application(application.application_id)

    ok, message = attendance.verify(org_user, record)
    assert not ok
    assert "present" in message.lower()


def test_verify_then_cannot_reverify_or_remark(attendance, org_user, approved_application):
    application, _ = approved_application
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    record = attendance.get_for_application(application.application_id)

    ok, message = attendance.verify(org_user, record)
    assert ok, message

    ok, message = attendance.verify(org_user, record)
    assert not ok and "already" in message.lower()

    ok, message, _ = attendance.mark(org_user, application, AttendanceStatus.ABSENT)
    assert not ok and "verified" in message.lower()


def test_verified_and_pending_hours_totals(attendance, org_user, approved_application):
    application, _ = approved_application
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    record = attendance.get_for_application(application.application_id)

    assert attendance.pending_hours(application.volunteer_user_id) == 2.0
    assert attendance.verified_hours(application.volunteer_user_id) == 0.0

    attendance.verify(org_user, record)

    assert attendance.pending_hours(application.volunteer_user_id) == 0.0
    assert attendance.verified_hours(application.volunteer_user_id) == 2.0


def test_cannot_verify_overlapping_already_verified_shift(
    attendance, opportunities, applications, org_user, volunteer_user, approved_application
):
    application, opportunity = approved_application
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    record = attendance.get_for_application(application.application_id)
    attendance.verify(org_user, record)

    # Second opportunity overlapping the first one's time, same org
    _, _, overlapping_opp = opportunities.create(
        org_user,
        title="Overlapping Tutoring Session",
        description="Same time slot as the first session.",
        category="Education",
        location="Maple Street Elementary",
        event_date=opportunity.event_date,
        start_time="15:00",
        end_time="17:00",
        capacity=3,
    )
    opportunities.publish(org_user, overlapping_opp)
    _, _, app2 = applications.apply(volunteer_user, overlapping_opp.opportunity_id)
    applications.approve(org_user, app2)

    attendance.mark(org_user, app2, AttendanceStatus.PRESENT)
    record2 = attendance.get_for_application(app2.application_id)
    ok, message = attendance.verify(org_user, record2)
    assert not ok
    assert "overlap" in message.lower()
