"""How each interface is put into listen-only mode, checked without hardware.

The slcan and gs_usb adapters are replaced by fakes that answer the way the python-can and gs_usb
code paths expect. They show the order of commands and the refusals; they don't prove a real
adapter's firmware is silent. Only silent_test.py on the bench does that.
"""

from __future__ import annotations

import json

import can
import can.interfaces.slcan
import pytest
import usb.util
from gs_usb.constants import (
    GS_CAN_MODE_HW_TIMESTAMP,
    GS_CAN_MODE_LISTEN_ONLY,
    GS_CAN_MODE_LOOP_BACK,
    GS_CAN_MODE_ONE_SHOT,
)
from gs_usb.gs_usb import GsUsb

import bus
from bus import Adapter, AdapterError, open_bus

# --- socketcan: what `ip -details -json link show` reports ---------------------------------------


def ip_link(kind: str = "can", up: bool = True, bitrate: int = 500000, ctrlmode: tuple[str, ...] = ()) -> str:
    info_data = {"state": "ERROR-ACTIVE", "restart_ms": 0, "bittiming": {"bitrate": bitrate, "sample_point": "0.875"}}
    if ctrlmode:
        info_data["ctrlmode"] = list(ctrlmode)
    flags = ["NOARP", "ECHO"] + (["UP", "LOWER_UP"] if up else [])
    return json.dumps([{"ifname": "can0", "flags": flags, "linkinfo": {"info_kind": kind, "info_data": info_data}}])


def check(listen_only: bool, **link: object) -> None:
    bus.check_socketcan(Adapter("socketcan", "can0", 500000), listen_only, bus.parse_ip_link(ip_link(**link)))


def test_socketcan_listen_only_checked() -> None:
    check(True, ctrlmode=("LISTEN-ONLY", "BERR-REPORTING"))
    check(False, ctrlmode=("BERR-REPORTING",))
    check(False)
    with pytest.raises(AdapterError, match="not in listen-only"):
        check(True, ctrlmode=("BERR-REPORTING",))
    with pytest.raises(AdapterError, match="listen-only mode and can't send"):
        check(False, ctrlmode=("LISTEN-ONLY",))


def test_socketcan_bitrate_state_and_presume_ack_checked() -> None:
    with pytest.raises(AdapterError, match="set to 125000"):
        check(True, bitrate=125000, ctrlmode=("LISTEN-ONLY",))
    with pytest.raises(AdapterError, match="down"):
        check(True, up=False, ctrlmode=("LISTEN-ONLY",))
    with pytest.raises(AdapterError, match="presume-ack"):
        check(False, ctrlmode=("PRESUME-ACK",))
    check(True, kind="vcan")  # the kernel's virtual CAN has no modes


def test_socketcan_error_tells_how_to_set_it_up() -> None:
    with pytest.raises(AdapterError) as error:
        check(True)
    assert "type can bitrate 500000 listen-only on" in str(error.value)


# --- slcan: a fake serial port that answers like slcan firmware ----------------------------------


class FakeSerialPort:
    def __init__(self, refuse: set[str]):
        self.commands: list[str] = []
        self.refuse = refuse
        self.replies = bytearray()
        self.closed = False

    def write(self, data: bytes) -> None:
        for command in data.decode().split("\r")[:-1]:
            self.commands.append(command)
            self.replies += b"\a" if command in self.refuse or not command else b"\r"

    def read(self, size: int = 1) -> bytes:
        chunk = bytes(self.replies[:size])
        del self.replies[:size]
        return chunk

    @property
    def in_waiting(self) -> int:
        return len(self.replies)

    def flush(self) -> None:
        pass

    def reset_input_buffer(self) -> None:
        self.replies.clear()

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def slcan_port(monkeypatch: pytest.MonkeyPatch):
    def make(refuse: set[str] = frozenset()) -> FakeSerialPort:
        port = FakeSerialPort(set(refuse))
        monkeypatch.setattr(can.interfaces.slcan.serial, "serial_for_url", lambda *a, **k: port)
        return port

    monkeypatch.setattr(bus, "SLCAN_SLEEP_AFTER_OPEN", 0)
    return make


def test_slcan_m1_is_sent_before_the_channel_opens(slcan_port) -> None:
    port = slcan_port()
    gated = open_bus(Adapter("slcan", "COM5", 500000, "M1"), listen_only=True)
    assert port.commands == ["C", "S6", "M1", "O"]
    assert not gated.can_transmit
    gated.shutdown()


def test_slcan_refuses_when_the_firmware_rejects_m1(slcan_port) -> None:
    port = slcan_port(refuse={"M1"})
    with pytest.raises(AdapterError, match="no silent mode through M1"):
        open_bus(Adapter("slcan", "COM5", 500000, "M1"), listen_only=True)
    assert "O" not in port.commands and "L" not in port.commands
    assert port.closed


def test_slcan_l_and_fd_data_rate(slcan_port) -> None:
    port = slcan_port()
    open_bus(Adapter("slcan", "/dev/ttyACM0", 125000, "L", data_bitrate=2000000), listen_only=True).shutdown()
    assert port.commands[:4] == ["C", "S4", "Y2", "L"]
    assert "O" not in port.commands


def test_slcan_refuses_l_when_rejected(slcan_port) -> None:
    port = slcan_port(refuse={"L"})
    with pytest.raises(AdapterError):
        open_bus(Adapter("slcan", "COM5", 500000, "L"), listen_only=True)
    assert "O" not in port.commands


def test_slcan_normal_mode_clears_silent_mode_first(slcan_port) -> None:
    port = slcan_port()
    open_bus(Adapter("slcan", "COM5", 500000), listen_only=False).shutdown()
    assert port.commands[:4] == ["C", "S6", "M0", "O"]


def test_slcan_unsupported_bitrate(slcan_port) -> None:
    slcan_port()
    with pytest.raises(AdapterError, match="slcan bit rates"):
        open_bus(Adapter("slcan", "COM5", 400000), listen_only=True)


# --- gs_usb: a fake device that masks flags the way the gs_usb library does ----------------------


class FakeCapability:
    def __init__(self, feature: int):
        self.feature = feature
        self.fclk_can = 48_000_000


class FakeGsUsbDevice:
    def __init__(self, feature: int):
        self.device_capability = FakeCapability(feature)
        self.device_flags: int | None = None
        self.starts: list[int] = []
        self.stops = 0
        self.gs_usb = object()

    def set_timing(self, **timing: int) -> None:
        self.timing = timing

    def start(self, flags: int = GS_CAN_MODE_HW_TIMESTAMP) -> None:
        # like gs_usb 0.3.1: drop what the device doesn't advertise, without a word
        flags &= self.device_capability.feature
        flags &= GS_CAN_MODE_LISTEN_ONLY | GS_CAN_MODE_LOOP_BACK | GS_CAN_MODE_ONE_SHOT | GS_CAN_MODE_HW_TIMESTAMP
        self.device_flags = flags
        self.starts.append(flags)

    def stop(self) -> None:
        self.stops += 1


@pytest.fixture
def gs_usb_device(monkeypatch: pytest.MonkeyPatch):
    def make(feature: int) -> FakeGsUsbDevice:
        device = FakeGsUsbDevice(feature)
        monkeypatch.setattr(GsUsb, "scan", classmethod(lambda cls: [device]))
        return device

    monkeypatch.setattr(usb.util, "dispose_resources", lambda device: None)
    return make


def test_gs_usb_refuses_firmware_without_listen_only(gs_usb_device) -> None:
    device = gs_usb_device(GS_CAN_MODE_HW_TIMESTAMP)
    with pytest.raises(AdapterError, match="doesn't advertise listen-only"):
        open_bus(Adapter("gs_usb", "0", 500000), listen_only=True)
    assert device.starts == []  # never started, not even in normal mode


def test_gs_usb_starts_listen_only_and_never_restarts_in_normal_mode(gs_usb_device) -> None:
    device = gs_usb_device(GS_CAN_MODE_HW_TIMESTAMP | GS_CAN_MODE_LISTEN_ONLY)
    gated = open_bus(Adapter("gs_usb", "0", 500000), listen_only=True)
    assert device.starts == [GS_CAN_MODE_HW_TIMESTAMP | GS_CAN_MODE_LISTEN_ONLY]
    gated.shutdown()
    assert device.stops == 1
    assert device.starts == [GS_CAN_MODE_HW_TIMESTAMP | GS_CAN_MODE_LISTEN_ONLY]  # python-can would restart here


def test_gs_usb_normal_mode(gs_usb_device) -> None:
    device = gs_usb_device(GS_CAN_MODE_HW_TIMESTAMP | GS_CAN_MODE_LISTEN_ONLY)
    gated = open_bus(Adapter("gs_usb", "0", 125000), listen_only=False)
    assert device.starts == [GS_CAN_MODE_HW_TIMESTAMP]
    assert gated.can_transmit
    gated.shutdown()


def test_gs_usb_channel_is_an_index(gs_usb_device) -> None:
    gs_usb_device(GS_CAN_MODE_LISTEN_ONLY)
    with pytest.raises(AdapterError, match="device index"):
        open_bus(Adapter("gs_usb", "can0", 500000), listen_only=True)
