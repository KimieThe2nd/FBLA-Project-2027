"""Profile editing for both account types."""

from core.enums import AccountType
from models.user import User
from repositories.user_repository import UserRepository


class ProfileService:
    def __init__(self, repository: UserRepository | None = None):
        self._repo = repository or UserRepository()

    def update_volunteer_profile(self, user: User, **fields) -> User:
        if user.account_type != AccountType.VOLUNTEER or user.volunteer_profile is None:
            raise ValueError("User is not a volunteer account.")
        # Trusts the caller to pass real VolunteerProfile field names - the
        # UI form is what validates field contents; this layer only enforces
        # that the account itself is a volunteer.
        for key, value in fields.items():
            setattr(user.volunteer_profile, key, value)
        self._repo.update(user)
        return user

    def update_organization_profile(self, user: User, **fields) -> User:
        if user.account_type != AccountType.ORG_ADMIN or user.organization_profile is None:
            raise ValueError("User is not an organization account.")
        for key, value in fields.items():
            setattr(user.organization_profile, key, value)
        self._repo.update(user)
        return user
