# Motorphile · موترفايل

A pocket diagnostic tool: a small board that plugs into a car's OBD-II port, scans every control unit it can reach, and reports every stored fault code and what it means.

**Status: research and feasibility.** Hardware, language and protocols are still open. The plan is charted as a wayfinder map on the issue tracker, research notes land in `docs/research/`, and each decision is recorded in `docs/adr/`.

| | |
|---|---|
| `CLAUDE.md` | Working rules: no AI attribution, no vehicle data in the repo, read-only by default on a real car |
| `docs/research/` | Research notes, each claim linked to a primary source |
| `docs/adr/` | Decisions and why (created with the first decision) |
| `scripts/check-no-vin.sh` | Fails if a VIN-shaped string is in the repository |

## How changes ship

```
feature branch ──PR──▶ dev  (CI)
                        │
                        └──PR──▶ main  (releases)
```

Every pull request runs CI (free GitHub runners while the repo is public; the `CI_RUNS_ON` repository variable moves it to your own runner, see `CLAUDE.md`): a check that no AI attribution is in the commits or the description, a check that no VIN is in the repository, and the bench tools' tests. Firmware build and test jobs are added when the toolchain is chosen.

## First time in a fresh clone

```bash
git config core.hooksPath .githooks
git config blame.ignoreRevsFile .git-blame-ignore-revs
```
