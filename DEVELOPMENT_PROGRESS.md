# ServeSync Development Progress

Tracks implementation status against the 9-phase master plan. Updated as each
phase is completed and verified - a phase is only marked complete once its
code runs, is tested, and matches the spec for that phase.

## Phase 1 — Application Foundation and Homepage — COMPLETE

- Modular architecture: `core/`, `models/`, `repositories/`, `services/`, `ui/`.
- `QStackedWidget`-based navigation, no page ever opens a new window.
- Homepage: nav bar (Home, Explore Opportunities, About, Log In, Get Started),
  hero with both CTAs, How It Works, two pathway cards, a featured-opportunities
  preview (sample data, read-only), and a footer.
- Light/dark theme system (`styles/theme.py` + `style_template.qss`) with a
  toolbar toggle that persists the choice in `data/preferences.json`.
- Window resizes correctly; content scrolls when needed.

## Phase 2 — Authentication and User Profiles — COMPLETE

- Volunteer signup (first/last name) and organization signup (org name +
  contact person), both stored under one `User` model with a role-specific
  profile.
- Passwords hashed with PBKDF2-HMAC-SHA256 + a random salt per account
  (`core/security.py`); never stored or logged in plaintext.
- Validation: required fields, email format, password length/match, duplicate
  email (`services/auth_service.py`).
- Login role is always read from the stored account, never from whichever
  tab was selected on the login screen - covered by
  `tests/test_auth_service.py::test_login_role_comes_from_storage_not_caller`.
- Profile editing for both roles (`ui/pages/profile_page.py` +
  `services/profile_service.py`).
- Login state is kept in memory for the running session (`MainWindow.current_user`);
  logging out clears it and returns to the homepage.

**Not yet built in Phase 2:** persistent "remember me" sessions across app
restarts. Not requested by the spec's completion criteria, so deferred.

## Phase 3 — Role-Based Dashboards — COMPLETE

Both dashboards use sidebar navigation (`ui/components/sidebar.py`) over a
per-role `QStackedWidget` of content pages:

- **Volunteer dashboard** (`ui/pages/volunteer_dashboard.py`): Overview
  (pending/approved application counts, opportunities open, a "Verified
  Hours" stat pinned at 0 with an honest note that hour tracking is Phase 5,
  a recent-opportunities feed, and recent-application activity), Explore
  Opportunities (search + apply/withdraw), My Applications (status +
  withdraw), Profile (reuses the Phase 2 profile page).
- **Organization dashboard** (`ui/pages/org_dashboard.py`): Overview (active
  volunteers, published opportunities, upcoming events, pending
  applications, recent activity), Opportunities (create/edit/publish/
  unpublish/cancel via `ui/dialogs/opportunity_dialog.py`), Applications
  (approve/reject), Volunteers (distinct approved volunteers and what
  they're confirmed for), Profile.
- Sidebar items for sections that depend on later phases (Schedule,
  Volunteer Hours, Impact Passport, Achievements, Notifications, Settings /
  Calendar, Attendance, Analytics, Reports, Organization Settings) are
  visible and clickable, labeled "(Soon)", and route to an honest
  `ComingSoonPage` naming the phase that builds them - never a dead button
  or faked data.
- Every stat card's number comes from a real, computed query over stored
  records (never hardcoded) - verified by driving both dashboards through a
  full org-publishes → volunteer-applies → org-approves flow and asserting
  on the resulting stats and lists.

**To make dashboard stats real, Phase 4's core data model was pulled forward
a phase** (see below) rather than faking numbers until Phase 4 "officially"
arrives. The full Phase 4 scope (search/filter UI, favorites, waitlists) is
still open.

## Phase 4 — Opportunity Management System — PARTIALLY COMPLETE

Built now, as part of Phase 3, because the dashboards needed it:

- `models/opportunity.py`, `models/application.py` + matching
  atomic-JSON repositories (`data/opportunities.json`, `data/applications.json`).
- `services/opportunity_service.py`: create (starts as draft) / edit /
  publish / unpublish / cancel, with ownership enforced server-side
  (`PermissionDenied` if a caller isn't the owning organization) and full
  field validation (valid date/time, end after start, positive capacity).
- `services/application_service.py`: apply / withdraw / approve / reject,
  enforcing: no duplicate *active* application to the same opportunity (a
  volunteer can reapply after withdrawing), only published opportunities
  accept applications, approval is capacity-checked, only the owning
  organization can decide, and a volunteer cannot approve their own
  application (independent of what the UI shows - `_require_decision_rights`
  checks `AccountType.ORG_ADMIN` and ownership regardless of caller).
- UI: opportunity browsing + search (keyword over title/category/location)
  and apply/withdraw on the volunteer dashboard; create/edit/publish/
  cancel and approve/reject on the organization dashboard.
- 16 new tests (`tests/test_opportunity_service.py`,
  `tests/test_application_service.py`) covering the business rules above,
  including a regression test that a failed `update_details()` call never
  leaves the in-memory `Opportunity` partially mutated.

**Not yet built:** category/date/location/skill filter controls (search is
keyword-only right now), saved favorites, waitlists (Phase 5's "smart
scheduling" territory), and the "only an organization's own records are
visible to it" rule is enforced for *writes* (ownership-checked) but reads
like `list_published()` are intentionally open to all volunteers - that's
correct for browsing, not a gap.

## Phase 5 — Scheduling, Attendance, and Service Hours — COMPLETE

- **Calendar** (`ui/components/calendar_view.py`, a `QCalendarWidget`
  wrapper): both dashboards highlight dates with events and list that
  day's events below - organizations see their own opportunities, 
  volunteers see what they're approved/waitlisted for. This is a real
  month-grid calendar, not a static list dressed up as one.
- **Waitlisting and automatic promotion** (`services/application_service.py`):
  an org can move a pending application to `WAITLISTED`; withdrawing an
  *approved* application automatically promotes the longest-waiting
  waitlisted applicant if capacity allows
  (`test_waitlist_then_withdraw_approved_promotes_oldest_waitlisted`).
- **Schedule conflict detection** (`ApplicationService.find_schedule_conflict`
  / `shifts_overlap`): approving an application that overlaps another of
  the volunteer's approved shifts on the same day still succeeds (it's the
  org's call) but returns a warning naming the conflicting opportunity;
  the volunteer's Schedule page also tags the conflicting day.
- **Attendance** (`models/attendance.py`, `services/attendance_service.py`,
  org dashboard's Attendance page): mark present/absent per approved
  application - hours are derived from the opportunity's own validated
  start/end time (not manually typed), so an "impossible duration" can't
  occur. One record per application (marking again updates it, never
  duplicates). A present record can be verified once; verifying is
  blocked if it would overlap another shift already verified for that
  volunteer (`test_cannot_verify_overlapping_already_verified_shift`).
- **Volunteer Hours** page: real Verified / Pending / Total hour stats and
  a per-event history, computed from attendance records. Both dashboards'
  Overview "Verified Hours" stat now shows this real number instead of
  the Phase 3 placeholder 0.
- 11 new tests (`tests/test_attendance_service.py` + additions to
  `tests/test_application_service.py`).

**Scope decision, stated plainly:** there's no manual check-in/check-out
time editor - "present" always books the opportunity's full scheduled
duration. A real app would let an admin adjust actual arrival/departure
time; that's a reasonable, named cut rather than a hidden gap.

## Phase 6 — Intelligent Features — COMPLETE

All six features are explainable, rule-based algorithms over real stored
data - none claim to be machine learning, and none are described as one.

- **ImpactMatch** (`services/impact_match_service.py`): a documented,
  weighted score out of 100 (category 35 / skills 25 / interests 20 /
  availability 10 / location 10) ranks published opportunities for a
  volunteer on the Overview page, each with a "Why This Match?" button
  showing exactly which factors applied. Eligibility (minimum age) is
  checked separately from preference - an opportunity a volunteer doesn't
  meet the minimum age for is excluded from recommendations entirely,
  never shown with a misleadingly high score
  (`test_ineligible_opportunity_excluded_from_recommendations`). Needed a
  volunteer `age` field that Phase 2 didn't have, added to `VolunteerProfile`.
- **Community Pulse** (`services/community_pulse_service.py`): a
  documented 0-100 understaffing priority score (60% vacancy rate + 40%
  urgency, maxed out inside 14 days) over an organization's own published,
  upcoming, not-yet-full opportunities - its own real sidebar page.
- **Impact Passport** (`services/impact_passport_service.py`): a
  volunteer's verified-only service portfolio (hours, causes, organizations,
  timeline, earned achievements) with a real "Export Report" button that
  writes a text file via `QFileDialog`.
- **Mission Milestones** (`services/achievement_service.py`): five
  achievements computed only from verified attendance records (never
  self-reported or manually awarded) - First Step, Community Builder,
  Ten-Hour Impact, Helping Hand, Consistency Champion - shown as earned/
  locked cards.
- **Smart Help Center** (`services/help_center_service.py`,
  `ui/pages/help_center_page.py`): a fixed, offline, keyword-matched Q&A
  topic list, role-filtered and shared by both dashboards - explicitly not
  an LLM and never described as one.
- **Smart Volunteer Insights** (`services/volunteer_insights_service.py`):
  repeat participation rate, average verified hours per volunteer,
  attendance rate, top categories, and under-applied upcoming events for
  an organization - rates are `None` ("not enough data"), never a
  misleading 0%, when there's nothing to compute them from.
- 25 new tests across five new test files.

## Phase 7 — Advanced Analytics and Reporting — COMPLETE

- **Analytics** (`services/analytics_service.py`, org dashboard's Analytics
  page): a broader, filterable snapshot (total opportunities/volunteers,
  verified hours, approval rate, attendance rate, volunteer retention -
  approved for events in more than one distinct calendar month, event
  completion rate, staffing efficiency, category performance, monthly
  participation) filterable by date range and/or category, with a bar
  chart (applications by category), a pie chart (application status
  breakdown), and a line chart (monthly participation) built with
  `PySide6.QtCharts` (`ui/components/charts.py`) - real, interactive Qt
  charts, not static images.
- **Reports** (`services/report_service.py`, org dashboard's Reports page):
  three customizable CSV report types (summary, volunteer list, category
  breakdown) plus a plain-text summary, both filterable the same way, with
  an on-screen preview before exporting via `QFileDialog`. The volunteer
  dashboard's Volunteer Hours page gets a matching "Export CSV" button for
  a personal service-hour report.
- **PDF export was considered and deliberately cut** - it would need a new
  third-party dependency for a format CSV and text already cover for this
  project's purposes. Documented in `services/report_service.py`'s
  docstring rather than silently skipped.
- 24 new tests (`tests/test_analytics_service.py`, `tests/test_report_service.py`).

## Phase 8 — Professional Polish — MOSTLY COMPLETE

- **Notification Center** (`models/notification.py`,
  `services/notification_service.py`, `ui/pages/notifications_page.py`):
  persists in `data/notifications.json`; both dashboards create one when
  something notification-worthy happens - a new application, an approval/
  rejection/waitlisting, a withdrawal, or verified hours - and the sidebar
  shows a live unread-count badge (`Sidebar.set_badge`). **Known, stated
  gap:** automatic waitlist promotion (Phase 5) does not push a
  notification to the promoted volunteer - threading that through would
  have required `ApplicationService.withdraw()` to depend on
  `NotificationService`, coupling business logic to a Phase 8 UI concern,
  so it was deliberately left out; the volunteer still sees the change
  next time they check My Applications or My Schedule.
- **Global Search** (`ui/dialogs/global_search_dialog.py`): Ctrl+K opens a
  live-filtered modal on both dashboards - volunteers search published
  opportunities and jump to Explore with the match filled in; organizations
  search their own opportunities and jump to Opportunities.
- **Interactive Onboarding** (`ui/dialogs/onboarding_dialog.py`): a short,
  role-specific, skippable walkthrough shown automatically the first time
  each role logs in (tracked per-role in `data/preferences.json` via
  `PreferencesService.has_seen_onboarding`/`mark_onboarding_seen`), and
  replayable anytime from a button on the Help Center page.
- **Keyboard accessibility**: every form input has an accessible name
  (`setAccessibleName`), every button gets a visible focus ring (`QPushButton:focus`
  in `style_template.qss`), Enter submits the login/signup forms and the
  opportunity dialog (`returnPressed` wiring + `setDefault(True)`), and
  every control already carries a real text label (no icon-only buttons
  needing tooltips).
- **Offline reliability**: already true since Phase 1 - no remote fonts,
  icons, or network calls anywhere in the app.
- **Demo Mode** (`scripts/seed_demo_data.py`): seeds 4 fictional
  organizations, 2 fictional volunteers, 5 opportunities, and a realistic
  mix of pending/approved/waitlisted/verified records using the real
  service layer (so every business rule still applies to the seed data).
  `--reset` removes only accounts whose email ends in
  `@demo.servesync.example` (and everything that cascades from them) -
  real accounts are identified by *not* matching that suffix and are never
  touched. Running this script surfaced and fixed a real bug: `os.replace()`
  was transiently failing with `PermissionError` on this Windows/OneDrive-
  synced folder (something else briefly had the just-written file open);
  `core/atomic_io.write_json_atomic` now retries a few times before giving
  up, with regression tests covering both the retry and the give-up path.
- **Consistent feedback**: every action already used `QMessageBox` success/
  warning/confirmation dialogs since Phase 3; Phase 8 didn't change that
  pattern, just added more actions that use it (notifications, exports).
- 10 new tests (notifications, preferences/onboarding tracking, the
  atomic-write retry fix).

**Not built:** a dedicated Settings / Organization Settings page beyond
what Profile + the theme toggle already cover - the spec's "adjust
selected display preferences" and "customize relevant opportunity
preferences" are already satisfied by Profile's preferred-categories/
goals fields and the global theme toggle, so a separate Settings page
would have been a near-duplicate; "Settings" stays an honest "(Soon)"
placeholder rather than a thin wrapper built just to check a box.

## Phase 9 — Testing, Documentation, Competition Readiness — COMPLETE

- `tests/` has automated coverage for everything built; run with
  `py -3 -m pytest -q` (106/106 passing as of this phase).
- `README.md` has setup/run/testing instructions and documents the full
  JSON schema and every phase's limitations.
- `FBLA_DEMO_GUIDE.md` written: a seven-minute demo flow using the seeded
  demo accounts, anticipated judge questions, and a plain list of
  limitations to state up front.
- **Packaging** (`scripts/build_executable.py`): wraps PyInstaller
  (`--onefile --windowed`, bundling `styles/style_template.qss`). Building
  it surfaced a real bug worth stating plainly: every repository derived
  its data directory from its own module's `__file__`, which works in
  development but would resolve into PyInstaller's temporary extraction
  folder in a frozen build - silently losing all user data between runs
  of the built executable. Fixed with `core/paths.py` (`app_data_dir()`),
  which every repository and `PreferencesService` now uses; it checks
  `sys.frozen` and resolves next to the executable instead, with its own
  tests (`tests/test_paths.py`) simulating the frozen case. The build
  itself was run and completed successfully, producing
  `dist/ServeSync.exe`; this sandboxed development environment's
  Application Control policy blocked directly executing that freshly
  built `.exe` to watch it run, so the custom path-resolution logic was
  verified by unit test under simulated frozen conditions instead of by
  running the actual built binary - stated here rather than claiming a
  launch test that didn't happen.
- Edge cases covered by the automated suite: missing/corrupted JSON
  (quarantined, never deleted), duplicate accounts, invalid dates/times,
  duplicate applications, full opportunities, waitlist promotion,
  conflicting/overlapping shifts, and unauthorized cross-account
  operations. **Not separately stress-tested:** large datasets (hundreds+
  of opportunities/applications) and multi-session app-restart durability
  beyond what the atomic-write and corrupted-file tests already cover.

---

## Current Project Structure

```
main.py
requirements.txt
core/            atomic JSON I/O (with Windows/OneDrive retry), password
                 hashing, validation, enums, paths.py (frozen-build-safe
                 data directory resolution)
models/          User, VolunteerProfile, OrganizationProfile, Opportunity,
                 Application, AttendanceRecord, Notification
repositories/    UserRepository, OpportunityRepository, ApplicationRepository,
                 AttendanceRepository, NotificationRepository (all JSON-backed,
                 all with delete()), homepage sample data
services/        AuthService, ProfileService, PreferencesService,
                 OpportunityService, ApplicationService, AttendanceService,
                 ImpactMatchService, CommunityPulseService, AchievementService,
                 ImpactPassportService, VolunteerInsightsService,
                 HelpCenterService, AnalyticsService, ReportService,
                 NotificationService
styles/          theme.py (token-based light/dark builder), style_template.qss
ui/
  components/    PillButton, Card, PathwayCard, FeaturedOpportunityCard,
                 StatCard, ComingSoonPage, LabeledInput, PasswordField,
                 NavBar, Footer, Sidebar (with unread badges), CalendarView,
                 charts.py (QtCharts bar/pie/line helpers)
  dialogs/       OpportunityDialog, GlobalSearchDialog, OnboardingDialog
  pages/         HomePage, LoginPage, SignupPage, ProfilePage,
                 VolunteerDashboard, OrganizationDashboard, HelpCenterPage,
                 NotificationsPage
  main_window.py QStackedWidget host + theme toggle + onboarding trigger +
                 signal wiring + the one place every repository/service
                 is constructed
scripts/         seed_demo_data.py (seed / --reset demo accounts and data),
                 build_executable.py (optional PyInstaller packaging)
tests/           pytest suite - 106 tests across core, every repository,
                 and every service
data/            users/opportunities/applications/attendance/notifications/
                 preferences.json (gitignored, generated at runtime, and
                 currently populated with demo data from scripts/seed_demo_data.py),
                 sample_opportunities.json (committed seed data for the
                 logged-out homepage preview)
FBLA_DEMO_GUIDE.md   seven-minute presentation flow for judges
```

## Status

All nine phases have been implemented and tested to the scope described
above. Every explicit scope cut (no manual check-in/out editor, no PDF
export, no notification on automatic waitlist promotion,
large-dataset/multi-restart stress testing not separately done) is named
in this document rather than hidden. A dedicated Settings page, listed
below as a scope cut for most of this project's life, has since been
built (see "Settings page" below). The natural next increment, if this
continued past the competition, would be the manual check-in/out time
editor.

## Settings page

Built after the UI/UX redesign (not part of it - this adds real, new
functionality, not visual-only changes). One `SettingsPage`
(`ui/pages/settings_page.py`) is shared by both dashboards, since none of
its content is role-specific:

- **Appearance**: Dark Mode and Reduced Motion toggles. Both actually
  live at the application level (shared `QApplication` stylesheet, both
  dashboards' sidebar icons), so this page only requests the change via
  `theme_toggle_requested`/`motion_toggle_requested` signals that bubble
  up to `MainWindow`, which still owns the real toggle logic - exactly
  like the sidebar's own theme/motion buttons already did. The page
  re-reads `PreferencesService` after every toggle (including one made
  elsewhere, via `MainWindow._update_shell_toggle_icons()`) so its
  display never drifts from the real state.
- **Notifications**: a Toast Notifications toggle, backed by a new
  `PreferencesService.get/set_show_toasts()` preference and a module-level
  `ui/components/toast.py` switch (`is_toasts_enabled()`/
  `set_toasts_enabled()`, mirroring the existing reduced-motion pattern
  in `motion.py`). `show_toast()` is a no-op while disabled.
- **Account & Security**: displays the signed-in email and a change-password
  form, wired to a new `AuthService.change_password()` method (verifies
  the current password, validates and confirms the new one, then
  persists via `UserRepository.update()`).

Both sidebars' "Settings" items are enabled now (previously
`enabled=False` placeholders routing to `ComingSoonPage`).

## UI/UX redesign

After the nine functional phases shipped, the interface was redesigned
for visual quality without touching business logic, auth, or JSON
storage. Same stack (PySide6/QSS/JSON), new design system:

- `styles/theme.py` + `styles/style_template.qss`: new dark/light token
  palettes (`${token}` substitution), rewritten QSS covering every
  component below.
- `core/fonts.py`: bundles Inter (`assets/fonts/Inter.ttf`) so the app
  never falls back to the platform's default UI font.
- `ui/components/`: `motion.py` (hover elevation via
  `QGraphicsDropShadowEffect`, page fade-in), `icon_glyph.py`
  (hand-drawn QPainter icon set, no icon-pack dependency),
  `circular_progress.py`, `avatar.py`, `toast.py`, `topbar.py`,
  `role_selector.py`, `living_impact.py` (animated node-network visual).
- Three original visual signatures: the Living Impact node network
  (homepage/auth), the redesigned Impact Passport (circular hours ring +
  achievement badges + timeline, `volunteer_dashboard.py`), and the
  Community Pulse command center (stat row + priority pie chart +
  color-coded staffing bars, `org_dashboard.py`).
- Reduced-motion toggle (`PreferencesService.get/set_reduced_motion`,
  `ui/components/motion.py`'s `is_motion_enabled()`), theme toggle, and
  collapsible sidebar all live as icon buttons in the sidebar footer
  (the old toolbar was removed).
- `QScrollArea`'s implicit viewport widget needed an explicit QSS rule
  (`QScrollArea > QWidget > QWidget { background: transparent; }`) to
  pick up ancestor backgrounds instead of Qt's default palette fill -
  worth knowing if a future scrollable page looks washed-out gray.
- `fade_in()` (`ui/components/motion.py`) now removes its
  `QGraphicsOpacityEffect` once the animation finishes instead of leaving
  it attached permanently. Leaving it attached, combined with a
  descendant widget that has its own `QGraphicsDropShadowEffect` (any
  hover-elevated row or button via `apply_hover_elevation`), made Qt
  render that descendant far outside its real layout position after the
  page's first fade-in - a real, reproducible bug, not a rendering
  artifact. Worth remembering if a widget ever again appears to "float"
  away from its layout: check for nested `QGraphicsEffect`s first.
- List rows across both dashboards (`OpportunityRow`, `ApplicationRow`,
  `PulseRow`) now get a subtle hover elevation via a shared `_row_frame()`
  helper in each page module. Explore Opportunities and Organization
  Opportunities have category/status filter chips; My Applications and
  organization Applications group rows into sections by status; the
  Volunteers list shows an `Avatar` per row; Volunteer Hours and both
  Overview pages gained small charts (`ui/components/charts.py`).
- Verified consistent, unclipped rendering at 1366x768 and 1440x900.

`scripts/build_executable.py` bundles `assets/fonts/Inter.ttf` alongside
the existing QSS data file for PyInstaller builds. All 107 tests still
pass; the redesign is visual/structural only.
