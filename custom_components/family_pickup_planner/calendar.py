"""Native read-only projection of the locally stored pickup plan."""
from datetime import timedelta
from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.util import dt as dt_util
from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    planner = hass.data[DOMAIN]["planners"][entry.entry_id]
    async_add_entities([PickupProjection(entry.entry_id, planner)], True)


class PickupProjection(CalendarEntity):
    _attr_name = "Family Pickup Planner"
    _attr_should_poll = True
    _attr_supported_features = 0

    def __init__(self, entry_id, planner):
        self._attr_unique_id = entry_id + "_pickups"
        self.planner = planner
        self._event = None

    @property
    def event(self):
        return self._event

    async def async_get_events(self, hass, start_date, end_date):
        _, settings = self.planner.repository.snapshot()
        result = []
        for child in settings["children"]:
            for event in self.planner.calendar.backend.local_events(child["calendar"], start_date, end_date):
                result.append(CalendarEvent(start=event.start, end=event.end, summary=child["name"] + " · " + event.summary, uid=event.uid))
        return sorted(result, key=lambda e: e.start.isoformat())

    async def async_update(self):
        now = dt_util.now()
        events = await self.async_get_events(self.hass, now, now + timedelta(days=366))
        self._event = events[0] if events else None
