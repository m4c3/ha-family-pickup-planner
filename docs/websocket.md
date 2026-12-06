> Historical alpha documentation. External pickup calendar writing and adoption are obsolete. Current architecture: [local storage](local-storage.md), [acceptance tests](test-plan.md), and repository AGENTS.md. Do not follow old external pickup setup instructions.

# Planner WebSocket API (development)

Authenticated commands: family_pickup_planner/week (entry_id, monday ISO date) and family_pickup_planner/assign (entry_id, date, revision, assignments with child_id, caregiver_id or null, expected fingerprint or null, optional HH:MM time).

Server resolves IDs to configured entities; client cannot specify arbitrary calendar entities or raw event payloads. Read permission on all pickup calendars and configured holiday calendar is required; control permission on each target calendar is required for writes. Personal calendars and sensor values are not exposed yet. Settings remain in the native config flow. Assignment cannot overwrite an absence; holidays are blocked. Results report verified, uncertain or not_attempted. Reload before retrying. Week responses show unavailable and unrecognized states rather than treating them as empty.

Known limitations: HA runtime integration and actual CalDAV backend not tested; external concurrency not atomic; settings revision checked before asynchronous operations, not held throughout writes; absence and adoption endpoints not yet exposed; per-day calendar reads need optimization; shared pickup invariants and conflict engine pending. Do not deploy on production.

## Absence endpoint
`family_pickup_planner/absence` accepts revision, inclusive from/to, reason (null to explicitly remove), optional note, confirmed=true, and targets with child_id, date, expected fingerprint. Setting a range requires all eligible weekdays for each selected child; skips holidays and weekends. Removal only affects explicitly selected existing absence events. Range limited to 366 calendar days and 1000 targets; results include day and child ID. Client must collect current fingerprints first. No atomic external transaction.

## Copy week
`family_pickup_planner/copy_week`: entry_id, revision, monday, confirmed=true, targets containing date, child_id and expected fingerprint for every row of target week. Source caregivers are resolved from known event titles; target absences and holidays are preserved, target regular times used. Incompatible same-time assignments are skipped and reported. Week rows expose actual_time, caregiver_id and differs_from_profile. This flag indicates a difference, not necessarily a changed profile (may be intentional override). Native person references are returned only if readable; frontend must resolve existing profile picture and fall back to initials.

## Adoption and shared pickup validation
The adopt command requires entry_id, revision, date, child_id, uid, expected fingerprint and confirmed=true. Only exact configured caregiver event titles qualify; five-minute, non-recurring events only. Assign checks existing sibling assignments at equal times and rejects differing caregiver names. This is a preflight check, not an atomic transaction against external calendar clients.

Planner mutations hold the settings repository lock for the entire operation, including permission checks and calendar writes. Concurrent configuration edits cannot change the active mappings during a mutation. External calendar clients are not covered by this lock.

## Weekly availability

`family_pickup_planner/availability` accepts `entry_id`, `revision`, `monday` and `slots` (up to 1000 `{date,time}` objects within the week). It returns `results` with date, time, caregiver_id, status and warning codes. A readable personal calendar is read once per unique entity per request. Unreadable/failed calendars remain unknown; no personal titles or locations are returned. This is advisory and does not change write authorization.
