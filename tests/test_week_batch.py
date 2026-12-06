"""No external reads for local pickups."""
from datetime import timedelta, timezone
import unittest
from test_settings import fixture, m as models
from test_calendar_adapter import DAY
from test_calendar_group import setup_local, MultiBackend
from test_planner import p


class WeekBatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_holiday_calendar_read(self):
        external = MultiBackend()
        backend, calendar = await setup_local(external)
        settings = models.validate(fixture())
        settings["holiday_calendar"] = "calendar.holiday"
        planner = p.Planner(None, calendar)
        await planner.assign(settings, DAY + timedelta(days=2), [{"child_id":"c","caregiver_id":"p","expected":None}])
        external.reads.clear()
        days = await planner.week(settings, DAY)
        self.assertEqual(external.reads, ["calendar.holiday"])
        self.assertEqual([d["children"][0]["status"] for d in days], ["open","open","pickup","open","open"])

    async def test_all_day_exclusive_end(self):
        backend, calendar = await setup_local()
        settings = models.validate(fixture())
        planner = p.Planner(None, calendar)
        await planner.absence_range(settings, DAY, DAY, [{"child_id":"c","date":DAY.isoformat(),"expected":None}], "Closed")
        days = await planner.week(settings, DAY)
        self.assertEqual([d["children"][0]["status"] for d in days], ["absence","open","open","open","open"])
