#!/usr/bin/env python3
"""Read each control unit's fault codes: KWP2000 0x18 and UDS 0x19 0x02, whichever it accepts.

For each control unit (request IDs from --ids, or every unit that answered in a sweep.py detail
file), ask KWP2000 ReadDTCByStatus (18 02, all codes) first: the 2015 Elantra's units speak KWP2000
(docs/research/safe-scanning.md, rule 9). If the unit doesn't answer, or refuses in a way that says
"not this request", ask UDS ReadDTCInformation reportDTCByStatusMask (19 02, status mask 0xFF).
--first uds asks in the other order, for newer cars. A refusal that says "not now" or "not allowed"
(busy, conditions not correct, access denied, ...) is recorded, and the unit is left alone.

"All codes" has two spellings in KWP2000: group FF 00 (NI's documentation) and FF FF (SSF 14230-3,
where FF 00 would be one specific code). So a unit can answer FF 00 with "no codes" and still have
some. When an answer lists no codes, the other spelling is asked too, if it is on the allowlist.

Print each unit's fault codes with their status bits decoded, or the negative response code, or
that it didn't answer. A refusal is never reported as "no faults".

Fault codes are shown in the SAE J2012 structure (P/C/B/U and four characters). UDS adds a
failure-type byte, shown as raw hex. No fault descriptions: choosing a description source is a
separate decision.

Same safety rules as sweep.py: read-only allowlist, parked car, confirmed bit rate, a short listen
first (any error frame aborts), paced requests, stop on any error frame or Ctrl-C.

Output: stdout, and captures/private/<time>-<label>-dtcs.json.

Examples:
  dtcs.py --interface socketcan --channel can0 --bitrate 500000 --ids 0x7E0 0x7D1 0x7D4
  dtcs.py --interface socketcan --channel can1 --bitrate 125000 --label ms \\
          --from-sweep captures/private/20261206-201500-ms-sweep.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import isotp
import privacy
import session
from allowlist import KWP_DTC_GROUPS, KWP_READ_DTC_BY_STATUS, GatedBus, RefusedRequest, check_request
from bus import AdapterError, adapter_from_args, adapter_key, add_adapter_args, int_auto, open_bus

# DTC status byte, ISO 14229-1. NI documents the same layout as usual for KWP2000's status byte.
STATUS_BITS = [
    (0x01, "TF", "testFailed"),
    (0x02, "TFTOC", "testFailedThisOperationCycle"),
    (0x04, "PDTC", "pendingDTC"),
    (0x08, "CDTC", "confirmedDTC"),
    (0x10, "TNCSLC", "testNotCompletedSinceLastClear"),
    (0x20, "TFSLC", "testFailedSinceLastClear"),
    (0x40, "TNCTOC", "testNotCompletedThisOperationCycle"),
    (0x80, "WIR", "warningIndicatorRequested"),
]
# The two spellings of KWP2000's "all codes" group (docs/research/safe-scanning.md, section 5).
KWP_ALL_CODES = (0xFF00, 0xFFFF)

# Refusals that say "not this request": try the next one. The Hyundai note asks for both fault-code
# reads on every unit of the 2015 Elantra. Any other refusal is about the car's state or its
# security, so it is recorded and nothing more is sent to that unit.
WRONG_REQUEST = {0x10, 0x11, 0x12, 0x13, 0x31, 0x7E, 0x7F, 0x80}
# Of those, the ones about the whole service: another spelling of the same request won't help.
WRONG_SERVICE = {0x11, 0x7F, 0x80}


def j2012(high: int, low: int) -> str:
    """Two DTC bytes as an SAE J2012 code: system letter, then four hex characters."""
    return f"{'PCBU'[high >> 6]}{(high >> 4) & 0x3}{high & 0x0F:X}{low:02X}"


def status_flags(status: int) -> list[str]:
    return [short for bit, short, _ in STATUS_BITS if status & bit]


@dataclass
class FaultCode:
    code: str
    status: int
    failure_type: int | None = None  # UDS only

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "failure_type": None if self.failure_type is None else f"0x{self.failure_type:02X}",
            "status": f"0x{self.status:02X}",
            "status_bits": status_flags(self.status),
        }


def decode_uds(payload: bytes) -> tuple[int, list[FaultCode]]:
    """59 02 <availability mask> then 4 bytes per code: DTC high, middle, failure type, status."""
    if len(payload) < 3 or payload[:2] != b"\x59\x02" or (len(payload) - 3) % 4:
        raise ValueError(f"not a 59 02 response with 4-byte records ({len(payload)} bytes)")
    records = payload[3:]
    codes = [
        FaultCode(j2012(records[i], records[i + 1]), records[i + 3], records[i + 2]) for i in range(0, len(records), 4)
    ]
    return payload[2], codes


def decode_kwp(payload: bytes) -> list[FaultCode]:
    """58 <number of codes> then 3 bytes per code: DTC high, low, status."""
    if len(payload) < 2 or payload[0] != 0x58 or len(payload) != 2 + 3 * payload[1]:
        raise ValueError(f"not a 58 response with {payload[1] if len(payload) > 1 else '?'} 3-byte records")
    records = payload[2:]
    return [FaultCode(j2012(records[i], records[i + 1]), records[i + 2]) for i in range(0, len(records), 3)]


@dataclass
class UnitResult:
    request_id: int
    response_id: int
    attempts: list[dict[str, Any]] = field(default_factory=list)
    service: str | None = None  # the request that gave a positive response
    availability_mask: int | None = None
    codes: list[FaultCode] = field(default_factory=list)
    decoded: bool = True  # False: a positive response whose layout wasn't understood
    note: str | None = None

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["request_id"] = f"{self.request_id:#05x}"
        data["response_id"] = f"{self.response_id:#05x}"
        data["availability_mask"] = None if self.availability_mask is None else f"0x{self.availability_mask:02X}"
        data["codes"] = [c.as_dict() for c in self.codes]
        return data


def fault_code_requests(first: str, mask: int = 0xFF) -> list[bytes]:
    """The reads to try on each unit, in order. `first` is "kwp" or "uds"."""
    kwp = [
        bytes([KWP_READ_DTC_BY_STATUS, 0x02, group >> 8, group & 0xFF])
        for group in KWP_ALL_CODES
        if group in KWP_DTC_GROUPS
    ]
    uds = [bytes([0x19, 0x02, mask])]
    return kwp + uds if first == "kwp" else uds + kwp


def read_unit(
    bus: GatedBus,
    request_id: int,
    response_id: int,
    *,
    requests: list[bytes],
    timeout: float,
    gap: float,
    keep_payloads: bool = False,
) -> UnitResult:
    """Ask one unit the `requests` in order until one lists fault codes or the unit should be left alone."""
    unit = UnitResult(request_id, response_id)
    skip: set[int] = set()  # services with nothing more to learn on this unit
    for payload in requests:
        sid = payload[0]
        if sid in skip:
            continue
        if unit.attempts:
            time.sleep(gap)
        response = isotp.request(bus, request_id, response_id, payload, timeout=timeout)
        attempt: dict[str, Any] = {
            "request": payload.hex(" ").upper(),
            "result": response.kind,
            "nrc": isotp.nrc_text(response.nrc) if response.nrc is not None else None,
            "response_pending": response.pending,
        }
        if keep_payloads and response.payload:
            attempt["payload"] = privacy.format_payload(response.payload)
        unit.attempts.append(attempt)

        if response.kind == "positive":
            unit.service = attempt["request"]
            try:
                if sid == KWP_READ_DTC_BY_STATUS:
                    unit.codes = decode_kwp(response.payload)
                else:
                    unit.availability_mask, unit.codes = decode_uds(response.payload)
            except ValueError as exc:
                unit.decoded = False
                unit.note = f"positive response, but the layout wasn't as expected: {exc}"
                return unit
            attempt["codes"] = len(unit.codes)
            if unit.codes:
                return unit
            skip |= {other[0] for other in requests} - {sid}  # the unit speaks this protocol
        elif response.kind == "none" or response.nrc in WRONG_SERVICE:
            skip.add(sid)
        elif response.nrc not in WRONG_REQUEST:
            return unit  # not now, not allowed, or garbled: leave the unit alone

    if unit.service and unit.service.startswith("18 "):  # KWP2000, and it listed no codes
        other = [a["result"] for a in unit.attempts if a["request"] == "18 02 FF FF"]
        if not other or other == ["none"]:
            why = "got no answer" if other else "isn't on the allowlist, so it wasn't asked"
            unit.note = (
                f"no codes for FF 00, but FF FF {why}. Some units read FF 00 as one specific code "
                "(SSF 14230-3), so this doesn't prove there are no faults"
            )
    return unit


def describe(unit: UnitResult) -> list[str]:
    head = f"{unit.request_id:#05x} -> {unit.response_id:#05x}"
    tried = "; ".join(
        f"{a['request']}: {a['nrc'] or a['result']}"
        + (f", {a['codes']} code(s)" if "codes" in a else "")
        + (f" after {a['response_pending']}x pending" if a["response_pending"] else "")
        for a in unit.attempts
    )
    if unit.service is None:
        if all(a["result"] == "none" for a in unit.attempts):
            return [f"{head}  no answer ({tried})"]
        return [f"{head}  no fault codes read: {tried}"]
    mask = f", status availability mask 0x{unit.availability_mask:02X}" if unit.availability_mask is not None else ""
    found = f"{len(unit.codes)} fault code(s)" if unit.decoded else "answered, but not understood"
    lines = [f"{head}  {unit.service}: {found}{mask}  [{tried}]"]
    if unit.note:
        lines.append(f"    {unit.note}")
    for code in unit.codes:
        ftb = f"  FTB 0x{code.failure_type:02X}" if code.failure_type is not None else ""
        lines.append(f"    {code.code}{ftb}  status 0x{code.status:02X}  {' '.join(status_flags(code.status))}")
    return lines


def units_from_sweep(path: Path) -> list[tuple[int, int]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        (int(r["request_id"], 16), int(r["response_id"], 16))
        for r in data["results"]
        if r["result"] in ("positive", "negative")
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    add_adapter_args(parser)
    parser.add_argument("--ids", type=int_auto, nargs="+", default=[], help="request IDs, e.g. 0x7E0 0x7D1")
    parser.add_argument("--from-sweep", type=Path, help="a sweep.py detail file: every unit that answered")
    parser.add_argument("--response-offset", type=int_auto, default=8, help="for --ids: response = request + this")
    parser.add_argument(
        "--first",
        choices=("kwp", "uds"),
        default="kwp",
        help="which read each unit is asked first (default kwp, for the 2015 Elantra; uds for newer cars)",
    )
    parser.add_argument("--mask", type=int_auto, default=0xFF, help="UDS status mask (default 0xFF)")
    session.add_transmit_args(parser, timeout=0.3)
    args = parser.parse_args(argv)

    units = [(i, i + args.response_offset) for i in args.ids]
    if args.from_sweep:
        units += [u for u in units_from_sweep(args.from_sweep) if u not in units]
    if not units:
        parser.error("give --ids or --from-sweep")
    if not all(0x700 <= i <= 0x7FF for unit in units for i in unit):
        parser.error("request and response IDs must be in 0x700-0x7FF")
    if not 0 <= args.mask <= 0xFF:
        parser.error("--mask is one byte")
    requests = fault_code_requests(args.first, args.mask)
    try:
        for payload in requests:
            check_request(payload)
    except RefusedRequest as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3

    adapter = adapter_from_args(args)
    key = adapter_key(adapter)
    label = args.label or f"{args.bitrate // 1000}k"
    try:
        print(session.confirm_bitrate(adapter, key, args.bitrate_confirmed, args.confirm_max_age))
        out_path = privacy.private_path(f"{session.timestamp()}-{label}-dtcs.json", args.out_dir)
        bus = open_bus(adapter, listen_only=False)
    except (session.NotConfirmed, privacy.NotIgnored, AdapterError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3

    results: list[UnitResult] = []
    aborted = None
    with bus:
        pre = session.preflight(bus, args.pre_listen)
        if pre.error_frames:
            print("ABORTED before sending anything: error frame on the bus (wrong bit rate or wiring?)")
            return 4
        print("status bits: " + ", ".join(f"{short}={name}" for _, short, name in STATUS_BITS))
        try:
            for request_id, response_id in units:
                if request_id in pre.busy_ids or response_id in pre.busy_ids:
                    print(f"{request_id:#05x}: skipped, its ID or response ID already carries traffic")
                    continue
                if results:
                    time.sleep(args.gap)
                unit = read_unit(
                    bus,
                    request_id,
                    response_id,
                    requests=requests,
                    timeout=args.timeout,
                    gap=args.gap,
                    keep_payloads=args.keep_payloads,
                )
                results.append(unit)
                print("\n".join(describe(unit)))
        except isotp.BusErrorSeen as exc:
            aborted = f"error frame on the bus, stopped: {exc}"
        except KeyboardInterrupt:
            aborted = "interrupted (Ctrl-C)"

    session.write_json(
        out_path,
        {
            "tool": "dtcs",
            "adapter": key,
            "bitrate": adapter.bitrate,
            "label": label,
            "requests": [payload.hex(" ").upper() for payload in requests],
            "units": [u.as_dict() for u in results],
            "aborted": aborted,
        },
    )
    if aborted:
        print(f"ABORTED: {aborted}")
    print(f"detail: {out_path}")
    return 4 if aborted else 0


if __name__ == "__main__":
    sys.exit(main())
