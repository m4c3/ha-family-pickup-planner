# Family Pickup Planner — contributor instructions

## Product and scope
- Local Home Assistant integration and Lovelace card for coordinating childcare pickups. Arbitrary children and caregivers, no prescribed family structure or mandatory HA accounts.
- English source and documentation, German and English interface. No private family data in the repository.
- No external pickup calendar, external calendar synchronization, external database, or morning drop-off planning. Existing alpha external pickup events are deliberately not imported.
- Personal availability and public holiday calendars are read-only; route sensors provide travel estimates. Morning push notifications and open-pickup warnings are optional.

## Architecture
- models.py and config_flow.py: validated settings, people, routes, effective-dated weekday pickup profiles, daily travel overrides.
- storage.py: revisioned HA Store for configuration; settings lock held across planning mutations.
- local_backend.py: independent HA Store for plan records, group validation and one save before publishing a new snapshot. Never call external write methods.
- calendar_adapter.py: internal event representation and fingerprint helpers, no external writes.
- ha_calendar.py: read-only HA calendar adapter.
- planner.py: weekly view, assignments, absences, copy week, shared-time invariants.
- calendar.py: read-only native HA calendar projection; not the source of truth.
- conflict.py: advisory availability and travel calculation.
- websocket.py: authenticated API; shared plan readable and editable by active authenticated HA users subject to holiday calendar read permission; native integration configuration remains admin-only. Respect personal calendar and sensor read permissions; never return private appointment titles.
- resources.py: versioned Lovelace module registration for storage mode; leave YAML and unrelated resources alone.
- frontend/pickup-planner-card.js: dependency-free responsive card, DE/EN, native person images, compact phone layout, silent polling.

## Safety and semantics
- Preserve configuration on upgrade, replace legacy child calendar references internally, start with an empty local plan. Never touch old external pickup calendars. Removing integration deletes its local settings and plan.
- Monday–Friday only; public holidays exclude care, school holidays do not automatically. Blank profile weekdays mean no regular care; missing profiles are distinct.
- Shared pickup by default; different caregivers only at different pickup times. Validate untouched siblings as well. Use stable caregiver IDs for new entries. Older local names can resolve via aliases.
- Preserve existing pickup times when profiles change; explicit regular-time adoption. Intentional override marker distinguishes user changes. Copy previous week only after confirmation, use target profile times, preserve target absences, skip holidays and incompatible assignments.
- Absence ranges inclusive, max 366 days and 1000 targets; skip holidays/weekends, optional reason/note, explicit confirmation before replacement, removal leaves open.
- Reject stale fingerprints and stale settings revisions. Validate entire group before a single storage write; do not publish failed writes. No external ETag or partial calendar-write semantics.
- Availability is advisory: calendar successfully read without conflicts means available, absent configuration means unchecked, unavailable means unknown. Work/Arbeit events, blank work location uses home fallback. Route minutes plus offset; invalid readings never zero. Manual daily override is persistent. No private event content in diagnostics.
- Use HA timezone, exclusive all-day ends, test DST. Avoid logging private data.

## Development and release
- Work on develop; main only tested releases. Never force-push. Preserve backwards compatibility of local storage and use explicit migrations for future schemas.
- Run Python compileall, unittest discover -s tests -v, JSON validation and node --check. CI enforces Ruff F rules, ESLint correctness rules, native and frontend translation parity, HACS/Hassfest, HA runtime tests on 2026.3.0 and stable, and combined line/branch coverage of at least 72%. Synthetic backend and browser benchmarks are diagnostic, not wall-clock gates. These checks do not prove live HA behavior.
- Add regression tests for bugs. Test atomic failure, stale writes, concurrent sessions, permissions, native calendar projection, setup/options, holidays, profiles, DST, availability, phone/desktop.
- Update manifest and CHANGELOG with exact version, tag v<version>, short English release title without version, sections Improvements/Bug fixes/Upgrade notes. Publish only after exact candidate CI succeeds and maintainer approval. Do not move tags.
- Verify live acceptance tests after installation. See docs/test-plan.md for acceptance gate.

## Remaining work
- Morning summary, open-assignment warnings, optional departure, same-day changes, confirmed conflict alerts and local dashboard links implemented; verify live Companion App behavior. No external sync.
- Shared planning writes are available to active authenticated HA users with holiday read access; no custom permission model requested.
- Validate native calendar projection refresh, HA Store persistence error behavior, actual Waze sensors and startup recovery in live HA.
- Expand automated HA and browser tests, performance measurements, refresh screenshots.

- Alpha.10: weekend default planning week; green thumb on caregiver button only. Optional live Waze estimates for departure notifications only, three-hour window, five-minute cache, explicit opt-in GPS disclosure, no location persistence; calendar-based planning stays unchanged.

- Release numbering: use regular SemVer releases from v0.2.0 onward. Use patch increments for compatible fixes and minor increments for feature or substantial improvement releases; prereleases are optional for risky changes. Preserve all published tags. A normal release is not a claim of exhaustive live testing.
- Card appearance is per Lovelace card: show_title defaults to false, title is optional/localized, show_logo defaults to true when a title is shown. Preserve unrelated card configuration when emitting config-changed.

- Per-card show_conflict_reasons defaults to true; false hides inline reason details only, retaining conflict summaries and button tooltips.

- Caregivers without personal calendars are deliberately unchecked: no visible availability icon or inline warning; do not treat them as confirmed available. Configured but unavailable calendars retain uncertainty warnings.

- Week navigation uses only previous/next arrows; remove redundant default-week button. Returning to the default planning week resumes automatic rollover.

- Global week actions share the navigation row using a menu icon; copy previous week (with confirmation), absence range and overview are in that menu. No second toolbar row.

- Action menus use direct clickable rows, not a dropdown followed by Save. Actual mutation dialogs retain their confirmation.

- Native read-only calendar projection groups pickups with identical caregiver ID and time bounds; titles name caregiver and children. Separate times, absences and unresolved identities remain distinct. No change to stored per-child events or notification logic.

- Notification configuration uses a single native expandable-section form per caregiver and common settings. Diagnostic-only logging must not change scheduling or retry semantics until live failure is understood.
