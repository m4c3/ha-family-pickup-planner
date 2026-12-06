"""Home Assistant calendar entity adapter (internal API boundary)."""
from homeassistant.components.calendar import DATA_COMPONENT, CalendarEntityFeature
from .calendar_adapter import Event, CalendarConflict
from .diagnostics import measure


class HACalendarBackend:
    def __init__(self, hass):
        self.hass = hass

    def _entity(self, entity_id, feature=None):
        component = self.hass.data.get(DATA_COMPONENT)
        entity = component.get_entity(entity_id) if component else None
        if entity is None or not entity.available:
            raise CalendarConflict("calendar_unavailable")
        if feature is not None and not (entity.supported_features & feature):
            raise CalendarConflict("calendar_feature_missing")
        return entity

    async def events(self, entity_id, start, end):
        entity = self._entity(entity_id)
        with measure('calendar.read', slow=2, calendar=entity_id):
            result = await entity.async_get_events(self.hass, start, end)
        with measure('calendar.convert', events=len(result)):
            return [Event(e.uid, e.summary, e.start, e.end, e.description or "",
                          e.location or "", bool(getattr(e, "rrule", None) or getattr(e, "recurrence_id", None)),
                          {"TRANSPARENT": False, "OPAQUE": True}.get(str(getattr(e, "transparency", "")).upper())) for e in result]

    async def create(self, entity_id, payload):
        with measure("calendar.create", slow=2, calendar=entity_id):
            await self._entity(entity_id, CalendarEntityFeature.CREATE_EVENT).async_create_event(**payload)

    async def update(self, entity_id, uid, payload):
        with measure("calendar.update", slow=2, calendar=entity_id):
            await self._entity(entity_id, CalendarEntityFeature.UPDATE_EVENT).async_update_event(uid, payload)

    async def delete(self, entity_id, uid):
        with measure("calendar.delete", slow=2, calendar=entity_id):
            await self._entity(entity_id, CalendarEntityFeature.DELETE_EVENT).async_delete_event(uid)
