<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/JImmyB0nes/Envertech_local/main/docs/brand/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/JImmyB0nes/Envertech_local/main/docs/brand/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/JImmyB0nes/Envertech_local/main/docs/brand/banner-dark.svg">
    <img src="https://raw.githubusercontent.com/JImmyB0nes/Envertech_local/main/docs/brand/banner-light.svg" alt="Envertech Local. Power, yield and earnings from Envertech microinverters in Home Assistant, read over local TCP." width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/JImmyB0nes/Envertech_local/releases/latest"><img src="https://img.shields.io/github/v/release/JImmyB0nes/Envertech_local?style=flat-square&labelColor=2b2e36&color=ff6a33&label=release" alt="Latest release"></a>
  <a href="https://github.com/JImmyB0nes/Envertech_local/releases"><img src="https://img.shields.io/github/downloads/JImmyB0nes/Envertech_local/total?style=flat-square&labelColor=2b2e36&color=ff6a33&label=downloads" alt="Release downloads"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-integration-ff6a33?style=flat-square&labelColor=2b2e36&logo=homeassistant&logoColor=white" alt="Home Assistant: integration">
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-custom-ff6a33?style=flat-square&labelColor=2b2e36" alt="HACS: custom"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-ff6a33?style=flat-square&labelColor=2b2e36" alt="license: MIT"></a>
  <a href="https://git.jimmybones.de/jimmybones/Envertech_local"><img src="https://img.shields.io/badge/mirror-Forgejo-ff6a33?style=flat-square&labelColor=2b2e36&logo=forgejo&logoColor=white" alt="mirror: Forgejo"></a>
  <img src="https://komarev.com/ghpvc/?username=JImmyB0nes&repo=Envertech_local&label=views&color=ff6a33&style=flat-square" alt="README views">
</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#supported-models">Models</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#dashboard-card">Dashboard card</a> ·
  <a href="#sensors">Sensors</a> ·
  <a href="#energy-dashboard">Energy Dashboard</a> ·
  <a href="#troubleshooting">Troubleshooting</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/overview-light.png">
    <img src="docs/images/overview-light.png" alt="Envertech Inverter card, combined overview of two inverters. Example data." width="880">
  </picture>
</p>

<p align="center">
  <em>Combined overview when more than one inverter is set up. The pictures follow light and dark mode. They use the German interface and example data. In Home Assistant the card uses your own language.</em>
</p>

Integration domain: `envertech_inverter`. Home Assistant reads the inverter over TCP on your local network. No cloud account is required.

The integration supports every micro-inverter family EnverView 4.1.23 can limit. The model comes from the serial number, not from a text the inverter sends. The wire format and a read-only script are in [protocol/README.md](protocol/README.md).

---

## Features

- **100 % local**: a persistent TCP connection to the inverter (default port `14889`), polled every 5 seconds (adjustable: 5/10/30 s)
- **Automatic discovery** of inverters on your network (UDP broadcast), with a manual setup option as fallback
- **Per-panel live values**: DC input voltage, power, energy, temperature, grid voltage and grid frequency
- **System totals**: total power and lifetime energy
- **Daily / monthly / yearly energy** sensors that survive restarts
- **Energy Dashboard ready**: all energy sensors use `device_class: energy` and `state_class: total_increasing`
- **Peak power today**, for the inverter and for each panel, reset at local midnight
- **Every EnverView limit family**: EVT350 through EVT2500, recognised from the serial number. The list is in [Supported models](#supported-models)
- **Power limit**: read and set the output cap. Each model has its own steps
- **Earnings** from produced energy and a price you set (currency from Home Assistant)
- **Online** status for automations
- **Dashboard card** installed with the integration (no extra HACS cards). Several inverters open on a combined overview
- Translations: **English, German and Polish**
- Installable via **HACS**, with no YAML to write

<a id="supported-models"></a>

## Supported models

Envertech does not put a model name on the wire. EnverView 4.1.23 picks the limit table from the serial number: the **first digit** and the **third digit**. `30852268` is `3` and `8`, so it is an EVT2000SE. `30719248` is `3` and `7`, so it is an EVT1000. `0x00` is always the top step of that family.

The app's own label for the 2000 W families is EVT2000. This integration keeps the name **EVT2000SE** for those two families. Every other name matches the app. A matching serial wins over the firmware. The same name is stored on the Home Assistant device and shown on the dashboard card.

| Digits | Model | Rated | Limit steps |
| --- | --- | --- | --- |
| `3` `4` | EVT400 | 400 W | 150, 200, 300, 350, 360, 400 W |
| `3` `5` | EVT800 | 800 W | 300, 400, 600, 700, 720, 800 W |
| `3` `6` | EVT2000SE | 2000 W | 600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000 W |
| `3` `7` | EVT1000 | 1000 W | 300, 400, 600, 700, 720, 800, 820, 900, 1000 W |
| `3` `8` | EVT2000SE | 2000 W | same steps as `3` `6` |
| `3` `9` | EVT500 | 500 W | 150, 200, 300, 350, 360, 400, 410, 450, 500 W |
| `4` `0` | EVT1600 | 1600 W | 600, 800, 1200, 1400, 1440, 1600 W |
| `4` `1` | EVT1800 | 1800 W | 600, 800, 1200, 1400, 1440, 1600, 1640, 1800 W |
| `4` `2` | EVT2400 | 2400 W | 600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000, 2400 W |
| `4` `3` | EVT350 | 350 W | 150, 200, 300, 350 W |
| `4` `4` | EVT410 | 410 W | 150, 200, 300, 350, 360, 400, 410 W |
| `4` `5` | EVT450 | 450 W | 150, 200, 300, 350, 360, 400, 410, 450 W |
| `4` `6` | EVT2500 | 2500 W | 600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000, 2400, 2500 W |

On an EVT1000, 800 W is wire code `0x03` and 900 W is `0x0D`. Those two codes are not half of the EVT2000SE steps. The code for every step is in [protocol/README.md](protocol/README.md).

If the serial matches none of these families, the integration keeps the 2000 W table. The one exception is firmware `127/125`, which uses the EVT1000 table. Firmware `164/125` with an unknown serial stays an EVT2000SE. Anything else stays the generic label *Microinverter* until a serial or one of those two firmwares is known. The number of inputs does not select the model: an EVT800 also has two inputs.

EnverView also shows other product names, including EVT150, EVT200, EVT300 and EVT360. Those names are a label in a frame this integration does not read, and they have no limit table of their own. The serial digits still select a row above.

The overview card scales each inverter to the rated power in this table. One EVT1000 and three EVT2000SE add up to 7000 W. Each panel bar stays 500 W.

## Installation

### HACS (recommended)

The integration is listed in the HACS default catalog as `envertech_inverter`. If your HACS does not show it yet, add it as a custom repository:

[![Add this integration as a HACS custom repository.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=JImmyB0nes&repository=Envertech_local&category=integration)

1. In HACS, go to **Integrations → ⋮ → Custom repositories** and add `https://github.com/JImmyB0nes/Envertech_local` (category: *Integration*).
2. Search for **Envertech Local**, click **Download** and wait for the installation to finish.
3. **Restart** Home Assistant.

### Manual

1. Download the [latest release](https://github.com/JImmyB0nes/Envertech_local/releases/latest).
2. Copy `custom_components/envertech_inverter` into `<config>/custom_components/` of your Home Assistant installation.
3. **Restart** Home Assistant.

Requires Home Assistant **2024.12.0** or newer.

## Configuration

The integration is set up entirely in the UI through a config flow:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=envertech_inverter)

1. Go to **Settings → Devices & services → Add integration** and choose **Envertech Local**.
2. **Discovery:** the integration spends about 5 seconds searching your network for inverters. It sends UDP broadcasts on ports `48889` (Ethernet/LOCALCON) and `48899` (Wi-Fi) from every network adapter enabled under **Settings → System → Network**. Every inverter it finds is listed as `IP — serial number`, except those already set up.
3. Pick your inverter and check the **TCP port** (default `14889`).
4. If nothing is found, choose **Manual entry** and enter:
   - **IP address** of the inverter/gateway
   - **Serial number**: the 8-character id of the inverter, for example `30852268`. The first and third digits select the [model](#supported-models)
   - **TCP port**: default `14889`
5. Add one config entry for each inverter/gateway. The serial number is the unique ID, so an inverter can't be added twice.

After setup, the inverter-wide sensors show up right away. Per-panel sensors are added automatically once the first data packet reports the panels. Until data arrives, sensors are `unavailable`.

> 💡 Home Assistant must be able to reach the inverter on TCP port `14889`. Discovery also needs UDP broadcasts to work, which usually means the same subnet or VLAN and `host` networking for Docker installs. Give the inverter a fixed IP address (DHCP reservation) in your router.

### Options

Each inverter has its own options. Open **Settings → Devices & services → Envertech Local → Configure**. The dialog follows the language of Home Assistant (English, German or Polish).

- **Poll interval**: every 5, 10 or 30 seconds. The default is 5 seconds. A longer interval reduces traffic when you run several inverters. Saving restarts the stream at once.
- **Electricity price**: price per kWh, used by **Total earnings** and **Earnings today**. The default is `0.30`. The field shows the currency configured in Home Assistant, for example `EUR/kWh`. Saving updates the earnings sensors without a restart.

<a id="dashboard-card"></a>

## Dashboard card

The integration ships its own Lovelace card. No extra cards from HACS. After you update and restart Home Assistant, open a dashboard, choose **Add card** and pick **Envertech Inverter**.

With one inverter the card fills itself in. With more than one, it opens on a **combined overview**: live power, yield, earnings and the charts are summed, and each inverter is its own row with its model and power limit beside the name. Pick an inverter in the dropdown, or tap its row, to see its inputs and power limit. Panel details start collapsed. Each input still shows its power, and you can open one input or all of them. The card remembers that choice for each inverter in this browser. The card editor can pin a device and name the inputs. A blank name stays Input 1, Input 2, and so on. A card that already has a saved device keeps showing that inverter.

The card follows the language of Home Assistant (English, German or Polish).

<p align="center">
  <img src="docs/images/overview-hover.png" alt="Tooltip on the combined 24-hour power chart. Example data." width="880">
</p>

<p align="center"><em>Move across a chart to read the total and each series at that moment. Example data.</em></p>

<p align="center">
  <img src="docs/images/single-dark.png" alt="One inverter, with inputs, panel details and the power limit. Example data." width="880">
</p>

<p align="center"><em>One inverter shows its inputs and the power limit. Panel details start collapsed. Those sections stay hidden on the combined overview. Example data.</em></p>

```yaml
type: custom:envertech-inverter-card
```

### Power limit

The device page has a **Power limit** dropdown. Choosing a value writes that cap to the inverter and shows it only after the inverter confirms the new limit. The steps are the row for that serial in [Supported models](#supported-models). **Maximum power** and **Power utilisation** show the active cap and how much of it the inverter is using. The overview row shows the same cap next to the model name.

## Sensors

The integration creates **one device per config entry** (`Envertech API <serial>`, manufacturer *JimmyBones*). The device model is the name from [Supported models](#supported-models). The firmware version is shown as the device's software version.

### Per panel / module

These are created for every input the inverter reports. The name follows the language of Home Assistant. In English the first input is **Input 1 power**, in German **Eingang 1 Leistung**, in Polish **Moc wejścia 1**. A new entity id is built from the device name. With Home Assistant set to English it looks like `sensor.envertech_api_<serial>_input_1_power`. An entity that already exists keeps its current id. A second inverter gets a numeric suffix when two ids would otherwise match.

| | Sensor (English name) | Key | Unit | Device class | State class | Notes |
| :-: | --- | --- | :-: | --- | --- | --- |
| 🔌 | Input n voltage | `input_voltage` | V | `voltage` | `measurement` | DC input voltage of the panel |
| ⚡ | Input n power | `power` | W | `power` | `measurement` | Current power of the panel/module |
| 🔋 | Input n energy | `energy` | kWh | `energy` | `total_increasing` | Lifetime energy of the module |
| 🌡️ | Input n temperature | `temperature` | °C | `temperature` | `measurement` | Temperature reported by the micro-inverter module |
| 🏭 | Input n grid voltage | `grid_voltage` | V | `voltage` | `measurement` | AC grid voltage measured by the module |
| 〰️ | Input n frequency | `frequency` | Hz | `frequency` | `measurement` | AC grid frequency |
| 🔝 | Input n peak today | `peak_power_daily` | W | `power` | `measurement` | Highest panel power since local midnight |
| 🆔 | Input n serial number | `mi_sn` | – | – | – | *Diagnostic* entity: serial number of the module |

Every per-panel sensor also has a `serial_number` attribute containing the module serial.

### Inverter / system

These sensors belong to the device. Their names are translated (English, German, Polish). With Home Assistant set to English, the entity IDs look like `sensor.envertech_api_<serial>_total_power`.

| | Sensor | Key | Unit | Device class | State class | Notes |
| :-: | --- | --- | :-: | --- | --- | --- |
| ⚡ | Total power | `total_power` | W | `power` | `measurement` | Sum of all panel powers |
| 🔋 | Total energy | `total_energy` | kWh | `energy` | `total_increasing` | Sum of all panel lifetime energies |
| 📅 | Daily energy | `energy_daily` | kWh | `energy` | `total_increasing` | Energy since local midnight |
| 🗓️ | Monthly energy | `energy_monthly` | kWh | `energy` | `total_increasing` | Energy in the current month |
| 📆 | Yearly energy | `energy_yearly` | kWh | `energy` | `total_increasing` | Energy in the current year |
| 🧠 | Firmware version | `firmware_version` | – | – | – | *Diagnostic* entity, format `x/y` |
| 🔝 | Peak power today | `peak_power_daily` | W | `power` | `measurement` | Highest total power since local midnight |
| 💶 | Total earnings | `earnings_total` | currency | `monetary` | `total` | Lifetime energy × price |
| 💶 | Earnings today | `earnings_today` | currency | `monetary` | `total` | Daily energy × price |
| 🎚️ | Maximum power | `max_power` | W | `power` | `measurement` | Active output cap read from the inverter |
| 📊 | Power utilisation | `power_percentage` | % | `power_factor` | `measurement` | Current power relative to the cap |
| 🔌 | Energy meter type | `emeter_type` | – | – | – | *Diagnostic*, disabled by default |
| 〰️ | Measured phase | `mi_phase` | – | – | – | *Diagnostic*, disabled by default |

**Online** is a binary sensor (`connectivity`) on the same device. **Power limit** is a select entity with the watt steps of that model.

Numbers are rounded to 2 decimal places. The **daily/monthly/yearly** sensors are derived from *Total energy*. When a new period starts, they store the current total as an offset. They keep `offset`, `period_marker` and `last_reset` as attributes and restore them after a restart, so values don't jump back to zero when Home Assistant restarts.

> The integration does **not** provide per-panel current (A), per-panel AC power or MPPT-specific values, because the inverter's local protocol doesn't report them.

## Energy Dashboard

1. Open **Settings → Dashboards → Energy**.
2. Under **Solar panels**, click **Add solar production**.
3. Select **`sensor.envertech_api_<serial>_total_energy`** (*Total energy*). If you want per-module statistics, add the individual *Input n energy* sensors instead.

Use *Total energy* rather than the daily/monthly/yearly sensors. The Energy Dashboard does its own period calculations. The period sensors are meant for cards and automations.

## Troubleshooting

<details>
<summary><strong>Setup fails with “500 Internal Server Error / Der Konfigurationsfluss konnte nicht geladen werden”</strong></summary>

Versions **≤ 1.3.6** depended on the `envertech-local` library, which pulls in
[`netifaces`](https://pypi.org/project/netifaces/) for device discovery. That C
extension was last released in 2021, ships wheels only up to CPython 3.9 and
still imports `distutils` (removed in Python 3.12). On current Home Assistant OS
releases it therefore cannot be installed, and opening the config flow raised an
import error that surfaced as `500 Internal Server Error`.

**Fixed in 1.3.7**: the integration no longer has any third-party dependency.
Protocol handling and discovery are implemented with the standard library only,
so nothing needs to be compiled on the target system. Update to 1.3.10 or newer.

A second, separate cause was reported for the same symptom: in 1.3.7 the config
flow read `DISCOVERY_TIMEOUT` without importing it, so the first step raised
`NameError` and Home Assistant again answered 500. Fixed in **1.3.8**, and a
regression test now fails if any module uses a constant it never imports.

The third and underlying cause, present in every release up to 1.3.8: the setup
forms used plain Python functions as validators. Home Assistant 2026.11 rejects
those when it sends the form to the browser
(`ValueError: unable to serialize schema: <function _validate_port ...>` in the
log). Fixed in **1.3.9**; every form schema is now checked by a test. After
updating, restart Home Assistant.

</details>

<details>
<summary><strong>No values after a Home Assistant restart (only a reload helped)</strong></summary>

Versions **≤ 1.1.1** could end up without values after a restart:

- If the inverter wasn't reachable within 60 seconds of startup, for example at night or because the network wasn't up yet, the sensors were never created.
- A dropped or silent TCP connection was never re-established.

This is fixed in **1.1.2** ([PR #8](https://github.com/Kaiserdragon2/Envertech_local/pull/8)):

- The connection now reconnects automatically with backoff (5 s up to 2 min).
- Sensors are created immediately and stay `unavailable` until data arrives.
- New panels are added as soon as they report.

Update to the latest version. If it still happens, please enable debug logging (see below) and open an issue [here](https://github.com/JImmyB0nes/Envertech_local/issues) or upstream.
</details>

<details>
<summary><strong>Sensors are <code>unavailable</code> at night</strong></summary>

Micro-inverters are powered by the panels, so they switch off when there is no sunlight. Instantaneous values (power, voltage, temperature, the day's peak) become `unavailable` while the inverter is offline and recover on their own in the morning. Counters keep the last value they reported, so total, day, month, year and earnings stay readable through the night instead of turning into dashes.
</details>

<details>
<summary><strong>No inverter found during setup</strong></summary>

- Discovery relies on UDP broadcast, which doesn't cross VLANs/subnets or Docker bridge networks. Use **Manual entry** instead.
- Check that the inverter is powered (daylight!) and connected to your network.
- Check that port `14889` is reachable: `nc -vz <inverter-ip> 14889`.
</details>

<details>
<summary><strong>Per-panel sensors are missing</strong></summary>

Panel sensors are created when the inverter first reports the panel. If the inverter was offline when you set it up, they appear automatically as soon as it sends data. No reload is needed from 1.1.2 on.
</details>

<details>
<summary><strong>Enable debug logging</strong></summary>

Add this to `configuration.yaml` and restart:

```yaml
logger:
  default: info
  logs:
    custom_components.envertech_inverter: debug
    envertech_inverter: debug
```

You can also use **Settings → Devices & services → Envertech Local → ⋮ → Enable debug logging**, reproduce the problem and then disable it again to download the log.
</details>

## Other hardware

The local TCP port `14889` is what this integration speaks. The model list above is every limit family from EnverView 4.1.23. An EnverBridge or a monitor uses a different conversation and is not covered.

Does a serial fall outside the table, or does a frame look different? Please [open an issue](https://github.com/JImmyB0nes/Envertech_local/issues) and include the serial number, the firmware version and, if possible, anonymized debug logs.

## Contributing

Bug reports, ideas and pull requests are welcome:

- [Report an issue](https://github.com/JImmyB0nes/Envertech_local/issues)
- [Open a pull request](https://github.com/JImmyB0nes/Envertech_local/pulls)
- Run the unit tests locally with `pip install pytest && pytest -q`. They do not need Home Assistant. GitHub Actions runs the HACS and hassfest checks on every push and pull request. The unit tests stay local.
- Star the repository if you find it useful

## License

Released under the [MIT License](LICENSE).

---

<p align="center">
  <sub><a href="https://jimmybones.de">jimmybones.de</a> · <a href="https://github.com/JImmyB0nes">More projects by JImmyB0nes</a></sub>
</p>
