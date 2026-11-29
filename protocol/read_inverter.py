#!/usr/bin/env python3
"""Read an Envertech micro-inverter on the local network.

The script uses the same frame builders and parsers as the Home Assistant
integration. It never sends the power-limit write (``0x1137``).

Run it from a checkout of this repository:

    python protocol/read_inverter.py discover
    python protocol/read_inverter.py read --ip 192.168.1.50
    python protocol/read_inverter.py watch --ip 192.168.1.50 --count 3

``read`` needs the 8-digit hex id. Pass ``--sn`` when you already know it.
Without ``--sn`` the script asks the address on UDP 48899 and 48889 first.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import socket
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "custom_components" / "envertech_inverter"
DEFAULT_PORT = 14889

EMETER = {0: "none", 1: "single_phase", 3: "three_phase"}
PHASE = {0: "not_set", 1: "A", 2: "B", 3: "C"}
EMETER_DE = {
    "none": "kein Zähler",
    "single_phase": "einphasig",
    "three_phase": "dreiphasig",
}
PHASE_DE = {"not_set": "nicht gesetzt", "A": "Phase A", "B": "Phase B", "C": "Phase C"}


def load_integration():
    """Load the stdlib protocol modules without importing Home Assistant."""
    pkg_name = "envertech_inverter"
    pkg = sys.modules.get(pkg_name)
    if pkg is None:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(PKG_DIR)]
        sys.modules[pkg_name] = pkg

    def load(name: str):
        full = f"{pkg_name}.{name}"
        cached = sys.modules.get(full)
        if cached is not None:
            return cached
        spec = importlib.util.spec_from_file_location(full, PKG_DIR / f"{name}.py")
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Modul {name} fehlt unter {PKG_DIR}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[full] = module
        spec.loader.exec_module(module)
        return module

    return {
        "protocol": load("protocol"),
        "command": load("command"),
        "discovery": load("discovery"),
        "stream": load("stream"),
        "power": load("power"),
    }


def model_of(power, firmware: str | None, serial: str | None = None) -> str:
    fn = getattr(power, "device_model", None)
    if callable(fn):
        try:
            return str(fn(firmware, serial))
        except TypeError:
            return str(fn(firmware))
    if firmware == "127/125":
        return "EVT1000"
    if firmware == "164/125":
        return "EVT2000SE"
    return "Microinverter"


def rated_of(power, firmware: str | None, serial: str | None = None) -> int:
    fn = getattr(power, "rated_watts", None)
    if callable(fn):
        try:
            return int(fn(firmware, serial))
        except TypeError:
            return int(fn(firmware))
    return 1000 if firmware == "127/125" else 2000


def watts_of(power, code: int | None, firmware: str | None, serial: str | None = None) -> int | None:
    fn = power.watts_for_code
    try:
        return fn(code, firmware, serial)
    except TypeError:
        try:
            return fn(code, firmware)
        except TypeError:
            return fn(code)


def pretty_mac(value: object) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    compact = value.replace(":", "").replace("-", "").upper()
    if len(compact) != 12:
        return value.upper()
    return ":".join(compact[i : i + 2] for i in range(0, 12, 2))


def normal_sn(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    serial = value.strip()
    if len(serial) != 8:
        return None
    try:
        bytes.fromhex(serial)
    except ValueError:
        return None
    return serial.lower()


def checksum_ok(protocol, frame: bytes) -> bool:
    if len(frame) < 8 or frame[0] != 0x68 or frame[3] != 0x68 or frame[-1] != protocol.END_BYTE:
        return False
    return protocol.check_cs(frame[:-2]) == frame[-2]


def frame_meta(protocol, frame: bytes) -> dict:
    control = int.from_bytes(frame[4:6], "big") if len(frame) >= 6 else None
    return {
        "length": len(frame),
        "length_field": int.from_bytes(frame[1:3], "big") if len(frame) >= 3 else None,
        "control_code": control,
        "control_hex": f"0x{control:04X}" if control is not None else None,
        "checksum_ok": checksum_ok(protocol, frame),
        "hex": frame.hex(),
    }


async def udp_query(discovery, ip: str, timeout: float) -> list[dict]:
    """Ask one address on both discovery ports."""
    loop = asyncio.get_running_loop()
    found: list[dict] = []
    seen: set[str] = set()
    probes = (
        (discovery.UDP_DISCOVERY_MSG_WIFI, discovery.DEST_PORTS["wifi"], discovery.decode_wifi_response),
        (discovery.UDP_DISCOVERY_MSG, discovery.DEST_PORTS["localcon"], discovery.decode_localcon_response),
    )
    for message, port, decoder in probes:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setblocking(False)
        try:
            sock.bind(("0.0.0.0", 0))
            sock.sendto(message, (ip, port))
            end = loop.time() + timeout
            while True:
                remaining = end - loop.time()
                if remaining <= 0:
                    break
                try:
                    data, addr = await asyncio.wait_for(
                        loop.sock_recvfrom(sock, discovery.RECV_BUFFER),
                        timeout=remaining,
                    )
                except TimeoutError:
                    break
                device = decoder(data)
                if not device:
                    continue
                device = dict(device)
                device["reply_from"] = addr[0]
                serial = str(device.get("serial_number") or "")
                if serial and serial not in seen:
                    seen.add(serial)
                    found.append(device)
        finally:
            sock.close()
    return found


def pick_serial(devices: list[dict]) -> str | None:
    for device in devices:
        serial = normal_sn(device.get("serial_number"))
        if serial:
            return serial
    return None


def panels_from(data: dict) -> list[dict]:
    indexes = sorted(
        {
            int(key.split("_", 1)[0])
            for key in data
            if key[:1].isdigit() and "_" in key
        }
    )
    rows = []
    for index in indexes:
        rows.append(
            {
                "index": index,
                "input": index + 1,
                "mi_sn": data.get(f"{index}_mi_sn"),
                "input_voltage_v": data.get(f"{index}_input_voltage"),
                "power_w": data.get(f"{index}_power"),
                "energy_kwh": data.get(f"{index}_energy"),
                "temperature_c": data.get(f"{index}_temperature"),
                "grid_voltage_v": data.get(f"{index}_grid_voltage"),
                "frequency_hz": data.get(f"{index}_frequency"),
            }
        )
    return rows


def build_report(mods, *, ip: str, port: int, serial: str, identity: dict | None, data_frame: bytes, status_frame: bytes | None) -> dict:
    protocol = mods["protocol"]
    power = mods["power"]
    data, panel_count, control = protocol.parse_inverter_response(list(data_frame))
    firmware = data.get("firmware_version")
    firmware_s = firmware if isinstance(firmware, str) else None
    emeter = data.get("emeter_type")
    phase = data.get("mi_phase")
    emeter_slug = EMETER.get(emeter, "unknown") if isinstance(emeter, int) else None
    phase_slug = PHASE.get(phase, "unknown") if isinstance(phase, int) else None
    limit_code = None
    limit_watts = None
    status_meta = None
    if status_frame:
        status_meta = frame_meta(protocol, status_frame)
        limit_code = protocol.status_limit_code(list(status_frame))
        limit_watts = watts_of(power, limit_code, firmware_s, serial)
    return {
        "ip": ip,
        "port": port,
        "serial_number": serial,
        "mac": pretty_mac((identity or {}).get("mac")),
        "discovery_source": (identity or {}).get("source"),
        "firmware": firmware_s,
        "model": model_of(power, firmware_s, serial),
        "rated_watts": rated_of(power, firmware_s, serial),
        "panels": panel_count,
        "control_code": control,
        "emeter_type": emeter_slug,
        "emeter_raw": emeter,
        "phase": phase_slug,
        "phase_raw": phase,
        "anti_backfeed_enabled": data.get("anti_backfeed_enabled"),
        "total_power_w": data.get("total_power"),
        "total_energy_kwh": data.get("total_energy"),
        "inputs": panels_from(data),
        "power_limit_code": limit_code,
        "power_limit_w": limit_watts,
        "data_frame": frame_meta(protocol, data_frame),
        "status_frame": status_meta,
        "header_bytes_10_to_16": list(data_frame[10:17]) if len(data_frame) >= 17 else [],
    }


def print_report(report: dict, *, raw: bool) -> None:
    print(f"Wechselrichter {report['ip']}:{report['port']}")
    print(f"Seriennummer: {report['serial_number']}")
    if report.get("mac"):
        print(f"MAC: {report['mac']}")
    if report.get("discovery_source"):
        print(f"Gefunden über: {report['discovery_source']}")
    print(f"Firmware: {report['firmware'] or '—'}")
    print(f"Modell: {report['model']}")
    print(f"Nennleistung: {report['rated_watts']} W")
    print(f"Eingänge im Rahmen: {report['panels']}")
    frame = report["data_frame"]
    print(
        f"Datenrahmen: {frame['length']} Byte, Steuerung {frame['control_hex']}, "
        f"Prüfsumme {'ok' if frame['checksum_ok'] else 'fehlerhaft'}"
    )
    emeter = report.get("emeter_type")
    phase = report.get("phase")
    print(
        "Energiezähler: "
        + (f"{EMETER_DE.get(emeter, emeter)} ({report['emeter_raw']})" if emeter else "—")
    )
    print(
        "Phase: " + (f"{PHASE_DE.get(phase, phase)} ({report['phase_raw']})" if phase else "—")
    )
    backfeed = report.get("anti_backfeed_enabled")
    print("Rückspeisesperre: " + ("an" if backfeed else "aus" if backfeed is False else "—"))
    print(f"Summe Leistung: {report['total_power_w']} W")
    print(f"Summe Energie (Zählerstand): {report['total_energy_kwh']} kWh")
    for row in report["inputs"]:
        print(f"Eingang {row['input']}")
        print(f"  Modul-SN: {row['mi_sn']}")
        print(f"  DC-Spannung: {row['input_voltage_v']} V")
        print(f"  Leistung: {row['power_w']} W")
        print(f"  Energie: {row['energy_kwh']} kWh")
        print(f"  Temperatur: {row['temperature_c']} °C")
        print(f"  Netzspannung: {row['grid_voltage_v']} V")
        print(f"  Frequenz: {row['frequency_hz']} Hz")
    if report["power_limit_w"] is None:
        print("Leistungsbegrenzung: keine Antwort auf die Statusabfrage")
    else:
        code = report["power_limit_code"]
        print(f"Leistungsbegrenzung: {report['power_limit_w']} W (Code 0x{code:02X})")
    if raw:
        print(f"Kopfbytes 10–16: {report['header_bytes_10_to_16']}")
        print(f"Datenrahmen hex: {frame['hex']}")
        status = report.get("status_frame")
        if status:
            print(f"Statusrahmen hex: {status['hex']}")


def print_identity_list(devices: list[dict]) -> None:
    if not devices:
        print("Kein Wechselrichter geantwortet.")
        return
    for device in devices:
        serial = device.get("serial_number")
        mac = pretty_mac(device.get("mac"))
        print(
            f"{device.get('ip')}  SN {serial}  "
            f"MAC {mac or '—'}  Quelle {device.get('source')}"
        )


async def resolve_serial(mods, ip: str, serial: str | None, timeout: float) -> tuple[str, dict | None]:
    if serial:
        normal = normal_sn(serial)
        if not normal:
            raise SystemExit("Die Seriennummer muss genau 8 Hex-Zeichen haben, zum Beispiel 30852268.")
        return normal, None
    print(f"Frage {ip} nach der Seriennummer …", file=sys.stderr)
    devices = await udp_query(mods["discovery"], ip, timeout)
    found = pick_serial(devices)
    if not found:
        raise SystemExit(
            "Keine Seriennummer bekommen. UDP 48899/48889 hat nicht geantwortet. "
            "Mit --sn die 8-stellige ID aus der Integration übergeben."
        )
    identity = next(item for item in devices if normal_sn(item.get("serial_number")) == found)
    return found, identity


async def read_once(mods, args) -> int:
    serial, identity = await resolve_serial(mods, args.ip, args.sn, args.timeout)
    protocol = mods["protocol"]
    command = mods["command"]
    request = protocol.build_inverter_request(serial)
    if not request:
        raise SystemExit("Datenanfrage konnte nicht gebaut werden.")
    print(f"Lese Daten von {args.ip}:{args.port} (SN {serial}) …", file=sys.stderr)
    data_frame = await command.exchange(
        args.ip,
        args.port,
        request,
        protocol.CONTROL_DATA_RESPONSE,
        connect_timeout=5,
        response_timeout=8,
        retries=3,
        retry_delay=1,
    )
    if not data_frame:
        raise SystemExit("Keine Datenantwort (0x1051). Der Wechselrichter hat auf 0x1077 nicht geantwortet.")
    status_frame = None
    if not args.no_limit:
        print(
            "Lese die Leistungsbegrenzung. Das kommt nur auf einem Teil der Verbindungen, "
            "deshalb mehrere Versuche …",
            file=sys.stderr,
        )
        status_request = protocol.build_inverter_status_request(serial)
        status_frame = await command.exchange(
            args.ip,
            args.port,
            status_request,
            protocol.CONTROL_ACK,
            skip_codes=(protocol.CONTROL_DATA_RESPONSE,),
            connect_timeout=5,
            response_timeout=8,
            retries=5,
            retry_delay=2,
        )
    report = build_report(
        mods,
        ip=args.ip,
        port=args.port,
        serial=serial,
        identity=identity,
        data_frame=data_frame,
        status_frame=status_frame,
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_report(report, raw=args.raw)
    return 0


async def watch(mods, args) -> int:
    serial, _identity = await resolve_serial(mods, args.ip, args.sn, args.timeout)
    protocol = mods["protocol"]
    stream = mods["stream"]
    command = mods["command"]
    count = 0

    async def frames():
        async for data in stream.stream_inverter(
            args.ip,
            args.port,
            serial,
            build_request=protocol.build_inverter_request,
            build_break=protocol.build_inverter_break_command,
            parse=protocol.parse_inverter_response,
            split=command.split_frames,
            interval=args.interval,
        ):
            yield data

    print(
        f"Dauerabfrage {args.ip}:{args.port} (SN {serial}), Intervall {args.interval} s. "
        "Beenden mit Strg+C.",
        file=sys.stderr,
    )
    try:
        async for data in frames():
            count += 1
            firmware = data.get("firmware_version")
            line = {
                "n": count,
                "firmware": firmware,
                "model": model_of(mods["power"], firmware if isinstance(firmware, str) else None),
                "total_power_w": data.get("total_power"),
                "total_energy_kwh": data.get("total_energy"),
                "inputs": panels_from(data),
            }
            if args.json:
                print(json.dumps(line, ensure_ascii=False), flush=True)
            else:
                parts = [
                    f"#{count}",
                    f"{line['model']}",
                    f"Firmware {firmware}",
                    f"{line['total_power_w']} W",
                    f"{line['total_energy_kwh']} kWh",
                ]
                for row in line["inputs"]:
                    parts.append(f"E{row['input']} {row['power_w']} W")
                print("  ".join(str(part) for part in parts), flush=True)
            if args.count and count >= args.count:
                break
    except KeyboardInterrupt:
        print(file=sys.stderr)
    return 0


def show_frames(mods, args) -> int:
    """Print the request frames for one serial. Nothing is sent."""
    serial = normal_sn(args.sn)
    if not serial:
        raise SystemExit("Die Seriennummer muss genau 8 Hex-Zeichen haben.")
    protocol = mods["protocol"]
    specs = (
        ("Datenanfrage 0x1077", protocol.build_inverter_request(serial)),
        ("Statusanfrage 0x1041", protocol.build_inverter_status_request(serial)),
        ("Ende der Dauerverbindung 0x1041", protocol.build_inverter_break_command(serial)),
    )
    for title, frame in specs:
        if not frame:
            raise SystemExit(f"{title} konnte nicht gebaut werden.")
        print(title)
        print(f"  binär {len(frame)} Byte: {frame.hex()}")
        print(f"  ASCII-Hex auf der Leitung (Einmalabfrage): {protocol.encode_tx(frame).decode('ascii')}")
        print(f"  Prüfsumme Byte: 0x{frame[-2]:02X}, Ende: 0x{frame[-1]:02X}")
    print("Die Dauerabfrage der Integration sendet den Datenrahmen binär, nicht als ASCII-Hex.")
    print("0x1137 (Leistungsbegrenzung schreiben) wird von diesem Skript nicht gebaut.")
    return 0


async def discover(mods, args) -> int:
    devices = await mods["discovery"].discover_devices(timeout=args.timeout)
    if args.json:
        cleaned = []
        for device in devices:
            item = dict(device)
            item["mac"] = pretty_mac(item.get("mac"))
            cleaned.append(item)
        print(json.dumps(cleaned, indent=2, ensure_ascii=False))
    else:
        print_identity_list(devices)
    return 0


def parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--timeout", type=float, default=3.0, help="Wartezeit für UDP, in Sekunden")
    common.add_argument("--json", action="store_true", help="Maschinenlesbare Ausgabe")

    tool = argparse.ArgumentParser(
        description="Envertech-Wechselrichter im LAN suchen und auslesen. Schreibt keine Leistungsbegrenzung."
    )
    sub = tool.add_subparsers(dest="command", required=True)

    frames = sub.add_parser("frame", help="Anfragerahmen nur anzeigen, nichts senden")
    frames.add_argument("--sn", required=True, help="8-stellige Hex-ID")
    frames.set_defaults(func=lambda mods, args: show_frames(mods, args))

    found = sub.add_parser("discover", parents=[common], help="UDP-Suche nach Wechselrichtern")
    found.set_defaults(func=discover)

    read = sub.add_parser("read", parents=[common], help="Einen Datenrahmen und die Leistungsbegrenzung lesen")
    read.add_argument("--ip", required=True, help="IP-Adresse des Wechselrichters")
    read.add_argument("--sn", help="8-stellige Hex-ID. Sonst wird sie per UDP geholt.")
    read.add_argument("--port", type=int, default=DEFAULT_PORT, help="TCP-Port, Vorgabe 14889")
    read.add_argument("--raw", action="store_true", help="Rahmen als Hex ausgeben")
    read.add_argument(
        "--no-limit",
        action="store_true",
        help="Die separate Statusabfrage der Leistungsbegrenzung weglassen",
    )
    read.set_defaults(func=read_once)

    live = sub.add_parser("watch", parents=[common], help="Dieselbe Dauerabfrage wie die Integration")
    live.add_argument("--ip", required=True)
    live.add_argument("--sn")
    live.add_argument("--port", type=int, default=DEFAULT_PORT)
    live.add_argument("--interval", type=float, default=5.0, help="Abstand zwischen zwei Datenanfragen")
    live.add_argument("--count", type=int, default=0, help="Nach so vielen Rahmen aufhören. 0 heißt bis Strg+C.")
    live.set_defaults(func=watch)
    return tool


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    mods = load_integration()
    result = args.func(mods, args)
    if asyncio.iscoroutine(result):
        return asyncio.run(result)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
