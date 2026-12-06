> Historical alpha documentation. External pickup calendar writing and adoption are obsolete. Current architecture: [local storage](local-storage.md), [acceptance tests](test-plan.md), and repository AGENTS.md. Do not follow old external pickup setup instructions.

# Configuration (development preview)

Add the integration, set general settings, then use the configuration menu to add children, caregivers, workplace routes and effective-dated booking profiles. Each child needs a dedicated pickup calendar. Regular pickup profiles may be added later; setup can be saved without them. The dashboard distinguishes missing profiles from explicitly blank weekdays. Caregiver availability calendars are optional. A blank weekday means no regular care. Adding a profile for an existing effective date replaces that profile; other dates are preserved. Save through the menu. Configure later via the integration options.

Settings are stored in HA Storage, with the original initial configuration in the config entry for bootstrap. A revision prevents concurrent options flows from silently overwriting one another. Removing an integration deletes its local settings, not calendar events. No calendar changes occur in this stage. Removing a configuration item does not delete calendar events. Changes affecting already scheduled pickups must be reconciled in the later calendar adapter.

Entity selectors constrain domains, but actual calendar permissions and sensor units are not yet checked. Unit tests cover models and storage; actual HA flow tests and HACS validation are still required. Do not deploy on production.
