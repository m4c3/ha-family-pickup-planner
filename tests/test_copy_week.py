"""Copy previous week using target booking profiles."""
from datetime import timedelta, timezone
import unittest
from test_settings import fixture, m as models
from test_calendar_adapter import DAY, m
from test_calendar_group import setup_local
from test_planner import p


class CopyTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.backend, calendar = await setup_local()
        self.planner = p.Planner(None, calendar)
        self.settings = fixture()
        self.settings["children"][0]["calendar"] = "local_pickup:c"
        self.previous = DAY - timedelta(days=7)
        self.settings["children"][0]["profiles"].append(
            models.profile(DAY.isoformat(), dict.fromkeys(models.DAYS, "16:00")))

    async def tokens(self):
        return [{"date": d["date"], "child_id": r["child_id"], "expected": r["fingerprint"]}
                for d in await self.planner.week(self.settings, DAY) for r in d["children"]]

    async def test_copy_uses_new_time(self):
        await self.planner.assign(self.settings, self.previous,
            [{"child_id":"c","caregiver_id":"p","expected":None,"time":"14:00"}])
        result = await self.planner.copy_week(self.settings, DAY, await self.tokens())
        self.assertTrue(all(r["status"] == "verified" for r in result["results"]))
        row = (await self.planner.week(self.settings, DAY))[0]["children"][0]
        self.assertEqual(row["actual_time"], "16:00")
        self.assertFalse(row["differs_from_profile"])

    async def test_target_absence_preserved(self):
        await self.planner.absence_range(self.settings, DAY, DAY,
            [{"child_id":"c","date":DAY.isoformat(),"expected":None}], "Closed")
        await self.planner.copy_week(self.settings, DAY, await self.tokens())
        row = (await self.planner.week(self.settings, DAY))[0]["children"][0]
        self.assertEqual(row["status"], "absence")

    async def test_stale_target(self):
        tokens = await self.tokens()
        await self.planner.assign(self.settings, DAY,
            [{"child_id":"c","caregiver_id":"p","expected":None}])
        with self.assertRaisesRegex(m.CalendarConflict, "stale_calendar"):
            await self.planner.copy_week(self.settings, DAY, tokens)

    async def test_profile_difference_visible(self):
        await self.planner.assign(self.settings, DAY,
            [{"child_id":"c","caregiver_id":"p","expected":None,"time":"14:00"}])
        row = (await self.planner.week(self.settings, DAY))[0]["children"][0]
        self.assertTrue(row["differs_from_profile"])
