"""Advisory availability checks; successfully read calendars are assumed free unless conflicts are found."""
from datetime import datetime, time, timedelta
from math import isfinite
import logging

_LOGGER = logging.getLogger(__name__)

WORK = {"arbeit", "work"}
FREE = {"urlaub", "frei", "vacation", "day off"}


def travel_minutes(settings, location, sensor_values, override=None):
    if override is not None:
        result = override if isinstance(override, (int, float)) and not isinstance(override, bool) and isfinite(override) and 0 <= override <= 1440 else None
        _LOGGER.debug("Travel source=manual total_min=%s", result)
        return result
    location = (location or settings["home_location"]).strip().casefold()
    if location == settings["home_location"].casefold():
        _LOGGER.debug("Travel source=home total_min=%s", settings["home_minutes"])
        return settings["home_minutes"]
    route = next((r for r in settings["routes"] if r["name"].casefold() == location), None)
    if not route:
        _LOGGER.debug("Travel source=unknown_route total_min=None")
        return None
    offset = settings.get("travel_offset", 5)
    value = sensor_values.get(route["sensor"])
    if value is None:
        _LOGGER.debug("Travel source=sensor sensor=%s reading=unavailable offset_min=%s total_min=None", route["sensor"], offset)
        return None
    try:
        number = float(value)
        total = number + offset
        result = total if isfinite(number) and number >= 0 and total <= 1440 else None
        _LOGGER.debug("Travel source=sensor sensor=%s reading_min=%s offset_min=%s total_min=%s", route["sensor"], number, offset, result)
        return result
    except (TypeError, ValueError):
        _LOGGER.debug("Travel source=sensor sensor=%s reading=invalid total_min=None", route["sensor"])
        return None


def check(settings, caregiver, day, pickup, tz, events, sensor_values, override=None):
    """Return machine-readable warnings without exposing private event titles."""
    _LOGGER.debug("Availability check day=%s pickup=%s caregiver_id=%s", day, pickup, caregiver.get("id"))
    if not caregiver.get("calendar"):
        _LOGGER.debug("Availability result=not_configured")
        return {"status": "not_configured", "warnings": []}
    if events is None:
        _LOGGER.debug("Availability result=unknown reason=calendar_unavailable")
        return {"status": "unknown", "warnings": [{"code": "calendar_unavailable"}]}
    target = datetime.combine(day, time.fromisoformat(pickup), tzinfo=tz)
    finish = target + timedelta(minutes=5)
    warnings = []
    def warn(code, **details):
        item = {"code": code, **details}
        if item not in warnings:
            warnings.append(item)
    for event in events:
        title = event.summary.strip().casefold()
        is_work = title in WORK
        free_day = title in FREE
        if not isinstance(event.start, datetime) or not isinstance(event.end, datetime):
            if free_day or event.busy is False:
                continue
            elif is_work or event.busy is True:
                warn("all_day_busy")
            elif event.busy is None:
                warn("all_day_availability_unknown")
            continue
        if event.start.tzinfo is None or event.end.tzinfo is None:
            warn("invalid_event_timezone")
            continue
        if free_day:
            continue
        if event.busy is False:
            continue
        if is_work:
            if event.start >= finish:
                continue
            minutes = travel_minutes(settings, event.location, sensor_values, override)
            _LOGGER.debug("Travel calculation type=work end=%s pickup=%s travel_min=%s arrival=%s slack_min=%s", event.end.astimezone(tz).isoformat(), target.isoformat(), minutes, (event.end + timedelta(minutes=minutes)).astimezone(tz).isoformat() if minutes is not None else None, (target - event.end).total_seconds() / 60 - minutes if minutes is not None else None)
            if event.start < finish and event.end > target:
                warn("work_overlap", end=event.end.astimezone(tz).isoformat())
            elif minutes is None:
                # Unknown route is advisory, never silently zero.
                warn("travel_unknown")
            elif event.end + timedelta(minutes=minutes) > target:
                warn("travel_conflict", arrival=(event.end + timedelta(minutes=minutes)).astimezone(tz).isoformat(),
                     minutes=minutes)
        else:
            if event.start < finish and event.end > target:
                warn("appointment_overlap")
            elif event.end <= target:
                minutes = travel_minutes(settings, event.location, sensor_values, override)
                _LOGGER.debug("Travel calculation type=appointment end=%s pickup=%s travel_min=%s arrival=%s slack_min=%s", event.end.astimezone(tz).isoformat(), target.isoformat(), minutes, (event.end + timedelta(minutes=minutes)).astimezone(tz).isoformat() if minutes is not None else None, (target - event.end).total_seconds() / 60 - minutes if minutes is not None else None)
                if minutes is None:
                    warn("travel_unknown")
                elif event.end + timedelta(minutes=minutes) > target:
                    warn("appointment_travel_conflict", minutes=minutes)
    hard = {"all_day_busy", "work_overlap", "travel_conflict", "appointment_overlap", "appointment_travel_conflict"}
    status = "conflict" if any(w["code"] in hard for w in warnings) else "unknown" if warnings else "clear"
    _LOGGER.debug("Availability result=%s day=%s pickup=%s caregiver_id=%s warning_codes=%s", status, day, pickup, caregiver.get("id"), [w["code"] for w in warnings])
    return {"status": status, "warnings": warnings}
