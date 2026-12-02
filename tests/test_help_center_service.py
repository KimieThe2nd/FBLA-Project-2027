from services.help_center_service import HelpCenterService


def test_topics_for_role_filters_correctly():
    service = HelpCenterService()
    volunteer_topics = service.topics_for_role("volunteer")
    org_topics = service.topics_for_role("org_admin")

    assert any(t.topic_id == "apply" for t in volunteer_topics)
    assert all(t.topic_id != "create_event" for t in volunteer_topics)
    assert any(t.topic_id == "create_event" for t in org_topics)
    assert all(t.topic_id != "apply" for t in org_topics)
    # Shared topics appear for both roles.
    assert any(t.topic_id == "waitlist" for t in volunteer_topics)
    assert any(t.topic_id == "waitlist" for t in org_topics)


def test_empty_query_returns_all_topics_for_role():
    service = HelpCenterService()
    assert service.search("", "volunteer") == service.topics_for_role("volunteer")


def test_search_matches_relevant_topic_by_keyword():
    service = HelpCenterService()
    results = service.search("how do I verify hours", "org_admin")
    assert results
    assert results[0].topic_id == "verify_hours"


def test_search_never_returns_topic_for_wrong_role():
    service = HelpCenterService()
    results = service.search("create a new opportunity", "volunteer")
    assert all(t.topic_id != "create_event" for t in results)


def test_search_with_no_matches_returns_empty():
    service = HelpCenterService()
    results = service.search("completely unrelated gibberish query xyz", "volunteer")
    assert results == []
