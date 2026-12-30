"""What the transmitting tools (obd2.py, sweep.py, dtcs.py) share: the bit-rate gate, a short listen before
the first request, pacing options and output files."""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import state
from allowlist import GatedBus
from bus import Adapter

DEFAULT_CONFIRM_MAX_AGE_MIN = 120


class NotConfirmed(Exception):
    """The bit rate wasn't confirmed: nothing may be sent."""


def add_transmit_args(parser: argparse.ArgumentParser, *, timeout: float) -> None:
    parser.add_argument(
        "--bitrate-confirmed",
        type=int,
        metavar="BITRATE",
        help="you confirmed this bit rate on these pins some other way; must equal --bitrate",
    )
    parser.add_argument(
        "--confirm-max-age",
        type=float,
        default=DEFAULT_CONFIRM_MAX_AGE_MIN,
        metavar="MINUTES",
        help=f"how old listen.py's confirmation may be (default {DEFAULT_CONFIRM_MAX_AGE_MIN})",
    )
    parser.add_argument(
        "--timeout", type=float, default=timeout, help=f"seconds to wait for a response (default {timeout})"
    )
    parser.add_argument("--gap", type=float, default=0.05, help="minimum seconds between requests (default 0.05)")
    parser.add_argument(
        "--pre-listen",
        type=float,
        default=2.0,
        metavar="SECONDS",
        help="listen this long before the first request: any error frame aborts, busy IDs are skipped (default 2)",
    )
    parser.add_argument(
        "--keep-payloads",
        action="store_true",
        help="store response bytes in the detail file (VIN-shaped strings are still masked)",
    )
    parser.add_argument("--label", help="name for the output file, e.g. hs or ms (default: bit rate)")
    parser.add_argument("--out-dir", type=Path, help="default captures/private/ (must be git-ignored)")


def confirm_bitrate(adapter: Adapter, key: str, confirmed_flag: int | None, max_age_min: float) -> str:
    """Return how the bit rate was confirmed; raise NotConfirmed if it wasn't."""
    if confirmed_flag is not None:
        if confirmed_flag != adapter.bitrate:
            raise NotConfirmed(
                f"--bitrate-confirmed {confirmed_flag} doesn't match --bitrate {adapter.bitrate}: nothing sent"
            )
        return f"{adapter.bitrate} bit/s confirmed by --bitrate-confirmed"
    record = state.bitrate_record(key, adapter.bitrate, max_age_min * 60)
    if record is None:
        raise NotConfirmed(
            f"{adapter.bitrate} bit/s isn't confirmed for {key} in the last {max_age_min:g} minutes. "
            f"Run listen.py on these pins first (it confirms the bit rate when it logs clean traffic), "
            f"or pass --bitrate-confirmed {adapter.bitrate} if you confirmed it another way. Nothing sent."
        )
    return (
        f"{adapter.bitrate} bit/s confirmed by listen.py at {record['at']} "
        f"(label {record['label']}, {record['frames']} frames, {record['error_frames']} error frames)"
    )


@dataclass
class Preflight:
    frames: int = 0
    error_frames: int = 0
    busy_ids: set[int] = field(default_factory=set)


def preflight(bus: GatedBus, seconds: float) -> Preflight:
    """Listen before the first request: which IDs carry traffic already, and any error frame."""
    result = Preflight()
    deadline = time.monotonic() + seconds
    while (remaining := deadline - time.monotonic()) > 0:
        msg = bus.recv(min(remaining, 0.1))
        if msg is None:
            continue
        if msg.is_error_frame:
            result.error_frames += 1
            break  # stop listening at the first error: the caller aborts
        if msg.is_rx and not msg.is_extended_id:
            result.frames += 1
            result.busy_ids.add(msg.arbitration_id)
    return result


def timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
