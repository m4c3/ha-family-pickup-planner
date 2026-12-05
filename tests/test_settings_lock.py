"""Settings must remain stable during calendar mutations."""
import asyncio
import unittest
from test_settings import fixture, load

storage = load("storage")


class Store:
    async def async_load(self):
        return None

    async def async_save(self, data):
        pass


class SettingsLockTests(unittest.IsolatedAsyncioTestCase):
    async def test_save_waits_for_mutation(self):
        repo = storage.SettingsRepository(Store())
        await repo.load(fixture())
        revision, data = repo.snapshot()
        async with repo.locked_snapshot(revision) as snapshot:
            task = asyncio.create_task(repo.save(data, revision))
            await asyncio.sleep(0)
            self.assertFalse(task.done())
            self.assertEqual(repo.snapshot()[0], revision)
            self.assertEqual(snapshot, data)
        self.assertEqual(await task, revision + 1)

    async def test_stale_mutation_rejected(self):
        repo = storage.SettingsRepository(Store())
        await repo.load(fixture())
        with self.assertRaisesRegex(ValueError, "stale_settings"):
            async with repo.locked_snapshot(0):
                self.fail("stale mutation entered")
