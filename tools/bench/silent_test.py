#!/usr/bin/env python3
"""Prove that adapter B is silent (sends no acknowledgement) before it goes near a car.

BENCH ONLY: never run this with a car connected. Adapter A transmits, and B is opened in normal
mode for the control steps. (A's test frame is the allowlisted OBD-II request 7DF 02 01 00, so a
mistake would at worst ask a car for its supported PIDs. The test also stops if it sees traffic
from any third node.)

Wiring, two adapters and nothing else:

    adapter A  CAN-H ----------- CAN-H  adapter B
    adapter A  CAN-L ----------- CAN-L  adapter B
    adapter A  GND   ----------- GND    adapter B
    both on-board 120 ohm terminators ON (unpowered, a meter across H and L reads about 60 ohm)

Steps, at one bit rate:
  1. Control: B in normal mode. A sends 3 test frames; B must receive all 3. This proves the
     wiring, termination and bit rate.
  2. Silent: B reopened silent. A sends 3 test frames. With B silent no node acknowledges them,
     so A can't complete them: it sees acknowledgement errors and keeps retrying. B should pass on
     none of them: A's error flag starts right after the empty ACK slot, so B sees a form error
     and drops the frame. A frame that B passes on was acknowledged.
  3. Control again: B back in normal mode. A's frames still pending from step 2 now go through
     ("late delivery": they were not acknowledged in step 2), and 3 new frames must arrive.

PASS (exit 0): steps 1 and 3 work, B passed on nothing in step 2, and A was seen failing to get an
  acknowledgement (ACK-error or error-state frames from A, or late delivery in step 3). B is then
  recorded as silent-proven in tools/bench/.bench-state.json, for its interface, channel, USB
  serial number and silent method.
FAIL (exit 1): B passed on a step-2 frame, or A's step-2 frames were confirmed sent with no sign of
  a missing acknowledgement. Any earlier silent-proven record for B is deleted.
INCONCLUSIVE (exit 2): the control steps failed (wiring, termination, bit rate) or nothing showed
  whether A got an acknowledgement.

A two-adapter bench can't show B *receiving* while silent: without an acknowledgement there is no
valid frame to receive. listen.py shows that on the car.

Interfaces: on socketcan the kernel sets the mode, so the test prints the `ip link` command for
each step and waits for Enter. Bring A up with berr-reporting on to see its ACK errors. gs_usb and
slcan adapters are switched by the test itself; for slcan, --slcan-silent picks M1 (CANable 2.0
slcan firmware) or L (LAWICEL).

Example (A: candleLight on gs_usb, B: CANable 2.0 slcan firmware on COM5, Windows):
  silent_test.py --interface gs_usb --a-channel 0 --b-interface slcan --b-channel COM5 --bitrate 500000
Prove it at every bit rate you will listen at (500000, 250000, 125000).
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field

import can

import state
from allowlist import GatedBus
from bus import INTERFACES, SLCAN_SILENT_COMMANDS, Adapter, AdapterError, adapter_key, open_bus, socketcan_setup

TEST_ID = 0x7DF
MARK = 0x5A

# SocketCAN error-frame layout (linux/can/error.h); candleLight firmware sends the same layout.
CAN_ERR_TX_TIMEOUT = 0x01
CAN_ERR_CRTL = 0x04
CAN_ERR_PROT = 0x08
CAN_ERR_ACK = 0x20
CAN_ERR_CRTL_TX_WARNING = 0x08
CAN_ERR_CRTL_TX_PASSIVE = 0x20
CAN_ERR_PROT_LOC_ACK = 0x19
CAN_ERR_PROT_LOC_ACK_DEL = 0x1B


def probe_frame(step: int, seq: int) -> can.Message:
    """OBD-II mode 01 PID 00 on the functional ID; the padding carries the step and sequence."""
    return can.Message(
        arbitration_id=TEST_ID, data=[0x02, 0x01, 0x00, MARK, step, seq, 0xCC, 0xCC], is_extended_id=False
    )


def probe_step(msg: can.Message) -> int | None:
    data = bytes(msg.data)
    if msg.is_error_frame or msg.arbitration_id != TEST_ID or len(data) < 6 or data[:4] != b"\x02\x01\x00\x5a":
        return None
    return data[4]


def error_kind(msg: can.Message) -> str:
    """'ack' (no acknowledgement), 'tx-state' (transmit error warning/passive/timeout) or 'other'."""
    cls, data = msg.arbitration_id, bytes(msg.data) + bytes(8)
    if cls & CAN_ERR_ACK or (cls & CAN_ERR_PROT and data[3] in (CAN_ERR_PROT_LOC_ACK, CAN_ERR_PROT_LOC_ACK_DEL)):
        return "ack"
    if cls & CAN_ERR_TX_TIMEOUT or (
        cls & CAN_ERR_CRTL and data[1] & (CAN_ERR_CRTL_TX_WARNING | CAN_ERR_CRTL_TX_PASSIVE)
    ):
        return "tx-state"
    return "other"


@dataclass
class Observations:
    sent: Counter[int] = field(default_factory=Counter)  # step -> frames A sent
    send_errors: Counter[int] = field(default_factory=Counter)  # step -> sends A's interface refused
    b_frames: Counter[tuple[int, int]] = field(default_factory=Counter)  # (phase, step) -> test frames B passed on
    a_confirmed: Counter[tuple[int, int]] = field(default_factory=Counter)  # (phase, step) -> A's own frames echoed
    a_errors: Counter[tuple[int, str]] = field(default_factory=Counter)  # (phase, kind) -> error frames on A
    b_errors: Counter[int] = field(default_factory=Counter)  # phase -> error frames on B
    foreign: int = 0  # frames from neither adapter's test


def collect(a: GatedBus, b: GatedBus, obs: Observations, phase: int, seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        for name, bus in (("a", a), ("b", b)):
            while (msg := bus.recv(0.005)) is not None:
                step = probe_step(msg)
                if msg.is_error_frame:
                    if name == "a":
                        obs.a_errors[(phase, error_kind(msg))] += 1
                    else:
                        obs.b_errors[phase] += 1
                elif step is None:
                    obs.foreign += 1
                elif name == "b":
                    obs.b_frames[(phase, step)] += 1
                elif not msg.is_rx:
                    obs.a_confirmed[(phase, step)] += 1


def send_steps(a: GatedBus, obs: Observations, step: int, count: int) -> None:
    for seq in range(count):
        try:
            a.send(probe_frame(step, seq))
            obs.sent[step] += 1
        except can.CanError:
            obs.send_errors[step] += 1
        time.sleep(0.01)


def judge(obs: Observations) -> tuple[str, list[str]]:
    """PASS, FAIL or INCONCLUSIVE, with the reasons."""
    if obs.foreign:
        return "INCONCLUSIVE", [f"{obs.foreign} frame(s) from a third node: the bench must be A and B only, no car"]
    problems = []
    if obs.sent[1] == 0 or obs.b_frames[(1, 1)] < obs.sent[1]:
        problems.append(f"step 1: B received {obs.b_frames[(1, 1)]} of {obs.sent[1]} control frames")
    if obs.a_errors[(1, "ack")]:
        problems.append(f"step 1: A saw {obs.a_errors[(1, 'ack')]} ACK errors with B in normal mode")
    if obs.sent[3] == 0 or obs.b_frames[(3, 3)] < obs.sent[3]:
        problems.append(f"step 3: B received {obs.b_frames[(3, 3)]} of {obs.sent[3]} control frames")
    if problems:
        return "INCONCLUSIVE", problems + ["check wiring (H-H, L-L, GND), both terminators on, same bit rate"]

    passed_on = sum(n for (phase, _), n in obs.b_frames.items() if phase == 2)
    if passed_on:
        return "FAIL", [
            f"B passed on {passed_on} test frame(s) while set silent: it acknowledged them "
            f"(or passes on unacknowledged frames; either way it is not proven silent)"
        ]
    late = obs.b_frames[(3, 2)]
    confirmed = obs.a_confirmed[(2, 2)]
    # Some drivers echo a frame as soon as it is queued, not when it is acknowledged. Every frame
    # "confirmed" and yet still delivered late in step 3 means that; otherwise a confirmation in
    # step 2 means an acknowledgement, and only B could have given it.
    echo_on_queue = confirmed >= obs.sent[2] and late > 0
    if confirmed and not echo_on_queue:
        return "FAIL", [f"{confirmed} of A's frames were confirmed sent while B was silent: B acknowledged them"]
    evidence = []
    if obs.a_errors[(2, "ack")]:
        evidence.append(f"A reported {obs.a_errors[(2, 'ack')]} acknowledgement error(s) while B was silent")
    if obs.a_errors[(2, "tx-state")]:
        evidence.append(f"A reported {obs.a_errors[(2, 'tx-state')]} transmit error-state frame(s) while B was silent")
    if late:
        evidence.append(f"{late} frame(s) sent while B was silent went through only once B was back in normal mode")
    if not evidence:
        return "INCONCLUSIVE", [
            "nothing showed A failing to get an acknowledgement. Use socketcan with berr-reporting on, or gs_usb, "
            "for A, and leave automatic retransmission on"
        ]
    return "PASS", evidence


def run(
    a_adapter: Adapter,
    b_adapter: Adapter,
    frames: int,
    silent_seconds: float,
    ask: Callable[[str], object] = input,
) -> Observations:
    obs = Observations()

    def open_b(listen_only: bool) -> GatedBus:
        if b_adapter.interface == "socketcan":
            ask(
                f"Set B ({b_adapter.channel}) {'listen-only' if listen_only else 'to normal mode'}:\n  "
                f"{socketcan_setup(b_adapter.channel, b_adapter.bitrate, listen_only)}\nthen press Enter: "
            )
        return open_bus(b_adapter, listen_only=listen_only)

    a = open_bus(a_adapter, listen_only=False, receive_own_messages=True)
    b = None
    try:
        b = open_b(False)
        collect(a, b, obs, 0, 0.3)  # anything already on the wires
        if obs.foreign:
            return obs  # a third node (a car?): stop before sending anything
        print("step 1: control, B in normal mode")
        send_steps(a, obs, 1, frames)
        collect(a, b, obs, 1, 0.5)

        b.shutdown()
        b = open_b(True)
        print(f"step 2: B silent ({b_adapter.silent_method()}), {silent_seconds:g} s")
        collect(a, b, obs, 2, 0.2)
        send_steps(a, obs, 2, frames)
        collect(a, b, obs, 2, silent_seconds)

        b.shutdown()
        b = open_b(False)
        print("step 3: control again, B in normal mode")
        collect(a, b, obs, 3, 0.5)
        send_steps(a, obs, 3, frames)
        collect(a, b, obs, 3, 0.5)
    finally:
        a.shutdown()
        if b is not None:
            b.shutdown()
    return obs


def report(obs: Observations) -> None:
    print(f"step 1: A sent {obs.sent[1]}, B received {obs.b_frames[(1, 1)]}; A: {obs.a_errors[(1, 'ack')]} ACK errors")
    print(
        f"step 2: A sent {obs.sent[2]} ({obs.send_errors[2]} refused by A's interface), B passed on "
        f"{sum(n for (p, _), n in obs.b_frames.items() if p == 2)}; A: {obs.a_errors[(2, 'ack')]} ACK errors, "
        f"{obs.a_errors[(2, 'tx-state')]} error-state, {obs.a_errors[(2, 'other')]} other, "
        f"{obs.a_confirmed[(2, 2)]} confirmed sent; B: {obs.b_errors[2]} error frames"
    )
    print(
        f"step 3: B received {obs.b_frames[(3, 2)]} late step-2 frames and {obs.b_frames[(3, 3)]} of {obs.sent[3]} new"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--interface", required=True, choices=INTERFACES, help="adapter A's (and B's) interface")
    parser.add_argument("--b-interface", choices=INTERFACES, help="adapter B's interface, if it differs")
    parser.add_argument("--a-channel", required=True, help="adapter A (the transmitter)")
    parser.add_argument("--b-channel", required=True, help="adapter B (the one to prove silent)")
    parser.add_argument("--bitrate", required=True, type=int)
    parser.add_argument("--slcan-silent", choices=SLCAN_SILENT_COMMANDS, default="M1", help="B's silent command")
    parser.add_argument("--frames", type=int, default=3, help="test frames per step (default 3)")
    parser.add_argument("--silent-seconds", type=float, default=1.0, help="length of step 2 (default 1)")
    args = parser.parse_args(argv)

    a_adapter = Adapter(args.interface, args.a_channel, args.bitrate)
    b_adapter = Adapter(args.b_interface or args.interface, args.b_channel, args.bitrate, args.slcan_silent)
    same = (a_adapter.interface, a_adapter.channel) == (b_adapter.interface, b_adapter.channel)
    if same and a_adapter.interface != "virtual":  # two virtual buses meet on one channel name
        parser.error("A and B must be different adapters")
    key = adapter_key(b_adapter)
    print(f"BENCH ONLY, no car. A = {a_adapter.describe()}; B = {b_adapter.describe()} [{key}]")
    try:
        obs = run(a_adapter, b_adapter, args.frames, args.silent_seconds)
    except (AdapterError, can.CanError) as exc:
        print(f"could not run the test, nothing recorded: {exc}", file=sys.stderr)
        return 3

    report(obs)
    verdict, reasons = judge(obs)
    for reason in reasons:
        print(f"  - {reason}")
    if verdict == "PASS":
        state.record_silent(key, b_adapter.silent_method(), b_adapter.bitrate, reasons)
        print(f"PASS: B did not acknowledge. {key} recorded as silent-proven ({b_adapter.silent_method()}).")
        return 0
    if verdict == "FAIL":
        state.forget_silent(key)
        print(f"FAIL: B is NOT silent with {b_adapter.silent_method()}. Don't use it on a car.")
        return 1
    print("INCONCLUSIVE: nothing proven, nothing recorded.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
