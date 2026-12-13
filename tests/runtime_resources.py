"""HA Lovelace resource registration tests with a mocked storage collection."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock, patch
from custom_components.family_pickup_planner import resources as module


class ResourceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.collection = Mock()
        self.collection.loaded = True
        self.collection.async_items.return_value = []
        self.collection.async_get_info = AsyncMock()
        self.collection.async_create_item = AsyncMock()
        self.collection.async_update_item = AsyncMock()
        self.hass = SimpleNamespace(data={module.LOVELACE_DATA: SimpleNamespace(resources=self.collection)})
        patcher = patch.object(module, "ResourceStorageCollection", Mock)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.url = module.CARD_PATH + "?v=1.2.3"

    async def test_create_and_load(self):
        self.collection.loaded = False
        await module.ensure_resource(self.hass, "1.2.3")
        self.collection.async_get_info.assert_awaited_once()
        self.collection.async_create_item.assert_awaited_once_with({"url": self.url, "res_type": "module"})

    async def test_update_existing(self):
        self.collection.async_items.return_value = [{"id": "test", "url": module.CARD_PATH, "type": "module"}]
        await module.ensure_resource(self.hass, "1.2.3")
        self.collection.async_update_item.assert_awaited_once_with("test", {"url": self.url, "res_type": "module"})
        self.collection.async_create_item.assert_not_awaited()

    async def test_current_resource_unchanged(self):
        self.collection.async_items.return_value = [{"id": "test", "url": self.url, "type": "module"}]
        await module.ensure_resource(self.hass, "1.2.3")
        self.collection.async_update_item.assert_not_awaited()
        self.collection.async_create_item.assert_not_awaited()

    async def test_duplicates_untouched(self):
        self.collection.async_items.return_value = [{"id": key, "url": self.url} for key in ("a", "b")]
        await module.ensure_resource(self.hass, "1.2.3")
        self.collection.async_update_item.assert_not_awaited()
        self.collection.async_create_item.assert_not_awaited()

    async def test_external_url_not_modified(self):
        self.collection.async_items.return_value = [{"id": "test", "url": "https://example.invalid" + self.url}]
        await module.ensure_resource(self.hass, "1.2.3")
        self.collection.async_update_item.assert_not_awaited()
        self.collection.async_create_item.assert_awaited_once()

    async def test_yaml_mode_and_registration_failure(self):
        await module.ensure_resource(SimpleNamespace(data={}), "1.2.3")
        self.collection.async_create_item.assert_not_awaited()
        self.collection.async_create_item.side_effect = OSError("test")
        await module.ensure_resource(self.hass, "1.2.3")
        self.collection.async_create_item.assert_awaited_once()
