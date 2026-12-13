"""Exercise backup/restore through serialized store snapshots, without live HA."""
import json
import unittest
from datetime import date, timedelta
from test_settings import FakeStore, fixture, s as storage
from test_calendar_adapter import FakeBackend, local, m as adapter
from test_planner import p


class RestoreTests(unittest.IsolatedAsyncioTestCase):
    async def test_roundtrip_settings_and_plan(self):
        settings_store, plan_store = FakeStore(), FakeStore()
        repo = storage.SettingsRepository(settings_store)
        await repo.load(fixture())
        revision, settings = repo.snapshot()
        settings["home_minutes"] = 25
        await repo.save(settings, revision)
        revision, settings = repo.snapshot()
        external = FakeBackend()
        backend = local.LocalBackend(plan_store, external)
        await backend.load()
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Berlin")
        planner = p.Planner(repo, local.LocalPickupCalendar(backend, tz))
        monday = date(2026, 3, 23)
        await planner.assign(settings, monday, [
            {"child_id": "c", "caregiver_id": "p", "expected": None,
             "time": "16:00", "intentional_override": True}
        ])
        tuesday = monday + timedelta(days=1)
        await planner.absence_range(settings, tuesday, tuesday, [
            {"child_id": "c", "date": tuesday.isoformat(), "expected": None}
        ], "Closed")
        expected_week = await planner.week(settings, monday)
        self.assertEqual(expected_week[0]["children"][0]["status"], "pickup")
        self.assertEqual(expected_week[1]["children"][0]["status"], "absence")
        # Round-trip actual JSON data rather than sharing in-memory references.
        backup = json.dumps({"settings": settings_store.data, "plan": plan_store.data})
        restored = json.loads(backup)
        new_settings, new_plan = FakeStore(), FakeStore()
        new_settings.data = restored["settings"]
        new_plan.data = restored["plan"]
        new_repo = storage.SettingsRepository(new_settings)
        await new_repo.load(fixture())
        new_backend = local.LocalBackend(new_plan, external)
        await new_backend.load()
        new_planner = p.Planner(new_repo, local.LocalPickupCalendar(new_backend, tz))
        self.assertEqual(new_repo.snapshot(), (revision, settings))
        self.assertEqual(await new_planner.week(settings, monday), expected_week)
        fingerprint = expected_week[0]["children"][0]["fingerprint"]
        await new_planner.assign(settings, monday, [
            {"child_id": "c", "caregiver_id": "p", "expected": fingerprint}
        ])
        self.assertEqual((await new_planner.day(settings, monday))["children"][0]["actual_time"], "15:00")
        self.assertEqual(await planner.week(settings, monday), expected_week)
        self.assertEqual(external.reads, [])

    async def test_failed_write_keeps_restorable_snapshot(self):
        store = FakeStore()
        backend = local.LocalBackend(store, FakeBackend())
        await backend.load()
        day = date(2026, 3, 23)
        payload = adapter.absence_payload("c", day, "Closed")
        await backend.save({"local_pickup:c": {"a": backend.encode("a", payload)}})
        before = json.dumps(store.data)
        store.fail = True
        with self.assertRaises(OSError):
            await backend.save({"local_pickup:c": {}})
        self.assertEqual(json.dumps(store.data), before)
        restored_store = FakeStore()
        restored_store.data = json.loads(before)
        restored = local.LocalBackend(restored_store, FakeBackend())
        await restored.load()
        from datetime import timezone
        self.assertEqual(restored.local_events("local_pickup:c", *adapter.day_bounds(day, timezone.utc)),
                         backend.local_events("local_pickup:c", *adapter.day_bounds(day, timezone.utc)))
