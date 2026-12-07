"""Notification configuration and content tests."""
import unittest
from datetime import datetime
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


    def test_departure_window(self):
        target = self.now.replace(hour=15)
        self.assertTrue(n.departure_due(self.now.replace(hour=14, minute=50), target, 10))
        self.assertFalse(n.departure_due(self.now.replace(hour=14, minute=49), target, 10))
        self.assertFalse(n.departure_due(self.now.replace(hour=14, minute=50), target, None))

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
        names = {"a": "Bluey", "b": "Bingo"}
        key, title, body = n.change_message("p", {}, {"a":"15:00","b":"15:00"}, names, self.now, "de")
        self.assertEqual(title, "Abholplanung geändert")
        self.assertEqual(body, "Du holst heute Bluey & Bingo um 15:00 Uhr ab.")
        self.assertEqual(key, n.change_message("p", {}, {"b":"15:00","a":"15:00"}, names, self.now, "de")[0])
        self.assertNotEqual(key, n.change_message("other", {}, {"a":"15:00","b":"15:00"}, names, self.now, "de")[0])

    def test_grouped_change_removed(self):
        message = n.change_message("p", {"a":"15:00","b":"15:00"}, {}, {"a":"Bluey","b":"Bingo"}, self.now, "de")
        self.assertEqual(message[2], "Die Abholung von Bluey & Bingo um 15:00 Uhr entfällt für dich.")

    def test_mixed_changes_single_message(self):
        message = n.change_message("p", {"a":"15:00","b":"15:00"}, {"a":"16:30","c":"14:00"}, {"a":"Bluey","b":"Bingo","c":"Child"}, self.now, "de")
        self.assertEqual(len(message[2].splitlines()), 3)
        self.assertIn("von 15:00 auf 16:30", message[2])
        self.assertIn("entfällt", message[2])
        self.assertIn("14:00", message[2])

    def test_different_times_one_message(self):
        message = n.change_message("p", {}, {"a":"15:00","b":"16:30"}, {"a":"Bluey","b":"Bingo"}, self.now)
        self.assertEqual(len(message[2].splitlines()), 2)
        self.assertIn("15:00", message[2])
        self.assertIn("16:30", message[2])

    def test_unchanged_and_past_ignored(self):
        self.assertIsNone(n.change_message("p", {"a":"15:00"}, {"a":"15:00"}, {}, self.now))
        self.assertIsNone(n.change_message("p", {"a":"06:00"}, {}, {}, self.now))

    def test_legacy_attempts_respected(self):
        names = {"a":"Bluey","b":"Bingo"}
        msg = n.change_message("p", {}, {"a":"15:00","b":"15:00"}, names, self.now, "de", {"change:p:a:None:15:00"})
        self.assertNotIn("Bluey", msg[2])
        self.assertIn("Bingo", msg[2])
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
