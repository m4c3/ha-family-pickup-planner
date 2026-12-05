"""Family Pickup Planner integration foundation."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORAGE_VERSION


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load per-entry settings without touching external calendars."""
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
    settings = await store.async_load()
    entry.runtime_data = {"store": store, "settings": settings if settings is not None else {"children": [], "caregivers": [], "routes": []}}
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the foundation (no listeners or platforms registered yet)."""
    return True
