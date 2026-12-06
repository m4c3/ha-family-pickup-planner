"""Regression: setup is valid without a regular pickup profile."""
from datetime import date, timezone
import unittest
from test_settings import fixture, m
from test_calendar_adapter import DAY, m as adapter
from test_calendar_group import MultiBackend
from test_planner import p


class OptionalProfileTests(unittest.TestCase):
    def test_child_without_profile(self):
        cfg = fixture()
        cfg["children"][0]["profiles"] = []
        normalized = m.validate(cfg)
        self.assertEqual(normalized["children"][0]["profiles"], [])
        self.assertIsNone(m.pickup_time(normalized["children"][0], date(2026, 12, 7)))

    def test_invalid_existing_profile_still_rejected(self):
        cfg = fixture()
        cfg["children"][0]["profiles"][0]["times"]["monday"] = "25:00"
        with self.assertRaises(m.ValidationError):
            m.validate(cfg)

    def test_profile_list_required(self):
        cfg = fixture()
        cfg["children"][0]["profiles"] = None
        with self.assertRaises(m.ValidationError):
            m.validate(cfg)


class OptionalProfilePlannerTests(unittest.IsolatedAsyncioTestCase):
    async def test_unconfigured_schedule_distinct_from_blank_day(self):
        cfg = fixture()
        cfg["children"][0]["profiles"] = []
        backend = MultiBackend()
        planner = p.Planner(None, adapter.PickupCalendar(backend, timezone.utc))
        row = (await planner.week(m.validate(cfg), DAY))[0]["children"][0]
        self.assertFalse(row["profile_configured"])
        self.assertIsNone(row["regular_time"])
        cfg["children"][0]["profiles"] = [m.profile("2026-01-01", dict.fromkeys(m.DAYS, None))]
        row = (await planner.week(m.validate(cfg), DAY))[0]["children"][0]
        self.assertTrue(row["profile_configured"])
        self.assertIsNone(row["regular_time"])
