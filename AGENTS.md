# AGENTS.md — Family Pickup Planner

Repository-wide instructions for human contributors and coding agents. Read this file before changing code. It describes the intended product, architecture and safety boundaries. Inspect current source and CI before asserting a feature works; older documents can contain historical development notes. Do not treat this file as evidence of live compatibility.

## Project and scope

- Repository: m4c3/ha-family-pickup-planner (public, MIT).
- Home Assistant custom integration domain: `family_pickup_planner`; Lovelace card: `custom:family-pickup-planner-card`.
- Minimum supported HA version currently declared: 2026.3.0. Marketplace (formerly HACS) category: Integration. Keep `hacs.json` compatible.
- Product goal: coordinate childcare pickups across arbitrary children and caregivers using existing calendars, effective-dated pickup schedules and travel estimates.
- No prescribed family structure, gender, role, number of people or office weekdays. Caregivers need neither an HA account nor an availability calendar. Use generic example names.
- Morning drop-offs are intentionally outside current scope: assume established routines usually suffice. Morning notifications and general-purpose calendar editing are deferred.
- English source, identifiers and technical documentation; German and English user-facing translations. Use clear, neutral wording; distinguish pickup times from attendance or drop-off times.

## Source layout

All integration code lives under `custom_components/family_pickup_planner/`.

| File | Responsibility |
| --- | --- |
| `manifest.json`, `const.py` | Domain, dependencies, version, HA metadata |
| `__init__.py` | Config entry lifecycle, storage, planner registration, HTTP static resources |
| `config_flow.py` | Initial configuration and options wizard, native HA selectors |
| `models.py` | Pure validation, normalization, effective-dated profiles |
| `storage.py` | Versioned HA Store, revisions, locks, snapshots |
| `calendar_adapter.py` | Pure event representation, ownership, fingerprints, verified mutations |
| `ha_calendar.py` | Adapter to HA calendar entity methods |
| `planner.py` | Week views, assignments, absences, copying, adoption |
| `conflict.py` | Pure advisory availability/travel calculation |
| `websocket.py` | Authenticated API, permissions, server-side ID mapping |
| `frontend/pickup-planner-card.js` | Native dependency-free custom element |
| `strings.json`, `translations/{en,de}.json` | Matching configuration/options translations |
| `brand/icon.png`, `brand/icon@2x.png` | Local transparent PNG branding, 256/512 px |

Tests are under `tests/`; documentation under `docs/`. See README, CHANGELOG and docs/requirements.md for public product context. No extra database, separate CalDAV credentials, external frontend libraries or CDN dependencies are required.

## Configuration and persistence

- Each child has its own dedicated pickup calendar. Effective-dated weekday profiles are optional at setup; distinguish missing effective profiles from explicitly blank weekdays. Do not confuse it with the child's personal appointment calendar.
- Each caregiver has a configurable name, optional availability calendar, optional existing HA person entity and optional color. Profile images come from existing HA person entities; otherwise show initials. No independent uploads, external image URLs or mandatory HA accounts.
- General settings: home-office location label, one-way home-to-pickup travel minutes, optional holiday calendar. Workplaces are named routes with a minute-valued sensor and configurable offset.
- Use HA native date/time/color/entity selectors, with explicit labels and explanatory text. Validate native selector values at the boundary, normalize stored dates to ISO YYYY-MM-DD and times to HH:MM; accept supported native formats, reject nonzero seconds, preserve blank days as no regular care. RGB selector values convert to existing HEX storage representation.
- Monday copy is a review step, not a silent save. Prefill weekdays from Monday, allow individual adjustments, then persist.
- Booking profiles are effective-dated; choose latest profile effective on target day. Preserve history and future profiles, replace only same effective date intentionally. Never silently rewrite existing pickup events when a profile changes.
- HA versioned Storage is authoritative for mutable settings; config entry initial data is bootstrap only. Preserve existing settings on upgrades; use explicit migrations for schema changes. Snapshot copies and revision checks prevent lost updates. Hold settings lock throughout mutations; keep lock ordering consistent (settings before calendar). Removing a configuration item or integration must not delete external calendar events.

## Calendar semantics and safety

- HA calendar entities are the authoritative pickup data source; CalDAV Complete/SOGo and Android are target environments, not hard dependencies. Use actual HA entity API for UID-aware writes and verify signatures against supported HA versions.
- Monday–Friday planning. Configured public holidays mean no care; school holidays alone do not. Blank profile weekdays mean no regular care. Shared pickup by default; only differing pickup times permit different caregivers. Do not silently change other children's assignments.
- Pickup events are timed five-minute appointments, currently titled "<configured name> holt ab". Absences are all-day events with exclusive next-day end; include optional reason and optional note. Skip weekends and holidays for absence ranges; current limit is 366 days and 1000 targets. Replacing pickups with absence requires explicit confirmation. Removing absence leaves pickup open.
- Open means unassigned; do not write an "open" calendar event. Do not conflate an unavailable calendar with an empty one.
- Ownership marker is a versioned child/date line in event description (inspect calendar_adapter.py). Do not modify unrecognized or recurring events; explicit adoption is restricted to recognized five-minute, non-recurring events and preserves existing metadata. Never delete arbitrary events.
- Use expected fingerprints, stable UID, preflight reads, serialized operations and fresh read-after-write verification. Return partial outcomes (verified / uncertain / not_attempted). Never report success based solely on a successful API call; never blindly retry uncertain writes. External clients are not protected by in-process locks; do not claim atomic multi-calendar transactions or ETag guarantees unless implemented and tested.
- Copy previous week only after confirmation: carry caregiver choices, use target profile times, skip target holidays, preserve target absences, do not carry exceptional times or source absences. Report incompatible assignments. Investigate preservation of existing target entries and unknown names as part of tests.
- Timezone: use HA configured timezone for day boundaries and comparisons, all-day dates remain dates. Test DST and date boundaries; do not assume browser timezone equals HA timezone.

## Availability and travel

- Advisory only: never prevent a valid pickup assignment due to availability/travel warnings.
- Personal availability calendars contain timed busy work events titled Work or Arbeit, actual work start/end and matching location; blank work location uses configured home-office fallback. Explicit Urlaub/Frei/Vacation/Day off and transparent events are handled where metadata permits.
- Check other overlapping busy appointments as well. A successfully read calendar without conflicting events is assumed available, even without work entries. Unknown location when travel is required, unavailable calendars and invalid travel sensors remain uncertain. No calendar configured = not checked.
- Home travel is one-way to pickup location. Workplace travel uses current finite nonnegative sensor minutes plus configured offset; never interpret an unknown reading as zero. Current values are estimates, not forecasts. Manual travel override exists for a check; durable per-day overrides are not yet implemented.
- Do not expose personal event titles/descriptions via conflict API. Return minimal warning codes, times and estimates. Respect read permissions on calendars and sensors.

## API and frontend

- Week reads fetch each pickup calendar once across the five-day range and partition events by overlap (exclusive end). Do not reuse these snapshots for write preflight or verification.

- Authenticated WebSocket namespace `family_pickup_planner/`: discover, week, assign, absence, copy_week, adopt, conflicts. Inspect websocket.py and docs/websocket.md for exact schemas.
- Resolve child/caregiver IDs and entity mappings server-side; never accept arbitrary calendar IDs or raw event payloads from clients. Check read permission for configured pickup/holiday calendars and control permission for mutated targets. Recheck revision under settings lock. Settings are managed through native HA config/options flow. Verify permission behavior in real HA tests.
- Lovelace resource `/family_pickup_planner/pickup-planner-card.js`, local header icon `/family_pickup_planner/icon.png`. Card discovers a single readable planner or accepts explicit entry_id. Resource registration is currently manual.
- Responsive week view: recommend full width via getGridOptions in Sections dashboards; use CSS container queries on actual card width, not viewport width (five columns above 760 px, two at 481–760 px, one at 480 px or below). Shared/split selection, bottom-aligned direct caregiver buttons, secondary actions in ellipsis menus, autosave, silent 60-second polling and refresh after writes. Preserve visible error/uncertain states; no normal save/loading banners once data is loaded. Keep controls serialized while writing. Do not show old data as current after a failed reload.
- Use HA theme variables, native person pictures, accessible controls and textContent for untrusted strings; no HTML injection or external requests. Keep DE/EN UI strings synchronized. Use themed in-card HTML dialogs with explicit confirmation; no browser prompts. Avoid changes to user-facing UX without considering the approved design.

## Development and verification

- Work on `develop`. Keep `main` on a tested release commit. Never force-push, rewrite history, expose private data, or deploy to a live HA instance without explicit approval.
- Read relevant code and tests before edits. Keep changes focused, preserve backward compatibility and add regression tests for every bug. Prefer pure functions for models/conflicts, thin HA adapters and no unnecessary dependencies.
- Python: async HA APIs, no blocking IO on the event loop, meaningful errors, no broad silent catches; avoid logging personal data. JavaScript: no build step currently; guard asynchronous stale responses and disconnect lifecycle.
- From repo root run:

```sh
python -m compileall -q custom_components tests
python -m unittest discover -s tests -v
python -c "import json,pathlib; [json.loads(p.read_text()) for p in pathlib.Path('custom_components').rglob('*.json')]"
node --check custom_components/family_pickup_planner/frontend/pickup-planner-card.js
```

- CI: Python 3.13 unit tests, Node 22 syntax check, Hassfest, HACS validation (including brands), HA 2026.3.0 Docker import smoke test. Read actual job logs, not just green status. Keep manifest keys domain/name then alphabetical. Category currently productivity_information.calendars_todos. Do not disable checks to obtain a green build.
- Unit tests use fake storage/calendar backends. They do not prove HA config flows, WebSocket permissions, browser interactions or live CalDAV behavior. Expand runtime testing, including minimum HA and current supported HA versions. Test setup/options, stale settings, failed saves, permissions, unknown/recurring events, external changes, partial failures, holiday/absence handling, copy week, DST and invalid inputs.
- First live tests use disposable calendars only; see docs/alpha-test.md. Confirm create/update/delete in HA and actual CalDAV/SOGo, then Android sync, before production usage.

## Releases

- Current development line is experimental 0.1.0-alpha.x. Verify actual published version via GitHub rather than assuming manifest equals installed version.
- Update manifest version and CHANGELOG, keep tag v<manifest version>, publish prerelease for alpha. Run Tests, HACS/Hassfest and Runtime on the exact candidate SHA; inspect all jobs and warnings. Publish only after success and explicit maintainer approval. Do not move an existing release tag.
- Current publish-alpha.yml is a version-specific workflow; review target/tag/trigger for each release. It waits for candidate CI, creates a prerelease and promotes main via non-forced fast-forward. Check both release target and main afterward. Avoid repeatedly triggering release workflows for unrelated commits. A release must include all integration files and branding assets.
- Marketplace may initially inspect main even for prereleases; keep main at the approved tested release. Existing installations must retain configuration. Document any necessary restart, cache refresh or migration.
- Never claim publication, test success or compatibility without verification. Report actual commit, CI links, limitations and unresolved blockers.

### Changelog and release notes conventions

- Maintain `CHANGELOG.md` in English, newest version first, with one exact level-two heading per version: `## 0.1.0-alpha.7` (no leading v). The publish workflow extracts that section until the next level-two heading and uses it as the GitHub release body.
- Git tag: `v0.1.0-alpha.7`. GitHub release title: a short descriptive phrase only, e.g. `Faster calendar operations`. Do NOT include the tag, version number, or a redundant project name in the release title or body heading. Home Assistant Marketplace already prepends the version; including it in the title produces duplicate headings such as `v0.1.0-alpha.6 - v0.1.0-alpha.6 - Silent refresh and performance diagnostics`.
- Use level-three headings `### Improvements`, `### Bug fixes` (when applicable), and `### Upgrade notes`. Use concise Markdown bullets describing user-visible changes, not commit dumps. Omit empty sections. Include migration/restart/cache instructions where relevant, actual compatibility limitations, and experimental status. Do not promise unverified fixes or performance gains.
- Example:

  ```markdown
  ## 0.1.0-alpha.7

  ### Improvements

  - Describe the user-visible improvement.

  ### Bug fixes

  - Describe the corrected behavior.

  ### Upgrade notes

  Existing settings are retained. Restart Home Assistant after updating.
  ```

- Generate release notes directly from the matching changelog section; keep the version in the manifest, tag and changelog consistent. Before publishing, verify that the extraction produces nonempty notes, that the release title does not contain the version, and that no private data appears. After publishing, check the actual GitHub release and, when available, the Marketplace update dialog.
- The duplicate-title issue was observed in alpha.6. Apply the corrected title convention starting with the next release; no standalone release or retag is needed for this cosmetic issue.

## Open work and priorities

1. Confirm the next alpha fixes optional profile setup and Alpha 3 fixes the reported native date/time form error in real HA; obtain field-specific diagnostics if not. Monday copy must be tested with blank days and edited exceptions.
2. Verify actual CalDAV Complete/SOGo operations and event metadata; examine conditional writes/ETags where supported. Add real HA config-flow, WebSocket and browser interaction tests.
3. Validate selected calendar create/update/delete capabilities and sensor units/availability during setup; no destructive test write during configuration.
4. Automatic Lovelace resource registration (use supported HA APIs, handle storage/YAML modes and avoid duplicate resources).
5. Refine and test in-card dialogs, booking profile editor, future absence overview, and persistent individual day/time/travel overrides. Distinguish intentional time overrides from changed profiles; do not silently rewrite events.
6. Review stable caregiver identity across renames, same-time invariants across all mutation paths, timezone consistency, read performance and external concurrency limitations.
7. Refresh stale historical documentation; improve release automation, screenshots and public documentation. No general calendar editor or morning planning unless maintainer changes scope.

## Branding backlog

- Retain the current published icon for now. Later simplify the calendar by removing its two top binding rings; retain the arrow motif, not a car. Review the design before replacing the 256/512 px transparent icons.

## References

- docs/requirements.md — approved product requirements.
- docs/configuration.md — configuration and storage.
- docs/calendar-adapter.md — calendar adapter design (historical notes may be stale).
- docs/websocket.md — API contracts (later sections supersede early historical limitations).
- docs/conflicts.md — advisory availability rules.
- docs/dashboard.md — resource setup and current UI.
- docs/alpha-test.md — local verification checklist.
- https://developers.home-assistant.io/ and https://contributors.home-assistant.io/ — HA developer references.
- https://github.com/ivenos/ha_caldav — intended CalDAV Complete backend; verify actual installed version.

Keep this file current when architecture, safety rules, workflows or scope change. Do not include real family names, personal calendar identifiers, addresses, tokens or local configuration in this public repository.

Performance: bounded concurrent read-only requests and up to four independent calendar write groups, sequential verified mutations within each calendar. No-op assignments may return the fresh matching read without another verification request. Absence protection is enforced in preflight and immediate mutation checks. Use the weekly availability API to read each readable caregiver calendar once per refresh, then evaluate all visible slots locally. No cross-refresh calendar cache.

For travel debugging, use opt-in DEBUG logging in conflict.py; log source, numeric sensor reading, offset, total, end/pickup/arrival/slack and status, never private event titles or raw locations. Absence calendar title includes the reason when present; dashboard remains compact.

Performance diagnostics use diagnostics.measure with monotonic time and no event content. DEBUG includes calendar operations, WebSocket handler duration, verification, preflight and settings lock wait; slow calendar operations (>=2s) warn. A WebSocket timing outcome is not a substitute for verified write status. Do not log raw requests or credentials.

Independent write groups may complete after another calendar fails; report verified, uncertain and not_attempted per target, with no automatic rollback. Startup retries must recover after unknown_command without manual page reload. Availability badges are advisory and must visually override selected person colors on conflict or unknown status.

Mobile UI: at card widths <=480 px minimize vertical whitespace and use side-by-side caregiver buttons where space permits; preserve 44 px primary touch targets. Collapse empty status areas. Group conflict reasons by caregiver/status and show affected child/time when pickup schedules differ. Do not claim two full days fit on all devices without practical verification. Automatic frontend resource cache invalidation remains open.

Roadmap increment: explicit effective-date profile selection/edit/delete, non-destructive setup capability warnings, historical caregiver name aliases, stored admin-only daily travel overrides, intentional time marker, upcoming absence listing/removal, and versioned storage-mode resource registration. See docs/test-plan.md for acceptance gate. YAML resource mode is untouched. Historical names remain reserved against ambiguity. Notification automation, logo revision, full browser/runtime tests and ETag support remain open.
