"""Date index must retain exact overlap semantics and storage atomicity."""
import unittest
from datetime import date, datetime, timedelta, timezone
from test_calendar_adapter import local, m as adapter
from test_settings import FakeStore
from test_calendar_adapter import FakeBackend


class DateIndexTests(unittest.IsolatedAsyncioTestCase):
    async def test_index_matches_linear_scan(self):
        backend = local.LocalBackend(FakeStore(), FakeBackend())
        await backend.load()
        tz = timezone(timedelta(hours=1))
        base = date(2026, 12, 1)
        records = {}
        for i in range(400):
            day = base + timedelta(days=i)
            payload = adapter.pickup_payload("c", day, "Parent", "15:00", tz, "p")
            records[str(i)] = backend.encode(str(i), payload)
        payload = adapter.absence_payload("c", base + timedelta(days=401), "Closed")
        records["absence"] = backend.encode("absence", payload)
        await backend.save({"local_pickup:c": records})
        for offset in (0, 100, 399, 400, 401):
            start = datetime.combine(base + timedelta(days=offset), datetime.min.time(), tzinfo=tz)
            end = start + timedelta(days=1)
            expected = [e for e in backend._events["local_pickup:c"] if local.overlaps_day(e, start, end)]
            self.assertEqual(backend.local_events("local_pickup:c", start, end), expected)
        backend.store.fail = True
        with self.assertRaises(OSError):
            await backend.save({"local_pickup:c": {}})
        self.assertEqual(len(backend._events["local_pickup:c"]), 401)

    async def test_long_event_fallback_and_timezone(self):
        backend = local.LocalBackend(FakeStore(), FakeBackend())
        await backend.load()
        start = datetime(2026, 12, 1, 23, 30, tzinfo=timezone(timedelta(hours=-10)))
        end = start + timedelta(days=10)
        payload = {"summary":"Long", "dtstart":start, "dtend":end}
        await backend.save({"local_pickup:c":{"long":backend.encode("long",payload)}})
        query = datetime(2026, 12, 5, tzinfo=timezone.utc)
        self.assertEqual(len(backend.local_events("local_pickup:c", query, query + timedelta(days=1))), 1)


    async def test_removed_calendar_does_not_leave_cached_events(self):
        store = FakeStore()
        backend = local.LocalBackend(store, FakeBackend())
        await backend.load()
        day = date(2026, 12, 7)
        start, end = adapter.day_bounds(day, timezone.utc)
        rows = {}
        for child in ("c", "b"):
            payload = adapter.pickup_payload(child, day, "Parent", "15:00", timezone.utc, "p")
            rows["local_pickup:" + child] = {child: backend.encode(child, payload)}
        await backend.save(rows)
        retained = {"local_pickup:b": rows["local_pickup:b"]}
        store.fail = True
        with self.assertRaises(OSError):
            await backend.save(retained)
        self.assertEqual(len(backend.local_events("local_pickup:c", start, end)), 1)
        store.fail = False
        await backend.save(retained)
        self.assertEqual(backend.local_events("local_pickup:c", start, end), [])
        self.assertNotIn("local_pickup:c", backend._events)
        self.assertNotIn("local_pickup:c", backend._date_index)
        self.assertEqual(len(backend.local_events("local_pickup:b", start, end)), 1)
        restored = local.LocalBackend(store, FakeBackend())
        await restored.load()
        for calendar in rows:
            self.assertEqual(backend.local_events(calendar, start, end),
                             restored.local_events(calendar, start, end))

    async def test_clear_all_calendars(self):
        backend = local.LocalBackend(FakeStore(), FakeBackend())
        await backend.load()
        day = date(2026, 12, 7)
        start, end = adapter.day_bounds(day, timezone.utc)
        payload = adapter.absence_payload("c", day, "Closed")
        await backend.save({"local_pickup:c": {"a": backend.encode("a", payload)}})
        await backend.save({})
        self.assertEqual(backend.local_events("local_pickup:c", start, end), [])
        self.assertEqual(backend._events, {})
        self.assertEqual(backend._date_index, {})
