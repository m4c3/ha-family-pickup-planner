# Family Pickup Planner

A Home Assistant integration and responsive dashboard card for coordinating childcare pickups.

## Features
- Weekly pickup assignments with arbitrary children and caregivers
- Effective-dated regular pickup schedules and individual pickup times
- Childcare absences, previous-week copy and daily travel overrides
- Advisory availability checks using personal calendars, public holidays and travel sensors
- Local Home Assistant storage and read-only native calendar projection
- Optional morning, departure, unassigned-pickup, change and conflict notifications
- Optional live Waze departure estimates
- German and English interface

## Screenshots

All examples use synthetic family names and colored initials, not real household data or character artwork. Screenshots are rendered by the actual planner card using [the standalone demo](docs/demo/README.md).

<!-- demo-screenshots:start -->

**Desktop – weekly view**

![Weekly planner desktop](docs/screenshots/desktop.png)

**Mobile – dark mode and German interface**

<img src="docs/screenshots/mobile.png" alt="Mobile weekly planner" width="390">

**Individual pickup time and scheduling conflict**

<img src="docs/screenshots/conflict.png" alt="Pickup time override and conflict warning" width="390">

<!-- demo-screenshots:end -->

## Installation
Install the custom integration through HACS using this repository, restart Home Assistant, then add Family Pickup Planner under Devices & services. Configure children, caregivers, optional personal calendars, holiday calendar and travel routes. No separate pickup calendars are required.

Add a dashboard card:
```yaml
type: custom:family-pickup-planner-card
```
Storage-mode Lovelace resources are registered automatically on startup; in YAML mode manually register /family_pickup_planner/pickup-planner-card.js as a module with a version query.

## Data and permissions
The local HA Store is authoritative. External calendars are read-only. The previous external pickup calendar architecture is discontinued; no old pickup events are imported or deleted. Existing configuration is retained. Only the historical transition from external pickup calendars begins with an empty local plan; normal updates retain existing local records. Local records are included in HA backups; removing the integration removes local records. Active authenticated Home Assistant users with read permission on the configured holiday calendar can read and edit the shared plan, including daily travel overrides. Native integration configuration remains administrator-only. Personal calendar and sensor read permissions remain enforced. No per-user planner ACL is provided.

The project is in regular 0.x releases. Back up Home Assistant before upgrading; do not remove the integration to update. Automated CI does not replace live acceptance testing. See [acceptance test plan](docs/test-plan.md) and [local storage](docs/local-storage.md).

### Card appearance

Use the visual card editor to enable a heading, set a custom title and optionally hide the logo. The default card has no heading. These options apply only to the individual dashboard card, not to the integration.

```yaml
type: custom:family-pickup-planner-card
show_title: true
title: Pickup planner
show_logo: true
```

Set `show_conflict_reasons: false` (or disable it in the visual card editor) to hide detailed inline conflict reasons. Conflict indicators, summary labels and button tooltips remain available. Defaults to true.

The global travel time buffer (default 5 minutes) applies once to configured workplace sensor routes and live Waze estimates. Fixed home travel time and manual overrides are already complete estimates and receive no extra buffer. On upgrade, matching legacy workplace offsets are retained; differing legacy offsets default to 5 minutes unless a global or previous live offset is already configured.
