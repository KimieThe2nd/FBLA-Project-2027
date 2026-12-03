import csv
import io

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
from services.report_service import ReportService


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
def reports(opportunity_repo, application_repo, attendance_repo, user_repo):
    opp_service = OpportunityService(repository=opportunity_repo)
    app_service = ApplicationService(application_repository=application_repo, opportunity_repository=opportunity_repo)
    att_service = AttendanceService(
        attendance_repository=attendance_repo, application_repository=application_repo, opportunity_repository=opportunity_repo
    )
    return ReportService(
        analytics_service=AnalyticsService(opportunity_service=opp_service, application_service=app_service, attendance_service=att_service),
        opportunity_service=opp_service,
        application_service=app_service,
        attendance_service=att_service,
        user_repository=user_repo,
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


def _complete_event(opportunities, applications, attendance, org_user, volunteer_user):
    _, _, opp = opportunities.create(
        org_user, title="Animal Shelter Assistance", description="d", category="Animal Welfare",
        location="Shelter", event_date="2027-06-01", start_time="09:00", end_time="12:00", capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, application = applications.apply(volunteer_user, opp.opportunity_id)
    applications.approve(org_user, application)
    attendance.mark(org_user, application, AttendanceStatus.PRESENT)
    attendance.verify(org_user, attendance.get_for_application(application.application_id))
    return opp


def test_organization_summary_csv_has_expected_rows(opportunities, applications, attendance, reports, org_user, volunteer_user):
    _complete_event(opportunities, applications, attendance, org_user, volunteer_user)
    csv_text = reports.organization_csv(org_user, "summary")
    rows = list(csv.reader(io.StringIO(csv_text)))
    metrics = {row[0]: row[1] for row in rows[1:]}
    assert metrics["Total Opportunities"] == "1"
    assert metrics["Verified Hours"] == "3.0"


def test_organization_volunteer_list_csv_includes_volunteer(opportunities, applications, attendance, reports, org_user, volunteer_user):
    _complete_event(opportunities, applications, attendance, org_user, volunteer_user)
    csv_text = reports.organization_csv(org_user, "volunteer_list")
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows[0] == ["Volunteer Name", "Email", "Opportunity", "Event Date", "Status", "Verified Hours"]
    assert any(row[0] == "Alice Lee" and row[5] == "3.0" for row in rows[1:])


def test_organization_category_breakdown_csv(opportunities, applications, attendance, reports, org_user, volunteer_user):
    _complete_event(opportunities, applications, attendance, org_user, volunteer_user)
    csv_text = reports.organization_csv(org_user, "category_breakdown")
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows[1] == ["Animal Welfare", "1", "1", "1"]


def test_invalid_report_type_raises(reports, org_user):
    with pytest.raises(ValueError):
        reports.organization_csv(org_user, "not_a_real_type")


def test_organization_text_summary_reports_no_data_cleanly(reports, org_user):
    text = reports.organization_text_summary(org_user)
    assert "Not enough data" in text
    assert org_user.display_name in text


def test_volunteer_hours_csv(opportunities, applications, attendance, reports, org_user, volunteer_user):
    _complete_event(opportunities, applications, attendance, org_user, volunteer_user)
    csv_text = reports.volunteer_hours_csv(volunteer_user)
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows[0] == ["Date", "Opportunity", "Organization", "Category", "Hours", "Verified"]
    assert rows[1][1] == "Animal Shelter Assistance"
    assert rows[1][5] == "Yes"


def test_opportunities_csv_includes_expected_fields(opportunities, applications, reports, org_user, volunteer_user):
    _, _, opp = opportunities.create(
        org_user, title="Beach Cleanup", description="d", category="Environment",
        location="Shore", event_date="2027-07-04", start_time="09:00", end_time="12:00", capacity=5,
    )
    opportunities.publish(org_user, opp)
    _, _, application = applications.apply(volunteer_user, opp.opportunity_id)
    applications.approve(org_user, application)

    csv_text = reports.opportunities_csv([opp])
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows[0] == [
        "Title", "Organization", "Category", "Location", "Event Date", "Start Time", "End Time", "Capacity", "Spots Remaining",
    ]
    assert rows[1][0] == "Beach Cleanup"
    assert rows[1][1] == org_user.display_name
    assert rows[1][8] == "4"


def test_opportunities_csv_empty_list_is_header_only(reports):
    csv_text = reports.opportunities_csv([])
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert len(rows) == 1
