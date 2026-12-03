"""Seeds realistic, clearly-fictional demo data for FBLA judges to explore
without having to build up a history by hand.

Run:
    py -3 scripts/seed_demo_data.py

Reset (removes ONLY demo data - every demo account, opportunity,
application, attendance record, and notification created by this script -
real accounts and their data are never touched):
    py -3 scripts/seed_demo_data.py --reset

Demo accounts are identified by an email ending in "@demo.servesync.example"
- that's the only thing --reset looks for, so it can never catch a real
account by mistake. All data below is fictional.

Demo login credentials (password is the same for every demo account):
    Organizations:
        foodnetwork@demo.servesync.example   (Community Food Network)
        greencoast@demo.servesync.example    (Green Coast Initiative)
        brightfutures@demo.servesync.example (Bright Futures Tutoring)
        pawscare@demo.servesync.example      (Paws & Care Rescue)
    Volunteers:
        jordan@demo.servesync.example (Jordan Kim)
        sam@demo.servesync.example    (Sam Rivera)
    Password for all of the above: DemoPass123!
"""

import argparse
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.enums import AttendanceStatus  # noqa: E402
from repositories.application_repository import ApplicationRepository  # noqa: E402
from repositories.attendance_repository import AttendanceRepository  # noqa: E402
from repositories.notification_repository import NotificationRepository  # noqa: E402
from repositories.opportunity_repository import OpportunityRepository  # noqa: E402
from repositories.user_repository import UserRepository  # noqa: E402
from services.application_service import ApplicationService  # noqa: E402
from services.attendance_service import AttendanceService  # noqa: E402
from services.auth_service import AuthService  # noqa: E402
from services.opportunity_service import OpportunityService  # noqa: E402
from services.profile_service import ProfileService  # noqa: E402

DEMO_EMAIL_SUFFIX = "@demo.servesync.example"
DEMO_PASSWORD = "DemoPass123!"


def _today_plus(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def seed() -> None:
    user_repo = UserRepository()
    opportunity_repo = OpportunityRepository()
    application_repo = ApplicationRepository()
    attendance_repo = AttendanceRepository()

    auth = AuthService(repository=user_repo)
    profiles = ProfileService(repository=user_repo)
    opportunities = OpportunityService(repository=opportunity_repo)
    applications = ApplicationService(application_repository=application_repo, opportunity_repository=opportunity_repo)
    attendance = AttendanceService(
        attendance_repository=attendance_repo, application_repository=application_repo, opportunity_repository=opportunity_repo
    )

    # Bail out instead of seeding on top of a previous run: signup_* would
    # just reject the duplicate emails anyway, but failing fast with a clear
    # message is less confusing than a wall of "! Skipped" lines below.
    existing_demo = [u for u in user_repo.all() if u.email.endswith(DEMO_EMAIL_SUFFIX)]
    if existing_demo:
        print(f"Found {len(existing_demo)} existing demo accounts - run with --reset first if you want a clean reseed.")
        return

    print("Creating demo organizations...")
    orgs = {}
    for key, name, contact, mission, location, categories in [
        (
            "foodnetwork",
            "Community Food Network",
            "Morgan Blake",
            "Ending hunger in our community, one distribution at a time.",
            "Riverside",
            ["Hunger Relief"],
        ),
        (
            "greencoast",
            "Green Coast Initiative",
            "Riley Chen",
            "Protecting local green spaces and coastlines for future generations.",
            "Lakeside",
            ["Environment"],
        ),
        (
            "brightfutures",
            "Bright Futures Tutoring",
            "Jordan Patel",
            "Helping every student read, write, and succeed.",
            "Maple Street",
            ["Education"],
        ),
        (
            "pawscare",
            "Paws & Care Rescue",
            "Casey Nguyen",
            "Giving rescued animals a second chance at a loving home.",
            "Downtown",
            ["Animal Welfare"],
        ),
    ]:
        email = f"{key}{DEMO_EMAIL_SUFFIX}"
        ok, message, user = auth.signup_organization(name, contact, email, DEMO_PASSWORD, DEMO_PASSWORD)
        if not ok:
            print(f"  ! Skipped {name}: {message}")
            continue
        profiles.update_organization_profile(
            user, description=mission, mission=mission, location=location, cause_categories=categories
        )
        orgs[key] = user
        print(f"  + {name} <{email}>")

    print("Creating demo volunteers...")
    volunteers = {}
    for key, first, last, age, location, interests, skills, availability, categories, goals in [
        (
            "jordan",
            "Jordan",
            "Kim",
            19,
            "Riverside",
            ["Education", "Animal Welfare"],
            ["Tutoring", "Reliable Transportation"],
            ["Saturday", "Sunday"],
            ["Education", "Animal Welfare"],
            "Build a strong record of community service for college applications.",
        ),
        (
            "sam",
            "Sam",
            "Rivera",
            24,
            "Downtown",
            ["Environment", "Hunger Relief"],
            ["Heavy Lifting", "Driving"],
            ["Saturday", "Weekday evenings"],
            ["Environment", "Hunger Relief"],
            "Give back to causes that protect the environment.",
        ),
    ]:
        email = f"{key}{DEMO_EMAIL_SUFFIX}"
        ok, message, user = auth.signup_volunteer(first, last, email, DEMO_PASSWORD, DEMO_PASSWORD)
        if not ok:
            print(f"  ! Skipped {first} {last}: {message}")
            continue
        profiles.update_volunteer_profile(
            user,
            age=age,
            location=location,
            interests=interests,
            skills=skills,
            availability=availability,
            preferred_categories=categories,
            goals=goals,
        )
        volunteers[key] = user
        print(f"  + {first} {last} <{email}>")

    if not orgs or not volunteers:
        print("Could not create demo accounts - aborting before creating opportunities.")
        return

    print("Creating demo opportunities...")
    opp_specs = [
        ("foodnetwork", "Weekend Food Distribution", "Hunger Relief", "Riverside Community Center",
         "Pack and hand out food boxes to families in need.", _today_plus(3), "09:00", "12:00", 8),
        ("greencoast", "Neighborhood Cleanup", "Environment", "Lakeside Park",
         "Pick up litter and sort recyclables around the lake.", _today_plus(15), "09:00", "11:30", 10),
        ("brightfutures", "Elementary School Tutoring", "Education", "Maple Street Elementary",
         "Tutor 3rd graders in reading and basic math.", _today_plus(-7), "15:00", "17:00", 4),
        ("pawscare", "Animal Shelter Assistance", "Animal Welfare", "Paws & Care Shelter",
         "Walk dogs, clean kennels, and socialize cats.", _today_plus(-14), "10:00", "13:00", 3),
        ("greencoast", "Community Garden Restoration", "Environment", "Lakeside Community Garden",
         "Weed, replant, and mulch the community garden beds.", _today_plus(1), "09:00", "12:00", 6),
    ]
    opps = {}
    for org_key, title, category, location, description, event_date, start, end, capacity in opp_specs:
        if org_key not in orgs:
            continue
        ok, message, opp = opportunities.create(
            orgs[org_key], title=title, description=description, category=category, location=location,
            event_date=event_date, start_time=start, end_time=end, capacity=capacity,
        )
        if not ok:
            print(f"  ! Could not create {title}: {message}")
            continue
        opportunities.publish(orgs[org_key], opp)
        opps[title] = opp
        print(f"  + {title} ({event_date})")

    print("Creating demo applications and completed service history...")

    def _org_for(opp):
        for org in orgs.values():
            if org.user_id == opp.organization_user_id:
                return org
        raise ValueError("Organization not found for opportunity")

    def _complete_and_verify(volunteer_key, opp_title):
        opp = opps.get(opp_title)
        if opp is None:
            return
        org = _org_for(opp)
        ok, message, app = applications.apply(volunteers[volunteer_key], opp.opportunity_id)
        if not ok:
            print(f"  ! {volunteer_key} -> {opp_title}: {message}")
            return
        applications.approve(org, app)
        attendance.mark(org, app, AttendanceStatus.PRESENT)
        record = attendance.get_for_application(app.application_id)
        attendance.verify(org, record)
        print(f"  + {volunteer_key} completed and verified: {opp_title} ({record.hours}h)")

    # Past, completed events - gives both volunteers verified hours, feeds
    # Achievements, Impact Passport, and Analytics' event completion rate.
    _complete_and_verify("jordan", "Elementary School Tutoring")
    _complete_and_verify("jordan", "Animal Shelter Assistance")

    # Upcoming, approved - populates My Schedule / Calendar / Volunteers / Attendance.
    for volunteer_key, opp_title in [("sam", "Community Garden Restoration"), ("sam", "Weekend Food Distribution")]:
        opp = opps.get(opp_title)
        if opp is None:
            continue
        ok, message, app = applications.apply(volunteers[volunteer_key], opp.opportunity_id)
        if ok:
            applications.approve(_org_for(opp), app)
            print(f"  + {volunteer_key} approved for upcoming: {opp_title}")
        else:
            print(f"  ! {volunteer_key} -> {opp_title}: {message}")

    # A pending application - shows up as "Pending" everywhere that matters.
    pending_opp = opps.get("Weekend Food Distribution")
    if pending_opp is not None:
        ok, message, app = applications.apply(volunteers["jordan"], pending_opp.opportunity_id)
        if ok:
            print("  + jordan has a pending application: Weekend Food Distribution")

    # A waitlisted application - demonstrates the waitlist feature.
    waitlist_opp = opps.get("Neighborhood Cleanup")
    if waitlist_opp is not None:
        ok, message, app = applications.apply(volunteers["jordan"], waitlist_opp.opportunity_id)
        if ok:
            applications.waitlist(_org_for(waitlist_opp), app)
            print("  + jordan is waitlisted for: Neighborhood Cleanup")

    print("\nDemo data seeded. Log in with any address ending in")
    print(f'  "{DEMO_EMAIL_SUFFIX}", password "{DEMO_PASSWORD}".')
    print("See the module docstring for the full list of demo accounts.")


def reset() -> None:
    user_repo = UserRepository()
    opportunity_repo = OpportunityRepository()
    application_repo = ApplicationRepository()
    attendance_repo = AttendanceRepository()
    notification_repo = NotificationRepository()

    demo_users = [u for u in user_repo.all() if u.email.endswith(DEMO_EMAIL_SUFFIX)]
    if not demo_users:
        print("No demo accounts found - nothing to reset.")
        return
    demo_user_ids = {u.user_id for u in demo_users}

    demo_opportunities = [o for o in opportunity_repo.all() if o.organization_user_id in demo_user_ids]
    demo_opportunity_ids = {o.opportunity_id for o in demo_opportunities}

    demo_applications = [
        a
        for a in application_repo.all()
        if a.opportunity_id in demo_opportunity_ids or a.volunteer_user_id in demo_user_ids
    ]
    demo_application_ids = {a.application_id for a in demo_applications}

    removed_attendance = 0
    for record in attendance_repo.all():
        if record.application_id in demo_application_ids or record.opportunity_id in demo_opportunity_ids:
            attendance_repo.delete(record.attendance_id)
            removed_attendance += 1

    for application in demo_applications:
        application_repo.delete(application.application_id)

    for opportunity in demo_opportunities:
        opportunity_repo.delete(opportunity.opportunity_id)

    removed_notifications = 0
    for user_id in demo_user_ids:
        for notification in notification_repo.list_for_user(user_id):
            notification_repo.delete(notification.notification_id)
            removed_notifications += 1

    for user in demo_users:
        user_repo.delete(user.user_id)

    print(
        f"Removed {len(demo_users)} demo accounts, {len(demo_opportunities)} opportunities, "
        f"{len(demo_applications)} applications, {removed_attendance} attendance records, and "
        f"{removed_notifications} notifications. Real accounts and data were not touched."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="Remove demo data instead of creating it.")
    args = parser.parse_args()

    if args.reset:
        reset()
    else:
        seed()


if __name__ == "__main__":
    main()
