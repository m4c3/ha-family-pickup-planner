"""Test safe planner operations against a fake calendar backend."""
from datetime import date, timezone
import unittest
from test_settings import load

m = load("calendar_adapter")
DAY = date(2026, 12, 7)


class FakeBackend:
    def __init__(self):
        self.items = []
        self.calls = []
        self.ignore = False

    async def events(self, calendar, start, end):
        return list(self.items)

    def event(self, uid, p):
        return m.Event(uid, p["summary"], p["dtstart"], p["dtend"], p["description"])

    async def create(self, calendar, payload):
        self.calls.append("create")
        if not self.ignore:
            self.items.append(self.event("uid1", payload))

    async def update(self, calendar, uid, payload):
        self.calls.append("update")
        self.items = [self.event(uid, payload) if e.uid == uid else e for e in self.items]

    async def delete(self, calendar, uid):
        self.calls.append("delete")
        self.items = [e for e in self.items if e.uid != uid]


class CalendarTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.backend = FakeBackend()
        self.planner = m.PickupCalendar(self.backend, timezone.utc)
        self.payload = m.pickup_payload("child", DAY, "Parent", "15:00", timezone.utc)

    async def change(self, payload, expected=None):
        return await self.planner.change("calendar.pickup", "child", DAY, payload, expected)

    async def test_create_update_delete(self):
        event = await self.change(self.payload)
        self.assertEqual(event.uid, "uid1")
        changed = await self.change({**self.payload, "summary": "Other"}, event.fingerprint())
        self.assertEqual(changed.uid, event.uid)
        await self.change(None, changed.fingerprint())
        self.assertEqual(self.backend.calls, ["create", "update", "delete"])

    async def test_idempotent(self):
        e = await self.change(self.payload)
        await self.change(self.payload, e.fingerprint())
        self.assertEqual(self.backend.calls, ["create"])

    async def test_stale(self):
        await self.change(self.payload)
        with self.assertRaisesRegex(m.CalendarConflict, "stale_calendar"):
            await self.change(self.payload)

    async def test_unrecognized(self):
        self.backend.items.append(self.backend.event("external", {**self.payload, "description": ""}))
        with self.assertRaisesRegex(m.CalendarConflict, "unrecognized"):
            await self.change(self.payload)
        self.assertEqual(self.backend.calls, [])

    async def test_duplicate(self):
        self.backend.items = [self.backend.event("a", self.payload), self.backend.event("b", self.payload)]
        with self.assertRaisesRegex(m.CalendarConflict, "duplicate"):
            await self.change(self.payload)

    async def test_verify_failure(self):
        self.backend.ignore = True
        with self.assertRaisesRegex(m.CalendarConflict, "write_not_verified"):
            await self.change(self.payload)

    def test_absence_title_includes_optional_reason(self):
        self.assertEqual(m.absence_payload("child", DAY, "Krankheit")["summary"], "Keine Betreuung – Krankheit")
        self.assertEqual(m.absence_payload("child", DAY, "")["summary"], "Keine Betreuung")

    async def test_absence(self):
        p = m.absence_payload("child", DAY, "Holiday")
        self.assertEqual((p["dtend"] - p["dtstart"]).days, 1)
        self.assertEqual((await self.change(p)).start, DAY)
