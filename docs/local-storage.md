# Local storage

The local HA Store is authoritative for pickup records. Normal upgrades retain existing settings and records. Historical external pickup calendars are neither imported nor modified. Personal availability and holiday calendars remain read-only.

Settings, pickup records and notification attempt keys use separate HA Stores and are included in HA backups. Plan mutations validate revisions and fingerprints before atomic save; failed persistence does not publish new in-memory data. Decoded events are cached and indexed by date. The native calendar is a read-only projection refreshed after committed plan or settings changes, with polling retained for time transitions.

Active authenticated users with holiday calendar read access can read and edit the shared plan, including daily travel overrides. Native integration configuration remains administrator-only. Personal calendar and sensor read permissions remain enforced.

Do not remove the integration to upgrade: removal deletes local settings, plan and notification history.
