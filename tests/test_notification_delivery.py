"""Notification payload and calendar snapshot regression tests."""
import unittest
from datetime import datetime, timedelta, timezone
from test_settings import load

n = load("notification_logic")


class PayloadTests(unittest.TestCase):
    def test_departure_priority_and_dashboard(self):
        payload = n.notification_payload("departure:p:15:00", "notify.mobile_app_phone", "Title", "Body", "/family")
        self.assertEqual(payload["data"], {"priority": "high", "ttl": 0, "clickAction": "/family", "url": "/family"})

    def test_other_mobile_notifications_keep_default_ttl(self):
        for key in ("p", "__open__", "change-batch:p:x", "conflict:p:15:00"):
            self.assertEqual(n.notification_payload(key, "notify.mobile_app_phone", "Title", "Body")["data"], {"priority": "high"})

    def test_generic_notify_unchanged(self):
        self.assertEqual(n.notification_payload("departure:p:15:00", "notify.other", "Title", "Body"), {"title":"Title","message":"Body"})
        self.assertEqual(n.notification_payload("p", "notify.other", "Title", "Body", "/family")["data"], {"clickAction":"/family","url":"/family"})


class SnapshotTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.cache = n.CalendarSnapshots()
        self.now = datetime(2026, 12, 8, 14, 49, tzinfo=timezone.utc)
        self.calls = []
        self.cache.reset_if_changed("2026-12-08", 1)

    async def read(self, calendar):
        self.calls.append(calendar)
        return []

    async def test_thirty_second_checks_reuse_calendar(self):
        for seconds in (0, 30, 60, 90, 120):
            events, refreshed = await self.cache.get("calendar.a", self.now + timedelta(seconds=seconds), self.read)
            self.assertEqual(events, [])
            self.assertEqual(refreshed, seconds in (0, 120))
        self.assertEqual(self.calls, ["calendar.a", "calendar.a"])

    async def test_day_and_revision_invalidate(self):
        await self.cache.get("calendar.a", self.now, self.read)
        self.cache.reset_if_changed("2026-12-08", 2)
        await self.cache.get("calendar.a", self.now, self.read)
        self.cache.reset_if_changed("2026-12-09", 2)
        await self.cache.get("calendar.a", self.now, self.read)
        self.assertEqual(len(self.calls), 3)

    async def test_failed_refresh_does_not_reuse_stale_calendar(self):
        await self.cache.get("calendar.a", self.now, self.read)
        async def fail(calendar):
            raise OSError("unavailable")
        result = await self.cache.get("calendar.a", self.now + timedelta(minutes=2), fail)
        self.assertEqual(result, (None, True))
        self.assertEqual(await self.cache.get("calendar.a", self.now + timedelta(minutes=2, seconds=30), self.read), (None, False))

    async def test_no_calendar_and_separate_calendars(self):
        self.assertEqual(await self.cache.get(None, self.now, self.read), (None, False))
        await self.cache.get("calendar.a", self.now, self.read)
        await self.cache.get("calendar.b", self.now, self.read)
        self.assertEqual(self.calls, ["calendar.a", "calendar.b"])
