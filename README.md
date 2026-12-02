# ServeSync

A standalone desktop application connecting volunteers with nonprofit
organizations, built for the 2026–2027 FBLA Coding & Programming event
(topic: *Serving the Community: Nonprofit Volunteer Management*).

All 9 planned phases are implemented - see [DEVELOPMENT_PROGRESS.md](DEVELOPMENT_PROGRESS.md)
for exactly what each phase covers and the specific, named scope cuts
within each one. For a judge-facing walkthrough, see [FBLA_DEMO_GUIDE.md](FBLA_DEMO_GUIDE.md).

## Problem Statement

Nonprofits struggle to find and coordinate reliable volunteers; volunteers
struggle to find opportunities that fit their interests, skills, and
schedule. ServeSync connects both sides through one shared set of records,
so an action on one side (an organization publishing an opportunity, a
volunteer applying, hours being verified) is immediately reflected on the
other.

## Technology Stack

- **Python** - all application logic.
- **PySide6** - the entire graphical interface (no web technologies),
  including `QtCharts` for the Analytics page's bar/pie/line charts and
  `QCalendarWidget` for the Calendar / My Schedule pages.
- **JSON files** - persistent local storage, written atomically (temp file
  + `os.replace`, with a short retry against transient Windows file-lock
  contention) so a crash - or another process briefly holding the file -
  can't corrupt existing data.
- **QSS** - stylesheets, built from a token-based template so light and
  dark themes stay structurally identical.
- **pytest** - automated tests for the data and business-logic layers.
- **PyInstaller** - optional, only for building a standalone executable
  (`scripts/build_executable.py`); never required to run the dev version.

No internet access, hosted authentication, external database, or paid API
is required to run the app.

### Why Python + PySide6 + JSON?

Python's readability and standard library made it practical to build a
layered architecture (models / repositories / services / UI) without a lot
of boilerplate. PySide6 gives a native, cross-platform desktop UI with a
real stylesheet system (QSS), signal/slot architecture for decoupling
pages from navigation logic, and built-in charting/calendar widgets. JSON
keeps the whole app dependency-free and inspectable, at the cost of not
having real transactions or query indexing - acceptable for a single-user
desktop app at this scale, but the reason the repository layer
(`repositories/`) exists: if the project ever needed a real database, only
that layer would need to change.

## Installation

```
py -3 -m pip install -r requirements.txt
```

## Running the Application

```
py -3 main.py
```

## Trying It With Realistic Data

```
py -3 scripts/seed_demo_data.py
```

Seeds 4 fictional organizations, 2 fictional volunteers, 5 opportunities,
and a realistic mix of pending/approved/waitlisted applications and
verified service hours - all through the real service layer, so every
business rule already applies to it. Demo accounts all use an email ending
in `@demo.servesync.example`, password `DemoPass123!` (see the script's
docstring or [FBLA_DEMO_GUIDE.md](FBLA_DEMO_GUIDE.md) for the full list).

```
py -3 scripts/seed_demo_data.py --reset
```

Removes only those demo accounts and everything that cascades from them
(their opportunities, applications, attendance, notifications) - it
identifies them solely by that email suffix, so a real account is never
at risk.

## Building a Standalone Executable (optional)

```
py -3 -m pip install pyinstaller
py -3 scripts/build_executable.py
```

Produces `dist/ServeSync.exe` (or `dist/ServeSync` on macOS/Linux).
User data persists next to the built executable, not inside PyInstaller's
temporary extraction folder - see `core/paths.py`.

## Running the Tests

```
py -3 -m pytest -q
```

## Project Architecture

```
main.py              entry point
core/                atomic JSON I/O (with retry against transient
                      Windows/OneDrive file locks), password hashing,
                      validation, enums, paths.py (frozen-build-safe
                      data directory resolution)
models/              User, VolunteerProfile, OrganizationProfile,
                      Opportunity, Application, AttendanceRecord, Notification
repositories/        UserRepository, OpportunityRepository,
                      ApplicationRepository, AttendanceRepository,
                      NotificationRepository (all JSON-backed, all with
                      delete()), homepage sample data
services/            AuthService, ProfileService, PreferencesService,
                      OpportunityService, ApplicationService, AttendanceService,
                      ImpactMatchService, CommunityPulseService,
                      AchievementService, ImpactPassportService,
                      VolunteerInsightsService, HelpCenterService,
                      AnalyticsService, ReportService, NotificationService
styles/              theme.py (light/dark token builder), style_template.qss
ui/components/       reusable widgets - buttons, cards, inputs, nav bar,
                      footer, sidebar (with unread-count badges), stat
                      cards, coming-soon placeholder, CalendarView
                      (QCalendarWidget wrapper), charts.py (QtCharts
                      bar/pie/line helpers)
ui/dialogs/          OpportunityDialog (create/edit form), GlobalSearchDialog
                      (Ctrl+K), OnboardingDialog (first-time walkthrough)
ui/pages/            HomePage, LoginPage, SignupPage, ProfilePage,
                      VolunteerDashboard, OrganizationDashboard,
                      HelpCenterPage, NotificationsPage
ui/main_window.py     QStackedWidget host, theme toggle, onboarding
                      trigger, page wiring, and the one place every
                      repository/service is constructed
scripts/             seed_demo_data.py (seed / --reset demo data),
                      build_executable.py (optional PyInstaller packaging)
tests/               pytest suite
data/                users/opportunities/applications/attendance/
                      notifications/preferences.json (gitignored,
                      generated at runtime), sample_opportunities.json
                      (committed seed data for the logged-out homepage preview)
```

## JSON Data Structures

**`data/users.json`** — `{user_id: {...}}`:

```json
{
  "<uuid-hex>": {
    "user_id": "<uuid-hex>",
    "email": "alice@example.com",
    "account_type": "volunteer",
    "password_hash": "<pbkdf2-sha256 hex>",
    "salt": "<hex>",
    "created_at": "2027-01-01T00:00:00+00:00",
    "volunteer_profile": {
      "first_name": "Alice", "last_name": "Lee", "location": "", "age": null,
      "interests": [], "skills": [], "availability": [],
      "preferred_categories": [], "goals": ""
    },
    "organization_profile": null
  }
}
```

An account's `account_type` is the single source of truth for permissions;
it is set once at signup and never inferred from UI state.

**`data/opportunities.json`** — `{opportunity_id: {...}}`, including
`organization_user_id`, `status` (`draft`/`published`/`cancelled`),
`event_date`/`start_time`/`end_time`, `capacity`, `required_skills`,
`min_age`, and `application_deadline`.

**`data/applications.json`** — `{application_id: {...}}`, linking an
`opportunity_id` to a `volunteer_user_id` with a `status`
(`pending`/`approved`/`rejected`/`waitlisted`/`withdrawn`).

**`data/attendance.json`** — `{attendance_id: {...}}`, one record per
`application_id`, with `status` (`not_marked`/`present`/`absent`),
derived `check_in_time`/`check_out_time`/`hours`, and `verified`/`verified_at`.

**`data/notifications.json`** — `{notification_id: {...}}`, with `user_id`,
`title`, `message`, `category`, and `read`.

**`data/preferences.json`** — `{"theme": "light" | "dark", "onboarding_seen": {"volunteer": bool, "org_admin": bool}}`.

## Testing

106 automated tests (`py -3 -m pytest -q`) cover atomic JSON I/O (including
corrupted-file recovery and retry against transient file locks), password
hashing/verification, validation, every repository, and every service -
including regression tests that a login screen's role toggle can never
override the role stored on the account, that approving an application
respects capacity, that a volunteer can never approve their own
application, that waitlist promotion picks the longest-waiting applicant,
that verifying hours is blocked if it would double-count an overlapping
shift, that an ineligible opportunity never appears in ImpactMatch
recommendations, and that rates like attendance rate report "not enough
data" rather than a misleading 0% when there's nothing to compute from.

The GUI itself is exercised by running with `QT_QPA_PLATFORM=offscreen`
and driving the pages programmatically (signup, login, publishing an
opportunity, applying, approving, marking and verifying attendance,
exporting a report, navigating every sidebar section of both dashboards)
- this is how every page was verified during development, since there is
no interactive display in this environment.

## Limitations

Named explicitly, not hidden - see [DEVELOPMENT_PROGRESS.md](DEVELOPMENT_PROGRESS.md)
for the full phase-by-phase detail:

- No manual check-in/check-out time editor - "present" always books an
  opportunity's full scheduled duration.
- No PDF export (CSV + text summary only) - a deliberate dependency cut.
- Automatic waitlist promotion doesn't push an immediate notification to
  the promoted volunteer (they see it next time they check their
  applications or schedule).
- No dedicated Settings / Organization Settings page beyond what Profile
  and the global theme toggle already cover.
- Opportunity search/filtering is keyword-only - no dedicated date/
  location/skill filter controls.
- Single-user desktop app; concurrent-access safety was not a design goal
  or tested scenario.
- Large-dataset and multi-session app-restart durability were not
  separately stress-tested beyond what the atomic-write and
  corrupted-file-recovery tests already cover.

## Dependencies

- `PySide6` - GUI framework, including its `QtCharts` module.
- `pytest` - test runner (development only, not required to run the app).
- `pyinstaller` - optional, only for `scripts/build_executable.py`.

No other third-party packages or assets are used.
