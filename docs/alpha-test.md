# Local alpha test checklist (not a release)

1. Back up Home Assistant and create dedicated disposable pickup calendars. Do not select real pickup calendars initially.
2. Copy the entire custom_components/family_pickup_planner directory from the develop branch into HA config/custom_components. Restart HA and inspect logs.
3. Add Family Pickup Planner in Devices & services; configure test children, caregivers, booking profiles, holiday calendar and optional availability calendars and sensors.
4. Register the module and add the card as described in dashboard.md.
5. Verify read-only week navigation, then create, change and delete a disposable pickup. Check the actual CalDAV server and Android/SOGo. Test two calendars, absence ranges, previous-week copying, unavailable calendars and stale writes. Verify unauthorized users cannot change events.
6. If any verification fails, stop writing and inspect both calendars before retrying. Remove the card and unload the integration if necessary.

HACS CI is enabled on public repositories; Hassfest and existing unit tests run on private repositories too. HACS brands check is intentionally ignored until branding submission. No claims of official HACS inclusion or live HA compatibility are made.
