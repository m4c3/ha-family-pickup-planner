# Acceptance test plan — next alpha / beta candidate

Use disposable calendars, not actual childcare appointments, for destructive and failure tests. Record build/tag, HA version, calendar backend, device, result (pass/fail/not tested), observed duration, and anonymized log excerpt. Previously reported manual successes are not proof for a new build.

## A — Upgrade and setup

| ID | Procedure | Expected |
| --- | --- | --- |
| A01 | Upgrade an alpha.8 installation and restart HA | Existing children, people, routes, profiles and calendar events unchanged |
| A02 | Open stored dashboard resources | One planner module URL with current version query; no duplicates |
| A03 | Restart twice and upgrade again | Same resource ID; version query updated; no manual cache reset on a newly loaded dashboard |
| A04 | Use YAML-managed resources | YAML untouched; manual versioned resource remains supported |
| A05 | Configure read-only pickup calendar | Explicit technical warning; no test writes |
| A06 | Configure unavailable or non-minute sensor | Explicit technical warning; no zero-minute fallback |
| A07 | Select valid calendars/sensors | No technical warnings; settings save |
| A08 | Setup without profiles | Works; missing schedule distinct from no care |
| A09 | Rename caregiver | Existing old-name events still resolve; ambiguous reused name rejected |

## B — Profiles and calendar operations

| ID | Procedure | Expected |
| --- | --- | --- |
| B01 | Add future profile with Thursday exception and blank Friday | Earlier weeks unchanged; new schedule starts on date |
| B02 | Select existing effective date, edit and save | Only selected profile replaced |
| B03 | Remove future profile explicitly | Earlier effective profile applies; existing calendar events unchanged |
| B04 | Copy Monday to week and adjust Thursday | Review before save; exceptions retained |
| B05 | Assign shared pickup; change person; set open | Create/update/delete verified in HA and external calendar, no duplicate |
| B06 | Assign two distinct times and caregivers | Both independent entries correct |
| B07 | Try different caregivers at equal time | Rejected without partial change |
| B08 | Change pickup time manually, then change caregiver | Intentional marker preserved; time unchanged |
| B09 | Change regular profile, then adopt regular time | Existing appointment initially retained; explicit adoption updates time |
| B10 | Copy previous week over existing assignments | Uses current profiles, retains target absences, skips holidays and incompatible assignments |
| B11 | Create unrelated or recurring event in pickup calendar | No silent overwrite/delete |
| B12 | Change event externally after dashboard read | Stale write refused, reload shows external change |

## C — Absence management

| ID | Procedure | Expected |
| --- | --- | --- |
| C01 | Record single-day absence with reason/note | All-day event, reason in title; sibling unchanged |
| C02 | Record range spanning weekend and holiday | Eligible weekdays only |
| C03 | Open upcoming absence overview | Owned absences listed for next 180 days; failed calendar clearly indicated |
| C04 | Remove one absence from overview | Only selected event deleted; pickup open |
| C05 | Cancel removal or use stale fingerprint | No unintended deletion |

## D — Availability and travel

Use controlled events titled Work/Arbeit and fixed test sensor values. Example pickup 15:00, work ends 14:30, sensor 35 min + offset 5 min = arrival 15:10 and conflict.

| ID | Procedure | Expected |
| --- | --- | --- |
| D01 | Empty readable personal calendar | Available |
| D02 | No personal calendar | Neutral unchecked status |
| D03 | Personal calendar unavailable | Unknown, not available |
| D04 | Busy appointment overlaps 15:00 | Red indicator; assignment still allowed |
| D05 | Work without location ends 14:40, home travel 10 min | Arrival 14:50, clear |
| D06 | Matching route sensor 35 min + 5 offset, work ends 14:30 | Arrival 15:10, conflict |
| D07 | Unknown location or unavailable sensor | Orange uncertainty |
| D08 | Set manual travel override 20 min for same day/person | Arrival 14:50; override persists after restart |
| D09 | Remove override | Automatic route calculation restored |
| D10 | Different pickup times, only earlier conflicts | Relevant child/time displayed; no duplicate warning |
| D11 | Transparent/free appointment and all-day busy event | Free ignored, busy reported |
| D12 | Verify both real Waze sensors | DEBUG source=sensor, actual reading, offset, arrival and slack match expected |

## E — Reliability and security

| ID | Procedure | Expected |
| --- | --- | --- |
| E01 | Open dashboard while HA restarts | Automatic recovery without reload |
| E02 | Edit external calendar with dashboard open | Background refresh within normal polling interval |
| E03 | Two sessions change same event | One stale request rejected; no duplicate |
| E04 | Fail one independent calendar during group write | Per-target verified/uncertain/not_attempted, no false global success |
| E05 | Read-only and restricted non-admin user | Only authorized data; write denied; travel settings admin-only |
| E06 | Restart during operation | Reopen and verify external events before retrying |
| E07 | Test week around DST transition | Correct local pickup times and exclusive all-day ends |

## F — UI and performance

| ID | Procedure | Expected |
| --- | --- | --- |
| F01 | Desktop, phone portrait, four caregivers, dark/light | Readable controls; no clipping; compact layout |
| F02 | Switch week / assign / change / remove / copy / absence, five repetitions each | Capture [PERF] durations and report median/max; no normal save banners |
| F03 | Inspect weekly availability logs | One read per distinct readable availability calendar per refresh |
| F04 | Inspect independent writes | Overlap across calendars; no overlap within same calendar |
| F05 | Compare against alpha.6 historical averages | assign 4.26 s, copy 8.54 s, week 0.40 s; compare like-for-like workloads |
| F06 | Review release update dialog | Correct version, no duplicate tag in title, formatted notes |

Enable diagnostics through Developer Tools → Actions:
```yaml
action: logger.set_level
data:
  custom_components.family_pickup_planner: debug
```
Disable with warning after testing. Redact personal entity IDs, timestamps and any unrelated private log content before public sharing. No raw production logs in GitHub.

## Release gate

All safety-critical tests (A01, B05–B07, B10–B12, C01–C05, D03, D07, E01–E07) must pass; no unresolved data-loss or authorization bug. Automated CI must pass on exact candidate. Browser/real HA/CalDAV tests are not replaced by import smoke tests. Notifications, logo revision, automated browser tests and ETag investigation remain separate backlog items until implemented.
