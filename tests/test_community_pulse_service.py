from datetime import date, timedelta

import pytest

from repositories.application_repository import ApplicationRepository
from repositories.opportunity_repository import OpportunityRepository
from services.application_service import ApplicationService
from services.auth_service import AuthService
from services.community_pulse_service import CommunityPulseService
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
def opportunities(opportunity_repo):
    return OpportunityService(repository=opportunity_repo)


@pytest.fixture
def applications(application_repo, opportunity_repo):
    return ApplicationService(application_repository=application_repo, opportunity_repository=opportunity_repo)


@pytest.fixture
def pulse(opportunity_repo, application_repo):
    return CommunityPulseService(
        opportunity_service=OpportunityService(repository=opportunity_repo),
        application_service=ApplicationService(application_repository=application_repo, opportunity_repository=opportunity_repo),
    )


@pytest.fixture
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Community Food Network", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


def test_urgent_understaffed_event_ranks_highest(opportunities, pulse, org_user):
    soon = (date.today() + timedelta(days=1)).isoformat()
    far = (date.today() + timedelta(days=60)).isoformat()

    _, _, urgent_opp = opportunities.create(
        org_user,
        title="Weekend Food Distribution",
        description="Needs many hands.",
        category="Hunger Relief",
        location="Community Center",
        event_date=soon,
        start_time="09:00",
        end_time="12:00",
        capacity=10,
    )
    opportunities.publish(org_user, urgent_opp)

    _, _, distant_opp = opportunities.create(
        org_user,
        title="Spring Fundraiser",
        description="Far off and nearly full.",
        category="Hunger Relief",
        location="Community Center",
        event_date=far,
        start_time="09:00",
        end_time="12:00",
        capacity=10,
    )
    opportunities.publish(org_user, distant_opp)

    insights = pulse.staffing_insights(org_user.user_id)
    assert insights[0].opportunity.opportunity_id == urgent_opp.opportunity_id
    assert insights[0].priority_label in ("High", "Medium")


def test_fully_staffed_event_excluded(opportunities, applications, pulse, org_user, auth):
    soon = (date.today() + timedelta(days=1)).isoformat()
    _, _, opp = opportunities.create(
        org_user,
        title="Small Cleanup Crew",
        description="Only needs one person.",
        category="Environment",
        location="Park",
        event_date=soon,
        start_time="09:00",
        end_time="10:00",
        capacity=1,
    )
    opportunities.publish(org_user, opp)

    _, _, volunteer = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    _, _, application = applications.apply(volunteer, opp.opportunity_id)
    applications.approve(org_user, application)

    insights = pulse.staffing_insights(org_user.user_id)
    assert all(i.opportunity.opportunity_id != opp.opportunity_id for i in insights)


def test_past_event_excluded(opportunities, pulse, org_user):
    past = (date.today() - timedelta(days=5)).isoformat()
    _, _, opp = opportunities.create(
        org_user,
        title="Past Event",
        description="Already happened.",
        category="Environment",
        location="Park",
        event_date=past,
        start_time="09:00",
        end_time="10:00",
        capacity=5,
    )
    opportunities.publish(org_user, opp)

    insights = pulse.staffing_insights(org_user.user_id)
    assert insights == []
