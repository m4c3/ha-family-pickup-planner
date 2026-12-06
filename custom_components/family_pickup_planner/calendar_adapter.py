"""Calendar boundary for pickup events; no direct CalDAV credentials."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from hashlib import sha256
import json


class CalendarConflict(ValueError):
    """Refuse ambiguous or stale mutations."""


@dataclass(frozen=True)
class Event:
    uid: str | None
    summary: str
    start: date | datetime
    end: date | datetime
    description: str = ""
    location: str = ""
    recurring: bool = False
    busy: bool | None = None

    def fingerprint(self):
        return sha256(json.dumps([self.uid, self.summary, self.start.isoformat(),
                                  self.end.isoformat(), self.description,
                                  self.location, self.recurring]).encode()).hexdigest()


def marker(child_id, day):
    return f"[family_pickup_planner:v1:{child_id}:{day.isoformat()}]"


def find_owned(events, child_id, day):
    token = marker(child_id, day)
    matches = [e for e in events if token in e.description.splitlines()]
    if len(matches) > 1:
        raise CalendarConflict("duplicate_owned_events")
    if matches and (not matches[0].uid or matches[0].recurring):
        raise CalendarConflict("unsupported_event_identity")
    return matches[0] if matches else None


def day_bounds(day, tz):
    return (datetime.combine(day, time.min, tzinfo=tz),
            datetime.combine(day + timedelta(days=1), time.min, tzinfo=tz))


def pickup_payload(child_id, day, caregiver_name, pickup_time, tz, caregiver_id=None):
    start = datetime.combine(day, time.fromisoformat(pickup_time), tzinfo=tz)
    return dict(summary=caregiver_name + " holt ab", dtstart=start,
                dtend=start + timedelta(minutes=5), description=marker(child_id, day) + ("\n[family_pickup_planner:caregiver:" + caregiver_id + "]" if caregiver_id else ""))


def absence_payload(child_id, day, reason, note=""):
    return dict(summary="Keine Betreuung" + (" – " + reason if reason else ""), dtstart=day,
                dtend=day + timedelta(days=1),
                description=marker(child_id, day) + ("\n" + note if note else ""))


