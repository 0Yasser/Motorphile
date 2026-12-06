"""VIN masking and the git-ignored capture folder (CLAUDE.md, rule 2)."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import FAKE_VIN

import privacy


def test_vin_shaped_runs_are_masked() -> None:
    shown = privacy.format_payload(b"\x62\xf1\x90" + FAKE_VIN)
    assert shown.startswith("62 F1 90 ")
    assert shown.split()[3:] == ["**"] * 17
    assert FAKE_VIN.hex().upper() not in shown.replace(" ", "")


def test_vin_inside_other_data_is_masked_and_the_rest_kept() -> None:
    shown = privacy.format_payload(b"\x5a\x90\x00" + FAKE_VIN.lower() + b"\x01\x02")
    assert shown.split() == ["5A", "90", "00"] + ["**"] * 17 + ["01", "02"]


def test_short_or_non_vin_runs_are_kept() -> None:
    assert privacy.format_payload(b"ABCDEFGH12345678") == "41 42 43 44 45 46 47 48 31 32 33 34 35 36 37 38"
    # I, O and Q are not in the VIN alphabet, so they break a run
    assert "**" not in privacy.format_payload(b"FAKEFAKEOFAKE1234")


def test_hide_from_masks_everything_after_the_header() -> None:
    assert privacy.format_payload(b"\x49\x02\x01\x31\x32", hide_from=2) == "49 02 ** ** **"


def test_capture_folder_must_be_git_ignored() -> None:
    privacy.ensure_ignored(privacy.CAPTURE_DIR)  # captures/private/ is ignored
    with pytest.raises(privacy.NotIgnored):
        privacy.ensure_ignored(privacy.REPO_ROOT / "tools" / "bench")


def test_folders_outside_a_work_tree_are_fine(tmp_path: Path) -> None:
    path = privacy.private_path("x.log", tmp_path / "out")
    assert path.parent.is_dir()
