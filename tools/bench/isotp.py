"""A minimal ISO-TP (ISO 15765-2) client: one single-frame request, and the response or responses.

`request` asks one control unit. `request_functional` asks every unit that takes part in standard
OBD-II at once (0x7DF) and collects their answers.

The bench tools only ever send short requests (at most 7 bytes, so one single frame) and the
flow-control frame that lets a control unit send a long response. Both go through
allowlist.GatedBus. A full ISO-TP stack (can-isotp) isn't needed for that, and keeping the
transmit side this small keeps it easy to check.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import can

from allowlist import FUNCTIONAL_OBD_ID, Allowed, GatedBus, check_request

PADDING = 0xCC  # fills a frame to 8 bytes; receivers ignore it
FLOW_CONTROL_STMIN_MS = 5  # ask for at least 5 ms between consecutive frames
NEGATIVE_RESPONSE = 0x7F
RESPONSE_PENDING = 0x78
OBD_RESPONSE_IDS = range(0x7E8, 0x7F0)  # who may answer a request on 0x7DF (ISO 15765-4)

# Negative response codes shared by UDS (ISO 14229-1) and KWP2000 (ISO 14230-3).
NRC_NAMES = {
    0x10: "generalReject",
    0x11: "serviceNotSupported",
    0x12: "subFunctionNotSupported",
    0x13: "incorrectMessageLengthOrInvalidFormat",
    0x14: "responseTooLong",
    0x21: "busyRepeatRequest",
    0x22: "conditionsNotCorrect",
    0x24: "requestSequenceError",
    0x25: "noResponseFromSubnetComponent",
    0x26: "failurePreventsExecutionOfRequestedAction",
    0x31: "requestOutOfRange",
    0x33: "securityAccessDenied",
    0x35: "invalidKey",
    0x36: "exceededNumberOfAttempts",
    0x37: "requiredTimeDelayNotExpired",
    0x78: "requestCorrectlyReceived-ResponsePending",
    0x7E: "subFunctionNotSupportedInActiveSession",
    0x7F: "serviceNotSupportedInActiveSession",
    0x80: "serviceNotSupportedInActiveDiagnosticSession (KWP2000)",
}


def nrc_text(nrc: int | None) -> str:
    if nrc is None:
        return "-"
    return f"0x{nrc:02X} {NRC_NAMES.get(nrc, 'unknown')}"


class BusErrorSeen(Exception):
    """An error frame arrived: stop transmitting."""


@dataclass
class Response:
    kind: str  # "positive", "negative", "none" (timed out) or "unexpected" (malformed or wrong service)
    allowed: Allowed
    payload: bytes = b""
    nrc: int | None = None
    elapsed_s: float = 0.0
    pending: int = 0  # how many "response pending" (NRC 0x78) came before the final answer
    other_ids: set[int] = field(default_factory=set)  # other 0x7xx IDs seen while waiting


def frame(arbitration_id: int, data: bytes) -> can.Message:
    padded = bytes(data) + bytes([PADDING]) * (8 - len(data))
    return can.Message(arbitration_id=arbitration_id, data=padded, is_extended_id=False)


@dataclass
class _Assembly:
    """One unit's answer as it arrives: a single frame, or a first frame and its consecutive frames."""

    buffer: bytearray = field(default_factory=bytearray)
    expected_length: int = 0
    next_sequence: int = 1

    def feed(self, data: bytes) -> tuple[str, bytes]:
        """Take one frame and say what it was:

        "done" and the whole message; "first" (send flow control now); "more"; "malformed" and the
        bytes so far; or "ignored" (not part of an answer).
        """
        kind = data[0] >> 4 if data else None
        if kind == 0 and not self.expected_length:  # single frame
            length = data[0] & 0x0F
            if not 1 <= length <= len(data) - 1:
                return "malformed", data
            return "done", data[1 : 1 + length]
        if kind == 1 and not self.expected_length and len(data) >= 2:  # first frame of a long response
            length = ((data[0] & 0x0F) << 8) | data[1]
            if length < 8:
                return "malformed", data
            self.expected_length, self.next_sequence = length, 1
            self.buffer = bytearray(data[2:])
            return "first", b""
        if kind == 2 and self.expected_length:  # consecutive frame
            if data[0] & 0x0F != self.next_sequence:
                return "malformed", bytes(self.buffer)
            self.next_sequence = (self.next_sequence + 1) & 0x0F
            self.buffer.extend(data[1:])
            if len(self.buffer) < self.expected_length:
                return "more", b""
            message = bytes(self.buffer[: self.expected_length])
            self.expected_length = 0
            return "done", message
        return "ignored", b""


def _drain(bus: GatedBus) -> None:
    """Drop older frames before a request, so a late answer isn't taken for the new one."""
    drain_until = time.monotonic() + 0.05
    while time.monotonic() < drain_until and (stale := bus.recv(0)) is not None:
        if stale.is_error_frame:
            raise BusErrorSeen(f"error frame before request: {stale}")


def request(
    bus: GatedBus,
    tx_id: int,
    rx_id: int,
    payload: bytes,
    *,
    timeout: float,
    cf_timeout: float = 1.0,
    pending_timeout: float = 5.0,
    max_pending: int = 20,
) -> Response:
    """Send one request as a single frame and wait for the response on rx_id."""
    allowed = check_request(payload)  # refuse before touching the bus (GatedBus checks the frame again)
    if len(payload) > 7:
        raise ValueError("requests are single frames: at most 7 bytes")
    _drain(bus)

    started = time.monotonic()
    bus.send(frame(tx_id, bytes([len(payload)]) + bytes(payload)))
    deadline = started + timeout
    result = Response("none", allowed)
    assembly = _Assembly()

    while (remaining := deadline - time.monotonic()) > 0:
        msg = bus.recv(remaining)
        if msg is None:
            break
        if msg.is_error_frame:
            raise BusErrorSeen(f"error frame while waiting for {rx_id:#x}: {msg}")
        if not msg.is_rx or msg.is_extended_id:
            continue
        if msg.arbitration_id != rx_id:
            if 0x700 <= msg.arbitration_id <= 0x7FF and msg.arbitration_id != tx_id:
                result.other_ids.add(msg.arbitration_id)
            continue

        step, message = assembly.feed(bytes(msg.data))
        if step == "malformed":
            return _finish(result, "unexpected", message, started)
        if step == "first":
            bus.send(frame(tx_id, bytes([0x30, 0x00, FLOW_CONTROL_STMIN_MS])))
            deadline = time.monotonic() + cf_timeout
        elif step == "more":
            deadline = time.monotonic() + cf_timeout
        elif step == "done":
            if _judge(result, message, payload[0], max_pending, started):
                return result
            deadline = time.monotonic() + pending_timeout

    result.elapsed_s = time.monotonic() - started
    return result


def request_functional(
    bus: GatedBus,
    payload: bytes,
    *,
    window: float = 0.2,
    cf_timeout: float = 0.15,
    pending_timeout: float = 5.5,
    max_pending: int = 5,
) -> dict[int, Response]:
    """Send one standard OBD-II request on 0x7DF and collect every unit's answer, by response ID.

    Several units can answer at once, on 0x7E8-0x7EF. The window stays open for a unit that has
    started a long answer or asked for more time (docs/research/safe-scanning.md, rules 11, 12 and
    14). Each unit's flow control goes to its own request ID (its response ID - 8), never to 0x7DF.

    A unit that doesn't support the request stays silent, so a missing answer proves nothing. A unit
    listed as "none" started an answer and never finished it.
    """
    allowed = check_request(payload)
    if len(payload) > 7:
        raise ValueError("requests are single frames: at most 7 bytes")
    _drain(bus)

    started = time.monotonic()
    bus.send(frame(FUNCTIONAL_OBD_ID, bytes([len(payload)]) + bytes(payload)))
    results: dict[int, Response] = {}
    assemblies: dict[int, _Assembly] = {}
    waiting: dict[int, float] = {}  # units in the middle of an answer, and how long to wait for each

    while (remaining := max([started + window, *waiting.values()]) - time.monotonic()) > 0:
        msg = bus.recv(remaining)
        if msg is None:
            break
        if msg.is_error_frame:
            raise BusErrorSeen(f"error frame while waiting for answers to 0x7DF: {msg}")
        unit = msg.arbitration_id
        if not msg.is_rx or msg.is_extended_id or unit not in OBD_RESPONSE_IDS:
            continue
        if unit in results and unit not in waiting:
            continue  # this unit has already given its answer

        step, message = assemblies.setdefault(unit, _Assembly()).feed(bytes(msg.data))
        if step == "ignored":
            continue
        result = results.setdefault(unit, Response("none", allowed))
        waiting.pop(unit, None)
        if step == "malformed":
            _finish(result, "unexpected", message, started)
        elif step == "done":
            if not _judge(result, message, payload[0], max_pending, started):
                waiting[unit] = time.monotonic() + pending_timeout
        else:
            if step == "first":
                bus.send(frame(unit - 8, bytes([0x30, 0x00, 0x00])))
            waiting[unit] = time.monotonic() + cf_timeout
    return results


def _judge(result: Response, message: bytes, sid: int, max_pending: int, started: float) -> bool:
    """Record a complete message in `result`. False if the unit only asked for more time."""
    if len(message) >= 3 and message[0] == NEGATIVE_RESPONSE and message[1] == sid:
        if message[2] == RESPONSE_PENDING and result.pending < max_pending:
            result.pending += 1
            return False
        result.nrc = message[2]
        _finish(result, "negative", message, started)
    elif message[0] == sid + 0x40:
        _finish(result, "positive", message, started)
    else:
        _finish(result, "unexpected", message, started)
    return True


def _finish(result: Response, kind: str, payload: bytes, started: float) -> Response:
    result.kind = kind
    result.payload = bytes(payload)
    result.elapsed_s = time.monotonic() - started
    return result
