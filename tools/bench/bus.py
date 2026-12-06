"""Opening a CAN adapter for the bench tools, listen-only or normal.

Interfaces (python-can names):

- socketcan (Linux): the kernel owns bit rate and mode, set with `ip link`. This module only reads
  them back (`ip -details -json link show`) and refuses a mismatch.
- gs_usb (candleLight firmware through libusb; Windows, Linux, macOS): python-can's GsUsbBus
  always starts the device in normal mode, and the gs_usb library silently drops a listen-only
  request the firmware doesn't advertise. ModeGsUsbBus starts the device in the mode asked for,
  or refuses.
- slcan (serial port: COM5, /dev/ttyACM0, /dev/tty.usbmodem...): ModeSlcanBus sends the silent
  command (M1 on CANable 2.0 slcan firmware, or the LAWICEL L) before the channel opens, and
  refuses if the adapter answers it with an error.
- virtual: python-can's in-process bus, for dry runs and tests. It has no listen-only mode.

Every bus comes back wrapped in allowlist.GatedBus, the only path to transmit.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import can

from allowlist import GatedBus

INTERFACES = ("socketcan", "gs_usb", "slcan", "virtual")
SLCAN_SILENT_COMMANDS = ("M1", "L")
SLCAN_SLEEP_AFTER_OPEN = 2.0  # seconds python-can waits after opening the serial port


class AdapterError(Exception):
    """The adapter can't be opened the way it was asked to be. Nothing was opened."""


@dataclass(frozen=True)
class Adapter:
    interface: str
    channel: str
    bitrate: int
    slcan_silent: str = "M1"  # how an slcan adapter is made silent: "M1" or "L"
    data_bitrate: int | None = None  # slcan CAN FD data rate (2000000 or 5000000), listen.py only

    def describe(self) -> str:
        return f"{self.interface} {self.channel} at {self.bitrate} bit/s"

    def silent_method(self) -> str:
        return {
            "socketcan": "socketcan listen-only (ip link)",
            "gs_usb": "gs_usb listen-only flag",
            "slcan": f"slcan {self.slcan_silent}",
            "virtual": "virtual bus (no silent mode)",
        }[self.interface]


def int_auto(text: str) -> int:
    """Parse 0x7E0, 2016 or 0b... alike."""
    return int(text, 0)


def add_adapter_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--interface", required=True, choices=INTERFACES, help="python-can interface")
    parser.add_argument(
        "--channel",
        required=True,
        help="can0 (socketcan), 0 (gs_usb device index), COM5 or /dev/ttyACM0 (slcan), any name (virtual)",
    )
    parser.add_argument("--bitrate", required=True, type=int, help="bit rate in bit/s, e.g. 500000 or 125000")


def adapter_from_args(args: argparse.Namespace) -> Adapter:
    return Adapter(args.interface, str(args.channel), args.bitrate)


# --- adapter identity -------------------------------------------------------------------------


def usb_serial(adapter: Adapter) -> str | None:
    """The adapter's USB serial number, where it can be read; None otherwise."""
    try:
        if adapter.interface == "socketcan":
            path = Path(f"/sys/class/net/{adapter.channel}/device/../serial")
            return path.read_text(encoding="ascii").strip() if path.exists() else None
        if adapter.interface == "slcan":
            from serial.tools import list_ports

            port = adapter.channel.split("@")[0]
            for info in list_ports.comports():
                if port in (info.device, info.name):
                    return info.serial_number
        if adapter.interface == "gs_usb":
            from gs_usb.gs_usb import GsUsb

            return str(GsUsb.scan()[int(adapter.channel)].serial_number)
    except Exception:  # identity is best effort; the key falls back to interface and channel
        return None
    return None


def adapter_key(adapter: Adapter) -> str:
    """Interface, channel and USB serial number: replugging into another port means proving again."""
    key = f"{adapter.interface}:{adapter.channel}"
    serial = usb_serial(adapter)
    return f"{key}:{serial}" if serial else key


# --- socketcan ----------------------------------------------------------------------------------


def parse_ip_link(text: str) -> dict[str, Any]:
    """The parts of `ip -details -json link show <channel>` the bench tools check."""
    link = json.loads(text)[0]
    info = link.get("linkinfo", {})
    data = info.get("info_data") or {}
    return {
        "kind": info.get("info_kind"),
        "up": "UP" in link.get("flags", []),
        "bitrate": (data.get("bittiming") or {}).get("bitrate"),
        "ctrlmode": set(data.get("ctrlmode") or []),
    }


def socketcan_link(channel: str) -> dict[str, Any]:
    try:
        out = subprocess.run(
            ["ip", "-details", "-json", "link", "show", channel], capture_output=True, text=True, check=True
        ).stdout
        return parse_ip_link(out)
    except (OSError, subprocess.CalledProcessError, ValueError, IndexError) as exc:
        raise AdapterError(
            f"can't read {channel}'s settings with `ip -details -json link show {channel}`: {exc}"
        ) from exc


def socketcan_setup(channel: str, bitrate: int, listen_only: bool) -> str:
    mode = "on" if listen_only else "off"
    return (
        f"sudo ip link set {channel} down && "
        f"sudo ip link set {channel} type can bitrate {bitrate} listen-only {mode} berr-reporting on && "
        f"sudo ip link set {channel} up"
    )


def check_socketcan(adapter: Adapter, listen_only: bool, link: dict[str, Any] | None = None) -> None:
    link = link if link is not None else socketcan_link(adapter.channel)
    if link["kind"] == "vcan":
        return  # the kernel's virtual CAN: no bit rate, no modes, no hardware
    problems = []
    if link["kind"] != "can":
        problems.append(f"{adapter.channel} is not a CAN interface (kind {link['kind']})")
    if not link["up"]:
        problems.append(f"{adapter.channel} is down")
    if link["bitrate"] != adapter.bitrate:
        problems.append(f"{adapter.channel} is set to {link['bitrate']} bit/s, not {adapter.bitrate}")
    is_silent = "LISTEN-ONLY" in link["ctrlmode"]
    if listen_only and not is_silent:
        problems.append(f"{adapter.channel} is not in listen-only mode")
    if not listen_only and is_silent:
        problems.append(f"{adapter.channel} is in listen-only mode and can't send")
    if "PRESUME-ACK" in link["ctrlmode"]:
        problems.append(f"{adapter.channel} has presume-ack on")
    if problems:
        raise AdapterError(
            "; ".join(problems)
            + ".\nSet it up with:\n  "
            + socketcan_setup(adapter.channel, adapter.bitrate, listen_only)
        )


# --- gs_usb -------------------------------------------------------------------------------------


def _open_gs_usb(adapter: Adapter, listen_only: bool) -> can.BusABC:
    import usb.util
    from can.interfaces.gs_usb import GsUsbBus
    from gs_usb.constants import GS_CAN_MODE_HW_TIMESTAMP, GS_CAN_MODE_LISTEN_ONLY
    from gs_usb.gs_usb import GsUsb

    class ModeGsUsbBus(GsUsbBus):  # type: ignore[misc]
        def __init__(self, index: int, bitrate: int, listen_only: bool):
            self._is_shutdown = False
            devices = GsUsb.scan()
            if index >= len(devices):
                raise AdapterError(f"no gs_usb device {index}: {len(devices)} found")
            device = devices[index]
            if listen_only and not device.device_capability.feature & GS_CAN_MODE_LISTEN_ONLY:
                raise AdapterError(
                    f"gs_usb device {index}'s firmware doesn't advertise listen-only mode: it can't be used silently"
                )
            timing = can.BitTiming.from_sample_point(
                f_clock=device.device_capability.fclk_can, bitrate=bitrate, sample_point=87.5
            )
            device.set_timing(
                prop_seg=1, phase_seg1=timing.tseg1 - 1, phase_seg2=timing.tseg2, sjw=timing.sjw, brp=timing.brp
            )
            device.start(GS_CAN_MODE_HW_TIMESTAMP | (GS_CAN_MODE_LISTEN_ONLY if listen_only else 0))
            if listen_only and not device.device_flags & GS_CAN_MODE_LISTEN_ONLY:
                device.stop()
                raise AdapterError(f"gs_usb device {index} did not accept listen-only mode")
            self.gs_usb = device
            self._index = index
            self._bitrate = bitrate
            self.channel_info = str(index)
            self._can_protocol = can.CanProtocol.CAN_20
            can.BusABC.__init__(self, channel=index)

        def shutdown(self) -> None:
            # python-can's GsUsbBus.shutdown() restarts the device with default flags (normal mode)
            # so it can be reopened. On a car at an unconfirmed bit rate that moment could disturb
            # the bus, so stop the device and release it, nothing more.
            if self._is_shutdown:
                return
            self.gs_usb.stop()
            usb.util.dispose_resources(self.gs_usb.gs_usb)
            can.BusABC.shutdown(self)

    try:
        index = int(adapter.channel)
    except ValueError:
        raise AdapterError(f"gs_usb channel is a device index (0, 1, ...), not {adapter.channel!r}") from None
    return ModeGsUsbBus(index, adapter.bitrate, listen_only)


# --- slcan --------------------------------------------------------------------------------------


def _open_slcan(adapter: Adapter, mode_command: str) -> can.BusABC:
    """mode_command: "M1" or "L" (silent, checked), or "M0" (normal mode)."""
    from can.interfaces.slcan import slcanBus

    class ModeSlcanBus(slcanBus):  # type: ignore[misc]
        def __init__(self) -> None:
            if adapter.bitrate not in self._BITRATES:
                raise AdapterError(f"slcan bit rates are {sorted(self._BITRATES)}, not {adapter.bitrate}")
            super().__init__(channel=adapter.channel, bitrate=adapter.bitrate, sleep_after_open=SLCAN_SLEEP_AFTER_OPEN)

        def set_bitrate(self, bitrate: int, data_bitrate: int | None = None) -> None:
            # python-can's version also opens the channel, and __init__ opens it again. Here it is
            # opened once, by open(), in the mode asked for.
            self.close()
            self._write(self._BITRATES[bitrate])
            if adapter.data_bitrate:
                self._write(self._DATA_BITRATES[adapter.data_bitrate])

        def open(self) -> None:
            if mode_command == "M0":
                self._write("M0")  # normal mode; firmware without M0 answers BEL, which is harmless
                self._write("O")
                return
            time.sleep(0.05)
            self.flush()
            self._write(mode_command)
            reply = self._read(0.5)
            if reply != "\r":
                self._write("C")
                self.serialPortOrig.close()
                raise AdapterError(
                    f"the adapter on {adapter.channel} answered {mode_command!r} with {reply!r} instead of OK: "
                    f"its firmware has no silent mode through {mode_command}. The channel was not opened."
                )
            if mode_command == "M1":
                self._write("O")

    return ModeSlcanBus()


# --- opening ------------------------------------------------------------------------------------


def open_bus(adapter: Adapter, *, listen_only: bool, receive_own_messages: bool = False) -> GatedBus:
    """Open the adapter, silent if listen_only, and wrap it so every send goes through the allowlist."""
    if adapter.interface not in INTERFACES:
        raise AdapterError(f"interface must be one of {INTERFACES}")
    if adapter.interface == "slcan" and listen_only and adapter.slcan_silent not in SLCAN_SILENT_COMMANDS:
        raise AdapterError(f"slcan silent command must be one of {SLCAN_SILENT_COMMANDS}")
    try:
        if adapter.interface == "socketcan":
            check_socketcan(adapter, listen_only)
            raw = can.Bus(
                interface="socketcan", channel=adapter.channel, receive_own_messages=receive_own_messages, fd=True
            )
        elif adapter.interface == "gs_usb":
            raw = _open_gs_usb(adapter, listen_only)
        elif adapter.interface == "slcan":
            raw = _open_slcan(adapter, adapter.slcan_silent if listen_only else "M0")
        else:
            raw = can.Bus(interface="virtual", channel=adapter.channel, receive_own_messages=receive_own_messages)
    except AdapterError:
        raise
    except (can.CanError, OSError, ValueError) as exc:
        # python-can wraps errors raised while an interface opens (ours included) in CanInitializationError
        if isinstance(exc.__cause__, AdapterError):
            raise exc.__cause__ from None
        raise AdapterError(f"can't open {adapter.describe()}: {exc}") from exc
    return GatedBus(raw, transmit=not listen_only, name=adapter.describe())
