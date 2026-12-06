"""Verify the display-only grouping of native calendar events."""
from datetime import date, timezone
import unittest
from test_settings import load, fixture, m

adapter = load("calendar_adapter")
projection = load("projection")


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        cfg = fixture()
        cfg["children"][0]["name"] = "Child A"
        cfg["children"].append(dict(cfg["children"][0], id="c2", name="Child B"))
        cfg["caregivers"].append({"id": "p2", "name": "Other"})
        self.settings = m.validate(cfg)
        self.a, self.b = self.settings["children"]
        self.day = date(2026, 12, 7)

    def pickup(self, child, uid, time="15:00", person="Parent", pid="p", day=None):
        data = adapter.pickup_payload(child["id"], day or self.day, person, time, timezone.utc, pid)
        return child, adapter.Event(uid, data["summary"], data["dtstart"], data["dtend"], data["description"])

    def test_group_same_time_and_person(self):
        source = [self.pickup(self.a, "a"), self.pickup(self.b, "b")]
        result = projection.project_events(self.settings, source)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].summary, "Parent holt Child A & Child B ab")
        self.assertEqual(result[0].uid, projection.project_events(self.settings, list(reversed(source)))[0].uid)
        self.assertEqual(source[0][1].summary, "Parent holt ab")

    def test_separate_times(self):
        result = projection.project_events(self.settings, [self.pickup(self.a, "a"), self.pickup(self.b, "b", "16:30")])
        self.assertEqual([e.summary for e in result], ["Parent holt Child A ab", "Parent holt Child B ab"])
        self.assertEqual([e.uid for e in result], ["a", "b"])

    def test_separate_people(self):
        result = projection.project_events(self.settings, [self.pickup(self.a, "a"), self.pickup(self.b, "b", person="Other", pid="p2")])
        self.assertEqual(len(result), 2)

    def test_separate_dates(self):
        result = projection.project_events(self.settings, [self.pickup(self.a, "a"), self.pickup(self.b, "b", day=date(2026,12,8))])
        self.assertEqual(len(result), 2)

    def test_absence_and_pickup(self):
        p = adapter.absence_payload(self.b["id"], self.day, "Urlaub")
        absence = adapter.Event("b", p["summary"], p["dtstart"], p["dtend"], p["description"])
        result = projection.project_events(self.settings, [self.pickup(self.a, "a"), (self.b, absence)])
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].summary, "Child B · Betreuung entfällt – Urlaub")

    def test_renamed_person(self):
        self.settings["caregivers"][0]["name"] = "New name"
        result = projection.project_events(self.settings, [self.pickup(self.a, "a"), self.pickup(self.b, "b")])
        self.assertEqual(result[0].summary, "New name holt Child A & Child B ab")

    def test_unknown_person_not_grouped(self):
        result = projection.project_events(self.settings, [self.pickup(self.a, "a", pid="missing"), self.pickup(self.b, "b", pid="missing")])
        self.assertEqual(len(result), 2)
