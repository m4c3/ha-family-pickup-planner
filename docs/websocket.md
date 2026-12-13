# Planner WebSocket API

Commands use the `family_pickup_planner/` prefix. All require an active authenticated Home Assistant user; access to a configured holiday calendar is required. Native integration settings remain administrator-only. Personal calendar and sensor read permissions are enforced independently. No external calendar writes are supported.

## Commands

Except discovery, every command requires `entry_id`. Mutations additionally require the current settings `revision`.

| Command | Additional parameters |
|---|---|
| discover | None; returns accessible planner entry IDs |
| week | monday (ISO date) |
| availability | monday, revision, slots (date/time pairs) |
| assign | date, revision, assignments |
| absence_targets | revision, from, to, children |
| absence | revision, from, to, reason, confirmed, targets; optional note |
| copy_week | revision, monday, confirmed, targets |
| travel_override | revision, date, caregiver_id, minutes (null to clear) |
| absence_overview | from, to |

## Mutations and concurrency

Assignments contain child_id, caregiver_id (null to clear), expected fingerprint (null for an empty slot), optional HH:MM time and optional intentional_override. Same-time pickups must share a caregiver. Holidays and existing absences cannot be overwritten by assignment.

Use absence_targets to obtain current fingerprints for a range. Absence and copy_week targets contain child_id, date and expected fingerprint. Both require confirmed=true. Absence ranges are inclusive, limited to 366 days and 1000 targets; weekends and holidays are skipped. A null reason explicitly removes existing absences. Copying preserves target absences and holidays, uses target profile times and skips incompatible assignments.

Mutations hold the settings lock, validate revisions and fingerprints, and persist the complete local change group before publishing it. Reload current state after a rejected or uncertain write. External calendars are read-only.

## Weekly availability

`availability` accepts up to 1000 slots within the selected Monday–Friday week, each with ISO date and HH:MM time. Results contain date, time, caregiver_id, status and warning codes. A readable personal calendar is read once per unique entity per request. Unconfigured calendars remain unchecked; unreadable or failed reads remain unknown. No private appointment titles or locations are exposed. Availability is advisory.

See [local storage](local-storage.md), [availability checks](conflicts.md) and [acceptance tests](test-plan.md).
