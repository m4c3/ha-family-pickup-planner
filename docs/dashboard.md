# Dashboard

Storage-mode Lovelace resources are registered automatically with a version query. In YAML mode register /family_pickup_planner/pickup-planner-card.js as a JavaScript module manually with a version query.

Add a card:

```yaml
type: custom:family-pickup-planner-card
```

The card discovers the single accessible planner; an explicit entry_id is supported. It recommends full width in Sections dashboards. Five day columns appear above 760 px of card width, two from 481 to 760 px and one up to 480 px.

Use previous/next arrows to navigate. Saturday and Sunday default to the following planning week. Choose a caregiver directly; equal pickup times require one shared caregiver. Different times can use separate caregivers. Tap an assigned time to change it. When it differs from the regular time, the regular time is shown beneath it. The day menu can restore the regular time, record or remove an absence, and set a daily travel override. The week menu supports previous-week copying, absence ranges and upcoming absence overview.

Availability indicators are advisory: green thumb means no detected conflict, red means a conflict and orange means uncertain. Caregivers without personal calendars are unchecked. External calendar titles are not exposed. The card refreshes every 60 seconds, skips unchanged redraws and pauses during writes and dialogs. Range absences use one preflight request; stale fingerprints and revisions are still rejected at save.

Optional visual editor settings: show_title (default false), title, show_logo (default true when heading is shown), show_conflict_reasons (default true). Configuration is per card. Native integration settings remain under Devices & services.
