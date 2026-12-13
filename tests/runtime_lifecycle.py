"""Setup, unload and removal boundaries using disposable in-memory stores."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from homeassistant.exceptions import ConfigEntryError
import custom_components.family_pickup_planner as integration
from custom_components.family_pickup_planner.models import defaults

DOMAIN = integration.DOMAIN


class Store:
    def __init__(self):
        self.data = None
        self.async_remove = AsyncMock()

    async def async_load(self):
        return self.data

    async def async_save(self, data):
        self.data = data


class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        settings = defaults()
        settings["children"] = [{"id": "c", "name": "Child", "profiles": []}]
        settings["caregivers"] = [{"id": "p", "name": "Parent"}]
        self.entry = SimpleNamespace(entry_id="test", data={"settings": settings})
        self.hass = SimpleNamespace(data={}, http=SimpleNamespace(async_register_static_paths=AsyncMock()),
                                    config_entries=SimpleNamespace(async_forward_entry_setups=AsyncMock(),
                                                                   async_unload_platforms=AsyncMock(return_value=True)),
                                    async_add_executor_job=AsyncMock(side_effect=lambda fn: fn()))
        self.stores = {}
        def store(hass, version, key):
            return self.stores.setdefault(key, Store())
        self.store_patch = patch.object(integration, "Store", side_effect=store)
        self.store_patch.start()
        self.addCleanup(self.store_patch.stop)

    async def test_setup_unload_reload_and_remove(self):
        with patch.object(integration, "register") as register, patch.object(
            integration, "ensure_resource", new_callable=AsyncMock
        ) as resource, patch.object(integration, "MorningNotifications") as notify:
            scheduler = notify.return_value
            scheduler.start = AsyncMock()
            scheduler.stop = Mock()
            self.assertTrue(await integration.async_setup_entry(self.hass, self.entry))
            self.assertIn("test", self.hass.data[DOMAIN]["planners"])
            self.assertEqual(self.entry.runtime_data.snapshot()[0], 1)
            scheduler.start.assert_awaited_once()
            self.assertTrue(await integration.async_unload_entry(self.hass, self.entry))
            scheduler.stop.assert_called_once()
            self.assertNotIn("test", self.hass.data[DOMAIN]["planners"])
            self.assertTrue(await integration.async_setup_entry(self.hass, self.entry))
            register.assert_called_once()
            self.hass.http.async_register_static_paths.assert_awaited_once()
            self.assertEqual(resource.await_count, 2)
            self.assertEqual(self.entry.runtime_data.snapshot()[0], 1)
            self.hass.config_entries.async_unload_platforms.return_value = False
            self.assertFalse(await integration.async_unload_entry(self.hass, self.entry))
            self.assertIn("test", self.hass.data[DOMAIN]["planners"])
            self.hass.config_entries.async_unload_platforms.return_value = True
            self.assertTrue(await integration.async_unload_entry(self.hass, self.entry))
        await integration.async_remove_entry(self.hass, self.entry)
        self.assertEqual(len(self.stores), 3)
        for store in self.stores.values():
            store.async_remove.assert_awaited_once()

    async def test_placeholder_rejected(self):
        self.entry.data = {}
        with self.assertRaises(ConfigEntryError):
            await integration.async_setup_entry(self.hass, self.entry)
        self.assertEqual(self.stores, {})
