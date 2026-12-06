"""Opt-in daily HA notify actions, with persistent once-per-day suppression."""
import asyncio
import logging
from datetime import timedelta
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util
from .notification_logic import messages

_LOGGER = logging.getLogger(__name__)


class MorningNotifications:
    def __init__(self, hass, planner, store):
        self.hass, self.planner, self.store = hass, planner, store
        self.sent = {}
        self.lock = asyncio.Lock()
        self.cancel = None

    async def start(self):
        self.sent = (await self.store.async_load() or {}).get("sent", {})
        self.cancel = async_track_time_interval(self.hass, self.tick, timedelta(seconds=30))

    def stop(self):
        if self.cancel:
            self.cancel()
            self.cancel = None

    async def tick(self, _now):
        if self.lock.locked():
            return
        async with self.lock:
            now = dt_util.now()
            if now.weekday() >= 5:
                return
            revision, settings = self.planner.repository.snapshot()
            minute = now.strftime("%H:%M")
            if not any(p.get("notify_service") and p.get("notify_time") == minute for p in settings["caregivers"]) and not (settings.get("open_notify_service") and settings.get("open_notify_time") == minute):
                return
            today = now.date().isoformat()
            try:
                week = await self.planner.week(settings, now.date() - timedelta(days=now.weekday()))
            except Exception:
                _LOGGER.warning("Morning pickup notifications skipped: plan unavailable")
                return
            if revision != self.planner.repository.snapshot()[0]:
                return
            for key, service, title, body in messages(settings, week[now.weekday()], now, self.hass.config.language):
                if self.sent.get(key) == today:
                    continue
                domain, action = service.split(".", 1)
                if domain != "notify" or not self.hass.services.has_service(domain, action):
                    _LOGGER.warning("Configured pickup notification action unavailable")
                    continue
                # Save the attempt before sending: avoid duplicate pushes after
                # a restart. A failed service call is logged, not retried blindly.
                updated = {k:v for k,v in self.sent.items() if v == today}
                updated[key] = today
                try:
                    result = await self.store.async_save({"sent": updated})
                    if result is False:
                        raise OSError("storage_failed")
                    self.sent = updated
                    await self.hass.services.async_call(domain, action, {"title": title, "message": body}, blocking=True)
                except Exception:
                    _LOGGER.warning("Pickup notification attempt failed", exc_info=False)
