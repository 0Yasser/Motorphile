"""A minimal ISO-TP (ISO 15765-2) client: one single-frame request, one response.

The bench tools only ever send short requests (at most 7 bytes, so one single frame) and the
flow-control frame that lets a control unit send a long response. Both go through
allowlist.GatedBus. A full ISO-TP stack (can-isotp) isn't needed for that, and keeping the
transmit side this small keeps it easy to check.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import can

from allowlist import Allowed, GatedBus, check_request

PADDING = 0xCC  # fills a frame to 8 bytes; receivers ignore it
FLOW_CONTROL_STMIN_MS = 5  # ask for at least 5 ms between consecutive frames
NEGATIVE_RESPONSE = 0x7F
RESPONSE_PENDING = 0x78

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

    drain_until = time.monotonic() + 0.05
    while time.monotonic() < drain_until and (stale := bus.recv(0)) is not None:  # drop older frames
        if stale.is_error_frame:
            raise BusErrorSeen(f"error frame before request: {stale}")

    sid = payload[0]
    started = time.monotonic()
    bus.send(frame(tx_id, bytes([len(payload)]) + bytes(payload)))
    deadline = started + timeout
    result = Response("none", allowed)
    buffer = bytearray()
    expected_length = 0
    next_sequence = 1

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

        data = bytes(msg.data)
        if not data:
            continue
        kind = data[0] >> 4
        if kind == 0 and not expected_length:  # single frame
            length = data[0] & 0x0F
            if not 1 <= length <= len(data) - 1:
                return _finish(result, "unexpected", data, started)
            message = data[1 : 1 + length]
        elif kind == 1 and not expected_length:  # first frame of a long response
            expected_length = ((data[0] & 0x0F) << 8) | data[1]
            if expected_length < 8:
                return _finish(result, "unexpected", data, started)
            buffer = bytearray(data[2:])
            bus.send(frame(tx_id, bytes([0x30, 0x00, FLOW_CONTROL_STMIN_MS])))
            deadline = time.monotonic() + cf_timeout
            continue
        elif kind == 2 and expected_length:  # consecutive frame
            if data[0] & 0x0F != next_sequence:
                return _finish(result, "unexpected", bytes(buffer), started)
            next_sequence = (next_sequence + 1) & 0x0F
            buffer.extend(data[1:])
            if len(buffer) < expected_length:
                deadline = time.monotonic() + cf_timeout
                continue
            message = bytes(buffer[:expected_length])
            expected_length = 0
        else:
            continue

        if len(message) >= 3 and message[0] == NEGATIVE_RESPONSE and message[1] == sid:
            if message[2] == RESPONSE_PENDING and result.pending < max_pending:
                result.pending += 1
                deadline = time.monotonic() + pending_timeout
                continue
            result.nrc = message[2]
            return _finish(result, "negative", message, started)
        if message[0] == sid + 0x40:
            return _finish(result, "positive", message, started)
        return _finish(result, "unexpected", message, started)

    result.elapsed_s = time.monotonic() - started
    return result


def _finish(result: Response, kind: str, payload: bytes, started: float) -> Response:
    result.kind = kind
    result.payload = bytes(payload)
    result.elapsed_s = time.monotonic() - started
    return result
