"""sweep.py and the ISO-TP client against fake control units on python-can's virtual bus."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import can
import pytest
from conftest import FAKE_VIN, FakeEcu, drain, error_frame

import isotp
import state
import sweep
from allowlist import GatedBus, RefusedRequest

SOFTWARE_ID = b"\x62\xf1\x00" + b"SYNTHETIC-SW-ID 1.00.00 TEST"  # long: a multi-frame response


def units() -> dict:
    return {
        0x7E0: lambda req: SOFTWARE_ID,  # positive, multi-frame
        0x7D1: lambda req: b"\x7f\x22\x31",  # negative: requestOutOfRange
        0x7D4: lambda req: None,  # present but silent
        0x7C6: lambda req: [b"\x7f\x22\x78", 0.05, b"\x62\xf1\x00\x01"],  # response pending first
    }


def sweep_ids(start: int, end: int) -> list[int]:
    return sweep.plan(start, end, [], 8)[0]


def test_isotp_multi_frame_response_sends_flow_control(channel: str, tester: GatedBus) -> None:
    with FakeEcu(channel, units()) as ecu:
        response = isotp.request(tester, 0x7E0, 0x7E8, b"\x22\xf1\x00", timeout=0.2)
    assert response.kind == "positive"
    assert response.payload == SOFTWARE_ID
    assert ecu.flow_controls and ecu.flow_controls[0][1][0] == 0x30


def test_isotp_refuses_before_sending(tester: GatedBus, sniffer: can.BusABC) -> None:
    with pytest.raises(RefusedRequest):
        isotp.request(tester, 0x7E0, 0x7E8, b"\x31\x01\xff\x00", timeout=0.1)
    assert drain(sniffer) == []


def test_sweep_records_answers_nrcs_pending_and_timeouts(channel: str, tester: GatedBus) -> None:
    with FakeEcu(channel, units()):
        result = sweep.run_sweep(tester, sweep_ids(0x7C0, 0x7E7), b"\x22\xf1\x00", offset=8, timeout=0.05, gap=0.01)
    by_id = {r["request_id"]: r for r in result["results"]}
    assert by_id["0x7e0"]["result"] == "positive"
    assert by_id["0x7e0"]["response_length"] == len(SOFTWARE_ID)
    assert by_id["0x7d1"]["result"] == "negative"
    assert by_id["0x7d1"]["nrc"] == "0x31 requestOutOfRange"
    assert by_id["0x7d4"]["result"] == "none"
    assert by_id["0x7c6"]["result"] == "positive"
    assert by_id["0x7c6"]["response_pending"] == 1
    answered = {r["request_id"] for r in result["results"] if r["result"] != "none"}
    assert answered == {"0x7e0", "0x7d1", "0x7c6"}
    assert "0x7df" not in by_id
    assert result["aborted"] is None
    assert "payload" not in json.dumps(result)  # no payloads without --keep-payloads


def test_sweep_paces_requests(channel: str, tester: GatedBus) -> None:
    gap = 0.03
    with FakeEcu(channel, {0x700 + i: (lambda req: b"\x62\xf1\x00\x01") for i in range(0, 8, 2)}) as ecu:
        sweep.run_sweep(tester, list(range(0x700, 0x708)), b"\x22\xf1\x00", offset=8, timeout=0.05, gap=gap)
    times = [t for t, _, _ in ecu.requests]
    assert [i for _, i, _ in ecu.requests] == list(range(0x700, 0x708))  # one request per ID, never more
    assert min(b - a for a, b in zip(times, times[1:])) >= gap - 0.003


def test_sweep_skips_busy_ids_and_answered_response_ids(channel: str, tester: GatedBus) -> None:
    with FakeEcu(channel, units()) as ecu:
        result = sweep.run_sweep(
            tester,
            [0x7D1, 0x7D4, 0x7E0, 0x7E8],
            b"\x22\xf1\x00",
            offset=8,
            timeout=0.05,
            gap=0.0,
            busy_ids={0x7D1, 0x7DC},
        )
    skipped = {s["id"]: s["reason"] for s in result["skipped"]}
    assert skipped["0x7d1"] == "ID already carries traffic"
    assert skipped["0x7d4"].startswith("response ID 0x7dc")
    assert skipped["0x7e8"] == "response ID of 0x7e0"
    assert [hex(i) for _, i, _ in ecu.requests] == ["0x7e0"]


def test_sweep_stops_at_the_first_error_frame(channel: str, tester: GatedBus) -> None:
    injector = can.Bus(interface="virtual", channel=channel)
    timer = threading.Timer(0.15, lambda: injector.send(error_frame()))
    timer.start()
    try:
        result = sweep.run_sweep(tester, list(range(0x700, 0x7DF)), b"\x22\xf1\x00", offset=8, timeout=0.02, gap=0.0)
    finally:
        timer.join()
        injector.shutdown()
    assert result["aborted"] and "error frame" in result["aborted"]
    assert len(result["results"]) < 0x7DF - 0x700


def test_keep_payloads_masks_the_vin(channel: str, tester: GatedBus) -> None:
    vin_units = {0x7E0: lambda req: b"\x62" + req[1:] + FAKE_VIN}  # answers with the VIN whatever is asked
    with FakeEcu(channel, vin_units):
        for request in (b"\x22\xf1\x90", b"\x22\xf1\x00"):
            result = sweep.run_sweep(tester, [0x7E0], request, offset=8, timeout=0.1, gap=0.0, keep_payloads=True)
            text = json.dumps(result)
            assert result["results"][0]["payload"].startswith("62 F1 ")
            assert FAKE_VIN.decode() not in text and FAKE_VIN.hex().upper() not in text.replace(" ", "")


def run_main(args: list[str], channel: str, out_dir: Path) -> int:
    return sweep.main(
        [
            "--interface",
            "virtual",
            "--channel",
            channel,
            "--bitrate",
            "500000",
            "--out-dir",
            str(out_dir),
            "--pre-listen",
            "0.1",
            "--timeout",
            "0.02",
            "--gap",
            "0",
            "--start",
            "0x7D0",
            "--end",
            "0x7E7",
        ]
        + args
    )


def test_main_refuses_without_a_confirmed_bitrate(channel: str, sniffer: can.BusABC, tmp_path: Path) -> None:
    assert run_main([], channel, tmp_path) == 3
    assert run_main(["--bitrate-confirmed", "250000"], channel, tmp_path) == 3
    assert run_main(["--request", "31 01 FF 00", "--bitrate-confirmed", "500000"], channel, tmp_path) == 3
    assert drain(sniffer) == []
    assert list(tmp_path.iterdir()) == []


def test_main_dry_run_sends_nothing(channel: str, sniffer: can.BusABC, tmp_path: Path) -> None:
    assert run_main(["--dry-run"], channel, tmp_path) == 0
    assert drain(sniffer) == []


def test_main_aborts_on_error_frame_before_sending(channel: str, sniffer: can.BusABC, tmp_path: Path) -> None:
    injector = can.Bus(interface="virtual", channel=channel)
    stop = threading.Event()

    def inject() -> None:
        while not stop.wait(0.02):
            injector.send(error_frame())

    thread = threading.Thread(target=inject)
    thread.start()
    try:
        assert run_main(["--bitrate-confirmed", "500000", "--pre-listen", "0.5"], channel, tmp_path) == 4
    finally:
        stop.set()
        thread.join()
        injector.shutdown()
    assert [m for m in drain(sniffer) if not m.is_error_frame] == []


def test_main_runs_with_listen_confirmation_and_writes_detail(channel: str, tmp_path: Path) -> None:
    state.record_bitrate(f"virtual:{channel}", 500000, "hs", frames=100, error_frames=0)
    with FakeEcu(channel, units()):
        assert run_main(["--label", "hs"], channel, tmp_path) == 0
    [detail_file] = tmp_path.glob("*-hs-sweep.json")
    detail = json.loads(detail_file.read_text())
    assert {r["request_id"] for r in detail["results"] if r["result"] != "none"} == {"0x7d1", "0x7e0"}
    assert any(s["id"] == "0x7df" for s in detail["skipped"])


def test_stale_confirmation_is_refused(channel: str, tmp_path: Path, sniffer: can.BusABC) -> None:
    state.record_bitrate(f"virtual:{channel}", 500000, "hs", frames=100, error_frames=0)
    data = json.loads(state.STATE_FILE.read_text())
    for record in data["bitrate"].values():
        record["epoch"] = time.time() - 3 * 3600
    state.STATE_FILE.write_text(json.dumps(data))
    assert run_main([], channel, tmp_path) == 3
    assert drain(sniffer) == []


def test_plan_never_includes_ids_with_normal_traffic() -> None:
    ids, skipped = sweep.plan(0x700, 0x7EF, [], 8)
    assert 0x7C0 not in ids
    assert {"id": "0x7c0", "reason": "normal traffic, never transmitted on"} in skipped
