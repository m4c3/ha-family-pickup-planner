"""Local pickup calendar backend. External calendars are read-only."""
from copy import deepcopy
from datetime import date, datetime
from uuid import uuid4
from .calendar_adapter import Event, CalendarConflict
from .planner import overlaps_day
from .diagnostics import measure


PREFIX = "local_pickup:"


def local_id(child):
    return PREFIX + child["id"]


class LocalBackend:
    def __init__(self, store, external):
        self.store = store
        self.external = external
        self.rows = {}

    async def load(self):
        saved = await self.store.async_load()
        if saved is not None:
            self.rows = saved["rows"]

    async def events(self, calendar, start, end):
        if not calendar.startswith(PREFIX):
            return await self.external.events(calendar, start, end)
        return self.local_events(calendar, start, end)

    def local_events(self, calendar, start, end):
        result = []
        for row in self.rows.get(calendar, {}).values():
            convert = datetime.fromisoformat if row["timed"] else date.fromisoformat
            event = Event(row["uid"], row["summary"], convert(row["start"]),
                          convert(row["end"]), row["description"], row["location"])
            if overlaps_day(event, start, end):
                result.append(event)
        return result

    @staticmethod
    def encode(uid, payload):
        return {"uid": uid, "summary": payload["summary"],
                "start": payload["dtstart"].isoformat(), "end": payload["dtend"].isoformat(),
                "timed": isinstance(payload["dtstart"], datetime),
                "description": payload.get("description", ""), "location": payload.get("location", "")}

    async def save(self, rows):
        with measure("local_plan.save", records=sum(len(v) for v in rows.values())):
            result = await self.store.async_save({"rows": rows})
            if result is False:
                raise OSError("storage_failed")
        self.rows = rows


class LocalPickupCalendar:
    """Atomic multi-record writes, preserving the existing planner contract."""
    def __init__(self, backend, tz):
        import asyncio
        self.backend, self.tz = backend, tz
        self.lock = asyncio.Lock()

    async def read_day(self, calendar, child_id, day):
        from .calendar_adapter import day_bounds, find_owned
        events = await self.backend.events(calendar, *day_bounds(day, self.tz))
        return events, find_owned(events, child_id, day)

    async def change_group(self, changes):
        from .calendar_adapter import marker
        async with self.lock:
            rows = deepcopy(self.backend.rows)
            seen, results = set(), []
            for change in changes:
                calendar, child, day = (change[k] for k in ("calendar", "child_id", "day"))
                if calendar != PREFIX + child:
                    raise CalendarConflict("external_write_forbidden")
                key = (calendar, day)
                if key in seen:
                    raise CalendarConflict("duplicate_group_target")
                seen.add(key)
                events, current = await self.read_day(calendar, child, day)
                if (current.fingerprint() if current else None) != change["expected"]:
                    raise CalendarConflict("stale_calendar")
                if any(e is not current for e in events):
                    raise CalendarConflict("unrecognized_calendar_events")
                if change.get("protect_absence") and current and not isinstance(current.start, datetime):
                    raise CalendarConflict("absence_requires_explicit_removal")
                payload = change["payload"]
                target = rows.setdefault(calendar, {})
                if payload is None:
                    if current:
                        target.pop(current.uid)
                    fingerprint = None
                else:
                    if marker(child, day) not in payload.get("description", "").splitlines():
                        raise CalendarConflict("missing_ownership_marker")
                    uid = current.uid if current else uuid4().hex
                    target[uid] = self.backend.encode(uid, payload)
                    event = Event(uid, payload["summary"], payload["dtstart"], payload["dtend"],
                                  payload.get("description", ""), payload.get("location", ""))
                    fingerprint = event.fingerprint()
                results.append({"calendar": calendar, "child_id": child, "date": day.isoformat(),
                                "status": "verified", "fingerprint": fingerprint})
            if rows != self.backend.rows:
                await self.backend.save(rows)
            return results
