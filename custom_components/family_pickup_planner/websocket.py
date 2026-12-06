"""Authenticated, scoped planner API. No arbitrary calendar writes."""
import logging
import asyncio
from datetime import date, datetime, timedelta

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.auth.permissions.const import POLICY_READ, POLICY_CONTROL
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .calendar_adapter import CalendarConflict, PickupCalendar
from .ha_calendar import HACalendarBackend
from .models import ValidationError, minutes
from .planner import Planner, parse_day, lookup, overlaps_day
from .calendar_adapter import day_bounds
from .conflict import check
from .diagnostics import measure

_LOGGER = logging.getLogger(__name__)


def context(hass, msg):
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if not entry or entry.domain != DOMAIN or entry.entry_id not in hass.data.get(DOMAIN, {}).get("planners", {}):
        raise CalendarConflict("planner_unavailable")
    planner = hass.data[DOMAIN]["planners"][entry.entry_id]
    revision, settings = planner.repository.snapshot()
    return planner, revision, settings


def authorize(connection, settings, write_ids=()):
    for child in settings["children"]:
        if not connection.user.permissions.check_entity(child["calendar"], POLICY_READ):
            raise Unauthorized(entity_id=child["calendar"])
        if child["id"] in write_ids and not connection.user.permissions.check_entity(child["calendar"], POLICY_CONTROL):
            raise Unauthorized(entity_id=child["calendar"])
    holiday = settings.get("holiday_calendar")
    if holiday and not connection.user.permissions.check_entity(holiday, POLICY_READ):
        raise Unauthorized(entity_id=holiday)


def public_person(connection, item):
    """Expose only readable person references; frontend resolves native picture."""
    person = item.get("person_entity")
    return {"id": item["id"], "name": item["name"], "color": item.get("color"),
            "person_entity": person if person and connection.user.permissions.check_entity(person, POLICY_READ) else None}


def register(hass):
    for command in (ws_week, ws_assign, ws_absence, ws_copy_week, ws_conflicts, ws_availability, ws_travel_override, ws_absence_overview, ws_discover, ws_adopt):
        websocket_api.async_register_command(hass, command)


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/week",
    vol.Required("entry_id"): cv.string,
    vol.Required("monday"): cv.string,
})
@websocket_api.async_response
async def ws_week(hass, connection, msg):
    with measure("websocket.week"):
        try:
            planner, revision, settings = context(hass, msg)
            authorize(connection, settings)
            days = await planner.week(settings, parse_day(msg["monday"]))
            connection.send_result(msg["id"], {"revision": revision, "days": days,
                "children": [public_person(connection, c) for c in settings["children"]],
                "caregivers": [public_person(connection, c) for c in settings["caregivers"]]})
        except (CalendarConflict, ValidationError, ValueError) as err:
            connection.send_error(msg["id"], str(err), "Planner request rejected")
        except Unauthorized:
            raise
        except Exception:
            _LOGGER.exception("Planner week read failed")
            connection.send_error(msg["id"], "read_failed", "Calendar read failed")

@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/assign",
    vol.Required("entry_id"): cv.string,
    vol.Required("date"): cv.string,
    vol.Required("revision"): vol.All(int, vol.Range(min=1)),
    vol.Required("assignments"): [{
        vol.Required("child_id"): cv.string,
        vol.Required("caregiver_id"): vol.Any(None, cv.string),
        vol.Required("expected"): vol.Any(None, cv.string),
        vol.Optional("time"): cv.string,
        vol.Optional("intentional_override", default=False): bool,
    }],
})
@websocket_api.async_response
async def ws_assign(hass, connection, msg):
    with measure("websocket.assign"):
        try:
            planner, revision, settings = context(hass, msg)
            async with planner.repository.locked_snapshot(msg["revision"]) as settings:
                for item in msg["assignments"]:
                    lookup(settings["children"], item["child_id"])
                authorize(connection, settings, {item["child_id"] for item in msg["assignments"]})
                results = await planner.assign(settings, parse_day(msg["date"]), msg["assignments"])
            connection.send_result(msg["id"], {"results": results})
        except (CalendarConflict, ValidationError, ValueError) as err:
            connection.send_error(msg["id"], str(err), "Planner request rejected")
        except Unauthorized:
            raise
        except Exception:
            _LOGGER.exception("Planner write failed")
            connection.send_error(msg["id"], "write_uncertain", "Reload calendar before retrying")

@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/absence",
    vol.Required("entry_id"): cv.string,
    vol.Required("revision"): vol.All(int, vol.Range(min=1)),
    vol.Required("from"): cv.string,
    vol.Required("to"): cv.string,
    vol.Required("reason"): vol.Any(None, cv.string),
    vol.Optional("note", default=""): cv.string,
    vol.Required("confirmed"): True,
    vol.Required("targets"): vol.All([{
        vol.Required("child_id"): cv.string,
        vol.Required("date"): cv.string,
        vol.Required("expected"): vol.Any(None, cv.string),
    }], vol.Length(min=1, max=1000)),
})
@websocket_api.async_response
async def ws_absence(hass, connection, msg):
    with measure("websocket.absence"):
        try:
            planner, revision, settings = context(hass, msg)
            async with planner.repository.locked_snapshot(msg["revision"]) as settings:
                for target in msg["targets"]:
                    lookup(settings["children"], target["child_id"])
                authorize(connection, settings, {t["child_id"] for t in msg["targets"]})
                try:
                    start, end = date.fromisoformat(msg["from"]), date.fromisoformat(msg["to"])
                except ValueError as err:
                    raise CalendarConflict("invalid_range") from err
                results = await planner.absence_range(settings, start, end, msg["targets"],
                                                      msg["reason"], msg["note"])
            connection.send_result(msg["id"], {"results": results})
        except (CalendarConflict, ValidationError, ValueError) as err:
            connection.send_error(msg["id"], str(err), "Planner request rejected")
        except Unauthorized:
            raise
        except Exception:
            _LOGGER.exception("Planner absence write failed")
            connection.send_error(msg["id"], "write_uncertain", "Reload calendar before retrying")

@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/copy_week",
    vol.Required("entry_id"): cv.string,
    vol.Required("revision"): vol.All(int, vol.Range(min=1)),
    vol.Required("monday"): cv.string,
    vol.Required("confirmed"): True,
    vol.Required("targets"): vol.All([{
        vol.Required("child_id"): cv.string,
        vol.Required("date"): cv.string,
        vol.Required("expected"): vol.Any(None, cv.string),
    }], vol.Length(max=1000)),
})
@websocket_api.async_response
async def ws_copy_week(hass, connection, msg):
    with measure("websocket.copy_week"):
        try:
            planner, revision, settings = context(hass, msg)
            async with planner.repository.locked_snapshot(msg["revision"]) as settings:
                authorize(connection, settings, {c["id"] for c in settings["children"]})
                result = await planner.copy_week(settings, parse_day(msg["monday"]), msg["targets"])
            connection.send_result(msg["id"], result)
        except (CalendarConflict, ValidationError, ValueError) as err:
            connection.send_error(msg["id"], str(err), "Planner request rejected")
        except Unauthorized:
            raise
        except Exception:
            _LOGGER.exception("Planner week copy failed")
            connection.send_error(msg["id"], "write_uncertain", "Reload calendar before retrying")

@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/conflicts",
    vol.Required("entry_id"): cv.string,
    vol.Required("date"): cv.string,
    vol.Required("child_id"): cv.string,
    vol.Required("caregiver_id"): cv.string,
    vol.Optional("time"): cv.string,
    vol.Optional("travel_override"): vol.All(vol.Any(int, float), vol.Range(min=0, max=1440)),
})
@websocket_api.async_response
async def ws_conflicts(hass, connection, msg):
    with measure("websocket.conflicts"):
        try:
            from .models import pickup_time, profile, DAYS
            planner, revision, settings = context(hass, msg)
            authorize(connection, settings)
            child = lookup(settings["children"], msg["child_id"])
            caregiver = lookup(settings["caregivers"], msg["caregiver_id"])
            day = parse_day(msg["date"])
            pickup = msg.get("time") or pickup_time(child, day)
            if not pickup:
                raise CalendarConflict("missing_pickup_time")
            pickup = profile(day.isoformat(), dict.fromkeys(DAYS, pickup))["times"][DAYS[0]]
            values = {}
            for route in settings["routes"]:
                entity = route["sensor"]
                if connection.user.permissions.check_entity(entity, POLICY_READ):
                    state = hass.states.get(entity)
                    if state and state.attributes.get("unit_of_measurement") in ("min", "minutes"):
                        values[entity] = state.state
            events = None
            calendar = caregiver.get("calendar")
            if calendar and connection.user.permissions.check_entity(calendar, POLICY_READ):
                try:
                    events = await planner.calendar.backend.events(calendar, *day_bounds(day, planner.calendar.tz))
                except Exception:
                    _LOGGER.debug("Availability calendar read failed", exc_info=True)
            result = check(settings, caregiver, day, pickup, planner.calendar.tz, events, values,
                           msg.get("travel_override", settings.get("travel_overrides", {}).get(day.isoformat(), {}).get(caregiver["id"])))
            connection.send_result(msg["id"], result)
        except (CalendarConflict, ValidationError, ValueError) as err:
            connection.send_error(msg["id"], str(err), "Planner request rejected")
        except Unauthorized:
            raise
        except Exception:
            _LOGGER.exception("Planner conflict check failed")
            connection.send_error(msg["id"], "read_failed", "Availability read failed")

@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/discover",
})
@websocket_api.async_response
async def ws_discover(hass, connection, msg):
    with measure("websocket.discover"):
        entries = []
        for entry_id, planner in hass.data.get(DOMAIN, {}).get("planners", {}).items():
            _, settings = planner.repository.snapshot()
            try:
                authorize(connection, settings)
            except Unauthorized:
                continue
            entries.append(entry_id)
        connection.send_result(msg["id"], entries)

@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/adopt",
    vol.Required("entry_id"): cv.string,
    vol.Required("revision"): vol.All(int, vol.Range(min=1)),
    vol.Required("date"): cv.string,
    vol.Required("child_id"): cv.string,
    vol.Required("uid"): cv.string,
    vol.Required("expected"): cv.string,
    vol.Required("confirmed"): True,
})
@websocket_api.async_response
async def ws_adopt(hass, connection, msg):
    with measure("websocket.adopt"):
        try:
            planner, revision, settings = context(hass, msg)
            async with planner.repository.locked_snapshot(msg["revision"]) as settings:
                lookup(settings["children"], msg["child_id"])
                authorize(connection, settings, {msg["child_id"]})
                result = await planner.adopt(settings, parse_day(msg["date"]), msg["child_id"],
                                             msg["uid"], msg["expected"])
            connection.send_result(msg["id"], result)
        except (CalendarConflict, ValidationError, ValueError) as err:
            connection.send_error(msg["id"], str(err), "Planner request rejected")
        except Unauthorized:
            raise
        except Exception:
            _LOGGER.exception("Planner adoption failed")
            connection.send_error(msg["id"], "write_uncertain", "Reload calendar before retrying")



@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/availability",
    vol.Required("entry_id"): cv.string,
    vol.Required("monday"): cv.string,
    vol.Required("revision"): vol.All(int, vol.Range(min=1)),
    vol.Required("slots"): vol.All([{
        vol.Required("date"): cv.string,
        vol.Required("time"): cv.string,
    }], vol.Length(max=1000)),
})
@websocket_api.async_response
async def ws_availability(hass, connection, msg):
    """Read each readable availability calendar once, return advisory results only."""
    from .models import profile, DAYS
    with measure("websocket.availability", slots=len(msg["slots"])):
        try:
            planner, revision, settings = context(hass, msg)
            authorize(connection, settings)
            if revision != msg["revision"]:
                raise CalendarConflict("stale_settings")
            monday = parse_day(msg["monday"])
            if monday.weekday() != 0:
                raise CalendarConflict("invalid_monday")
            end = monday + timedelta(days=5)
            tz = planner.calendar.tz
            slots = set()
            for slot in msg["slots"]:
                day = parse_day(slot["date"])
                if not monday <= day < end:
                    raise CalendarConflict("invalid_weekday")
                pickup = profile(day.isoformat(), dict.fromkeys(DAYS, slot["time"]))["times"][DAYS[0]]
                if not pickup:
                    raise CalendarConflict("missing_pickup_time")
                slots.add((day, pickup))
            values = {}
            for route in settings["routes"]:
                entity = route["sensor"]
                if connection.user.permissions.check_entity(entity, POLICY_READ):
                    state = hass.states.get(entity)
                    if state and state.attributes.get("unit_of_measurement") in ("min", "minutes"):
                        values[entity] = state.state
            calendars = {p["calendar"] for p in settings["caregivers"] if p.get("calendar")
                         and connection.user.permissions.check_entity(p["calendar"], POLICY_READ)}
            limit = asyncio.Semaphore(4)
            async def read(entity):
                try:
                    async with limit:
                        return entity, await planner.calendar.backend.events(
                            entity, day_bounds(monday, tz)[0], day_bounds(end, tz)[0])
                except Exception:
                    return entity, None
            snapshots = dict(await asyncio.gather(*(read(entity) for entity in calendars)))
            results = []
            for person in settings["caregivers"]:
                events = snapshots.get(person.get("calendar"))
                for day, pickup in sorted(slots):
                    selected = None
                    if events is not None:
                        try:
                            selected = [event for event in events if overlaps_day(event, *day_bounds(day, tz))]
                        except CalendarConflict:
                            pass
                    result = check(settings, person, day, pickup, tz, selected, values,
                                   settings.get("travel_overrides", {}).get(day.isoformat(), {}).get(person["id"]))
                    result["travel_override"] = settings.get("travel_overrides", {}).get(day.isoformat(), {}).get(person["id"])
                    results.append({"date": day.isoformat(), "time": pickup,
                                    "caregiver_id": person["id"], **result})
            if planner.repository.snapshot()[0] != revision:
                raise CalendarConflict("stale_settings")
            connection.send_result(msg["id"], {"results": results})
        except (CalendarConflict, ValidationError, ValueError) as err:
            connection.send_error(msg["id"], str(err), "Planner request rejected")
        except Unauthorized:
            raise
        except Exception:
            _LOGGER.exception("Planner availability read failed")
            connection.send_error(msg["id"], "read_failed", "Availability read failed")


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/travel_override",
    vol.Required("entry_id"): cv.string,
    vol.Required("revision"): vol.All(int, vol.Range(min=1)),
    vol.Required("date"): cv.string,
    vol.Required("caregiver_id"): cv.string,
    vol.Required("minutes"): vol.Any(None, int, float),
})
@websocket_api.async_response
async def ws_travel_override(hass, connection, msg):
    try:
        # This changes persistent settings, not calendar data.
        if not connection.user.is_admin:
            raise Unauthorized()
        planner, revision, settings = context(hass, msg)
        authorize(connection, settings)
        day = parse_day(msg["date"]).isoformat()
        person = lookup(settings["caregivers"], msg["caregiver_id"])
        overrides = settings.setdefault("travel_overrides", {})
        if msg["minutes"] is None:
            overrides.get(day, {}).pop(person["id"], None)
        else:
            overrides.setdefault(day, {})[person["id"]] = minutes(msg["minutes"])
        revision = await planner.repository.save(settings, msg["revision"])
        connection.send_result(msg["id"], {"revision": revision})
    except (CalendarConflict, ValidationError, ValueError) as err:
        connection.send_error(msg["id"], str(err), "Planner request rejected")
    except Unauthorized:
        raise
    except Exception:
        _LOGGER.exception("Travel override save failed")
        connection.send_error(msg["id"], "storage_failed", "Settings save failed")


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/absence_overview",
    vol.Required("entry_id"): cv.string,
    vol.Required("from"): cv.string,
    vol.Required("to"): cv.string,
})
@websocket_api.async_response
async def ws_absence_overview(hass, connection, msg):
    try:
        from .calendar_adapter import find_owned
        planner, revision, settings = context(hass, msg)
        authorize(connection, settings)
        start, end = date.fromisoformat(msg["from"]), date.fromisoformat(msg["to"])
        if not start <= end or (end-start).days > 365:
            raise CalendarConflict("invalid_range")
        tz = planner.calendar.tz
        results, unavailable = [], []
        for child in settings["children"]:
            try:
                events = await planner.calendar.backend.events(child["calendar"], day_bounds(start, tz)[0], day_bounds(end + timedelta(days=1), tz)[0])
                for event in events:
                    if isinstance(event.start, datetime) or not start <= event.start <= end or event.start.weekday() >= 5:
                        continue
                    same_day = [e for e in events if overlaps_day(e, *day_bounds(event.start, tz))]
                    if len(same_day) == 1 and find_owned(same_day, child["id"], event.start) == event:
                        results.append({"child_id": child["id"], "date": event.start.isoformat(), "summary": event.summary,
                                        "fingerprint": event.fingerprint()})
            except Exception:
                unavailable.append(child["id"])
        connection.send_result(msg["id"], {"revision": revision, "results": results, "unavailable": unavailable})
    except (CalendarConflict, ValidationError, ValueError) as err:
        connection.send_error(msg["id"], str(err), "Planner request rejected")
    except Unauthorized:
        raise
    except Exception:
        _LOGGER.exception("Absence overview failed")
        connection.send_error(msg["id"], "read_failed", "Calendar read failed")
