"""Best-effort Lovelace resource management for storage-mode dashboards."""
import logging
from urllib.parse import urlsplit
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection

_LOGGER = logging.getLogger(__name__)
CARD_PATH = "/family_pickup_planner/pickup-planner-card.js"


async def ensure_resource(hass, version):
    """Do not edit YAML resources or delete user-created duplicates."""
    try:
        lovelace = hass.data.get(LOVELACE_DATA)
        collection = getattr(lovelace, "resources", None)
        if not isinstance(collection, ResourceStorageCollection):
            _LOGGER.debug("Lovelace resource registration requires storage mode")
            return
        if not collection.loaded:
            await collection.async_get_info()
        url = f"{CARD_PATH}?v={version}"
        matches = [item for item in collection.async_items()
                   if not urlsplit(item["url"]).netloc and urlsplit(item["url"]).path == CARD_PATH]
        if len(matches) > 1:
            _LOGGER.warning("Duplicate planner resources; resolve them in dashboard settings")
            return
        if matches:
            if matches[0]["url"] != url or matches[0].get("type") != "module":
                await collection.async_update_item(matches[0]["id"], {"url": url, "res_type": "module"})
        else:
            await collection.async_create_item({"url": url, "res_type": "module"})
    except Exception:
        _LOGGER.warning("Could not register planner dashboard resource; manual setup remains available", exc_info=True)
