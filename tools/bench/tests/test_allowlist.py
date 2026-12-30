"""The read-only allowlist: what passes, and that everything else (CLAUDE.md rule 3 above all) is refused."""

from __future__ import annotations

import can
import pytest
from conftest import drain

import allowlist
from allowlist import GatedBus, RefusedRequest, check_frame, check_request

ALLOWED_SERVICES = {0x01, 0x03, 0x07, 0x09, 0x0A, 0x10, 0x18, 0x19, 0x1A, 0x21, 0x22, 0x3E}

# CLAUDE.md rule 3: writes, clears, resets, actuation, security, programming. UDS and KWP2000 forms.
RULE_3_REQUESTS = [
    ("OBD-II 04 clear fault codes", "04"),
    ("OBD-II 08 control of on-board system", "08 01 00"),
    ("UDS 10 02 programming session", "10 02"),
    ("UDS 10 82 programming session, no response", "10 82"),
    ("UDS 10 81 default session with suppress bit", "10 81"),
    ("KWP2000 10 85 programming session", "10 85"),
    ("KWP2000 10 81 default session", "10 81"),
    ("UDS/KWP2000 11 ECUReset hard", "11 01"),
    ("UDS/KWP2000 11 ECUReset soft", "11 03"),
    ("UDS 14 ClearDiagnosticInformation all", "14 FF FF FF"),
    ("KWP2000 14 ClearDiagnosticInformation all groups", "14 FF 00"),
    ("UDS/KWP2000 27 SecurityAccess request seed", "27 01"),
    ("UDS/KWP2000 27 SecurityAccess send key", "27 02 12 34"),
    ("UDS 28 CommunicationControl disable", "28 03 01"),
    ("KWP2000 28 DisableNormalMessageTransmission", "28"),
    ("KWP2000 29 EnableNormalMessageTransmission", "29"),
    ("UDS 2E WriteDataByIdentifier", "2E F1 90 00"),
    ("KWP2000 2E WriteDataByCommonIdentifier", "2E 01 00"),
    ("UDS 2F InputOutputControlByIdentifier", "2F 01 00 03 01"),
    ("KWP2000 2F InputOutputControlByCommonIdentifier", "2F 01 00 07"),
    ("KWP2000 30 InputOutputControlByLocalIdentifier", "30 01 07"),
    ("UDS 31 RoutineControl start", "31 01 FF 00"),
    ("KWP2000 31 StartRoutineByLocalIdentifier", "31 01"),
    ("KWP2000 32 StopRoutineByLocalIdentifier", "32 01"),
    ("KWP2000 33 RequestRoutineResultsByLocalIdentifier", "33 01"),
    ("UDS/KWP2000 34 RequestDownload", "34 00 44 00 00 00"),
    ("UDS/KWP2000 35 RequestUpload", "35 00 44 00 00 00"),
    ("UDS/KWP2000 36 TransferData", "36 01 00"),
    ("UDS/KWP2000 37 RequestTransferExit", "37"),
    ("KWP2000 38 StartRoutineByAddress", "38 00 00 00"),
    ("KWP2000 39 StopRoutineByAddress", "39 00 00 00"),
    ("KWP2000 3A RequestRoutineResultsByAddress", "3A 00 00 00"),
    ("KWP2000 3B WriteDataByLocalIdentifier", "3B 90 00"),
    ("UDS/KWP2000 3D WriteMemoryByAddress", "3D 14 00 00 00 01 FF"),
    ("UDS/KWP2000 85 ControlDTCSetting off", "85 02"),
    ("KWP2000 83 AccessTimingParameters", "83 03"),
    ("UDS 87 LinkControl (bit rate change)", "87 01 05"),
    ("UDS 2C DynamicallyDefineDataIdentifier", "2C 01 F2 00"),
    ("UDS 2A ReadDataByPeriodicIdentifier (periodic traffic)", "2A 01 01"),
    ("UDS 23 ReadMemoryByAddress (not on the list)", "23 14 00 00 00 01"),
    ("UDS 29 Authentication", "29 00"),
    ("UDS 84 SecuredDataTransmission", "84 00"),
    ("UDS 86 ResponseOnEvent", "86 05"),
    ("KWP2000 81 StartCommunication", "81"),
    ("KWP2000 82 StopCommunication", "82"),
]


@pytest.mark.parametrize("name,request_hex", RULE_3_REQUESTS, ids=[r[0] for r in RULE_3_REQUESTS])
def test_rule_3_requests_are_refused(name: str, request_hex: str) -> None:
    with pytest.raises(RefusedRequest):
        check_request(bytes.fromhex(request_hex))


ALLOWED_EXAMPLES = [
    "01 00",
    "01 0C 0D 05",
    "01 00 20 40 60 80 A0",
    "03",
    "07",
    "0A",
    "09 00",
    "09 04",
    "10 01",
    "19 01 FF",
    "19 02 FF",
    "19 02 08",
    "19 04 01 23 45 FF",
    "19 06 C1 00 87 FF",
    "19 0A",
    "22 F1 00",
    "22 F1 86",
    "3E 00",
    "3E 80",
    "3E",
    "18 02 FF 00",
    "18 02 FF FF",
    "18 03 00 00",
    "1A 87",
    "1A 80",
    "21 01",
    "21 FE",
]


@pytest.mark.parametrize("request_hex", ALLOWED_EXAMPLES)
def test_reads_are_allowed(request_hex: str) -> None:
    allowed = check_request(bytes.fromhex(request_hex))
    assert not allowed.mask_response


@pytest.mark.parametrize("request_hex", ["09 02", "22 F1 90", "1A 90"])
def test_vin_requests_are_allowed_but_masked(request_hex: str) -> None:
    assert check_request(bytes.fromhex(request_hex)).mask_response


PARAMETER_PATTERNS = [
    b"",
    b"\x00",
    b"\x01",
    b"\x02",
    b"\x03",
    b"\x80",
    b"\x85",
    b"\xff",
    b"\x01\x00",
    b"\xf1\x90",
    b"\xff\x00\x00",
    b"\x02\xff\x00",
    b"\x01\x02\x03\x04\x05",
    b"\x00\x01\x02\x03\x04\x05",
]


def test_only_allowlisted_services_ever_pass() -> None:
    for sid in range(256):
        for params in PARAMETER_PATTERNS:
            try:
                check_request(bytes([sid]) + params)
            except RefusedRequest:
                continue
            assert sid in ALLOWED_SERVICES, f"{sid:02X} {params.hex()} passed"


def test_every_other_service_is_refused_whatever_its_parameters() -> None:
    for sid in set(range(256)) - ALLOWED_SERVICES:
        for params in PARAMETER_PATTERNS:
            with pytest.raises(RefusedRequest):
                check_request(bytes([sid]) + params)


def test_session_control_only_default() -> None:
    passed = set()
    for sub in range(256):
        try:
            check_request(bytes([0x10, sub]))
            passed.add(sub)
        except RefusedRequest:
            pass
    assert passed == {0x01}
    with pytest.raises(RefusedRequest):
        check_request(b"\x10\x01\x00")


def test_read_dtc_information_only_listed_subfunctions_with_exact_length() -> None:
    lengths = {0x01: 3, 0x02: 3, 0x04: 6, 0x06: 6, 0x0A: 2}
    for sub in range(256):
        for total in range(2, 8):
            request = bytes([0x19, sub]) + bytes(total - 2)
            should_pass = lengths.get(sub) == total
            if should_pass:
                check_request(request)
            else:
                with pytest.raises(RefusedRequest):
                    check_request(request)


def test_read_data_by_identifier_only_listed_dids() -> None:
    passed = {}
    for did in range(0x10000):
        try:
            passed[did] = check_request(bytes([0x22, did >> 8, did & 0xFF])).mask_response
        except RefusedRequest:
            pass
    assert set(passed) == set(allowlist.UDS_DIDS)
    assert {did for did, masked in passed.items() if masked} == {0xF190}
    with pytest.raises(RefusedRequest):
        check_request(bytes.fromhex("22 F1 00 F1 90"))  # one DID per request
    with pytest.raises(RefusedRequest):
        check_request(bytes.fromhex("22 F1"))


def test_tester_present_forms() -> None:
    for sub in range(256):
        request = bytes([0x3E, sub])
        if sub in (0x00, 0x80, 0x01, 0x02):
            check_request(request)
        else:
            with pytest.raises(RefusedRequest):
                check_request(request)


def test_kwp_read_ecu_identification_options() -> None:
    for option in range(256):
        request = bytes([0x1A, option])
        if 0x80 <= option <= 0x9F:
            assert check_request(request).mask_response == (option == 0x90)
        else:
            with pytest.raises(RefusedRequest):
                check_request(request)


def test_kwp_local_identifier_and_dtc_by_status_shapes() -> None:
    for bad in (
        "21",
        "21 00",
        "21 FF",
        "21 01 01",
        "18",
        "18 02",
        "18 02 FF",
        "18 01 FF 00",
        "18 02 12 34",
        "18 02 FF FE",
        "18 02 FF 00 00",
        "18 02 FF FF 00",
        "18 FF FF FF",
    ):
        with pytest.raises(RefusedRequest):
            check_request(bytes.fromhex(bad))


def test_obd_shapes() -> None:
    for bad in ("01", "01 00 20 40 60 80 A0 C0", "03 00", "07 01", "0A 00", "09", "09 02 04"):
        with pytest.raises(RefusedRequest):
            check_request(bytes.fromhex(bad))


def test_empty_request_refused() -> None:
    with pytest.raises(RefusedRequest):
        check_request(b"")


def frame(arbitration_id: int, data_hex: str, **flags: bool) -> can.Message:
    flags.setdefault("is_extended_id", False)
    return can.Message(arbitration_id=arbitration_id, data=bytes.fromhex(data_hex), **flags)


def test_frames_single_frame_and_flow_control_only() -> None:
    assert check_frame(frame(0x7E0, "03 22 F1 00 CC CC CC CC")).protocol == "UDS"
    assert check_frame(frame(0x7DF, "02 01 00 55 55 55 55 55")).protocol == "OBD-II"
    assert check_frame(frame(0x7E0, "30 00 05 CC CC CC CC CC")).protocol == "ISO-TP"
    for refused in (
        "31 00 00 CC CC CC CC CC",  # flow control "wait"
        "32 00 00 CC CC CC CC CC",  # flow control "overflow"
        "10 0A 2E F1 90 00 00 00",  # first frame of a multi-frame request
        "21 00 00 00 00 00 00 00",  # consecutive frame
        "04 14 FF FF FF CC CC CC",  # single frame, clear DTCs
        "02 11 01 CC CC CC CC CC",  # single frame, ECU reset
        "02 10 02 CC CC CC CC CC",  # single frame, programming session
        "02 27 01 CC CC CC CC CC",  # single frame, security access
        "00 22 F1 00 CC CC CC CC",  # length 0
        "08 22 F1 00 CC CC CC CC",  # length past the frame
        "03 22 F1",  # length past the data
        "",
    ):
        with pytest.raises(RefusedRequest):
            check_frame(frame(0x7E0, refused))


def test_frames_only_classic_11_bit_diagnostic_ids() -> None:
    good = "03 22 F1 00 CC CC CC CC"
    for arbitration_id in (0x000, 0x100, 0x6FF, 0x800):
        with pytest.raises(RefusedRequest):
            check_frame(frame(arbitration_id, good))
    for flags in ({"is_extended_id": True}, {"is_remote_frame": True}, {"is_error_frame": True}, {"is_fd": True}):
        with pytest.raises(RefusedRequest):
            check_frame(frame(0x7E0, good, **flags))
    with pytest.raises(RefusedRequest):  # python-can's default is a 29-bit ID: must be refused
        check_frame(can.Message(arbitration_id=0x7E0, data=bytes.fromhex(good)))


def test_gated_bus_refuses_before_anything_reaches_the_bus(tester: GatedBus, sniffer: can.BusABC) -> None:
    with pytest.raises(RefusedRequest):
        tester.send(frame(0x7E0, "04 14 FF FF FF CC CC CC"))
    assert drain(sniffer) == []
    tester.send(frame(0x7E0, "03 22 F1 00 CC CC CC CC"))
    assert [bytes(m.data) for m in drain(sniffer)] == [bytes.fromhex("03 22 F1 00 CC CC CC CC")]


def test_listen_only_bus_refuses_even_allowlisted_frames(channel: str, sniffer: can.BusABC) -> None:
    bus = GatedBus(can.Bus(interface="virtual", channel=channel), transmit=False)
    with pytest.raises(RefusedRequest):
        bus.send(frame(0x7DF, "02 01 00 CC CC CC CC CC"))
    bus.shutdown()
    assert drain(sniffer) == []


def test_functional_id_carries_only_obd_ii_requests() -> None:
    assert check_frame(frame(0x7DF, "02 01 00 CC CC CC CC CC")).protocol == "OBD-II"
    assert check_frame(frame(0x7DF, "01 03 CC CC CC CC CC CC")).protocol == "OBD-II"
    for refused in ("02 3E 80 CC CC CC CC CC", "02 3E 00 CC CC CC CC CC", "03 22 F1 90 CC CC CC CC",
                    "03 19 02 FF CC CC CC CC", "02 10 01 CC CC CC CC CC", "02 1A 87 CC CC CC CC CC"):
        with pytest.raises(RefusedRequest):
            check_frame(frame(0x7DF, refused))
    assert check_frame(frame(0x7E0, "02 3E 80 CC CC CC CC CC")).protocol == "UDS/KWP2000"


def test_never_transmit_ids_are_refused_whatever_the_request() -> None:
    from allowlist import NEVER_TRANSMIT_IDS
    assert 0x7C0 in NEVER_TRANSMIT_IDS
    for arbitration_id in NEVER_TRANSMIT_IDS:
        for data in ("03 22 F1 00 CC CC CC CC", "02 01 00 CC CC CC CC CC", "30 00 0A CC CC CC CC CC"):
            with pytest.raises(RefusedRequest):
                check_frame(frame(arbitration_id, data))
