# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.5.20] - 2026-12-22

### Fixed

- EVT800, EVT1600 and EVT1800 deliver data again. The input limit added in
  1.5.19 was rounded down, to one input on an EVT800 and three on an EVT1600 or
  EVT1800, so every frame of these models was dropped.
- Inverters that push `0x1004` telemetry are read, and manual setup accepts live
  data with a valid checksum and the matching serial when the status read stays
  silent ([#27](https://github.com/JImmyB0nes/Envertech_local/issues/27)).
- The earnings sensors use `state_class: total`, the only one Home Assistant
  allows for money, and the manifest is no longer read inside the event loop
  ([#28](https://github.com/JImmyB0nes/Envertech_local/issues/28)).
- Total energy holds while an input is not reported for a moment. It used to
  drop by that input's lifetime energy, which the statistics count as a reset.
- Setup no longer waits for the power-limit read, which could delay all values
  by more than two minutes. The limit is also read after sunrise when Home
  Assistant was started at night. Until now it stayed unavailable until a reload.
- Daily, monthly and yearly values and today's earnings turn over at midnight
  while the inverter sleeps, not with its first packet in the morning.
- A new electricity price applies to today's earnings at night as well.
- The day's peak survives a restart while the inverter is offline.
- A power limit the inverter does not confirm is shown as an error, not only
  written to the log.

### Changed

- Requires Home Assistant 2024.12. Older releases could not load the
  integration or open its options, although 2024.6 was stated.

## [1.5.19] - 2026-11-30

### Fixed

- A panel that stopped answering stays gone. Setup merged the entity registry
  into the panels the inverter currently reports, so every input ever seen was
  re-created on every restart. One frame with thirteen inputs had registered
  nine phantoms and they came back for the life of the entry, which is why
  removing them from the registry and restarting did not help. Live data now
  wins, and the registry is only the fallback for a device that is silent at
  setup, where its counters still need their entities.
- A silent inverter no longer shows every registered input. The card fell back
  to the whole registry when no panel answered, so the input count followed
  whatever had ever been registered and phantom tiles appeared every night and
  vanished at sunrise. Nothing answering now means nothing shown.
- A frame carrying more inputs than the hardware can have is dropped whole.
  One input contributes 500 W, so a 2000 W box has at most four. Guessing which
  half of a doubled reply is real would publish wrong totals either way, and
  one such frame is what turned into the 192.872 kWh jump. No limit is applied
  for a serial of an unknown family, so a real panel is never dropped over a
  guess.
- A removed panel no longer renumbers the ones after it. The card derived the
  input number from the position in the array, so deleting an input shifted the
  name, colour and chart series of every later one onto the wrong panel. The
  registry index is carried along now and wins over the array position.
- A registry call that never settles no longer leaves the card without devices
  until it is mounted again.
- A counter whose entity was deleted no longer reports its last value forever.
- A rating published as text is read as a number instead of falling back to the
  model profile.

## [1.5.18] - 2026-11-29

### Fixed

- A padded data response no longer invents inputs. The gateway answers a data
  request with the module blocks it has, padded out to the requested count, and
  a second reader on the same port makes it answer twice over. Either way the
  surplus blocks carry a serial of `00000000`. The parser used to read the panel
  count from the frame length alone, so one 438-byte frame became thirteen
  inputs: phantom entities landed in the registry, the card showed thirteen
  tiles, and the totals summed the unreadable energy of blocks that do not
  exist. On 29.11. that produced a single jump of 192.872 kWh on a day that
  produced 4.27 kWh. Blocks with an empty serial are now dropped when the frame
  carries a real module alongside them, and the totals are summed over the
  blocks that were actually read. A frame that carries no serial at all is
  passed through unchanged, so a quiet inverter still reports what it has.

## [1.5.17] - 2026-11-29

### Fixed

- The overview keeps its figures through the night. Counters (lifetime energy,
  day, month, year, earnings) hold the last value they reported while the
  inverter is offline instead of turning into dashes. Instantaneous values
  (power, voltage, temperature, the day's peak, utilisation) still go
  `unavailable`, because a stale reading would be a lie. The counters also keep
  their value when a panel drops out of the stream rather than reporting a
  missing reading as zero.
- Manual setup no longer reports a working inverter as unreachable. The status
  read answers on only part of the fresh connections, so the probe now makes a
  few short attempts instead of one.
- A lifetime reading is folded into the day, month, year and today's earnings
  once per stream packet. Home Assistant reads a state more than once per
  update, and the old code counted the rollback streak per read, so three reads
  of one dip confirmed a counter reset that never happened.

### Added

- The power-limit sensor publishes the hardware rating of the model as
  `rated_power`. The card uses it for the share-of-rated bars, so a new hardware
  family added to `power.py` can no longer leave the card showing a wrong cap.

## [1.5.16] - 2026-11-29

### Fixed

- The combined overview no longer keeps yesterday's peak after midnight. A peak
  from before local midnight is dropped on the next draw, and a clock refreshes
  the charts even when no sensor state changes.
- Saving the electricity price no longer restarts the inverter socket. The
  stream reconnects only when the poll interval itself changes.
- On a single inverter, "share of rated power" uses the model rating. The gauge
  still follows the limit that is set. Power utilisation goes unavailable while
  the inverter is offline, instead of keeping the last percentage, and it is no
  longer classified as a power factor.
- One low lifetime-energy sample no longer resets today, this month and this
  year. The offset moves only after three low samples in a row. A missing
  restored offset stays unknown instead of becoming 0. Frames with a bad
  checksum are ignored.
- Hiding an input that has no live power keeps the hardware index, so the
  remaining names, colours and open rows stay on the same input.
- Manual setup accepts only an 8-character hex serial and checks that the
  inverter answers a status read.

## [1.5.15] - 2026-11-29

### Fixed

- The options dialog opens again. Home Assistant rejects a price step below
  0.001, so step `0.0001` made the settings page answer 400 Bad Request before
  the form was sent. The price field now uses step `any` and still accepts a
  price such as 0.3155.
- The overview peak no longer sticks to the first sample after midnight. The
  comparison used the point object instead of its watts.
- The peak tile no longer stamps a new live peak with an older history time.
  The clock is the history time when that peak is the number on the tile, and
  the current time when live power has gone past it.
- A long inverter name on the overview no longer collides with the model and
  limit chips. The chips wrap onto their own line.

### Changed

- The README screenshots show the current card, including the model chips and
  the peak, month and year tiles.

## [1.5.14] - 2026-11-29

### Changed

- The combined overview shows each inverter's model beside its name. A single
  inverter shows the same name under the title. The generic label
  Microinverter stays hidden.
- The options dialog names the poll interval and the electricity price in
  English, German and Polish. The interval is a dropdown, and the price field
  shows the Home Assistant currency per kWh.
- The README lists every EnverView limit family, from EVT350 to EVT2500.
- `protocol/README.md` and the read-only script are in English.

## [1.5.13] - 2026-11-29

### Changed

- Power-limit steps follow the inverter serial, the same way EnverView 4.1.23
  does. The first and the third digit pick the table. A matching serial wins
  over the firmware. Unknown serials keep the 2000 W table, except firmware
  `127/125`, which still uses the EVT1000 table. The device model uses the
  same rule. The full tables are in `protocol/README.md`.
- The overview bar and the combined gauge use that serial rating. One EVT1000
  and three EVT2000SE still add up to 7000 W. Each panel bar stays 500 W.
  The gauge on a single inverter still follows the limit that is set.

### Fixed

- On an EVT1000, 800 W is wire code `0x03` and 900 W is `0x0D`. The previous
  release mapped those two steps to `0x06` and `0x07`, which belong to the
  2000 W table (1600 W and 1800 W). The codes come from EnverView 4.1.23.
  Only the full-cap code `0x00` was read back from an inverter.

## [1.5.12] - 2026-11-29

### Added

- The row below the three tiles is no longer a flat text line. Peak, month and
  year are compact tiles with an icon, a value and a second line that puts the
  number in context: peak shows the time it reached and its share of the rated
  power, month and year show the average per day. A thin meter under each tile
  reads as the share of rated power for the peak and as the elapsed part of the
  month or year, so a value below its own average is visible at a glance.
  Translated for English, German and Polish.

## [1.5.11] - 2026-11-29

### Added

- Firmware `127/125` is recognised as an EVT1000: 1000 W rated power and
  power-limit steps 300, 400, 600, 700, 720, 800, 820, 900 and 1000 W.
  Firmware `164/125` is an EVT2000SE and keeps the 2000 W steps. The device
  model in Home Assistant follows that firmware. The overview bar and the
  combined gauge use each inverter's own rating, so one EVT1000 and three
  EVT2000SE add up to 7000 W.

### Changed

- A power limit read before the first data frame is decoded again once the
  firmware string arrives. The same wire code is 2000 W on an EVT2000SE and
  1000 W on an EVT1000. Unknown firmware keeps the 2000 W table.

## [1.5.10] - 2026-11-29

### Changed

- Opening one input in the two-column layout opens the input beside it, and
  closing one closes that neighbour. A single open card no longer leaves an
  empty box in the same row.

## [1.5.9] - 2026-11-29

### Fixed

- A single TCP read that contains more than one inverter frame is no longer
  parsed as one long frame. The extra bytes were registered as further
  inputs, so an inverter could show 5 or 13 inputs instead of the 4 or 2 it
  actually has. The card also hides an input that has no live power while
  the others are reporting.

### Added

- The combined overview shows each inverter's power limit beside its name.
  The number on the right stays the live output.
- A bar for each day of the current month sits under the daily yield and the
  last seven days. The badge is the month's total. Hover a bar for that day.

### Changed

- Setup, entity names and diagnostic states follow the selected language
  (English, German and Polish). The manual-entry choice, each input sensor
  (for example "Eingang 1 Leistung") and the energy-meter states are no longer
  fixed English. The two diagnostic sensors now report `single_phase`,
  `three_phase` and `not_set`; the card picker uses the browser language.

## [1.5.8] - 2026-11-29

### Fixed

- Power bars use the rated output instead of the highest live value. Each
  inverter bar fills against 2000 W, and each input bar against 500 W, so a
  quiet inverter no longer looks fully loaded. The overview gauge adds 2000 W
  per inverter: four inverters scale to 8000 W.

## [1.5.7] - 2026-11-29

### Fixed

- The power-limit control stays unavailable on every inverter. The status read
  went out as raw bytes and gave up after the first quiet connection, so the
  limit was never learned and the select stayed gray. Commands are now sent as
  uppercase ASCII hex, and a silent socket is tried again, the same way the
  working local integration reads the limit.

## [1.5.6] - 2026-11-29

### Fixed

- The chart legend and hover tooltip keep the right input names when a panel is
  missing from the 24-hour curve. A panel that was offline for most of the day
  drops out of the chart, and the remaining panels no longer shift onto the
  wrong names.

## [1.5.5] - 2026-11-28

### Changed

- Power charts stay within the measured values. A steep rise no longer draws the line past the real peak.
- In the combined overview, tapping an inverter row opens that inverter. It no longer opens the entity dialog.
- Input names can be set in the card editor. A blank name stays Input 1, Input 2, and so on.
- Open panel details are remembered for each inverter in this browser, including after a reload or after switching inverter.

## [1.5.4] - 2026-11-28

### Changed

- Panel details on a single inverter start collapsed. Each input still shows its power. Open one input, or all of them, for voltage, temperature and energy. Switching inverter folds them again.

## [1.5.3] - 2026-11-28

### Added

- The Envertech Inverter card opens on a combined overview when more than one
  inverter is installed. Live power, today's energy, earnings, the month and
  the year are sums. Peak power is the high point of the combined curve.
  The flow lists each inverter. The 24-hour chart draws that total plus one
  line per inverter, and today's yield and the last seven days are sums.
  Inputs and the power-limit control stay on a single inverter. Hovering a
  chart shows the values at that point.

### Fixed

- A removed inverter no longer falls through to another inverter's power
  limit. Totals in the overview keep the last known value when one inverter
  drops offline; live power does not. A gap in the power history stops
  holding the last watts, and today's yield ignores the previous day. Chart
  axes, tooltips and the seven-day bars follow the dashboard language. Hover
  stays in place while the card refreshes.

## [1.5.2] - 2026-11-28

### Changed

- The Envertech Inverter card is laid out as an overview: inputs feed the
  inverter, a power gauge shows output, and chips cover today's energy and
  earnings. Below that are a 24-hour chart, today's yield beside the last
  seven days, panel cards and the power-limit control.
- Panel cards fold one by one or all at once. They start open.

## [1.5.1] - 2026-11-28

### Added

- **Envertech Inverter Lovelace card.** It is installed with the integration
  and shows up in the card picker. One card covers live power, the panels,
  today's energy and earnings, a 24-hour power graph, the last seven days,
  panel details and the power-limit control. No extra frontend plugins.

## [1.5.0] - 2026-11-28

### Added

- **Power limit.** A select entity reads and sets the inverter output cap.
  Choices are 600, 800, 1200, 1400, 1440, 1600, 1640, 1800 and 2000 W.
  The write uses its own short connection, so the live stream keeps running.
  The new value is reported only after the inverter confirms it.
- **Online** binary sensor (`connectivity`) for automations.
- **Peak power today** for the whole inverter and for each panel. The peak
  resets at local midnight and is restored after a restart.
- **Total earnings** and **Earnings today**, from lifetime and daily energy
  multiplied by an electricity price. Set the price under
  **Configure** (`price_per_kwh`, default 0.30). The unit follows the Home
  Assistant currency.
- **Maximum power** and **Power utilisation** (current power as a percentage
  of the active limit).
- Diagnostic sensors, disabled by default: energy meter type and measured phase.
- `strings.json` for the entity and config-flow strings.

## [1.4.0] - 2026-11-24

### Changed

- **Integration domain renamed from `envertech_local` to `envertech_inverter`.**

### Action required

- Existing installations must re-add the integration after updating: remove the old entry,
  update to 1.4.0, restart Home Assistant, and configure it again via the config flow.
  See the note in the README.

## [1.3.10] - 2026-11-19

### Fixed

- **Discovery only searched the network behind the default route.** Up to 1.3.6
  the `envertech-local` library broadcast from every local IPv4 address; the
  stdlib rewrite in 1.3.7 sent a single broadcast, so inverters on a second
  network/VLAN that Home Assistant is attached to were no longer found. The
  broadcast is again sent from every address, taken from Home Assistant's
  `network` integration (only adapters enabled under *Settings → System →
  Network*). Without any, the default route is used as before.
- **Deprecation warning on Home Assistant 2026.8+:** `sensor.py` used
  `device_registry.async_get_device()`, which logs a warning and stops working
  in Home Assistant 2027.8. It now uses `async_get_device_by_identifier()` when
  available and falls back to `async_get_device()` on older releases.

### Changed

- `manifest.json`: `dependencies` now lists `network`.

## [1.3.9] - 2026-11-19

### Fixed

- **Config flow still answered `500 Internal Server Error` on Home Assistant
  2026.11.** The forms used plain Python functions (`_validate_port`,
  `_validate_ip`) as schema validators. Home Assistant 2026.11 serialises every
  form schema for the frontend and rejects such functions with
  `ValueError: unable to serialize schema: <function _validate_port ...>`.
  This code was unchanged since before 1.3.4, so earlier releases were affected
  too on current Home Assistant; 1.3.7 and 1.3.8 fixed real but different bugs
  that hit the same error page. The port now uses
  `vol.All(vol.Coerce(int), vol.Range(min=1, max=65535))`, the IP address is a
  plain `str` field validated inside the step (new `invalid_ip` /
  `invalid_serial` errors, translated in en/de/pl).
  Fixes [#4](https://github.com/JImmyB0nes/Envertech_local/issues/4) and
  [#5](https://github.com/JImmyB0nes/Envertech_local/issues/5).
- Discovery ran again on every form submit, adding up to 5 s and failing with
  `cannot_connect` when the inverter missed the second broadcast. It now runs
  once when the form is shown and the result is reused on submit.
- Added `tests/test_config_flow_schema.py`: opens every config/options form and
  serialises its schema with `voluptuous_serialize`, so a non-serialisable
  validator fails CI instead of the user's setup.

## [1.3.8] - 2026-11-19

### Fixed

- **Config flow raised `NameError`, Home Assistant answered `500 Internal Server
  Error`.** `async_step_user()` passed `DISCOVERY_TIMEOUT` to
  `discover_devices()` without importing it from `const.py`, so the first step of
  the flow aborted before the form was ever shown. Reported as *"Der
  Konfigurationsfluss konnte nicht geladen werden: 500 Internal Server Error"*
  and the reason the 500 persisted after 1.3.7.
  Fixes [#5](https://github.com/JImmyB0nes/Envertech_local/issues/5).
- Added `tests/test_module_names.py`, an AST check that fails when any module of
  the package uses an `UPPER_CASE` constant it neither imports nor defines. The
  same class of bug can no longer ship unnoticed.

## [1.3.7] - 2026-11-19

### Fixed

- **Setup failed with `500 Internal Server Error` on current Home Assistant OS
  releases.** The integration depended on the `envertech-local` library, which
  pulls in [`netifaces`](https://pypi.org/project/netifaces/) - a C extension last
  released in 2021, with wheels only up to CPython 3.9 and a `distutils` based
  build. It cannot be installed on Home Assistant 2026.11 (Python 3.14), so
  importing the config flow raised `ModuleNotFoundError`.
  Fixes [#4](https://github.com/JImmyB0nes/Envertech_local/issues/4).
- `sensor.py` used `async_get_device_by_identifier()`, which exists only from
  Home Assistant 2026.8 on, although the manifest advertises 2024.6.0. Replaced
  with `async_get_device()`, which works across the whole supported range.
- The options update listener is now unregistered on unload. Reloading an entry
  no longer stacks listeners and unloading no longer logs a `KeyError`.

### Added

- `protocol.py`: command builders, checksum and frame parser reimplemented with
  the standard library. Frames and scaling factors are byte-identical to the old
  library and covered by new tests.
- `discovery.py`: UDP discovery on ports 48889/48899 with plain `asyncio` and
  `socket`, without enumerating network interfaces.

### Changed

- `manifest.json`: `requirements` is empty, the integration has no third-party
  dependency anymore.
- `coordinator.py`: removed the 30 s polling tick. The stream pushes updates as
  soon as a packet arrives, so the periodic refresh only added wakeups.

## [1.3.6] - 2026-11-14

### Changed

- Repository moved to `JImmyB0nes/Envertech_local`. Issue tracker, documentation
  links and `codeowners` updated accordingly, copyright holder in `LICENSE` set
  to `JImmyB0nes`.

## [1.3.5] - 2026-11-08

### Added

- HACS validation and hassfest workflows restored, both required for the
  integration to be accepted into the HACS default catalog.

## [1.3.4] - 2026-11-08

### Added

- Poll interval configurable per config entry (5 / 10 / 30 s) via the options
  flow; the stream is restarted with the new value on change.
- IPv4 address and TCP port are validated in the config flow.
- Options flow registered through `async_get_options_flow`, so the poll interval
  is editable from the integration page.
- Device lookup passes `config_entry_id`, and `last_reset` no longer raises
  `ValueError` on `TOTAL_INCREASING` sensors.

## [1.2.0] and earlier

The history before 1.3.4 belongs to the upstream project and is documented in
[Kaiserdragon2/Envertech_local](https://github.com/Kaiserdragon2/Envertech_local).
Notable points carried over:

- 1.1.2 - auto-reconnect with backoff, entities are created even when the
  inverter is unreachable at startup
  ([#8](https://github.com/Kaiserdragon2/Envertech_local/pull/8)).
- 1.2.0 - panel cleanup, rollback rebase, reconnect tracking, native
  `last_reset`, and stable entity/device unique ids so renaming the display name
  does not break existing setups.
