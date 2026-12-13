"""Regression tests for settings persistence and last-appointment travel."""
import unittest
from datetime import datetime, date, timezone
from test_settings import fixture, load, m, s, FakeStore
from test_calendar_adapter import m as adapter

conflict = load("conflict")


class FalseStore(FakeStore):
    async def async_save(self, data):
        return False


class StorageTests(unittest.IsolatedAsyncioTestCase):
    async def test_initial_save_failure(self):
        repo = s.SettingsRepository(FalseStore())
        with self.assertRaises(OSError):
            await repo.load(fixture())
        self.assertEqual(repo.snapshot(), (0, None))

    async def test_update_failure_preserves_revision(self):
        store = FakeStore()
        repo = s.SettingsRepository(store)
        await repo.load(fixture())
        old = repo.snapshot()
        repo._store = FalseStore()
        changed = fixture()
        changed["home_minutes"] = 20
        with self.assertRaises(OSError):
            await repo.save(changed, old[0])
        self.assertEqual(repo.snapshot(), old)


class LastAppointmentTests(unittest.TestCase):
    def test_old_unknown_route_does_not_override_last_home_appointment(self):
        settings = m.validate(fixture())
        day = date(2026, 12, 7)
        def at(hour):
            return datetime(2026, 12, 7, hour, tzinfo=timezone.utc)
        events = [
            adapter.Event("1", "Work", at(8), at(12), location="Unknown workplace"),
            adapter.Event("2", "Appointment", at(13), at(14), location=settings["home_location"]),
        ]
        result = conflict.check(settings, settings["caregivers"][0], day, "15:00", timezone.utc, events, {})
        self.assertEqual(result["status"], "clear")

    def test_overlapping_event_still_blocks(self):
        settings = m.validate(fixture())
        day = date(2026, 12, 7)
        start = datetime(2026, 12, 7, 14, tzinfo=timezone.utc)
        end = datetime(2026, 12, 7, 16, tzinfo=timezone.utc)
        result = conflict.check(settings, settings["caregivers"][0], day, "15:00", timezone.utc,
                                [adapter.Event("1", "Work", start, end)], {})
        self.assertEqual(result["status"], "conflict")
