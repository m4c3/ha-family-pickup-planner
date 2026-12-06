"""Shared read-only test calendar and local planner setup."""
from datetime import timezone
from test_calendar_adapter import FakeBackend, local
from test_settings import FakeStore


class MultiBackend(FakeBackend):
    async def create(self, calendar, payload):
        entries = self.calendars.setdefault(calendar, [])
        entries.append(self.event(str(len(entries)+1), payload))


async def setup_local(external=None):
    external = external or MultiBackend()
    backend = local.LocalBackend(FakeStore(), external)
    await backend.load()
    return backend, local.LocalPickupCalendar(backend, timezone.utc)
