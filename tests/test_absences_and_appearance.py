"""Range absence and role-neutral appearance tests."""
from datetime import timedelta, timezone
import unittest
from test_settings import fixture, load, m as models
from test_calendar_adapter import DAY, m
from test_calendar_group import MultiBackend, setup_local
from test_planner import p


class DateBackend(MultiBackend):
    async def events(self, calendar, start, end):
        from datetime import datetime
        def local_day(value):
            return value.date() if isinstance(value, datetime) else value
        return [e for e in self.calendars.get(calendar, [])
                if local_day(e.start) < end.date() and
                (local_day(e.end) >= start.date() if isinstance(e.end, datetime)
                 else local_day(e.end) > start.date())]

    async def create(self, calendar, payload):
        entries = self.calendars.setdefault(calendar, [])
        entries.append(self.event(str(len(entries) + 1), payload))


class AbsenceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.backend, calendar = await setup_local()
        self.planner = p.Planner(None, calendar)
        self.settings = fixture()
        self.settings["children"][0]["calendar"] = "local_pickup:c"

    def target(self, day=DAY, expected=None):
        return {"child_id": "c", "date": day.isoformat(), "expected": expected}

    async def test_range_skips_weekend(self):
        end = DAY + timedelta(days=6)
        targets = [self.target(DAY + timedelta(days=i)) for i in range(5)]
        result = await self.planner.absence_range(self.settings, DAY, end, targets, "Closed")
        self.assertEqual(len(result), 5)
        self.assertTrue(all(r["status"] == "verified" for r in result))

    async def test_absence_without_reason(self):
        result = await self.planner.absence_range(self.settings, DAY, DAY, [self.target()], "")
        self.assertEqual(result[0]["status"], "verified")
        self.assertEqual((await self.planner.calendar.read_day("local_pickup:c", "c", DAY))[1].summary, "Keine Betreuung")

    async def test_incomplete_range(self):
        with self.assertRaisesRegex(m.CalendarConflict, "incomplete"):
            await self.planner.absence_range(self.settings, DAY, DAY + timedelta(days=1), [self.target()], "Closed")
        self.assertEqual(self.backend.rows, {})

    async def test_remove_absence(self):
        await self.planner.absence_range(self.settings, DAY, DAY, [self.target()], "Closed")
        _, event = await self.planner.calendar.read_day("local_pickup:c", "c", DAY)
        result = await self.planner.absence_range(self.settings, DAY, DAY, [self.target(expected=event.fingerprint())])
        self.assertEqual(result[0]["status"], "verified")
        _, current = await self.planner.calendar.read_day("local_pickup:c", "c", DAY)
        self.assertIsNone(current)

    async def test_protect_pickup_on_remove(self):
        await self.planner.assign(self.settings, DAY, [{"child_id":"c","caregiver_id":"p","expected":None}])
        _, event = await self.planner.calendar.read_day("local_pickup:c", "c", DAY)
        with self.assertRaisesRegex(m.CalendarConflict, "not_an_absence"):
            await self.planner.absence_range(self.settings, DAY, DAY, [self.target(expected=event.fingerprint())])
        _, current = await self.planner.calendar.read_day("local_pickup:c", "c", DAY)
        self.assertEqual(current, event)


class AppearanceTests(unittest.TestCase):
    def test_optional_appearance(self):
        cfg = fixture()
        cfg["caregivers"][0].update(name="Alex", color="#123ABC", person_entity="person.alex")
        self.assertEqual(models.validate(cfg)["caregivers"][0]["name"], "Alex")

    def test_ignore_legacy_image(self):
        cfg = fixture()
        cfg["caregivers"][0]["image"] = "https://example.com/avatar.png"
        self.assertNotIn("image", models.validate(cfg)["caregivers"][0])

    def test_invalid_person_domain(self):
        cfg = fixture()
        cfg["caregivers"][0]["person_entity"] = "sensor.test"
        with self.assertRaisesRegex(models.ValidationError, "invalid_entity"):
            models.validate(cfg)

    def test_invalid_color(self):
        cfg = fixture()
        cfg["children"][0]["color"] = "red"
        with self.assertRaisesRegex(models.ValidationError, "invalid_color"):
            models.validate(cfg)
