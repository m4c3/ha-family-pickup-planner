# Dashboard development preview

After installing and configuring the integration, register the served JavaScript module in Dashboard Resources:

```
/family_pickup_planner/pickup-planner-card.js
```

Resource type: JavaScript module. Add a manual card:

```yaml
type: custom:family-pickup-planner-card
```

The card discovers the single accessible planner. An explicit entry_id is still supported. No copy to www is required. Resource registration remains manual for now.

The initial card supports navigation, explicit refresh, shared and split selection, verified writes, conflict warnings, existing HA person images, single-day and range absences, and previous-week copying. Range and time dialogs use browser prompts for now. Settings are available through native integration options.

Pending: polished dialogs, visual editor, booking profile editor within the card, persistent daily time/travel overrides for unassigned pickups, legacy adoption UI, and runtime integration testing. Do not use production calendars for the first test.
