"""Opt-in daily HA notify actions, with persistent once-per-day suppression."""
import asyncio
import logging
from datetime import datetime, time, timedelta
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util
from .notification_logic import messages, assignments, departure_minutes, departure_due, changed_assignments
from .calendar_adapter import day_bounds
from .conflict import check
from .live_travel import LiveTravel

_LOGGER = logging.getLogger(__name__)


class MorningNotifications:
    def __init__(self, hass, planner, store):
        self.hass, self.planner, self.store = hass, planner, store
        self.sent = {}
        self.observed = {}
        self.observed_day = None
        self.next_check = None
        self.live = LiveTravel(hass)
        self.lock = asyncio.Lock()
        self.cancel = None

    async def start(self):
        self.sent = (await self.store.async_load() or {}).get("sent", {})
        self.cancel = async_track_time_interval(self.hass, self.tick, timedelta(seconds=30))
        _LOGGER.debug("[NOTIFY] Scheduler started interval=30s stored_attempts=%d", len(self.sent))

    def stop(self):
        if self.cancel:
            self.cancel()
            self.cancel = None
            _LOGGER.debug("[NOTIFY] Scheduler stopped")

    async def tick(self, _now):
        if self.lock.locked():
            _LOGGER.debug("[NOTIFY] Tick skipped: previous tick still running")
            return
        async with self.lock:
            now = dt_util.now()
            if now.weekday() >= 5:
                _LOGGER.debug("[NOTIFY] Tick at %s skipped: weekend", now.isoformat())
                return
            revision, settings = self.planner.repository.snapshot()
            minute = now.strftime("%H:%M")
            advanced = any(p.get('notify_service') and any(p.get(flag) for flag in ('notify_departure', 'notify_changes', 'notify_conflicts')) for p in settings['caregivers'])
            morning_due = any(p.get("notify_service") and p.get("notify_time") == minute for p in settings["caregivers"]) or (settings.get("open_notify_service") and settings.get("open_notify_time") == minute)
            _LOGGER.debug("[NOTIFY] Tick local=%s revision=%s morning_due=%s advanced=%s", now.isoformat(), revision, bool(morning_due), advanced)
            for person in settings["caregivers"]:
                _LOGGER.debug("[NOTIFY] Recipient id=%s service=%s scheduled=%s departure=%s changes=%s conflicts=%s live=%s", person["id"], person.get("notify_service"), person.get("notify_time"), person.get("notify_departure"), person.get("notify_changes"), person.get("notify_conflicts"), person.get("live_travel"))
            _LOGGER.debug("[NOTIFY] Open pickups service=%s scheduled=%s", settings.get("open_notify_service"), settings.get("open_notify_time"))
            if not morning_due and not advanced:
                return
            today = now.date().isoformat()
            try:
                week = await self.planner.week(settings, now.date() - timedelta(days=now.weekday()))
            except Exception as err:
                _LOGGER.debug("[NOTIFY] Plan read failed error_type=%s", type(err).__name__)
                _LOGGER.warning("Morning pickup notifications skipped: plan unavailable")
                return
            if revision != self.planner.repository.snapshot()[0]:
                _LOGGER.debug("[NOTIFY] Tick skipped: settings revision changed")
                return
            day = week[now.weekday()]
            _LOGGER.debug("[NOTIFY] Today holiday=%s rows=%s", bool(day["holidays"]), [(row["status"], row.get("caregiver_id"), row.get("actual_time"), row.get("regular_time")) for row in day["children"]])
            due_messages = messages(settings, day, now, self.hass.config.language)
            _LOGGER.debug("[NOTIFY] Morning messages due=%d", len(due_messages))
            for key, service, title, body in due_messages:
                await self.send(key, service, title, body, today, settings)
            if advanced:
                await self.advanced(settings, revision, day, now)

    async def send(self, key, service, title, body, today, settings):
        if self.sent.get(key) == today:
            _LOGGER.debug("[NOTIFY] Suppressed duplicate key=%s date=%s", key, today)
            return
        domain, action = service.split(".", 1)
        if domain != "notify" or not self.hass.services.has_service(domain, action):
            _LOGGER.debug("[NOTIFY] Action unavailable key=%s service=%s", key, service)
            _LOGGER.warning("Configured pickup notification action unavailable")
            return
        updated = {k:v for k,v in self.sent.items() if v == today}
        updated[key] = today
        stage = "store_attempt"
        try:
            _LOGGER.debug("[NOTIFY] Attempt key=%s service=%s date=%s", key, service, today)
            result = await self.store.async_save({"sent": updated})
            if result is False:
                raise OSError("storage_failed")
            self.sent = updated
            payload = {"title": title, "message": body}
            path = settings.get("notify_dashboard")
            if path:
                payload["data"] = {"clickAction": path, "url": path}
            stage = "service_call"
            await self.hass.services.async_call(domain, action, payload, blocking=True)
            _LOGGER.debug("[NOTIFY] Action completed key=%s service=%s (device delivery not confirmed)", key, service)
        except Exception as err:
            _LOGGER.debug("[NOTIFY] Attempt failed key=%s service=%s stage=%s error_type=%s", key, service, stage, type(err).__name__)
            _LOGGER.warning("Pickup notification attempt failed", exc_info=False)

    async def advanced(self, settings, revision, day, now):
        today = now.date().isoformat()
        de = self.hass.config.language.startswith("de")
        children = {c["id"]: c["name"] for c in settings["children"]}
        child_settings = {c["id"]: c for c in settings["children"]}
        current = assignments(settings, day, now)
        # Compare today's full assignments for change detection, not a sliding
        # list of future pickups that would falsely report completed pickups.
        full = assignments(settings, day, now.replace(hour=0, minute=0, second=0, microsecond=0))
        previous = self.observed if self.observed_day == today else None
        self.observed, self.observed_day = full, today
        values = {}
        for route in settings["routes"]:
            state = self.hass.states.get(route["sensor"])
            if state and state.attributes.get("unit_of_measurement") in ("min", "minutes"):
                values[route["sensor"]] = state.state
        # Limit remote availability checks to once per two minutes.
        check_due = self.next_check is None or now >= self.next_check
        if check_due:
            self.next_check = now + timedelta(minutes=2)
        _LOGGER.debug("[NOTIFY] Advanced check_due=%s recipients_with_upcoming_pickups=%d", check_due, len(current))
        snapshots = {}
        for person in settings["caregivers"]:
            pid = person["id"]
            service = person.get("notify_service")
            if not service:
                continue
            rows = current.get(pid, {})
            if previous is not None and person.get("notify_changes"):
                old, new = previous.get(pid, {}), full.get(pid, {})
                for child in sorted(changed_assignments(old, new)):
                    relevant = new.get(child) or old.get(child)
                    target = datetime.combine(now.date(), time.fromisoformat(relevant), tzinfo=now.tzinfo)
                    if target < now:
                        continue
                    body = children.get(child, child) + " · " + (new.get(child) or ("Abholung entfällt für dich" if de else "No longer assigned to you"))
                    # Distinguish each observed transition; repeated identical
                    # transitions on the same day are deliberately suppressed.
                    key = f"change:{pid}:{child}:{old.get(child)}:{new.get(child)}"
                    await self.send(key, service, "Abholplanung geändert" if de else "Pickup changed", body, today, settings)
            if not check_due or not rows or not (person.get("notify_departure") or person.get("notify_conflicts")):
                continue
            calendar = person.get("calendar")
            if calendar and calendar not in snapshots:
                try:
                    snapshots[calendar] = await self.planner.calendar.backend.events(calendar, *day_bounds(now.date(), self.planner.calendar.tz))
                except Exception:
                    snapshots[calendar] = None
            events = snapshots.get(calendar)
            if revision != self.planner.repository.snapshot()[0]:
                return
            for pickup in sorted(set(rows.values())):
                target = datetime.combine(now.date(), time.fromisoformat(pickup), tzinfo=now.tzinfo)
                names = ", ".join(children[cid] for cid, value in rows.items() if value == pickup)
                override = settings.get("travel_overrides", {}).get(today, {}).get(pid)
                result = check(settings, person, now.date(), pickup, self.planner.calendar.tz, events, values, override)
                if person.get("notify_conflicts") and result["status"] == "conflict":
                    await self.send(f"conflict:{pid}:{pickup}", service, "Terminkonflikt bei Abholung" if de else "Pickup scheduling conflict", pickup + " · " + names, today, settings)
                if person.get("notify_departure"):
                    # Calendar-based conflict alerts stay independent of live routing.
                    # Never suppress a real overlapping appointment merely because
                    # the GPS route is shorter than the planned work route.
                    blocked = {"work_overlap", "appointment_overlap", "all_day_busy"}
                    if any(w["code"] in blocked for w in result["warnings"]):
                        _LOGGER.debug("[NOTIFY] Departure skipped recipient=%s pickup=%s reason=overlap", pid, pickup)
                        continue
                    groups = {}
                    for cid, value in rows.items():
                        if value == pickup:
                            groups.setdefault(child_settings[cid].get("pickup_zone"), []).append(cid)
                    for zone, ids in groups.items():
                        key = f"departure:{pid}:{pickup}" + (f":{zone}" if zone else "")
                        if self.sent.get(key) == today or self.sent.get(f"departure:{pid}:{pickup}") == today:
                            _LOGGER.debug("[NOTIFY] Departure skipped key=%s reason=already_attempted", key)
                            continue
                        minutes = await self.live.estimate(settings, person, child_settings[ids[0]], now, target)
                        if minutes is None:
                            if result["status"] == "conflict":
                                _LOGGER.debug("[NOTIFY] Departure skipped recipient=%s pickup=%s reason=calendar_conflict", pid, pickup)
                                continue
                            minutes = departure_minutes(settings, person, target, events, values)
                        if self.planner.repository.snapshot()[0] != revision:
                            return
                        # Allow a reminder immediately when traffic suddenly makes
                        # the departure overdue; persistent keys prevent repeats.
                        actual_now = dt_util.now()
                        _LOGGER.debug("[NOTIFY] Departure recipient=%s pickup=%s minutes=%s now=%s due=%s", pid, pickup, minutes, actual_now.isoformat(), minutes is not None and actual_now <= target and actual_now >= target - timedelta(minutes=minutes))
                        if minutes is not None and actual_now <= target and actual_now >= target - timedelta(minutes=minutes):
                            # Re-read plan before sending after a potentially slow Waze request.
                            _, fresh = self.planner.repository.snapshot()
                            fresh_week = await self.planner.week(fresh, now.date() - timedelta(days=now.weekday()))
                            fresh_rows = assignments(fresh, fresh_week[now.weekday()], actual_now).get(pid, {})
                            if self.planner.repository.snapshot()[0] != revision or any(fresh_rows.get(cid) != pickup for cid in ids):
                                continue
                            names_for_zone = ", ".join(children[cid] for cid in ids)
                            body = f"{pickup} · {names_for_zone} ({minutes:g} min)"
                            await self.send(key, service, "Jetzt zur Abholung aufbrechen" if de else "Time to leave for pickup", body, today, settings)
