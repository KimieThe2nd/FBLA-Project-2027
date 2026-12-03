"""User account and profile data models.

A User always has exactly one of volunteer_profile / organization_profile
populated, matching its account_type. Both profile types are edited through
services/profile_service.py, never written directly from the UI layer.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from core.enums import AccountType


@dataclass
class VolunteerProfile:
    first_name: str = ""
    last_name: str = ""
    location: str = ""
    age: int | None = None
    interests: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    availability: list[str] = field(default_factory=list)
    preferred_categories: list[str] = field(default_factory=list)
    goals: str = ""

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class OrganizationProfile:
    organization_name: str = ""
    contact_name: str = ""
    description: str = ""
    mission: str = ""
    location: str = ""
    cause_categories: list[str] = field(default_factory=list)
    contact_phone: str = ""


@dataclass
class User:
    user_id: str
    email: str
    account_type: AccountType
    password_hash: str
    salt: str
    created_at: str
    volunteer_profile: VolunteerProfile | None = None
    organization_profile: OrganizationProfile | None = None

    @property
    def display_name(self) -> str:
        # Falls back to email at every step so the UI never has to show a
        # blank name for an account that hasn't finished its profile yet.
        if self.account_type == AccountType.ORG_ADMIN and self.organization_profile:
            return self.organization_profile.organization_name or self.email
        if self.volunteer_profile and self.volunteer_profile.full_name:
            return self.volunteer_profile.full_name
        return self.email

    def to_dict(self) -> dict:
        data = asdict(self)
        data["account_type"] = self.account_type.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        account_type = AccountType(data["account_type"])
        volunteer_profile = (
            VolunteerProfile(**data["volunteer_profile"])
            if data.get("volunteer_profile") is not None
            else None
        )
        organization_profile = (
            OrganizationProfile(**data["organization_profile"])
            if data.get("organization_profile") is not None
            else None
        )
        return cls(
            user_id=data["user_id"],
            email=data["email"],
            account_type=account_type,
            password_hash=data["password_hash"],
            salt=data["salt"],
            created_at=data["created_at"],
            volunteer_profile=volunteer_profile,
            organization_profile=organization_profile,
        )
