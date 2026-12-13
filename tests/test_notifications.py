"""Notification configuration and content tests."""
import unittest
from datetime import date, datetime, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo
from test_settings import fixture, load, m

n = load("notification_logic")


class NotificationTests(unittest.TestCase):
    def setUp(self):
        self.settings = fixture()
        self.settings["caregivers"][0].update(notify_service="notify.mobile_app_phone", notify_time="07:00")
        self.settings.update(open_notify_service="notify.mobile_app_other", open_notify_time="07:00")
        self.settings = m.validate(self.settings)
        self.now = datetime(2026, 12, 7, 7, 0)
        self.day = {"holidays": [], "children": [{"child_id":"c","status":"pickup","caregiver_id":"p","actual_time":"15:00"}]}

    def test_notification_time_validation(self):
        for value in ("00:00", "07:15", "10:36", "23:59"):
            self.assertEqual(m.notification_time(value), value)
        for value in ("", "7:15", "24:00", "07:60", "07:15:00", "07:15+01:00", "07:15Z", None, 715):
            with self.assertRaises(m.ValidationError):
                m.notification_time(value)

    def test_local_notification_times_winter_and_summer(self):
        self.settings["caregivers"][0]["notify_time"] = "07:15"
        self.settings["open_notify_time"] = "07:15"
        berlin = ZoneInfo("Europe/Berlin")
        for month, utc_hour in ((1, 6), (7, 5)):
            with self.subTest(month=month):
                local = datetime(2026, month, 5, utc_hour, 15, tzinfo=timezone.utc).astimezone(berlin)
                self.assertEqual(local.strftime("%H:%M"), "07:15")
                saved = m.validate(self.settings)
                self.assertEqual(saved["caregivers"][0]["notify_time"], "07:15")
                self.assertEqual(saved["open_notify_time"], "07:15")
                self.assertEqual(len(n.messages(saved, self.day, local)), 1)
                self.assertEqual(n.messages(saved, self.day, local.replace(hour=8)), [])
                open_day = {"holidays": [], "children": [{"child_id":"c","status":"open","regular_time":"15:00"}]}
                self.assertEqual([x[0] for x in n.messages(saved, open_day, local)], ["__open__"])

    def test_assigned_person(self):
        result = n.messages(self.settings, self.day, self.now, "de")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1], "notify.mobile_app_phone")
        self.assertIn("15:00 · Child", result[0][3])

    def test_open_warning(self):
        self.day["children"][0].update(status="open", regular_time="15:00")
        result = n.messages(self.settings, self.day, self.now)
        self.assertEqual([x[0] for x in result], ["__open__"])

    def test_absence_and_holiday(self):
        self.day["children"][0]["status"] = "absence"
        self.assertEqual(n.messages(self.settings, self.day, self.now), [])
        self.day["children"][0]["status"] = "pickup"
        self.day["holidays"] = ["Holiday"]
        self.assertEqual(n.messages(self.settings, self.day, self.now), [])

    def test_not_due(self):
        self.assertEqual(n.messages(self.settings, self.day, self.now.replace(minute=1)), [])

    def test_disabled_default(self):
        self.assertEqual(n.messages(m.validate(fixture()), self.day, self.now), [])

    def test_invalid_service(self):
        for service in ("light.turn_on", "notify.notify", "notify.send_message"):
            with self.assertRaises(m.ValidationError):
                m.notification_service(service)


    def test_manual_departure_without_calendar(self):
        person = self.settings["caregivers"][0]
        self.settings["travel_overrides"] = {"2026-12-07": {"p": 25}}
        self.assertEqual(n.departure_minutes(self.settings, person, self.now.replace(hour=15), None, {}), 25)

    def test_unknown_calendar_no_departure(self):
        self.assertIsNone(n.departure_minutes(self.settings, self.settings["caregivers"][0], self.now.replace(hour=15), None, {}))

    def test_change_detection(self):
        self.assertEqual(n.changed_assignments({"c":"15:00"}, {"c":"16:00","d":"15:00"}), {"c","d"})
        self.assertEqual(n.changed_assignments({"c":"15:00"}, {"c":"15:00"}), set())

    def test_grouped_change_added(self):
        names = {"a": "Bingo", "b": "Bluey"}
        key, title, body = n.change_message("p", {}, {"a":"15:00","b":"15:00"}, names, self.now, "de")
        self.assertEqual(title, "Abholplanung geändert")
        self.assertEqual(body, "Du holst heute Bingo & Bluey um 15:00 Uhr ab.")
        self.assertEqual(key, n.change_message("p", {}, {"b":"15:00","a":"15:00"}, names, self.now, "de")[0])
        self.assertNotEqual(key, n.change_message("other", {}, {"a":"15:00","b":"15:00"}, names, self.now, "de")[0])

    def test_grouped_change_removed(self):
        message = n.change_message("p", {"a":"15:00","b":"15:00"}, {}, {"a":"Bingo","b":"Bluey"}, self.now, "de")
        self.assertEqual(message[2], "Die Abholung von Bingo & Bluey um 15:00 Uhr entfällt für dich.")

    def test_mixed_changes_single_message(self):
        message = n.change_message("p", {"a":"15:00","b":"15:00"}, {"a":"16:30","c":"14:00"}, {"a":"Bingo","b":"Bluey","c":"Child"}, self.now, "de")
        self.assertEqual(len(message[2].splitlines()), 3)
        self.assertIn("von 15:00 auf 16:30", message[2])
        self.assertIn("entfällt", message[2])
        self.assertIn("14:00", message[2])

    def test_different_times_one_message(self):
        message = n.change_message("p", {}, {"a":"15:00","b":"16:30"}, {"a":"Bingo","b":"Bluey"}, self.now)
        self.assertEqual(len(message[2].splitlines()), 2)
        self.assertIn("15:00", message[2])
        self.assertIn("16:30", message[2])

    def test_unchanged_and_past_ignored(self):
        self.assertIsNone(n.change_message("p", {"a":"15:00"}, {"a":"15:00"}, {}, self.now))
        self.assertIsNone(n.change_message("p", {"a":"06:00"}, {}, {}, self.now))

    def test_legacy_attempts_respected(self):
        names = {"a":"Bingo","b":"Bluey"}
        msg = n.change_message("p", {}, {"a":"15:00","b":"15:00"}, names, self.now, "de", {"change:p:a:None:15:00"})
        self.assertNotIn("Bingo", msg[2])
        self.assertIn("Bluey", msg[2])
        self.assertIsNone(n.change_message("p", {}, {"a":"15:00"}, names, self.now, "de", {"change:p:a:None:15:00"}))

    def test_future_assignments(self):
        self.assertEqual(n.assignments(self.settings, self.day, self.now), {"p":{"c":"15:00"}})
        self.assertEqual(n.assignments(self.settings, self.day, self.now.replace(hour=16)), {})

    def test_dashboard_path(self):
        self.settings["notify_dashboard"] = "/lovelace/family"
        self.assertEqual(m.validate(self.settings)["notify_dashboard"], "/lovelace/family")
        self.settings["notify_dashboard"] = "https://example.com"
        with self.assertRaises(m.ValidationError):
            m.validate(self.settings)


    def departure_event(self, title="Work", start=9, end=14, location="Office", busy=None):
        return SimpleNamespace(summary=title, start=self.now.replace(hour=start, tzinfo=timezone.utc),
                               end=self.now.replace(hour=end, tzinfo=timezone.utc), location=location, busy=busy)

    def estimate(self, events, values=None):
        self.settings["routes"] = [{"name": "Office", "sensor": "sensor.route"}]
        return n.departure_minutes(self.settings, self.settings["caregivers"][0],
                                   self.now.replace(hour=15, tzinfo=timezone.utc), events, values or {})

    def test_departure_uses_latest_relevant_appointment(self):
        old = self.departure_event(end=12, location="Unknown")
        latest = self.departure_event(start=13, end=14)
        self.assertEqual(self.estimate([latest, old], {"sensor.route": 20}), 25)
        self.assertEqual(self.estimate([old, latest], {"sensor.route": 20}), 25)

    def test_departure_ignores_free_and_transparent_appointments(self):
        self.assertEqual(self.estimate([self.departure_event("Vacation", end=16),
                                        self.departure_event("Appointment", end=16, busy=False)]), 10)

    def test_departure_rejects_overlapping_appointment(self):
        self.assertIsNone(self.estimate([self.departure_event(end=16)], {"sensor.route": 20}))

    def test_departure_rejects_naive_appointment(self):
        event = self.departure_event()
        event.start = event.start.replace(tzinfo=None)
        self.assertIsNone(self.estimate([event]))

    def test_departure_rejects_ambiguous_latest_locations(self):
        self.assertIsNone(self.estimate([self.departure_event(), self.departure_event(location="Other")],
                                        {"sensor.route": 20}))

    def test_departure_all_day_availability(self):
        for title, busy, expected in (("Work", None, None), ("Appointment", True, None),
                                      ("Vacation", True, 10), ("Appointment", False, 10),
                                      ("Appointment", None, 10)):
            with self.subTest(title=title, busy=busy):
                event = SimpleNamespace(summary=title, start=date(2026, 12, 7),
                                        end=date(2026, 12, 8), busy=busy, location="")
                self.assertEqual(self.estimate([event]), expected)

    def test_departure_empty_calendar_uses_home_duration(self):
        self.assertEqual(self.estimate([]), 10)

    def test_departure_unknown_route_or_sensor(self):
        self.assertIsNone(self.estimate([self.departure_event(location="Unknown")]))
        self.assertIsNone(self.estimate([self.departure_event()], {"sensor.route": "unavailable"}))

    def test_uncertain_pickup_is_reported_as_open(self):
        for status in ("unavailable", "unrecognized"):
            with self.subTest(status=status):
                self.day["children"][0].update(status=status, actual_time=None, regular_time=None)
                result = n.messages(self.settings, self.day, self.now)
                self.assertEqual([x[0] for x in result], ["__open__"])
                self.assertIn("? · Child", result[0][3])


class CalendarSnapshotTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_refresh_never_reuses_old_availability(self):
        cache = n.CalendarSnapshots()
        now = datetime(2026, 12, 7, 7, 0, tzinfo=timezone.utc)
        calls = []
        async def reader(calendar):
            calls.append(calendar)
            if len(calls) == 1:
                return []
            if len(calls) == 2:
                raise OSError("calendar unavailable")
            return ["recovered"]
        calendar = "calendar.personal"
        cache.reset_if_changed(now.date(), 1)
        self.assertEqual(await cache.get(calendar, now, reader), ([], True))
        self.assertEqual(await cache.get(calendar, now.replace(minute=1), reader), ([], False))
        self.assertEqual(await cache.get(calendar, now.replace(minute=2), reader), (None, True))
        self.assertEqual(await cache.get(calendar, now.replace(minute=3), reader), (None, False))
        self.assertEqual(await cache.get(calendar, now.replace(minute=4), reader), (["recovered"], True))
        self.assertEqual(len(calls), 3)

    async def test_revision_and_date_invalidate_cache(self):
        cache = n.CalendarSnapshots()
        now = datetime(2026, 12, 7, 7, 0, tzinfo=timezone.utc)
        calls = []
        async def reader(calendar):
            calls.append(calendar)
            return []
        cache.reset_if_changed(now.date(), 1)
        await cache.get("calendar.personal", now, reader)
        cache.reset_if_changed(now.date(), 1)
        self.assertEqual(await cache.get("calendar.personal", now, reader), ([], False))
        cache.reset_if_changed(now.date(), 2)
        self.assertEqual(await cache.get("calendar.personal", now, reader), ([], True))
        tomorrow = now.replace(day=8)
        cache.reset_if_changed(tomorrow.date(), 2)
        self.assertEqual(await cache.get("calendar.personal", tomorrow, reader), ([], True))
        self.assertEqual(await cache.get(None, tomorrow, reader), (None, False))
        self.assertEqual(len(calls), 3)
