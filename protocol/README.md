# Reading an inverter

This folder documents the local Envertech protocol used by the integration. Limit steps follow the serial number, as in EnverView 4.1.23.

Python 3.11 or newer is enough. Home Assistant does not have to be installed. The script loads only the protocol modules and leaves `homeassistant` out. Run it from the repository:

```bash
python protocol/read_inverter.py discover
python protocol/read_inverter.py read --ip 192.168.1.50
python protocol/read_inverter.py read --ip 192.168.1.50 --sn 12345678 --raw
python protocol/read_inverter.py watch --ip 192.168.1.50 --count 3
python protocol/read_inverter.py frame --sn 12345678
```

`discover` and `read` have to run on the same LAN as the inverter. Broadcasts do not cross a router. `--json` writes the same fields as JSON. `--raw` appends the frames as hex.

## What is on the wire

A data frame holds only the live state and the energy counters of the inputs:

| Field | Where |
| --- | --- |
| Firmware, two numbers `A/B` | Header, byte 10 and byte 12 |
| Energy-meter type, phase, anti-backfeed | Header, bytes 14, 15 and 16 |
| Per input: module serial, DC voltage, power, energy counter, temperature, grid voltage, frequency | 32-byte block from byte 20 |
| Total power and total energy | Added by the parser. Not a field of their own in the frame |

The inverter serial is bytes 6 to 9. It is the same 8-character hex id as in the UDP reply.

The inverter does not send these values. The integration calculates them:

- Daily, monthly and yearly energy, from the running energy counter and a stored offset
- Earnings, from the energy and the electricity price
- Peak power since midnight
- Utilisation in percent, from the current power and the limit that was read
- The model name. It comes from the first and the third digit of the serial. The frame has no model text, and neither does the UDP reply

## Ports

| Path | Port | Direction | Contents |
| --- | --- | --- | --- |
| UDP | 48899 | Broadcast or to the IP | Wi-Fi module. The request is the text `www.usr.cn`. The reply is text `ip,mac,serial` |
| UDP | 48889 | Broadcast or to the IP | LOCALCON/Ethernet. The request is the text `LOCALCON-1508-READ`. The reply is binary: IP in bytes 0–3, serial in bytes 6–9 |
| TCP | 14889 | To the inverter | Data, status, and the live connection |

The MAC in the Wi-Fi reply belongs to the Wi-Fi module, not to an inverter model. Wi-Fi units here answered on 48899. A LOCALCON-only gateway answers on 48889. If the direct query returns nothing, pass the id from Home Assistant with `--sn`. It is exactly 8 hex characters.

`discover` sends both UDP requests as broadcasts and prints each serial once. `read` without `--sn` sends the same requests only to the given IP.

## Frames

Every command and every reply uses the same envelope.

| Byte | Meaning |
| --- | --- |
| 0 | Start, always `0x68` |
| 1–2 | Length of the whole frame, big-endian, including the checksum and the end byte |
| 3 | Second start byte, always `0x68` |
| 4–5 | Control code, big-endian |
| 6–9 | Inverter id, 4 bytes, as 8 hex characters |
| after that | Payload, depending on the command |
| second to last byte | Checksum |
| last byte | End, always `0x16` |

The checksum is the low byte of the sum of every byte before it, plus `0x55` (85). The end byte and the checksum itself are not included. `frame --sn 12345678` prints the requests the script knows, without sending them:

```text
Data request 0x1077, 32 bytes
680020681077123456780000000000000000000000000000000000000000E016

Status request and end command 0x1041, 22 bytes
6800166810411234567800000000000000000000A016
```

The 32 bytes of the data request are 4 bytes of envelope, 2 bytes of command, 4 bytes of id, 20 padding bytes `0x00`, the checksum and the end. The 22 bytes of `0x1041` have 10 padding bytes instead of 20.

## Two ways to write on the wire

The inverter replies in binary. A request in this integration has two forms, and both get a binary reply:

- The one-shot query (`read`, and in the integration the read and the write of the limit) sends the frame as uppercase ASCII hex. The byte `0x68` becomes the two characters `68`. That is `encode_tx`.
- The live poll (`watch`, and the integration's open TCP connection) sends the same data frame as raw bytes, not as text. On close it writes `0x1041` as binary too. That command on the open connection ends the session.

`0x1041` therefore means two things, depending on the connection:

- On a **new** TCP connection the inverter replies with the status frame `0x1006`. That frame carries the power limit.
- On the **already open** data connection, `0x1041` is the command that ends it. The integration therefore never reads the limit on the same socket as the live data.

The status reply arrives on only some connections. The integration tries seven times, with a 15-second wait and an 8-second pause. The script tries the data reply three times (8 seconds, 1 second pause) and the limit five times (8 seconds, 2 seconds pause). If the limit stays empty, the measurements are still valid. Run `read` again.

One TCP read can contain several frames in a row. The length in bytes 1–2 splits them. Reading the buffer as one frame would create ghost inputs. `watch` and the one-shot query split with the same function as the integration.

## Control codes

| Hex | Decimal | Who | Meaning |
| --- | --- | --- | --- |
| `0x1077` | 4215 | Request | Ask for data |
| `0x1051` | 4177 | Reply | Data frame, one block per input |
| `0x1004` | 4100 | Push | Telemetry some units send on their own (issue #27). Read with the input blocks of `0x1051`; its header is not documented |
| `0x1041` | 4161 | Request | Status on a new connection, otherwise end the connection |
| `0x1006` | 4102 | Reply | Status, 32 bytes. Byte 14 is the limit code |
| `0x1137` | 4407 | Request | Write a limit. One payload byte, the code. The script does not send this |

## Data reply `0x1051`

The number of inputs is not a counter in the header. It follows from the frame length:

```text
inputs = (frame length - 22) / 32
```

22 is the fixed part: 20 header bytes plus the checksum plus the end. Two inputs are 86 bytes, four inputs are 150 bytes. That is the length of the frame, not the number of modules that are producing power right now.

The header, byte by byte. The "read" column is the value from an EVT2000SE with firmware `164/125` and from an EVT1000 with firmware `127/125`. The frame contains no ASCII text. The UDP reply stays `ip,mac,serial`.

| Byte | Read, 4 inputs | Read, 2 inputs | Meaning |
| --- | --- | --- | --- |
| 0 | `0x68` | `0x68` | Start |
| 1–2 | `0x0096` = 150 | `0x0056` = 86 | Length of the whole frame |
| 3 | `0x68` | `0x68` | Second start byte |
| 4–5 | `0x1051` | `0x1051` | Control code of the data reply |
| 6–9 | 4-byte id | 4-byte id | Serial number, 8 hex characters |
| 10 | `0xA4` = 164 | `0x7F` = 127 | First firmware number |
| 11 | `0x01` | `0x0A` | No known meaning. Stable on these two units, see below |
| 12 | `0x7D` = 125 | `0x7D` = 125 | Second firmware number. The display is byte 10 `/` byte 12 |
| 13 | `0x51` | `0x51` | No known meaning. The same on these two units, so it does not tell them apart. A public frame of another model carries `0x00` here |
| 14 | `0x00` | `0x00` | Energy meter: `0` none, `1` single-phase, `3` three-phase |
| 15 | `0x00` | `0x00` | Phase: `0` not set, `1` A, `2` B, `3` C |
| 16 | `0x00` | `0x00` | Anti-backfeed: `1` on, otherwise off |
| 17 | `0x00` | `0x00` | Show the anti-backfeed button: `1` yes, otherwise no. Off on both units |
| 18–19 | `0x00` | `0x00` | No known meaning. Zero on both units |

Byte 11 is not a model byte. It differs between these two units (`0x01` against `0x0A`), but a public capture of an EVT800 also carries `0x01` and has two inputs. The same number would then appear on a large four-input unit and on another two-input model.

### Why the input count is not the model

On these units, four inputs are the EVT2000SE and two inputs are the EVT1000. The integration already creates the inputs from that: the frame length says how many blocks follow. It does not say which product it is. An EVT800 also has two inputs and an 86-byte frame. If every length of 86 selected the 1000 W table, that inverter would get the EVT1000 steps. The steps depend on the serial, see below. Firmware `127/125` or `164/125` is only the fallback when the digits match no known family. Byte 11 and byte 13 are not a model id.

Each input is 32 bytes from index `20 + n * 32`. Every measurement that is decoded is an unsigned integer, big-endian.

| Offset | Bytes | Conversion | Unit |
| --- | --- | --- | --- |
| 0–3 | 4 | eight hex characters | Module serial. The first input carries the inverter id, and each further input counts up by one. The app hides a module whose first four bytes are `00000000`. The integration still creates the block. The card hides an input with no measured power |
| 4 | 1 | same as header byte 10 | First firmware number, repeated in every input |
| 5 | 1 | same as header byte 12 | Second firmware number, repeated in every input. Header byte 11 does not appear here |
| 6–7 | 2 | raw × 64 / 32768 | Volts DC |
| 8–9 | 2 | raw × 512 / 32768 | Watts |
| 10–13 | 4 | raw × 4 / 32768 | kWh, running counter |
| 14–15 | 2 | raw × 256 / 32768 − 40 | °C |
| 16–17 | 2 | raw × 512 / 32768 | Volts, grid |
| 18–19 | 2 | raw × 128 / 32768 | Hertz |
| 20–23 | 4 | — | `0x00` on every input of both units |
| 24–27 | 4 | IEEE-754, big-endian, only with a meter | Meter power, only on the first input and only when header byte 14 is `1` or `3`. Otherwise the app ignores the block. Here byte 14 was `0`. On the EVT2000SE, offset 25 was `0x01` once and the rest of this block was `0x00` |
| 28–31 | 4 | IEEE-754, big-endian, only with a meter | Meter energy, same condition as offset 24. Read, input 1 only, and ignored by the app because no meter is present: EVT2000SE `57 C0 17 C0`, EVT1000 `59 00 19 00`. The other inputs are `00 00 00 00`. Not a model id |

The same factors are in EnverView 4.1.23. The integration rounds the calculated values to two decimal places. The total is the sum of those rounded inputs, rounded to two places again. It does not decode offset 20–31.

## Power limit

The inverter does not accept a watt number. It accepts one byte. The serial decides which watts that byte means. EnverView 4.1.23 reads the serial as decimal digits and takes the first and the third. `30852268` is `3` and `8`, `30719248` is `3` and `7`. `0x00` is always the top step of that family.

A matching serial wins over the firmware. The serial is already in the configuration, so the table applies before the first data frame. Without matching digits the 2000 W table stays (family `3`/`8`). The exception is firmware exactly `127/125`, which then uses the EVT1000 table. An inverter that is not recognised yet stays at 2000 W.

The app has no text `EVT2000SE`. Its model list says `EVT2000` for that hardware. This integration keeps `EVT2000SE` for families `3`/`6` and `3`/`8`. Every other name follows the app.

EnverView reads the same model index with `0x1186`. The reply carries the firmware in bytes 58 and 59 and the index in byte 60. This integration does not send that command. The steps depend on the serial.

| Digits | Model | Rated | Steps, code = watts |
| --- | --- | --- | --- |
| `3` `4` | EVT400 | 400 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `00`=400 |
| `3` `5` | EVT800 | 800 W | `09`=300, `0A`=400, `01`=600, `0B`=700, `02`=720, `00`=800 |
| `3` `6` | EVT2000SE | 2000 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `06`=1600, `0C`=1640, `07`=1800, `00`=2000 |
| `3` `7` | EVT1000 | 1000 W | `09`=300, `0A`=400, `01`=600, `0B`=700, `02`=720, `03`=800, `0C`=820, `0D`=900, `00`=1000 |
| `3` `8` | EVT2000SE | 2000 W | same table as `3` `6` |
| `3` `9` | EVT500 | 500 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `03`=400, `0C`=410, `0D`=450, `00`=500 |
| `4` `0` | EVT1600 | 1600 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `00`=1600 |
| `4` `1` | EVT1800 | 1800 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `03`=1600, `0C`=1640, `00`=1800 |
| `4` `2` | EVT2400 | 2400 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `06`=1600, `0C`=1640, `07`=1800, `04`=2000, `00`=2400 |
| `4` `3` | EVT350 | 350 W | `09`=150, `0A`=200, `01`=300, `00`=350 |
| `4` `4` | EVT410 | 410 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `03`=400, `00`=410 |
| `4` `5` | EVT450 | 450 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `03`=400, `0C`=410, `00`=450 |
| `4` `6` | EVT2500 | 2500 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `06`=1600, `0C`=1640, `07`=1800, `04`=2000, `08`=2400, `00`=2500 |

On an EVT1000, 800 W is code `0x03` and 900 W is code `0x0D`. `0x06` and `0x07` belong to the 2000 W family (1600 W and 1800 W) and are not in the EVT1000 table. An unknown code stays empty. The select then shows the last known value. 600 W exists on both known units and is a different byte: `0x09` on the EVT2000SE, `0x01` on the EVT1000. On family `4`/`2`, 2000 W is code `0x04` and `0x00` is 2400 W. On family `4`/`1`, 1600 W is code `0x03`.

What was read, on both units here, is only code `0x00`, the full step: 2000 W on `30852268` and 1000 W on `30719248`. The other steps come from EnverView 4.1.23 and were not written to an inverter.

The overview card scales each inverter's bar and the combined gauge to the top step. One EVT1000 and three EVT2000SE add up to 7000 W. An input bar stays at 500 W. The view of a single inverter uses the limit that is set.

Reading: a new TCP connection, `0x1041` as ASCII hex, reply `0x1006`, 32 bytes. In the status frame, **byte 14** is the code. Byte 10 of the same frame is not the code. A reply read from `30719248` carried `0x00`, which is 1000 W. A reply from `30852268` also carried `0x00`, which is 2000 W.

The status frame does not repeat the firmware. Bytes that were the same on both units:

| Byte | Read | Meaning |
| --- | --- | --- |
| 0–3 | `68 00 20 68` | Start and length 32 |
| 4–5 | `0x1006` | Control code of the status reply |
| 6–9 | 4-byte id | The same serial as in the data frame |
| 10–13 | `00 00 00 00` | Not the firmware. Zero on both units |
| 14 | `0x00` | Limit code. Watts come from the serial, otherwise from the firmware |
| 15 | `0x00` | No known meaning |
| 16 | `0x4B` | The same on both units. No known meaning |
| 17–18 | `00 00` | No known meaning |
| 19 | changes | On the EVT1000, `0x84` in one read and later `0x92`. Not a fixed marker |
| 20 | `0x03` or `0x01` | EVT2000SE once `0x03`, EVT1000 twice `0x01`. No known meaning |
| 21–22 | `00 00` | No known meaning |
| 23 | `0x01` | The same on both |
| 24 | `0x05` | The same on both |
| 25 | `0x00` | No known meaning |
| 26 | `0x45` or `0x32` | EVT2000SE `0x45`, EVT1000 `0x32`. No known meaning |
| 27–29 | `00 00 00` | No known meaning |
| 30 | checksum | Depends on the frame |
| 31 | `0x16` | End |

None of these bytes is a model name. Byte 19 changes over time, so it cannot identify the unit.

The write, described here and not performed by the script: command `0x1137`, one payload byte with the code, a frame without the padding bytes of the data request. The reply carries `0x1137` again and repeats the code in **byte 10**. The integration accepts the value only when that byte matches the code that was sent. When the serial is known, its table applies at once. `0x00` on `30719248` is therefore 1000 W before the firmware arrives. A firmware of `164/125` does not change that. Only without matching digits does the translation wait for the firmware: unknown firmware stays at 2000 W, firmware `127/125` switches to the EVT1000 table.

## Live poll

`watch` does the same thing as the integration, on the console:

1. Connect TCP to `IP:14889`.
2. Every `interval` seconds, write the binary data frame `0x1077`. The default is 5 seconds, as in Home Assistant.
3. Read bytes, split them into frames at the length field, and print each `0x1051`.
4. On Ctrl+C or after `--count`, write the binary end command `0x1041` and close the connection.

`--count 0` runs until Ctrl+C. The limit is not part of this loop, because it needs its own connection. That is what `read` is for.

## Example

The numbers are made up. `read --ip 192.168.1.50` looks like this when UDP returns the id and the status answers:

```text
Inverter 192.168.1.50:14889
Serial number: 12345678
MAC: AA:BB:CC:DD:EE:FF
Found via: wifi
Firmware: 164/125
Model: EVT2000SE
Rated power: 2000 W
Inputs in the frame: 4
Data frame: 150 bytes, control 0x1051, checksum ok
Energy meter: none (0)
Phase: not set (0)
Anti-backfeed: off
Total power: 120.0 W
Total energy (meter): 10.0 kWh
Input 1
  Module SN: 12345678
  DC voltage: 36.0 V
  Power: 30.0 W
  Energy: 2.5 kWh
  Temperature: 25.0 °C
  Grid voltage: 230.0 V
  Frequency: 50.0 Hz
Power limit: 2000 W (code 0x00)
```

The example serial `12345678` matches no family, so the model and 2000 W stay with firmware `164/125`. Serial `30719248` shows model EVT1000 and 1000 W, even when the firmware is still missing or is `164/125`. There, `0x03` is 800 W and `0x0D` is 900 W. Serial `30852268` stays an EVT2000SE at 2000 W.

## Limits

The script reads one unit as far as the frame and the status go. It does not set a limit, it does not search across a router, and it does not create daily values. Home Assistant does that. An IP address does not belong in the script: addresses come from the search or from `--ip`.
