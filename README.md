# Family Pickup Planner

A Home Assistant integration and responsive dashboard for coordinating childcare pickups using existing calendars and travel-time sensors.

**Development status:** experimental alpha under development. Not production-ready. See [local alpha test checklist](docs/alpha-test.md) and [dashboard setup](docs/dashboard.md).

## Planned functionality

- Shared or separate pickup assignments, automatic saving and previous-week copying.
- Effective-dated weekday pickup schedules and individual or range-based childcare absences.
- Calendar-based holiday, work and appointment conflict checks.
- Configurable travel-time sensors, including Waze.
- Calendar synchronization with CalDAV Complete and SOGo.

See [product requirements](docs/requirements.md) for the full specification.

## Architecture

Calendar entities are the authoritative source of pickup events. Home Assistant versioned storage holds configuration and booking profiles. An authenticated backend coordinates writes and conflict checks; the dashboard handles interaction. Existing calendars and sensors are configured locally.

## Development

Development takes place on `develop`. Stable versions will be released from `main` after testing. No credentials, real family data or personal calendar entity identifiers belong in the repository.

Planned stages: configuration and storage, calendar adapter, schedules and absences, conflict engine, frontend, integration testing and release.

## License

See [LICENSE](LICENSE).
