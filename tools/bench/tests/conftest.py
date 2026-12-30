"""Shared test helpers: the bench modules on sys.path, a private state file, a fake control unit
on python-can's virtual bus. No hardware and no car: every fixture here is synthetic."""

from __future__ import annotations

import sys
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path

import can
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import state  # noqa: E402
from allowlist import GatedBus  # noqa: E402

# A deliberately fake VIN (listed in .vin-allowlist). Never a real car's.
FAKE_VIN = b"FAKEFAKEFAKE12345"

# A handler gets the request bytes and returns what the unit sends back: bytes, None (silence),
# or a list of bytes and float delays (seconds), e.g. [b"\x7f\x19\x78", 0.05, b"\x59\x02\xff"].
Reply = bytes | None | list[bytes | float]
Handler = Callable[[bytes], Reply]


@pytest.fixture(autouse=True)
def private_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "bench-state.json"
    monkeypatch.setattr(state, "STATE_FILE", path)
    return path


@pytest.fixture
def channel() -> str:
    return f"test-{uuid.uuid4().hex[:8]}"


@pytest.fixture
def tester(channel: str):
    bus = GatedBus(can.Bus(interface="virtual", channel=channel), transmit=True, name="tester")
    yield bus
    bus.shutdown()


@pytest.fixture
def sniffer(channel: str):
    bus = can.Bus(interface="virtual", channel=channel)
    yield bus
    bus.shutdown()


def drain(bus: can.BusABC) -> list[can.Message]:
    frames = []
    while (msg := bus.recv(0.05)) is not None:
        frames.append(msg)
    return frames


class FakeEcu(threading.Thread):
    """Answers single-frame requests like a few control units would, over ISO-TP.

    `units` answer on their own request ID. `obd_units` (also by request ID) are the ones that answer
    a standard OBD-II request to everyone on 0x7DF, one after the other.
    """

    def __init__(
        self, channel: str, units: dict[int, Handler], offset: int = 8, obd_units: dict[int, Handler] | None = None
    ):
        super().__init__(daemon=True)
        self.units = units
        self.obd_units = obd_units or {}
        self.offset = offset
        self.bus = can.Bus(interface="virtual", channel=channel)
        self.requests: list[tuple[float, int, bytes]] = []  # every single-frame request, answered or not
        self.flow_controls: list[tuple[int, bytes]] = []
        self.stopping = threading.Event()

    def __enter__(self) -> FakeEcu:
        self.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self.stopping.set()
        self.join(timeout=2)
        self.bus.shutdown()

    def run(self) -> None:
        while not self.stopping.is_set():
            msg = self.bus.recv(0.02)
            if msg is None or msg.is_error_frame:
                continue
            data = bytes(msg.data)
            if data[0] >> 4 != 0:
                continue
            payload = data[1 : 1 + (data[0] & 0x0F)]
            self.requests.append((time.monotonic(), msg.arbitration_id, payload))
            if msg.arbitration_id == 0x7DF:
                for request_id, handler in self.obd_units.items():
                    self._reply(request_id, handler(payload))
            elif (handler := self.units.get(msg.arbitration_id)) is not None:
                self._reply(msg.arbitration_id, handler(payload))

    def _reply(self, request_id: int, reply: Reply) -> None:
        for item in reply if isinstance(reply, list) else [reply]:
            if isinstance(item, float):
                time.sleep(item)
            elif item is not None:
                self._send(request_id, item)

    def _frame(self, arbitration_id: int, data: bytes) -> can.Message:
        return can.Message(arbitration_id=arbitration_id, data=data.ljust(8, b"\xaa"), is_extended_id=False)

    def _send(self, request_id: int, payload: bytes) -> None:
        response_id = request_id + self.offset
        if len(payload) <= 7:
            self.bus.send(self._frame(response_id, bytes([len(payload)]) + payload))
            return
        self.bus.send(self._frame(response_id, bytes([0x10 | len(payload) >> 8, len(payload) & 0xFF]) + payload[:6]))
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:  # wait for the tester's flow control
            msg = self.bus.recv(0.05)
            if msg is not None and msg.arbitration_id == request_id and msg.data[0] >> 4 == 3:
                self.flow_controls.append((request_id, bytes(msg.data)))
                break
        else:
            return
        rest, sequence = payload[6:], 1
        while rest:
            self.bus.send(self._frame(response_id, bytes([0x20 | sequence]) + rest[:7]))
            rest, sequence = rest[7:], (sequence + 1) & 0x0F


def error_frame() -> can.Message:
    return can.Message(arbitration_id=0x20, data=bytes(8), is_error_frame=True, is_extended_id=False)
