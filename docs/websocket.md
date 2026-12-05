# Planner WebSocket API (development)

Authenticated commands: family_pickup_planner/week (entry_id, monday ISO date) and family_pickup_planner/assign (entry_id, date, revision, assignments with child_id, caregiver_id or null, expected fingerprint or null, optional HH:MM time).

Server resolves IDs to configured entities; client cannot specify arbitrary calendar entities or raw event payloads. Read permission on all pickup calendars and configured holiday calendar is required; control permission on each target calendar is required for writes. Personal calendars and sensor values are not exposed yet. Settings remain in the native config flow. Assignment cannot overwrite an absence; holidays are blocked. Results report verified, uncertain or not_attempted. Reload before retrying. Week responses show unavailable and unrecognized states rather than treating them as empty.

Known limitations: HA runtime integration and actual CalDAV backend not tested; external concurrency not atomic; settings revision checked before asynchronous operations, not held throughout writes; absence and adoption endpoints not yet exposed; per-day calendar reads need optimization; shared pickup invariants and conflict engine pending. Do not deploy on production.
