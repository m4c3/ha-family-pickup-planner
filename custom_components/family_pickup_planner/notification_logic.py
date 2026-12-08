"""Pure morning notification composition, independent of HA."""
from datetime import datetime, time
from hashlib import sha256
import json


def messages(settings, day, now, language="en"):
    """Build only due messages; each recipient gets their own assignments."""
    if day["holidays"]:
        return []
    de = language.startswith("de")
    children = {c["id"]: c["name"] for c in settings["children"]}
    pickups = {}
    open_rows = []
    for row in day["children"]:
        name = children[row["child_id"]]
        if row["status"] == "pickup" and row.get("caregiver_id"):
            pickups.setdefault(row["caregiver_id"], []).append((row["actual_time"], name))
        elif row["status"] == "open" and row.get("regular_time"):
            open_rows.append((row["regular_time"], name))
        elif row["status"] in ("unavailable", "unrecognized") or row["status"] == "pickup":
            open_rows.append((row.get("actual_time") or row.get("regular_time") or "?", name))
    def due(value):
        return now.strftime("%H:%M") == value
    def body(rows):
        return "\n".join(f"{time} · {name}" for time, name in sorted(rows))
    results = []
    for person in settings["caregivers"]:
        service = person.get("notify_service")
        rows = pickups.get(person["id"], [])
        if service and rows and due(person.get("notify_time", "07:00")):
            results.append((person["id"], service, "Deine heutigen Abholungen" if de else "Your pickups today", body(rows)))
    service = settings.get("open_notify_service")
    if service and open_rows and due(settings.get("open_notify_time", "07:00")):
        results.append(("__open__", service, "Offene Abholungen" if de else "Unassigned pickups", body(open_rows)))
    return results


def assignments(settings, day, now):
    """Today's upcoming pickups, grouped by caregiver, with stable child IDs."""
    from datetime import time
    result = {}
    if day["holidays"]:
        return result
    for row in day["children"]:
        if row["status"] != "pickup" or not row.get("caregiver_id"):
            continue
        target = datetime.combine(now.date(), time.fromisoformat(row["actual_time"]), tzinfo=now.tzinfo)
        if target >= now:
            result.setdefault(row["caregiver_id"], {})[row["child_id"]] = row["actual_time"]
    return result


def departure_minutes(settings, person, target, events, values):
    """Estimate from the most recent relevant appointment, never guess an unknown route."""
    from .conflict import travel_minutes, FREE, WORK
    override = settings.get("travel_overrides", {}).get(target.date().isoformat(), {}).get(person["id"])
    if override is not None:
        return travel_minutes(settings, None, values, override)
    if not person.get("calendar") or events is None:
        return None
    prior = []
    for event in events:
        if event.busy is False or event.summary.strip().casefold() in FREE:
            continue
        if not isinstance(event.start, datetime) or not isinstance(event.end, datetime):
            if event.busy is True or event.summary.strip().casefold() in WORK:
                return None
            continue
        if event.start.tzinfo is None or event.end.tzinfo is None:
            return None
        if event.start <= target < event.end:
            return None
        if event.end <= target:
            prior.append(event)
    if not prior:
        return settings["home_minutes"]
    latest = max(e.end for e in prior)
    locations = {(e.location or "").strip().casefold() for e in prior if e.end == latest}
    if len(locations) != 1:
        return None
    return travel_minutes(settings, locations.pop(), values)


def departure_due(now, target, minutes):
    from datetime import timedelta
    if minutes is None:
        return False
    departure = target - timedelta(minutes=minutes)
    return departure <= now < min(target + timedelta(seconds=1), departure + timedelta(minutes=2))


def changed_assignments(before, after):
    return {child for child in before.keys() | after.keys() if before.get(child) != after.get(child)}


def change_message(person_id, before, after, children, now, language="en", attempted=None):
    """Compose one message per recipient per observed batch of future changes."""
    de = language.startswith("de")
    groups = {}
    transitions = []
    for child in sorted(changed_assignments(before, after)):
        old, new = before.get(child), after.get(child)
        relevant = new or old
        target = datetime.combine(now.date(), time.fromisoformat(relevant), tzinfo=now.tzinfo)
        if target < now:
            continue
        legacy_key = f"change:{person_id}:{child}:{old}:{new}"
        if attempted and legacy_key in attempted:
            continue
        transitions.append((child, old, new))
        groups.setdefault((old, new), []).append(children.get(child, child))
    if not transitions:
        return None
    lines = []
    for (old, new), names in sorted(groups.items(), key=lambda item: (item[0][1] or item[0][0], item[0][0] or "", item[0][1] or "")):
        label = " & ".join(sorted(names, key=str.casefold))
        if new is None:
            lines.append(f"Die Abholung von {label} um {old} Uhr entfällt für dich." if de else f"You no longer need to pick up {label} at {old}.")
        elif old is None:
            lines.append(f"Du holst heute {label} um {new} Uhr ab." if de else f"You are picking up {label} today at {new}.")
        else:
            lines.append(f"{label}: Abholzeit geändert von {old} auf {new} Uhr." if de else f"{label}: pickup time changed from {old} to {new}.")
    digest = sha256(json.dumps(transitions, separators=(",", ":")).encode()).hexdigest()
    key = f"change-batch:{person_id}:{digest}"
    return key, "Abholplanung geändert" if de else "Pickup changed", "\n".join(lines)


def notification_payload(key, service, title, body, dashboard=None):
    """Prioritize Companion App pushes without expiring non-departure messages."""
    payload = {"title": title, "message": body}
    data = {}
    if dashboard:
        data.update(clickAction=dashboard, url=dashboard)
    if service.startswith("notify.mobile_app_"):
        data["priority"] = "high"
        if key.startswith("departure:"):
            data["ttl"] = 0
    if data:
        payload["data"] = data
    return payload


class CalendarSnapshots:
    """Short-lived calendar reads, independent of the departure check interval."""
    def __init__(self):
        self.scope = None
        self.entries = {}

    def reset_if_changed(self, day, revision):
        scope = (day, revision)
        if scope != self.scope:
            self.scope = scope
            self.entries.clear()

    async def get(self, calendar, now, reader):
        from datetime import timedelta
        if not calendar:
            return None, False
        cached = self.entries.get(calendar)
        if cached is not None and now < cached[0]:
            return cached[1], False
        try:
            events = await reader(calendar)
        except Exception:
            # Never treat a failed refresh as a successfully read empty calendar.
            events = None
        self.entries[calendar] = (now + timedelta(minutes=2), events)
        return events, True
