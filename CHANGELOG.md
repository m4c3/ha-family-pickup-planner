# Changelog

## 0.3.1

### Improvements

- Enforce Python and JavaScript static analysis and validate frontend translation keys against backend warning codes.
- Expand automated testing to 138 unit tests and 41 Home Assistant runtime tests per supported test environment (2026.3.0 and stable).
- Cover serialized storage restoration, integration lifecycle, calendar projection, notification persistence, resource registration, configuration forms and WebSocket boundaries.
- Combine unit and runtime branch coverage, reaching approximately 73%, with a 72% minimum gate.
- Configure grouped weekly GitHub Actions dependency updates and document development quality gates.

### Bug fixes

- Add German and English translations for the invalid calendar event timezone warning.
- Remove unused Python imports and redundant WebSocket variable bindings.

### Upgrade notes

No configuration or storage migration is required. Restart Home Assistant and refresh the dashboard. Automated runtime tests use controlled dependencies; live calendar providers, notification delivery and full Home Assistant backup restoration still require acceptance testing.

## 0.3.0

### Improvements

- Remove the obsolete single-slot conflict WebSocket command; the dashboard already uses batched availability.
- Add a runtime regression test covering the nine supported registered commands.
- Update availability and WebSocket API documentation.

### Upgrade notes

External clients using the removed conflicts command must migrate to the availability command. The shipped dashboard requires no configuration changes. No storage migration is required. Restart Home Assistant and refresh the dashboard.

## 0.2.3

### Improvements

- Remove unused internal calendar helper and obsolete dashboard translations while retaining existing WebSocket compatibility.
- Validate native German and English translation keys and placeholders in CI.
- Add reproducible synthetic backend and Chromium performance benchmarks, including checks for unnecessary dashboard redraws.
- Update architecture and acceptance documentation for local storage.

### Upgrade notes

No configuration or storage migration is required. Restart Home Assistant and refresh the dashboard. Synthetic benchmarks do not replace live device, calendar provider and notification delivery testing.

## 0.2.2

### Improvements

- Add reproducible desktop and mobile documentation screenshots using the production dashboard card and synthetic example data.
- Include a focused example of pickup-time overrides and scheduling conflicts.
- Add a read-only repository privacy audit and replace historical personal test fixtures with fictional names.
- Keep notification assertions consistent with sorted display names.

### Upgrade notes

No configuration or storage migration is required. Restart Home Assistant and refresh the dashboard after updating. Live notification delivery and mobile interactions still require verification in a running installation.

## 0.2.1

### Improvements

- Share the dashboard dialog lifecycle between forms and action menus, preserving their existing presentation and validation.
- Prevent duplicate completion, recover cleanly from dialog construction failures and consistently release the dialog lock on cancellation.
- Add frontend regression tests for cancellation, Escape, concurrent dialogs and failure recovery.

### Upgrade notes

No configuration or storage migration is required. Restart Home Assistant and refresh the dashboard. Verify actual browser focus and mobile dialog behavior.


## 0.2.0

### Improvements

- First regular 0.x release after the alpha series. Consolidates local shared planning, notifications, timezone-independent configuration, date-indexed storage, efficient range preflight, dashboard refresh and post-commit calendar updates.
- Remove unreachable legacy duplicate-pickup-calendar checks and avoid constructing a temporary class for assignment validation.
- Refresh installation, configuration, dashboard and storage documentation.
- Use regular SemVer releases going forward; retain all historical prereleases.

### Upgrade notes

Upgrade through HACS and restart Home Assistant. Existing local plan records, settings and notification history are retained. No storage migration or reinstallation is required. Review the acceptance test plan; automated CI does not establish full live Home Assistant or mobile push delivery coverage.


## 0.1.2-alpha.4

### Improvements

- Refresh the native read-only calendar entity after successfully committed plan or settings changes.
- Retain time-based polling for event start/end transitions.
- Register and remove change listeners with the calendar entity lifecycle. Listener errors cannot invalidate committed data.
- Add regression tests for successful persistence, failed persistence and listener isolation.

### Upgrade notes

Existing records and configuration remain unchanged. Restart Home Assistant after upgrading. Verify the calendar entity and any separate calendar dashboard refresh behavior in a running HA instance.


## 0.1.2-alpha.3

### Improvements

- Index cached local events by date, restricting short-range reads to nearby dates and retaining exact overlap checks for long events and timezone boundaries.
- Keep the existing storage format and update the index only after successful persistence.
- Combine Home Assistant import and permission tests into one container invocation and reduce release polling intervals. All existing validation jobs remain required.

### Upgrade notes

No storage migration is needed. Actual CI and planner speed improvements will be measured on the new candidate. Existing releases remain unchanged.

## 0.1.2-alpha.2

### Improvements

- Skip background dashboard redraws when weekly data and availability results remain unchanged.
- Query availability only for effective pickup times, and skip empty availability requests.
- Collect absence range fingerprints in one bounded authenticated API request instead of sequential weekly requests. Preserve explicit confirmation, holiday exclusion, revision and fingerprint checks.

### Upgrade notes

Restart Home Assistant and refresh the dashboard so the new frontend and backend are loaded together. Existing records and settings remain unchanged. Live mobile performance and dialog behavior require verification.

## 0.1.2-alpha.1

### Improvements

- Read only the current planning day during notification checks and departure revalidation, sharing row construction with weekly planning.
- Cache holiday reads for two minutes per date and settings revision. Failed refreshes do not silently imply no holiday. Mutation validation remains uncached.
- Cache decoded immutable local events and copy only affected calendar mappings during writes; preserve atomic save-before-publish behavior and the existing storage format.
- Read the settings revision without copying the complete settings snapshot for revision checks.
- Log notification configuration once per settings revision instead of every scheduler tick.

### Upgrade notes

Existing records and settings remain unchanged. The scheduler retains its 30-second interval. Holiday changes may take up to two minutes to affect notification evaluation. Actual runtime performance and device delivery still require verification. No storage migration is needed.

## 0.1.1-alpha.9

### Bug fixes

- Reject failed settings persistence before publishing a new in-memory revision, including initial setup.
- Determine travel feasibility from the last relevant appointment while retaining overlapping appointment checks.
- Use timezone-independent HH:MM text fields for regular pickup profiles, including the Monday copy action.
- Skip advanced notification evaluation on uncertain plan reads rather than interpreting missing assignments as cancellations.

### Improvements

- Remove the obsolete departure-window helper and its outdated test.

### Upgrade notes

Existing records, profiles and notification schedules are retained. Review local pickup profile times when editing. No storage format change. Verify actual HA forms and notification behavior after restart.

## 0.1.1-alpha.8

### Improvements

- Display the actual pickup time prominently with the regular time shown directly beneath it in muted text only when different.
- Remove the misleading separate individual pickup time label. Keep the actual time editable and retain the action to restore the regular time.

### Bug fixes

- Expose the daily travel override menu to non-admin users, matching the shared planning permissions introduced in alpha.7.

### Upgrade notes

No plan or settings changes are required. Restart Home Assistant and refresh the dashboard to load the updated frontend. Pickup times, availability calculations and notification scheduling are unchanged. Verify the layout on mobile and desktop.

## 0.1.1-alpha.7

### Bug fixes

- Allow authenticated active non-admin Home Assistant users with the required holiday calendar read permission to assign or clear pickups, edit pickup times, manage absences, copy weeks and set or remove daily travel overrides.
- Preserve entity read permission checks, revision and fingerprint validation, local-only writes and administrator-only native integration configuration.
- Add authorization regression tests in the Home Assistant runtime container.

### Upgrade notes

Existing records and settings are retained. Restart Home Assistant after updating. All active authenticated HA users with the required holiday calendar read permission share editing access to the planner; no additional administrator privileges are required. No custom per-user planner ACL is introduced. Verify actual non-admin dashboard edits after installation.

## 0.1.1-alpha.6

### Improvements

- Evaluate departure reminders every 30-second scheduler tick rather than only during the two-minute calendar refresh cycle.
- Cache personal calendar snapshots for two minutes per calendar, invalidating them when the local date or settings revision changes. Failed refreshes do not reuse stale calendar events.
- Preserve the five-minute live Waze cache.
- Send Companion App notifications with high priority to reduce Android background delivery delays.
- Use zero TTL for time-critical departure reminders only; other notifications retain their default TTL. Preserve dashboard navigation and generic notify action payloads.
- Add seven regression tests covering notification payloads and calendar snapshot behavior.

### Upgrade notes

Existing pickup records, settings, notification schedules and daily duplicate suppression remain unchanged. Restart Home Assistant after updating. No configuration changes are required.

Departure reminders are no longer queued for later delivery when the mobile push transport cannot immediately deliver them. The 30-second check interval does not guarantee delivery within 30 seconds; calendar or network delays and device behavior may still affect timing. Verify actual delivery with a locked Android phone. This is an experimental prerelease.

## 0.1.1-alpha.5

### Bug fixes

- Replace notification time selectors with plain HH:MM local wall-clock text fields to avoid unexpected timezone conversions during configuration.
- Validate notification times without timezone conversion, and add German and English input guidance and validation errors.
- Log previous and newly entered local notification times during configuration.
- Add regression tests for local morning and unassigned pickup notification times in winter and summer.

### Upgrade notes

Existing stored times are preserved, not automatically shifted. Review and correct morning and unassigned pickup times after updating, then save the configuration. Restart Home Assistant and refresh the frontend if necessary. Scheduler timing, daily duplicate suppression and pickup records remain unchanged. Live verification of the form and push delivery is still required. This is an experimental prerelease.

## 0.1.1-alpha.4

### Improvements

- Group pickup change notifications by caregiver and observed scheduler batch instead of sending a separate notification for each child.
- Combine identical pickup transitions into a single line; retain separate lines for different pickup times, additions, removals and time changes.
- Preserve duplicate suppression, including legacy per-child attempt keys during the upgrade day.
- Introduce one global travel time buffer in General settings, applied once to configured workplace sensor routes and live Waze estimates. The default is five minutes; zero disables the buffer.
- Remove individual workplace offsets. Fixed home travel time and manual overrides remain unchanged.
- Apply buffer changes immediately to cached raw Waze estimates and log raw travel time, buffer and total separately.
- Add regression tests for grouped notifications, travel buffers and migration.

### Upgrade notes

Existing pickup records and notification schedules are retained. The migration preserves an explicit global or previous live offset first, otherwise retains unanimous legacy workplace offsets; differing legacy offsets default to five minutes. Review the global travel buffer in General settings after updating. Restart Home Assistant and refresh the frontend if necessary.

Change notifications are grouped within each observed 30-second scheduler cycle; changes observed in separate cycles can still produce separate pushes. Morning, conflict and departure notification scheduling is otherwise unchanged. Live verification of grouped notifications, departure reminders, unassigned pickup warnings, conflict alerts and dashboard navigation remains pending. This is an experimental prerelease.

## 0.1.1-alpha.3

### Improvements

- Add debug diagnostics for notification scheduler ticks, configured recipients, due messages, duplicate suppression, send attempts and travel estimates. No message bodies or GPS coordinates are logged.
- Consolidate notification settings into a single native Home Assistant form with expandable caregiver and general sections, including the dashboard link.

### Upgrade notes

Existing notification settings and pickup records remain unchanged. The sending schedule and retry behavior are unchanged. Restart Home Assistant, enable debug logging for custom_components.family_pickup_planner.notifications and custom_components.family_pickup_planner.live_travel, and reproduce the missed notification. A completed service call does not confirm delivery to the phone. The new settings form needs live verification. This is an experimental prerelease.

## 0.1.1-alpha.2

### Improvements

- Combine pickups for the same caregiver and identical start/end times into a single native calendar event naming all children.
- Keep pickups with different times or caregivers, childcare absences and unresolved caregiver identities separate. Use the current caregiver name and deterministic IDs for combined events.
- Replace global and daily action dropdowns with directly selectable menu rows. Global actions include matching icons; selecting an action closes the menu and opens the corresponding dialog without a redundant Save step.
- Preserve existing confirmation dialogs for copying the previous week and recording or removing absences.
- Add seven calendar projection regression tests.

### Upgrade notes

Existing local plans, calendar entity IDs, card options and integration settings remain unchanged. Grouping affects the read-only native calendar presentation only; storage and push notification logic are unchanged. Restart Home Assistant after updating, then refresh the family dashboard and frontend cache if needed.

The new menu and grouped events still require practical verification. Live departure and push notification testing remains pending. This is an experimental prerelease.

## 0.1.1-alpha.1

### Improvements

- Add per-card appearance settings in the visual Lovelace editor: optional heading, custom title, optional logo and visibility of detailed conflict reasons.
- Hide the card heading by default.
- Remove redundant availability warnings and status icons for caregivers without a configured personal calendar. A configured but unavailable calendar still shows uncertainty.
- Simplify week navigation to previous and next arrows while preserving automatic weekend rollover.
- Consolidate previous-week copying, childcare absence ranges and upcoming absence overview into one menu in the week navigation row, removing the second toolbar row. Copy confirmation remains intact.

### Upgrade notes

Existing local plans and integration settings are retained. The card now hides its heading by default; enable it in the visual editor or set show_title: true in YAML. Detailed conflict reasons remain enabled by default. Restart Home Assistant after updating and refresh the frontend if necessary.

The patch version advances and the alpha counter restarts to work around observed prerelease ordering issues in Marketplace/HACS. Earlier releases remain unchanged. Live verification of card settings, mobile layout, update discovery and departure notifications is still required. This is an experimental prerelease.

## 0.1.0-alpha.10

### Improvements

- Open the upcoming planning week on Saturdays and Sundays, including automatic rollover for dashboards following the default week. Manual navigation remains unchanged.
- Replace green availability checkmarks with compact thumbs-up icons on caregiver buttons and remove the redundant central checkmark.
- Add optional pickup zones, Waze region and per-caregiver live-location travel estimates for departure reminders.
- Prioritize manual travel overrides and configured home travel time; fall back to calendar-based estimates when live routing is unavailable.
- Limit live routing to the three hours before pickup, caching results for five minutes per person and destination. GPS is only sent to Waze when enabled and is not stored by the planner.
- Trigger departure reminders if updated traffic estimates make departure overdue before pickup.

### Bug fixes

- Correct the frontend conditional branch after removing the central availability checkmark.
- Add automated weekend-date and live-route regression tests.

### Upgrade notes

Existing local plans and settings are retained. Restart Home Assistant after updating. Live location is opt-in; configure a HA person, pickup zone, Waze region and departure notifications. The Waze integration must provide the get_travel_times action. Existing calendar-based planning stays unchanged. Actual Waze service responses, notification delivery and browser appearance still require live testing. Different pickup zones are handled independently, without multi-stop routing. This is an experimental prerelease.

## 0.1.0-alpha.9

### Improvements

- Store pickup assignments and childcare absences locally in Home Assistant with atomic multi-record saves and stale-write protection.
- Remove external pickup calendar configuration, write operations and legacy adoption. Personal availability and holiday calendars remain read-only.
- Expose a read-only native Home Assistant calendar projection.
- Manage effective-dated pickup profiles, individual travel overrides and upcoming absences; retain stable caregiver IDs.
- Add optional morning pickup summaries, unassigned-pickup warnings, departure reminders, same-day change and conflict alerts, and dashboard links via dedicated HA notify actions.
- Register versioned Lovelace resources automatically in storage mode.
- Simplify the integration logo and update documentation and acceptance tests.

### Upgrade notes

**Breaking change:** Existing configuration is retained, but the new local pickup plan starts empty. External pickup events are deliberately not imported or deleted. Back up Home Assistant before upgrading, restart after installation and refresh the frontend if necessary. Do not remove and re-add the integration to upgrade.

Push notifications are disabled by default and can be configured individually. Changes are detected during running HA sessions only; missed morning notifications are not replayed. Departure reminders are estimates and are skipped when the route is unknown. Editing remains restricted to HA administrators. Live HA behavior, notification delivery, native calendar refresh and performance still require practical testing. This is an experimental prerelease.

## 0.1.0-alpha.8

### Improvements

- Compact phone layout with smaller spacing, side-by-side caregiver controls where space permits, and touch targets of at least 44 pixels for primary actions.
- Collapse empty status areas and unused day footers.
- Clarify conflict reasons and identify affected children and pickup times when their schedules differ.
- Group identical reasons by caregiver and status.

### Upgrade notes

Existing settings and calendar events are retained. Restart Home Assistant and refresh the browser or Companion App frontend cache if the previous card is still displayed. Mobile layout and conflict grouping need practical verification. Automatic resource cache invalidation remains pending.

## 0.1.0-alpha.7

### Improvements

- Show availability for every caregiver before assignment, with red conflict indicators, orange uncertainty indicators and neutral unchecked states. Assignments remain possible despite advisory warnings.
- Fetch each readable caregiver calendar once per weekly availability request, then calculate conflicts locally for all relevant pickup times.
- Run up to four independent calendar write groups concurrently while keeping writes within each calendar sequential and verifying actual mutations.
- Combine duplicate conflict messages and distinguish partially assigned pickups.
- Allow explicitly adopting the regular pickup time when an existing appointment differs from the schedule.
- Refine integrated dialogs, localize dates and clarify the previous-week replacement confirmation.

### Bug fixes

- Automatically retry connecting when the planner is unavailable during Home Assistant startup.
- Remove redundant open status text from the daily overview.
- Avoid duplicated version numbers in Marketplace release headings.

### Upgrade notes

Existing settings and calendar events are retained. Restart Home Assistant after updating and refresh the browser if the previous card is cached. Independent calendar writes may partially succeed if another calendar fails; inspect the reported outcome before retrying. This is an experimental alpha: real CalDAV performance, Waze route matching and the new browser interactions still require practical verification. Enable DEBUG for custom_components.family_pickup_planner for diagnostic measurements.

## 0.1.0-alpha.6

### Improvements

- Silent 60-second refresh and post-write refresh; remove routine save banners and refresh button.
- Move daily actions into the date header.
- Reduce duplicate calendar reads and no-op verification requests; bounded concurrent read-only preflight and week reads.
- Deduplicate identical caregiver/date/time availability checks.
- Add opt-in travel calculation and performance diagnostics, including calendar operations, write verification, WebSocket duration and settings lock wait.
- Warn about calendar operations taking at least two seconds.
- Preserve optional absence reasons in calendar titles.

### Upgrade notes

Existing configuration and calendar events are retained. Restart Home Assistant and refresh the browser if necessary. Enable DEBUG for custom_components.family_pickup_planner to diagnose performance. Logs can contain local entity IDs and schedule times; redact before sharing publicly. This remains an experimental alpha; practical latency and browser tests are pending.

## 0.1.0-alpha.5

### Improvements

- Compact weekly dashboard with bottom-aligned caregiver controls.
- Secondary actions moved into ellipsis menus; assigned pickup times are directly editable.
- Localized week range with ISO calendar week, clearer unassigned state and compact availability indicators.
- Optional absence reasons and notes; cancelled pickups remain distinct from unassigned pickups.
- Batch weekly pickup calendar reads: one request per child rather than five. Write verification remains unchanged.
- Remove redundant settings footer and automatically dismiss successful save notifications.

### Upgrade notes

Existing configuration, calendar events and branding are retained. Restart Home Assistant after upgrading and refresh the browser if the previous card is cached. Experimental alpha: verify calendar operations on test calendars.

## 0.1.0-alpha.4

- Allow setup without pickup profiles and distinguish missing schedules from no regular care.
- Localize removal dialog, require explicit confirmation and summarize configuration before saving.
- Recommend full-width Sections layout and adapt day columns to card width.
- Assume availability when a successfully read calendar has no conflicting events; failed reads remain unknown.
- Replace browser prompts with themed in-card dialogs and hide single-day absence action on days without care or pickup.
- Keep existing branding; logo simplification deferred.

## 0.1.0-alpha.3

- Normalize native HA date and time inputs, including single-digit hours and zero seconds.
- Specific validation errors for effective date and individual weekdays.
- Rename booking profiles to regular pickup times and clarify their meaning.
- Copy Monday pickup time to all weekdays with a review step before saving.
- Document the intentional exclusion of morning drop-off planning.

## 0.1.0-alpha.2

- Clearer German and English configuration labels for adding children, caregivers and workplaces.
- Explicit pickup calendar and personal availability calendar descriptions.
- Native Home Assistant RGB color picker, compatible with stored HEX colors.
- Local transparent branding icons (256 and 512 px), dashboard logo and updated README.
- Branding validation enabled in HACS CI.
- Existing configuration storage format unchanged.

## 0.1.0-alpha.1

- Initial experimental alpha: configurable children and caregivers, effective-dated booking profiles, weekly dashboard, calendar writes and absences, previous-week copying, conflict checks and native person avatars.
- Versioned settings storage, authenticated API and concurrent modification safeguards.
- HACS, Hassfest, unit tests and HA runtime import checks.

All alpha versions remain experimental. Live CalDAV/SOGo and browser interaction tests are required before production use.
