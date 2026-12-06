"""Family Pickup Planner integration."""
import logging
import json
from .resources import ensure_resource
from homeassistant.config_entries import ConfigEntry
from homeassistant.components.http import StaticPathConfig
from pathlib import Path
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.exceptions import ConfigEntryError

from .const import DOMAIN, STORAGE_VERSION
from .storage import SettingsRepository
from .calendar_adapter import PickupCalendar
from .ha_calendar import HACalendarBackend
from .planner import Planner
from .websocket import register
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load settings without touching external calendars."""
    if "settings" not in entry.data:
        raise ConfigEntryError("Remove the unreleased placeholder entry and configure again")
    repository = SettingsRepository(Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"))
    await repository.load(entry.data["settings"])
    entry.runtime_data = repository
    domain_data = hass.data.setdefault(DOMAIN, {"planners": {}})
    if not domain_data.get("static_registered"):
        await hass.http.async_register_static_paths([StaticPathConfig(
            "/family_pickup_planner/pickup-planner-card.js",
            str(Path(__file__).parent / "frontend" / "pickup-planner-card.js"), False), StaticPathConfig(
            "/family_pickup_planner/icon.png",
            str(Path(__file__).parent / "brand" / "icon.png"), False)])
        domain_data["static_registered"] = True
    if not domain_data.get("registered"):
        register(hass)
        domain_data["registered"] = True
    domain_data["planners"][entry.entry_id] = Planner(repository, PickupCalendar(HACalendarBackend(hass), dt_util.get_default_time_zone()))
    version = json.loads(await hass.async_add_executor_job((Path(__file__).parent / 'manifest.json').read_text))['version']
    await ensure_resource(hass, version)
    _LOGGER.info('Family Pickup Planner initialized')
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data[DOMAIN]["planners"].pop(entry.entry_id, None)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
