# Motorphile (موترفايل): working rules

Firmware for a small board that plugs into a car's OBD-II port, scans every control unit it can reach and reports every stored fault code. **Status: planning.** The board and firmware stack are decided: an ESP32-C6 with two TJA1051T/3 CAN transceivers (`docs/adr/0001-esp32-c6-board-and-can-parts.md`), and Rust on ESP-IDF with our own read-only protocol client (`docs/adr/0002-rust-on-esp-idf-and-own-read-only-protocol-client.md`). Don't scaffold firmware until the wayfinder map's spec is done.

## Non-negotiable

1. **No AI attribution, anywhere.** Never add `Co-Authored-By: Claude …`, `Claude-Session: …`, "Generated with Claude Code" or similar lines to commit messages, PR titles or PR descriptions. Commits are made with the developer's own git identity. (`.claude/settings.json`, the `.githooks/commit-msg` hook and a CI check all enforce this; don't work around them.) If a session's GitHub connection appends its own footer to issues, PRs or comments, the session still does the GitHub work, never adds attribution itself, and lists every item that got a footer so the owner can remove it.
2. **No vehicle or personal data in the repository.** Never commit a VIN, licence plate, odometer reading, GPS position, owner name, or a raw capture (CAN log, scan report, ECU dump) from a real car. Real captures live in the git-ignored `captures/private/`. Test fixtures are synthetic, or have every identifier replaced with a fake value. `scripts/check-no-vin.sh` (also run in CI) flags VIN-shaped strings; a fake VIN used on purpose goes in `.vin-allowlist`.
3. **Read-only by default on a real car.** The device diagnoses; it doesn't change the car. Any request that writes, clears, resets, actuates, unlocks or reprograms must sit behind an explicit user action, must never run as part of an automatic scan, and must be called out in the pull request. That covers OBD-II service `0x04` (clear DTCs) and, in UDS (ISO 14229): `0x10` into the programming session, `0x11` ECUReset, `0x14` ClearDiagnosticInformation, `0x27` SecurityAccess, `0x28` CommunicationControl, `0x2E` WriteDataByIdentifier, `0x2F` InputOutputControl, `0x31` RoutineControl, `0x34`–`0x37` download/upload, `0x3D` WriteMemoryByAddress, `0x85` ControlDTCSetting, plus their KWP2000 equivalents. Never test against a car that is moving.
4. **Never push to `dev` or `main` directly, never force-push.** Branch from `dev`, open a pull request into `dev`. `dev` is merged into `main` for releases.
5. **Never read, print or commit secrets** (`.env` files, tokens, keys, signing files, Wi-Fi or Bluetooth pairing credentials).

## CI

- **No paid GitHub compute.** Every job uses `runs-on: ${{ fromJSON(vars.CI_RUNS_ON || '"ubuntu-latest"') }}`: free standard GitHub runners while the repository is public, and the repository variable `CI_RUNS_ON` (e.g. `["self-hosted"]`) moves every job to the developer's own runner. Never use larger runners, macOS or Windows runners, or a hard-coded `runs-on`.
- **If the repository goes private, set `CI_RUNS_ON` first**: standard runners are billed in private repositories.
- **A self-hosted runner on a public repository** needs Settings → Actions → General → "Require approval for all external contributors", so a fork's pull request can't run code on the runner without approval.
- Keep jobs short: `timeout-minutes` on every job, `concurrency` cancels superseded runs, and path filters once firmware jobs exist.

## Research and decisions

- Planning runs as a wayfinder map on the issue tracker (see "Agent skills" below).
- Research notes go in `docs/research/<topic>.md`. Every claim links a primary source (standard summaries, datasheets, vendor or crate docs) and says when it was checked. See `docs/research/README.md`.
- Decisions go in `docs/adr/` (one file per decision, the domain-modeling skill's format). Terms go in `CONTEXT.md`. Both are created when the first decision or term is settled, not before.

## Localisation

- The scan report (phone page and printable / PDF) is in English and Arabic, one language at a time. The phone's language picks the default, and a remembered toggle switches it. The USB output to a laptop stays English.
- Every user-facing string lives in one string file per language (`en`, `ar`), with a check that both have the same keys. Arabic wording comes from `docs/glossary-ar.md`; add a term there before using it.
- Fault codes, addresses and hex values are shown as they are, left to right, in both languages. Digits are always 0–9.

## Agent skills

### Issue tracker

GitHub Issues on 0Yasser/Motorphile, through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `CONTEXT.md` plus `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Checks to run before saying a change is done

```bash
scripts/check-no-vin.sh
python -m pytest tools/bench/tests   # when tools/bench changes (pip install -r tools/bench/requirements.txt)
```

Every transmit in `tools/bench` goes through `tools/bench/allowlist.py`. A new request type means changing that file in its own reviewed pull request, never a command-line option.

Firmware build, lint and test commands are added here when the toolchain is chosen.

## First time in a fresh clone

```bash
git config core.hooksPath .githooks
git config blame.ignoreRevsFile .git-blame-ignore-revs
```
