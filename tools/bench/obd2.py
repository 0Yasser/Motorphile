#!/usr/bin/env python3
"""Standard OBD-II (scan level 1): the emissions fault codes, or a log of the engine's speed.

The level 1 read is the default. It asks every unit that takes part in OBD-II at once, on the
functional ID 0x7DF:
  01 00        which live data each unit supports (then 01 20, 01 40, ... while a unit has more)
  01 01        warning lamp on or off, and how many emissions codes are stored
  03, 07, 0A   stored, pending and permanent emissions codes
A unit that doesn't support a request stays silent there, so silence is printed as "no answer",
never as "no codes". Use it only on the pair on pins 6 and 14 (docs/research/safe-scanning.md, rule 7).

--engine-log SECONDS writes a log to go with a sound recording. It asks the engine unit (0x7E0) for
the engine speed over and over, and for the coolant temperature every 10 s, and writes a CSV against
the laptop's clock. The engine may run, but the car must be parked (CLAUDE.md, rule 3): nothing is
logged until the engine unit reports a vehicle speed of 0. That is checked again every second, and
the log stops if the car moves.

Same safety rules as sweep.py: read-only allowlist, confirmed bit rate, a short listen first (any
error frame aborts), paced requests, stop on any error frame or Ctrl-C.

Output: stdout, and captures/private/<time>-<label>-level1.json or <time>-<label>-engine.csv.

Examples:
  obd2.py --interface socketcan --channel can0 --bitrate 500000 --label hs
  obd2.py --interface socketcan --channel can0 --bitrate 500000 --label warm-idle --engine-log 60
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import isotp
import privacy
import session
from allowlist import (
    FUNCTIONAL_OBD_ID,
    OBD_CURRENT_DATA,
    OBD_PENDING_CODES,
    OBD_PERMANENT_CODES,
    OBD_STORED_CODES,
    GatedBus,
)
from bus import AdapterError, adapter_from_args, adapter_key, add_adapter_args, open_bus
from dtcs import j2012

CODE_SERVICES = {OBD_STORED_CODES: "stored", OBD_PENDING_CODES: "pending", OBD_PERMANENT_CODES: "permanent"}
PID_MONITOR_STATUS = 0x01

ENGINE_ID = 0x7E0
PID_COOLANT, PID_ENGINE_SPEED, PID_VEHICLE_SPEED = 0x05, 0x0C, 0x0D
PARKED_CHECK_S = 1.0
COOLANT_S = 10.0
SILENCE_LIMIT_S = 5.0  # generous: the engine unit can drop out while the starter turns
MAX_LOG_S = 600.0


# --- level 1 ----------------------------------------------------------------------------------


def decode_supported(payload: bytes) -> list[int]:
    """41 <base> then four bytes: one bit per PID, from base + 1 to base + 0x20."""
    if len(payload) != 6 or payload[0] != 0x41 or payload[1] % 0x20:
        raise ValueError(f"not a list of supported data ({len(payload)} bytes)")
    bits = int.from_bytes(payload[2:], "big")
    return [payload[1] + 1 + i for i in range(32) if bits >> (31 - i) & 1]


def decode_monitor_status(payload: bytes) -> tuple[bool, int]:
    """41 01 then four bytes; the first is the warning lamp (top bit) and the number of stored codes."""
    if len(payload) != 6 or payload[:2] != bytes([0x41, PID_MONITOR_STATUS]):
        raise ValueError(f"not a monitor status ({len(payload)} bytes)")
    return bool(payload[2] & 0x80), payload[2] & 0x7F


def decode_codes(payload: bytes, service: int) -> list[str]:
    """<service + 0x40> <number of codes> then two bytes per code. Bytes after the last code are ignored."""
    if len(payload) < 2 or payload[0] != service + 0x40 or len(payload) < 2 + 2 * payload[1]:
        raise ValueError(f"not a list of {payload[1] if len(payload) > 1 else '?'} codes ({len(payload)} bytes)")
    return [j2012(payload[2 + 2 * i], payload[3 + 2 * i]) for i in range(payload[1])]


@dataclass
class ObdUnit:
    response_id: int
    supported: list[int] = field(default_factory=list)
    lamp_on: bool | None = None
    code_count: int | None = None
    # None: the unit gave no list of these codes. An empty list: it answered, and has none.
    codes: dict[str, list[str] | None] = field(default_factory=lambda: dict.fromkeys(CODE_SERVICES.values()))
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "response_id": f"{self.response_id:#05x}",
            "supported_pids": [f"{pid:02X}" for pid in self.supported],
            "warning_lamp_on": self.lamp_on,
            "stored_code_count": self.code_count,
            "codes": self.codes,
            "notes": self.notes,
        }


def read_level1(bus: GatedBus, *, window: float, gap: float, keep_payloads: bool = False) -> dict[str, Any]:
    """The level 1 requests in the order of docs/research/safe-scanning.md, rule 9."""
    units: dict[int, ObdUnit] = {}
    exchanges: list[dict[str, Any]] = []
    aborted = None

    def ask(payload: bytes, decode: Callable[[ObdUnit, bytes], None]) -> None:
        """One request to every unit: decode each positive answer, and note any other."""
        if exchanges:
            time.sleep(gap)
        name = payload.hex(" ").upper()
        for response_id, response in sorted(isotp.request_functional(bus, payload, window=window).items()):
            unit = units.setdefault(response_id, ObdUnit(response_id))
            nrc = isotp.nrc_text(response.nrc) if response.nrc is not None else None
            exchange = {"request": name, "response_id": f"{response_id:#05x}", "result": response.kind, "nrc": nrc}
            if keep_payloads and response.payload:
                exchange["payload"] = privacy.format_payload(response.payload)
            exchanges.append(exchange)
            if response.kind != "positive":
                cut_off = "the answer was cut off" if response.kind == "none" else "unexpected answer"
                unit.notes.append(f"{name}: {nrc or cut_off}")
                continue
            try:
                decode(unit, response.payload)
            except ValueError as exc:
                unit.notes.append(f"{name}: answered, but not understood: {exc}")

    def supported(unit: ObdUnit, payload: bytes) -> None:
        unit.supported += decode_supported(payload)

    def monitor_status(unit: ObdUnit, payload: bytes) -> None:
        unit.lamp_on, unit.code_count = decode_monitor_status(payload)

    def codes(service: int) -> Callable[[ObdUnit, bytes], None]:
        def store(unit: ObdUnit, payload: bytes) -> None:
            unit.codes[CODE_SERVICES[service]] = decode_codes(payload, service)

        return store

    try:
        for base in range(0x00, 0x100, 0x20):
            ask(bytes([OBD_CURRENT_DATA, base]), supported)
            # The last PID of a range says whether the unit has any data in the next one.
            if not any(base + 0x20 in unit.supported for unit in units.values()):
                break
        if units:  # every OBD-II unit answers 01 00: if none did, nothing more is sent
            ask(bytes([OBD_CURRENT_DATA, PID_MONITOR_STATUS]), monitor_status)
            for service in CODE_SERVICES:
                ask(bytes([service]), codes(service))
    except isotp.BusErrorSeen as exc:
        aborted = f"error frame on the bus, stopped: {exc}"
    except KeyboardInterrupt:
        aborted = "interrupted (Ctrl-C)"
    return {"units": [units[i] for i in sorted(units)], "exchanges": exchanges, "aborted": aborted}


def describe(unit: ObdUnit) -> list[str]:
    lines = [f"{unit.response_id:#05x}"]
    pids = " ".join(f"{pid:02X}" for pid in unit.supported)
    lines.append(f"    live data supported ({len(unit.supported)}): {pids or 'no list'}")
    if unit.lamp_on is None:
        lines.append("    warning lamp: no answer")
    else:
        lines.append(f"    warning lamp: {'ON' if unit.lamp_on else 'off'}, {unit.code_count} stored code(s) counted")
    for name, codes in unit.codes.items():
        lines.append(f"    {name} codes: " + ("no answer" if codes is None else " ".join(codes) or "none"))
    return lines + [f"    note: {note}" for note in unit.notes]


# --- engine log -------------------------------------------------------------------------------


class Stopped(Exception):
    """The engine log ended early, and why."""


def read_engine(bus: GatedBus, pid: int, size: int, timeout: float) -> bytes | None:
    """One live value from the engine unit, as raw bytes. None if it didn't answer."""
    response = isotp.request(bus, ENGINE_ID, ENGINE_ID + 8, bytes([OBD_CURRENT_DATA, pid]), timeout=timeout)
    if response.kind == "none":
        return None
    if response.kind == "positive" and response.payload[1:2] == bytes([pid]) and len(response.payload) == 2 + size:
        return response.payload[2:]
    why = isotp.nrc_text(response.nrc) if response.nrc is not None else "unexpected answer"
    raise Stopped(f"the engine unit didn't give live data {pid:02X}: {why}")


def log_engine(
    bus: GatedBus, write_row: Callable[[list[Any]], Any], seconds: float, *, timeout: float, gap: float
) -> dict[str, Any]:
    """Log the engine speed for `seconds`, one row per sample. Logs nothing before the car is known to be parked."""
    started = last_answer = next_parked_check = next_coolant = time.monotonic()
    coolant: int | None = None
    speeds: list[float] = []
    stopped = None
    try:
        while (now := time.monotonic()) - started < seconds:
            checking_parked = now >= next_parked_check
            if checking_parked:
                data = read_engine(bus, PID_VEHICLE_SPEED, 1, timeout)
                if data is not None and data[0] > 0:
                    raise Stopped(f"the car is moving ({data[0]} km/h)")
                if data is not None:
                    next_parked_check = now + PARKED_CHECK_S
            elif now >= next_coolant:
                next_coolant = now + COOLANT_S
                try:
                    if (data := read_engine(bus, PID_COOLANT, 1, timeout)) is not None:
                        coolant = data[0] - 40
                except Stopped:
                    next_coolant = float("inf")  # not available on this car: the column stays empty
                time.sleep(gap)
                continue  # a missing temperature is no reason to stop
            else:
                data = read_engine(bus, PID_ENGINE_SPEED, 2, timeout)
                if data is not None:
                    speeds.append(int.from_bytes(data, "big") / 4)
                    clock = datetime.now().astimezone().isoformat(timespec="milliseconds")
                    write_row([clock, f"{time.monotonic() - started:.3f}", f"{speeds[-1]:g}", coolant])
            if data is not None:
                last_answer = time.monotonic()
            elif time.monotonic() - last_answer > SILENCE_LIMIT_S:
                unknown = ", so there is no telling whether the car is parked" if checking_parked else ""
                raise Stopped(f"no answer from the engine unit for {SILENCE_LIMIT_S:g} s{unknown}")
            time.sleep(gap)
    except Stopped as exc:
        stopped = str(exc)
    except isotp.BusErrorSeen as exc:
        stopped = f"error frame on the bus: {exc}"
    except KeyboardInterrupt:
        stopped = "interrupted (Ctrl-C)"
    return {"samples": len(speeds), "seconds": time.monotonic() - started, "speeds": speeds, "stopped": stopped}


# --- command line -----------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    add_adapter_args(parser)
    parser.add_argument(
        "--engine-log",
        type=float,
        metavar="SECONDS",
        help=f"log the engine speed for this long instead of the level 1 read (at most {MAX_LOG_S:g})",
    )
    session.add_transmit_args(parser, timeout=0.2)
    args = parser.parse_args(argv)
    if args.engine_log is not None and not 0 < args.engine_log <= MAX_LOG_S:
        parser.error(f"--engine-log must be more than 0 and at most {MAX_LOG_S:g} seconds")

    adapter = adapter_from_args(args)
    key = adapter_key(adapter)
    label = args.label or f"{args.bitrate // 1000}k"
    kind = "level1.json" if args.engine_log is None else "engine.csv"
    try:
        print(session.confirm_bitrate(adapter, key, args.bitrate_confirmed, args.confirm_max_age))
        out_path = privacy.private_path(f"{session.timestamp()}-{label}-{kind}", args.out_dir)
        bus = open_bus(adapter, listen_only=False)
    except (session.NotConfirmed, privacy.NotIgnored, AdapterError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3

    with bus:
        pre = session.preflight(bus, args.pre_listen)
        if pre.error_frames:
            print("ABORTED before sending anything: error frame on the bus (wrong bit rate or wiring?)")
            return 4
        if in_use := sorted(pre.busy_ids & {FUNCTIONAL_OBD_ID, *range(ENGINE_ID, ENGINE_ID + 0x10)}):
            print(
                "ABORTED before sending anything: OBD-II IDs already in use "
                f"({', '.join(f'{i:#05x}' for i in in_use)}). Is another scan tool connected?"
            )
            return 4

        if args.engine_log is not None:
            with out_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["time", "seconds", "engine_rpm", "coolant_c"])
                print(f"Logging the engine speed for {args.engine_log:g} s. Start the sound recording. Ctrl-C to stop.")
                log = log_engine(bus, writer.writerow, args.engine_log, timeout=args.timeout, gap=args.gap)
            spread = f", {min(log['speeds']):.0f} to {max(log['speeds']):.0f} rpm" if log["speeds"] else ""
            print(f"{log['samples']} samples in {log['seconds']:.1f} s{spread}")
            stopped = log["stopped"]
        else:
            result = read_level1(bus, window=args.timeout, gap=args.gap, keep_payloads=args.keep_payloads)
            for unit in result["units"]:
                print("\n".join(describe(unit)))
            if not result["units"]:
                print("No unit answered 01 00. Is the key on, and is this the pair on pins 6 and 14?")
            stopped = result["aborted"]
            session.write_json(
                out_path,
                {
                    "tool": "obd2",
                    "adapter": key,
                    "bitrate": adapter.bitrate,
                    "label": label,
                    "window_s": args.timeout,
                    "gap_s": args.gap,
                    **result,
                    "units": [unit.as_dict() for unit in result["units"]],
                },
            )
    if stopped:
        print(f"STOPPED: {stopped}")
    print(f"detail: {out_path}")
    return 4 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
