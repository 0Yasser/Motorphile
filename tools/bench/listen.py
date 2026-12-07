#!/usr/bin/env python3
"""Listen-only logger: log every frame on one or two CAN pairs without ever transmitting.

Opens each adapter in listen-only (silent) mode, which it refuses to do unless silent_test.py
proved that adapter silent (recorded in tools/bench/.bench-state.json) or you pass
--i-proved-silent. Logs every frame with its timestamp, candump style, to
captures/private/<time>-<label>.log (git-ignored, never committed), and prints a live summary
each second: frames per second, distinct IDs, CAN FD frames, error frames.

Bit-rate confirmation: when a session ends with at least --min-frames frames and no error frame,
the bit rate counts as confirmed for that adapter, and sweep.py / dtcs.py may transmit at it for
the next two hours. Error frames, or no traffic at all, confirm nothing: try the next likely bit
rate, still listen-only.

Two adapters at once: repeat --channel, --bitrate and --label (and --interface if they differ).
Ford HS-CAN (pins 6/14) and MS-CAN (pins 3/11):
  listen.py --interface socketcan --channel can0 --bitrate 500000 --label hs \\
                                  --channel can1 --bitrate 125000 --label ms

Interfaces:
  socketcan  bring it up listen-only first, e.g.
             sudo ip link set can0 type can bitrate 500000 listen-only on berr-reporting on
             sudo ip link set can0 up
             listen.py checks the bit rate and the listen-only flag and refuses a mismatch.
  gs_usb     opened with the gs_usb listen-only flag; refused if the firmware doesn't offer it.
             Classic CAN only: CAN FD frames would show as error frames or not at all.
  slcan      opened with the silent command proven by silent_test.py (M1 or L).
             --data-bitrate 2000000 sets the CAN FD data rate on CANable 2.0 FD firmware.
             slcan reports no error frames, so only clean traffic confirms a bit rate.
"""

from __future__ import annotations

import argparse
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import can

import privacy
import session
import state
from allowlist import GatedBus
from bus import INTERFACES, SLCAN_SILENT_COMMANDS, Adapter, AdapterError, adapter_key, open_bus


@dataclass
class Stats:
    frames: int = 0
    error_frames: int = 0
    fd_frames: int = 0
    ids: set[tuple[int, bool]] = field(default_factory=set)
    window: int = 0
    last_error: str = ""
    lock: threading.Lock = field(default_factory=threading.Lock)

    def add(self, msg: can.Message) -> None:
        with self.lock:
            if msg.is_error_frame:
                self.error_frames += 1
                self.last_error = f"error frame {msg.arbitration_id:#010x} {bytes(msg.data).hex(' ')}"
                return
            self.frames += 1
            self.window += 1
            self.ids.add((msg.arbitration_id, msg.is_extended_id))
            if msg.is_fd:
                self.fd_frames += 1

    def tick(self) -> str:
        with self.lock:
            rate, self.window = self.window, 0
            return (
                f"{rate:5d} fps | {len(self.ids):3d} IDs | FD {self.fd_frames} | "
                f"errors {self.error_frames} | {self.frames} frames"
            )


@dataclass
class Channel:
    adapter: Adapter
    label: str
    key: str
    bus: GatedBus
    path: Path
    stats: Stats = field(default_factory=Stats)


def _read(channel: Channel, stop: threading.Event) -> None:
    writer = can.CanutilsLogWriter(channel.path, channel=channel.label)
    try:
        while not stop.is_set():
            msg = channel.bus.recv(0.2)
            if msg is None:
                continue
            msg.channel = channel.label
            writer.on_message_received(msg)
            channel.stats.add(msg)
    finally:
        writer.stop()


def run(channels: list[Channel], duration: float | None, min_frames: int, out: Callable[[str], None] = print) -> None:
    """Log until `duration` seconds pass or Ctrl-C, then report and record confirmed bit rates."""
    stop = threading.Event()
    threads = [threading.Thread(target=_read, args=(c, stop), daemon=True) for c in channels]
    for t in threads:
        t.start()
    started = time.monotonic()
    try:
        while duration is None or time.monotonic() - started < duration:
            time.sleep(1.0)
            out("  ".join(f"[{c.label}] {c.stats.tick()}" for c in channels))
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        for t in threads:
            t.join(timeout=2)
        for c in channels:
            c.bus.shutdown()

    for c in channels:
        s = c.stats
        out(
            f"\n[{c.label}] {c.adapter.describe()}: {s.frames} frames, {len(s.ids)} distinct IDs, "
            f"{s.fd_frames} CAN FD frames, {s.error_frames} error frames. Log: {c.path}"
        )
        if s.last_error:
            out(f"[{c.label}] last {s.last_error}")
        if s.fd_frames:
            out(f"[{c.label}] CAN FD frames are on this pair.")
        if s.frames >= min_frames and s.error_frames == 0:
            state.record_bitrate(c.key, c.adapter.bitrate, c.label, s.frames, s.error_frames)
            out(f"[{c.label}] bit rate {c.adapter.bitrate} confirmed for {c.key}: clean traffic, no error frames.")
            if c.adapter.interface == "slcan":
                out(f"[{c.label}] (slcan reports no error frames: confirmed on clean traffic alone.)")
        elif s.error_frames:
            out(f"[{c.label}] bit rate NOT confirmed: error frames. Wrong bit rate or wrong pins? Try the next rate.")
        elif s.frames == 0:
            out(
                f"[{c.label}] bit rate NOT confirmed: no traffic. Wrong pins, key off, a gateway keeping the port "
                f"quiet, or a wrong bit rate on an interface that doesn't report errors."
            )
        else:
            out(f"[{c.label}] bit rate NOT confirmed: only {s.frames} frames (need {min_frames}). Listen longer.")


def _expand(values: list[str] | None, count: int, name: str, default: list[str] | None = None) -> list[str]:
    if not values:
        if default is None:
            raise SystemExit(f"listen.py: give {name}")
        return default
    if len(values) == 1:
        return values * count
    if len(values) != count:
        raise SystemExit(f"listen.py: give {name} once, or once per --channel")
    return values


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--interface", action="append", choices=INTERFACES, help="once, or once per --channel")
    parser.add_argument("--channel", action="append", required=True, help="repeat for a second adapter")
    parser.add_argument("--bitrate", action="append", type=int, required=True, help="once per --channel")
    parser.add_argument("--label", action="append", help="once per --channel, e.g. hs / ms (default: bit rate)")
    parser.add_argument("--slcan-silent", choices=SLCAN_SILENT_COMMANDS, help="default: what silent_test.py proved")
    parser.add_argument("--data-bitrate", type=int, choices=(2000000, 5000000), help="slcan CAN FD data rate")
    parser.add_argument("--duration", type=float, help="seconds (default: until Ctrl-C)")
    parser.add_argument("--min-frames", type=int, default=20, help="frames needed to confirm a bit rate (default 20)")
    parser.add_argument("--out-dir", type=Path, help="default captures/private/ (must be git-ignored)")
    parser.add_argument(
        "--i-proved-silent",
        action="store_true",
        help="skip the silent-proven check: you proved this adapter silent another way. Know what you're doing.",
    )
    args = parser.parse_args(argv)

    count = len(args.channel)
    if len(args.bitrate) != count:
        parser.error("give --bitrate once per --channel")
    interfaces = _expand(args.interface, count, "--interface")
    labels = _expand(args.label, count, "--label", default=[f"{b // 1000}k" for b in args.bitrate])
    if len(set(labels)) != count:
        parser.error("labels must differ")

    stamp = session.timestamp()
    channels: list[Channel] = []
    try:
        for interface, channel, bitrate, label in zip(interfaces, args.channel, args.bitrate, labels):
            adapter = Adapter(interface, channel, bitrate, args.slcan_silent or "M1", args.data_bitrate)
            key = adapter_key(adapter)
            record = state.silent_record(key)
            if record is not None and interface == "slcan" and args.slcan_silent is None:
                adapter = Adapter(interface, channel, bitrate, record["method"].split()[-1], args.data_bitrate)
            if record is None or record["method"] != adapter.silent_method():
                if not args.i_proved_silent:
                    proven = f" (proven: {record['method']})" if record else ""
                    raise AdapterError(
                        f"{key} is not proven silent with {adapter.silent_method()}{proven}. "
                        f"Run silent_test.py on the bench first, or pass --i-proved-silent."
                    )
                print(f"[{label}] WARNING: {key} not proven silent by silent_test.py; --i-proved-silent given.")
            path = privacy.private_path(f"{stamp}-{label}.log", args.out_dir)
            bus = open_bus(adapter, listen_only=True)
            channels.append(Channel(adapter, label, key, bus, path))
            print(f"[{label}] {adapter.describe()}, listen-only ({adapter.silent_method()}), logging to {path}")
    except (AdapterError, privacy.NotIgnored) as exc:
        for c in channels:
            c.bus.shutdown()
        print(f"refused: {exc}", file=sys.stderr)
        return 3

    print("Ctrl-C to stop." if args.duration is None else f"Listening for {args.duration:g} s.")
    run(channels, args.duration, args.min_frames)
    return 0


if __name__ == "__main__":
    sys.exit(main())
