"""Check both local branding assets are transparent PNGs with required sizes."""
from pathlib import Path
import struct
import unittest

BRAND = Path(__file__).parents[1] / "custom_components" / "family_pickup_planner" / "brand"


class BrandingTests(unittest.TestCase):
    def test_icon_dimensions_and_transparency(self):
        for name, size in (("icon.png", 256), ("icon@2x.png", 512)):
            with self.subTest(name=name):
                data = (BRAND / name).read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(data[12:16], b"IHDR")
                self.assertEqual(struct.unpack(">II", data[16:24]), (size, size))
                self.assertTrue(data[25] in (4, 6) or b"tRNS" in data)
