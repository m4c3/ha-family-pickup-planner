from datetime import date
import unittest
from test_settings import m, fixture

class RoadmapTests(unittest.TestCase):
    def test_rename_alias(self):
        settings = fixture()
        settings["caregivers"][0].update(name="Renamed", aliases=["Parent"])
        data = m.validate(settings)
        self.assertEqual(m.caregiver_for_summary(data, "Parent holt ab"), "p")
        self.assertEqual(m.caregiver_for_summary(data, "Renamed holt ab"), "p")

    def test_ambiguous_alias(self):
        settings = fixture()
        settings["caregivers"].append({"id":"p2","name":"Other","aliases":["Parent"]})
        with self.assertRaises(m.ValidationError):
            m.validate(settings)

    def test_override_roundtrip(self):
        settings = fixture()
        settings["travel_overrides"] = {"2027-01-04":{"p":35}}
        self.assertEqual(m.validate(settings)["travel_overrides"], settings["travel_overrides"])

    def test_invalid_override(self):
        settings = fixture()
        settings["travel_overrides"] = {"2027-01-04":{"p":-1}}
        with self.assertRaises(m.ValidationError):
            m.validate(settings)
