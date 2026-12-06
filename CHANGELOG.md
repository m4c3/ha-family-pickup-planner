# Changelog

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
