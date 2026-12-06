# Availability checks

The advisory endpoint family_pickup_planner/conflicts checks one child, caregiver, date and optional pickup time and manual travel override. It only reads availability calendars and sensors with caller read permission. It returns warning codes, times and estimated minutes, not private event titles. No calendar changes occur.

Timed events titled Work or Arbeit use the configured location or home-office fallback and the actual event end. Explicit free events are ignored, and named vacation/free events establish a known free period. A successfully read calendar without conflicting events is assumed available, even without work entries. Failed reads remain unknown. Current sensor values must be in minutes, finite and nonnegative. Offsets are configured per route. Unknown routes or missing readings are advisory. Other timed busy events are checked for overlap. Transparency is honored only when exposed by the calendar adapter; HA calendar metadata may not provide it. Untyped all-day events with unknown transparency produce uncertainty. A caregiver with no configured calendar is explicitly not checked.

Limitations: only same-day queries, no historical sensor forecasts, no persistent daily travel overrides yet, no live HA or SOGo verification. The endpoint does not prevent assignments. General calendar editing is outside current scope.
