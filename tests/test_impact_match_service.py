import pytest

from repositories.opportunity_repository import OpportunityRepository
from services.auth_service import AuthService
from services.impact_match_service import ImpactMatchService
from services.opportunity_service import OpportunityService
from services.profile_service import ProfileService


@pytest.fixture
def auth(user_repo):
    return AuthService(repository=user_repo)


@pytest.fixture
def profiles(user_repo):
    return ProfileService(repository=user_repo)


@pytest.fixture
def opportunity_repo(tmp_path):
    return OpportunityRepository(path=str(tmp_path / "opportunities.json"))


@pytest.fixture
def opportunities(opportunity_repo):
    return OpportunityService(repository=opportunity_repo)


@pytest.fixture
def impact_match(opportunity_repo):
    return ImpactMatchService(opportunity_service=OpportunityService(repository=opportunity_repo))


@pytest.fixture
def org_user(auth):
    _, _, user = auth.signup_organization(
        "Bright Futures Tutoring", "Jordan Lee", "org@example.com", "orgpass1", "orgpass1"
    )
    return user


def test_strong_match_scores_high(auth, profiles, opportunities, impact_match, org_user):
    _, _, volunteer = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    profiles.update_volunteer_profile(
        volunteer,
        location="Springfield",
        preferred_categories=["Education"],
        skills=["Tutoring"],
        availability=["Saturday"],
        interests=["Education"],
    )

    _, _, opp = opportunities.create(
        org_user,
        title="Elementary School Tutoring",
        description="Tutor 3rd graders in reading on weekends.",
        category="Education",
        location="Springfield Elementary",
        event_date="2027-05-01",  # a Saturday
        start_time="10:00",
        end_time="12:00",
        capacity=3,
        required_skills=["Tutoring"],
    )
    opportunities.publish(org_user, opp)

    result = impact_match.score(volunteer, opp)
    assert result.eligible
    assert result.score >= 90, result.reasons
    assert any("Education" in r for r in result.reasons)


def test_unrelated_opportunity_scores_low(auth, profiles, opportunities, impact_match, org_user):
    _, _, volunteer = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    profiles.update_volunteer_profile(volunteer, preferred_categories=["Education"], skills=["Tutoring"])

    _, _, opp = opportunities.create(
        org_user,
        title="Beach Cleanup",
        description="Pick up litter.",
        category="Environment",
        location="Unrelated Town",
        event_date="2027-05-02",
        start_time="09:00",
        end_time="11:00",
        capacity=5,
        required_skills=["Heavy Lifting"],
    )
    opportunities.publish(org_user, opp)

    result = impact_match.score(volunteer, opp)
    assert result.score <= 20


def test_ineligible_opportunity_excluded_from_recommendations(auth, profiles, opportunities, impact_match, org_user):
    _, _, volunteer = auth.signup_volunteer("Casey", "Young", "casey@example.com", "secret1", "secret1")
    profiles.update_volunteer_profile(volunteer, age=16, preferred_categories=["Hunger Relief"])

    _, _, adult_only_opp = opportunities.create(
        org_user,
        title="Overnight Shelter Support",
        description="Requires an adult volunteer.",
        category="Hunger Relief",
        location="Downtown Shelter",
        event_date="2027-06-01",
        start_time="20:00",
        end_time="23:00",
        capacity=2,
        min_age=21,
    )
    opportunities.publish(org_user, adult_only_opp)

    result = impact_match.score(volunteer, adult_only_opp)
    assert not result.eligible
    assert result.ineligible_reason is not None

    recommendations = impact_match.recommended_for(volunteer)
    assert all(r.opportunity.opportunity_id != adult_only_opp.opportunity_id for r in recommendations)


def test_recommended_for_sorts_by_score_descending(auth, profiles, opportunities, impact_match, org_user):
    _, _, volunteer = auth.signup_volunteer("Alice", "Lee", "alice@example.com", "secret1", "secret1")
    profiles.update_volunteer_profile(volunteer, preferred_categories=["Education"])

    _, _, strong = opportunities.create(
        org_user,
        title="Tutoring Session",
        description="Education event.",
        category="Education",
        location="Somewhere",
        event_date="2027-06-01",
        start_time="09:00",
        end_time="11:00",
        capacity=3,
    )
    opportunities.publish(org_user, strong)

    _, _, weak = opportunities.create(
        org_user,
        title="Random Event",
        description="Unrelated event.",
        category="Environment",
        location="Elsewhere",
        event_date="2027-06-02",
        start_time="09:00",
        end_time="11:00",
        capacity=3,
    )
    opportunities.publish(org_user, weak)

    recommendations = impact_match.recommended_for(volunteer)
    assert recommendations[0].opportunity.opportunity_id == strong.opportunity_id
    assert recommendations[0].score >= recommendations[1].score
