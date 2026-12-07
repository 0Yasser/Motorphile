"""silent_test.py's verdict, and listen.py's refusal, logging, statistics and bit-rate confirmation."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import can
import pytest

import listen
import silent_test
import state
from silent_test import Observations, judge


def observations(**changes: dict) -> Observations:
    """A clean PASS by ACK errors; tests change one thing at a time."""
    obs = Observations()
    obs.sent.update({1: 3, 2: 3, 3: 3})
    obs.b_frames.update({(1, 1): 3, (3, 3): 3})
    obs.a_errors.update({(2, "ack"): 40})
    for name, counts in changes.items():
        getattr(obs, name).update(counts)
    return obs


def test_pass_on_ack_errors() -> None:
    verdict, reasons = judge(observations())
    assert verdict == "PASS"
    assert "acknowledgement error" in reasons[0]


def test_pass_on_late_delivery_alone() -> None:
    obs = observations()
    obs.a_errors.clear()
    obs.b_frames[(3, 2)] = 3
    obs.a_confirmed[(2, 2)] = 3  # an echo that isn't a transmit confirmation must not hide late delivery
    assert judge(obs)[0] == "PASS"


def test_fail_when_b_passes_on_a_frame_while_silent() -> None:
    assert judge(observations(b_frames={(2, 2): 1}))[0] == "FAIL"
    assert judge(observations(b_frames={(2, 1): 1}))[0] == "FAIL"


def test_fail_when_frames_are_confirmed_without_any_sign_of_a_missing_ack() -> None:
    obs = observations()
    obs.a_errors.clear()
    obs.a_confirmed[(2, 2)] = 3
    assert judge(obs)[0] == "FAIL"


def test_fail_when_some_frames_are_confirmed_even_with_ack_errors() -> None:
    assert judge(observations(a_confirmed={(2, 2): 3}))[0] == "FAIL"  # confirmed, none late: acknowledged
    assert judge(observations(a_confirmed={(2, 2): 1}, b_frames={(3, 2): 2}))[0] == "FAIL"  # one acknowledged


def test_inconclusive_without_evidence() -> None:
    obs = observations()
    obs.a_errors.clear()
    assert judge(obs)[0] == "INCONCLUSIVE"


@pytest.mark.parametrize(
    "change",
    [
        {"b_frames": {(1, 1): -1}},  # B missed a control frame
        {"b_frames": {(3, 3): -3}},  # B gone after the silent step
        {"a_errors": {(1, "ack"): 1}},  # no ACK even with B in normal mode
        {"sent": {1: -3}},  # nothing sent
    ],
)
def test_inconclusive_when_a_control_step_fails(change: dict) -> None:
    assert judge(observations(**change))[0] == "INCONCLUSIVE"


def test_inconclusive_with_a_third_node() -> None:
    obs = observations()
    obs.foreign = 5
    assert judge(obs)[0] == "INCONCLUSIVE"


def error(cls: int, data: bytes = bytes(8)) -> can.Message:
    return can.Message(arbitration_id=cls, data=data, is_error_frame=True)


def test_error_kinds() -> None:
    assert silent_test.error_kind(error(0x20)) == "ack"
    assert silent_test.error_kind(error(0x08 | 0x80, bytes([0, 0, 0x08, 0x19, 0, 0, 0, 0]))) == "ack"
    assert silent_test.error_kind(error(0x04, bytes([0, 0x20, 0, 0, 0, 0, 0, 0]))) == "tx-state"
    assert silent_test.error_kind(error(0x01)) == "tx-state"
    assert silent_test.error_kind(error(0x04, bytes([0, 0x10, 0, 0, 0, 0, 0, 0]))) == "other"  # RX passive
    assert silent_test.error_kind(error(0x08, bytes([0, 0, 0x02, 0x0A, 0, 0, 0, 0]))) == "other"


def test_virtual_bus_is_never_proven_silent(channel: str) -> None:
    key = f"virtual:{channel}"
    state.record_silent(key, "virtual bus (no silent mode)", 500000, ["stale"])
    code = silent_test.main(
        [
            "--interface",
            "virtual",
            "--a-channel",
            channel,
            "--b-channel",
            channel,
            "--bitrate",
            "500000",
            "--silent-seconds",
            "0.2",
        ]
    )
    assert code == 1  # a virtual "silent" bus still passes frames on: FAIL
    assert state.silent_record(key) is None  # and the old record is gone


def listen_args(channel: str, out: Path, *extra: str) -> list[str]:
    return ["--interface", "virtual", "--channel", channel, "--bitrate", "500000", "--out-dir", str(out), *extra]


class Traffic(threading.Thread):
    def __init__(self, channel: str, frames: list[can.Message], seconds: float = 1.0):
        super().__init__(daemon=True)
        self.bus = can.Bus(interface="virtual", channel=channel)
        self.frames, self.seconds = frames, seconds

    def run(self) -> None:
        end = time.monotonic() + self.seconds
        while time.monotonic() < end:
            for msg in self.frames:
                self.bus.send(msg)
            time.sleep(0.01)
        self.bus.shutdown()


def data_frame(arbitration_id: int) -> can.Message:
    return can.Message(arbitration_id=arbitration_id, data=b"\x01\x02\x03", is_extended_id=False)


def test_listen_refuses_an_adapter_not_proven_silent(channel: str, tmp_path: Path) -> None:
    assert listen.main(listen_args(channel, tmp_path, "--duration", "0.2")) == 3
    assert list(tmp_path.glob("*.log")) == []


def test_listen_logs_and_confirms_the_bitrate(channel: str, tmp_path: Path) -> None:
    fd = can.Message(arbitration_id=0x100, data=bytes(12), is_fd=True, is_extended_id=False)
    traffic = Traffic(channel, [data_frame(0x100), data_frame(0x200), fd])
    traffic.start()
    assert listen.main(listen_args(channel, tmp_path, "--duration", "1.2", "--i-proved-silent", "--label", "hs")) == 0
    traffic.join()
    [log] = tmp_path.glob("*-hs.log")
    lines = log.read_text().splitlines()
    assert len(lines) >= 20 and all(" hs " in line for line in lines)
    assert any("##" in line for line in lines)  # the CAN FD frame, candump style
    record = state.bitrate_record(f"virtual:{channel}", 500000, max_age_s=60)
    assert record is not None and record["error_frames"] == 0 and record["label"] == "hs"


def test_listen_error_frames_confirm_nothing(channel: str, tmp_path: Path) -> None:
    traffic = Traffic(channel, [data_frame(0x100), can.Message(arbitration_id=0x20, is_error_frame=True)])
    traffic.start()
    assert listen.main(listen_args(channel, tmp_path, "--duration", "1.2", "--i-proved-silent")) == 0
    traffic.join()
    assert state.bitrate_record(f"virtual:{channel}", 500000, max_age_s=60) is None


def test_listen_accepts_a_recorded_proof_and_two_adapters(tmp_path: Path) -> None:
    hs, ms = "test-hs-bus", "test-ms-bus"
    for name in (hs, ms):
        state.record_silent(f"virtual:{name}", "virtual bus (no silent mode)", 500000, ["synthetic"])
    traffic = [Traffic(hs, [data_frame(0x7E8)]), Traffic(ms, [data_frame(0x3B3)])]
    for t in traffic:
        t.start()
    code = listen.main(
        [
            "--interface",
            "virtual",
            "--channel",
            hs,
            "--bitrate",
            "500000",
            "--label",
            "hs",
            "--channel",
            ms,
            "--bitrate",
            "125000",
            "--label",
            "ms",
            "--duration",
            "1.2",
            "--out-dir",
            str(tmp_path),
        ]
    )
    for t in traffic:
        t.join()
    assert code == 0
    [hs_log] = tmp_path.glob("*-hs.log")
    [ms_log] = tmp_path.glob("*-ms.log")
    assert "7E8#" in hs_log.read_text() and "3B3#" not in hs_log.read_text()
    assert "3B3#" in ms_log.read_text() and "7E8#" not in ms_log.read_text()
    assert state.bitrate_record(f"virtual:{ms}", 125000, max_age_s=60) is not None
