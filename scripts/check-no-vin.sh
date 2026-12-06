#!/usr/bin/env bash
# Fails if a VIN-shaped string is in the repository (CLAUDE.md, rule 2).
#
# A VIN is 17 characters from A-Z and 0-9 without I, O and Q. To keep hex strings and
# ordinary words from matching, a hit must also contain a digit and a letter outside A-F.
# Case-insensitive. Scans tracked and untracked (not ignored) text files. Fake VINs used on purpose go in
# .vin-allowlist, one per line.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

vin='\b(?=[A-HJ-NPR-Z0-9]{17}\b)(?=[A-HJ-NPR-Z0-9]*[0-9])(?=[A-HJ-NPR-Z0-9]*[G-HJ-NPR-Z])[A-HJ-NPR-Z0-9]{17}\b'

hits=$(git grep --untracked -niIP "$vin" -- ':!.vin-allowlist' || true)

if [ -n "$hits" ] && [ -f .vin-allowlist ]; then
  allowed=$(grep -Ev '^\s*(#|$)' .vin-allowlist || true)
  if [ -n "$allowed" ]; then
    hits=$(printf '%s\n' "$hits" | grep -viFf <(printf '%s\n' "$allowed") || true)
  fi
fi

if [ -n "$hits" ]; then
  echo "VIN-shaped strings found. Real vehicle identifiers never go in the repository (CLAUDE.md, rule 2)." >&2
  echo "Replace them with a fake VIN, or list a deliberate fake one in .vin-allowlist:" >&2
  printf '%s\n' "$hits" >&2
  exit 1
fi
echo "check-no-vin: no VIN-shaped strings found."
