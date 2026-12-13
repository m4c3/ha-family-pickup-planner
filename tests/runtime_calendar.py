"""Exercise HA calendar boundaries using real HA types and mocked entities."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from homeassistant.components.calendar import DATA_COMPONENT, CalendarEvent
from custom_components.family_pickup_planner.calendar_adapter import CalendarConflict
from custom_components.family_pickup_planner.ha_calendar import HACalendarBackend
from custom_components.family_pickup_planner.calendar import PickupProjection
from custom_components.family_pickup_planner.calendar_adapter import Event, pickup_payload

START = datetime(2026, 12, 7, tzinfo=timezone.utc)
END = START + timedelta(days=1)


class CalendarAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def test_unavailable_calendar(self):
        hass = SimpleNamespace(data={})
        backend = HACalendarBackend(hass)
        with self.assertRaisesRegex(CalendarConflict, "calendar_unavailable"):
            await backend.events("calendar.test", START, END)
        component = Mock()
        component.get_entity.return_value = SimpleNamespace(available=False)
        hass.data[DATA_COMPONENT] = component
        with self.assertRaisesRegex(CalendarConflict, "calendar_unavailable"):
            await backend.events("calendar.test", START, END)

    async def test_convert_read_only_events(self):
        raw = [
            CalendarEvent(start=START, end=END, summary="Timed", uid="one"),
            SimpleNamespace(start=START.date(), end=END.date(), summary="Free",
                            uid="two", description=None, location=None,
                            transparency="TRANSPARENT", rrule="FREQ=DAILY"),
            SimpleNamespace(start=START, end=END, summary="Busy", uid="three",
                            description="note", location="place", transparency="OPAQUE"),
        ]
        entity = SimpleNamespace(available=True, async_get_events=AsyncMock(return_value=raw))
        component = Mock()
        component.get_entity.return_value = entity
        hass = SimpleNamespace(data={DATA_COMPONENT: component})
        result = await HACalendarBackend(hass).events("calendar.test", START, END)
        entity.async_get_events.assert_awaited_once_with(hass, START, END)
        self.assertEqual([event.uid for event in result], ["one", "two", "three"])
        self.assertEqual(result[0].description, "")
        self.assertIsNone(result[0].busy)
        self.assertFalse(result[1].busy)
        self.assertTrue(result[1].recurring)
        self.assertTrue(result[2].busy)
        self.assertEqual(result[2].location, "place")

    async def test_provider_failure_propagates(self):
        component = Mock()
        component.get_entity.return_value = SimpleNamespace(
            available=True, async_get_events=AsyncMock(side_effect=OSError("offline")))
        hass = SimpleNamespace(data={DATA_COMPONENT: component})
        with self.assertRaises(OSError):
            await HACalendarBackend(hass).events("calendar.test", START, END)


class ProjectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_native_projection_groups_pickups(self):
        children = [{"id": key, "name": name, "calendar": "local_pickup:" + key}
                    for key, name in (("a", "Child A"), ("b", "Child B"))]
        settings = {"children": children, "caregivers": [{"id": "p", "name": "Parent"}]}
        def read(calendar, start, end):
            key = calendar.split(":")[1]
            payload = pickup_payload(key, START.date(), "Parent", "15:00", timezone.utc, "p")
            return [Event(key, payload["summary"], payload["dtstart"], payload["dtend"],
                          payload["description"])]
        backend = SimpleNamespace(local_events=Mock(side_effect=read))
        planner = SimpleNamespace(repository=SimpleNamespace(snapshot=lambda: (1, settings)),
                                  calendar=SimpleNamespace(backend=backend))
        entity = PickupProjection("test", planner)
        events = await entity.async_get_events(None, START, END)
        self.assertEqual(len(events), 1)
        self.assertIsInstance(events[0], CalendarEvent)
        self.assertIn("Child A & Child B", events[0].summary)
        self.assertEqual(backend.local_events.call_count, 2)
        self.assertEqual(entity.supported_features, 0)
