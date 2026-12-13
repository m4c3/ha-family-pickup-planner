"""Native read-only projection of the locally stored pickup plan."""
from datetime import timedelta
from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.util import dt as dt_util
from homeassistant.core import callback
from .const import DOMAIN
from .projection import project_events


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

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.planner.repository.changes.subscribe(self._plan_changed))
        self.async_on_remove(self.planner.calendar.backend.changes.subscribe(self._plan_changed))

    @callback
    def _plan_changed(self):
        # Keep normal time-based polling for event transitions; refresh
        # immediately after a successfully committed plan or settings change.
        self.async_schedule_update_ha_state(force_refresh=True)

    @property
    def event(self):
        return self._event

    async def async_get_events(self, hass, start_date, end_date):
        _, settings = self.planner.repository.snapshot()
        child_events = [(child, event) for child in settings["children"]
                        for event in self.planner.calendar.backend.local_events(child["calendar"], start_date, end_date)]
        return [CalendarEvent(start=event.start, end=event.end, summary=event.summary, uid=event.uid)
                for event in project_events(settings, child_events)]

    async def async_update(self):
        now = dt_util.now()
        events = await self.async_get_events(self.hass, now, now + timedelta(days=366))
        self._event = events[0] if events else None
