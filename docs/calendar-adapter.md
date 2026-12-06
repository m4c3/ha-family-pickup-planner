> Historical alpha documentation. External pickup calendar writing and adoption are obsolete. Current architecture: [local storage](local-storage.md), [acceptance tests](test-plan.md), and repository AGENTS.md. Do not follow old external pickup setup instructions.

# Calendar adapter (0.2 development)

The initial adapter is intentionally not exposed as a service or websocket endpoint. It uses existing HA calendar entities, not separate credentials. The HA entity API provides event UIDs and recurrence identifiers; the generic calendar.get_events action does not guarantee those fields.

References: https://contributors.home-assistant.io/core/entities/calendar/ and https://github.com/ivenos/ha_caldav.

Owned events carry a versioned child/date marker on its own description line. Unmarked events block mutations until explicit adoption is implemented. No recurring events are edited. Writes are serialized within an adapter instance and compared with an expected fingerprint, then verified with a fresh query. This does not guarantee atomicity against external clients or stale backend caching. Never retry a failed verification blindly. Multi-calendar transactions, permission checks, metadata preservation, legacy adoption, backend compatibility tests and UI/API exposure remain pending.

Work event convention: timed busy event, title Work or Arbeit, location matching configured workplace, start/end actual work hours; no all-day work blocker when estimating arrival. Future conflict engine must flag unknown availability and distinguish busy all-day events from transparent all-day events where backend metadata permits.
