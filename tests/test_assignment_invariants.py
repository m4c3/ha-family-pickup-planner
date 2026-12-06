"""Shared pickup invariants and adoption through planner boundary."""
import unittest
from datetime import timezone
from copy import deepcopy
from test_settings import fixture
from test_calendar_adapter import DAY, m
from test_calendar_group import MultiBackend, setup_local
from test_planner import p


class AssignmentTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.backend, calendar = await setup_local()
        self.planner = p.Planner(None, calendar)
        self.settings = fixture()
        self.settings["children"][0]["calendar"] = "local_pickup:c"
        child = deepcopy(self.settings["children"][0])
        child.update(id="other", name="Other child", calendar="local_pickup:other")
        self.settings["children"].append(child)
        self.settings["caregivers"].append({"id": "q", "name": "Alex"})

    def assignment(self, child, person, time="15:00"):
        return dict(child_id=child, caregiver_id=person, expected=None, time=time)

    async def test_same_time_different_people_rejected(self):
        with self.assertRaisesRegex(m.CalendarConflict, "incompatible_assignments"):
            await self.planner.assign(self.settings, DAY, [self.assignment("c", "p"), self.assignment("other", "q")])
        self.assertFalse(self.backend.rows)

    async def test_same_time_same_person_allowed(self):
        result = await self.planner.assign(self.settings, DAY, [self.assignment("c", "p"), self.assignment("other", "p")])
        self.assertEqual([r["status"] for r in result], ["verified", "verified"])

    async def test_different_times_allowed(self):
        result = await self.planner.assign(self.settings, DAY, [self.assignment("c", "p"), self.assignment("other", "q", "16:20")])
        self.assertEqual(len(result), 2)

    async def test_existing_sibling_checked(self):
        await self.planner.assign(self.settings, DAY, [self.assignment("c", "p")])
        with self.assertRaisesRegex(m.CalendarConflict, "incompatible_assignments"):
            await self.planner.assign(self.settings, DAY, [self.assignment("other", "q")])

