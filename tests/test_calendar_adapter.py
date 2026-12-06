"""Pure event and local persistence tests."""
from datetime import date, timezone
import unittest
from test_settings import load, FakeStore

m = load("calendar_adapter")
DAY = date(2026, 12, 7)
local = load("local_backend")


class FakeBackend:
    def __init__(self):
        self.items = []
        self.calendars = {}
        self.reads = []

    async def events(self, calendar, start, end):
        self.reads.append(calendar)
        return self.calendars.get(calendar, [])

    def event(self, uid, p):
        return m.Event(uid, p["summary"], p["dtstart"], p["dtend"], p["description"])


class LocalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = FakeStore()
        self.external = FakeBackend()
        self.backend = local.LocalBackend(self.store, self.external)
        await self.backend.load()
        self.planner = local.LocalPickupCalendar(self.backend, timezone.utc)

    def change(self, child="c", expected=None, payload=None):
        return dict(calendar="local_pickup:" + child, child_id=child, day=DAY,
                    expected=expected, payload=payload or m.pickup_payload(child, DAY, "Parent", "15:00", timezone.utc, "p"))

    async def test_persistence(self):
        result = await self.planner.change_group([self.change()])
        new = local.LocalBackend(self.store, self.external)
        await new.load()
        self.assertEqual(new.rows, self.backend.rows)
        self.assertEqual(result[0]["status"], "verified")
        self.assertFalse(self.external.reads)

    async def test_atomic_failed_save(self):
        self.store.fail = True
        with self.assertRaises(OSError):
            await self.planner.change_group([self.change(), self.change("b")])
        self.assertEqual(self.backend.rows, {})

    async def test_stale_group_is_atomic(self):
        await self.planner.change_group([self.change()])
        before = self.backend.rows
        with self.assertRaisesRegex(m.CalendarConflict, "stale_calendar"):
            await self.planner.change_group([self.change("b"), self.change()])
        self.assertEqual(self.backend.rows, before)
        self.assertNotIn("local_pickup:b", before)

    async def test_external_write_forbidden(self):
        with self.assertRaisesRegex(m.CalendarConflict, "external_write_forbidden"):
            await self.planner.change_group([{**self.change(), "calendar": "calendar.external"}])

    async def test_create_update_delete(self):
        r = (await self.planner.change_group([self.change()]))[0]
        updated = self.change(expected=r["fingerprint"], payload=m.pickup_payload("c", DAY, "Other", "16:00", timezone.utc, "q"))
        r = (await self.planner.change_group([updated]))[0]
        await self.planner.change_group([{**updated, "expected":r["fingerprint"], "payload":None}])
        self.assertEqual(self.backend.rows["local_pickup:c"], {})

    def test_absence_title(self):
        self.assertEqual(m.absence_payload("c", DAY, "")["summary"], "Keine Betreuung")
