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


    async def test_cancelled_mutation_releases_lock(self):
        repo = storage.SettingsRepository(Store())
        await repo.load(fixture())
        revision, data = repo.snapshot()
        entered = asyncio.Event()
        async def mutation():
            async with repo.locked_snapshot(revision):
                entered.set()
                await asyncio.Event().wait()
        task = asyncio.create_task(mutation())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(await asyncio.wait_for(repo.save(data, revision), 2), revision + 1)

    async def test_cancelled_waiter_does_not_release_another_mutations_lock(self):
        repo = storage.SettingsRepository(Store())
        await repo.load(fixture())
        revision, data = repo.snapshot()
        async def waiter():
            async with repo.locked_snapshot(revision):
                self.fail("cancelled waiter entered")
        async with repo.locked_snapshot(revision):
            task = asyncio.create_task(waiter())
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            writer = asyncio.create_task(repo.save(data, revision))
            await asyncio.sleep(0)
            self.assertFalse(writer.done())
        self.assertEqual(await asyncio.wait_for(writer, 2), revision + 1)

    async def test_snapshot_mutation_does_not_modify_saved_settings(self):
        repo = storage.SettingsRepository(Store())
        await repo.load(fixture())
        revision, original = repo.snapshot()
        async with repo.locked_snapshot(revision) as snapshot:
            snapshot["children"][0]["name"] = "Changed"
            snapshot["home_minutes"] = 99
        self.assertEqual(repo.snapshot(), (revision, original))
