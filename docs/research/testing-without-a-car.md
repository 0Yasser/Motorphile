# How to test scans without a car

Ticket: How to test scans without a car (#30)

**Question.** How can Motorphile's scans be tested without a car?

- Which open-source ECU simulators answer UDS, KWP2000-on-CAN and OBD-II over ISO-TP, and what can each emulate? That means several control units on different addresses, negative responses (NRCs) including 0x78, and fault code lists with status bytes and fault snapshots. How mature and how well maintained is each, and under what licence?
- How can a CANable act as a fake car on the bench (hardware-in-the-loop)? How far can recorded traffic from `captures/private/` be replayed?
- How do private captures become synthetic, identifier-free fixtures that may be committed, and how is that checked automatically?
- How is the firmware tested on the host and on the target, for Rust and briefly for C?
- What can run on free standard GitHub runners, and what has to stay on the bench?

The device may be a microcontroller (ESP32 or STM32 class) or a Linux single-board computer (Raspberry Pi Zero 2 W class) running SocketCAN. Both cases are covered where they differ.

**Research only: nothing here is built yet.** All sources were checked on 2026-12-06. Where the fetch tool served a stored copy, the copy's date is in the Sources list. No data from a real car is in this note: identifiers are described, never shown, and every example byte is a placeholder.

## Short answer

- **The most useful simulator found is Scapy's automotive package** (GPL-2.0-only; v2.8.0 published 2026-10-02).
  - Its `EcuAnsweringMachine` answers requests from a list of `EcuResponse` objects. It can make an answer depend on the simulated ECU's state, and it can send several packets for one request (for example 0x78 "pending" and then the final answer). Anything unmatched gets a general-reject NRC ([Scapy `ecu.py`][scapy-ecu]).
  - Its `Ecu` class can learn the responses an ECU gave from a list of recorded packets. That turns a capture into a closed-loop simulator ([Scapy automotive docs][scapy-auto]).
  - Its UDS layers decode ReadDTCInformation lists with status bytes, snapshot records and extended data ([Scapy `uds.py`][scapy-uds]). Its KWP2000 layers cover 0x1A and 0x21 ([Scapy `kwp.py`][scapy-kwp]).
  - The Rust `automotive` crate tests its UDS client against a Scapy virtual ECU on `vcan0`, on GitHub's `ubuntu-latest` runner ([automotive `linux.yml`][auto-wf]; [`uds_ecu.py`][auto-udsecu]).
- **gallia's virtual ECUs** (Apache-2.0; v2.2.0 published 2026-10-13) add seeded random ECUs, useful for robustness tests. Its "db" model is built only from gallia's own scan database, and gallia is a pentest scanner, so that model isn't a route from our captures ([gallia virtual ECUs][gallia-vecu]).
- **The other tools are weaker fits.**
  - UDSim learns from candump logs but was last pushed in December 2022.
  - The `ecu-simulator` project is archived.
  - Caring Caribou is a tester, not a simulator.
  - ICSim answers no diagnostics.
  - ELM327-emulator emulates the adapter, not the bus, and is licensed non-commercial.
  - udsoncan is client-only.
  - Details and dates are in the table below.
- **The in-house fakes are still needed.** The python-can bench scripts being written now give exact, scripted scenarios. If the same fake-car definition also runs on `vcan` (CI) and on a CANable's `can0` (bench), each scenario only has to be written once.
- **Replay of a raw log is open-loop.** `canplayer` and `can.player` don't wait for requests or flow-control frames ([canplayer][canplayer-src]; [python-can scripts][pc-scripts]). Replay suits passive features and offline decoder tests. For request/response, a capture has to be turned into a lookup table (Scapy `Ecu`, UDSim learning mode).
- **Fixtures should be decoded request→response transcripts with synthetic values, never raw logs.**
  - **What to strip:** VINs (UDS 0x22 F190, OBD 09 02, KWP 0x1A 0x88/0x90). Serial numbers, dates and workshop codes (UDS F18B, F18C, F198–F19D). Mileage (OBD 01 A6/21/31, and freeze frames and fault snapshots). Absolute timestamps. All non-diagnostic frames.
  - **Why a new check is needed:** `scripts/check-no-vin.sh` reads text. A VIN inside a CAN log is hex bytes split across three ISO-TP frames, so the script can't see it. The check has to reassemble ISO-TP first.
- **Rust host testing.**
  - Write the protocol core against `embedded-can` frame types. The `socketcan` crate implements the same traits on Linux, so the same core runs on `vcan` ([socketcan][socketcan-docs]).
  - `embedded-hal-mock` has no CAN mock ([embedded-hal-mock][ehal-mock]).
  - Embassy code can run on the host (`platform-std`), with a manually advanced `MockDriver` clock for timeout tests ([embassy-executor][embassy-executor]; [embassy-time][embassy-time]).
  - On the target, `embedded-test` runs tests through probe-rs on ARM, RISC-V and Xtensa ([embedded-test][embedded-test]). esp-hal's own hardware-in-the-loop CI is built that way ([esp-hal HIL][esp-hil]).
- **A Linux SBC simplifies testing a lot.**
  - The Pi kernel config builds vcan, ISO-TP, gs_usb, slcan and MCP251x as modules ([Pi `bcm2711_defconfig`][pi-defconfig]). The device and CI would then run the same kernel ISO-TP under the same Rust code.
  - CI could run the whole scanner binary against virtual ECUs. Only the CAN driver, transceiver, timing and power stay bench-only.
- **CI.**
  - Standard runners are free in public repositories ([GitHub billing][gh-billing]). `ubuntu-latest` is a 4-vCPU VM with passwordless `sudo`. `ubuntu-slim` is an unprivileged container that can't load kernel modules ([GitHub-hosted runners][gh-runners]).
  - Two projects install `linux-modules-extra-$(uname -r)` to get vcan on the runner. One also builds `can-isotp` out of tree if `modprobe` fails ([Scapy CI][scapy-ci-install]; [automotive `build_can_isotp.sh`][auto-isotp-sh]).
  - What stays on the bench:
    - Bit timing, ACK, error frames, bus-off and listen-only behaviour.
    - 125 vs 500 kbit/s.
    - The real CAN controller, and on-target tests.
    - K-line.
    - The device in a loop with a CANable.

## 1. ECU simulators compared

| Tool | What it is | Several control units | NRCs / 0x78 | Fault codes (status, snapshots) | KWP2000 on CAN | Runs on | Licence | Maintenance |
|---|---|---|---|---|---|---|---|---|
| **Scapy automotive** (`EcuAnsweringMachine`, `Ecu`) | Python packet library with UDS/KWP/OBD layers, ISO-TP sockets and an ECU answering machine | One answering machine per ISO-TP socket (inference: run one per address pair) | Any NRC can be scripted. Multi-packet answers model 0x78 then final. Unmatched requests get 0x7F `SID` 0x10 | UDS 0x19: 0x01, 0x02 (DTC + status), 0x04 (snapshot records), 0x06 (extended data) decoded and buildable. OBD layers exist | 0x1A (incl. VIN options), 0x21. 0x18 is named but has no packet class | Linux (native ISO-TP or vcan). Pure-Python ISO-TP also on Windows/macOS | GPL-2.0-only (automotive files) | v2.8.0, 2026-10-02. Last push 2026-12-01 |
| **gallia `vecu`** | Virtual UDS ECUs from a pentest framework | Yes: several instances with distinct addresses on one `vcan` | Not documented | Not documented | No | Linux ISO-TP sockets, or TCP lines | Apache-2.0 | v2.2.0, 2026-10-13. Last push 2026-12-02 |
| **UDSim** | GUI UDS simulator and fuzzer. Learns modules from live traffic or a candump log, then simulates them | Yes: one config section per module | Replays what was learned; optional fake default replies | Only what was captured | No | Linux CAN interface (SDL2 GUI) | GPL-3.0 | Last push 2022-12-10 |
| **uds-server** (OpenGarages) | Alpha C simulator for training and spoofing a car to a scan tool | Not stated | Not stated | Randomised DTCs in fuzz modes only | No | SocketCAN (`vcan0`/`can0`) | GPL-2.0 | Last push 2025-10-08. "Alpha" |
| **uds-server-simulator** (Honinb0n) | Configurable UDS server: DIDs, security-gated writes, IO control | Seven named ECUs in `config.json`, one selected per run | Not stated | No 0x19 mentioned | No | SocketCAN | GPL-2.0 | Last push 2024-08-12 |
| **ecu-simulator** (lbenthins) | Python OBD-II and UDS simulator for testing dongles and testers | Not stated (one physical address) | Not stated | OBD 03. UDS 0x19 0x02 only | No | Linux kernel ISO-TP | MIT | **Archived**. Last push 2023-06-02 |
| **Caring Caribou** | CAN security *tester*: UDS discovery, service and DID enumeration. Its test suite has a mock UDS ECU | Mock: one ECU | Mock returns several NRCs, not 0x78 | No | No | Linux, python-can | GPL-3.0 | Release 0.6, 2024-03-28. Last push 2026-06-12 |
| **ICSim** | Instrument-cluster simulator for CAN training | — | — | — | — | `vcan0`, SDL2 | GPL-3.0 | Last push 2025-09-18 |
| **ELM327-emulator** | Emulates an ELM327/OBDLink *adapter* (AT commands over a pty, serial, TCP or Bluetooth), plus slcan and K-line modes | Yes: several ECUs with their own headers | Scriptable through tasks/plugins; 0x78 not stated | OBD 03/07/0A configurable | KWP2000 framing (K-line mode) | Python: pty on Unix, COM port, TCP, Bluetooth | **CC BY-NC-SA 4.0** (non-commercial) | v4.0.0, 2026-09-17 |
| **py-uds** | Python UDS library aiming at client and server roles | Server role not confirmed | — | — | — | python-can | MIT | v5.0.0, 2026-09-28 (release notes are client-side) |
| **udsoncan + can-isotp** | UDS **client** plus ISO-TP transport: building blocks for an in-house fake ECU, not a simulator | Build your own | Build your own | Client-side `Dtc` decoding with status bits | No | Kernel ISO-TP sockets or pure Python on any python-can bus | MIT / MIT | udsoncan v1.26.1, 2026-06-25. can-isotp v2.0.7, 2025-05-14 (last push 2026-11-10) |
| **iso14229** (C) | UDS server/client library: a fake ECU in C, or firmware code | Build your own | Not stated | Not stated | No | isotp-c, Linux ISO-TP sockets, or custom | MIT | "Major version zero": API not stable |
| **ECUsim 2000** (commercial hardware) | Bench box that answers legislated OBD-II on a real bus | ECM, TCM, ABS. Custom ECUs on higher editions | — | Custom DTCs and freeze frames on higher editions | No (ISO 14230-4 on K-line is an option) | Standalone, USB control | Commercial | Not checked |

Details behind the table:

- **Scapy.**
  - **Answering machine.** `EcuResponse` holds one or more response packets and optional ECU states. `EcuAnsweringMachine` walks the list, takes the first response that both fits the current state and answers the request, applies any state change the response implies (a session change, for example), and sends every packet in it, with a short random pause between packets. Unmatched requests get 0x7F, the service ID and 0x10 ([`ecu.py`][scapy-ecu]).
  - **Learning from traffic.** The docs' "Generate supported responses of an Ecu" example feeds a packet list into `Ecu(...)`, then reads `supported_responses` and `unanswered_packets`. The stated aim is cloning a real ECU from packets ([Scapy automotive docs][scapy-auto]). The `Ecu` class pairs requests with responses within a look-ahead window and records each pair with the state it was seen in ([`ecu.py`][scapy-ecu]).
  - **Protocols.**
    - The UDS layers define 0x78 as "response pending". They count it as an answer only when a config switch is set ([`uds.py`][scapy-uds]).
    - ReadDTCInformation responses decode sub-functions 0x01, 0x02, 0x04 and 0x06. Sub-function 0x03 stays raw.
    - The KWP layers define ReadECUIdentification (0x1A), whose options include two VIN entries (0x88 original, 0x90 current), and ReadDataByLocalIdentifier (0x21). ReadDTCByStatus (0x18) is only listed by name ([`kwp.py`][scapy-kwp]).
    - The documented protocol table lists UDS, GMLAN, OBD, ISO-TP and others ([Scapy automotive docs][scapy-auto]).
  - **Transport.** `ISOTPNativeSocket` uses the Linux kernel module, which has been mainline since 5.10. `ISOTPSoftSocket` is pure Python on any CAN socket and also runs on Windows and macOS. The docs say the automotive features work best on Linux ([Scapy automotive docs][scapy-auto]).
  - **Proof it runs in CI.** The `automotive` crate's test ECU is a Scapy `EcuAnsweringMachine` subclass on `vcan0` (request 0x7A1, response 0x7A9) ([`vecu_uds.py`][auto-vecu]). It sends 0x78 before final answers, in several variants (repeated, followed by an NRC, malformed). It has no session state ([`uds_ecu.py`][auto-udsecu]). The test harness starts it as a Python process ([`uds_ecu.rs`][auto-ecu-rs]).
- **gallia.**
  - **Models.** `rng` builds an ECU with random sessions, services and identifiers. It prints its seed, so the same ECU can be rebuilt. `db` mimics an ECU from gallia's scan database and stays silent on unknown requests ([gallia virtual ECUs][gallia-vecu]; [1.0 docs][gallia-vecu-10]).
  - **Transports.** The `iso-tp` transport can put a whole bus of ECUs on `vcan0`. It uses ISO-TP from the Linux socket API ([gallia transports][gallia-transports]).
  - gallia calls itself a pentesting framework ([gallia docs][gallia-docs]). Running its scanners on a real car would send far more than the read-only allowlist (CLAUDE.md rule 3), so the `db` model isn't a way to replay our own captures.
- **UDSim.**
  - It has three modes. Learning detects UDS modules from live traffic or from a candump log (`-l`) and saves them to an INI-style config. Simulation replays what was learned. Attack runs a basic fuzzer.
  - It answers only requests it has seen, though a per-module option sends default fake replies ([UDSim README][udsim-readme]).
  - GPL-3.0; last push 2022-12-10 ([GitHub API][udsim-api]).
- **uds-server (OpenGarages).**
  - Alpha. It replies to TesterPresent, returns dummy data for GM-style reads and logs GM device-control requests.
  - It has a command-line VIN switch and fuzz levels that randomise or flood DTC responses. New modules must be coded in C ([uds-server README][udsserver-readme]).
  - GPL-2.0; last push 2025-10-08 ([GitHub API][udsserver-api]).
- **uds-server-simulator (Honinb0n).** Each ECU in `config.json` has functional, physical-request and response IDs, plus DID lists for plain reads, security-gated writes and IO control. Seven sample ECUs are included, and `-e` picks one per run ([README][honin-readme]). GPL-2.0; last push 2024-08-12 ([GitHub API][honin-api]).
- **ecu-simulator (lbenthins).**
  - OBD: mode 01 (a few PIDs), mode 03 and mode 09 (VIN, ECU name).
  - UDS: 0x10, 0x11, and 0x19 with sub-function 0x02 only.
  - It runs on the Linux ISO-TP kernel module with normal addressing, configured in `ecu_config.json`, and is marked unmaintained ([README][lbenthins-readme]). Archived; MIT ([GitHub API][lbenthins-api]).
- **Caring Caribou.**
  - Its UDS module discovers request/response ID pairs across a range, enumerates services, sub-functions and DIDs, and also has intrusive modes such as `ecu_reset` and `security_seed` ([cc `uds.md`][cc-uds]).
  - Its mock ECU in `tests/mock` answers 0x10, 0x11, 0x22, 0x23, 0x27 and 0x2E with fixed test data, and returns several NRCs ([mock ECU][cc-mock]).
  - Useful as an independent *tester* against our fakes, and as a model of address discovery. Not a simulator.
- **ICSim.** It draws a cluster from CAN traffic and offers a controls app. It can randomise IDs. The README says nothing about diagnostic requests ([ICSim README][icsim-readme]). At most a background-traffic source.
- **ELM327-emulator.**
  - It answers ELM327/OBDLink AT/ST commands and OBD services for several ECUs, including ISO-TP multi-frame and flow control.
  - DTCs for modes 03/07/0A are configurable, and mode 04 clears them.
  - It also has slcan (`-c`) and K-line (`-K`) emulation modes ([README][elm-readme]).
  - It matters only if Motorphile drives an ELM/STN chip, as with the K-line route in the [bench gear note](bench-gear.md).
  - Its licence is CC BY-NC-SA 4.0: non-commercial, share-alike ([LICENSE][elm-license]).
- **udsoncan and can-isotp.**
  - udsoncan's docs describe a client. Its FAQ mentions no server or ECU simulation ([udsoncan][udsoncan-docs]; [FAQ][udsoncan-qa]).
  - can-isotp is symmetric, so a fake ECU can be built on it. That is the approach the bench scripts take.
- **ECUsim 2000.** Legislated OBD-II only (modes 1, 2, 3, 4, 7, 9, A). Settable VIN, DTCs and freeze frames on the Professional and Ultimate editions. UDS isn't mentioned ([OBD Solutions][ecusim2000]). It could serve as a Level 1 target with real bus electricals; it can't stand in for Level 2.

Not evaluated (found, README not read): pschichtel/VirtualECU (Scala, GPL-3.0, last push 2024-12-11) ([GitHub API][vecu-scala-api]).

## 2. Linux building blocks

- **vcan.**
  - The kernel's virtual CAN driver provides CAN interfaces without hardware. It is created with `ip link add dev vcan0 type vcan` ([kernel SocketCAN][k-can]).
  - The kernel page says nothing about bit timing, ACK or error behaviour for vcan. **Inference:** with no controller there is no bit rate, ACK, error frame or bus-off to test. That has to happen on the bench.
- **Kernel ISO-TP (`CAN_ISOTP`).**
  - It has been mainline since 5.10. Older kernels need the out-of-tree `can-isotp` module ([can-isotp sockets][isotp-sock]).
  - The kernel does segmentation and flow control. It has options for padding, STmin overrides, a listen mode that sends no flow control, and CAN FD frame lengths up to 64 bytes.
  - It never sends wait frames ([kernel ISO-TP][k-isotp]).
- **can-utils.**
  - `candump`/`canplayer` log and replay. `log2asc`/`asc2log` convert to and from Vector ASC. `cangen` makes random traffic.
  - `isotpsend`, `isotprecv`, `isotpdump` and `isotpsniffer` handle ISO-TP. `isotpserver` bridges ISO-TP to TCP ([can-utils README][cu-readme]).
- **python-can 4.6.1** (LGPL-3.0).
  - **Virtual bus.** Its `virtual` interface connects only buses in the same Python process. Cross-process traffic needs `udp_multicast`. The virtual bus doesn't model arbitration or rate limits ([virtual interface][pc-virtual]).
  - **Testing a separate firmware binary.** That needs `vcan` or `udp_multicast`, not the in-process virtual bus. (Inference from the above; relevant to how the bench scripts get reused.)
  - **Log formats.** python-can reads and writes ASC, BLF, CSV, candump `.log`, MF4 (extra package), TRC and SQLite ([file I/O][pc-fileio]).
- **can-isotp's pure-Python layer.**
  - It runs in its own threads. Its docs warn that good timing is hard in user space: about 40 µs from context switches, and coarse sleeps by default.
  - Flow-control and consecutive-frame timeouts default to 1000 ms, and the maximum frame size to 4095 bytes ([can-isotp implementation][isotp-impl]).
- **udsoncan client timing.** P2 defaults to 1 s and P2* (after 0x78) to 5 s, with an overall `request_timeout` of 5 s. The client takes P2/P2* from the server's DiagnosticSessionControl answer unless told not to ([udsoncan client][udsoncan-client]). These defaults bound how slow a fake ECU may be before a udsoncan-based tester gives up.

## 3. What the fake car must do

From the car notes, a fake car has to cover these cases. Each is a test scenario, not a fact about the cars.

- **Addresses and buses.**
  - Hyundai: the 2025 Elantra's ten UDS units, and the 2015 Elantra's KWP-style units on 0x7E0/0x7D1/0x7D4/0x7D6 ([Hyundai note](hyundai-elantra-diagnostics.md)).
  - Ford: HS-CAN and MS-CAN as two separate interfaces (`vcan0`/`vcan1`, or `can0` at 500k and `can1` at 125k on the bench) ([Ford note](ford-diagnostics.md)).
  - Responses arrive on the request ID + 8.
- **Functional requests.** A 0x7DF request that several units answer at once.
- **Protocol fallbacks.**
  - `0x7F 0x19 0x11` (service not supported) should send the scan to an older read, such as KWP 0x18. It must not be reported as "no faults" ([Ford note](ford-diagnostics.md)).
  - KWP-only units that ignore UDS 0x22 ([Hyundai note](hyundai-elantra-diagnostics.md)).
- **NRCs.**
  - 0x78 once, many times, and followed by a final NRC.
  - 0x33 from a gateway on a read (Hyundai note, step 5).
  - Busy/repeat-request.
  - Silence: an optional unit that isn't fitted.
- **Fault code formats.** Two-byte KWP codes versus three-byte UDS codes with failure type. Status bytes. Large multi-frame lists. Snapshot (0x19 0x04) and extended-data (0x19 0x06) records. OBD mode 02 freeze frames.
- **Identification.** OBD 09 02, UDS 0x22 F190 and KWP 0x1A answer with a **fake** VIN from `.vin-allowlist`.
- **A read-only tripwire (CLAUDE.md rule 3).** The fake fails the test if an automatic scan ever sends it anything outside the read allowlist. That means OBD 0x04, UDS 0x10 into programming, 0x11, 0x14, 0x27, 0x28, 0x2E, 0x2F, 0x31, 0x34–0x37, 0x3D, 0x85, and the KWP equivalents. This turns the rule into an automatic check. It is a suggestion derived from the rule, not from a source.

## 4. A CANable as a fake car on the bench

- **Set-up** (inference from the bench gear note and the sources above):
  - A laptop runs the fake ECUs on the CANable's `can0` (gs_usb/candleLight firmware, or slcan) with kernel ISO-TP sockets.
  - The CANable is wired to the device's CAN pins through the bench OBD socket from the [bench gear note](bench-gear.md): 12 V on pin 16 through a fuse, both terminators on, about 60 Ω across the pair.
  - A second CANable at 125 kbit/s stands in for Ford MS-CAN.
- **Same code as CI.** Kernel ISO-TP binds to any SocketCAN interface. So a fake that runs on `vcan0` in CI runs unchanged on `can0`, with only the interface name changed. Scapy's native ISO-TP sockets and can-isotp's socket wrapper both use the kernel module ([Scapy automotive docs][scapy-auto]; [can-isotp sockets][isotp-sock]).
- **Timing.**
  - Use kernel ISO-TP on the bench rather than pure-Python ISO-TP, so flow control and STmin are handled in the kernel ([kernel ISO-TP][k-isotp]; [can-isotp implementation][isotp-impl]).
  - The USB adapter's added latency wasn't found in any source. Measure it once (`candump` timestamps on both sides of a request/response) against the device's P2 timeout.
- **What the bench adds over CI:**
  - Real bit timing and both bit rates.
  - ACK, error frames, bus-off and recovery.
  - The listen-only proof from the bench gear note.
  - The device's real CAN controller and transceiver.
  - Power-up behaviour.
  - Behaviour under load: `cangen` on the bus while the device scans.
- **Linux SBC variant (inference).** A Pi with two CAN interfaces (an MCP2515 HAT, or a gs_usb adapter on its OTG port, plus a CANable) can hold the device side and the fake car on one board with a wired loop.

## 5. Replaying recorded traffic

- **Log formats and tools.**
  - **candump.** `candump -l` writes a log file named after the local start date and time. Each line carries an absolute Unix-epoch timestamp ([`candump.c`][candump-src]).
  - **Vector formats.** ASC and BLF are read and written by python-can ([file I/O][pc-fileio]). `log2asc`/`asc2log` and `can.logconvert` convert between formats ([can-utils README][cu-readme]; [python-can scripts][pc-scripts]).
  - **Scapy.** `CandumpReader` reads candump logs, and an `ISOTPSession` reassembles UDS messages from captured frames ([Scapy automotive docs][scapy-auto]).
- **Replay tools.**
  - `canplayer` sends each logged frame with the logged pacing. Its options cover loops, ignoring timestamps, skipping long gaps and remapping interfaces (e.g. `vcan0=can0`). It pairs nothing and keeps no protocol state ([canplayer][canplayer-src]).
  - `can.player` does the same with gap and skip options ([python-can scripts][pc-scripts]).
- **Why raw replay fails for a request/response scan** (inference from the above and the ISO-TP mechanics in [kernel ISO-TP][k-isotp]):
  1. **The tester side is replayed too.** The commercial tool's requests in the log would collide with the device's own. Filtering them out leaves responses that no longer follow a request.
  2. **Order and timing won't match.** The device asks in its own order and at its own pace. A replayed answer can arrive before the question, or after the device has timed out.
  3. **Flow control breaks.** A recorded multi-frame response waited for the original tool's flow-control frame. Replayed, it ignores the device's flow-control frame, block size and STmin, so ISO-TP itself isn't tested.
  4. **State is lost.** Sessions, 0x78 sequences and functional-request fan-out depend on what was asked.
  5. **Coverage is limited.** Requests the commercial tool never sent have no answer.
- **What replay is still good for.**
  - Passive features: bus silence, bit-rate checks on the bench, background load.
  - Offline decoder regression: feed reassembled payloads straight to the parser.
- **Closed loop from a capture.**
  - Learn a request→response table, then serve it: Scapy `Ecu` → `supported_responses` → `EcuAnsweringMachine`, or UDSim's candump learning mode.
  - Limits: only the requests seen in the capture are answered, state is only what was seen, and timing is synthetic.

## 6. Private captures → committable fixtures

**What must not reach a fixture** (identifier names from [udsoncan helper classes][udsoncan-helpers], [OBD-II PIDs][wiki-pids] and [Scapy `kwp.py`][scapy-kwp]):

| Data | Where it appears | Handling |
|---|---|---|
| VIN | UDS 0x22 **F190**; OBD **09 02**; KWP **0x1A 0x88 / 0x90**. Possibly inside manufacturer DIDs or KWP 0x21 records (unknown until seen) | Replace with a fake VIN listed in `.vin-allowlist` |
| Serial numbers, dates, workshop codes | UDS **F18B** (ECU manufacturing date), **F18C** (ECU serial), **F198** (repair-shop code / tester serial), **F199** (programming date), **F19A**–**F19D** (calibration shop, calibration date, calibration tool, installation date) | Replace with synthetic values |
| Part, software and hardware numbers | UDS F180–F195, F197; Hyundai 0x22 F100; OBD 09 04 (CAL ID), 09 06 (CVN), 09 0A (ECU name) | Identify a model or software rather than a car. Synthetic by default (rule 2 says fixtures are synthetic) |
| Mileage and usage | OBD 01 **A6** (odometer), **21** (distance with MIL on), **31** (distance since codes cleared); the same PIDs in mode 02 freeze frames; OBD 09 08/0B in-use counters | Replace values |
| Fault snapshots, extended data | UDS 0x59 0x04 / 0x59 0x06 records. Their layout is manufacturer-defined, and CONTEXT.md says snapshots can hold mileage | Treat whole records as private. Synthesise records of the same length |
| The fault codes themselves | 0x59 0x02, KWP 0x58, OBD 43/47 | A real car's fault list is a scan report (rule 2). Keep the format (2 vs 3 bytes, status mask), synthesise the codes |
| Timestamps | candump lines (absolute epoch) and log file names (local date) | Rebase to zero; name files by scenario |
| Non-diagnostic frames | Anything that isn't a diagnostic request/response pair | Drop: their content is unknown, and the Ford buses carry live module traffic |
| Third-party data | OBDb test cases (CC BY-SA 4.0, see the [Hyundai note](hyundai-elantra-diagnostics.md)) | Don't paste into fixtures |

**A pipeline (suggestion, not a decision):**

1. Raw logs go only to `captures/private/`, which is git-ignored.
2. An offline extractor reassembles ISO-TP per address pair, using Scapy `CandumpReader` + `ISOTPSession`, can-isotp's listen mode, or `isotpsniffer`. It writes a transcript: request bytes → response bytes, with a timing class (immediate, after 0x78, none).
3. A scrubber keeps by default only **structural** bytes: service IDs, sub-functions, DIDs and PIDs requested, NRC codes, DTC format identifiers, status-availability masks, supported-PID bitmaps and lengths. It replaces every value with a synthetic one. An allowlist is safer than a denylist because manufacturer DIDs are unknown.
4. The fixture is a text file (YAML or JSON) marked `synthetic` or `scrubbed`, with no timestamps. Fake ECUs load it on the python-can virtual bus, on `vcan` and on `can0`.

**Checking it automatically:**

- **Why the current check misses this.** `scripts/check-no-vin.sh` looks for 17 VIN characters in a row in text. An OBD VIN answer is 20 bytes: a first frame `10 14 49 02 01 v1 v2 v3`, then consecutive frames `21 v4 … v10` and `22 v11 … v17` (placeholders). In a log those bytes are hex pairs split over three lines, so the regex can't match. A UDS F190 answer is split the same way.
- **An ISO-TP-aware checker**, run in CI and as a pre-commit hook in `.githooks`:
  1. Parse every fixture and any frame-level file, and reassemble ISO-TP.
  2. Decode the fields in the table above, and fail unless each value is on the allowlist (fake VINs) or is marked synthetic.
  3. Slide a 17-byte window over every reassembled payload. Where all 17 bytes are VIN characters, decode them as ASCII and apply the same regex as `check-no-vin.sh`.
  4. Fail on raw log types (`.log`, `.asc`, `.blf`, `.trc`, `.mf4`) outside an allowed fixtures folder, and on epoch-sized timestamps.

## 7. Testing the firmware off the car

### Rust on a microcontroller

- **Traits.**
  - `embedded-can` 0.4.1 defines `Frame`, `Id`, `StandardId`/`ExtendedId`, `Error`/`ErrorKind`, and blocking and non-blocking API modules. It has no async trait ([embedded-can][ecan]).
  - `embedded-hal-mock` 0.11.1 mocks embedded-hal 0.x/1.x peripherals with expectation lists and `.done()`. It doesn't mention CAN ([embedded-hal-mock][ehal-mock]). A CAN fake has to be written in-house.
- **HALs.**
  - **esp-hal 1.2.2.** The TWAI driver sits behind the `unstable` feature, and its frame type implements `embedded_can::Frame` there too ([TWAI][esp-twai]; [EspTwaiFrame][esp-twai-frame]). `TwaiMode` has Normal, SelfTest (transmit without an ACK, so one board can test itself) and ListenOnly ([TwaiMode][esp-twai-mode]).
  - **embassy-stm32 0.6.0.** It documents FDCAN ([can module][embassy-stm32-can]), with internal and external loopback and bus-monitoring modes for self-tests on the target ([OperatingMode][embassy-stm32-opmode]).
- **The host side of the same traits.** `socketcan` 4.0.0 (MIT) re-exports `embedded-can` and implements its blocking and non-blocking `Can` traits for `CanSocket`. It supports CAN FD and keeps vcan tests behind a `vcan_tests` feature ([socketcan][socketcan-docs]; [CanSocket][socketcan-cansocket]; [README][socketcan-readme]).
- **Suggested shape (inference).** A protocol core over `embedded_can::Frame` and a small transport trait, with three implementations:
  - an in-memory fake bus with fake ECUs, for unit tests;
  - `socketcan` on `vcan`, for integration tests;
  - the HAL, on the target.
- **Async and time on the host.** embassy-executor's `platform-std` runs the executor on std threads ([embassy-executor][embassy-executor]). embassy-time has a `std` driver and a `MockDriver` that tests advance by hand ([embassy-time][embassy-time]; [features][embassy-time-features]). That allows P2/P2*, 0x78 and ISO-TP timeouts to be tested without real sleeps.
- **ISO-TP in Rust.**
  - The `no_std` options found are young: `can-iso-tp` 0.3.0 (blocking and async nodes, fixed buffers without alloc; maturity and licence not stated) ([can-iso-tp][caniso]); `iso-tp` 0.1.0-alpha.5 (2023-06-05) ([iso-tp][isotp-rs]).
  - `automotive` 0.6.0 (MIT) is std/tokio and client-side ([automotive][auto-docs]). `ecu_diagnostics` targets host adapters, and its latest docs build failed ([ecu_diagnostics][ecudiag]).
  - `automotive_diag` 0.1.29 is `no_std` service and NRC definitions for UDS, KWP2000, OBD-II and DoIP, with no transport ([automotive_diag][autodiag]).
  - **Consequence (inference).** On a microcontroller, Motorphile owns its ISO-TP. It should be tested for interoperability by compiling it for the host, running it on raw CAN over `vcan`, and talking to kernel ISO-TP or Scapy as the peer.
- **On the target.**
  - `embedded-test` 0.7.2 has probe-rs flash and run each test, with a reset between tests, timeouts and Embassy support. It names RISC-V, ARM and Xtensa ([embedded-test][embedded-test]).
  - `defmt-test` 0.5.1 runs `#[test]`-style tests on the device, with `harness = false` ([defmt-test][defmt-test]; [README][defmt-test-readme]).
  - esp-hal's HIL suite runs embedded-test through probe-rs on boards attached by USB-Serial-JTAG to self-hosted Raspberry Pi runners, from a `hil.yml` workflow ([esp-hal HIL][esp-hil]). It is a template for an optional bench runner. CLAUDE.md requires approval for outside contributors on a public repository.
- **Emulators (not recommended for CI here).**
  - Renode bridges simulated CAN to a host `vcan` on Linux ([Renode CAN][renode-can]). Antmicro demonstrated it with STM32H753 FDCAN and a Zephyr ISO-TP sample ([Antmicro, 2024-11-12][antmicro-can]). Models for the STM32G4 or the ESP32 TWAI weren't confirmed.
  - Wokwi marks ESP32 TWAI as partial ([Wokwi ESP32][wokwi-esp32]). Its CI is a third-party service with a 50-minute free monthly limit ([Wokwi CI][wokwi-ci]).

### Linux single-board computer (Raspberry Pi Zero 2 W class)

- **The board and its kernel.**
  - The Zero 2 W has a quad-core 64-bit Cortex-A53, 512 MB RAM, Wi-Fi and Bluetooth 4.2, and a micro-USB OTG port. It stays in production until at least January 2030 ([Raspberry Pi][pi-zero2w]).
  - Its 64-bit kernel uses `bcm2711_defconfig` ([Pi kernel docs][pi-kernel]). On the `rpi-6.12.y` branch that config builds CAN, ISO-TP, J1939, vcan, slcan, gs_usb, MCP251x and MCP251xFD as modules ([defconfig][pi-defconfig]).
  - The `mcp2515-can0` and `mcp251xfd` overlays attach SPI CAN controllers ([overlays README][pi-overlays]).
- **What changes (inference from the above):**
  - **ISO-TP.** The kernel does it, on the device and in CI. Motorphile only tests its UDS/KWP/OBD logic and scan orchestration.
  - **CI coverage.** CI can run the **actual scanner binary** against Scapy, gallia and in-house fakes on `vcan0` and `vcan1`, including report generation (English and Arabic) and the phone-facing server. That is close to end-to-end.
  - **Builds.** `cross` builds for `aarch64-unknown-linux-gnu` in Docker and runs that target's tests under QEMU ([cross][cross]). Whether SocketCAN calls work from a QEMU user-mode binary wasn't checked. Run the vcan tests on an x86-64 build of the same source, or on the free `ubuntu-24.04-arm` runner ([GitHub-hosted runners][gh-runners]). Whether `linux-modules-extra` is available there is unconfirmed.
  - **Bench-only.** The SPI or USB CAN driver, the transceiver, bit timing, power and boot behaviour, and Wi-Fi/Bluetooth delivery of the report.

### C/C++ fallback (brief)

- **Unit tests.** Unity (MIT) for tests and CMock (MIT) for mocks generated from headers, with Ceedling as the build manager ([CMock][cmock]; [Unity][unity-api]).
- **ESP-IDF's `linux` target** is experimental. It either mocks dependencies with CMock or uses a FreeRTOS POSIX simulator. Its `driver` component is mock-only, so TWAI code would be mocked ([ESP-IDF host apps][idf-host]).
- **Zephyr `native_sim`** runs the firmware as a Linux program. It offers a CAN driver backed by Linux SocketCAN (`zephyr,native-linux-can`) and a loopback controller ([native_sim][zephyr-native]). Zephyr also has an ISO-TP subsystem ([Zephyr ISO-TP][zephyr-isotp]). Together these give an MCU build the "same code on `vcan` in CI" benefit.
- **Libraries.** iso14229 (MIT; UDS server and client; transport by isotp-c, Linux ISO-TP sockets or custom; examples for ESP32, STM32 and Zephyr; API not yet stable) ([iso14229][iso14229]). isotp-c (MIT; last push 2024-04-11) ([GitHub API][isotpc-api]).

## 8. Free GitHub runners versus the bench

- **Runner facts.**
  - Standard GitHub-hosted runners are free in public repositories. Larger runners are billed even there, and self-hosted runners are free ([GitHub billing][gh-billing]).
  - `ubuntu-latest` is a 4-vCPU, 16 GB VM with passwordless `sudo`.
  - `ubuntu-slim` (1 vCPU) runs in an unprivileged container with no low-level kernel access and a 15-minute limit.
  - arm64 Linux standard runners are listed for public repositories ([GitHub-hosted runners][gh-runners]).
  - The Ubuntu 24.04 image (20261026) runs kernel 7.0.0-1017-azure. Neither `can-utils` nor `linux-modules-extra` is preinstalled ([runner image][gh-image]).
- **Evidence that vcan works there.**
  - Scapy's CI installs `linux-modules-extra-$(uname -r)` (ignoring failure) and `can-utils`. It then dry-runs `modprobe vcan` and skips the vcan tests if that fails ([install.sh][scapy-ci-install]; [test.sh][scapy-ci-test]). Its matrix runs on `ubuntu-latest` and `ubuntu-24.04` ([workflow][scapy-ci-wf]).
  - The `automotive` crate installs `linux-modules-$(uname -r)` and, if it exists, `linux-modules-extra-$(uname -r)`. It loads `can-isotp`, or builds it from source if `modprobe` fails. It then creates `vcan0` and runs its vcan tests on `ubuntu-latest` ([linux.yml][auto-wf]; [build_can_isotp.sh][auto-isotp-sh]; [set_up_vcan.sh][auto-vcan-sh]).
  - `socketcan-rs` keeps its vcan tests out of CI ([socketcan CI][socketcan-ci]).
  - **Inference:** vcan is very likely available on `ubuntu-latest`. Kernel ISO-TP may need the extra modules package, or an out-of-tree build. The first CI job should probe and fail loudly.

| Test | Free runner (`ubuntu-latest`) | Bench |
|---|---|---|
| Decoders, encoders, report rendering (EN/AR), fault-description lookup | Yes | — |
| Protocol core against an in-memory fake bus with simulated time | Yes | — |
| Bench scripts on python-can's virtual bus | Yes | — |
| Scanner (host build, or the SBC binary) against fake ECUs on `vcan0`/`vcan1` with kernel ISO-TP | Yes, after `modprobe` (sudo) | Same fakes on `can0`/`can1` |
| Firmware ISO-TP interop against kernel ISO-TP / Scapy | Yes | On target via the CANable |
| Fixture privacy check, `check-no-vin.sh` | Yes | — |
| Cross-compile for ESP32/STM32 or aarch64 | Yes (build only) | — |
| aarch64 tests | Under QEMU via `cross`, or a free arm64 runner (open question) | On the Pi |
| Bit rates, ACK, error frames, bus-off, listen-only | No (vcan has none: inference) | Yes |
| Real CAN controller and transceiver, on-target tests (embedded-test/probe-rs) | No | Yes, or a self-hosted runner |
| K-line (ISO 9141/14230) | No | Yes |
| Real cars, compared against the reference scan | No | Parked car only (rule 3) |

CLAUDE.md's `runs-on` pattern applies to every job. If `CI_RUNS_ON` moves jobs to a self-hosted runner, that runner also needs `sudo` and the vcan/ISO-TP modules. An arm64 job wouldn't fit the single `CI_RUNS_ON` variable as written.

## 9. Recommended test strategy (outline)

**Research-derived; not a decision.** The decision belongs in `docs/adr/` once the device class and toolchain are chosen.

1. **One fake-car definition, three buses.** Write the address map, the fault lists and the NRC behaviour once, as data. Load it on python-can's virtual bus (bench scripts, in-process), on `vcan` (CI, cross-process, kernel ISO-TP) and on `can0` through a CANable (bench).
2. **Unit layer (host, CI).** Pure decode/encode and report tests, plus the protocol core on an in-memory bus with a mock clock. Cover every scenario in section 3, and the read-only tripwire in every scan test.
3. **Integration layer (vcan, CI).**
   - The scanner talks to independent fakes: in-house fakes, Scapy `EcuAnsweringMachine` (0x78, multi-ECU, UDS/KWP), and gallia `rng` ECUs with fixed seeds for robustness.
   - MCU route: the host build of the protocol core, plus ISO-TP interop tests.
   - Linux-SBC route: the real binary.
4. **Fixture layer (CI).** Scrubbed, synthetic transcripts derived from private captures become fake-car definitions. The ISO-TP-aware privacy checker gates every commit and PR.
5. **Bench layer (hardware-in-the-loop).** The device on the 12 V bench socket, against the same fakes on a CANable at 500k and 125k. Add the listen-only proof, error and bus-off cases, and load with `cangen`. On-target tests run with embedded-test/probe-rs. A self-hosted runner, as in esp-hal's HIL set-up, is optional.
6. **Car layer.** Parked-car scans compared with the commercial reference scan. Raw logs go to `captures/private/` and feed step 4.

If the device is a Linux SBC, layer 3 covers most of the product. If it is a microcontroller, layer 5 carries more weight, because the CAN driver, ISO-TP timing and the controller are all Motorphile's own code.

## Open questions

1. **Device class.** A microcontroller means Motorphile owns ISO-TP and on-target tests matter more. A Linux SBC means the kernel's ISO-TP is the same in CI and on the device. This affects the ADR.
2. **The runner kernel.** Does `ubuntu-latest`'s Azure kernel ship `vcan` and `can-isotp` in the base or the extra modules package? The first CI job settles it. Does the same hold for `ubuntu-24.04-arm`, and do SocketCAN calls work under `cross`/QEMU?
3. **Scapy with KWP and several units.** Does `EcuAnsweringMachine` work with the KWP layers on CAN? ReadDTCByStatus (0x18) has no packet class, so raw bytes would be needed. Is one answering machine per address on a shared `vcan0`, including functional 0x7DF, workable? Both are untested here.
4. **Licences of test-only tools.** Scapy (GPL-2.0-only), UDSim and Caring Caribou (GPL-3.0) and python-can (LGPL-3.0) are fine as external test dependencies, but their code shouldn't be copied into the repository (inference, not legal advice). ELM327-emulator is non-commercial. OBDb is share-alike.
5. **Hidden identifiers.** Do any manufacturer DIDs (Hyundai 0x22, KWP 0x21 records, Ford DIDs) carry the VIN, mileage or dates? This is unknown until there are captures, which is why the scrubber should be an allowlist.
6. **CANable latency.** How long does a fake ECU on a CANable take to answer, compared with the device's P2? Measure on the bench.
7. **Coordination with the bench scripts.** Should they adopt the shared fake-car data format, and a `vcan` backend besides python-can's virtual bus?

## Confidence

**Medium overall.**

- **High** for what the simulators and libraries do. That was read from their source code, READMEs and docs: Scapy's answering machine and DTC layers, the kernel ISO-TP options, python-can's formats and virtual-bus limits, can-utils' replay behaviour, and the runner facts.
- **Medium** for vcan and ISO-TP on free runners. It rests on two projects' workflows, read but not run here, and the module packaging on the runner kernel is unconfirmed.
- **Medium-low** for the Rust `no_std` ISO-TP crates' fitness (young, little documentation) and for the emulators (Renode, Wokwi).
- **The strategy outline and the fixture pipeline are inferences** built on these facts, not tested practice.

## Sources

All checked 2026-12-06. Where the fetch tool served a stored copy, its date is in brackets.

Project notes:

- Motorphile, "Which bench gear to buy" (#10), `docs/research/bench-gear.md`.
- Motorphile, "How the Hyundai Elantras expose their control units" (#5), `docs/research/hyundai-elantra-diagnostics.md`.
- Motorphile, "How the Fords expose their control units" (#6), `docs/research/ford-diagnostics.md`.

Simulators and test tools:

- Scapy, automotive documentation (2.8.0 docs). <https://scapy.readthedocs.io/en/latest/layers/automotive.html>
- Scapy, `scapy/contrib/automotive/ecu.py` (GPL-2.0-only). <https://raw.githubusercontent.com/secdev/scapy/master/scapy/contrib/automotive/ecu.py>
- Scapy, `scapy/contrib/automotive/uds.py`. <https://raw.githubusercontent.com/secdev/scapy/master/scapy/contrib/automotive/uds.py>
- Scapy, `scapy/contrib/automotive/kwp.py`. <https://raw.githubusercontent.com/secdev/scapy/master/scapy/contrib/automotive/kwp.py>
- Scapy, repository metadata (GitHub API) [2026-12-02]. <https://api.github.com/repos/secdev/scapy>; latest release. <https://api.github.com/repos/secdev/scapy/releases/latest>
- Scapy CI: `.config/ci/install.sh`, `.config/ci/test.sh`, `.github/workflows/unittests.yml`. <https://raw.githubusercontent.com/secdev/scapy/master/.config/ci/install.sh>, <https://raw.githubusercontent.com/secdev/scapy/master/.config/ci/test.sh>, <https://raw.githubusercontent.com/secdev/scapy/master/.github/workflows/unittests.yml>
- gallia, virtual ECU docs (master) <https://raw.githubusercontent.com/Fraunhofer-AISEC/gallia/master/docs/uds/virtual_ecu.md>; 1.0-maint docs [2026-10-29] <https://gallia.readthedocs.io/en/1.0-maint/virtual_ecu.html>; transports [2026-10-08] <https://raw.githubusercontent.com/Fraunhofer-AISEC/gallia/master/docs/transports.md>; docs index <https://gallia.readthedocs.io/en/latest/>; repository and latest release (GitHub API) <https://api.github.com/repos/Fraunhofer-AISEC/gallia>, <https://api.github.com/repos/Fraunhofer-AISEC/gallia/releases/latest>
- UDSim, README and repository metadata. <https://raw.githubusercontent.com/zombieCraig/UDSim/master/README.md>, <https://api.github.com/repos/zombieCraig/UDSim>
- uds-server (OpenGarages), README and metadata. <https://raw.githubusercontent.com/zombieCraig/uds-server/master/README.md>, <https://api.github.com/repos/zombieCraig/uds-server>
- uds-server-simulator (Honinb0n), README and metadata. <https://raw.githubusercontent.com/Honinb0n/uds-server-simulator/main/README.md>, <https://api.github.com/repos/Honinb0n/uds-server-simulator>
- ecu-simulator (lbenthins), README and metadata. <https://raw.githubusercontent.com/lbenthins/ecu-simulator/master/README.md>, <https://api.github.com/repos/lbenthins/ecu-simulator>
- VirtualECU (pschichtel), metadata only. <https://api.github.com/repos/pschichtel/VirtualECU>
- Caring Caribou, README [2026-09-20] <https://raw.githubusercontent.com/CaringCaribou/caringcaribou/master/README.md>; UDS module docs [2026-10-18] <https://raw.githubusercontent.com/CaringCaribou/caringcaribou/master/documentation/uds.md>; mock UDS ECU <https://raw.githubusercontent.com/CaringCaribou/caringcaribou/master/caringcaribou/tests/mock/mock_ecu_uds.py>; metadata [2026-11-20] and latest release <https://api.github.com/repos/CaringCaribou/caringcaribou>, <https://api.github.com/repos/CaringCaribou/caringcaribou/releases/latest>
- ICSim, README [2026-10-25] and metadata. <https://raw.githubusercontent.com/zombieCraig/ICSim/master/README.md>, <https://api.github.com/repos/zombieCraig/ICSim>
- ELM327-emulator, README [2026-09-24], LICENSE [2026-10-31], metadata, latest release [2026-10-29]. <https://raw.githubusercontent.com/Ircama/ELM327-emulator/master/README.md>, <https://raw.githubusercontent.com/Ircama/ELM327-emulator/master/LICENSE>, <https://api.github.com/repos/Ircama/ELM327-emulator>, <https://api.github.com/repos/Ircama/ELM327-emulator/releases/latest>
- py-uds, README, docs (5.0.0), metadata and latest release. <https://raw.githubusercontent.com/mdabrowski1990/uds/main/README.rst>, <https://uds.readthedocs.io/en/latest/>, <https://api.github.com/repos/mdabrowski1990/uds>, <https://api.github.com/repos/mdabrowski1990/uds/releases/latest>
- python-udsoncan, docs (1.26.1) <https://udsoncan.readthedocs.io/en/latest/>; client <https://udsoncan.readthedocs.io/en/latest/udsoncan/client.html>; helper classes [2026-12-04] <https://udsoncan.readthedocs.io/en/latest/udsoncan/helper_classes.html>; FAQ <https://udsoncan.readthedocs.io/en/latest/udsoncan/questions_answers.html>; metadata [2026-12-04] and latest release [2026-10-29] <https://api.github.com/repos/pylessard/python-udsoncan>, <https://api.github.com/repos/pylessard/python-udsoncan/releases/latest>
- python-can-isotp, docs (2.0.7): implementation <https://can-isotp.readthedocs.io/en/latest/isotp/implementation.html>, sockets [2026-12-06] <https://can-isotp.readthedocs.io/en/latest/isotp/socket.html>; metadata [2026-11-20] and releases <https://api.github.com/repos/pylessard/python-can-isotp>, <https://api.github.com/repos/pylessard/python-can-isotp/releases?per_page=2>
- OBD Solutions, ECUsim 2000. <https://obdsol.com/solutions/development-tools/obd-simulators/ecusim-2000/>

Linux CAN, python-can and can-utils:

- Linux kernel documentation, SocketCAN (vcan) [2026-12-06]. <https://docs.kernel.org/networking/can.html>
- Linux kernel documentation, ISO 15765-2 (ISO-TP). <https://docs.kernel.org/networking/iso15765-2.html>
- can-utils README [2026-11-14], `candump.c` [2026-10-23], `canplayer.c`, metadata [2026-10-22]. <https://raw.githubusercontent.com/linux-can/can-utils/master/README.md>, <https://raw.githubusercontent.com/linux-can/can-utils/master/candump.c>, <https://raw.githubusercontent.com/linux-can/can-utils/master/canplayer.c>, <https://api.github.com/repos/linux-can/can-utils>
- python-can 4.6.1: file I/O <https://python-can.readthedocs.io/en/stable/file_io.html>; scripts <https://python-can.readthedocs.io/en/stable/scripts.html>; virtual interface <https://python-can.readthedocs.io/en/stable/interfaces/virtual.html>; SocketCAN interface doc <https://raw.githubusercontent.com/hardbyte/python-can/main/doc/interfaces/socketcan.rst>; metadata [2026-10-22] and latest release <https://api.github.com/repos/hardbyte/python-can>, <https://api.github.com/repos/hardbyte/python-can/releases/latest>

Identifiers:

- Wikipedia, OBD-II PIDs (standard summary) [2026-09-14]. <https://en.wikipedia.org/wiki/OBD-II_PIDs>

Rust crates and tools:

- automotive 0.6.0 docs [2026-11-23] <https://docs.rs/automotive/latest/automotive/>; README <https://raw.githubusercontent.com/I-CAN-hack/automotive/main/README.md>; CI `linux.yml` <https://raw.githubusercontent.com/I-CAN-hack/automotive/main/.github/workflows/linux.yml>; `scripts/build_can_isotp.sh` <https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/build_can_isotp.sh>; `scripts/set_up_vcan.sh` <https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/set_up_vcan.sh>; `scripts/vecu_uds.py` <https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/vecu_uds.py>; `scripts/uds_ecu.py` <https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/uds_ecu.py>; `tests/common/uds_ecu.rs` <https://raw.githubusercontent.com/I-CAN-hack/automotive/main/tests/common/uds_ecu.rs>
- automotive_diag 0.1.29 [2026-11-06]. <https://docs.rs/automotive_diag/latest/automotive_diag/>
- ecu_diagnostics 0.108.0. <https://docs.rs/ecu_diagnostics/latest/ecu_diagnostics/>
- can-iso-tp 0.3.0 README. <https://docs.rs/crate/can-iso-tp/latest/source/README.md>
- iso-tp 0.1.0-alpha.5. <https://docs.rs/crate/iso-tp/latest>
- socketcan 4.0.0 [2026-11-26] <https://docs.rs/socketcan/latest/socketcan/>; `CanSocket` <https://docs.rs/socketcan/4.0.0/socketcan/socket/struct.CanSocket.html>; README <https://raw.githubusercontent.com/socketcan-rs/socketcan-rs/master/README.md>; CI [2026-11-20] <https://raw.githubusercontent.com/socketcan-rs/socketcan-rs/master/.github/workflows/ci.yml>
- embedded-hal-mock 0.11.1 [2026-11-25]. <https://docs.rs/embedded-hal-mock/latest/embedded_hal_mock/>
- embedded-can 0.4.1 [2026-11-08]. <https://docs.rs/embedded-can/latest/embedded_can/>
- esp-hal 1.2.2, TWAI [2026-10-21] <https://docs.rs/esp-hal/latest/esp_hal/twai/index.html>; `EspTwaiFrame` <https://docs.rs/esp-hal/latest/esp_hal/twai/struct.EspTwaiFrame.html>; `TwaiMode` <https://docs.rs/esp-hal/latest/esp_hal/twai/enum.TwaiMode.html>
- embassy-stm32 0.6.0, `can` <https://docs.rs/embassy-stm32/latest/embassy_stm32/can/index.html>; `OperatingMode` <https://docs.rs/embassy-stm32/latest/embassy_stm32/can/enum.OperatingMode.html>
- embassy-time [2026-10-14] <https://docs.rs/embassy-time/latest/embassy_time/>; features (0.5.1) [2026-09-17] <https://docs.rs/crate/embassy-time/latest/features>
- embassy-executor 0.10.0 [2026-12-03]. <https://docs.rs/embassy-executor/latest/embassy_executor/>
- embedded-test 0.7.2 [2026-10-26]. <https://docs.rs/embedded-test/latest/embedded_test/>
- defmt-test 0.5.1 <https://docs.rs/defmt-test/latest/defmt_test/>; README [2026-09-17] <https://raw.githubusercontent.com/knurling-rs/defmt/main/firmware/defmt-test/README.md>
- esp-hal, HIL test README [2026-09-17]. <https://raw.githubusercontent.com/esp-rs/esp-hal/main/hil-test/README.md>
- cross README [2026-12-04]. <https://raw.githubusercontent.com/cross-rs/cross/main/README.md>

Emulators:

- Renode, CAN host integration. <https://renode.readthedocs.io/en/latest/host-integration/can.html>
- Antmicro, "Demonstrating CAN support in Renode with SocketCAN and Wireshark", 2024-11-12. <https://antmicro.com/blog/2024/11/demonstrating-can-support-in-renode>
- Wokwi, ESP32 simulation [2026-12-06] <https://docs.wokwi.com/guides/esp32>; Wokwi CI getting started [2026-12-06] <https://docs.wokwi.com/wokwi-ci/getting-started>

C/C++:

- CMock README. <https://raw.githubusercontent.com/ThrowTheSwitch/CMock/master/README.md>
- Unity, metadata [2026-11-02]. <https://api.github.com/repos/ThrowTheSwitch/Unity>
- Espressif, ESP-IDF v6.1.1, Running applications on host. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/host-apps.html>
- Zephyr, `native_sim` board. <https://docs.zephyrproject.org/latest/boards/native/native_sim/doc/index.html>
- Zephyr, ISO-TP [2026-12-05]. <https://docs.zephyrproject.org/latest/services/connectivity/canbus/isotp.html>
- iso14229 README [2026-12-02]. <https://raw.githubusercontent.com/driftregion/iso14229/main/README.md>
- isotp-c, metadata [2026-09-27]. <https://api.github.com/repos/lishen2/isotp-c>

Raspberry Pi:

- Raspberry Pi Zero 2 W product page [2026-12-06]. <https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/>
- Raspberry Pi documentation, The Linux kernel [2026-12-06]. <https://www.raspberrypi.com/documentation/computers/linux_kernel.html>
- raspberrypi/linux `rpi-6.12.y`, `arch/arm64/configs/bcm2711_defconfig`. <https://raw.githubusercontent.com/raspberrypi/linux/rpi-6.12.y/arch/arm64/configs/bcm2711_defconfig>
- raspberrypi/firmware, `boot/overlays/README` [2026-12-06]. <https://raw.githubusercontent.com/raspberrypi/firmware/master/boot/overlays/README>

GitHub Actions:

- GitHub Docs, GitHub-hosted runners reference [2026-10-31]. <https://docs.github.com/en/actions/reference/runners/github-hosted-runners>
- GitHub Docs, GitHub-hosted runners concepts [2026-12-02]. <https://docs.github.com/en/actions/concepts/runners/github-hosted-runners>
- GitHub Docs, GitHub Actions billing [2026-12-04]. <https://docs.github.com/en/billing/concepts/product-billing/github-actions>
- actions/runner-images, Ubuntu 24.04 image README (20261026) [2026-11-01]. <https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2404-Readme.md>

Leads (not sources):

- GitHub community discussion on matching `linux-modules-extra` to the runner kernel (about l2tp, not CAN). <https://github.com/orgs/community/discussions/63910>

[scapy-auto]: https://scapy.readthedocs.io/en/latest/layers/automotive.html
[scapy-ecu]: https://raw.githubusercontent.com/secdev/scapy/master/scapy/contrib/automotive/ecu.py
[scapy-uds]: https://raw.githubusercontent.com/secdev/scapy/master/scapy/contrib/automotive/uds.py
[scapy-kwp]: https://raw.githubusercontent.com/secdev/scapy/master/scapy/contrib/automotive/kwp.py
[scapy-ci-install]: https://raw.githubusercontent.com/secdev/scapy/master/.config/ci/install.sh
[scapy-ci-test]: https://raw.githubusercontent.com/secdev/scapy/master/.config/ci/test.sh
[scapy-ci-wf]: https://raw.githubusercontent.com/secdev/scapy/master/.github/workflows/unittests.yml
[gallia-vecu]: https://raw.githubusercontent.com/Fraunhofer-AISEC/gallia/master/docs/uds/virtual_ecu.md
[gallia-vecu-10]: https://gallia.readthedocs.io/en/1.0-maint/virtual_ecu.html
[gallia-transports]: https://raw.githubusercontent.com/Fraunhofer-AISEC/gallia/master/docs/transports.md
[gallia-docs]: https://gallia.readthedocs.io/en/latest/
[udsim-readme]: https://raw.githubusercontent.com/zombieCraig/UDSim/master/README.md
[udsim-api]: https://api.github.com/repos/zombieCraig/UDSim
[udsserver-readme]: https://raw.githubusercontent.com/zombieCraig/uds-server/master/README.md
[udsserver-api]: https://api.github.com/repos/zombieCraig/uds-server
[honin-readme]: https://raw.githubusercontent.com/Honinb0n/uds-server-simulator/main/README.md
[honin-api]: https://api.github.com/repos/Honinb0n/uds-server-simulator
[lbenthins-readme]: https://raw.githubusercontent.com/lbenthins/ecu-simulator/master/README.md
[lbenthins-api]: https://api.github.com/repos/lbenthins/ecu-simulator
[vecu-scala-api]: https://api.github.com/repos/pschichtel/VirtualECU
[cc-uds]: https://raw.githubusercontent.com/CaringCaribou/caringcaribou/master/documentation/uds.md
[cc-mock]: https://raw.githubusercontent.com/CaringCaribou/caringcaribou/master/caringcaribou/tests/mock/mock_ecu_uds.py
[icsim-readme]: https://raw.githubusercontent.com/zombieCraig/ICSim/master/README.md
[elm-readme]: https://raw.githubusercontent.com/Ircama/ELM327-emulator/master/README.md
[elm-license]: https://raw.githubusercontent.com/Ircama/ELM327-emulator/master/LICENSE
[udsoncan-docs]: https://udsoncan.readthedocs.io/en/latest/
[udsoncan-client]: https://udsoncan.readthedocs.io/en/latest/udsoncan/client.html
[udsoncan-helpers]: https://udsoncan.readthedocs.io/en/latest/udsoncan/helper_classes.html
[udsoncan-qa]: https://udsoncan.readthedocs.io/en/latest/udsoncan/questions_answers.html
[isotp-impl]: https://can-isotp.readthedocs.io/en/latest/isotp/implementation.html
[isotp-sock]: https://can-isotp.readthedocs.io/en/latest/isotp/socket.html
[ecusim2000]: https://obdsol.com/solutions/development-tools/obd-simulators/ecusim-2000/
[k-can]: https://docs.kernel.org/networking/can.html
[k-isotp]: https://docs.kernel.org/networking/iso15765-2.html
[cu-readme]: https://raw.githubusercontent.com/linux-can/can-utils/master/README.md
[candump-src]: https://raw.githubusercontent.com/linux-can/can-utils/master/candump.c
[canplayer-src]: https://raw.githubusercontent.com/linux-can/can-utils/master/canplayer.c
[pc-fileio]: https://python-can.readthedocs.io/en/stable/file_io.html
[pc-scripts]: https://python-can.readthedocs.io/en/stable/scripts.html
[pc-virtual]: https://python-can.readthedocs.io/en/stable/interfaces/virtual.html
[wiki-pids]: https://en.wikipedia.org/wiki/OBD-II_PIDs
[auto-docs]: https://docs.rs/automotive/latest/automotive/
[auto-wf]: https://raw.githubusercontent.com/I-CAN-hack/automotive/main/.github/workflows/linux.yml
[auto-isotp-sh]: https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/build_can_isotp.sh
[auto-vcan-sh]: https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/set_up_vcan.sh
[auto-vecu]: https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/vecu_uds.py
[auto-udsecu]: https://raw.githubusercontent.com/I-CAN-hack/automotive/main/scripts/uds_ecu.py
[auto-ecu-rs]: https://raw.githubusercontent.com/I-CAN-hack/automotive/main/tests/common/uds_ecu.rs
[autodiag]: https://docs.rs/automotive_diag/latest/automotive_diag/
[ecudiag]: https://docs.rs/ecu_diagnostics/latest/ecu_diagnostics/
[caniso]: https://docs.rs/crate/can-iso-tp/latest/source/README.md
[isotp-rs]: https://docs.rs/crate/iso-tp/latest
[socketcan-docs]: https://docs.rs/socketcan/latest/socketcan/
[socketcan-cansocket]: https://docs.rs/socketcan/4.0.0/socketcan/socket/struct.CanSocket.html
[socketcan-readme]: https://raw.githubusercontent.com/socketcan-rs/socketcan-rs/master/README.md
[socketcan-ci]: https://raw.githubusercontent.com/socketcan-rs/socketcan-rs/master/.github/workflows/ci.yml
[ehal-mock]: https://docs.rs/embedded-hal-mock/latest/embedded_hal_mock/
[ecan]: https://docs.rs/embedded-can/latest/embedded_can/
[esp-twai]: https://docs.rs/esp-hal/latest/esp_hal/twai/index.html
[esp-twai-frame]: https://docs.rs/esp-hal/latest/esp_hal/twai/struct.EspTwaiFrame.html
[esp-twai-mode]: https://docs.rs/esp-hal/latest/esp_hal/twai/enum.TwaiMode.html
[embassy-stm32-can]: https://docs.rs/embassy-stm32/latest/embassy_stm32/can/index.html
[embassy-stm32-opmode]: https://docs.rs/embassy-stm32/latest/embassy_stm32/can/enum.OperatingMode.html
[embassy-time]: https://docs.rs/embassy-time/latest/embassy_time/
[embassy-time-features]: https://docs.rs/crate/embassy-time/latest/features
[embassy-executor]: https://docs.rs/embassy-executor/latest/embassy_executor/
[embedded-test]: https://docs.rs/embedded-test/latest/embedded_test/
[defmt-test]: https://docs.rs/defmt-test/latest/defmt_test/
[defmt-test-readme]: https://raw.githubusercontent.com/knurling-rs/defmt/main/firmware/defmt-test/README.md
[esp-hil]: https://raw.githubusercontent.com/esp-rs/esp-hal/main/hil-test/README.md
[cross]: https://raw.githubusercontent.com/cross-rs/cross/main/README.md
[renode-can]: https://renode.readthedocs.io/en/latest/host-integration/can.html
[antmicro-can]: https://antmicro.com/blog/2024/11/demonstrating-can-support-in-renode
[wokwi-esp32]: https://docs.wokwi.com/guides/esp32
[wokwi-ci]: https://docs.wokwi.com/wokwi-ci/getting-started
[cmock]: https://raw.githubusercontent.com/ThrowTheSwitch/CMock/master/README.md
[unity-api]: https://api.github.com/repos/ThrowTheSwitch/Unity
[idf-host]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/host-apps.html
[zephyr-native]: https://docs.zephyrproject.org/latest/boards/native/native_sim/doc/index.html
[zephyr-isotp]: https://docs.zephyrproject.org/latest/services/connectivity/canbus/isotp.html
[iso14229]: https://raw.githubusercontent.com/driftregion/iso14229/main/README.md
[isotpc-api]: https://api.github.com/repos/lishen2/isotp-c
[pi-zero2w]: https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/
[pi-kernel]: https://www.raspberrypi.com/documentation/computers/linux_kernel.html
[pi-defconfig]: https://raw.githubusercontent.com/raspberrypi/linux/rpi-6.12.y/arch/arm64/configs/bcm2711_defconfig
[pi-overlays]: https://raw.githubusercontent.com/raspberrypi/firmware/master/boot/overlays/README
[gh-runners]: https://docs.github.com/en/actions/reference/runners/github-hosted-runners
[gh-billing]: https://docs.github.com/en/billing/concepts/product-billing/github-actions
[gh-image]: https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2404-Readme.md
