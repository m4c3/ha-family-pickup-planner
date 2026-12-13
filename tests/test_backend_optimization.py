"""Day reads and immutable cached local events."""
import unittest
from datetime import timedelta, timezone
from test_settings import fixture, m as models
from test_calendar_adapter import DAY, m as adapter
from test_calendar_group import setup_local, MultiBackend
from test_planner import p


class BackendOptimizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_day_matches_week_with_cached_holidays(self):
        external = MultiBackend()
        backend, calendar = await setup_local(external)
        settings = models.validate(fixture())
        settings["holiday_calendar"] = "calendar.holiday"
        planner = p.Planner(None, calendar)
        await planner.assign(settings, DAY, [{"child_id":"c","caregiver_id":"p","expected":None}])
        week = await planner.week(settings, DAY)
        external.reads.clear()
        day = await planner.day(settings, DAY, {})
        self.assertEqual(day, week[0])
        self.assertEqual(external.reads, [])
        self.assertEqual(await planner.day(settings, DAY), week[0])
        self.assertEqual(external.reads, ["calendar.holiday"])

    async def test_cached_events_and_failed_save(self):
        backend, calendar = await setup_local()
        settings = models.validate(fixture())
        planner = p.Planner(None, calendar)
        await planner.assign(settings, DAY, [{"child_id":"c","caregiver_id":"p","expected":None}])
        _, event = await calendar.read_day("local_pickup:c", "c", DAY)
        _, again = await calendar.read_day("local_pickup:c", "c", DAY)
        self.assertIs(event, again)
        backend.store.fail = True
        with self.assertRaises(OSError):
            await planner.assign(settings, DAY, [{"child_id":"c","caregiver_id":"p","expected":event.fingerprint(),"time":"16:00"}])
        _, unchanged = await calendar.read_day("local_pickup:c", "c", DAY)
        self.assertIs(event, unchanged)
        backend.store.fail = False
        await planner.assign(settings, DAY, [{"child_id":"c","caregiver_id":"p","expected":event.fingerprint(),"time":"16:00"}])
        _, updated = await calendar.read_day("local_pickup:c", "c", DAY)
        self.assertEqual(updated.start.hour, 16)

    async def test_cached_holiday_is_preserved(self):
        backend, calendar = await setup_local()
        planner = p.Planner(None, calendar)
        day = await planner.day(models.validate(fixture()), DAY, {DAY:["Holiday"]})
        self.assertEqual(day["holidays"], ["Holiday"])
