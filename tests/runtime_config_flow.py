"""Exercise configuration wizard semantics with real HA selectors and schemas."""
import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from custom_components.family_pickup_planner.config_flow import PlannerForms
from custom_components.family_pickup_planner.models import defaults, DAYS, profile


class FormHarness(PlannerForms):
    def __init__(self):
        self.draft = defaults()
        self.draft["children"] = [{"id": "c", "name": "Child", "profiles": []}]
        self.draft["caregivers"] = [{"id": "p", "name": "Parent"}]
        self.hass = SimpleNamespace(config=SimpleNamespace(language="en"),
                                    services=SimpleNamespace(async_services=lambda: {"notify": {"mobile_app_test": {}}}),
                                    states=SimpleNamespace(get=Mock(return_value=None)))
        self._persist = AsyncMock(return_value={"type": "create_entry"})
        self.suggested = {}

    def add_suggested_values_to_schema(self, schema, suggested):
        self.suggested = suggested
        return schema

    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_show_menu(self, **kwargs):
        return {"type": "menu", **kwargs}


class ConfigTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.form = FormHarness()

    async def test_profile_invalid_time_does_not_change_draft(self):
        self.form.profile_child, self.form.profile_date = "c", "new"
        before = deepcopy(self.form.draft)
        result = await self.form.async_step_profile_details({"from": "2026-12-07", "monday": "25:00"})
        self.assertEqual(result["errors"], {"base": "invalid_profile_monday"})
        self.assertEqual(self.form.draft, before)

    async def test_copy_monday_previews_without_saving(self):
        self.form.profile_child, self.form.profile_date = "c", "new"
        result = await self.form.async_step_profile_details(
            {"from": "2026-12-07", "monday": "15:30", "copy_monday": True})
        self.assertEqual(result["type"], "form")
        self.assertEqual(self.form.suggested["copy_monday"], False)
        self.assertEqual([self.form.suggested[d] for d in DAYS], ["15:30"] * 5)
        self.assertEqual(self.form.draft["children"][0]["profiles"], [])

    async def test_profile_preserves_blank_days(self):
        self.form.profile_child, self.form.profile_date = "c", "new"
        result = await self.form.async_step_profile_details(
            {"from": "2026-12-07", "monday": "15:30", "tuesday": ""})
        self.assertEqual(result["type"], "menu")
        self.assertEqual(self.form.draft["children"][0]["profiles"],
                         [profile("2026-12-07", {d: "15:30" if d == "monday" else None for d in DAYS})])

    async def test_remove_requires_confirmation(self):
        result = await self.form.async_step_remove({"item": "children:c", "confirm": False})
        self.assertEqual(result["errors"], {"base": "removal_not_confirmed"})
        self.assertEqual(len(self.form.draft["children"]), 1)

    async def test_notification_validation_is_atomic(self):
        before = deepcopy(self.form.draft)
        result = await self.form.async_step_notifications({
            "caregiver_0": {"notify_time": "07:15", "notify_service": "notify.mobile_app_test"},
            "common": {"notify_time": "25:00"}
        })
        self.assertEqual(result["errors"], {"base": "invalid_notification_time"})
        self.assertEqual(self.form.draft, before)

    async def test_notification_settings_saved_to_draft(self):
        result = await self.form.async_step_notifications({
            "caregiver_0": {"notify_time": "07:15", "notify_service": "notify.mobile_app_test",
                            "notify_departure": True},
            "common": {"notify_time": "08:00", "notify_dashboard": "/lovelace/pickup"}
        })
        self.assertEqual(result["type"], "menu")
        self.assertTrue(self.form.draft["caregivers"][0]["notify_departure"])
        self.assertEqual(self.form.draft["open_notify_time"], "08:00")
        self.assertEqual(self.form.draft["notify_dashboard"], "/lovelace/pickup")


    async def test_edit_profile_effective_date_moves_original(self):
        child = self.form.draft["children"][0]
        child["profiles"] = [profile("2026-12-07", {d: "15:00" if d == "monday" else None for d in DAYS})]
        self.form.profile_child, self.form.profile_date = "c", "2026-12-07"
        result = await self.form.async_step_profile_details({"from": "2026-12-14", "monday": "16:00"})
        self.assertEqual(result["type"], "menu")
        self.assertEqual(child["profiles"], [profile("2026-12-14", {d: "16:00" if d == "monday" else None for d in DAYS})])

    async def test_edit_profile_cannot_overwrite_another_effective_date(self):
        child = self.form.draft["children"][0]
        child["profiles"] = [profile(day, {d: "15:00" if d == "monday" else None for d in DAYS}) for day in ("2026-12-07", "2026-12-14")]
        before = deepcopy(self.form.draft)
        self.form.profile_child, self.form.profile_date = "c", "2026-12-07"
        result = await self.form.async_step_profile_details({"from": "2026-12-14", "monday": "16:00"})
        self.assertEqual(result["errors"], {"base": "invalid_profile_date"})
        self.assertEqual(self.form.draft, before)

    async def test_delete_profile_preserves_other_profiles(self):
        child = self.form.draft["children"][0]
        child["profiles"] = [profile(day, {d: "15:00" if d == "monday" else None for d in DAYS}) for day in ("2026-12-07", "2026-12-14")]
        self.form.profile_child, self.form.profile_date = "c", "2026-12-07"
        result = await self.form.async_step_profile_details({"delete_profile": True})
        self.assertEqual(result["type"], "menu")
        self.assertEqual([p["from"] for p in child["profiles"]], ["2026-12-14"])

    async def test_rename_caregiver_retains_alias_and_notification_settings(self):
        person = self.form.draft["caregivers"][0]
        person.update(notify_service="notify.mobile_app_test", notify_departure=True)
        self.form.group, self.form.selected = "caregivers", "p"
        await self.form.async_step_caregiver_details({"name": "Renamed"})
        updated = self.form.draft["caregivers"][0]
        self.assertEqual(updated["id"], "p")
        self.assertIn("Parent", updated["aliases"])
        self.assertEqual(updated["notify_service"], "notify.mobile_app_test")
        self.assertTrue(updated["notify_departure"])


    async def test_general_form_preserves_local_settings(self):
        result = await self.form.async_step_general({"home_location": "Home", "home_minutes": 12,
            "holiday_calendar": "calendar.holidays", "travel_offset": 0, "waze_region": "eu"})
        self.assertEqual(result["type"], "menu")
        self.assertEqual(self.form.draft["travel_offset"], 0)
        self.assertEqual(self.form.draft["home_minutes"], 12)
        self.assertEqual(self.form.draft["holiday_calendar"], "calendar.holidays")
        result = await self.form.async_step_general()
        self.assertEqual(result["step_id"], "general")
        self.assertEqual(self.form.suggested["home_location"], "Home")

    async def test_child_edit_preserves_profiles(self):
        child = self.form.draft["children"][0]
        child["profiles"] = [profile("2026-12-07", dict.fromkeys(DAYS, "15:00"))]
        original = deepcopy(child["profiles"])
        result = await self.form.async_step_child({"item": "c"})
        self.assertEqual(result["step_id"], "child_details")
        await self.form.async_step_child_details({"name": "Renamed", "pickup_zone": "zone.care"})
        updated = self.form.draft["children"][0]
        self.assertEqual(updated["id"], "c")
        self.assertEqual(updated["profiles"], original)
        self.assertEqual(updated["pickup_zone"], "zone.care")

    async def test_add_and_remove_workplace(self):
        result = await self.form.async_step_route({"item": "new"})
        self.assertEqual(result["step_id"], "route_details")
        await self.form.async_step_route_details({"name": "Office", "sensor": "sensor.route"})
        route = self.form.draft["routes"][0]
        self.assertEqual(route["sensor"], "sensor.route")
        result = await self.form.async_step_remove({"item": "routes:" + route["id"], "confirm": True})
        self.assertEqual(result["type"], "menu")
        self.assertEqual(self.form.draft["routes"], [])

    async def test_invalid_removal_does_not_change_draft(self):
        before = deepcopy(self.form.draft)
        result = await self.form.async_step_remove({"item": "children:missing", "confirm": True})
        self.assertEqual(result["errors"], {"base": "invalid_remove_item"})
        self.assertEqual(self.form.draft, before)

    async def test_finish_requires_explicit_acceptance_of_sensor_warning(self):
        self.form.draft["routes"] = [{"id": "r", "name": "Office", "sensor": "sensor.route"}]
        result = await self.form.async_step_finish({"accept_warnings": False})
        self.assertEqual(result["step_id"], "finish")
        self.assertIn("sensor.route", result["description_placeholders"]["warnings"])
        self.form._persist.assert_not_awaited()
        result = await self.form.async_step_finish({"accept_warnings": True})
        self.assertEqual(result["type"], "create_entry")
        self.form._persist.assert_awaited_once()

    async def test_finish_rejects_missing_people(self):
        self.form.draft["children"] = []
        result = await self.form.async_step_finish({})
        self.assertEqual(result["errors"], {"base": "missing_people"})
        self.form._persist.assert_not_awaited()

    async def test_profile_selection_rejects_unknown_date(self):
        self.form.profile_child = "c"
        result = await self.form.async_step_profile_select({"item": "2026-12-07"})
        self.assertEqual(result["errors"], {"base": "invalid_profile"})
