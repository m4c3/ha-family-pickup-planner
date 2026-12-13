"""Versioned, serialized settings persistence."""
import asyncio
from copy import deepcopy
from contextlib import asynccontextmanager

from .models import validate
from .listeners import ChangeListeners
from .diagnostics import measure
import logging

_LOGGER = logging.getLogger(__name__)


class SettingsRepository:
    """Save before publishing; serialize writers and reject stale edits."""

    def __init__(self, store):
        self._store = store
        self._lock = asyncio.Lock()
        self._data = None
        self._revision = 0
        self.changes = ChangeListeners()

    async def load(self, initial):
        async with self._lock:
            saved = await self._store.async_load()
            if saved is not None and "settings" in saved:
                self._data = validate(saved["settings"])
                self._revision = saved["revision"]
            else:
                data = validate(initial)
                if await self._store.async_save({"revision": 1, "settings": data}) is False:
                    raise OSError("storage_failed")
                self._data, self._revision = data, 1

    @property
    def revision(self):
        return self._revision

    def snapshot(self):
        return self._revision, deepcopy(self._data)

    @asynccontextmanager
    async def locked_snapshot(self, expected_revision):
        """Keep settings stable while a planner mutation is in progress."""
        with measure('settings.lock_wait'):
            await self._lock.acquire()
        try:
            if expected_revision != self._revision:
                raise ValueError("stale_settings")
            yield deepcopy(self._data)
        finally:
            self._lock.release()

    async def save(self, data, expected_revision):
        async with self._lock:
            if expected_revision != self._revision:
                raise ValueError("stale_settings")
            normalized = validate(data)
            revision = self._revision + 1
            with measure('settings.save'):
                if await self._store.async_save({"revision": revision, "settings": normalized}) is False:
                    raise OSError("storage_failed")
            self._data, self._revision = normalized, revision
            _LOGGER.info('Planner settings saved revision=%s children=%s caregivers=%s routes=%s', revision, len(normalized['children']), len(normalized['caregivers']), len(normalized['routes']))
            self.changes.notify()
            return revision
