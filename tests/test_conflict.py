"""Availability and travel tests."""
from datetime import datetime, timezone, timedelta
import unittest
from test_settings import fixture, load
from test_calendar_adapter import DAY, m

c = load("conflict")


class ConflictTests(unittest.TestCase):
    def setUp(self):
        self.settings = fixture()
        self.settings["routes"] = [{"name": "Office", "sensor": "sensor.route", "offset": 5}]
        self.settings["travel_offset"] = 5
        self.person = self.settings["caregivers"][0]

    def event(self, title="Work", start=7, end=14, location="Office", busy=None):
        return m.Event("x", title, datetime.combine(DAY, datetime.min.time(), timezone.utc) + timedelta(hours=start),
                       datetime.combine(DAY, datetime.min.time(), timezone.utc) + timedelta(hours=end),
                       location=location, busy=busy)

    def check(self, events, values=None, override=None):
        return c.check(self.settings, self.person, DAY, "15:00", timezone.utc, events, values or {}, override)

    def test_debug_travel_calculation(self):
        with self.assertLogs(c.__name__, level="DEBUG") as logs:
            result = self.check([self.event()], {"sensor.route": 95})
        self.assertEqual(result["status"], "conflict")
        output = "\n".join(logs.output)
        self.assertIn("reading_min=95.0 offset_min=5 total_min=100.0", output)
        self.assertIn("slack_min=-40.0", output)
        self.assertIn("Availability result=conflict", output)

    def test_appointment_manual_override_without_location(self):
        self.assertEqual(self.check([self.event("Appointment", 14, 14.5, "")], override=45)["status"], "conflict")

    def test_travel_conflict(self):
        result = self.check([self.event()], {"sensor.route": 95})
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(result["warnings"][0]["minutes"], 100)

    def test_global_offset_for_all_routes(self):
        self.settings["routes"].append({"name": "Other", "sensor": "sensor.other", "offset": 99})
        self.settings["travel_offset"] = 8
        self.assertEqual(c.travel_minutes(self.settings, "Office", {"sensor.route": 20}), 28)
        self.assertEqual(c.travel_minutes(self.settings, "Other", {"sensor.other": 20}), 28)
        self.assertEqual(c.travel_minutes(self.settings, "Homeoffice", {}), 10)
        self.assertEqual(c.travel_minutes(self.settings, "Office", {}, 25), 25)
        self.settings["travel_offset"] = 0
        self.assertEqual(c.travel_minutes(self.settings, "Office", {"sensor.route": 20}), 20)

    def test_home_clear(self):
        self.assertEqual(self.check([self.event(location="Homeoffice")])["status"], "clear")

    def test_work_overlap(self):
        self.assertEqual(self.check([self.event(end=16)])["warnings"][0]["code"], "work_overlap")

    def test_missing_sensor(self):
        self.assertEqual(self.check([self.event()])["status"], "unknown")

    def test_unknown_location(self):
        self.assertEqual(self.check([self.event(location="Elsewhere")])["status"], "unknown")

    def test_override(self):
        self.assertEqual(self.check([self.event(location="Elsewhere")], override=20)["status"], "clear")

    def test_appointment(self):
        result = self.check([self.event(location="Homeoffice"), self.event("Appointment", 14, 16)])
        self.assertEqual(result["status"], "conflict")
        self.assertNotIn("Appointment", str(result))

    def test_transparent(self):
        self.assertEqual(self.check([self.event(location="Homeoffice"), self.event("Appointment", 14, 16, busy=False)])["status"], "clear")

    def test_missing_calendar_data(self):
        self.assertEqual(self.check(None)["status"], "unknown")

    def test_empty_calendar(self):
        self.assertEqual(self.check([])["status"], "clear")

    def test_non_overlapping_appointment_without_work(self):
        self.assertEqual(self.check([self.event("Appointment", 9, 10, "Homeoffice")])["status"], "clear")

    def test_overlapping_appointment_without_work(self):
        self.assertEqual(self.check([self.event("Appointment", 14, 16)])["status"], "conflict")

    def test_no_calendar_configured(self):
        self.person["calendar"] = None
        self.assertEqual(self.check([])["status"], "not_configured")

    def test_invalid_sensor(self):
        for value in ("unavailable", "nan", -1, "inf"):
            self.assertEqual(self.check([self.event()], {"sensor.route": value})["status"], "unknown")


    def test_boolean_sensor_is_not_a_duration(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assertIsNone(c.travel_minutes(self.settings, "Office", {"sensor.route": value}))
                self.assertEqual(self.check([self.event()], {"sensor.route": value})["status"], "unknown")

    def test_travel_arrival_boundary(self):
        for duration, status in ((54.9, "clear"), (55, "clear"), (55.1, "conflict")):
            with self.subTest(duration=duration):
                self.assertEqual(self.check([self.event()], {"sensor.route": duration})["status"], status)

    def test_simultaneous_appointments_with_different_locations(self):
        events = [self.event(location="Office"), self.event(location="Homeoffice")]
        for ordered in (events, list(reversed(events))):
            self.assertEqual(self.check(ordered, {"sensor.route": 10})["status"], "unknown")
            self.assertEqual(self.check(ordered, override=20)["status"], "clear")

    def test_naive_event_does_not_confirm_availability(self):
        event = m.Event("x", "Appointment", datetime(2026, 12, 7, 9), datetime(2026, 12, 7, 10))
        result = self.check([event])
        self.assertEqual(result["status"], "unknown")
        self.assertIn({"code": "invalid_event_timezone"}, result["warnings"])

    def test_pickup_overlap_boundaries(self):
        for start, end, expected in ((14, 15, "clear"), (15, 16, "conflict"),
                                     (15 + 5/60, 16, "clear")):
            with self.subTest(start=start, end=end):
                result = self.check([self.event("Appointment", start, end, "Homeoffice")], override=0)
                self.assertEqual(result["status"], expected)
