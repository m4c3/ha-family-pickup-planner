"""Pure morning notification composition, independent of HA."""
from datetime import datetime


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
