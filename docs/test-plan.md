# Local-storage acceptance test plan

Record exact commit/tag, HA version, device, outcome and anonymized logs. Use disposable settings and calendars for destructive/failure tests. Do not uninstall the integration to upgrade.

| ID | Test | Expected |
|---|---|---|
| A01 | Upgrade alpha.8 and restart | Settings retained; local plan empty; old external calendars untouched |
| A02 | Fresh setup | No pickup calendar selector; optional personal calendars and routes work |
| A03 | Restart twice | One versioned dashboard resource, no duplicates |
| A04 | YAML dashboard | No YAML changes; manual module URL works |
| A05 | Invalid route unit/value | Warning, not zero travel |
| A06 | Missing profile vs blank weekday | Distinct UI states |
| B01 | Assign two children to one person | One local save, both assignments visible |
| B02 | Change person, then set open | Update and removal persist |
| B03 | Restart and restore HA backup | Local assignments, absences, settings restored |
| B04 | Force storage save failure | No in-memory publication or partial group change |
| B05 | Two sessions edit same record | Stale request rejected |
| B06 | Two different caregivers at equal time | Rejected, no partial write |
| B07 | Different times and caregivers | Both persist |
| B08 | Rename caregiver | Stable ID remains assigned |
| B09 | New future profile | Earlier profile unchanged; existing events not silently rewritten |
| B10 | Edit/remove selected profile | Correct effective-date behavior |
| B11 | Manual time then change caregiver | Override retained |
| B12 | Adopt regular time | Intentional marker cleared |
| B13 | Copy previous week | Target regular times, target absences preserved, holidays skipped |
| C01 | Single absence with reason/note | All-day local entry; sibling unchanged |
| C02 | Range spans weekend and holiday | Eligible weekdays only |
| C03 | Upcoming absences | Next 180 days listed |
| C04 | Remove one absence | Only chosen record deleted, pickup open |
| C05 | Cancel or stale absence change | No unintended change |
| D01 | Empty personal calendar | Available |
| D02 | No personal calendar | Unchecked |
| D03 | Personal calendar unavailable | Unknown |
| D04 | Busy appointment overlaps pickup | Conflict; assignment remains allowed |
| D05 | Work ends 14:40, home travel 10 min, pickup 15:00 | Arrival 14:50, clear |
| D06 | Work ends 14:30, sensor 35 min + 5 offset | Arrival 15:10, conflict |
| D07 | Unknown route or invalid sensor | Uncertainty |
| D08 | Set manual 20 min override | Arrival 14:50; persists across restart |
| D09 | Remove override | Automatic calculation restored |
| D10 | Only earlier pickup conflicts | Correct child/time indicated |
| D11 | Free vs busy all-day event | Correct advisory status |
| D12 | Real Waze sensors | Debug reading, offset, arrival match |
| E01 | HA restart while dashboard open | Automatic recovery |
| E02 | Active non-admin with holiday read access assigns/clears pickups, changes times, manages absences, copies week and sets/removes travel override | All changes persist; native integration configuration remains admin-only |
| E09 | User lacks holiday calendar read access or is inactive | Planning access denied; no writes |
| E03 | Restricted personal calendar/sensor | No private event content, unknown result |
| E04 | Native calendar entity | Local assignments/absences visible; no write features |
| E05 | Native calendar refresh after assignment | Correct upcoming/current event |
| E06 | DST boundary | Local pickup time and all-day range correct |
| E07 | Inspect external calendars before/after all operations | No external writes |
| F01 | Desktop/mobile, light/dark | Compact, readable controls |
| F02 | Five repeated assign/change/remove/copy operations | Capture median/max local_plan.save and websocket durations |
| F03 | Weekly availability | One read per distinct personal calendar |
| F04 | Local weekly view | No external pickup calendar reads |
| F05 | Release update | Correct version, no duplicate tag in title |

Enable DEBUG for custom_components.family_pickup_planner through logger.set_level. Disable after tests. Never publish raw private logs.

## Release gate
All safety, persistence and authorization tests must pass. CI must succeed on exact candidate. Live HA tests and storage failure behavior remain unverified. Notification acceptance tests are listed below; live Companion App delivery remains to be verified.

## G — Morning push notifications

| ID | Test | Expected |
|---|---|---|
| G01 | Upgrade with no notification settings | No pushes sent |
| G02 | Configure caregiver action and time | Only own assigned children and times |
| G03 | Configure open-pickup action | Only unassigned/unknown pickups listed |
| G04 | Holiday, weekend, absence | No reminder for excluded care |
| G05 | Restart within scheduled minute | No duplicate attempt |
| G06 | Invalid/missing action | Rejected or logged, no arbitrary service call |
| G07 | Disable action | No further pushes |
| G08 | HA offline during scheduled minute | No automatic catch-up; documented |

| G09 | Enable departure reminder, manual travel 10 min, pickup 15:00 | One reminder around 14:50, no guessed route |
| G10 | Change today's caregiver while HA runs | Configured old/new recipients notified, no startup false positive |
| G11 | Add overlapping appointment | Optional confirmed conflict notification; no duplicate for same person/time |
| G12 | Configure local dashboard path | Push opens selected dashboard on Android/iOS |
| G13 | Leave advanced toggles off | Only configured morning messages sent |

## H — Planning week navigation

- H01: Friday opens current week; Saturday and Sunday open next Monday's week; Monday opens current week.
- H02: An open dashboard following the default advances on Saturday without interrupting a save or dialog.
- H03: Navigate using the previous/next arrows only. A manually selected non-default week remains selected; navigating back to the default week resumes automatic rollover. No separate default-week button is shown.
- H04: Absence range calculations retain ordinary Monday-of-date behavior.

## I — Live travel and status icons

- I01: Clear availability shows green thumb on person button only; no central check or empty status gap.
- I02: Red/orange warnings remain visible.
- I03: Configure child zone and caregiver person, enable live travel; manual override wins, home uses home minutes, away calls Waze.
- I04: No calls outside three-hour window or when disabled; cache limits calls to every five minutes per route.
- I05: Unavailable location, service or malformed response uses fallback; unknown estimate does not send guessed departure.
- I06: Test actual Companion App departure alert and same-day change while route request is running.
- I07: Different pickup zones produce separate reminders; no multi-stop estimate.

## J — Card appearance

- J01: Existing card without appearance options renders no title or logo.
- J02: Enable title in the visual editor; default localized heading and logo appear.
- J03: Custom title persists after save and reload; hiding logo retains title.
- J04: Disable title; both heading and logo disappear; unrelated config keys are retained.
- J05: Two cards with different appearance settings render independently.

- J06: Disable conflict reasons in the visual editor. The warning summary, red/orange buttons and reason tooltips remain, but detailed inline text disappears. Re-enable to restore details; verify persistence and independent card settings.

- J07: Assign a caregiver without a personal calendar. No availability warning or status icon is shown; the normal selected border remains. A configured but unavailable calendar still shows uncertainty.

- J08: Week navigation, calendar week and global menu icon share one row on desktop and phone. Copy previous week is in the global menu with its existing confirmation; range and absence overview remain accessible. Daily menus remain unchanged.

- J09: Global and daily action menus list directly clickable actions without a select or save button. Choosing an item closes the menu and opens the corresponding dialog or performs the selected non-destructive action. Close/Escape cancels without changes. Copy and absence confirmations remain intact.

- E08: Native calendar combines pickups only for the same caregiver and identical start/end times; different times, people, dates and absences stay separate. Original per-child records are unchanged. Verify the combined entry in the family dashboard after its refresh.

- G14: Open notification settings in one form; expand each caregiver and common section, edit and save. Existing values remain populated, including disabled recipients. Save through main configuration menu; reopen and verify persistence. Debug logs show scheduler ticks, due messages, suppression and service-call results without message bodies or GPS coordinates.

- G15: Set the global travel buffer in General settings (default 5 minutes, 0 disables). Verify configured sensor routes and live/cached Waze estimates include it once, while home and manual overrides remain unchanged. Upgrade legacy routes: unanimous offsets are preserved; differing offsets use 5 minutes unless an explicit global or legacy live offset exists. Verify route forms no longer show separate offsets.

- G16: Reassign two children together from one notified caregiver to another. Exactly one change push per caregiver per observed scheduler tick; identical time changes share a line, mixed changes and different times remain separate lines in the same push. No changes or completed pickups trigger no push. Legacy attempt keys remain respected on upgrade day. Other notification types and timing unchanged.

- G17: Enter morning and open pickup times as HH:MM local text, save, reopen and verify unchanged values and scheduler logs. Verify winter/summer time and reject invalid hours, minutes, seconds and timezone suffixes. Review existing settings after upgrade; do not automatically shift stored times. Daily duplicate suppression remains unchanged.

- G18: Verify departure checks run every 30 seconds with personal calendar snapshots refreshed every two minutes and Waze estimates cached for five minutes. Settings revision/day changes invalidate calendar snapshots; a failed refresh does not reuse stale events. Android Companion App pushes use high priority, departure pushes additionally use ttl=0, preserving the dashboard link and other notification actions. Verify actual delivery with screen locked.

- J10: A regular 16:30 pickup overridden to 16:15 shows editable 16:15 and muted Regular: 16:30 beneath it on the same child row. Equal times show no secondary label. Restoring the regular time removes the secondary label. Verify mobile/desktop and German/English; non-admin daily travel override is visible.

- J11: Background refresh with unchanged plan and availability does not rebuild the DOM. Changed plan, availability, error or recovery still refreshes the UI. Verify on mobile and desktop.
- C06: Range preflight uses one absence_targets request, preserves holiday/weekend exclusion and fingerprints; an intervening edit is rejected at actual save.
