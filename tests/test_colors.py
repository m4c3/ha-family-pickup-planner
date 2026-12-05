import unittest
from test_settings import m

class ColorTests(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(m.color_hex(m.color_rgb("#EA580C")), "#EA580C")
    def test_optional(self):
        self.assertIsNone(m.color_hex(None))
        self.assertIsNone(m.color_rgb(None))
    def test_invalid(self):
        for value in ([256, 0, 0], [1, 2], [True, 0, 0]):
            with self.assertRaises(m.ValidationError):
                m.color_hex(value)
