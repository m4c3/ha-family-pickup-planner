"""Local pickup calendar backend. External calendars are read-only."""
from datetime import date, datetime, timedelta
from bisect import bisect_left, bisect_right
from uuid import uuid4
from .calendar_adapter import Event, CalendarConflict
from .planner import overlaps_day
from .diagnostics import measure
from .listeners import ChangeListeners


PREFIX = "local_pickup:"


class LocalBackend:
    def __init__(self, store, external):
        self.store = store
        self.external = external
        self.rows = {}
        self._events = {}
        self._date_index = {}
        self.changes = ChangeListeners()

    async def load(self):
        saved = await self.store.async_load()
        if saved is not None:
            self.rows = saved["rows"]
        self._events = self._decode(self.rows)
        self._date_index = self._index(self._events)

    async def events(self, calendar, start, end):
        if not calendar.startswith(PREFIX):
            return await self.external.events(calendar, start, end)
        return self.local_events(calendar, start, end)

    @staticmethod
    def _decode(rows):
        result = {}
        for calendar, records in rows.items():
            events = []
            for row in records.values():
                convert = datetime.fromisoformat if row["timed"] else date.fromisoformat
                events.append(Event(row["uid"], row["summary"], convert(row["start"]),
                                    convert(row["end"]), row["description"], row["location"]))
            result[calendar] = tuple(events)
        return result

    @staticmethod
    def _index(events):
        # Index only single-day events. Long or unusual events retain exact
        # overlap checks; one-day padding covers timezone and midnight edges.
        result = {}
        for calendar, records in events.items():
            buckets, other = {}, []
            for event in records:
                start = event.start.date() if isinstance(event.start, datetime) else event.start
                end = event.end.date() if isinstance(event.end, datetime) else event.end
                if end - start > timedelta(days=1):
                    other.append(event)
                else:
                    buckets.setdefault(start, []).append(event)
            result[calendar] = (sorted(buckets), buckets, other)
        return result

    def local_events(self, calendar, start, end):
        dates, buckets, other = self._date_index.get(calendar, ([], {}, []))
        # Stored local offsets and query timezone may differ after DST or a
        # timezone change. Two days of padding safely covers UTC offset limits
        # plus a record crossing midnight. The final overlap check is unchanged.
        first = start.date() - timedelta(days=2)
        last = end.date() + timedelta(days=2)
        candidates = [event for day in dates[bisect_left(dates, first):bisect_right(dates, last)]
                      for event in buckets[day]]
        candidates.extend(other)
        return [event for event in candidates if overlaps_day(event, start, end)]

    @staticmethod
    def encode(uid, payload):
        return {"uid": uid, "summary": payload["summary"],
                "start": payload["dtstart"].isoformat(), "end": payload["dtend"].isoformat(),
                "timed": isinstance(payload["dtstart"], datetime),
                "description": payload.get("description", ""), "location": payload.get("location", "")}

    async def save(self, rows):
        events = {key: value for key, value in self._events.items() if key in rows}
        changed = {key: value for key, value in rows.items() if value is not self.rows.get(key)}
        decoded = self._decode(changed)
        events.update(decoded)
        index = {key: value for key, value in self._date_index.items() if key in rows}
        index.update(self._index(decoded))
        with measure("local_plan.save", records=sum(len(v) for v in rows.values())):
            result = await self.store.async_save({"rows": rows})
            if result is False:
                raise OSError("storage_failed")
        self.rows = rows
        self._events = events
        self._date_index = index
        self.changes.notify()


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
            rows = dict(self.backend.rows)
            copied = set()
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
                if calendar not in copied:
                    rows[calendar] = dict(rows.get(calendar, {}))
                    copied.add(calendar)
                target = rows[calendar]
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
