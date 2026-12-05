"""Family Pickup Planner integration."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.exceptions import ConfigEntryError

from .const import DOMAIN, STORAGE_VERSION
from .storage import SettingsRepository


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load settings without touching external calendars."""
    if "settings" not in entry.data:
        raise ConfigEntryError("Remove the unreleased placeholder entry and configure again")
    repository = SettingsRepository(Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"))
    await repository.load(entry.data["settings"])
    entry.runtime_data = repository
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
