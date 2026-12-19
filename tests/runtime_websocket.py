"""Exercise decorated HA API handlers with controlled dependencies."""
import inspect
from contextlib import asynccontextmanager
from datetime import date, timezone
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from custom_components.family_pickup_planner import websocket as api
from custom_components.family_pickup_planner.const import DOMAIN


class WebSocketTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.settings = {"children": [{"id": "c", "name": "Child", "person_entity": "person.child"}],
                         "caregivers": [{"id": "p", "name": "Parent"}]}
        self.planner = SimpleNamespace(
            repository=SimpleNamespace(snapshot=lambda: (1, self.settings), revision=1),
            week=AsyncMock(return_value=[]))
        entry = SimpleNamespace(entry_id="test", domain=DOMAIN)
        self.hass = SimpleNamespace(
            config_entries=SimpleNamespace(async_get_entry=Mock(return_value=entry)),
            data={DOMAIN: {"planners": {"test": self.planner}}})
        self.connection = Mock()
        self.connection.user.is_active = True
        self.connection.user.permissions.check_entity.return_value = False
        self.msg = {"id": 42, "entry_id": "test", "monday": "2026-12-07"}

    async def invoke(self, handler, **fields):
        # HA async_response schedules the coroutine; unwrap to exercise the handler
        # synchronously within this isolated async test, without a real socket.
        await inspect.unwrap(handler)(self.hass, self.connection, {**self.msg, **fields})

    async def test_week_hides_unreadable_person(self):
        await self.invoke(api.ws_week)
        self.connection.send_result.assert_called_once()
        result = self.connection.send_result.call_args.args[1]
        self.assertEqual(result["revision"], 1)
        self.assertIsNone(result["children"][0]["person_entity"])
        self.assertEqual(result["days"], [])

    async def test_unknown_entry_rejected(self):
        self.hass.config_entries.async_get_entry.return_value = None
        await self.invoke(api.ws_week)
        self.connection.send_error.assert_called_once_with(42, "planner_unavailable", "Planner request rejected")
        self.planner.week.assert_not_awaited()

    async def test_weekend_rejected(self):
        await self.invoke(api.ws_week, monday="2026-12-12")
        self.connection.send_error.assert_called_once_with(42, "invalid_weekday", "Planner request rejected")
        self.planner.week.assert_not_awaited()

    async def test_provider_error_is_generic(self):
        self.planner.week.side_effect = OSError("private provider details")
        await self.invoke(api.ws_week)
        self.connection.send_error.assert_called_once_with(42, "read_failed", "Calendar read failed")

    async def test_discovery_respects_holiday_permissions(self):
        self.settings["holiday_calendar"] = "calendar.holidays"
        await self.invoke(api.ws_discover)
        self.connection.send_result.assert_called_once_with(42, [])
        self.connection.reset_mock()
        self.connection.user.permissions.check_entity.return_value = True
        await self.invoke(api.ws_discover)
        self.connection.send_result.assert_called_once_with(42, ["test"])

    async def test_stale_availability_revision(self):
        await self.invoke(api.ws_availability, revision=2, slots=[])
        self.connection.send_error.assert_called_once_with(42, "stale_settings", "Planner request rejected")

    async def test_availability_batches_shared_calendars(self):
        self.settings["caregivers"] = [{"id": key, "name": key, "calendar": "calendar.shared"} for key in ("p", "q")]
        self.settings["routes"] = []
        self.connection.user.permissions.check_entity.return_value = True
        events = AsyncMock(return_value=[])
        self.planner.calendar = SimpleNamespace(tz=timezone.utc, backend=SimpleNamespace(events=events))
        await self.invoke(api.ws_availability, revision=1, slots=[
            {"date": "2026-12-07", "time": "15:00"},
            {"date": "2026-12-08", "time": "15:00"}])
        events.assert_awaited_once()
        result = self.connection.send_result.call_args.args[1]["results"]
        self.assertEqual(len(result), 4)
        self.assertTrue(all(row["status"] == "clear" for row in result))

    async def test_denied_calendar_not_read(self):
        self.settings["caregivers"][0]["calendar"] = "calendar.private"
        self.settings["routes"] = []
        events = AsyncMock()
        self.planner.calendar = SimpleNamespace(tz=timezone.utc, backend=SimpleNamespace(events=events))
        await self.invoke(api.ws_availability, revision=1, slots=[{"date": "2026-12-07", "time": "15:00"}])
        events.assert_not_awaited()
        self.assertEqual(self.connection.send_result.call_args.args[1]["results"][0]["status"], "unknown")

    async def test_assignment_uses_locked_settings(self):
        @asynccontextmanager
        async def locked(revision):
            self.assertEqual(revision, 1)
            yield self.settings
        self.planner.repository.locked_snapshot = locked
        self.planner.assign = AsyncMock(return_value=[{"status": "verified"}])
        assignments = [{"child_id": "c", "caregiver_id": "p", "expected": None}]
        await self.invoke(api.ws_assign, revision=1, date="2026-12-07", assignments=assignments)
        self.planner.assign.assert_awaited_once_with(self.settings, date(2026, 12, 7), assignments)
        self.connection.send_result.assert_called_once_with(42, {"results": [{"status": "verified"}]})

    async def test_travel_override_saved_with_revision(self):
        self.planner.repository.save = AsyncMock(return_value=2)
        await self.invoke(api.ws_travel_override, revision=1, date="2026-12-07", caregiver_id="p", minutes=17)
        self.planner.repository.save.assert_awaited_once_with(self.settings, 1)
        self.assertEqual(self.settings["travel_overrides"]["2026-12-07"]["p"], 17)
        self.connection.send_result.assert_called_once_with(42, {"revision": 2})


    async def test_unreadable_holiday_blocks_week_before_provider_read(self):
        from homeassistant.exceptions import Unauthorized
        self.settings["holiday_calendar"] = "calendar.private"
        with self.assertRaises(Unauthorized):
            await self.invoke(api.ws_week)
        self.planner.week.assert_not_awaited()
        self.connection.send_result.assert_not_called()

    async def test_stale_assignment_never_reaches_planner(self):
        @asynccontextmanager
        async def locked(revision):
            raise ValueError("stale_settings")
            yield
        self.planner.repository.locked_snapshot = locked
        self.planner.assign = AsyncMock()
        await self.invoke(api.ws_assign, revision=2, date="2026-12-07", assignments=[])
        self.planner.assign.assert_not_awaited()
        self.connection.send_error.assert_called_once_with(42, "stale_settings", "Planner request rejected")

    async def test_assignment_storage_error_does_not_expose_details(self):
        @asynccontextmanager
        async def locked(revision):
            yield self.settings
        self.planner.repository.locked_snapshot = locked
        self.planner.assign = AsyncMock(side_effect=OSError("private storage path"))
        await self.invoke(api.ws_assign, revision=1, date="2026-12-07", assignments=[
            {"child_id": "c", "caregiver_id": "p", "expected": None}])
        self.connection.send_error.assert_called_once_with(42, "write_uncertain", "Reload calendar before retrying")
        self.connection.send_result.assert_not_called()

    async def test_availability_provider_failure_is_unknown(self):
        self.settings["caregivers"][0]["calendar"] = "calendar.personal"
        self.settings["routes"] = []
        self.connection.user.permissions.check_entity.return_value = True
        events = AsyncMock(side_effect=OSError("private appointment data"))
        self.planner.calendar = SimpleNamespace(tz=timezone.utc, backend=SimpleNamespace(events=events))
        await self.invoke(api.ws_availability, revision=1, slots=[{"date": "2026-12-07", "time": "15:00"}])
        result = self.connection.send_result.call_args.args[1]["results"][0]
        self.assertEqual(result["status"], "unknown")
        self.assertNotIn("private appointment data", str(result))


    async def test_absence_targets_reject_invalid_range_before_read(self):
        self.planner.absence_targets = AsyncMock()
        await self.invoke(api.ws_absence_targets, revision=1, **{
            "from": "invalid", "to": "2026-12-08", "children": ["c"]})
        self.planner.absence_targets.assert_not_awaited()
        self.connection.send_error.assert_called_once()
        self.connection.send_result.assert_not_called()

    async def test_absence_targets_reject_revision_change_during_read(self):
        async def read(*args):
            self.planner.repository.revision = 2
            return []
        self.planner.absence_targets = AsyncMock(side_effect=read)
        await self.invoke(api.ws_absence_targets, revision=1, **{
            "from": "2026-12-07", "to": "2026-12-08", "children": ["c"]})
        self.connection.send_error.assert_called_once_with(42, "stale_settings", "Planner request rejected")
        self.connection.send_result.assert_not_called()

    async def test_absence_targets_success(self):
        targets = [{"child_id": "c", "date": "2026-12-07", "expected": None}]
        self.planner.absence_targets = AsyncMock(return_value=targets)
        await self.invoke(api.ws_absence_targets, revision=1, **{
            "from": "2026-12-07", "to": "2026-12-08", "children": ["c"]})
        self.planner.absence_targets.assert_awaited_once_with(
            self.settings, date(2026, 12, 7), date(2026, 12, 8), ["c"])
        self.connection.send_result.assert_called_once_with(42, {"revision": 1, "targets": targets})

    async def test_absence_write_uses_locked_settings(self):
        @asynccontextmanager
        async def locked(revision):
            self.assertEqual(revision, 1)
            yield self.settings
        self.planner.repository.locked_snapshot = locked
        self.planner.absence_range = AsyncMock(return_value=[])
        targets = [{"child_id": "c", "date": "2026-12-07", "expected": None}]
        await self.invoke(api.ws_absence, revision=1, **{
            "from": "2026-12-07", "to": "2026-12-08", "targets": targets,
            "reason": "Closed", "note": "", "confirmed": True})
        self.planner.absence_range.assert_awaited_once_with(
            self.settings, date(2026, 12, 7), date(2026, 12, 8), targets, "Closed", "")
        self.connection.send_result.assert_called_once_with(42, {"results": []})

    async def test_copy_week_write_failure_is_generic(self):
        @asynccontextmanager
        async def locked(revision):
            yield self.settings
        self.planner.repository.locked_snapshot = locked
        self.planner.copy_week = AsyncMock(side_effect=OSError("private storage details"))
        await self.invoke(api.ws_copy_week, revision=1, confirmed=True, targets=[])
        self.connection.send_error.assert_called_once_with(42, "write_uncertain", "Reload calendar before retrying")

    async def test_copy_week_success(self):
        @asynccontextmanager
        async def locked(revision):
            yield self.settings
        self.planner.repository.locked_snapshot = locked
        result = {"results": []}
        self.planner.copy_week = AsyncMock(return_value=result)
        await self.invoke(api.ws_copy_week, revision=1, confirmed=True, targets=[])
        self.planner.copy_week.assert_awaited_once_with(self.settings, date(2026, 12, 7), [])
        self.connection.send_result.assert_called_once_with(42, result)

    async def test_absence_overview_rejects_excessive_range(self):
        await self.invoke(api.ws_absence_overview, **{"from": "2026-01-01", "to": "2028-01-01"})
        self.connection.send_error.assert_called_once_with(42, "invalid_range", "Planner request rejected")
        self.connection.send_result.assert_not_called()

    async def test_travel_override_removal_preserves_other_people(self):
        self.settings["travel_overrides"] = {"2026-12-07": {"p": 17, "q": 25}}
        self.planner.repository.save = AsyncMock(return_value=2)
        await self.invoke(api.ws_travel_override, revision=1, date="2026-12-07", caregiver_id="p", minutes=None)
        self.assertEqual(self.settings["travel_overrides"], {"2026-12-07": {"q": 25}})
        self.connection.send_result.assert_called_once_with(42, {"revision": 2})


    async def test_week_rejects_settings_change_during_read(self):
        async def read(*args):
            self.planner.repository.revision = 2
            return []
        self.planner.week.side_effect = read
        await self.invoke(api.ws_week)
        self.connection.send_error.assert_called_once_with(42, "stale_settings", "Planner request rejected")
        self.connection.send_result.assert_not_called()

    async def test_absence_overview_rejects_settings_change_during_read(self):
        self.settings["children"][0]["calendar"] = "calendar.child"
        async def read(*args):
            self.planner.repository.revision = 2
            return []
        self.planner.calendar = SimpleNamespace(tz=timezone.utc, backend=SimpleNamespace(events=AsyncMock(side_effect=read)))
        await self.invoke(api.ws_absence_overview, **{"from": "2026-12-07", "to": "2026-12-08"})
        self.connection.send_error.assert_called_once_with(42, "stale_settings", "Planner request rejected")
        self.connection.send_result.assert_not_called()

    async def test_week_retries_with_fresh_settings_after_concurrent_save(self):
        self.planner.repository.snapshot = lambda: (self.planner.repository.revision, self.settings)
        calls = []
        async def read(settings, monday):
            calls.append(self.planner.repository.revision)
            if len(calls) == 1:
                self.planner.repository.revision = 2
            return []
        self.planner.week.side_effect = read
        await self.invoke(api.ws_week)
        self.assertEqual(calls, [1, 2])
        self.connection.send_error.assert_not_called()
        self.assertEqual(self.connection.send_result.call_args.args[1]["revision"], 2)

    async def test_week_gives_up_after_repeated_concurrent_saves(self):
        self.planner.repository.snapshot = lambda: (self.planner.repository.revision, self.settings)
        async def read(*args):
            self.planner.repository.revision += 1
            return []
        self.planner.week.side_effect = read
        await self.invoke(api.ws_week)
        self.assertEqual(self.planner.week.await_count, api.STALE_READ_ATTEMPTS)
        self.connection.send_error.assert_called_once_with(42, "stale_settings", "Planner request rejected")
        self.connection.send_result.assert_not_called()

    async def test_absence_overview_retries_with_fresh_settings_after_concurrent_save(self):
        self.settings["children"][0]["calendar"] = "calendar.child"
        self.planner.repository.snapshot = lambda: (self.planner.repository.revision, self.settings)
        async def read(*args):
            if self.planner.repository.revision == 1:
                self.planner.repository.revision = 2
            return []
        events = AsyncMock(side_effect=read)
        self.planner.calendar = SimpleNamespace(tz=timezone.utc, backend=SimpleNamespace(events=events))
        await self.invoke(api.ws_absence_overview, **{"from": "2026-12-07", "to": "2026-12-08"})
        self.assertEqual(events.await_count, 2)
        self.connection.send_result.assert_called_once_with(42, {"revision": 2, "results": [], "unavailable": []})

    async def test_absence_overview_reports_unavailable_child(self):
        self.settings["children"][0]["calendar"] = "calendar.child"
        self.planner.calendar = SimpleNamespace(tz=timezone.utc, backend=SimpleNamespace(events=AsyncMock(side_effect=OSError("private details"))))
        await self.invoke(api.ws_absence_overview, **{"from": "2026-12-07", "to": "2026-12-08"})
        self.connection.send_result.assert_called_once_with(42, {"revision": 1, "results": [], "unavailable": ["c"]})
