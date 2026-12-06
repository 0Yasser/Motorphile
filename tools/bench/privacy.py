"""Keeping vehicle data out of the repository and off the screen (CLAUDE.md, rule 2).

- Captures and reports are written only to `captures/private/` (git-ignored), or to a folder that
  git ignores or that is outside any git work tree.
- Payloads are shown and stored only in `format_payload`'s masked form: any run of 17 or more
  characters from the VIN alphabet is replaced, and a response that is known to be the VIN is
  hidden whole.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CAPTURE_DIR = REPO_ROOT / "captures" / "private"

# A VIN is 17 characters from A-Z and 0-9 without I, O and Q. Longer runs are masked whole, and
# case is ignored: masking a little too much is fine.
_VIN_RUN = re.compile(rb"[A-HJ-NPR-Z0-9]{17,}", re.IGNORECASE)
MASK = "**"


class NotIgnored(Exception):
    """The output folder is inside a git work tree and not ignored: a capture there could be committed."""


def vin_like_spans(data: bytes) -> list[tuple[int, int]]:
    return [m.span() for m in _VIN_RUN.finditer(data)]


def format_payload(data: bytes, *, hide_from: int | None = None) -> str:
    """Hex bytes, with VIN-shaped runs and everything from `hide_from` on shown as '**'."""
    hidden = [False] * len(data)
    for start, end in vin_like_spans(data):
        hidden[start:end] = [True] * (end - start)
    if hide_from is not None:
        hidden[hide_from:] = [True] * max(0, len(data) - hide_from)
    return " ".join(MASK if h else f"{b:02X}" for b, h in zip(data, hidden))


def contains_vin_like(text: str) -> bool:
    return bool(_VIN_RUN.search(text.encode("ascii", "ignore")))


def ensure_ignored(folder: Path) -> None:
    """Raise NotIgnored if git would pick up a file written in `folder`."""
    folder = folder.resolve()
    existing = folder
    while not existing.exists():
        existing = existing.parent
    try:
        result = subprocess.run(
            ["git", "-C", str(existing), "check-ignore", "-q", str(folder / "probe.capture")],
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        return  # no git on this machine: nothing written here can be committed from it
    if result.returncode == 1:  # inside a work tree and not ignored (128: not a work tree)
        raise NotIgnored(
            f"{folder} is inside a git work tree and not git-ignored. Captures go in {CAPTURE_DIR} (CLAUDE.md, rule 2)."
        )


def private_path(name: str, out_dir: Path | None = None) -> Path:
    folder = Path(out_dir) if out_dir is not None else CAPTURE_DIR
    ensure_ignored(folder)
    folder.mkdir(parents=True, exist_ok=True)
    return folder / name
