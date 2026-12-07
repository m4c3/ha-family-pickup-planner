"""Live travel priority, response validation and throttling."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest
from test_settings import load, fixture, m

live = load("live_travel")


class States:
    def __init__(self):
        self.data = {"person.parent": SimpleNamespace(state="not_home", attributes={"latitude":48, "longitude":13}),
                     "zone.care": SimpleNamespace(state="zoning", attributes={"latitude":48.1, "longitude":13.1})}
    def get(self, entity):
        return self.data.get(entity)


class Services:
    def __init__(self):
        self.calls = []
        self.available = True
        self.response = {"routes":[{"duration":19.5},{"duration":22}]}
    def has_service(self, domain, action):
        return self.available
    async def async_call(self, domain, action, data, **kwargs):
        self.calls.append((domain, action, data, kwargs))
        return self.response


class LiveTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.hass = SimpleNamespace(states=States(), services=Services())
        self.settings = fixture()
        self.settings["caregivers"][0].update(person_entity="person.parent", live_travel=True)
        self.settings["children"][0]["pickup_zone"] = "zone.care"
        self.settings = m.validate(self.settings)
        self.person = self.settings["caregivers"][0]
        self.child = self.settings["children"][0]
        self.now = datetime(2026,12,7,14,tzinfo=timezone.utc)
        self.target = self.now + timedelta(hours=1)
        self.live = live.LiveTravel(self.hass)

    async def estimate(self, now=None):
        return await self.live.estimate(self.settings, self.person, self.child, now or self.now, self.target)

    async def test_live_and_cache(self):
        self.assertEqual(await self.estimate(), 24.5)
        self.assertEqual(await self.estimate(self.now+timedelta(minutes=4)), 24.5)
        self.assertEqual(len(self.hass.services.calls),1)
        self.assertEqual(self.hass.services.calls[0][2]["origin"], "person.parent")
        await self.estimate(self.now+timedelta(minutes=5))
        self.assertEqual(len(self.hass.services.calls),2)

    async def test_configurable_offset_with_cached_raw_estimate(self):
        self.assertEqual(await self.estimate(), 24.5)
        self.settings["live_travel_offset"] = 0
        self.assertEqual(await self.estimate(), 19.5)
        self.settings["live_travel_offset"] = 8
        self.assertEqual(await self.estimate(), 27.5)
        self.assertEqual(len(self.hass.services.calls), 1)

    async def test_failed_route_does_not_add_offset(self):
        self.hass.services.response = {"routes": []}
        self.assertIsNone(await self.estimate())
        self.assertIsNone(await self.estimate())

    def test_invalid_offset(self):
        self.settings["live_travel_offset"] = -1
        with self.assertRaises(m.ValidationError):
            m.validate(self.settings)

    async def test_home(self):
        self.hass.states.data["person.parent"].state = "home"
        self.assertEqual(await self.estimate(),10)
        self.assertFalse(self.hass.services.calls)

    async def test_manual_priority(self):
        self.settings["travel_overrides"] = {"2026-12-07":{"p":25}}
        self.assertEqual(await self.estimate(),25)
        self.assertFalse(self.hass.services.calls)

    async def test_disabled_missing_and_outside_window(self):
        self.person["live_travel"] = False
        self.assertIsNone(await self.estimate())
        self.person["live_travel"] = True
        self.assertIsNone(await self.estimate(self.now-timedelta(hours=3)))
        self.hass.states.data["person.parent"].state = "unavailable"
        self.assertIsNone(await self.estimate())
        self.assertFalse(self.hass.services.calls)

    async def test_unavailable_action(self):
        self.hass.services.available = False
        self.assertIsNone(await self.estimate())

    def test_response(self):
        self.assertIsNone(live.route_minutes({"routes":[{"duration":True},{"duration":float("nan")},{"duration":-1}]}))
        self.assertEqual(live.route_minutes({"routes":[{"duration":0}]}),0)
