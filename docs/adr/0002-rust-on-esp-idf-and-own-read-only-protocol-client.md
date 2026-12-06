---
status: accepted
---

# Rust on ESP-IDF, with our own read-only diagnostic protocol client

The firmware is Rust running on Espressif's ESP-IDF (`esp-idf-svc` / `esp-idf-hal`), not bare-metal Rust (`esp-hal` with Embassy). ESP-IDF's mature C drivers carry the parts a read-only tool can least afford to get wrong:
- both CAN controllers, supported since ESP-IDF 5.2;
- the Wi-Fi hotspot;
- the HTTP server for the scan report.

On 2026-12-06, esp-hal's CAN driver was still behind its `unstable` feature, and its Wi-Fi (`esp-radio`) was in beta. If the Rust wrapper covers only one CAN controller, the second is reached through ESP-IDF's raw bindings.

We write our own small client for ISO-TP, UDS and KWP2000-on-CAN. It can send only the same allowlisted reads as `tools/bench/allowlist.py`, and it follows the safe scan rules in `docs/research/safe-scanning.md`. The obvious Rust library, `ecu_diagnostics`, is GPL-3.0-only and can't go in this MIT/Apache repository. The MIT/Apache alternatives are young, so they are used only for constants and reference.

Decided on "Choose the board, CAN parts and language" (#14), from `docs/research/boards-and-can-parts.md` and `docs/research/testing-without-a-car.md`.

## Consequences

- **The build needs Espressif's C toolchain**, and the firmware is bigger than a bare-metal build. The 8 MB board leaves room for the OBDex descriptions, both languages and the report page.
- **Moving to bare-metal esp-hal later stays possible** once its CAN and Wi-Fi are stable, because the scan logic and the protocol client are ours and sit behind `embedded-can`-style frame types.
- **We own ISO-TP**, so it is tested against the Linux kernel's ISO-TP and a simulated car (Scapy's automotive package, used as an external test tool only).
