"""Read-only calendar presentation, independent of stored pickup records."""
from datetime import datetime
from hashlib import sha256
import json

from .calendar_adapter import Event
from .models import caregiver_for_event


def project_events(settings, child_events):
    """Combine confirmed pickups with identical caregiver and time bounds."""
    people = {person["id"]: person["name"] for person in settings["caregivers"]}
    groups = {}
    result = []
    for child, event in child_events:
        caregiver = caregiver_for_event(settings, event) if isinstance(event.start, datetime) else None
        if caregiver is None:
            summary = event.summary
            if not isinstance(event.start, datetime) and summary.startswith("Keine Betreuung"):
                summary = "Betreuung entfällt" + summary[len("Keine Betreuung"):]
            result.append(Event(event.uid, child["name"] + " · " + summary, event.start, event.end))
            continue
        key = (caregiver, event.start.isoformat(), event.end.isoformat())
        groups.setdefault(key, []).append((child, event))

    for (caregiver, _, _), members in groups.items():
        names = " & ".join(dict.fromkeys(child["name"] for child, _ in members))
        first = members[0][1]
        # Single-event IDs remain unchanged; combined IDs are deterministic.
        uid = first.uid if len(members) == 1 else "pickup-group-" + sha256(
            json.dumps(sorted((child["id"], event.uid or "") for child, event in members)).encode()
        ).hexdigest()
        result.append(Event(uid, f"{people[caregiver]} holt {names} ab", first.start, first.end))
    return sorted(result, key=lambda event: (event.start.isoformat(), event.summary))
