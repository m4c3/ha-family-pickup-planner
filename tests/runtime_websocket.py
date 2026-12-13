"""Exercise decorated HA API handlers with controlled dependencies."""
import inspect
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
