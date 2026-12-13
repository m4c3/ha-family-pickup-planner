# Availability checks

The advisory endpoint `family_pickup_planner/availability` checks all configured caregivers for the requested date/time slots in a single planning week. Each readable personal calendar is queried once per request. It returns availability statuses and warning codes, not private event titles or locations. No calendar changes occur.

Timed events titled Work or Arbeit use the configured location or home-office fallback and the actual event end. Explicit free events are ignored, and named vacation/free events establish a known free period. A successfully read calendar without conflicting events is assumed available, even without work entries. Failed reads remain unknown. Current sensor values must be in minutes, finite and nonnegative. A global travel buffer and persistent daily caregiver travel overrides are supported. Unknown routes or missing readings are advisory. Other timed busy events are checked for overlap. Transparency is honored only when exposed by the calendar adapter; HA calendar metadata may not provide it. Untyped all-day events with unknown transparency produce uncertainty. A caregiver with no configured calendar is explicitly not checked.

Limitations: current sensor values are not historical or future forecasts; live provider behavior requires acceptance testing. The endpoint does not prevent assignments. General calendar editing is outside current scope.

## Diagnostic logging

Temporarily enable DEBUG for `custom_components.family_pickup_planner.conflict` using HA's logger.set_level action. Logs show travel source, configured sensor entity, numeric minutes, offset, event end, pickup, estimated arrival, remaining slack and warning codes. A negative slack indicates insufficient travel time. Logs include dates, times and opaque caregiver IDs; do not share unredacted logs publicly. No private event titles, raw locations or notes are logged. Disable DEBUG when done.

Performance diagnostics: enable DEBUG for `custom_components.family_pickup_planner.diagnostics` for monotonic `[PERF]` durations, counts and outcomes, or the integration logger for all diagnostic categories. Calendar operations at least 2 seconds emit warnings. WebSocket duration includes handled rejections; an `ok` timing outcome means no exception escaped the handler, not that a write succeeded. Calendar entity IDs may be present; redact before public sharing.
