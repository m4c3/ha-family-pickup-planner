"""Synchronous post-commit listeners for local planner state."""
import logging

_LOGGER = logging.getLogger(__name__)


class ChangeListeners:
    def __init__(self):
        self._callbacks = set()

    def subscribe(self, callback):
        self._callbacks.add(callback)
        return lambda: self._callbacks.discard(callback)

    def notify(self):
        for callback in tuple(self._callbacks):
            try:
                callback()
            except Exception:
                # A presentation failure must not invalidate committed data.
                _LOGGER.exception("Planner change listener failed")
