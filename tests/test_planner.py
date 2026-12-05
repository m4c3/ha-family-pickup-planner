"""Planner boundary tests with simulated calendars."""
from datetime import timezone
import unittest
from test_settings import fixture, load
from test_calendar_group import MultiBackend
from test_calendar_adapter import DAY, m

p = load("planner")


class PlannerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.backend = MultiBackend()
        self.settings = fixture()
        self.planner = p.Planner(None, m.PickupCalendar(self.backend, timezone.utc))
        self.assignment = {"child_id": "c", "caregiver_id": "p", "expected": None}

    async def test_week_and_assignment(self):
        days = await self.planner.week(self.settings, DAY)
        self.assertEqual(len(days), 5)
        self.assertEqual(days[0]["children"][0]["status"], "open")
        result = await self.planner.assign(self.settings, DAY, [self.assignment])
        self.assertEqual(result[0]["status"], "verified")
        days = await self.planner.week(self.settings, DAY)
        self.assertEqual(days[0]["children"][0]["event"]["summary"], "Parent holt ab")

    async def test_unknown_child(self):
        with self.assertRaisesRegex(m.CalendarConflict, "unknown_id"):
            await self.planner.assign(self.settings, DAY, [{**self.assignment, "child_id": "other"}])

    async def test_unknown_caregiver(self):
        with self.assertRaisesRegex(m.CalendarConflict, "unknown_id"):
            await self.planner.assign(self.settings, DAY, [{**self.assignment, "caregiver_id": "other"}])

    async def test_absence_protected(self):
        event = m.absence_payload("c", DAY, "Holiday")
        await self.backend.create("calendar.pickup", event)
        current = self.backend.calendars["calendar.pickup"][0]
        with self.assertRaisesRegex(m.CalendarConflict, "absence_requires"):
            await self.planner.assign(self.settings, DAY, [{**self.assignment, "expected": current.fingerprint()}])

    async def test_holiday_protected(self):
        self.settings["holiday_calendar"] = "calendar.holiday"
        await self.backend.create("calendar.holiday", m.absence_payload("x", DAY, "Holiday"))
        with self.assertRaisesRegex(m.CalendarConflict, "holiday"):
            await self.planner.assign(self.settings, DAY, [self.assignment])

    def test_weekend_rejected(self):
        with self.assertRaisesRegex(m.CalendarConflict, "invalid_weekday"):
            p.parse_day("2026-12-12")
