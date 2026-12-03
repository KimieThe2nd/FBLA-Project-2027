"""Signup and login business logic.

This is the only place account_type is ever assigned to a user. Login always
returns the role stored on the account; a caller's UI selection (e.g. which
tab was active on the login screen) must never be treated as authorization.
"""

from datetime import datetime, timezone

from core.enums import AccountType
from core.security import hash_password, verify_password
from core.validation import is_valid_email, is_valid_password
from models.user import OrganizationProfile, User, VolunteerProfile
from repositories.user_repository import UserRepository


class AuthService:
    def __init__(self, repository: UserRepository | None = None):
        self._repo = repository or UserRepository()

    def signup_volunteer(
        self, first_name: str, last_name: str, email: str, password: str, confirm_password: str
    ) -> tuple[bool, str, User | None]:
        ok, message = self._validate_signup(first_name, last_name, email, password, confirm_password)
        if not ok:
            return False, message, None

        user = self._create_user(email, password, AccountType.VOLUNTEER)
        user.volunteer_profile = VolunteerProfile(
            first_name=first_name.strip(), last_name=last_name.strip()
        )
        self._repo.add(user)
        return True, "Account created successfully.", user

    def signup_organization(
        self,
        organization_name: str,
        contact_name: str,
        email: str,
        password: str,
        confirm_password: str,
    ) -> tuple[bool, str, User | None]:
        ok, message = self._validate_signup(
            organization_name, contact_name, email, password, confirm_password
        )
        if not ok:
            return False, message, None

        user = self._create_user(email, password, AccountType.ORG_ADMIN)
        user.organization_profile = OrganizationProfile(
            organization_name=organization_name.strip(), contact_name=contact_name.strip()
        )
        self._repo.add(user)
        return True, "Organization account created successfully.", user

    def change_password(
        self, user: User, current_password: str, new_password: str, confirm_password: str
    ) -> tuple[bool, str]:
        if not current_password or not new_password or not confirm_password:
            return False, "Please fill out every field."

        # Re-verifying the current password here (not just trusting that the
        # caller is already logged in) means a shared/unlocked computer can't
        # be used to silently take over an account by changing its password.
        if not verify_password(current_password, user.password_hash, user.salt):
            return False, "Current password is incorrect."

        if new_password != confirm_password:
            return False, "New passwords do not match."

        if not is_valid_password(new_password):
            return False, "New password must be at least 6 characters."

        password_hash, salt = hash_password(new_password)
        user.password_hash = password_hash
        user.salt = salt
        self._repo.update(user)
        return True, "Password changed successfully."

    def login(self, email: str, password: str) -> tuple[bool, str, User | None]:
        email = email.strip().lower()
        if not email or not password:
            return False, "Please enter both email and password.", None

        user = self._repo.get_by_email(email)
        if user is None:
            return False, "No account found with that email.", None

        if not verify_password(password, user.password_hash, user.salt):
            return False, "Incorrect password.", None

        return True, "Login successful.", user

    def _validate_signup(
        self, name_field_1: str, name_field_2: str, email: str, password: str, confirm_password: str
    ) -> tuple[bool, str]:
        if not name_field_1.strip() or not name_field_2.strip() or not email.strip() or not password or not confirm_password:
            return False, "Please fill out every field."

        if not is_valid_email(email):
            return False, "Please enter a valid email address."

        if password != confirm_password:
            return False, "Passwords do not match."

        if not is_valid_password(password):
            return False, "Password must be at least 6 characters."

        if self._repo.email_exists(email):
            return False, "An account with this email already exists."

        return True, ""

    def _create_user(self, email: str, password: str, account_type: AccountType) -> User:
        password_hash, salt = hash_password(password)
        return User(
            user_id=UserRepository.new_id(),
            email=email.strip().lower(),
            account_type=account_type,
            password_hash=password_hash,
            salt=salt,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
