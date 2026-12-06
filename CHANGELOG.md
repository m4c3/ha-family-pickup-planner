# Changelog

## 0.1.0-alpha.3

- Normalize native HA date and time inputs, including single-digit hours and zero seconds.
- Specific validation errors for effective date and individual weekdays.
- Rename booking profiles to regular pickup times and clarify their meaning.
- Copy Monday pickup time to all weekdays with a review step before saving.
- Document the intentional exclusion of morning drop-off planning.

## 0.1.0-alpha.2

- Clearer German and English configuration labels for adding children, caregivers and workplaces.
- Explicit pickup calendar and personal availability calendar descriptions.
- Native Home Assistant RGB color picker, compatible with stored HEX colors.
- Local transparent branding icons (256 and 512 px), dashboard logo and updated README.
- Branding validation enabled in HACS CI.
- Existing configuration storage format unchanged.

## 0.1.0-alpha.1

- Initial experimental alpha: configurable children and caregivers, effective-dated booking profiles, weekly dashboard, calendar writes and absences, previous-week copying, conflict checks and native person avatars.
- Versioned settings storage, authenticated API and concurrent modification safeguards.
- HACS, Hassfest, unit tests and HA runtime import checks.

Both versions remain experimental. Live CalDAV/SOGo and browser interaction tests are required before production use.
