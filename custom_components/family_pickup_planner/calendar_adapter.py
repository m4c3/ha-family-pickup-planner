"""Calendar boundary for pickup events; no direct CalDAV credentials."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from hashlib import sha256
import json
import asyncio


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


def pickup_payload(child_id, day, caregiver_name, pickup_time, tz):
    start = datetime.combine(day, time.fromisoformat(pickup_time), tzinfo=tz)
    return dict(summary=caregiver_name + " holt ab", dtstart=start,
                dtend=start + timedelta(minutes=5), description=marker(child_id, day))


def absence_payload(child_id, day, reason, note=""):
    return dict(summary="Keine Betreuung – " + reason, dtstart=day,
                dtend=day + timedelta(days=1),
                description=marker(child_id, day) + ("\n" + note if note else ""))


class PickupCalendar:
    """Serialize planner writes, reject ambiguity, verify persisted result."""

    def __init__(self, backend, tz):
        self.backend = backend
        self.tz = tz
        self.lock = asyncio.Lock()

    async def read_day(self, calendar, child_id, day):
        events = await self.backend.events(calendar, *day_bounds(day, self.tz))
        return events, find_owned(events, child_id, day)

    async def change(self, calendar, child_id, day, payload, expected):
        async with self.lock:
            events, current = await self.read_day(calendar, child_id, day)
            if (current.fingerprint() if current else None) != expected:
                raise CalendarConflict("stale_calendar")
            # A dedicated pickup calendar with unrecognized entries needs explicit
            # adoption or manual resolution. Never silently replace those entries.
            if any(e is not current for e in events):
                raise CalendarConflict("unrecognized_calendar_events")
            if payload is not None:
                if marker(child_id, day) not in payload.get("description", "").splitlines():
                    raise CalendarConflict("missing_ownership_marker")
                if current:
                    if (current.summary, current.start, current.end, current.description, current.location) != (
                        payload["summary"], payload["dtstart"], payload["dtend"], payload["description"], payload.get("location", "")
                    ):
                        await self.backend.update(calendar, current.uid, payload)
                else:
                    await self.backend.create(calendar, payload)
            elif current:
                await self.backend.delete(calendar, current.uid)
            _, verified = await self.read_day(calendar, child_id, day)
            if payload is None:
                if verified is not None:
                    raise CalendarConflict("write_not_verified")
            elif verified is None or (verified.summary, verified.start, verified.end, verified.description, verified.location) != (
                payload["summary"], payload["dtstart"], payload["dtend"], payload["description"], payload.get("location", "")
            ):
                raise CalendarConflict("write_not_verified")
            return verified
