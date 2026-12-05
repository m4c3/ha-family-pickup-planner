"""Advisory availability checks; absence of evidence is not availability."""
from datetime import datetime, time, timedelta
from math import isfinite

WORK = {"arbeit", "work"}
FREE = {"urlaub", "frei", "vacation", "day off"}


def travel_minutes(settings, location, sensor_values, override=None):
    if override is not None:
        return override if isinstance(override, (int, float)) and not isinstance(override, bool) and isfinite(override) and 0 <= override <= 1440 else None
    location = (location or settings["home_location"]).strip().casefold()
    if location == settings["home_location"].casefold():
        return settings["home_minutes"]
    route = next((r for r in settings["routes"] if r["name"].casefold() == location), None)
    if not route:
        return None
    value = sensor_values.get(route["sensor"])
    if value is None:
        return None
    try:
        number = float(value)
        total = number + route["offset"]
        return total if isfinite(number) and number >= 0 and total <= 1440 else None
    except (TypeError, ValueError):
        return None


def check(settings, caregiver, day, pickup, tz, events, sensor_values, override=None):
    """Return machine-readable warnings without exposing private event titles."""
    if not caregiver.get("calendar"):
        return {"status": "not_configured", "warnings": []}
    if events is None:
        return {"status": "unknown", "warnings": [{"code": "calendar_unavailable"}]}
    target = datetime.combine(day, time.fromisoformat(pickup), tzinfo=tz)
    finish = target + timedelta(minutes=5)
    warnings = []
    availability_known = False
    def warn(code, **details):
        item = {"code": code, **details}
        if item not in warnings:
            warnings.append(item)
    for event in events:
        title = event.summary.strip().casefold()
        is_work = title in WORK
        free_day = title in FREE
        if not isinstance(event.start, datetime) or not isinstance(event.end, datetime):
            if free_day:
                availability_known = True
            elif is_work or event.busy is True:
                warn("all_day_busy")
            elif event.busy is None:
                warn("all_day_availability_unknown")
            continue
        if event.start.tzinfo is None or event.end.tzinfo is None:
            warn("invalid_event_timezone")
            continue
        if free_day:
            if event.start <= target < event.end:
                availability_known = True
            continue
        if event.busy is False:
            continue
        if is_work:
            availability_known = True
            if event.start >= finish:
                continue
            minutes = travel_minutes(settings, event.location, sensor_values, override)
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
                minutes = travel_minutes(settings, event.location, sensor_values, override) if event.location else settings["home_minutes"]
                if minutes is not None and event.end + timedelta(minutes=minutes) > target:
                    warn("appointment_travel_conflict", minutes=minutes)
    if not availability_known:
        warn("work_availability_unknown")
    hard = {"all_day_busy", "work_overlap", "travel_conflict", "appointment_overlap", "appointment_travel_conflict"}
    return {"status": "conflict" if any(w["code"] in hard for w in warnings) else "unknown" if warnings else "clear",
            "warnings": warnings}
