"""Weekly calendar reads are batched without weakening write verification."""
from datetime import timedelta, timezone
import unittest
from test_settings import fixture
from test_calendar_adapter import DAY, m
from test_calendar_group import MultiBackend
from test_planner import p


class CountingBackend(MultiBackend):
    def __init__(self):
        super().__init__()
        self.reads = []

    async def events(self, calendar, start, end):
        self.reads.append((calendar, start, end))
        return await super().events(calendar, start, end)


class WeekBatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_week_read_per_child_and_correct_day(self):
        backend = CountingBackend()
        settings = fixture()
        settings["children"].append({**settings["children"][0], "id": "second", "name": "Second", "calendar": "calendar.second"})
        settings["holiday_calendar"] = "calendar.holiday"
        await backend.create("calendar.pickup", m.pickup_payload("c", DAY + timedelta(days=2), "Parent", "15:00", timezone.utc))
        planner = p.Planner(None, m.PickupCalendar(backend, timezone.utc))
        days = await planner.week(settings, DAY)
        self.assertEqual(len(backend.reads), 3)
        self.assertEqual([d["children"][0]["status"] for d in days], ["open", "open", "pickup", "open", "open"])

    async def test_all_day_exclusive_end(self):
        backend = CountingBackend()
        settings = fixture()
        await backend.create("calendar.pickup", m.absence_payload("c", DAY, "Holiday"))
        planner = p.Planner(None, m.PickupCalendar(backend, timezone.utc))
        days = await planner.week(settings, DAY)
        self.assertEqual([d["children"][0]["status"] for d in days], ["absence", "open", "open", "open", "open"])
