import pytest

from repositories.user_repository import UserRepository


@pytest.fixture
def user_repo(tmp_path):
    return UserRepository(path=str(tmp_path / "users.json"))
