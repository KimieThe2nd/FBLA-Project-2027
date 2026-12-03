"""Shared enumerations used across models, services, and UI."""

from enum import Enum

# Each enum subclasses str so its .value round-trips through json.dump/load
# without a custom encoder, and so `status == "approved"` works directly -
# useful since repositories store these as plain JSON string fields.


class AccountType(str, Enum):
    VOLUNTEER = "volunteer"
    ORG_ADMIN = "org_admin"


class Theme(str, Enum):
    LIGHT = "light"
    DARK = "dark"


class OpportunityStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"


class ApplicationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    WAITLISTED = "waitlisted"
    WITHDRAWN = "withdrawn"


class AttendanceStatus(str, Enum):
    NOT_MARKED = "not_marked"
    PRESENT = "present"
    ABSENT = "absent"
