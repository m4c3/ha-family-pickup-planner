"""Bounded range preflight with the same fingerprints as the weekly planner."""
import unittest
from datetime import timedelta
from test_settings import fixture, m as models
from test_calendar_adapter import DAY, m as adapter
from test_calendar_group import setup_local, MultiBackend
from test_planner import p


class AbsenceTargetsTests(unittest.IsolatedAsyncioTestCase):
    async def test_range_skips_weekend_and_holiday_and_preserves_fingerprint(self):
        external = MultiBackend()
        backend, calendar = await setup_local(external)
        settings = models.validate(fixture())
        settings["holiday_calendar"] = "calendar.holiday"
        external.calendars["calendar.holiday"] = [adapter.Event("h", "Holiday", DAY + timedelta(days=1), DAY + timedelta(days=2))]
        planner = p.Planner(None, calendar)
        await planner.assign(settings, DAY, [{"child_id":"c","caregiver_id":"p","expected":None}])
        week = await planner.week(settings, DAY)
        external.reads.clear()
        targets = await planner.absence_targets(settings, DAY, DAY + timedelta(days=6), ["c"])
        self.assertEqual(len(targets), 4)
        self.assertEqual(targets[0]["expected"], week[0]["children"][0]["fingerprint"])
        self.assertEqual(external.reads, ["calendar.holiday"])
        self.assertNotIn((DAY + timedelta(days=1)).isoformat(), [t["date"] for t in targets])

    async def test_invalid_range_and_unknown_child(self):
        backend, calendar = await setup_local()
        planner = p.Planner(None, calendar)
        settings = models.validate(fixture())
        for end, children in [(DAY + timedelta(days=366), ["c"]), (DAY, ["unknown"]), (DAY, ["c","c"])]:
            with self.assertRaises(ValueError):
                await planner.absence_targets(settings, DAY, end, children)

    async def test_preflight_does_not_weaken_stale_write_protection(self):
        backend, calendar = await setup_local()
        planner = p.Planner(None, calendar)
        settings = models.validate(fixture())
        targets = await planner.absence_targets(settings, DAY, DAY, ["c"])
        await planner.assign(settings, DAY, [{"child_id":"c","caregiver_id":"p","expected":None}])
        with self.assertRaisesRegex(ValueError, "stale_calendar"):
            await planner.absence_range(settings, DAY, DAY, targets, "Closed")
