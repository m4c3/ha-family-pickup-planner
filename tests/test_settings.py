"""Pure tests independent of a running HA instance."""
import asyncio
import importlib.util
import sys
import types
from pathlib import Path
from datetime import date
import unittest

ROOT = Path(__file__).parents[1] / "custom_components" / "family_pickup_planner"
PKG = "planner_test_package"
package = types.ModuleType(PKG)
package.__path__ = [str(ROOT)]
sys.modules[PKG] = package


def load(name):
    spec = importlib.util.spec_from_file_location(PKG + "." + name, ROOT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


m = load("models")
s = load("storage")


def fixture():
    cfg = m.defaults()
    cfg["children"] = [{"id": "c", "name": "Child", "calendar": "calendar.pickup", "profiles": [
        m.profile("2026-01-01", dict.fromkeys(m.DAYS, "15:00"))]}]
    cfg["caregivers"] = [{"id": "p", "name": "Parent", "calendar": "calendar.personal"}]
    return cfg


class FakeStore:
    def __init__(self):
        self.data = None
        self.fail = False

    async def async_load(self):
        return self.data

    async def async_save(self, data):
        if self.fail:
            raise OSError("disk")
        self.data = data


class ModelTests(unittest.TestCase):
    def test_effective_profile(self):
        child = fixture()["children"][0]
        child["profiles"].append(m.profile("2026-09-01", dict.fromkeys(m.DAYS, "16:00")))
        self.assertEqual(m.pickup_time(child, date(2026, 8, 31)), "15:00")
        self.assertEqual(m.pickup_time(child, date(2026, 9, 1)), "16:00")
        self.assertIsNone(m.pickup_time(child, date(2026, 9, 5)))
        self.assertIsNone(m.pickup_time(child, date(2025, 12, 31)))

    def test_empty_day(self):
        p = m.profile("2026-01-01", dict.fromkeys(m.DAYS, None))
        self.assertIsNone(p["times"]["monday"])

    def test_invalid_times(self):
        for value in ("24:00", "15:99", "abc", "15:30:01"):
            with self.assertRaises(m.ValidationError):
                m.profile("2026-01-01", dict.fromkeys(m.DAYS, value))

    def test_legacy_calendar_is_discarded(self):
        cfg = fixture()
        cfg["caregivers"][0]["calendar"] = "calendar.pickup"
        normalized = m.validate(cfg)
        self.assertEqual(normalized["children"][0]["calendar"], "local_pickup:c")
        self.assertEqual(normalized["caregivers"][0]["calendar"], "calendar.pickup")

    def test_duplicate_names(self):
        cfg = fixture()
        cfg["caregivers"].append({"id": "p2", "name": " parent "})
        with self.assertRaises(m.ValidationError):
            m.validate(cfg)

    def test_invalid_minutes(self):
        for value in (-1, float("nan"), True, 1441):
            with self.assertRaises(m.ValidationError):
                m.minutes(value)

    def test_global_travel_offset_migration(self):
        cfg = fixture()
        cfg["routes"] = [{"id": "r", "name": "Office", "sensor": "sensor.route", "offset": 7}]
        data = m.validate(cfg)
        self.assertEqual(data["travel_offset"], 7)
        self.assertNotIn("offset", data["routes"][0])
        self.assertEqual(m.validate(data), data)
        cfg["routes"].append({"id": "r2", "name": "Other", "sensor": "sensor.other", "offset": 9})
        self.assertEqual(m.validate(cfg)["travel_offset"], 5)
        cfg["live_travel_offset"] = 3
        self.assertEqual(m.validate(cfg)["travel_offset"], 3)
        cfg["travel_offset"] = 0
        self.assertEqual(m.validate(cfg)["travel_offset"], 0)

    def test_missing_people(self):
        with self.assertRaises(m.ValidationError):
            m.validate(m.defaults())


class StorageTests(unittest.IsolatedAsyncioTestCase):
    async def test_persistence_and_snapshot(self):
        store = FakeStore()
        repo = s.SettingsRepository(store)
        await repo.load(fixture())
        rev, data = repo.snapshot()
        data["home_minutes"] = 20
        self.assertEqual(repo.snapshot()[1]["home_minutes"], 10)
        await repo.save(data, rev)
        second = s.SettingsRepository(store)
        await second.load(fixture())
        self.assertEqual(second.snapshot(), (2, data))

    async def test_failed_write(self):
        store = FakeStore()
        repo = s.SettingsRepository(store)
        await repo.load(fixture())
        rev, data = repo.snapshot()
        data["home_minutes"] = 20
        store.fail = True
        with self.assertRaises(OSError):
            await repo.save(data, rev)
        self.assertEqual(repo.snapshot()[0], rev)
        self.assertEqual(repo.snapshot()[1]["home_minutes"], 10)

    async def test_concurrent_writes(self):
        repo = s.SettingsRepository(FakeStore())
        await repo.load(fixture())
        rev, data = repo.snapshot()
        results = await asyncio.gather(repo.save(data, rev), repo.save(data, rev), return_exceptions=True)
        self.assertEqual(sum(isinstance(x, ValueError) for x in results), 1)
        self.assertEqual(repo.snapshot()[0], 2)


    async def test_false_save_does_not_publish_revision_or_notify(self):
        class RejectingStore(FakeStore):
            async def async_save(self, data):
                if self.fail:
                    return False
                await super().async_save(data)

        store = RejectingStore()
        repo = s.SettingsRepository(store)
        await repo.load(fixture())
        revision, data = repo.snapshot()
        seen = []
        repo.changes.subscribe(lambda: seen.append(repo.revision))
        data["home_minutes"] = 42
        store.fail = True
        with self.assertRaisesRegex(OSError, "storage_failed"):
            await repo.save(data, revision)
        self.assertEqual(repo.revision, revision)
        self.assertEqual(repo.snapshot()[1]["home_minutes"], 10)
        self.assertEqual(seen, [])
        store.fail = False
        await repo.save(data, revision)
        self.assertEqual(seen, [revision + 1])
        self.assertEqual(repo.snapshot()[1]["home_minutes"], 42)

    async def test_failed_initial_save_can_be_retried(self):
        class RejectingStore(FakeStore):
            async def async_save(self, data):
                if self.fail:
                    return False
                await super().async_save(data)

        store = RejectingStore()
        repo = s.SettingsRepository(store)
        store.fail = True
        with self.assertRaisesRegex(OSError, "storage_failed"):
            await repo.load(fixture())
        self.assertEqual(repo.snapshot(), (0, None))
        store.fail = False
        await repo.load(fixture())
        self.assertEqual(repo.snapshot(), (1, m.validate(fixture())))
