"""Attendance marking and service-hour verification.

Business rules enforced here:
- Only an approved application can have attendance recorded.
- One attendance record per application (marking again updates the
  existing record instead of creating a duplicate).
- A verified record is locked - it cannot be re-marked or re-verified.
- Only a "present" record can be verified, and only once.
- Verifying a shift that overlaps another already-verified shift for the
  same volunteer is blocked, so a volunteer's verified hours can never
  double-count overlapping time.
- Hours are always derived from the opportunity's own validated start/end
  time, so an "impossible duration" (end before start, etc.) can't occur.
"""

from datetime import datetime, timezone

from core.enums import AccountType, ApplicationStatus, AttendanceStatus
from models.application import Application
from models.attendance import AttendanceRecord
from models.user import User
from repositories.application_repository import ApplicationRepository
from repositories.attendance_repository import AttendanceRepository
from repositories.opportunity_repository import OpportunityRepository
from services.application_service import shifts_overlap
from services.opportunity_service import PermissionDenied


def _hours_between(start_time: str, end_time: str) -> float:
    start = datetime.strptime(start_time, "%H:%M")
    end = datetime.strptime(end_time, "%H:%M")
    return round((end - start).total_seconds() / 3600, 2)


class AttendanceService:
    def __init__(
        self,
        attendance_repository: AttendanceRepository | None = None,
        application_repository: ApplicationRepository | None = None,
        opportunity_repository: OpportunityRepository | None = None,
    ):
        self._attendance = attendance_repository or AttendanceRepository()
        self._applications = application_repository or ApplicationRepository()
        self._opportunities = opportunity_repository or OpportunityRepository()

    def mark(
        self, organization: User, application: Application, status: AttendanceStatus
    ) -> tuple[bool, str, AttendanceRecord | None]:
        opportunity = self._require_rights(organization, application)
        if application.status != ApplicationStatus.APPROVED:
            return False, "Only an approved application can have attendance recorded.", None

        record = self._attendance.get_by_application(application.application_id)
        if record is not None and record.verified:
            return False, "This attendance record has already been verified and can't be changed.", None

        now = datetime.now(timezone.utc).isoformat()
        if record is None:
            record = AttendanceRecord(
                attendance_id=AttendanceRepository.new_id(),
                application_id=application.application_id,
                opportunity_id=opportunity.opportunity_id,
                volunteer_user_id=application.volunteer_user_id,
                organization_user_id=organization.user_id,
                created_at=now,
            )
            is_new = True
        else:
            is_new = False

        record.status = status
        if status == AttendanceStatus.PRESENT:
            # Check-in/out times are the opportunity's own scheduled start/
            # end, not a real clock reading - there's no manual time editor
            # yet, so this is what keeps hours always derivable and valid.
            record.check_in_time = f"{opportunity.event_date}T{opportunity.start_time}:00"
            record.check_out_time = f"{opportunity.event_date}T{opportunity.end_time}:00"
            record.hours = _hours_between(opportunity.start_time, opportunity.end_time)
        else:
            record.check_in_time = None
            record.check_out_time = None
            record.hours = 0.0

        if is_new:
            self._attendance.add(record)
        else:
            self._attendance.update(record)
        return True, "Attendance recorded.", record

    def verify(self, organization: User, record: AttendanceRecord) -> tuple[bool, str]:
        if organization.account_type != AccountType.ORG_ADMIN or record.organization_user_id != organization.user_id:
            raise PermissionDenied("Organizations can only verify attendance for their own opportunities.")

        if record.status != AttendanceStatus.PRESENT:
            return False, "Only a record marked present can be verified."
        if record.verified:
            return False, "This record has already been verified."

        opportunity = self._opportunities.get_by_id(record.opportunity_id)
        if opportunity is not None:
            conflict = self._find_verified_overlap(record.volunteer_user_id, opportunity, exclude_id=record.attendance_id)
            if conflict is not None:
                return False, f'This shift overlaps an already-verified shift ("{conflict.title}") for this volunteer.'

        record.verified = True
        record.verified_at = datetime.now(timezone.utc).isoformat()
        self._attendance.update(record)
        return True, "Hours verified."

    def get_for_application(self, application_id: str) -> AttendanceRecord | None:
        return self._attendance.get_by_application(application_id)

    def list_for_volunteer(self, volunteer_user_id: str) -> list[AttendanceRecord]:
        return self._attendance.list_by_volunteer(volunteer_user_id)

    def list_for_organization(self, organization_user_id: str) -> list[AttendanceRecord]:
        return self._attendance.list_by_organization(organization_user_id)

    def verified_hours(self, volunteer_user_id: str) -> float:
        return round(sum(r.hours for r in self.list_for_volunteer(volunteer_user_id) if r.verified), 2)

    def pending_hours(self, volunteer_user_id: str) -> float:
        return round(
            sum(
                r.hours
                for r in self.list_for_volunteer(volunteer_user_id)
                if r.status == AttendanceStatus.PRESENT and not r.verified
            ),
            2,
        )

    def verified_hours_for_organization(self, organization_user_id: str) -> float:
        return round(sum(r.hours for r in self.list_for_organization(organization_user_id) if r.verified), 2)

    def _find_verified_overlap(self, volunteer_user_id: str, opportunity, exclude_id: str):
        for record in self.list_for_volunteer(volunteer_user_id):
            if not record.verified or record.attendance_id == exclude_id:
                continue
            other_opportunity = self._opportunities.get_by_id(record.opportunity_id)
            if other_opportunity is not None and shifts_overlap(other_opportunity, opportunity):
                return other_opportunity
        return None

    def _require_rights(self, organization: User, application: Application):
        if organization.account_type != AccountType.ORG_ADMIN:
            raise PermissionDenied("Only organization accounts can record attendance.")
        opportunity = self._opportunities.get_by_id(application.opportunity_id)
        if opportunity is None or opportunity.organization_user_id != organization.user_id:
            raise PermissionDenied("Organizations can only record attendance for their own opportunities.")
        return opportunity
