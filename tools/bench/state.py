"""The bench tools' local state: which adapters are proven silent, which bit rates are confirmed.

Kept in `tools/bench/.bench-state.json`, which is git-ignored: it describes this laptop's
adapters, not the project.

- silent_test.py writes a "silent" record for adapter B when it passes, and deletes it when it fails.
- listen.py refuses to open an adapter without a "silent" record (or --i-proved-silent).
- listen.py writes a "bitrate" record when it logged clean traffic at a bit rate.
- obd2.py, sweep.py and dtcs.py refuse to transmit without a recent "bitrate" record for the same
  adapter and bit rate (or --bitrate-confirmed).
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

STATE_FILE = Path(__file__).resolve().parent / ".bench-state.json"


def _load() -> dict[str, Any]:
    if not STATE_FILE.exists():
        return {"silent": {}, "bitrate": {}}
    state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    state.setdefault("silent", {})
    state.setdefault("bitrate", {})
    return state


def _save(state: dict[str, Any]) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _now() -> dict[str, Any]:
    return {"at": datetime.now(UTC).isoformat(timespec="seconds"), "epoch": time.time()}


def record_silent(adapter_key: str, method: str, bitrate: int, evidence: list[str]) -> None:
    state = _load()
    state["silent"][adapter_key] = {"method": method, "bitrate": bitrate, "evidence": evidence, **_now()}
    _save(state)


def forget_silent(adapter_key: str) -> None:
    state = _load()
    if state["silent"].pop(adapter_key, None) is not None:
        _save(state)


def silent_record(adapter_key: str) -> dict[str, Any] | None:
    return _load()["silent"].get(adapter_key)


def record_bitrate(adapter_key: str, bitrate: int, label: str, frames: int, error_frames: int) -> None:
    state = _load()
    state["bitrate"][f"{adapter_key}@{bitrate}"] = {
        "bitrate": bitrate,
        "label": label,
        "frames": frames,
        "error_frames": error_frames,
        **_now(),
    }
    _save(state)


def bitrate_record(adapter_key: str, bitrate: int, max_age_s: float) -> dict[str, Any] | None:
    record = _load()["bitrate"].get(f"{adapter_key}@{bitrate}")
    if record is None or time.time() - record["epoch"] > max_age_s:
        return None
    return record
