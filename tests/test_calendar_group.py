"""Group write and explicit legacy adoption tests."""
from datetime import timezone
import unittest
from test_calendar_adapter import FakeBackend, DAY, m


class MultiBackend(FakeBackend):
    def __init__(self):
        super().__init__()
        self.calendars = {}
        self.fail_calendar = None

    async def events(self, calendar, start, end):
        return list(self.calendars.get(calendar, []))

    async def create(self, calendar, payload):
        if calendar == self.fail_calendar:
            raise OSError("network")
        self.calendars.setdefault(calendar, []).append(self.event(calendar, payload))

    async def update(self, calendar, uid, payload):
        self.calendars[calendar] = [self.event(uid, payload) if e.uid == uid else e
                                    for e in self.calendars[calendar]]


class GroupTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.backend = MultiBackend()
        self.planner = m.PickupCalendar(self.backend, timezone.utc)
        self.changes = [dict(calendar=f"calendar.{k}", child_id=k, day=DAY,
                             payload=m.pickup_payload(k, DAY, "Parent", "15:00", timezone.utc),
                             expected=None) for k in ("a", "b")]

    async def test_group_success(self):
        results = await self.planner.change_group(self.changes)
        self.assertEqual([r["status"] for r in results], ["verified", "verified"])

    async def test_partial_failure(self):
        self.backend.fail_calendar = "calendar.b"
        results = await self.planner.change_group(self.changes)
        self.assertEqual([r["status"] for r in results], ["verified", "uncertain"])

    async def test_preflight_blocks_all(self):
        c = self.changes[1]
        await self.backend.create(c["calendar"], c["payload"])
        with self.assertRaisesRegex(m.CalendarConflict, "stale_calendar"):
            await self.planner.change_group(self.changes)
        self.assertNotIn("calendar.a", self.backend.calendars)

    async def test_adopt(self):
        c = self.changes[0]
        await self.backend.create(c["calendar"], {**c["payload"], "description": "legacy note"})
        event = self.backend.calendars[c["calendar"]][0]
        result = await self.planner.adopt(c["calendar"], c["child_id"], DAY, event.uid,
                                          event.fingerprint(), {"Parent holt ab"})
        self.assertIn("legacy note", result.description)
        self.assertEqual(result.uid, event.uid)

    async def test_reject_unrecognized_adoption(self):
        c = self.changes[0]
        await self.backend.create(c["calendar"], {**c["payload"], "description": "", "summary": "Unknown"})
        event = self.backend.calendars[c["calendar"]][0]
        with self.assertRaisesRegex(m.CalendarConflict, "invalid_legacy_event"):
            await self.planner.adopt(c["calendar"], c["child_id"], DAY, event.uid,
                                     event.fingerprint(), {"Parent holt ab"})
