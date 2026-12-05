"""Versioned, serialized settings persistence."""
import asyncio
from copy import deepcopy
from contextlib import asynccontextmanager

from .models import validate


class SettingsRepository:
    """Save before publishing; serialize writers and reject stale edits."""

    def __init__(self, store):
        self._store = store
        self._lock = asyncio.Lock()
        self._data = None
        self._revision = 0

    async def load(self, initial):
        async with self._lock:
            saved = await self._store.async_load()
            if saved is not None and "settings" in saved:
                self._data = validate(saved["settings"])
                self._revision = saved["revision"]
            else:
                data = validate(initial)
                await self._store.async_save({"revision": 1, "settings": data})
                self._data, self._revision = data, 1

    def snapshot(self):
        return self._revision, deepcopy(self._data)

    @asynccontextmanager
    async def locked_snapshot(self, expected_revision):
        """Keep settings stable while a planner mutation is in progress."""
        async with self._lock:
            if expected_revision != self._revision:
                raise ValueError("stale_settings")
            yield deepcopy(self._data)

    async def save(self, data, expected_revision):
        async with self._lock:
            if expected_revision != self._revision:
                raise ValueError("stale_settings")
            normalized = validate(data)
            revision = self._revision + 1
            await self._store.async_save({"revision": revision, "settings": normalized})
            self._data, self._revision = normalized, revision
            return revision
