# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.2] - 2026-12-08

### Changed
- Schedule card (`aqlc-schedule-card.js`): the program editor now edits point
  times directly as `HH:mm` using a native time input, instead of raw
  minutes-from-midnight. The device still stores and receives minutes
  (`0–1440`); the card translates both ways, so only the presentation changed.

## [0.2.1] - 2026-12-07

### Added
- Brand assets for the integration: `icon.png` / `icon@2x.png` and
  `logo.png` / `logo@2x.png` (WRGB channel order — warm white, red, green, blue),
  submitted to [home-assistant/brands](https://github.com/home-assistant/brands).

## [0.2.0] - 2026-12-07

### Added
- **Gamma** control exposed as a `number` entity (`number.aqlc_gamma`,
  range 1.0–9.9, step 0.1). Writes use read-modify-write against
  `api/settings/lights` so the channel names are preserved.
- Graphical **drag-to-edit** schedule card: drag points to move them,
  click an empty area to add a point, double-click a point to delete it,
  with snapping to the grid.
- API coverage for the device's REST surface: `settings_time()`,
  `latest_firmware_version()`, `upgrade_progress()`,
  `set_settings_lights()`, and `set_gamma()`.

### Changed
- Coordinator now stores the full `lights_settings` payload and refreshes it
  after a gamma write.

## [0.1.1] - 2026-11

### Fixed
- `DeviceInfo` import path (`device_registry`, not `device_info`).

### Changed
- Re-enabled the HACS validation CI job now that the repository is public.

## [0.1.0] - 2026-11

### Added
- Initial AQLC Home Assistant custom integration: `DataUpdateCoordinator`,
  config flow, and `light` / `select` / `sensor` platforms for the
  Lukawi / WILUKA ESP32 LED controller.
- Services for creating and running daily (`DAILYG`) programs.
- Test suite and CI.

[0.2.2]: https://github.com/adurrio/aqlc-homeassistant/releases/tag/0.2.2
[0.2.1]: https://github.com/adurrio/aqlc-homeassistant/releases/tag/0.2.1
[0.2.0]: https://github.com/adurrio/aqlc-homeassistant/compare/0.1.1...0.2.1
[0.1.1]: https://github.com/adurrio/aqlc-homeassistant/compare/a868b7b...ee60a4a
[0.1.0]: https://github.com/adurrio/aqlc-homeassistant/commits/a868b7b
