"""Opportunity creation and lifecycle management.

Business rules enforced here (not just in the UI):
- Only the organization that owns an opportunity may edit, publish,
  unpublish, or cancel it.
- Event dates/times must be valid and the event must end after it starts.
- Capacity must be a positive integer.
"""

from datetime import datetime, timezone

from core.enums import AccountType, OpportunityStatus
from models.opportunity import Opportunity
from models.user import User
from repositories.opportunity_repository import OpportunityRepository

_DATE_FORMAT = "%Y-%m-%d"
_TIME_FORMAT = "%H:%M"


class PermissionDenied(Exception):
    pass


class OpportunityService:
    def __init__(self, repository: OpportunityRepository | None = None):
        self._repo = repository or OpportunityRepository()

    def create(
        self,
        organization: User,
        title: str,
        description: str,
        category: str,
        location: str,
        event_date: str,
        start_time: str,
        end_time: str,
        capacity: str | int,
        required_skills: list[str] | None = None,
        min_age: str | int | None = None,
        special_instructions: str = "",
        application_deadline: str = "",
    ) -> tuple[bool, str, Opportunity | None]:
        if organization.account_type != AccountType.ORG_ADMIN:
            return False, "Only organization accounts can create opportunities.", None

        ok, message = self._validate_fields(
            title, description, category, location, event_date, start_time, end_time, capacity, application_deadline
        )
        if not ok:
            return False, message, None

        min_age_value = None
        if min_age not in (None, ""):
            try:
                min_age_value = int(min_age)
                if min_age_value < 0:
                    return False, "Minimum age cannot be negative.", None
            except (TypeError, ValueError):
                return False, "Minimum age must be a whole number.", None

        opportunity = Opportunity(
            opportunity_id=OpportunityRepository.new_id(),
            organization_user_id=organization.user_id,
            title=title.strip(),
            description=description.strip(),
            category=category.strip(),
            location=location.strip(),
            event_date=event_date.strip(),
            start_time=start_time.strip(),
            end_time=end_time.strip(),
            capacity=int(capacity),
            created_at=datetime.now(timezone.utc).isoformat(),
            required_skills=[s.strip() for s in (required_skills or []) if s.strip()],
            min_age=min_age_value,
            special_instructions=special_instructions.strip(),
            application_deadline=application_deadline.strip(),
            status=OpportunityStatus.DRAFT,
        )
        self._repo.add(opportunity)
        return True, "Opportunity created as a draft.", opportunity

    def update_details(self, organization: User, opportunity: Opportunity, **fields) -> tuple[bool, str]:
        self._require_ownership(organization, opportunity)

        candidate = dict(
            title=fields.get("title", opportunity.title),
            description=fields.get("description", opportunity.description),
            category=fields.get("category", opportunity.category),
            location=fields.get("location", opportunity.location),
            event_date=fields.get("event_date", opportunity.event_date),
            start_time=fields.get("start_time", opportunity.start_time),
            end_time=fields.get("end_time", opportunity.end_time),
            capacity=fields.get("capacity", opportunity.capacity),
            application_deadline=fields.get("application_deadline", opportunity.application_deadline),
        )
        ok, message = self._validate_fields(**candidate)
        if not ok:
            return False, message

        new_min_age = opportunity.min_age
        if "min_age" in fields:
            raw_min_age = fields["min_age"]
            if raw_min_age in (None, ""):
                new_min_age = None
            else:
                try:
                    new_min_age = int(raw_min_age)
                except (TypeError, ValueError):
                    return False, "Minimum age must be a whole number."
                if new_min_age < 0:
                    return False, "Minimum age cannot be negative."

        # All fields validated - safe to mutate now that nothing can fail.
        for key in ("title", "description", "category", "location", "event_date", "start_time", "end_time"):
            setattr(opportunity, key, str(candidate[key]).strip())
        opportunity.capacity = int(candidate["capacity"])
        opportunity.application_deadline = str(candidate["application_deadline"]).strip()
        opportunity.min_age = new_min_age

        if "required_skills" in fields:
            opportunity.required_skills = [s.strip() for s in fields["required_skills"] if s.strip()]
        if "special_instructions" in fields:
            opportunity.special_instructions = fields["special_instructions"].strip()

        self._repo.update(opportunity)
        return True, "Opportunity updated."

    def publish(self, organization: User, opportunity: Opportunity) -> tuple[bool, str]:
        self._require_ownership(organization, opportunity)
        # CANCELLED is terminal - there's no path back to draft/published,
        # so a cancelled listing can't be accidentally resurrected.
        if opportunity.status == OpportunityStatus.CANCELLED:
            return False, "A cancelled opportunity cannot be published."
        opportunity.status = OpportunityStatus.PUBLISHED
        self._repo.update(opportunity)
        return True, "Opportunity published."

    def unpublish(self, organization: User, opportunity: Opportunity) -> tuple[bool, str]:
        self._require_ownership(organization, opportunity)
        if opportunity.status == OpportunityStatus.CANCELLED:
            return False, "A cancelled opportunity cannot be unpublished."
        opportunity.status = OpportunityStatus.DRAFT
        self._repo.update(opportunity)
        return True, "Opportunity moved back to draft."

    def cancel(self, organization: User, opportunity: Opportunity) -> tuple[bool, str]:
        self._require_ownership(organization, opportunity)
        opportunity.status = OpportunityStatus.CANCELLED
        self._repo.update(opportunity)
        return True, "Opportunity cancelled."

    def list_published(self) -> list[Opportunity]:
        return sorted(self._repo.list_published(), key=lambda o: (o.event_date, o.start_time))

    def list_by_organization(self, organization_user_id: str) -> list[Opportunity]:
        return sorted(
            self._repo.list_by_organization(organization_user_id),
            key=lambda o: (o.event_date, o.start_time),
        )

    def get_by_id(self, opportunity_id: str) -> Opportunity | None:
        return self._repo.get_by_id(opportunity_id)

    def _require_ownership(self, organization: User, opportunity: Opportunity) -> None:
        if organization.account_type != AccountType.ORG_ADMIN:
            raise PermissionDenied("Only organization accounts can manage opportunities.")
        if opportunity.organization_user_id != organization.user_id:
            raise PermissionDenied("Organizations can only manage their own opportunities.")

    def _validate_fields(
        self, title, description, category, location, event_date, start_time, end_time, capacity, application_deadline
    ) -> tuple[bool, str]:
        if not all(
            str(v).strip() for v in (title, description, category, location, event_date, start_time, end_time)
        ):
            return False, "Please fill out every required field."

        try:
            event_day = datetime.strptime(str(event_date).strip(), _DATE_FORMAT).date()
        except ValueError:
            return False, "Event date must be in YYYY-MM-DD format."

        try:
            start = datetime.strptime(str(start_time).strip(), _TIME_FORMAT)
            end = datetime.strptime(str(end_time).strip(), _TIME_FORMAT)
        except ValueError:
            return False, "Start and end time must be in HH:MM format."

        if end <= start:
            return False, "End time must be after start time."

        try:
            capacity_value = int(capacity)
        except (TypeError, ValueError):
            return False, "Capacity must be a whole number."
        if capacity_value <= 0:
            return False, "Capacity must be at least 1."

        if str(application_deadline).strip():
            try:
                deadline_day = datetime.strptime(str(application_deadline).strip(), _DATE_FORMAT).date()
            except ValueError:
                return False, "Application deadline must be in YYYY-MM-DD format."
            if deadline_day > event_day:
                return False, "Application deadline cannot be after the event date."

        return True, ""
