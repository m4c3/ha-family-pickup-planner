"""Pure configuration validation and booking profile logic."""
from datetime import date, time
from copy import deepcopy
from math import isfinite
from uuid import uuid4
import re

DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday")


class ValidationError(ValueError):
    """Invalid planner configuration."""


def name(value):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 100:
        raise ValidationError("invalid_name")
    return value.strip()


def entity(value, domain):
    if not isinstance(value, str) or not value.startswith(domain + ".") or not value.split(".", 1)[1]:
        raise ValidationError("invalid_entity")
    return value


def minutes(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not 0 <= value <= 1440:
        raise ValidationError("invalid_minutes")
    return value


def profile(start, times):
    try:
        start = date.fromisoformat(start).isoformat()
        normalized = {}
        for day in DAYS:
            raw = times[day]
            if raw in ("", None):
                normalized[day] = None
                continue
            if not isinstance(raw, str):
                raise ValueError
            match = re.fullmatch(r"([0-9]{1,2}):([0-9]{2})(?::00)?", raw)
            if not match:
                raise ValueError
            normalized[day] = time(int(match[1]), int(match[2])).strftime("%H:%M")
        return {"from": start, "times": normalized}
    except (ValueError, KeyError, TypeError) as err:
        raise ValidationError("invalid_profile") from err


def new_id():
    return uuid4().hex


def notification_service(value):
    """Only allow explicit notify actions, not arbitrary services."""
    if value in (None, ""):
        return None
    if not isinstance(value, str) or not re.fullmatch(r"notify\.[a-z0-9_]+", value):
        raise ValidationError("invalid_notification_service")
    if value in ("notify.notify", "notify.send_message", "notify.persistent_notification"):
        raise ValidationError("invalid_notification_service")
    return value


def notification_time(value):
    """Validate a recurring local wall-clock time without timezone conversion."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", value):
        raise ValidationError("invalid_notification_time")
    try:
        time.fromisoformat(value)
    except ValueError as err:
        raise ValidationError("invalid_notification_time") from err
    return value


def validate(settings):
    """Return a normalized independent snapshot; reject ambiguous mappings."""
    data = deepcopy(settings)
    children, caregivers, routes = (data[key] for key in ("children", "caregivers", "routes"))
    if not children or not caregivers:
        raise ValidationError("missing_people")
    for group in (children, caregivers, routes):
        seen_names, seen_ids = set(), set()
        for item in group:
            item["name"] = name(item["name"])
            key = item["name"].casefold()
            if key in seen_names or item["id"] in seen_ids:
                raise ValidationError("duplicate_name")
            seen_names.add(key)
            seen_ids.add(item["id"])
    for item in children + caregivers:
        color = item.get("color") or None
        if color is not None and (not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color)):
            raise ValidationError("invalid_color")
        person = item.get("person_entity") or None
        if person is not None:
            entity(person, "person")
        item.pop("image", None)
        item.update(color=color, person_entity=person)
    pickups = set()
    for child in children:
        # Legacy external pickup calendar IDs are intentionally discarded.
        child["calendar"] = "local_pickup:" + child["id"]
        pickups.add(child["calendar"])
        child["pickup_zone"] = entity(child["pickup_zone"], "zone") if child.get("pickup_zone") else None
        if not isinstance(child.get("profiles"), list):
            raise ValidationError("invalid_profile")
        child["profiles"] = sorted([profile(p["from"], p["times"]) for p in child["profiles"]], key=lambda p:p["from"])
        if len({p["from"] for p in child["profiles"]}) != len(child["profiles"]):
            raise ValidationError("duplicate_profile")
    aliases = {}
    for person in caregivers:
        person["notify_service"] = notification_service(person.get("notify_service"))
        person["notify_time"] = notification_time(person.get("notify_time", "07:00"))
        for flag in ("notify_departure", "notify_changes", "notify_conflicts", "live_travel"):
            person[flag] = person.get(flag, False) is True
        old = person.get("aliases", [])
        if not isinstance(old, list):
            raise ValidationError("invalid_name")
        person["aliases"] = sorted(set(name(x) for x in old) - {person["name"]})
        for label in [person["name"], *person["aliases"]]:
            key = label.casefold()
            if key in aliases and aliases[key] != person["id"]:
                raise ValidationError("duplicate_name")
            aliases[key] = person["id"]
        if person.get("calendar"):
            if entity(person["calendar"], "calendar") in pickups:
                raise ValidationError("duplicate_calendar")
    if data.get("holiday_calendar"):
        if entity(data["holiday_calendar"], "calendar") in pickups:
            raise ValidationError("duplicate_calendar")
    # Prefer the global setting; migrate unanimous legacy route offsets.
    legacy_offsets = [minutes(route["offset"]) for route in routes if "offset" in route]
    legacy_default = legacy_offsets[0] if legacy_offsets and all(v == legacy_offsets[0] for v in legacy_offsets) else 5
    data["travel_offset"] = minutes(data.get("travel_offset", data.get("live_travel_offset", legacy_default)))
    data.pop("live_travel_offset", None)
    for route in routes:
        entity(route["sensor"], "sensor")
        route.pop("offset", None)
    data["home_minutes"] = minutes(data["home_minutes"])
    data["home_location"] = name(data["home_location"])
    if any(r["name"].casefold() == data["home_location"].casefold() for r in routes):
        raise ValidationError("duplicate_name")
    overrides = data.get("travel_overrides", {})
    if not isinstance(overrides, dict):
        raise ValidationError("invalid_minutes")
    normalized = {}
    for day, entries in overrides.items():
        try:
            if date.fromisoformat(day).isoformat() != day or not isinstance(entries, dict):
                raise ValueError
        except (ValueError, TypeError) as err:
            raise ValidationError("invalid_minutes") from err
        for key, value in entries.items():
            if key in {p["id"] for p in caregivers}:
                normalized.setdefault(day, {})[key] = minutes(value)
    data["travel_overrides"] = normalized
    data["open_notify_service"] = notification_service(data.get("open_notify_service"))
    data["open_notify_time"] = notification_time(data.get("open_notify_time", "07:00"))
    path = data.get("notify_dashboard", "") or ""
    if not isinstance(path, str) or (path and not re.fullmatch(r"/[a-zA-Z0-9_/-]+", path)):
        raise ValidationError("invalid_notification_path")
    data["notify_dashboard"] = path
    region = data.get("waze_region", "eu")
    if region not in ("eu", "us", "na", "il", "au"):
        raise ValidationError("invalid_waze_region")
    data["waze_region"] = region
    return data


def caregiver_for_summary(settings, summary):
    matches = [p for p in settings["caregivers"] if summary in {n + " holt ab" for n in [p["name"], *p.get("aliases", [])]}]
    return matches[0]["id"] if len(matches) == 1 else None


def caregiver_for_event(settings, event):
    prefix = "[family_pickup_planner:caregiver:"
    markers = [line[len(prefix):-1] for line in event.description.splitlines()
               if line.startswith(prefix) and line.endswith("]")]
    if markers:
        return markers[0] if len(markers) == 1 and any(p["id"] == markers[0] for p in settings["caregivers"]) else None
    return caregiver_for_summary(settings, event.summary)


def pickup_time(child, day):
    """Return the effective local pickup time, or None."""
    if day.weekday() >= 5:
        return None
    profiles = [p for p in child["profiles"] if p["from"] <= day.isoformat()]
    if not profiles:
        return None
    return max(profiles, key=lambda p: p["from"])["times"][DAYS[day.weekday()]]


def defaults():
    return {"children": [], "caregivers": [], "routes": [], "holiday_calendar": None,
            "home_location": "Homeoffice", "home_minutes": 10}


def color_hex(value):
    """Convert native HA RGB selector output to the existing storage format."""
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 3 or any(type(v) is not int or not 0 <= v <= 255 for v in value):
        raise ValidationError("invalid_color")
    return "#" + "".join(f"{v:02X}" for v in value)


def color_rgb(value):
    """Convert existing stored HEX colors for editing in native forms."""
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValidationError("invalid_color")
    return [int(value[i:i+2], 16) for i in (1, 3, 5)]
