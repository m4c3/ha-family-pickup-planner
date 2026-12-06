> Historical alpha documentation. External pickup calendar writing and adoption are obsolete. Current architecture: [local storage](local-storage.md), [acceptance tests](test-plan.md), and repository AGENTS.md. Do not follow old external pickup setup instructions.

# Requirements (approved product design)

## Weekly planner
- Monday through Friday; week navigation and current-week shortcut.
- Direct, configurable caregiver buttons. Shared pickup by default; separate caregivers only when pickup times differ. A single attending child can be assigned independently.
- Responsive layout: five columns on wide screens, stacked on phones.
- Autosave to dedicated writable calendar per child. Open pickup, individual time override, and absence are distinct states.
- Copy previous week's caregivers with overwrite confirmation; do not copy exceptional times or absences. Preserve target absences and use target date's booking profile; flag incompatible assignments.
- Holidays from configured HA calendar; no automatic closure during school holidays.
- Daily and inclusive date-range absences per child, reason and optional note; skip weekends and holidays. Confirm replacing pickups. Removing an absence leaves pickup open.
- Optional booking profiles per child, effective date and weekday pickup times only. Setup without a profile is valid; show missing profiles separately from days without care. Preserve historical profiles. Warn about already-booked pickups affected by changes; never silently rewrite them.

## Conflict detection
- Read personal calendars for work hours, location and other busy timed events; respect explicit free status when available. A successfully read calendar without conflicting events is assumed available; failed reads remain unknown.
- Default work location home office; calendar location overrides. No fixed office weekdays.
- Configurable travel time from home; office routes via configured minute-valued HA sensors plus configurable offset. Current travel estimates are not future predictions. Unknown locations allow manual daily travel override. Invalid/unavailable sensors produce uncertainty, not zero.
- Warnings only, never block valid assignments due to time conflicts. Check each child separately, including travel before pickup and overlapping busy appointments. No automatic check for caregivers without availability calendars.
- Morning notifications explicitly deferred.

## Data and safety
- Calendar backend: HA calendar entities backed by CalDAV Complete/SOGo; Android edits remain visible.
- HA versioned Storage for settings and booking profiles; no additional database.
- Generic names, calendars, routes and times configured locally. No real family data, addresses, tokens or entity IDs in repository or tests.
- Stable event ownership markers, explicit adoption of recognized legacy events, UID-based updates/deletes, no mutation of unrecognized events. Read-before-write and per-planner locking; stale-write detection, verify after writes and expose partial failure. External clients are not protected by an in-process lock; investigate backend conditional writes.
- Authenticated API with entity permission checks; settings changes admin-only. No unauthenticated write endpoint.
- German and English UI. HACS packaging and tests before release.

## Inclusive design
- No prescribed family roles, genders or relationship labels. Arbitrary names and number of caregivers and children, no required personal calendars for caregivers.
- Optional independently configurable colors and association with an existing Home Assistant person entity for its native profile picture. No custom image paths or uploads. A caregiver does not require an HA login or person entity. Frontend uses initials when no readable native picture exists.
