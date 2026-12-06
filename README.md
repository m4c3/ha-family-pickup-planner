<p align="center">
  <img src="custom_components/family_pickup_planner/brand/icon.png" width="128" height="128" alt="Family Pickup Planner icon">
</p>

# Family Pickup Planner

A Home Assistant integration and responsive dashboard for coordinating childcare pickups using existing calendars and travel-time sensors. No prescribed family roles or required caregiver accounts.

[![Tests](https://github.com/m4c3/ha-family-pickup-planner/actions/workflows/tests.yml/badge.svg?branch=develop)](https://github.com/m4c3/ha-family-pickup-planner/actions/workflows/tests.yml)
[![HACS and Hassfest](https://github.com/m4c3/ha-family-pickup-planner/actions/workflows/validate.yml/badge.svg?branch=develop)](https://github.com/m4c3/ha-family-pickup-planner/actions/workflows/validate.yml)

**Development status:** experimental alpha. Not production-ready. Use disposable test calendars before connecting real pickup calendars.

## Features

- Shared or separate pickup assignments, automatic saving and previous-week copying.
- Effective-dated weekday pickup schedules and individual or range-based childcare absences.
- Calendar-based holiday, work and appointment conflict checks.
- Configurable travel-time sensors, including Waze.
- Native Home Assistant person images and configurable colors.
- German and English interface.

See [product requirements](docs/requirements.md) for the full specification and [releases](https://github.com/m4c3/ha-family-pickup-planner/releases) for published versions.

## Scope

Family Pickup Planner deliberately focuses on coordinating childcare pickups. We assume that morning drop-offs generally follow established routines and therefore do not currently require individual software-assisted planning. Support for morning drop-off planning may be added in the future if needed.

## Installation via Marketplace (formerly HACS)

1. Add this repository as a custom repository, category **Integration**.
2. Select an available alpha release and restart Home Assistant. Minimum version: 2026.3.0.
3. Add Family Pickup Planner under Settings > Devices & services.
4. Configure children with dedicated pickup calendars, caregivers with optional personal availability calendars, weekday pickup profiles, and optional holiday and travel-time entities.
5. Register the dashboard resource and add the card as described in [dashboard setup](docs/dashboard.md).

Read the [local alpha test checklist](docs/alpha-test.md) before the first calendar write. CalDAV Complete and SOGo are intended integration targets, but live compatibility must be verified.

## Architecture

Calendar entities are the authoritative source of pickup events. Home Assistant versioned storage holds configuration and booking profiles. An authenticated backend coordinates writes and conflict checks; the dashboard handles interaction. Existing calendars and sensors are configured locally.

## Development

Development takes place on `develop`. Published versions are tested before release. No credentials, real family data or personal calendar entity identifiers belong in the repository.

See [configuration](docs/configuration.md), [WebSocket API](docs/websocket.md) and [conflict checks](docs/conflicts.md).

## License

See [LICENSE](LICENSE).
