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
