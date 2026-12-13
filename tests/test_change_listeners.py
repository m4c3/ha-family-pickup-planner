"""Post-commit updates must not publish failed writes."""
import unittest
from test_settings import fixture, load, FakeStore, s
from test_calendar_adapter import local, FakeBackend, DAY, m as adapter
from datetime import timezone

listeners = load("listeners")


class ListenerTests(unittest.IsolatedAsyncioTestCase):
    async def test_settings_notification_after_commit(self):
        store = FakeStore()
        repo = s.SettingsRepository(store)
        await repo.load(fixture())
        seen = []
        remove = repo.changes.subscribe(lambda: seen.append(repo.snapshot()[0]))
        revision, data = repo.snapshot()
        data["home_minutes"] = 20
        await repo.save(data, revision)
        self.assertEqual(seen, [revision + 1])
        store.fail = True
        with self.assertRaises(OSError):
            await repo.save(data, revision + 1)
        self.assertEqual(seen, [revision + 1])
        remove()

    async def test_plan_notification_after_commit(self):
        store = FakeStore()
        backend = local.LocalBackend(store, FakeBackend())
        await backend.load()
        seen = []
        remove = backend.changes.subscribe(lambda: seen.append(len(backend.rows)))
        payload = adapter.pickup_payload("c", DAY, "Parent", "15:00", timezone.utc, "p")
        await backend.save({"local_pickup:c": {"1": backend.encode("1", payload)}})
        self.assertEqual(seen, [1])
        store.fail = True
        with self.assertRaises(OSError):
            await backend.save({"local_pickup:c": {}})
        self.assertEqual(seen, [1])
        remove()

    async def test_listener_failure_does_not_stop_others(self):
        changes = listeners.ChangeListeners()
        seen = []
        def broken():
            raise RuntimeError("test")
        changes.subscribe(broken)
        remove = changes.subscribe(lambda: seen.append(True))
        with self.assertLogs(level="ERROR"):
            changes.notify()
        self.assertEqual(seen, [True])
        remove()
        with self.assertLogs(level="ERROR"):
            changes.notify()
        self.assertEqual(seen, [True])
