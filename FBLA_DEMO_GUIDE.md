# ServeSync — FBLA Demonstration Guide

A seven-minute presentation flow for the FBLA Coding & Programming event,
using the seeded demo accounts so every screen already has realistic data
on it. This guide is for the team to adapt, not a script to read verbatim.

## Before you present

```
py -3 -m pip install -r requirements.txt
py -3 scripts/seed_demo_data.py   # only needed once - skip if data/ already has demo data
py -3 main.py
```

**Demo accounts** (password for all: `DemoPass123!`):

| Role | Email | Who |
|---|---|---|
| Organization | `foodnetwork@demo.servesync.example` | Community Food Network |
| Organization | `greencoast@demo.servesync.example` | Green Coast Initiative |
| Organization | `brightfutures@demo.servesync.example` | Bright Futures Tutoring |
| Organization | `pawscare@demo.servesync.example` | Paws & Care Rescue |
| Volunteer | `jordan@demo.servesync.example` | Jordan Kim (2 verified events, a pending app, a waitlisted app) |
| Volunteer | `sam@demo.servesync.example` | Sam Rivera (2 upcoming approved shifts) |

If data ever gets messy during rehearsal: `py -3 scripts/seed_demo_data.py --reset` removes only the demo accounts, then reseed.

## 1. The problem and the app (30 seconds)

Nonprofits struggle to find and coordinate reliable volunteers; volunteers
struggle to find opportunities that fit their interests, skills, and
schedule. ServeSync connects both sides through one shared JSON-backed
data store, so an action on one side is immediately reflected on the
other - no sync delay, no duplicate data entry.

## 2. Homepage and UX (45 seconds)

Launch the app. Point out:
- The nav bar, hero with both CTAs ("Find Opportunities" / "Give
  Opportunities"), How It Works, the two pathway cards, and the featured-
  opportunities preview - all on one scrollable page, no popups.
- Click the theme toggle in the toolbar - light/dark is a token-based QSS
  rebuild (`styles/theme.py`), not two hand-duplicated stylesheets.

## 3. Volunteer opportunity discovery (90 seconds)

Log in as **jordan@demo.servesync.example**.
- The onboarding walkthrough appears automatically the first time - skip
  or click through it.
- **Overview**: point out the "Recommended For You (ImpactMatch)" section.
  Click **Why This Match?** on a recommendation - this is a transparent,
  documented weighted score (category 35% / skills 25% / interests 20% /
  availability 10% / location 10%), not a black box.
- **Explore Opportunities**: search by keyword, show the Apply button
  disabled once full, show Withdraw on an existing application.
- **My Schedule**: the real `QCalendarWidget` highlights confirmed dates;
  click one to see that day's events.
- Press **Ctrl+K** anywhere to show Global Search.

## 4. Organization: creating opportunities and managing applicants (90 seconds)

Log out, log in as **foodnetwork@demo.servesync.example**.
- **Opportunities**: show the existing "Weekend Food Distribution" listing
  (Edit / Publish / Unpublish / Cancel), then click **+ New Opportunity**
  to show the full validated form (date/time, capacity, required skills,
  minimum age).
- **Applications**: show Approve / Waitlist / Reject on a pending
  application. Point out that approving when an opportunity is full is
  blocked server-side (not just a disabled button) and that waitlist
  promotion is automatic when an approved volunteer withdraws.
- **Volunteers**: the list of who's actually confirmed, pulled live from
  approved applications.

## 5. Scheduling, attendance, and verified hours (60 seconds)

Still as an organization:
- **Calendar**: the same real calendar widget, highlighting the org's own
  events.
- **Attendance**: Mark Present/Absent on an approved volunteer, then
  **Verify** the hours - verifying is what makes hours count toward the
  volunteer's record. Point out it's blocked if it would double-count an
  already-verified overlapping shift.
- Switch back to Jordan's account: **Volunteer Hours** now shows the real
  verified/pending totals, and **Impact Passport** shows the verified
  timeline plus an **Export Report** button (writes a real text file).
  **Mission Milestones** shows earned vs. locked achievements, computed
  only from verified records.

## 6. Intelligent recommendations and staffing insights (60 seconds)

Back to an organization account:
- **Community Pulse**: shows which upcoming, published events most need
  volunteers, with a documented 0-100 priority score (60% how many spots
  are open + 40% how soon it starts) and a plain-language explanation for
  each one.
- **Volunteer Insights**: repeat participation rate, average verified
  hours per volunteer, attendance rate (point out it says "Not enough
  data" instead of a misleading 0% when there's nothing to compute from
  yet), top categories, and under-applied events.
- **Help Center**: type a question like "how do I verify hours" and show
  the matched topic - a fully offline, keyword-matched Q&A, not an LLM.

## 7. Analytics and reports (45 seconds)

- **Analytics**: real `QtCharts` bar/pie/line charts (applications by
  category, status breakdown, monthly participation), filterable by date
  range and category.
- **Reports**: pick a report type, **Preview Summary** to show the text
  preview, then **Export CSV** or **Export Text Summary** to a real file.

## 8. Architecture, validation, and technical notes (30 seconds)

Have this ready to show or explain if asked:
- **Layered architecture**: `models/` → `repositories/` (JSON, atomic
  writes via temp-file + `os.replace`) → `services/` (business rules) →
  `ui/` (PySide6). No UI code touches a repository directly.
- **Validation at every layer**: syntactic (email format, date/time
  format, required fields) in `core/validation.py` and the services;
  semantic (capacity limits, schedule conflicts, duplicate applications,
  ownership) enforced in the services themselves, independent of what
  buttons the UI happens to show.
- **43 → 103 tests** grew alongside every phase; `py -3 -m pytest -q`.

## Anticipated judge questions

**"Why JSON instead of a real database?"**
No external dependency, fully inspectable, zero setup for a judge running
this cold. The tradeoff: no real transactions or indexed queries - that's
why every write goes through `core/atomic_io.write_json_atomic` (temp file
+ atomic rename, with retry against a real Windows/OneDrive file-lock race
we hit and fixed during development) rather than naive read-modify-write.

**"How do you know `ImpactMatch` isn't just hardcoded?"**
`services/impact_match_service.py` computes the score live from the
signed-in volunteer's actual profile and the opportunity's actual fields;
`tests/test_impact_match_service.py` asserts on specific scores for
specific profile/opportunity combinations, including that an ineligible
opportunity never appears in recommendations at all.

**"What happens if two people use the app at once?"**
Out of scope by design - this is a single-user desktop app per the
spec's "standalone desktop application" requirement. Atomic writes
protect against a single process crashing mid-write, not concurrent
processes; `DEVELOPMENT_PROGRESS.md` states this honestly rather than
claiming untested concurrency safety.

**"What's not finished?"**
See `DEVELOPMENT_PROGRESS.md` - it tracks every phase's status, including
the explicit scope cuts (no manual check-in/out time editor, no PDF
export, no notification for automatic waitlist promotion) and why each one
was made.

## Limitations to state plainly if asked

- Single-user desktop app; no concurrent-access testing.
- No manual check-in/check-out time editor (hours come from the
  opportunity's scheduled time).
- No PDF export (CSV + text summary only - a deliberate dependency cut).
- Waitlist auto-promotion doesn't push an immediate notification to the
  promoted volunteer.
- No Settings/Organization Settings page beyond what Profile + the theme
  toggle already cover.
