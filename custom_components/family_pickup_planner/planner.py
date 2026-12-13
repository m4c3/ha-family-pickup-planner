"""Server-side planner operations; client never supplies calendar IDs or payloads."""
from datetime import date, datetime, timedelta
import asyncio
from .diagnostics import measure
from .calendar_adapter import CalendarConflict, pickup_payload, absence_payload, day_bounds, find_owned
from .models import pickup_time, profile, DAYS, caregiver_for_event


def lookup(items, key):
    for item in items:
        if item["id"] == key:
            return item
    raise CalendarConflict("unknown_id")


def parse_day(value):
    try:
        day = date.fromisoformat(value)
        if value != day.isoformat() or day.weekday() >= 5:
            raise ValueError
        return day
    except (ValueError, TypeError) as err:
        raise CalendarConflict("invalid_weekday") from err


def overlaps_day(event, start, end):
    """Match calendar range semantics, including exclusive all-day ends."""
    if isinstance(event.start, datetime) and isinstance(event.end, datetime):
        if event.start.tzinfo is None or event.end.tzinfo is None:
            raise CalendarConflict("invalid_event_timezone")
        return event.start < end and event.end > start
    if not isinstance(event.start, datetime) and not isinstance(event.end, datetime):
        return event.start < end.date() and event.end > start.date()
    raise CalendarConflict("invalid_event_dates")


class Planner:
    def __init__(self, repository, calendar):
        self.repository = repository
        self.calendar = calendar

    async def holidays(self, settings, start, end):
        from .calendar_adapter import day_bounds
        entity = settings.get("holiday_calendar")
        if not entity:
            return {}
        tz = self.calendar.tz
        events = await self.calendar.backend.events(entity, day_bounds(start, tz)[0], day_bounds(end, tz)[0])
        result = {}
        for event in events:
            if isinstance(event.start, datetime) or isinstance(event.end, datetime):
                continue
            day = max(start, event.start)
            while day < min(end, event.end):
                result.setdefault(day, []).append(event.summary)
                day += timedelta(days=1)
        return result

    async def week(self, settings, monday):
        if monday.weekday() != 0:
            raise CalendarConflict("invalid_monday")
        holidays = await self.holidays(settings, monday, monday + timedelta(days=5))
        # Read each dedicated calendar once per week. Keep snapshots local to
        # this request; mutation preflight and verification still read fresh.
        snapshots = {}
        limit = asyncio.Semaphore(4)
        async def read_week(child):
            try:
                async with limit:
                    snapshots[child["id"]] = await self.calendar.backend.events(
                        child["calendar"], day_bounds(monday, self.calendar.tz)[0],
                        day_bounds(monday + timedelta(days=5), self.calendar.tz)[0])
            except Exception:
                snapshots[child["id"]] = None
        await asyncio.gather(*(read_week(child) for child in settings["children"]))
        return [self._day_row(settings, monday + timedelta(days=offset), holidays, snapshots)
                for offset in range(5)]

    def _day_row(self, settings, day, holidays, snapshots):
        children = []
        for child in settings["children"]:
            row = {"child_id": child["id"], "regular_time": pickup_time(child, day),
                   "status": "open", "fingerprint": None, "event": None,
                   "profile_configured": any(p["from"] <= day.isoformat() for p in child["profiles"])}
            try:
                snapshot = snapshots[child["id"]]
                if snapshot is None:
                    raise CalendarConflict("calendar_unavailable")
                start, end = day_bounds(day, self.calendar.tz)
                events = [event for event in snapshot if overlaps_day(event, start, end)]
                current = find_owned(events, child["id"], day)
                if any(e is not current for e in events):
                    row["status"] = "unrecognized"
                if current:
                    row["fingerprint"] = current.fingerprint()
                    row["event"] = {"summary": current.summary, "start": current.start.isoformat(),
                                    "end": current.end.isoformat()}
                    if row["status"] != "unrecognized":
                        row["status"] = "pickup" if isinstance(current.start, datetime) else "absence"
                        if row["status"] == "pickup":
                            row["caregiver_id"] = caregiver_for_event(settings, current)
                            actual = current.start.astimezone(self.calendar.tz).strftime("%H:%M")
                            row["actual_time"] = actual
                            row["differs_from_profile"] = actual != row["regular_time"]
                            row["intentional_override"] = "[family_pickup_planner:time_override]" in current.description.splitlines()
            except Exception:
                row["status"] = "unavailable"
            children.append(row)

        return {"date": day.isoformat(), "holidays": holidays.get(day, []), "children": children}

    async def day(self, settings, day, holidays=None):
        """Read one day, using a supplied successful holiday snapshot if available."""
        if holidays is None:
            holidays = await self.holidays(settings, day, day + timedelta(days=1))
        snapshots = {}
        for child in settings["children"]:
            try:
                snapshots[child["id"]] = await self.calendar.backend.events(
                    child["calendar"], *day_bounds(day, self.calendar.tz))
            except Exception:
                snapshots[child["id"]] = None
        return self._day_row(settings, day, holidays, snapshots)

    async def absence_targets(self, settings, start, end, child_ids):
        """Collect fresh range fingerprints in one bounded, read-only request."""
        if start > end or (end - start).days > 365:
            raise CalendarConflict("invalid_range")
        if not child_ids or len(set(child_ids)) != len(child_ids):
            raise CalendarConflict("invalid_absence_target")
        children = [lookup(settings["children"], key) for key in child_ids]
        holidays = await self.holidays(settings, start, end + timedelta(days=1))
        scoped = {**settings, "children": children}
        snapshots = {}
        for child in children:
            snapshots[child["id"]] = await self.calendar.backend.events(
                child["calendar"], day_bounds(start, self.calendar.tz)[0],
                day_bounds(end + timedelta(days=1), self.calendar.tz)[0])
        targets = []
        for offset in range((end - start).days + 1):
            day = start + timedelta(days=offset)
            if day.weekday() >= 5 or day in holidays:
                continue
            for row in self._day_row(scoped, day, holidays, snapshots)["children"]:
                if row["status"] not in ("open", "pickup", "absence"):
                    raise CalendarConflict("calendar_unavailable")
                targets.append({"child_id": row["child_id"], "date": day.isoformat(),
                                "expected": row["fingerprint"]})
                if len(targets) > 1000:
                    raise CalendarConflict("invalid_absence_target")
        return targets

    async def assign(self, settings, day, assignments):
        with measure("planner.holidays"):
            holidays = await self.holidays(settings, day, day + timedelta(days=1))
        if holidays.get(day):
            raise CalendarConflict("holiday")
        if not assignments or len(assignments) > len(settings["children"]):
            raise CalendarConflict("invalid_assignments")
        changes = []
        for item in assignments:
            child = lookup(settings["children"], item["child_id"])
            person_id = item.get("caregiver_id")
            payload = None
            if person_id is not None:
                person = lookup(settings["caregivers"], person_id)
                pickup = item.get("time") or pickup_time(child, day)
                if not pickup:
                    raise CalendarConflict("missing_pickup_time")
                pickup = profile(day.isoformat(), dict.fromkeys(DAYS, pickup))["times"][DAYS[0]]
                payload = pickup_payload(child["id"], day, person["name"], pickup, self.calendar.tz, person["id"])
                if item.get("intentional_override") and pickup != pickup_time(child, day):
                    payload["description"] += "\n[family_pickup_planner:time_override]"
            changes.append(dict(calendar=child["calendar"], child_id=child["id"], day=day,
                                payload=payload, expected=item["expected"], protect_absence=True))
        # Absence protection is checked in group preflight and again immediately before mutation.
        # Validate the resulting day, including untouched siblings. Never silently
        # change another child's assignment.
        proposed = {c["child_id"]: c for c in changes}
        by_time = {}
        for child in settings["children"]:
            change = proposed.get(child["id"])
            if change is not None:
                payload = change["payload"]
                if payload is None:
                    continue
                start = payload["dtstart"]
                person_id = caregiver_for_event(settings, type("Payload", (), {"description": payload["description"], "summary": payload["summary"]})())
            else:
                events, current = await self.calendar.read_day(child["calendar"], child["id"], day)
                if any(e is not current for e in events):
                    raise CalendarConflict("unrecognized_calendar_events")
                if current is None or not isinstance(current.start, datetime):
                    continue
                start, person_id = current.start, caregiver_for_event(settings, current)
            key = start.astimezone(self.calendar.tz).strftime("%H:%M")
            by_time.setdefault(key, set()).add(person_id or "unknown:" + child["id"])
        if any(len(people) > 1 for people in by_time.values()):
            raise CalendarConflict("incompatible_assignments")
        return await self.calendar.change_group(changes)

    async def absence_range(self, settings, start, end, targets, reason=None, note=""):
        """Set or explicitly remove absences, with complete preflight tokens."""
        if start > end or (end - start).days > 365:
            raise CalendarConflict("invalid_range")
        if reason is not None and (len(reason) > 100 or "\n" in reason or "\r" in reason):
            raise CalendarConflict("invalid_reason")
        if len(note) > 2000 or "[family_pickup_planner:" in note:
            raise CalendarConflict("invalid_note")
        holidays = await self.holidays(settings, start, end + timedelta(days=1))
        changes = []
        seen = set()
        for target in targets:
            child = lookup(settings["children"], target["child_id"])
            day = parse_day(target["date"])
            key = (child["id"], day)
            if key in seen or not start <= day <= end or day in holidays:
                raise CalendarConflict("invalid_absence_target")
            seen.add(key)
            _, current = await self.calendar.read_day(child["calendar"], child["id"], day)
            if reason is None:
                if not current or isinstance(current.start, datetime):
                    raise CalendarConflict("not_an_absence")
                payload = None
            else:
                payload = absence_payload(child["id"], day, reason.strip(), note)
            changes.append(dict(calendar=child["calendar"], child_id=child["id"],
                                day=day, payload=payload, expected=target["expected"]))
        if not changes or len(changes) > 1000:
            raise CalendarConflict("invalid_absence_target")
        # For setting a range, require every eligible weekday for each selected child.
        if reason is not None:
            eligible = {start + timedelta(days=i) for i in range((end-start).days+1)
                        if (start + timedelta(days=i)).weekday() < 5
                        and start + timedelta(days=i) not in holidays}
            if seen != {(child_id, day) for child_id in {k[0] for k in seen} for day in eligible}:
                raise CalendarConflict("incomplete_absence_range")
        return await self.calendar.change_group(changes)

    async def copy_week(self, settings, monday, targets):
        """Copy caregivers only; preserve target absences and use current profiles."""
        previous, current = await asyncio.gather(
            self.week(settings, monday - timedelta(days=7)), self.week(settings, monday))
        tokens = {(t["date"], t["child_id"]): t["expected"] for t in targets}
        if len(tokens) != len(targets):
            raise CalendarConflict("duplicate_group_target")
        required = {(d["date"], r["child_id"]) for d in current for r in d["children"]}
        if tokens.keys() != required:
            raise CalendarConflict("incomplete_copy_targets")
        changes, skipped = [], []
        for before, after in zip(previous, current, strict=True):
            day = date.fromisoformat(after["date"])
            if after["holidays"]:
                continue
            candidates = []
            for old, new in zip(before["children"], after["children"], strict=True):
                child_id = new["child_id"]
                if tokens[(after["date"], child_id)] != new["fingerprint"]:
                    raise CalendarConflict("stale_calendar")
                if new["status"] == "absence" or not new["regular_time"]:
                    continue
                if new["status"] not in ("open", "pickup") or old["status"] not in ("open", "pickup", "absence"):
                    raise CalendarConflict("copy_calendar_unavailable")
                person = old.get("caregiver_id") if old["status"] == "pickup" and not before["holidays"] else None
                if old["status"] == "pickup" and not person and not before["holidays"]:
                    raise CalendarConflict("unknown_caregiver")
                candidates.append((new, person))
            # Equal pickup times require one shared assignment; do not guess.
            by_time = {}
            for row, person in candidates:
                by_time.setdefault(row["regular_time"], set()).add(person)
            for row, person in candidates:
                child = lookup(settings["children"], row["child_id"])
                if len(by_time[row["regular_time"]]) > 1:
                    skipped.append({"date": after["date"], "child_id": child["id"], "reason": "incompatible_assignments"})
                    continue
                payload = None
                if person:
                    caregiver = lookup(settings["caregivers"], person)
                    payload = pickup_payload(child["id"], day, caregiver["name"], row["regular_time"], self.calendar.tz, caregiver["id"])
                changes.append(dict(calendar=child["calendar"], child_id=child["id"], day=day,
                                    payload=payload, expected=row["fingerprint"]))
        with measure("planner.copy_week.write", targets=len(changes), skipped=len(skipped)):
            results = await self.calendar.change_group(changes) if changes else []
        return {"results": results, "skipped": skipped}

