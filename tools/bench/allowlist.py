"""The read-only request allowlist: the safety core of the bench tools (CLAUDE.md, rule 3).

Every frame the bench tools put on a bus goes through `GatedBus.send`, which calls `check_frame`.
`check_frame` accepts only:

- an ISO-TP single frame on an 11-bit diagnostic ID (0x700-0x7FF) whose request passes
  `check_request`, or
- an ISO-TP flow-control frame "continue to send" (0x30), which the tester has to send to receive
  a multi-frame response.

`check_request` accepts only the reads listed below and refuses everything else, before anything
touches the bus. There is no option to widen it from the command line: a new request means a
change to this file, reviewed in a pull request.
"""

from __future__ import annotations

from dataclasses import dataclass

import can


class RefusedRequest(Exception):
    """A request or frame that is not on the read-only allowlist. Nothing was sent."""


@dataclass(frozen=True)
class Allowed:
    protocol: str
    name: str
    # The response holds the VIN: never print or store its data (CLAUDE.md, rule 2).
    mask_response: bool = False


# OBD-II (SAE J1979 / ISO 15765-4) modes.
OBD_CURRENT_DATA = 0x01
OBD_STORED_CODES = 0x03
OBD_PENDING_CODES = 0x07
OBD_VEHICLE_INFO = 0x09
OBD_PERMANENT_CODES = 0x0A
OBD_VIN_PID = 0x02

# UDS (ISO 14229-1).
UDS_SESSION_CONTROL = 0x10
UDS_READ_DTC_INFO = 0x19
UDS_READ_DID = 0x22
TESTER_PRESENT = 0x3E  # same service ID in UDS and KWP2000

UDS_SESSIONS = {0x01: "default session"}  # default only (docs/research/safe-scanning.md): never 0x02 or 0x03

# ReadDTCInformation sub-function -> (name, number of bytes after the service ID).
UDS_DTC_SUBFUNCTIONS = {
    0x01: ("reportNumberOfDTCByStatusMask", 2),  # 19 01 mask
    0x02: ("reportDTCByStatusMask", 2),  # 19 02 mask
    0x04: ("reportDTCSnapshotRecordByDTCNumber", 5),  # 19 04 DTC(3) record
    0x06: ("reportDTCExtDataRecordByDTCNumber", 5),  # 19 06 DTC(3) record
    0x0A: ("reportSupportedDTC", 1),  # 19 0A
}

UDS_DIDS = {
    0xF100: "Hyundai software ID",
    0xF186: "active diagnostic session",
    0xF187: "spare part number",
    0xF18A: "system supplier identifier",
    0xF18C: "ECU serial number",
    0xF190: "VIN",
    0xF191: "ECU hardware number",
    0xF194: "system supplier ECU software number",
    0xF195: "system supplier ECU software version",
}
UDS_VIN_DIDS = {0xF190}

# KWP2000 (ISO 14230-3) services carried over ISO-TP on CAN.
KWP_READ_DTC_BY_STATUS = 0x18
KWP_READ_ECU_ID = 0x1A
KWP_READ_LOCAL_ID = 0x21

# ReadEcuIdentification options 0x80-0x9F: the standard identification records. 0x90 is the VIN.
KWP_ECU_ID_OPTIONS = range(0x80, 0xA0)
KWP_VIN_OPTION = 0x90
# ReadDTCByStatus: mode and group of DTC, as listed in NI's KWP2000 ReadDTCByStatus reference.
KWP_DTC_MODES = {0x02: "all identified", 0x03: "all supported"}
KWP_DTC_GROUPS = {
    0x0000: "powertrain",
    0x4000: "chassis",
    0x8000: "body",
    0xC000: "network",
    0xFF00: "all",
    # SSF 14230-3 (section 8.2.3.1) spells "all" FFFF, and reads any other value as one specific code or
    # a group of the maker's own. A unit that follows it can answer FF00 with "no codes" and have some.
    0xFFFF: "all (SSF 14230-3)",
}

TESTER_PRESENT_FORMS = {
    b"": "TesterPresent",
    b"\x00": "TesterPresent",
    b"\x80": "TesterPresent, no response",
    b"\x01": "TesterPresent (KWP2000, response required)",
    b"\x02": "TesterPresent (KWP2000, no response)",
}

DIAGNOSTIC_IDS = range(0x700, 0x800)
FUNCTIONAL_OBD_ID = 0x7DF  # carries standard OBD-II requests only (docs/research/safe-scanning.md)
# IDs that carry normal (non-diagnostic) traffic on a supported car: never transmitted on.
NEVER_TRANSMIT_IDS = {
    0x7C0: "2015 Elantra: ESC to steering-angle-sensor message CAL_SAS11 (docs/research/safe-scanning.md)",
}
FLOW_CONTROL_CONTINUE = 0x30


def check_request(payload: bytes) -> Allowed:
    """Return what the request is if it is on the allowlist; raise RefusedRequest otherwise."""
    request = bytes(payload)
    if not request:
        raise RefusedRequest("empty request")
    sid, args = request[0], request[1:]

    if sid == OBD_CURRENT_DATA and 1 <= len(args) <= 6:
        return Allowed("OBD-II", f"mode 01 current data, PID {args.hex(' ').upper()}")
    if sid in (OBD_STORED_CODES, OBD_PENDING_CODES, OBD_PERMANENT_CODES) and not args:
        name = {0x03: "stored", 0x07: "pending", 0x0A: "permanent"}[sid]
        return Allowed("OBD-II", f"mode {sid:02X} {name} fault codes")
    if sid == OBD_VEHICLE_INFO and len(args) == 1:
        return Allowed(
            "OBD-II", f"mode 09 vehicle information, PID {args[0]:02X}", mask_response=args[0] == OBD_VIN_PID
        )

    if sid == UDS_SESSION_CONTROL and len(args) == 1 and args[0] in UDS_SESSIONS:
        return Allowed("UDS", f"DiagnosticSessionControl, {UDS_SESSIONS[args[0]]}")
    if sid == UDS_READ_DTC_INFO and args and args[0] in UDS_DTC_SUBFUNCTIONS:
        name, length = UDS_DTC_SUBFUNCTIONS[args[0]]
        if len(args) == length:
            return Allowed("UDS", f"ReadDTCInformation {args[0]:02X} {name}")
    if sid == UDS_READ_DID and len(args) == 2:
        did = int.from_bytes(args, "big")
        if did in UDS_DIDS:
            return Allowed("UDS", f"ReadDataByIdentifier {did:04X} {UDS_DIDS[did]}", mask_response=did in UDS_VIN_DIDS)
    if sid == TESTER_PRESENT and args in TESTER_PRESENT_FORMS:
        return Allowed("UDS/KWP2000", TESTER_PRESENT_FORMS[args])

    if sid == KWP_READ_DTC_BY_STATUS and len(args) == 3:
        group = int.from_bytes(args[1:], "big")
        if args[0] in KWP_DTC_MODES and group in KWP_DTC_GROUPS:
            return Allowed(
                "KWP2000",
                f"ReadDTCByStatus, {KWP_DTC_MODES[args[0]]}, group {KWP_DTC_GROUPS[group]}",
            )
    if sid == KWP_READ_ECU_ID and len(args) == 1 and args[0] in KWP_ECU_ID_OPTIONS:
        return Allowed("KWP2000", f"ReadEcuIdentification {args[0]:02X}", mask_response=args[0] == KWP_VIN_OPTION)
    if sid == KWP_READ_LOCAL_ID and len(args) == 1 and 0x01 <= args[0] <= 0xFE:
        return Allowed("KWP2000", f"ReadDataByLocalIdentifier {args[0]:02X}")

    raise RefusedRequest(f"not on the read-only allowlist: {request.hex(' ').upper()}")


def check_frame(msg: can.Message) -> Allowed:
    """Return what the raw CAN frame carries if the bench tools may send it; raise RefusedRequest otherwise."""
    if msg.is_error_frame or msg.is_remote_frame or msg.is_fd:
        raise RefusedRequest("only classic CAN data frames are sent")
    if msg.is_extended_id or msg.arbitration_id not in DIAGNOSTIC_IDS:
        raise RefusedRequest(f"ID {msg.arbitration_id:#x} is outside the 11-bit diagnostic range 0x700-0x7FF")
    if msg.arbitration_id in NEVER_TRANSMIT_IDS:
        raise RefusedRequest(f"ID {msg.arbitration_id:#x} carries normal traffic: {NEVER_TRANSMIT_IDS[msg.arbitration_id]}")
    data = bytes(msg.data)
    if not 1 <= len(data) <= 8:
        raise RefusedRequest("a frame carries 1 to 8 bytes")
    pci = data[0]
    if pci >> 4 == 0:  # ISO-TP single frame: low nibble = request length, the rest is padding
        length = pci & 0x0F
        if 1 <= length <= len(data) - 1:
            allowed = check_request(data[1 : 1 + length])
            if msg.arbitration_id == FUNCTIONAL_OBD_ID and allowed.protocol != "OBD-II":
                raise RefusedRequest(f"the functional ID 0x7DF carries standard OBD-II requests only, not {allowed.name}")
            return allowed
        raise RefusedRequest(f"malformed ISO-TP single frame: {data.hex(' ').upper()}")
    if pci == FLOW_CONTROL_CONTINUE:
        return Allowed("ISO-TP", "flow control, continue to send")
    raise RefusedRequest(
        f"ISO-TP frame type {pci >> 4:#x} is not sent by the bench tools (requests are single frames): "
        f"{data.hex(' ').upper()}"
    )


class GatedBus:
    """A python-can bus whose only transmit path is the allowlist.

    The bench tools never call `send` on a python-can bus directly: every bus they open is wrapped
    in this class. A bus opened listen-only refuses every send, allowlisted or not.
    """

    def __init__(self, bus: can.BusABC, *, transmit: bool, name: str = ""):
        self._bus = bus
        self._transmit = transmit
        self.name = name or str(bus.channel_info)

    @property
    def can_transmit(self) -> bool:
        return self._transmit

    def send(self, msg: can.Message) -> Allowed:
        if not self._transmit:
            raise RefusedRequest(f"{self.name} was opened listen-only: nothing may be sent on it")
        allowed = check_frame(msg)  # raises before anything touches the bus
        self._bus.send(msg)
        return allowed

    def recv(self, timeout: float | None = None) -> can.Message | None:
        return self._bus.recv(timeout)

    def shutdown(self) -> None:
        self._bus.shutdown()

    def __enter__(self) -> GatedBus:
        return self

    def __exit__(self, *exc: object) -> None:
        self.shutdown()
