"""Optional live Waze estimates; no persistent GPS data."""
import asyncio
import logging
from math import isfinite
from datetime import timedelta

_LOGGER = logging.getLogger(__name__)
CACHE_SECONDS = 300
LOOKAHEAD_MINUTES = 180


def valid_coordinates(attributes):
    for key, limit in (("latitude", 90), ("longitude", 180)):
        value = attributes.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or abs(value) > limit:
            return False
    return True


def route_minutes(response):
    if not isinstance(response, dict) or not isinstance(response.get("routes"), list):
        return None
    durations = [route.get("duration") for route in response["routes"] if isinstance(route, dict)]
    valid = [v for v in durations if isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v) and 0 <= v <= 1440]
    return min(valid) if valid else None


class LiveTravel:
    def __init__(self, hass):
        self.hass = hass
        self.cache = {}

    async def estimate(self, settings, person, child, now, target):
        override = settings.get("travel_overrides", {}).get(target.date().isoformat(), {}).get(person["id"])
        if override is not None:
            _LOGGER.debug("[NOTIFY] Travel source=manual minutes=%s", override)
            return override
        if not person.get("live_travel") or not 0 <= (target-now).total_seconds() <= LOOKAHEAD_MINUTES * 60:
            return None
        origin, destination = person.get("person_entity"), child.get("pickup_zone")
        if not origin or not destination:
            return None
        state = self.hass.states.get(origin)
        zone = self.hass.states.get(destination)
        if not state or state.state in ("unknown", "unavailable") or not zone or not valid_coordinates(zone.attributes):
            return None
        if state.state == "home":
            _LOGGER.debug("[NOTIFY] Travel source=home minutes=%s", settings["home_minutes"])
            return settings["home_minutes"]
        if not valid_coordinates(state.attributes):
            return None
        if not self.hass.services.has_service("waze_travel_time", "get_travel_times"):
            return None
        region = settings.get("waze_region", "eu")
        # Cache only estimates and opaque entity references, never coordinates.
        key = (origin, destination, region)
        self.cache = {k:v for k,v in self.cache.items() if now < v[0]}
        offset = settings.get("travel_offset", 5)
        cached = self.cache.get(key)
        if cached is not None:
            total = cached[1] + offset if cached[1] is not None and cached[1] + offset <= 1440 else None
            _LOGGER.debug("[NOTIFY] Travel source=waze_cache raw_min=%s offset_min=%s total_min=%s", cached[1], offset, total)
            return total
        estimate = None
        try:
            async with asyncio.timeout(15):
                result = await self.hass.services.async_call("waze_travel_time", "get_travel_times",
                    {"origin": origin, "destination": destination, "region": region, "realtime": True},
                    blocking=True, return_response=True)
            estimate = route_minutes(result)
        except Exception:
            _LOGGER.debug("Live pickup travel estimate unavailable; using configured fallback")
        self.cache[key] = (now + timedelta(seconds=CACHE_SECONDS), estimate)
        total = estimate + offset if estimate is not None and estimate + offset <= 1440 else None
        _LOGGER.debug("[NOTIFY] Travel source=waze raw_min=%s offset_min=%s total_min=%s", estimate, offset, total)
        return total
