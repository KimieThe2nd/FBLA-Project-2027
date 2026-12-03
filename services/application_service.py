"""Application lifecycle: apply, withdraw, approve, reject, waitlist.

Business rules enforced here:
- A volunteer cannot have two active applications to the same opportunity.
- Cancelled or draft (unpublished) opportunities cannot accept applications.
- An organization can only decide on applications to its own opportunities.
- Approval respects the opportunity's capacity.
- Volunteers cannot approve their own applications (approve/reject require
  an ORG_ADMIN caller, checked independently of whatever the UI shows).
- Withdrawing an approved application frees its seat and automatically
  promotes the longest-waiting waitlisted applicant, if capacity allows.
- Approving an application that overlaps another approved shift for the
  same volunteer still succeeds (it's the organization's call), but the
  caller is told about the conflict so it can warn the admin.
"""

from datetime import datetime, timezone

from core.enums import AccountType, ApplicationStatus, OpportunityStatus
from models.application import Application
from models.opportunity import Opportunity
from models.user import User
from repositories.application_repository import ApplicationRepository
from repositories.opportunity_repository import OpportunityRepository
from services.opportunity_service import PermissionDenied

_WITHDRAWABLE_STATUSES = (ApplicationStatus.PENDING, ApplicationStatus.APPROVED, ApplicationStatus.WAITLISTED)


def _parse_time(value: str):
    return datetime.strptime(value, "%H:%M")


def shifts_overlap(a: Opportunity, b: Opportunity) -> bool:
    if a.event_date != b.event_date:
        return False
    return _parse_time(a.start_time) < _parse_time(b.end_time) and _parse_time(b.start_time) < _parse_time(a.end_time)


class ApplicationService:
    def __init__(
        self,
        application_repository: ApplicationRepository | None = None,
        opportunity_repository: OpportunityRepository | None = None,
    ):
        self._applications = application_repository or ApplicationRepository()
        self._opportunities = opportunity_repository or OpportunityRepository()

    def apply(self, volunteer: User, opportunity_id: str) -> tuple[bool, str, Application | None]:
        if volunteer.account_type != AccountType.VOLUNTEER:
            return False, "Only volunteer accounts can apply to opportunities.", None

        opportunity = self._opportunities.get_by_id(opportunity_id)
        if opportunity is None:
            return False, "That opportunity no longer exists.", None
        if opportunity.status != OpportunityStatus.PUBLISHED:
            return False, "This opportunity is not currently accepting applications.", None
        if self._applications.has_active_application(opportunity_id, volunteer.user_id):
            return False, "You've already applied to this opportunity.", None

        application = Application(
            application_id=ApplicationRepository.new_id(),
            opportunity_id=opportunity_id,
            volunteer_user_id=volunteer.user_id,
            applied_at=datetime.now(timezone.utc).isoformat(),
            status=ApplicationStatus.PENDING,
        )
        self._applications.add(application)
        return True, "Application submitted.", application

    def withdraw(self, volunteer: User, application: Application) -> tuple[bool, str]:
        if application.volunteer_user_id != volunteer.user_id:
            raise PermissionDenied("You can only withdraw your own applications.")
        if application.status not in _WITHDRAWABLE_STATUSES:
            return False, "This application can no longer be withdrawn."

        was_approved = application.status == ApplicationStatus.APPROVED
        application.status = ApplicationStatus.WITHDRAWN
        application.decided_at = datetime.now(timezone.utc).isoformat()
        self._applications.update(application)

        if was_approved:
            self._promote_from_waitlist(application.opportunity_id)
        return True, "Application withdrawn."

    def approve(self, organization: User, application: Application) -> tuple[bool, str]:
        opportunity = self._require_decision_rights(organization, application)
        if application.status != ApplicationStatus.PENDING:
            return False, "Only a pending application can be approved."

        remaining = opportunity.capacity - self._applications.count_approved(opportunity.opportunity_id)
        if remaining <= 0:
            return False, "This opportunity is already at capacity."

        application.status = ApplicationStatus.APPROVED
        application.decided_at = datetime.now(timezone.utc).isoformat()
        self._applications.update(application)

        conflict = self.find_schedule_conflict(application.volunteer_user_id, opportunity)
        if conflict is not None:
            return True, f'Application approved. Warning: this overlaps "{conflict.title}" on the same day for this volunteer.'
        return True, "Application approved."

    def reject(self, organization: User, application: Application) -> tuple[bool, str]:
        self._require_decision_rights(organization, application)
        if application.status != ApplicationStatus.PENDING:
            return False, "Only a pending application can be rejected."

        application.status = ApplicationStatus.REJECTED
        application.decided_at = datetime.now(timezone.utc).isoformat()
        self._applications.update(application)
        return True, "Application rejected."

    def waitlist(self, organization: User, application: Application) -> tuple[bool, str]:
        self._require_decision_rights(organization, application)
        if application.status != ApplicationStatus.PENDING:
            return False, "Only a pending application can be waitlisted."

        application.status = ApplicationStatus.WAITLISTED
        application.decided_at = datetime.now(timezone.utc).isoformat()
        self._applications.update(application)
        return True, "Application waitlisted."

    def find_schedule_conflict(self, volunteer_user_id: str, opportunity: Opportunity) -> Opportunity | None:
        """Return another opportunity the volunteer is already approved for
        that overlaps `opportunity`'s date/time, or None."""
        for other_application in self._applications.list_by_volunteer(volunteer_user_id):
            if other_application.status != ApplicationStatus.APPROVED:
                continue
            if other_application.opportunity_id == opportunity.opportunity_id:
                continue
            other = self._opportunities.get_by_id(other_application.opportunity_id)
            if other is not None and shifts_overlap(other, opportunity):
                return other
        return None

    def list_for_volunteer(self, volunteer_user_id: str) -> list[Application]:
        return sorted(self._applications.list_by_volunteer(volunteer_user_id), key=lambda a: a.applied_at, reverse=True)

    def list_for_opportunity(self, opportunity_id: str) -> list[Application]:
        return sorted(self._applications.list_by_opportunity(opportunity_id), key=lambda a: a.applied_at)

    def list_for_organization(self, organization_user_id: str) -> list[Application]:
        opportunity_ids = {
            o.opportunity_id for o in self._opportunities.list_by_organization(organization_user_id)
        }
        return sorted(
            (a for a in self._applications.all() if a.opportunity_id in opportunity_ids),
            key=lambda a: a.applied_at,
        )

    def remaining_capacity(self, opportunity_id: str) -> int:
        opportunity = self._opportunities.get_by_id(opportunity_id)
        if opportunity is None:
            return 0
        return max(0, opportunity.capacity - self._applications.count_approved(opportunity_id))

    def has_active_application(self, opportunity_id: str, volunteer_user_id: str) -> bool:
        return self._applications.has_active_application(opportunity_id, volunteer_user_id)

    def _promote_from_waitlist(self, opportunity_id: str) -> Application | None:
        opportunity = self._opportunities.get_by_id(opportunity_id)
        if opportunity is None:
            return None
        remaining = opportunity.capacity - self._applications.count_approved(opportunity_id)
        if remaining <= 0:
            return None

        # Sorted oldest-first so [0] is the longest-waiting applicant - the
        # FIFO promotion rule promised in this module's docstring.
        waitlisted = sorted(
            (a for a in self._applications.list_by_opportunity(opportunity_id) if a.status == ApplicationStatus.WAITLISTED),
            key=lambda a: a.applied_at,
        )
        if not waitlisted:
            return None

        promoted = waitlisted[0]
        promoted.status = ApplicationStatus.APPROVED
        promoted.decided_at = datetime.now(timezone.utc).isoformat()
        self._applications.update(promoted)
        return promoted

    def _require_decision_rights(self, organization: User, application: Application):
        # This is the actual enforcement point for "volunteers can't approve
        # their own applications" - it re-checks the real account_type
        # rather than trusting that the caller only reached here through an
        # org-admin screen.
        if organization.account_type != AccountType.ORG_ADMIN:
            raise PermissionDenied("Only organization accounts can decide on applications.")
        opportunity = self._opportunities.get_by_id(application.opportunity_id)
        if opportunity is None or opportunity.organization_user_id != organization.user_id:
            raise PermissionDenied("Organizations can only decide on applications to their own opportunities.")
        return opportunity
