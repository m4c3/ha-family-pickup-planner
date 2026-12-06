# Push notifications

Open Devices & services → Family Pickup Planner → Configure → Push notifications. Select a caregiver or Unassigned pickups, an existing dedicated notify action (for example notify.mobile_app_phone) and a local morning time. Leave the action blank to disable. No HA account is required for a caregiver. Notification actions are optional and off by default.

The scheduler checks every 30 seconds; each configured recipient receives only their own daily assignments, or a separate unassigned-pickups warning. Holidays and absences are excluded. It stores the attempt before calling the service to prevent duplicate pushes on restart. Failed actions are logged; delivery is not guaranteed. If HA is down during the configured minute, that day's reminder is missed. Departure reminders, assignment change notifications, conflict alerts and dashboard deep links are not implemented yet.

No external pickup calendar sync.
