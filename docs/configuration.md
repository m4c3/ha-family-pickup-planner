# Configuration

Add Family Pickup Planner in Home Assistant under Devices & services. Set general settings and use the native configuration menu to add children, caregivers, workplace routes and effective-dated pickup profiles. No dedicated external pickup calendar is required.

- Children: name, optional color, HA person for avatar, optional pickup zone for live departure estimates.
- Caregivers: name, optional color, HA person, optional personal availability calendar.
- Workplaces: name and travel sensor reporting minutes. Match calendar event locations to configured workplace names; blank locations use the home estimate.
- General: home location and travel minutes, optional holiday calendar, global travel buffer (default five minutes), Waze region.
- Pickup profiles: effective date and local HH:MM weekday times. Blank weekdays mean no regular care. Profiles are optional; changing a profile does not silently rewrite assigned pickup times.
- Notifications: optional explicit notify action, local HH:MM morning time, departure, change and conflict toggles, optional live Waze routing, unassigned-pickup warning and local dashboard path.

Save through Finish in the menu. Later changes are available through integration options and revision checks protect concurrent edits. Configuration remains administrator-only. Shared planning is available to active authenticated users with required holiday read access.

Review route sensor warnings before saving. External calendars are read-only. See [local storage](local-storage.md) and [notifications](notifications.md).
