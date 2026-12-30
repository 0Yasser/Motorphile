"""dtcs.py: fault-code decoding, which read each unit is asked and when to stop, and the output."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import FakeEcu

import allowlist
import dtcs
from allowlist import GatedBus

# Synthetic responses. 59 02 <mask> then DTC high, middle, failure type, status per code.
UDS_TWO_CODES = bytes.fromhex("59 02 FF  03 01 00 2F  C1 00 87 08")
KWP_ONE_CODE = bytes.fromhex("58 01  41 23 E0")
KWP_NO_CODES = b"\x58\x00"
UDS_READ, KWP_READ, KWP_READ_FFFF = b"\x19\x02\xff", b"\x18\x02\xff\x00", b"\x18\x02\xff\xff"


@pytest.mark.parametrize(
    "high,low,code",
    [
        (0x01, 0x00, "P0100"),
        (0x03, 0x01, "P0301"),
        (0x41, 0x23, "C0123"),
        (0x9A, 0xBC, "B1ABC"),
        (0xC1, 0x00, "U0100"),
        (0xFF, 0xFF, "U3FFF"),
        (0x00, 0x00, "P0000"),
    ],
)
def test_j2012(high: int, low: int, code: str) -> None:
    assert dtcs.j2012(high, low) == code


def test_status_bits() -> None:
    assert dtcs.status_flags(0x2F) == ["TF", "TFTOC", "PDTC", "CDTC", "TFSLC"]
    assert dtcs.status_flags(0x80) == ["WIR"]
    assert dtcs.status_flags(0x00) == []


def test_decode_uds() -> None:
    mask, codes = dtcs.decode_uds(UDS_TWO_CODES)
    assert mask == 0xFF
    assert [c.as_dict() for c in codes] == [
        {
            "code": "P0301",
            "failure_type": "0x00",
            "status": "0x2F",
            "status_bits": ["TF", "TFTOC", "PDTC", "CDTC", "TFSLC"],
        },
        {"code": "U0100", "failure_type": "0x87", "status": "0x08", "status_bits": ["CDTC"]},
    ]
    assert dtcs.decode_uds(b"\x59\x02\xff") == (0xFF, [])
    with pytest.raises(ValueError):
        dtcs.decode_uds(b"\x59\x02\xff\x01\x00")


def test_decode_kwp() -> None:
    [code] = dtcs.decode_kwp(KWP_ONE_CODE)
    assert (code.code, code.status, code.failure_type) == ("C0123", 0xE0, None)
    assert dtcs.decode_kwp(b"\x58\x00") == []
    with pytest.raises(ValueError):
        dtcs.decode_kwp(b"\x58\x02\x41\x23\xe0")


def read(tester: GatedBus, request_id: int, requests: tuple[bytes, ...] = (UDS_READ, KWP_READ)) -> dtcs.UnitResult:
    return dtcs.read_unit(tester, request_id, request_id + 8, requests=list(requests), timeout=0.05, gap=0.0)


@pytest.fixture
def ffff_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    """The allowlist with KWP2000's other spelling of "all codes" on it, whether or not it has it already."""
    monkeypatch.setitem(allowlist.KWP_DTC_GROUPS, 0xFFFF, "all")


def fake_units() -> dict:
    def kwp_only(req: bytes) -> bytes:
        return KWP_ONE_CODE if req[0] == 0x18 else b"\x7f" + req[:1] + b"\x11"

    return {
        0x7E0: lambda req: UDS_TWO_CODES if req[0] == 0x19 else None,  # UDS, multi-frame
        0x720: kwp_only,  # refuses UDS with "service not supported", answers KWP2000
        0x760: lambda req: b"\x7f\x19\x22" if req[0] == 0x19 else KWP_ONE_CODE,  # conditionsNotCorrect: no fallback
        0x730: lambda req: b"\x59\x02\xff" if req[0] == 0x19 else None,  # no fault codes
        0x740: lambda req: KWP_ONE_CODE if req[0] == 0x18 else None,  # silent to UDS, answers KWP2000
    }


def test_read_unit_paths(channel: str, tester: GatedBus) -> None:
    with FakeEcu(channel, fake_units()) as ecu:
        uds = read(tester, 0x7E0)
        kwp = read(tester, 0x720)
        refused = read(tester, 0x760)
        clean = read(tester, 0x730)
        silent_uds = read(tester, 0x740)
        absent = read(tester, 0x750)

    assert uds.service == "19 02 FF" and [c.code for c in uds.codes] == ["P0301", "U0100"]
    assert kwp.service == "18 02 FF 00" and [c.code for c in kwp.codes] == ["C0123"]
    assert kwp.attempts[0]["nrc"] == "0x11 serviceNotSupported"
    assert refused.service is None and len(refused.attempts) == 1
    assert refused.attempts[0]["nrc"] == "0x22 conditionsNotCorrect"
    assert clean.service == "19 02 FF" and clean.codes == []
    assert silent_uds.service == "18 02 FF 00"
    assert absent.service is None and [a["result"] for a in absent.attempts] == ["none", "none"]
    assert not any(req[0] == 0x18 for _, i, req in ecu.requests if i in (0x7E0, 0x760, 0x730))

    assert "2 fault code(s)" in dtcs.describe(uds)[0]
    assert "0 fault code(s)" in dtcs.describe(clean)[0]
    assert "no fault codes read: 19 02 FF: 0x22 conditionsNotCorrect" in dtcs.describe(refused)[0]
    assert "no answer" in dtcs.describe(absent)[0]
    assert "fault code" not in dtcs.describe(absent)[0]


def test_requests_in_order(ffff_allowed: None) -> None:
    assert dtcs.fault_code_requests("kwp") == [KWP_READ, KWP_READ_FFFF, UDS_READ]
    assert dtcs.fault_code_requests("uds", 0x0D) == [b"\x19\x02\x0d", KWP_READ, KWP_READ_FFFF]


def test_requests_leave_out_a_spelling_the_allowlist_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(allowlist.KWP_DTC_GROUPS, 0xFFFF, raising=False)
    assert dtcs.fault_code_requests("kwp") == [KWP_READ, UDS_READ]


@pytest.mark.parametrize("nrc", [0x10, 0x11, 0x12, 0x13, 0x31, 0x7E, 0x7F, 0x80])
@pytest.mark.parametrize("order", [(UDS_READ, KWP_READ), (KWP_READ, UDS_READ)], ids=["uds first", "kwp first"])
def test_a_refusal_of_the_request_moves_on_to_the_other_read(
    channel: str, tester: GatedBus, nrc: int, order: tuple[bytes, bytes]
) -> None:
    answer = {0x18: KWP_ONE_CODE, 0x19: UDS_TWO_CODES}
    refused, accepted = order[0][0], order[1][0]
    unit = {0x7D1: lambda req: answer[req[0]] if req[0] == accepted else bytes([0x7F, req[0], nrc])}
    with FakeEcu(channel, unit) as ecu:
        result = read(tester, 0x7D1, order)
    assert [req[0] for _, _, req in ecu.requests] == [refused, accepted]
    assert result.service == order[1].hex(" ").upper() and result.codes


@pytest.mark.parametrize("nrc", [0x21, 0x22, 0x23, 0x25, 0x33, 0x83, 0x88, 0x93, 0xAA])
def test_any_other_refusal_leaves_the_unit_alone(channel: str, tester: GatedBus, nrc: int) -> None:
    with FakeEcu(channel, {0x7D1: lambda req: bytes([0x7F, req[0], nrc])}) as ecu:
        result = read(tester, 0x7D1, (KWP_READ, UDS_READ))
    assert [req for _, _, req in ecu.requests] == [KWP_READ]
    assert result.service is None
    assert "no fault codes read" in dtcs.describe(result)[0]


def test_an_empty_answer_is_checked_with_the_other_spelling(
    channel: str, tester: GatedBus, ffff_allowed: None
) -> None:
    def strict(req: bytes) -> bytes:  # reads FF 00 as one specific code it doesn't have (SSF 14230-3)
        return KWP_ONE_CODE if req == KWP_READ_FFFF else KWP_NO_CODES

    units = {
        0x7D1: strict,
        0x7D4: lambda req: KWP_NO_CODES,  # no codes, whichever way it is asked
        0x7D6: lambda req: KWP_NO_CODES if req == KWP_READ else b"\x7f\x18\x12",  # only knows FF 00
    }
    with FakeEcu(channel, units) as ecu:
        found, clean, only_ff00 = (
            read(tester, i, (KWP_READ, KWP_READ_FFFF, UDS_READ)) for i in (0x7D1, 0x7D4, 0x7D6)
        )
    assert found.service == "18 02 FF FF" and [c.code for c in found.codes] == ["C0123"]
    assert clean.service and clean.codes == [] and clean.note is None
    assert only_ff00.service == "18 02 FF 00" and only_ff00.codes == [] and only_ff00.note is None
    assert not any(req[0] == 0x19 for _, _, req in ecu.requests)  # they speak KWP2000: UDS isn't asked


def test_an_empty_answer_to_one_spelling_is_not_called_proof(
    channel: str, tester: GatedBus, ffff_allowed: None
) -> None:
    with FakeEcu(channel, {0x7D1: lambda req: KWP_NO_CODES if req == KWP_READ else None}):
        not_asked = read(tester, 0x7D1, (KWP_READ, UDS_READ))
        silent = read(tester, 0x7D1, (KWP_READ, KWP_READ_FFFF, UDS_READ))
    for result, why in ((not_asked, "isn't on the allowlist"), (silent, "got no answer")):
        text = "\n".join(dtcs.describe(result))
        assert result.codes == [] and why in text and "doesn't prove there are no faults" in text


def test_a_silent_unit_is_asked_each_service_once(channel: str, tester: GatedBus, ffff_allowed: None) -> None:
    with FakeEcu(channel, {}) as ecu:
        result = read(tester, 0x7D1, (KWP_READ, KWP_READ_FFFF, UDS_READ))
    assert [req for _, _, req in ecu.requests] == [KWP_READ, UDS_READ]
    assert "no answer" in dtcs.describe(result)[0]


def test_an_answer_that_cannot_be_decoded_is_not_reported_as_no_codes(channel: str, tester: GatedBus) -> None:
    with FakeEcu(channel, {0x7D1: lambda req: b"\x58\x02\x41\x23"}):  # says 2 codes, carries less than one
        result = read(tester, 0x7D1, (KWP_READ, UDS_READ))
    text = "\n".join(dtcs.describe(result))
    assert "answered, but not understood" in text and "layout wasn't as expected" in text
    assert "0 fault code(s)" not in text


def test_main_from_sweep_file(channel: str, tmp_path: Path) -> None:
    sweep_file = tmp_path / "sweep.json"
    sweep_file.write_text(
        json.dumps(
            {
                "results": [
                    {"request_id": "0x7e0", "response_id": "0x7e8", "result": "positive"},
                    {"request_id": "0x720", "response_id": "0x728", "result": "negative"},
                    {"request_id": "0x7d4", "response_id": "0x7dc", "result": "none"},
                ]
            }
        )
    )
    out = tmp_path / "out"
    with FakeEcu(channel, fake_units()) as ecu:
        code = dtcs.main(
            [
                "--interface",
                "virtual",
                "--channel",
                channel,
                "--bitrate",
                "500000",
                "--bitrate-confirmed",
                "500000",
                "--from-sweep",
                str(sweep_file),
                "--pre-listen",
                "0.1",
                "--timeout",
                "0.05",
                "--gap",
                "0",
                "--label",
                "hs",
                "--out-dir",
                str(out),
            ]
        )
    assert code == 0
    assert {i for _, i, _ in ecu.requests} == {0x7E0, 0x720}
    [detail_file] = out.glob("*-hs-dtcs.json")
    detail = json.loads(detail_file.read_text())
    assert [u["request_id"] for u in detail["units"]] == ["0x7e0", "0x720"]
    assert detail["units"][0]["codes"][1]["code"] == "U0100"
    assert detail["requests"][0].startswith("18 02") and detail["requests"][-1] == "19 02 FF"  # KWP2000 first


def test_main_refuses_without_confirmed_bitrate(channel: str, tmp_path: Path) -> None:
    with FakeEcu(channel, fake_units()) as ecu:
        code = dtcs.main(
            [
                "--interface",
                "virtual",
                "--channel",
                channel,
                "--bitrate",
                "500000",
                "--ids",
                "0x7E0",
                "--out-dir",
                str(tmp_path),
            ]
        )
    assert code == 3
    assert ecu.requests == []
