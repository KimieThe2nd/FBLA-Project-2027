import pytest

from core.enums import AccountType, Theme
from services.preferences_service import PreferencesService


@pytest.fixture
def preferences(tmp_path):
    return PreferencesService(path=str(tmp_path / "preferences.json"))


def test_default_theme_is_light(preferences):
    assert preferences.get_theme() == Theme.LIGHT


def test_set_theme_persists(preferences):
    preferences.set_theme(Theme.DARK)
    assert preferences.get_theme() == Theme.DARK


def test_onboarding_not_seen_by_default(preferences):
    assert not preferences.has_seen_onboarding(AccountType.VOLUNTEER)
    assert not preferences.has_seen_onboarding(AccountType.ORG_ADMIN)


def test_marking_onboarding_seen_is_per_role(preferences):
    preferences.mark_onboarding_seen(AccountType.VOLUNTEER)
    assert preferences.has_seen_onboarding(AccountType.VOLUNTEER)
    assert not preferences.has_seen_onboarding(AccountType.ORG_ADMIN)


def test_reduced_motion_defaults_off_and_persists(preferences):
    assert preferences.get_reduced_motion() is False
    preferences.set_reduced_motion(True)
    assert preferences.get_reduced_motion() is True


def test_show_toasts_defaults_on_and_persists(preferences):
    assert preferences.get_show_toasts() is True
    preferences.set_show_toasts(False)
    assert preferences.get_show_toasts() is False
