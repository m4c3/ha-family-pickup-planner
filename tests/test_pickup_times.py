import unittest
from test_settings import m

class PickupTimeTests(unittest.TestCase):
    def test_native_time_formats(self):
        for value in ("7:30", "07:30", "7:30:00", "07:30:00"):
            with self.subTest(value=value):
                p = m.profile("2026-12-06", {d: value if d == "monday" else None for d in m.DAYS})
                self.assertEqual(p["times"]["monday"], "07:30")
                self.assertIsNone(p["times"]["tuesday"])

    def test_invalid_times(self):
        for value in ("24:00", "7:60", "7:30:01", "07:30:15", "7:3", 730):
            with self.subTest(value=value), self.assertRaises(m.ValidationError):
                m.profile("2026-12-06", dict.fromkeys(m.DAYS, value))
