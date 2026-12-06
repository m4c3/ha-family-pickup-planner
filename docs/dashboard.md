# Dashboard development preview

After installing and configuring the integration, register the served JavaScript module in Dashboard Resources:

```
/family_pickup_planner/pickup-planner-card.js
```

Resource type: JavaScript module. Add a manual card:

```yaml
type: custom:family-pickup-planner-card
```

The card discovers the single accessible planner. An explicit entry_id is still supported. No copy to www is required. The card includes the locally supplied integration icon. Resource registration remains manual for now.

The initial card supports navigation, explicit refresh and automatic refresh every 60 seconds, shared and split selection, verified writes, conflict warnings, existing HA person images, single-day and range absences, and previous-week copying. Range and time inputs use themed in-card HTML dialogs, not browser prompts. Settings are available through native integration options.

Pending: polished dialogs, full visual editor, booking profile editor within the card, persistent daily time/travel overrides for unassigned pickups, and runtime integration testing. Do not use production calendars for the first test.

The minimal card editor requires no settings for a single accessible integration. Periodic refresh pauses during writes and open native dialogs. It does not subscribe to CalDAV push events.

The card recommends full width in Sections dashboards and adjusts its day columns to the actual card width (five above 760 px, two from 481–760 px, one up to 480 px). Existing manually configured grid sizes may need to be reset in the card editor.

The compact weekly layout aligns caregiver buttons at the bottom of day cards; secondary actions live in an ellipsis menu. Existing assigned times are editable by tapping the time. Clear availability uses a checkmark; warnings remain explicit. Absence reasons and notes are optional; an unassigned pickup is distinct from an explicitly cancelled pickup.

Automatic refresh runs every 60 seconds without loading or success banners. Calendar mutations remain serialized; while saving a single day, other days retain their normal appearance but controls are temporarily disabled to avoid stale edits. Errors and partial writes remain visible. Manual week navigation also refreshes the data.

Weekly availability is now fetched in one API call for all visible pickup slots and all caregivers. Buttons show conflict (red), unknown (orange), available (check) or unchecked (neutral) before assignment. These remain advisory. Startup failures retry every 5 seconds for the first 12 attempts, then every minute; normal refresh remains silent. Individual changed profile times may be adopted explicitly through the day menu. Dialogs use action-specific wording and local dates.

At card widths up to 480 px the mobile layout reduces spacing, collapses unused footers and displays caregiver buttons side by side where space permits. Primary touch controls retain 44 px minimum height. Conflict explanations identify affected children and times when pickup times differ. Automatic resource cache invalidation remains a backlog item.
