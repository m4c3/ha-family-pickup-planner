"""Exercise scheduler lifecycle and durable notification attempts in HA runtime."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from custom_components.family_pickup_planner import notifications as module

TODAY = "2026-12-07"
NOW = datetime(2026, 12, 7, 7, tzinfo=timezone.utc)


class NotificationRuntimeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.services = SimpleNamespace(has_service=Mock(return_value=True), async_call=AsyncMock())
        self.hass = SimpleNamespace(services=self.services, config=SimpleNamespace(language="en"))
        self.store = SimpleNamespace(async_load=AsyncMock(return_value=None), async_save=AsyncMock())
        self.settings = {"caregivers": [], "children": [], "routes": []}
        self.repository = SimpleNamespace(snapshot=Mock(return_value=(1, self.settings)), revision=1)
        self.planner = SimpleNamespace(repository=self.repository, day=AsyncMock())
        self.scheduler = module.MorningNotifications(self.hass, self.planner, self.store)

    async def send(self):
        await self.scheduler.send("morning:p", "notify.mobile_app_test", "Title", "Body", TODAY, {})

    async def test_scheduler_lifecycle_and_restore(self):
        self.store.async_load.return_value = {"sent": {"morning:p": TODAY}}
        cancel = Mock()
        with patch.object(module, "async_track_time_interval", return_value=cancel) as track:
            await self.scheduler.start()
            track.assert_called_once_with(self.hass, self.scheduler.tick, timedelta(seconds=30))
        await self.send()
        self.services.async_call.assert_not_awaited()
        self.scheduler.stop()
        self.scheduler.stop()
        cancel.assert_called_once()

    async def test_persist_before_service_and_suppress_duplicates(self):
        async def verify(*args, **kwargs):
            self.store.async_save.assert_awaited_once_with({"sent": {"morning:p": TODAY}})
        self.services.async_call.side_effect = verify
        await self.send()
        await self.send()
        self.services.async_call.assert_awaited_once()
        self.assertEqual(self.scheduler.sent, {"morning:p": TODAY})

    async def test_failed_storage_does_not_send(self):
        self.store.async_save.return_value = False
        await self.send()
        self.assertEqual(self.scheduler.sent, {})
        self.services.async_call.assert_not_awaited()

    async def test_failed_service_attempt_remains_recorded(self):
        self.services.async_call.side_effect = OSError("offline")
        await self.send()
        await self.send()
        self.services.async_call.assert_awaited_once()
        self.assertEqual(self.scheduler.sent, {"morning:p": TODAY})

    async def test_missing_service_does_not_record_attempt(self):
        self.services.has_service.return_value = False
        await self.send()
        self.store.async_save.assert_not_awaited()
        self.services.async_call.assert_not_awaited()

    async def test_weekend_and_no_due_notifications_skip_reads(self):
        with patch.object(module.dt_util, "now", return_value=NOW + timedelta(days=5)):
            await self.scheduler.tick(NOW)
        self.repository.snapshot.assert_not_called()
        with patch.object(module.dt_util, "now", return_value=NOW):
            await self.scheduler.tick(NOW)
        self.planner.day.assert_not_awaited()

    async def test_revision_change_aborts_due_notification(self):
        self.settings["caregivers"] = [{"id": "p", "notify_service": "notify.mobile_app_test", "notify_time": "07:00"}]
        async def read(*args):
            self.repository.revision = 2
            return {"holidays": [], "children": []}
        self.planner.day.side_effect = read
        with patch.object(module.dt_util, "now", return_value=NOW):
            await self.scheduler.tick(NOW)
        self.planner.day.assert_awaited_once()
        self.services.async_call.assert_not_awaited()


    async def test_revision_change_during_batch_stops_remaining_messages(self):
        self.settings["caregivers"] = [
            {"id": pid, "notify_service": "notify.mobile_app_" + pid, "notify_time": "07:00"}
            for pid in ("p", "q")]
        self.settings["children"] = [{"id": cid, "name": cid} for cid in ("a", "b")]
        self.planner.day.return_value = {"holidays": [], "children": [
            {"child_id": cid, "status": "pickup", "caregiver_id": pid, "actual_time": "15:00"}
            for cid, pid in (("a", "p"), ("b", "q"))]}
        async def change_revision(*args, **kwargs):
            self.repository.revision = 2
        self.services.async_call.side_effect = change_revision
        with patch.object(module.dt_util, "now", return_value=NOW):
            await self.scheduler.tick(NOW)
        self.services.async_call.assert_awaited_once()
        self.assertEqual(self.services.async_call.call_args.args[1], "mobile_app_p")
        self.assertEqual(self.scheduler.sent, {"p": TODAY})

    async def test_old_attempts_pruned_on_new_day(self):
        self.scheduler.sent = {"morning:p": "2026-12-06", "old": "2026-12-05", "other": TODAY}
        await self.send()
        self.assertEqual(self.scheduler.sent, {"morning:p": TODAY, "other": TODAY})
        self.services.async_call.assert_awaited_once()

    async def test_storage_rejection_allows_later_retry(self):
        self.store.async_save.return_value = False
        await self.send()
        self.store.async_save.return_value = None
        await self.send()
        self.services.async_call.assert_awaited_once()
        self.assertEqual(self.scheduler.sent, {"morning:p": TODAY})

    async def test_overlapping_tick_skips_repository_read(self):
        async with self.scheduler.lock:
            await self.scheduler.tick(NOW)
        self.repository.snapshot.assert_not_called()
        self.planner.day.assert_not_awaited()

    async def test_holiday_provider_failure_blocks_notification(self):
        self.settings["caregivers"] = [{"id": "p", "notify_service": "notify.mobile_app_test", "notify_time": "07:00"}]
        self.settings["holiday_calendar"] = "calendar.holidays"
        self.planner.holidays = AsyncMock(side_effect=OSError("unavailable"))
        with patch.object(module.dt_util, "now", return_value=NOW):
            await self.scheduler.tick(NOW)
        self.planner.holidays.assert_awaited_once()
        self.planner.day.assert_not_awaited()
        self.services.async_call.assert_not_awaited()


    def advanced_fixture(self):
        self.settings["caregivers"] = [{"id": "p", "notify_service": "notify.mobile_app_test",
                                        "notify_departure": True, "notify_changes": True}]
        self.settings["children"] = [{"id": "a", "name": "Child", "pickup_zone": "zone.care"}]
        self.planner.calendar = SimpleNamespace(tz=timezone.utc)
        self.scheduler.live.estimate = AsyncMock(return_value=20)
        now = NOW.replace(hour=14, minute=45)
        day = {"holidays": [], "children": [
            {"child_id": "a", "status": "pickup", "caregiver_id": "p", "actual_time": "15:00"}]}
        self.planner.day.return_value = day
        return now, day

    async def test_departure_is_sent_once_after_fresh_plan_read(self):
        now, day = self.advanced_fixture()
        with patch.object(module.dt_util, "now", return_value=now):
            await self.scheduler.advanced(self.settings, 1, day, now)
            await self.scheduler.advanced(self.settings, 1, day, now)
        self.planner.day.assert_awaited_once()
        self.services.async_call.assert_awaited_once()
        self.assertEqual(self.scheduler.sent, {"departure:p:15:00:zone.care": TODAY})

    async def test_departure_suppressed_if_assignment_changed_during_route_read(self):
        now, day = self.advanced_fixture()
        self.planner.day.return_value = {"holidays": [], "children": [
            {"child_id": "a", "status": "open", "regular_time": "15:00"}]}
        with patch.object(module.dt_util, "now", return_value=now):
            await self.scheduler.advanced(self.settings, 1, day, now)
        self.planner.day.assert_awaited_once()
        self.services.async_call.assert_not_awaited()

    async def test_departure_suppressed_if_settings_changed_during_route_read(self):
        now, day = self.advanced_fixture()
        async def route(*args):
            self.repository.revision = 2
            return 20
        self.scheduler.live.estimate.side_effect = route
        with patch.object(module.dt_util, "now", return_value=now):
            await self.scheduler.advanced(self.settings, 1, day, now)
        self.planner.day.assert_not_awaited()
        self.services.async_call.assert_not_awaited()

    async def test_uncertain_plan_preserves_previous_observations(self):
        now, day = self.advanced_fixture()
        self.scheduler.observed = {"p": {"a": "15:00"}}
        self.scheduler.observed_day = TODAY
        day["children"][0]["status"] = "unavailable"
        await self.scheduler.advanced(self.settings, 1, day, now)
        self.assertEqual(self.scheduler.observed, {"p": {"a": "15:00"}})
        self.services.async_call.assert_not_awaited()
