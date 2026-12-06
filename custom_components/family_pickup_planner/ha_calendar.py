"""Home Assistant calendar entity adapter (internal API boundary)."""
from homeassistant.components.calendar import DATA_COMPONENT
from .calendar_adapter import Event, CalendarConflict
from .diagnostics import measure


class HACalendarBackend:
    def __init__(self, hass):
        self.hass = hass

    def _entity(self, entity_id):
        component = self.hass.data.get(DATA_COMPONENT)
        entity = component.get_entity(entity_id) if component else None
        if entity is None or not entity.available:
            raise CalendarConflict("calendar_unavailable")
        return entity

    async def events(self, entity_id, start, end):
        entity = self._entity(entity_id)
        with measure('calendar.read', slow=2, calendar=entity_id):
            result = await entity.async_get_events(self.hass, start, end)
        with measure('calendar.convert', events=len(result)):
            return [Event(e.uid, e.summary, e.start, e.end, e.description or "",
                          e.location or "", bool(getattr(e, "rrule", None) or getattr(e, "recurrence_id", None)),
                          {"TRANSPARENT": False, "OPAQUE": True}.get(str(getattr(e, "transparency", "")).upper())) for e in result]

