# Product requirements

## Weekly planning

- Monday through Friday; previous and next week navigation, automatic default-week rollover on Saturday.
- Arbitrary children and caregivers; shared pickup by default, different caregivers only at different pickup times.
- Responsive desktop and phone layouts, direct assignment buttons and local autosave.
- Effective-dated optional weekday pickup profiles; preserve existing pickup times until explicitly changed.
- Confirm previous-week copying; use target profile times, preserve absences, skip holidays and incompatible assignments.
- Inclusive absence ranges with optional reason and note; skip weekends and holidays. Removing an absence leaves an open pickup.

## Availability and notifications

- Read configured personal calendars and travel sensors; unavailable data remains unknown. Unconfigured calendars remain unchecked.
- Work/Arbeit events, home fallback, configured workplace routes and daily travel overrides. Conflicts are advisory.
- Optional morning, departure, open-pickup, change and confirmed conflict notifications. Optional live Waze departure estimates require explicit opt-in.

## Storage and safety

- Local revisioned Home Assistant Store; no external pickup calendar writes or synchronization. Native calendar projection is read-only.
- Validate entire mutation groups, reject stale revisions and fingerprints, persist before publishing changes.
- Shared planning is available to active authenticated HA users subject to holiday calendar read permission; integration configuration is admin-only. Respect personal calendar and sensor permissions.
- Preserve data on normal updates; no private data in source, tests or examples.
- German and English interface, optional HA person pictures and configurable colors; no prescribed family structure or mandatory HA accounts.

See [configuration](configuration.md), [local storage](local-storage.md), [notifications](notifications.md) and [acceptance tests](test-plan.md).
