> Historical alpha documentation. External pickup calendar writing and adoption are obsolete. Current architecture: [local storage](local-storage.md), [acceptance tests](test-plan.md), and repository AGENTS.md. Do not follow old external pickup setup instructions.

# Local alpha test checklist (not a release)

1. Back up Home Assistant and create dedicated disposable pickup calendars. Do not select real pickup calendars initially.
2. Install a published alpha via Marketplace (formerly HACS), or copy the entire custom_components/family_pickup_planner directory from the intended development commit into HA config/custom_components for a developer test. Restart HA and inspect logs.
3. Add Family Pickup Planner in Devices & services; configure test children, caregivers, booking profiles, holiday calendar and optional availability calendars and sensors.
4. Register the module and add the card as described in dashboard.md.
5. Verify read-only week navigation, then create, change and delete a disposable pickup. Check the actual CalDAV server and Android/SOGo. Test two calendars, absence ranges, previous-week copying, unavailable calendars and stale writes. Verify unauthorized users cannot change events.
6. If any verification fails, stop writing and inspect both calendars before retrying. Remove the card and unload the integration if necessary.

HACS CI is enabled on public repositories; Hassfest and existing unit tests run on private repositories too. Local brand images are provided in the integration directory. HACS/Marketplace validation includes branding. No claims of official HACS inclusion or live HA compatibility are made.

## Reported manual tests (alpha.4)

Maintainer reports successful setup/settings workflow, saving pickup profiles, removing a workplace and saving settings, loading the dashboard, creating pickup and absence events, and viewing those events in HA's calendar. Direct SOGo verification, external synchronization, and broader conflict/assignment tests remain pending. Alpha.5 layout and read performance require fresh browser testing.

Maintainer also reports successful individual time changes, split pickups and copying the previous week in alpha.5. Performance remains a reported issue; measure on actual CalDAV backend after optimizations.
