#!/usr/bin/env python3
"""Address sweep: which control units answer, one harmless read per physical request ID.

For each 11-bit request ID in a range (default 0x700-0x7EF, skipping the functional OBD-II ID
0x7DF), send ONE allowlisted read as an ISO-TP single frame and wait briefly for a response on the
request ID + 8. Requests are paced (default at least 50 ms apart) so the bus is never flooded.

Safety (CLAUDE.md, rule 3). The car is parked, engine off (key on) or idling. Every request goes
through the read-only allowlist (allowlist.py). The sweep:
  - refuses to start unless the bit rate is confirmed: listen.py logged clean traffic at this bit
    rate on this adapter recently, or you pass --bitrate-confirmed with the same value;
  - listens first (--pre-listen) and aborts on any error frame, before sending anything;
  - skips IDs that already carry traffic, and IDs whose response ID does, so it never sends on an
    ID another node uses;
  - skips the response IDs of units that already answered;
  - stops at the first error frame during the sweep, and on Ctrl-C.
Stop at once if anything shows on the dash (warning lights, chimes).

Output: a summary table on stdout, and the detail in captures/private/<time>-<label>-sweep.json.
Response bytes are stored only with --keep-payloads, and VIN-shaped strings are masked even then.

Examples:
  sweep.py --interface socketcan --channel can0 --bitrate 500000 --label hs
  sweep.py --interface socketcan --channel can0 --bitrate 500000 --request "1A 87"
  sweep.py --interface gs_usb --channel 0 --bitrate 125000 --label ms --end 0x7F7 --dry-run
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from typing import Any

import isotp
import privacy
import session
from allowlist import NEVER_TRANSMIT_IDS, GatedBus, RefusedRequest, check_request
from bus import AdapterError, adapter_from_args, adapter_key, add_adapter_args, int_auto, open_bus

FUNCTIONAL_OBD_ID = 0x7DF


def parse_hex_bytes(text: str) -> bytes:
    return bytes.fromhex(text.replace("0x", "").replace(",", " "))


def plan(start: int, end: int, skip: list[int], offset: int) -> tuple[list[int], list[dict[str, str]]]:
    """Request IDs to ask, and the ones skipped with a reason."""
    ids, skipped = [], []
    for request_id in range(start, end + 1):
        if request_id == FUNCTIONAL_OBD_ID:
            skipped.append({"id": f"{request_id:#05x}", "reason": "functional OBD-II ID"})
        elif request_id in NEVER_TRANSMIT_IDS:
            skipped.append({"id": f"{request_id:#05x}", "reason": "normal traffic, never transmitted on"})
        elif request_id in skip:
            skipped.append({"id": f"{request_id:#05x}", "reason": "--skip"})
        elif not 0x700 <= request_id + offset <= 0x7FF:
            skipped.append({"id": f"{request_id:#05x}", "reason": "response ID outside 0x700-0x7FF"})
        else:
            ids.append(request_id)
    return ids, skipped


def run_sweep(
    bus: GatedBus,
    ids: list[int],
    payload: bytes,
    *,
    offset: int,
    timeout: float,
    gap: float,
    busy_ids: frozenset[int] | set[int] = frozenset(),
    keep_payloads: bool = False,
    progress: Callable[[str], None] = lambda line: None,
) -> dict[str, Any]:
    allowed = check_request(payload)
    results: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    answered_response_ids: dict[int, int] = {}
    aborted = None
    last_done = 0.0
    try:
        for request_id in ids:
            response_id = request_id + offset
            reason = None
            if request_id in busy_ids:
                reason = "ID already carries traffic"
            elif response_id in busy_ids:
                reason = f"response ID {response_id:#05x} already carries traffic"
            elif request_id in answered_response_ids:
                reason = f"response ID of {answered_response_ids[request_id]:#05x}"
            if reason:
                skipped.append({"id": f"{request_id:#05x}", "reason": reason})
                continue

            wait = gap - (time.monotonic() - last_done)
            if wait > 0:
                time.sleep(wait)
            response = isotp.request(bus, request_id, response_id, payload, timeout=timeout)
            last_done = time.monotonic()

            entry: dict[str, Any] = {
                "request_id": f"{request_id:#05x}",
                "response_id": f"{response_id:#05x}",
                "result": response.kind,
                "nrc": isotp.nrc_text(response.nrc) if response.nrc is not None else None,
                "response_pending": response.pending,
                "response_length": len(response.payload),
                "elapsed_ms": round(response.elapsed_s * 1000, 1),
                "other_ids_seen": sorted(f"{i:#05x}" for i in response.other_ids - busy_ids),
            }
            if keep_payloads and response.payload:
                hide = len(payload) if allowed.mask_response else None
                entry["payload"] = privacy.format_payload(response.payload, hide_from=hide)
            results.append(entry)
            if response.kind != "none":
                answered_response_ids[response_id] = request_id
                progress(f"{request_id:#05x} -> {response_id:#05x}: {response.kind} {entry['nrc'] or ''}".rstrip())
    except isotp.BusErrorSeen as exc:
        aborted = f"error frame on the bus, sweep stopped: {exc}"
    except KeyboardInterrupt:
        aborted = "interrupted (Ctrl-C)"
    return {
        "request": payload.hex(" ").upper(),
        "request_name": f"{allowed.protocol} {allowed.name}",
        "response_offset": offset,
        "results": results,
        "skipped": skipped,
        "aborted": aborted,
    }


def print_summary(sweep: dict[str, Any]) -> None:
    answered = [r for r in sweep["results"] if r["result"] != "none"]
    print(f"\n{'request':8} {'reply':6} {'result':11} NRC / length")
    for r in answered:
        detail = r["nrc"] if r["nrc"] else f"{r['response_length']} bytes"
        pending = f" (after {r['response_pending']}x response pending)" if r["response_pending"] else ""
        print(f"{r['request_id']:8} {r['response_id']:6} {r['result']:11} {detail}{pending}")
    positive = sum(r["result"] == "positive" for r in answered)
    negative = sum(r["result"] == "negative" for r in answered)
    print(
        f"\n{len(sweep['results'])} IDs asked, {len(answered)} answered ({positive} positive, {negative} negative, "
        f"{len(answered) - positive - negative} unexpected), {len(sweep['skipped'])} skipped."
    )
    if sweep["aborted"]:
        print(f"ABORTED: {sweep['aborted']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    add_adapter_args(parser)
    parser.add_argument("--start", type=int_auto, default=0x700, help="first request ID (default 0x700)")
    parser.add_argument("--end", type=int_auto, default=0x7EF, help="last request ID (default 0x7EF)")
    parser.add_argument("--skip", type=int_auto, action="append", default=[], help="request ID to skip (repeat)")
    parser.add_argument(
        "--response-offset", type=int_auto, default=8, help="response ID = request ID + this (default 8)"
    )
    parser.add_argument(
        "--request",
        default="22 F1 00",
        help='the one read to send, hex (default "22 F1 00"; e.g. "1A 87" or "21 01" for KWP2000 units)',
    )
    parser.add_argument("--dry-run", action="store_true", help="print the plan and exit without opening the bus")
    session.add_transmit_args(parser, timeout=0.15)
    args = parser.parse_args(argv)
    if not 0x700 <= args.start <= args.end <= 0x7FF:
        parser.error("--start and --end must satisfy 0x700 <= start <= end <= 0x7FF")

    try:
        payload = parse_hex_bytes(args.request)
        allowed = check_request(payload)
    except (ValueError, RefusedRequest) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    ids, skipped = plan(args.start, args.end, args.skip, args.response_offset)
    print(
        f"sweep: {allowed.protocol} {allowed.name} ({payload.hex(' ').upper()}), {len(ids)} IDs "
        f"{args.start:#05x}-{args.end:#05x}, response = request + {args.response_offset}, "
        f"timeout {args.timeout}s, gap {args.gap}s"
    )
    if args.dry_run:
        print("dry run: nothing sent. Skipped: " + ", ".join(f"{s['id']} ({s['reason']})" for s in skipped))
        return 0

    adapter = adapter_from_args(args)
    key = adapter_key(adapter)
    label = args.label or f"{args.bitrate // 1000}k"
    try:
        print(session.confirm_bitrate(adapter, key, args.bitrate_confirmed, args.confirm_max_age))
        out_path = privacy.private_path(f"{session.timestamp()}-{label}-sweep.json", args.out_dir)
        bus = open_bus(adapter, listen_only=False)
    except (session.NotConfirmed, privacy.NotIgnored, AdapterError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3

    with bus:
        pre = session.preflight(bus, args.pre_listen)
        print(
            f"pre-listen {args.pre_listen}s: {pre.frames} frames, {len(pre.busy_ids)} IDs busy, "
            f"{pre.error_frames} error frames"
        )
        if pre.error_frames:
            print("ABORTED before sending anything: error frame on the bus (wrong bit rate or wiring?)")
            return 4
        sweep = run_sweep(
            bus,
            ids,
            payload,
            offset=args.response_offset,
            timeout=args.timeout,
            gap=args.gap,
            busy_ids=pre.busy_ids,
            keep_payloads=args.keep_payloads,
            progress=print,
        )

    sweep["skipped"] = skipped + sweep["skipped"]
    detail = {
        "tool": "sweep",
        "adapter": key,
        "bitrate": adapter.bitrate,
        "label": label,
        "timeout_s": args.timeout,
        "gap_s": args.gap,
        "pre_listen": {
            "seconds": args.pre_listen,
            "frames": pre.frames,
            "busy_ids": sorted(f"{i:#05x}" for i in pre.busy_ids),
        },
        **sweep,
    }
    session.write_json(out_path, detail)
    print_summary(sweep)
    print(f"detail: {out_path}")
    return 4 if sweep["aborted"] else 0


if __name__ == "__main__":
    sys.exit(main())
