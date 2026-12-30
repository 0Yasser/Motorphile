"""obd2.py: the standard OBD-II read on 0x7DF, and the engine log that only runs on a parked car."""

from __future__ import annotations

import csv
import json
import threading
import time
from pathlib import Path

import can
import pytest
from conftest import FakeEcu, drain, error_frame

import isotp
import obd2
from allowlist import GatedBus, RefusedRequest

# Synthetic answers: an engine unit with two ranges of live data, and a gearbox with one.
ENGINE = {
    b"\x01\x00": bytes.fromhex("41 00 BE 3E A8 13"),  # ends in 1: there is a next range
    b"\x01\x20": bytes.fromhex("41 20 80 00 00 00"),
    b"\x01\x01": bytes.fromhex("41 01 83 07 65 04"),  # lamp on, 3 codes
    b"\x03": bytes.fromhex("43 04 01 33 03 01 C1 00 41 23"),  # 4 codes: a long answer
    b"\x07": bytes.fromhex("47 00"),
}
GEARBOX = {
    b"\x01\x00": bytes.fromhex("41 00 80 00 00 00"),
    b"\x01\x01": bytes.fromhex("41 01 00 00 00 00"),
    b"\x03": bytes.fromhex("43 00"),
}
CAR = {0x7E0: ENGINE.get, 0x7E1: GEARBOX.get}


def test_decode_supported() -> None:
    assert obd2.decode_supported(bytes.fromhex("41 00 80 00 00 01")) == [0x01, 0x20]
    assert obd2.decode_supported(bytes.fromhex("41 20 40 00 00 00")) == [0x22]
    assert 0x0C in obd2.decode_supported(ENGINE[b"\x01\x00"])
    for bad in ("41 00", "41 01 80 00 00 00", "7F 01 12"):
        with pytest.raises(ValueError):
            obd2.decode_supported(bytes.fromhex(bad))


def test_decode_monitor_status() -> None:
    assert obd2.decode_monitor_status(ENGINE[b"\x01\x01"]) == (True, 3)
    assert obd2.decode_monitor_status(GEARBOX[b"\x01\x01"]) == (False, 0)
    with pytest.raises(ValueError):
        obd2.decode_monitor_status(b"\x41\x01")


def test_decode_codes() -> None:
    assert obd2.decode_codes(ENGINE[b"\x03"], 0x03) == ["P0133", "P0301", "U0100", "C0123"]
    assert obd2.decode_codes(b"\x47\x00", 0x07) == []
    assert obd2.decode_codes(bytes.fromhex("4A 01 01 33 00 00"), 0x0A) == ["P0133"]  # padding is ignored
    for payload, service in ((b"\x43", 0x03), (b"\x43\x02\x01\x33", 0x03), (b"\x47\x00", 0x03)):
        with pytest.raises(ValueError):
            obd2.decode_codes(payload, service)


# --- one request, several units ---------------------------------------------------------------


def test_functional_request_collects_long_answers_that_overlap(channel: str, tester: GatedBus) -> None:
    long_a, long_b = b"\x43" + bytes(range(12)), b"\x43" + bytes(range(50, 62))
    flow_controls: list[tuple[int, bytes]] = []

    def two_units_at_once() -> None:
        with can.Bus(interface="virtual", channel=channel) as bus:

            def send(arbitration_id: int, data: bytes) -> None:
                bus.send(can.Message(arbitration_id=arbitration_id, data=data.ljust(8, b"\xaa"), is_extended_id=False))

            assert (asked := bus.recv(2)) is not None and asked.arbitration_id == 0x7DF
            send(0x7E8, bytes([0x10, len(long_a)]) + long_a[:6])
            send(0x7EA, bytes([0x10, len(long_b)]) + long_b[:6])
            send(0x7E9, b"\x02\x43\x00")
            while len(flow_controls) < 2 and (msg := bus.recv(1)) is not None:
                flow_controls.append((msg.arbitration_id, bytes(msg.data[:3])))
            send(0x7EA, b"\x21" + long_b[6:])
            send(0x7E8, b"\x21" + long_a[6:])

    thread = threading.Thread(target=two_units_at_once)
    thread.start()
    time.sleep(0.05)
    try:
        answers = isotp.request_functional(tester, b"\x03", window=0.3)
    finally:
        thread.join()
    assert {i: (r.kind, r.payload) for i, r in answers.items()} == {
        0x7E8: ("positive", long_a),
        0x7E9: ("positive", b"\x43\x00"),
        0x7EA: ("positive", long_b),
    }
    assert sorted(flow_controls) == [(0x7E0, b"\x30\x00\x00"), (0x7E2, b"\x30\x00\x00")]  # never on 0x7DF


def test_functional_request_waits_for_a_unit_that_asks_for_time(channel: str, tester: GatedBus) -> None:
    units = {0x7E0: lambda req: [b"\x7f\x03\x78", 0.3, b"\x43\x00"], 0x7E1: lambda req: None}
    with FakeEcu(channel, {}, obd_units=units):
        answers = isotp.request_functional(tester, b"\x03", window=0.1)
    assert list(answers) == [0x7E8]
    assert (answers[0x7E8].kind, answers[0x7E8].pending) == ("positive", 1)


def test_functional_request_marks_an_answer_that_is_cut_off(channel: str, tester: GatedBus) -> None:
    def half_an_answer() -> None:
        with can.Bus(interface="virtual", channel=channel) as bus:
            assert bus.recv(2) is not None
            bus.send(can.Message(arbitration_id=0x7E8, data=b"\x10\x0a\x43\x04\x01\x33\x03\x01", is_extended_id=False))

    thread = threading.Thread(target=half_an_answer)
    thread.start()
    time.sleep(0.05)
    answers = isotp.request_functional(tester, b"\x03", window=0.1)
    thread.join()
    assert answers[0x7E8].kind == "none"


def test_functional_request_is_refused_before_sending(tester: GatedBus, sniffer: can.BusABC) -> None:
    for refused in (b"\x04", b"\x22\xf1\x00", b"\x3e\x80"):  # clear codes; and reads that aren't standard OBD-II
        with pytest.raises(RefusedRequest):
            isotp.request_functional(tester, refused, window=0.05)
    assert drain(sniffer) == []


# --- level 1 ----------------------------------------------------------------------------------


def test_level1_reads_every_unit_in_order(channel: str, tester: GatedBus) -> None:
    with FakeEcu(channel, {}, obd_units=CAR) as ecu:
        result = obd2.read_level1(tester, window=0.1, gap=0.0)
    engine, gearbox = result["units"]
    assert (engine.response_id, gearbox.response_id) == (0x7E8, 0x7E9)
    assert engine.supported[-1] == 0x21 and gearbox.supported == [0x01]
    assert (engine.lamp_on, engine.code_count) == (True, 3)
    assert engine.codes == {"stored": ["P0133", "P0301", "U0100", "C0123"], "pending": [], "permanent": None}
    assert gearbox.codes == {"stored": [], "pending": None, "permanent": None}
    assert result["aborted"] is None
    assert {i for _, i, _ in ecu.requests} == {0x7DF}
    assert [req.hex() for _, _, req in ecu.requests] == ["0100", "0120", "0101", "03", "07", "0a"]

    text = "\n".join(obd2.describe(gearbox))
    assert "stored codes: none" in text
    assert "pending codes: no answer" in text and "permanent codes: no answer" in text


def test_level1_sends_nothing_more_when_no_unit_answers(channel: str, tester: GatedBus) -> None:
    with FakeEcu(channel, {}) as ecu:
        result = obd2.read_level1(tester, window=0.05, gap=0.0)
    assert result["units"] == []
    assert [req for _, _, req in ecu.requests] == [b"\x01\x00"]


def test_level1_never_calls_a_refusal_or_a_bad_answer_no_codes(channel: str, tester: GatedBus) -> None:
    odd = {**ENGINE, b"\x03": b"\x43\x03\x01\x33", b"\x07": b"\x7f\x07\x22"}
    with FakeEcu(channel, {}, obd_units={0x7E0: odd.get}):
        [unit] = obd2.read_level1(tester, window=0.05, gap=0.0)["units"]
    assert unit.codes == {"stored": None, "pending": None, "permanent": None}
    text = "\n".join(obd2.describe(unit))
    assert "03: answered, but not understood" in text and "07: 0x22 conditionsNotCorrect" in text
    assert "none" not in text


def test_level1_stops_at_an_error_frame(channel: str, tester: GatedBus) -> None:
    def engine(req: bytes) -> bytes | None:
        if req == b"\x03":
            with can.Bus(interface="virtual", channel=channel) as injector:
                injector.send(error_frame())
            return None
        return ENGINE.get(req)

    with FakeEcu(channel, {}, obd_units={0x7E0: engine}) as ecu:
        result = obd2.read_level1(tester, window=0.1, gap=0.0)
    assert "error frame" in result["aborted"]
    assert ecu.requests[-1][2] == b"\x03"


# --- engine log -------------------------------------------------------------------------------


class FakeEngine:
    """Live data from a synthetic engine unit: 750 rpm at 90 °C, parked, unless told otherwise."""

    def __init__(self) -> None:
        self.rpm, self.coolant, self.speed = 750.0, 90, 0
        self.silent = False
        self.refuses: set[int] = set()

    def __call__(self, req: bytes) -> bytes | None:
        if self.silent or req[0] != 0x01:
            return None
        pid = req[1]
        if pid in self.refuses:
            return b"\x7f\x01\x12"
        data = {0x0C: int(self.rpm * 4).to_bytes(2, "big"), 0x05: bytes([self.coolant + 40]), 0x0D: bytes([self.speed])}
        return b"\x41" + req[1:2] + data[pid] if pid in data else None


@pytest.fixture
def engine() -> FakeEngine:
    return FakeEngine()


def log(tester: GatedBus, seconds: float = 0.4) -> tuple[dict, list[list]]:
    rows: list[list] = []
    return obd2.log_engine(tester, rows.append, seconds, timeout=0.05, gap=0.0), rows


def test_engine_log(channel: str, tester: GatedBus, engine: FakeEngine) -> None:
    with FakeEcu(channel, {0x7E0: engine}) as ecu:
        summary, rows = log(tester)
    assert summary["stopped"] is None and summary["samples"] == len(rows) > 3
    assert all(row[2:] == ["750", 90] for row in rows)
    seconds = [float(row[1]) for row in rows]
    assert seconds == sorted(seconds)
    requests = [req.hex() for _, _, req in ecu.requests]
    assert requests[0] == "010d"  # is the car parked? comes before anything else
    assert set(requests) == {"010d", "0105", "010c"}


def test_engine_log_does_not_start_on_a_moving_car(channel: str, tester: GatedBus, engine: FakeEngine) -> None:
    engine.speed = 12
    with FakeEcu(channel, {0x7E0: engine}) as ecu:
        summary, rows = log(tester)
    assert rows == [] and "moving (12 km/h)" in summary["stopped"]
    assert len(ecu.requests) == 1


def test_engine_log_stops_when_the_car_moves(
    channel: str, tester: GatedBus, engine: FakeEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(obd2, "PARKED_CHECK_S", 0.05)
    timer = threading.Timer(0.3, lambda: setattr(engine, "speed", 5))
    timer.start()
    with FakeEcu(channel, {0x7E0: engine}):
        summary, rows = log(tester, seconds=5)
    timer.join()
    assert rows and "moving" in summary["stopped"] and summary["seconds"] < 2


@pytest.mark.parametrize("problem", ["silent", "refused"])
def test_engine_log_needs_to_know_the_car_is_parked(
    channel: str, tester: GatedBus, engine: FakeEngine, monkeypatch: pytest.MonkeyPatch, problem: str
) -> None:
    monkeypatch.setattr(obd2, "SILENCE_LIMIT_S", 0.2)
    if problem == "silent":
        engine.silent = True
    else:
        engine.refuses = {0x0D}
    with FakeEcu(channel, {0x7E0: engine}) as ecu:
        summary, rows = log(tester, seconds=5)
    assert rows == [] and summary["stopped"] and summary["seconds"] < 2
    assert {req for _, _, req in ecu.requests} == {b"\x01\x0d"}


def test_engine_log_survives_a_short_dropout(channel: str, tester: GatedBus, engine: FakeEngine) -> None:
    """The engine unit can go quiet while the starter turns."""
    timers = [threading.Timer(t, lambda v=v: setattr(engine, "silent", v)) for t, v in ((0.2, True), (0.5, False))]
    for timer in timers:
        timer.start()
    with FakeEcu(channel, {0x7E0: engine}):
        summary, rows = log(tester, seconds=1.0)
    assert summary["stopped"] is None
    seconds = [float(row[1]) for row in rows]
    assert min(seconds) < 0.25 and max(seconds) > 0.6


def test_engine_log_without_coolant_temperature(channel: str, tester: GatedBus, engine: FakeEngine) -> None:
    engine.refuses = {0x05}
    with FakeEcu(channel, {0x7E0: engine}) as ecu:
        summary, rows = log(tester)
    assert summary["stopped"] is None and rows and all(row[3] is None for row in rows)
    assert [req for _, _, req in ecu.requests].count(b"\x01\x05") == 1


# --- whole runs -------------------------------------------------------------------------------


def run_main(args: list[str], channel: str, out_dir: Path) -> int:
    common = ["--interface", "virtual", "--channel", channel, "--bitrate", "500000", "--out-dir", str(out_dir)]
    return obd2.main([*common, "--pre-listen", "0.1", "--timeout", "0.05", "--gap", "0", "--label", "t", *args])


def test_main_level1(channel: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with FakeEcu(channel, {}, obd_units=CAR):
        assert run_main(["--bitrate-confirmed", "500000"], channel, tmp_path) == 0
    [detail_file] = tmp_path.glob("*-t-level1.json")
    detail = json.loads(detail_file.read_text())
    assert [u["response_id"] for u in detail["units"]] == ["0x7e8", "0x7e9"]
    assert detail["units"][0]["codes"]["stored"][0] == "P0133"
    assert "payload" not in detail_file.read_text()  # no payloads without --keep-payloads
    assert "warning lamp: ON, 3 stored code(s)" in capsys.readouterr().out


def test_main_engine_log(channel: str, tmp_path: Path, engine: FakeEngine) -> None:
    with FakeEcu(channel, {0x7E0: engine}):
        assert run_main(["--bitrate-confirmed", "500000", "--engine-log", "0.3"], channel, tmp_path) == 0
    [log_file] = tmp_path.glob("*-t-engine.csv")
    with log_file.open(newline="") as file:
        rows = list(csv.DictReader(file))
    assert rows and set(rows[0]) == {"time", "seconds", "engine_rpm", "coolant_c"}
    assert rows[-1]["engine_rpm"] == "750" and rows[-1]["coolant_c"] == "90"


def test_main_refuses_without_a_confirmed_bitrate(channel: str, sniffer: can.BusABC, tmp_path: Path) -> None:
    assert run_main([], channel, tmp_path) == 3
    assert run_main(["--engine-log", "5"], channel, tmp_path) == 3
    assert drain(sniffer) == [] and list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("seconds", ["0", "-5", "601"])
def test_main_refuses_a_senseless_log_length(channel: str, tmp_path: Path, seconds: str) -> None:
    with pytest.raises(SystemExit):
        run_main(["--bitrate-confirmed", "500000", "--engine-log", seconds], channel, tmp_path)


@pytest.mark.parametrize("busy_id", [0x7DF, 0x7E0, 0x7E8, 0x7EF])
def test_main_sends_nothing_while_another_scan_tool_is_talking(
    channel: str, tmp_path: Path, sniffer: can.BusABC, busy_id: int
) -> None:
    other = can.Bus(interface="virtual", channel=channel)
    stop = threading.Event()

    def talk() -> None:
        while not stop.wait(0.02):
            other.send(can.Message(arbitration_id=busy_id, data=bytes(8), is_extended_id=False))

    thread = threading.Thread(target=talk)
    thread.start()
    try:
        assert run_main(["--bitrate-confirmed", "500000"], channel, tmp_path) == 4
    finally:
        stop.set()
        thread.join()
        other.shutdown()
    assert all(bytes(m.data) == bytes(8) for m in drain(sniffer))
