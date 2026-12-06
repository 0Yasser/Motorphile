"""dtcs.py: fault-code decoding, the UDS -> KWP2000 fallback, and the output."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import FakeEcu

import dtcs
from allowlist import GatedBus

# Synthetic responses. 59 02 <mask> then DTC high, middle, failure type, status per code.
UDS_TWO_CODES = bytes.fromhex("59 02 FF  03 01 00 2F  C1 00 87 08")
KWP_ONE_CODE = bytes.fromhex("58 01  41 23 E0")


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


def read(tester: GatedBus, request_id: int) -> dtcs.UnitResult:
    return dtcs.read_unit(
        tester,
        request_id,
        request_id + 8,
        uds_request=b"\x19\x02\xff",
        kwp_request=b"\x18\x02\xff\x00",
        timeout=0.05,
        gap=0.0,
    )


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
