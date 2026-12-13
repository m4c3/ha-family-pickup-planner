# Calendar adapter

The local plan store is authoritative. `calendar_adapter.py` defines internal event records, ownership markers, fingerprints and time-bound helpers. `local_backend.py` implements indexed local reads and atomic group changes; no external calendar writes are permitted.

`ha_calendar.py` reads configured holiday and personal availability calendars. Failed reads must not be interpreted as availability. `calendar.py` exposes a read-only native Home Assistant calendar projection, refreshed after committed changes.

Existing external pickup events are neither imported nor deleted. See [local storage](local-storage.md), [conflict detection](conflicts.md) and [acceptance tests](test-plan.md).
