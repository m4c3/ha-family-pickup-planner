"""Calendar boundary for pickup events; no direct CalDAV credentials."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from hashlib import sha256
import json
import asyncio
from .diagnostics import measure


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


def pickup_payload(child_id, day, caregiver_name, pickup_time, tz):
    start = datetime.combine(day, time.fromisoformat(pickup_time), tzinfo=tz)
    return dict(summary=caregiver_name + " holt ab", dtstart=start,
                dtend=start + timedelta(minutes=5), description=marker(child_id, day))


def absence_payload(child_id, day, reason, note=""):
    return dict(summary="Keine Betreuung" + (" – " + reason if reason else ""), dtstart=day,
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
            return await self._change_locked(calendar, child_id, day, payload, expected)

    async def _change_locked(self, calendar, child_id, day, payload, expected, protect_absence=False):
        events, current = await self.read_day(calendar, child_id, day)
        if (current.fingerprint() if current else None) != expected:
            raise CalendarConflict("stale_calendar")
        if protect_absence and current and not isinstance(current.start, datetime):
            raise CalendarConflict("absence_requires_explicit_removal")
        # A dedicated pickup calendar with unrecognized entries needs explicit
        # adoption or manual resolution. Never silently replace those entries.
        if any(e is not current for e in events):
            raise CalendarConflict("unrecognized_calendar_events")
        if payload is not None:
            if marker(child_id, day) not in payload.get("description", "").splitlines():
                raise CalendarConflict("missing_ownership_marker")
            if current:
                if (current.summary, current.start, current.end, current.description, current.location) == (
                    payload["summary"], payload["dtstart"], payload["dtend"], payload["description"], payload.get("location", "")
                ):
                    return current  # Fresh read confirms no mutation is needed.
                await self.backend.update(calendar, current.uid, payload)
            else:
                await self.backend.create(calendar, payload)
        elif current:
            await self.backend.delete(calendar, current.uid)
        else:
            return None  # Fresh read already confirms the desired empty state.
        with measure('calendar.verify'):
            _, verified = await self.read_day(calendar, child_id, day)
        if payload is None:
            if verified is not None:
                raise CalendarConflict("write_not_verified")
        elif verified is None or (verified.summary, verified.start, verified.end, verified.description, verified.location) != (
            payload["summary"], payload["dtstart"], payload["dtend"], payload["description"], payload.get("location", "")
        ):
            raise CalendarConflict("write_not_verified")
        return verified

    async def adopt(self, calendar, child_id, day, uid, expected, allowed_summaries):
        """Explicitly adopt a single recognized legacy event, retaining its text."""
        async with self.lock:
            events, current = await self.read_day(calendar, child_id, day)
            if current or len(events) != 1:
                raise CalendarConflict("ambiguous_legacy_event")
            event = events[0]
            if (not uid or event.uid != uid or event.fingerprint() != expected
                    or event.recurring or event.summary not in allowed_summaries
                    or "[family_pickup_planner:" in event.description):
                raise CalendarConflict("invalid_legacy_event")
            # Restrict adoption to timed five-minute pickup entries on this date.
            if (not isinstance(event.start, datetime) or not isinstance(event.end, datetime)
                    or event.start.tzinfo is None or event.end.tzinfo is None
                    or event.start.astimezone(self.tz).date() != day
                    or event.end - event.start != timedelta(minutes=5)):
                raise CalendarConflict("invalid_legacy_event")
            payload = dict(summary=event.summary, dtstart=event.start, dtend=event.end,
                           description=(event.description + "\n" if event.description else "")
                           + marker(child_id, day), location=event.location)
            await self.backend.update(calendar, uid, payload)
            _, verified = await self.read_day(calendar, child_id, day)
            if (verified is None or verified.uid != uid
                    or (verified.summary, verified.start, verified.end, verified.description, verified.location)
                    != (payload["summary"], payload["dtstart"], payload["dtend"], payload["description"], payload["location"])):
                raise CalendarConflict("write_not_verified")
            return verified

    async def change_group(self, changes):
        """Preflight every calendar, then report partial/uncertain writes explicitly.

        No automatic rollback: external changes may have happened in the meantime.
        """
        async with self.lock:
            keys = [(c["calendar"], c["day"]) for c in changes]
            if len(keys) != len(set(keys)):
                raise CalendarConflict("duplicate_group_target")
            # Bounded parallel reads of independent calendars/days; no writes
            # start until every preflight succeeds. Write only after the complete preflight.
            limit = asyncio.Semaphore(4)
            async def preflight(c):
                async with limit:
                    events, current = await self.read_day(c["calendar"], c["child_id"], c["day"])
                if c.get("protect_absence") and current and not isinstance(current.start, datetime):
                    raise CalendarConflict("absence_requires_explicit_removal")
                if (current.fingerprint() if current else None) != c["expected"]:
                    raise CalendarConflict("stale_calendar")
                if any(e is not current for e in events):
                    raise CalendarConflict("unrecognized_calendar_events")
                if c["payload"] is not None and marker(c["child_id"], c["day"]) not in c["payload"].get("description", "").splitlines():
                    raise CalendarConflict("missing_ownership_marker")
            with measure('calendar.preflight', targets=len(changes)):
                checks = await asyncio.gather(*(preflight(c) for c in changes), return_exceptions=True)
            for outcome in checks:
                if isinstance(outcome, BaseException):
                    raise outcome
            # Independent calendars may progress concurrently. Within one
            # calendar, stop on the first uncertain result. Already running
            # independent groups cannot be rolled back safely.
            groups = {}
            for index, change in enumerate(changes):
                groups.setdefault(change["calendar"], []).append((index, change))
            results = [None] * len(changes)

            async def write_calendar(group):
                failed = False
                async with limit:
                    for index, change in group:
                        result = {"calendar": change["calendar"],
                                  "date": change["day"].isoformat(),
                                  "child_id": change["child_id"]}
                        if failed:
                            result["status"] = "not_attempted"
                        else:
                            try:
                                event = await self._change_locked(**change)
                                result.update(status="verified",
                                              fingerprint=event.fingerprint() if event else None)
                            except Exception:
                                failed = True
                                result["status"] = "uncertain"
                        results[index] = result

            with measure("calendar.group_write", targets=len(changes), calendars=len(groups)):
                await asyncio.gather(*(write_calendar(group) for group in groups.values()))
            return results
