# Dashboard development preview

The card is a dependency-free custom element. During development, copy custom_components/family_pickup_planner/frontend/pickup-planner-card.js to config/www/family-pickup-planner-card.js, register /local/family-pickup-planner-card.js as a JavaScript module in Dashboard Resources, then add a manual card:

```yaml
type: custom:family-pickup-planner-card
entry_id: YOUR_CONFIG_ENTRY_ID
```

This is not yet a production installation procedure. Automatic frontend resource registration, discovery of config entry, visual editor, polished dialogs, booking profile editor within the card, persistent daily time/travel overrides for unassigned pickups, legacy adoption UI, and runtime integration testing remain pending. The initial card supports navigation, explicit refresh, shared and split selection, verified writes, conflict warnings, existing HA person images, single-day and range absences, and previous-week copying. Range and time dialogs use browser prompts for now. Settings are available through the native integration options.

No private instance data belongs in the repository. No generic calendar editor is included.
