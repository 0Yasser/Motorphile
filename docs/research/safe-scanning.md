# How to scan a car safely: request timing, bus load and unresponsive control units

Ticket: How to scan a car safely: request timing, bus load and unresponsive control units (#29)

**Question.** What does a safe, read-only Level 2 scan look like on the four supported cars, parked with the ignition on or the engine idling? The cars are the Hyundai Elantra 2015 (GCC; KWP2000 on CAN on some units), the Hyundai Elantra 2025 (China; UDS), the Ford Fusion 2012 and the Ford Expedition 2009 (GCC; HS-CAN at 500 kbit/s on pins 6/14, MS-CAN at 125 kbit/s on pins 3/11; UDS with mixed fault-code formats). The note covers:
- request timing and pacing: ISO-TP flow control, UDS P2/P2*, KWP2000-on-CAN and OBD-II timing, and the gap between requests;
- functional (0x7DF) versus physical addressing;
- how much load a scan may add to HS-CAN and MS-CAN;
- slow, busy or silent control units, and when to give up;
- sessions and TesterPresent;
- sleeping units, wake-up and battery drain;
- what changes with the engine running.

**Research only: nothing here is built yet.** All sources were checked on 2026-12-06. Git sources are pinned to the commit read. Where the fetch tool served a stored copy, the Sources list gives the copy's date if one was shown. No data from a real car is in this note. The numbers in section 9 are defaults derived from the sources and from arithmetic shown here. They are not a decision; that goes in `docs/adr/`.

Labels used below: **inference** (follows from the cited sources but no source says it), **arithmetic** (my own calculation from cited figures), **engineering default** (a number I chose, with the reason given, to be checked on the bench).

## Short answer

- **A read-only scan can still hurt a car in three ways.**
  1. It sends a request that changes something (CLAUDE.md rule 3).
  2. It disturbs the bus itself: a wrong bit rate, error frames, a frame on an ID a control unit already uses, classic frames on a CAN FD bus, or long bursts.
  3. Side effects of being there: it keeps units awake, drains the battery, or leaves a unit waiting mid-transfer.

  The rules in section 9 cover all three.
- **The timing standards agree with each other.**
  - A control unit must start answering within **50 ms** (P2). If it needs longer, it sends "response pending" (NRC 0x78) and then has up to **5,000 ms** (P2*) per pending ([ISO 15031-5][iso15031-5]; [ISO 15765-3][iso15765-3]; [py-uds][pyuds-time]).
  - Real tools wait longer than 50 ms before giving up: 100 ms in openpilot, about 200 ms in the ELM327 and caringcaribou, and 1 s in udsoncan and NI's toolkit (section 2).
  - Suggested defaults: wait 200 ms for a first answer, 5.5 s after each 0x78, and accept at most five pendings per request.
- **ISO-TP flow control.**
  - For OBD-II, ISO 15765-4 requires the tester to answer every First Frame with one flow control frame carrying block size 0 and STmin 0. The flow control must go out within 25 ms ([ISO 15765-4][iso15765-4], Tables 6–7).
  - For enhanced (manufacturer) reads, a 10 ms STmin, as openpilot uses ([opendbc][odbc-ipq]), caps how hard a long answer hits the bus.
  - Every request a read-only scan needs fits in one CAN frame. Functional addressing can only carry single-frame messages: Linux refuses a longer one ([Linux `isotp.c`][k-isotp-c]).
- **Addressing.** Use physical addressing for every Level 2 read, and the functional ID 0x7DF only for the standard OBD-II requests of Level 1.
  - Under functional addressing, units stay silent instead of sending "not supported" codes (0x11, 0x12, 0x31, 0x7E, 0x7F) ([py-uds addressing][pyuds-addr]; [AUTOSAR DCM][autosar-dcm] §7.5.2.3). So silence on 0x7DF proves nothing.
  - A functional request also makes every unit answer at once.
- **Bus load.**
  - CAN in Automation's rule of thumb is an average load of at most 50 % ([CiA][cia-design]).
  - A 2007 CAN timing paper says 30–40 % was typical in cars before formal timing analysis ([Davis et al.][davis07]).
  - **No measured figure exists for these four cars**, so measure it on the bench with `canbusload`.
  - A worst-case 8-byte frame takes 0.27 ms at 500 kbit/s and 1.08 ms at 125 kbit/s ([Davis et al.][davis07]; arithmetic).
  - With the pacing below, the scan adds at most about 3 % to HS-CAN and about 4–5 % to MS-CAN (arithmetic, section 4): one request at a time per bus, a gap of at least 20 ms (HS-CAN) or 50 ms (MS-CAN) after each answer, and STmin 10 ms.
- **The default session is enough for the standard reads.**
  - All legislated OBD runs in the default session ([ISO 15765-4][iso15765-4] clause 5).
  - KWP2000's standard session must support reading fault codes by status, 0x18 ([SSF 14230-3][ssf14230-3] Table 4.3).
  - openpilot reads Hyundai and Ford identification data without any session change ([opendbc Hyundai][odbc-hy-fw]; [opendbc Ford][odbc-ford-fw]).
  - For UDS 0x19 on these particular Hyundais and Fords, no free source settles the question. The bench must.
  - No periodic TesterPresent is needed in the default session.
- **When to give up on a unit.**
  - busyRepeatRequest (0x21): retry after at least 200 ms, with at most 6 tries in all. ISO 15765-4 uses the same delay and limit in its start-up check.
  - Silence: one retry, then record "no answer".
  - "Not supported" codes: try the other protocol's read, never a session change.
  - Condition codes (0x22, 0x83 engineIsRunning, 0x88 vehicleSpeedTooHigh …): record them and move on.
- **Engine running.**
  - Reading is designed to work with the engine running. US emissions inspections read the warning-lamp status and fault codes with the key on and the engine running ([40 CFR 85.2222][cfr85]).
  - What must never run is rule 3's list. Published research stopped a Ford engine with a diagnostic routine at any speed ([Miller & Valasek][mv13]). openpilot's request that silences the radar (0x28) disables automatic emergency braking ([opendbc `disable_ecu.py`][odbc-disable]).
- **Power.**
  - Any frame will very likely wake sleeping units' transceivers (inference from [NXP TJA1043][tja1043]). So transmit only while the bus is already awake, go silent after the scan, and keep the device's sleep current at or below 2 mA ([STN21xx][stn]).
  - Hyundai says not to leave the ignition ON with the engine stopped ([Hyundai owner's manual][hy-om]).
  - Target at most 60 s per scan and stop at 3 minutes with the engine off (engineering default).
- **New finding for the 2015 Elantra's address sweep.** openpilot's 2015 Hyundai C-CAN database defines **0x7C0 as `CAL_SAS11`**, a message from the ESC to the steering-angle sensor ([`hyundai_2015_ccan.dbc`][odbc-hy-ccan]). The sweep of 0x700–0x7EF planned in the [Hyundai note](hyundai-elantra-diagnostics.md) would transmit on it. Sweeps must skip it, and every ID seen in normal traffic.

## 1. What "safe" covers here

The [bench-gear note](bench-gear.md) already sets the basic practice: listen-only first, no termination, an allowlist of read services, and parked cars only. This note adds the protocol side. Four sources of harm are in scope:

| Hazard | Example | Covered in |
|---|---|---|
| A request that changes the car | Clear codes, reset, a routine, communication control, a session change that unlocks those | §6, §8, rule 3 |
| Disturbing the bus electrically or logically | Wrong bit rate; error frames; same-ID collision; classic controller on CAN FD; bursts | §4.4 |
| Misreading the car | Taking silence or "not supported" as "no faults"; giving up too early on a slow unit | §5 |
| Side effects of being connected | Waking or keeping units awake; battery drain; units left waiting for flow control | §2.1, §7 |

## 2. Request timing and pacing

### 2.1 ISO-TP (ISO 15765-2) flow control and timers

A request or answer longer than one CAN frame is split into a First Frame, then Consecutive Frames. The receiver paces the sender with a Flow Control frame, which carries a block size (BS: frames before the next flow control, 0 = no limit) and STmin (the minimum gap between consecutive frames). STmin 0x00–0x7F means 0–127 ms, and 0xF1–0xF9 means 100–900 µs ([kernel ISO-TP docs][k-isotp-doc]).

| Parameter | Meaning | General ISO 15765-2 | OBD-II (ISO 15765-4) | What real stacks use |
|---|---|---|---|---|
| N_As / N_Ar | Time to get one frame onto the bus | Timeout 1,000 ms ([py-uds][pyuds-perf]) | 25 ms ([ISO 15765-4][iso15765-4] Table 6) | Linux adds a 50 µs gap per frame by default (`frame_txtime`, its N_As) ([Linux `isotp.h`][k-isotp-h]) |
| N_Bs | Sender waits for flow control | 1,000 ms | 75 ms | Linux 1 s ([`isotp.c`][k-isotp-c]); can-isotp 1,000 ms ([can-isotp][canisotp]); NI 250 ms ([NI][ni-prop]) |
| N_Br (+ N_Ar) | Receiver must send flow control within | below 0.9 × N_Bs timeout | **below 25 ms** | — |
| N_Cs (+ N_As) | Sender's gap to next consecutive frame | below 0.9 × N_Cr timeout | below 50 ms | — |
| N_Cr | Receiver waits for next consecutive frame | 1,000 ms | 150 ms | Linux 1 s; can-isotp 1,000 ms; NI 250 ms |
| Block size sent by the tester | | free | **0** | Linux 0; NI 0; openpilot 0 ([opendbc `uds.py`][odbc-uds-fc]); can-isotp's default is 8 |
| STmin sent by the tester | | free | **0** | Linux 0; can-isotp 0; NI 5 ms; openpilot 10 ms ([opendbc][odbc-ipq]) |
| Wait frames sent by the tester | | allowed | **none** (N_WFTmax 0) | Linux sends none ([`isotp.c`][k-isotp-c] header); can-isotp `wftmax` 0; NI accepts up to 10 from the other side |
| Frame length and padding | | | **DLC always 8**; receivers ignore frames with DLC below 8; padding content undefined ([ISO 15765-4][iso15765-4] clause 7) | Linux pads with 0xCC to limit bit stuffing ([`isotp.h`][k-isotp-h]); openpilot pads with 0x00 ([opendbc][odbc-tp]); NI pads with 0xFF |

Points that matter for a scan:

- **The tester must send flow control fast.** On OBD-II the tester has under 25 ms from a First Frame to its flow control. Each control unit gives up after 75 ms ([ISO 15765-4][iso15765-4] Table 6). For enhanced reads the general budget is about 900 ms ([py-uds][pyuds-perf]). Inference: the flow control belongs in the CAN driver or an interrupt handler, not in a slow application loop.
- **Answer every First Frame the scan triggers.** openpilot's VIN query notes that, after a functional request, the tester should ideally answer every unit that starts a multi-frame reply, so as not to leave a unit "in a temporary bad state" ([opendbc `vin.py`][odbc-vin]).
- **Functional requests are single-frame only.** Linux rejects a functional (`SF_BROADCAST`) message that does not fit one frame ([`isotp.c` L986–991][k-isotp-c-sf]). Every request on the read-only allowlist is 2 to 4 bytes (for example `19 02 FF`, `22 F1 00`, `18 02 FF 00`, `01 00`), so the scan never needs a multi-frame request. Inference: make "single frame only" a rule. The tester then never depends on a unit's flow control.
- **OBD-II testers handle up to eight units in parallel.** At most eight emissions-related units answer 0x7DF, on 0x7E8–0x7EF. The tester must receive segmented answers from all eight at once and send one flow control per segmented transfer ([ISO 15765-4][iso15765-4] §6.3.2, Table 7).

### 2.2 UDS timing (application and session layer)

| Parameter | Value | Source |
|---|---|---|
| P2Server_max: unit starts its answer (or sends 0x78) | 50 ms | [ISO 15765-3][iso15765-3] Table 2; [py-uds][pyuds-time] |
| P2*Server_max: after each 0x78 | 5,000 ms | same |
| P2Client: tester's first timeout | P2Server_max + ΔP2, where ΔP2 covers network delays plus a safety margin (the standard's example: 50 % of the worst case) | [ISO 15765-3][iso15765-3] |
| P2*Client: tester's timeout after 0x78 | P2*Server_max + ΔP2 | same |
| Spacing of repeated 0x78 | half of P2*Server_max, ±20 % of P2*Server_max | [ISO 15765-3][iso15765-3], Table 2 footnote c |
| P3Client: tester waits after a request that expects no answer | at least P2Server_max | [ISO 15765-3][iso15765-3]; [py-uds][pyuds-time] |
| S3Client: TesterPresent period, only to keep a non-default session | 2,000 ms recommended (4,000 ms limit in ISO 15765-3) | [ISO 15765-3][iso15765-3] Table 3; [py-uds][pyuds-time] |
| S3Server: unit falls back to the default session after this much silence | 5,000 ms | [ISO 15765-3][iso15765-3] Table 3; [AUTOSAR DCM][autosar-dcm] SWS_Dcm_01679, SWS_Dcm_01670 |

ISO 15765-3:2004 is withdrawn and was revised as ISO 14229-3:2012 ([iTeh catalogue][iso15765-3-cat]). py-uds' summary of current ISO 14229 gives the same 50 ms, 5,000 ms, 2,000 ms and 5,000 ms ([py-uds][pyuds-time]).

The same numbers show up in real units and tools:
- openpilot expects units to answer a default-session request with the bytes `50 01 00 32 01 F4` ([opendbc `fw_query_definitions.py`][odbc-fwq]). udsoncan decodes those last four bytes as P2 = 0x0032 ms = 50 ms and P2* = 0x01F4 × 10 ms = 5,000 ms ([udsoncan `DiagnosticSessionControl.py`][uds-dsc]).

What tools actually wait:

| Tool | First answer | After 0x78 | Limit on 0x78 |
|---|---|---|---|
| openpilot / opendbc | 0.1 s per firmware query ([`fw_versions.py`][odbc-fwv]) | 10 s ([`isotp_parallel_query.py`][odbc-ipq-78]) | none |
| ELM327 | about 200 ms default (`AT ST` 32 hex × 4 ms), reused while more answers arrive ([ELM327][elm]) | switches to 5 s ([ELM327][elm]) | not stated |
| caringcaribou | 0.2 s in its service scan ([caringcaribou][cc-uds]) | — | — |
| udsoncan 1.26.1 | 1 s (`p2_timeout`), 5 s overall (`request_timeout`) ([udsoncan client][uds-client]; [`configs.py`][uds-configs]) | 5 s (`p2_star_timeout`) | overall timeout still applies |
| NI Automotive Diagnostic Command Set | 1,000 ms ([NI][ni-prop]) | 1,000 ms | **5** (default "Max RspPending Count") |
| AUTOSAR (unit side) | — | — | optional per unit; unlimited if not configured ([AUTOSAR DCM][autosar-dcm] SWS_Dcm_01567) |

### 2.3 KWP2000 on CAN (2015 Elantra) and on K-line

- **No Hyundai timing document was found.** KWP2000 on CAN runs over ISO-TP like UDS. ISO 15031-5 gives P2CAN at most 50 ms and P2*CAN at most 5,000 ms for any OBD-II service over ISO 15765-4 ([ISO 15031-5][iso15031-5] §5.2.2.6). Inference: use the same CAN values for the MD's KWP2000 units, and measure them on the bench.
- **KWP2000 response codes behave like UDS ones** ([SSF 14230-3][ssf14230-3] §4.4):
  - 0x21 busy-repeatRequest: the tester repeats the request, ideally within the P3 window.
  - 0x22 conditionsNotCorrect.
  - 0x23 routineNotComplete.
  - 0x78 response pending. On K-line, 0x78 stretches P2max to P3max, and the tester stops sending TesterPresent meanwhile.
- **K-line timing, only if the MD's body units turn out to be on pin 7.** ISO 15031-5 gives P2 = 25–50 ms and P3 = 55–5,000 ms, where P3 is the gap from the end of an answer to the next request ([ISO 15031-5][iso15031-5] Tables 2–3). The ISO 14230-2 draft gives the defaults:
  - P1 (unit's gap between bytes): 0–20 ms.
  - P4 (tester's gap between bytes): 5–20 ms.
  - Fast initialisation: 25 ms low, then the first byte 50 ms after the falling edge (`TiniL`, `TWuP`).
  - Idle before the first initialisation: at least 300 ms (`W5`).

  ([ISO/DIS 14230-2][iso14230-2] Tables 1 and 7.)
- **A K-line link drops after P3max without traffic.** The tester sends TesterPresent (0x3E) just before P3max runs out ([SSF 14230-3][ssf14230-3] §6.4). On K-line, the open link is the session.

### 2.4 OBD-II functional requests (Level 1)

- **All first answers within 50 ms, gateways included.** Within P2CAN (at most 50 ms), the tester must receive every single-frame answer and every First Frame, including answers routed through a gateway ([ISO 15031-5][iso15031-5] §5.2.2.6). 0x78 is not allowed as an answer to service 01.
- **When a functional request is finished.** ISO 15765-4's start-up check treats a functional request as finished only when every multi-frame answer that has started is complete and P2CAN has expired ([ISO 15765-4][iso15765-4] §4.2.2).
- **ELM327 behaviour.** It waits for further answers with the same timer (about 200 ms by default). An extra digit after the request (for example `01 00 2`) ends the wait after that many answers ([ELM327][elm]).

### 2.5 The gap between requests

- **On CAN there is no minimum gap after an answer.** P3Client applies only to requests that expect no answer ([ISO 15765-3][iso15765-3]; [py-uds][pyuds-time]). On K-line, P3min is 55 ms ([ISO 15031-5][iso15031-5]).
- **Tools add a small gap anyway.** caringcaribou's address discovery waits 10 ms between requests ([caringcaribou][cc-uds-delay]). openpilot asks units for a 10 ms gap between consecutive frames ([opendbc][odbc-ipq]).
- **Never send a second request to a unit that is still busy.** In AUTOSAR, a second request on the same connection while one is in progress is dropped **without any answer** (SWS_Dcm_01678). A request from a second tester gets 0x21 busyRepeatRequest or nothing, depending on configuration (SWS_Dcm_00727, SWS_Dcm_00729) ([AUTOSAR DCM][autosar-dcm]). So an overlapping request looks like a silent unit. ISO 15765-3 likewise sends a physical TesterPresent only when no other request is pending ([ISO 15765-3][iso15765-3] Table 4).
- **Section 9 suggests longer gaps than the tools use:** at least 20 ms on HS-CAN and at least 50 ms on MS-CAN. Those gaps come from the bus-load budget in section 4, not from a standard.

## 3. Functional (0x7DF) versus physical addressing

**When functional is right: Level 1 only.** The standard OBD-II services (01, 02, 03, 07, 09, 0A) are designed to be broadcast on 0x7DF. Up to eight emissions-related units answer on 0x7E8–0x7EF, and all of them run in the default session ([ISO 15765-4][iso15765-4] §5, §6.3.2). On the Fords, that means HS-CAN only: MS-CAN carries no OBD-II.

**Why not broadcast UDS (or KWP2000) for Level 2:**

1. **Silence means nothing.** For a functional request, a unit stays silent when it doesn't support the service or sub-function, where a physical request would get 0x11, 0x12, 0x31, 0x7E or 0x7F ([py-uds addressing][pyuds-addr]; [AUTOSAR DCM][autosar-dcm] §7.5.2.3). A scan would then report a unit as absent when it is only not supporting that request.
2. **Every unit answers at once.** The tester must send flow control to each multi-frame answer within its N_Br budget, or units abort or wait ([ISO 15765-4][iso15765-4] Table 6; [opendbc `vin.py`][odbc-vin]). A fault-code list from many units at once is also the largest burst a scan can cause.
3. **Answers can come from outside 0x7E8–0x7EF.** Units that aren't emissions-related have their own IDs. openpilot's functional handling only accepts answers on 0x7E8–0x7EF for 0x7DF ([opendbc `uds.py`][odbc-uds-func]). Its address discovery uses physical requests to every ID instead ([opendbc `ecu_addrs.py`][odbc-ecuaddrs]).
4. **A mistake reaches every unit at once.** Inference: a state-changing request sent functionally changes every unit that accepts it. The allowlist must therefore apply to functional requests exactly as to physical ones.
5. **Functional TesterPresent with the suppress bit (`3E 80`) is how testers keep several units in a non-default session** ([ISO 15765-3][iso15765-3] Tables 3–4; [AUTOSAR DCM][autosar-dcm] glossary). caringcaribou's TesterPresent mode keeps an "unlocked" unit unlocked for as long as it runs ([caringcaribou][cc-uds-tp]). A scan has no reason to send it. Inference: if another tool had left a unit in a non-default session, the scan's TesterPresent would keep it there.

**Physical addressing** reaches one unit. That unit sends its "not supported" codes, multi-frame works in both directions, and only one peer is involved in flow control ([py-uds addressing][pyuds-addr]). Use it for every Level 2 read.

**Discovery (bench only, section 9).**
- openpilot sends TesterPresent to all 256 IDs 0x700–0x7FF in one burst and listens for 1 s, or 0.1 s inside its firmware query ([opendbc `ecu_addrs.py`][odbc-ecuaddrs]; [`fw_versions.py`][odbc-fwv]). Arithmetic: 256 worst-case frames take about 69 ms of bus time at 500 kbit/s and about 276 ms at 125 kbit/s.
- caringcaribou sends a default-session request every 10 ms and checks each hit by resending ([caringcaribou][cc-uds-delay]).
- Spaced requests are gentler; section 9 uses them.

## 4. Bus load

### 4.1 How long a frame takes

A classic CAN data frame with an 11-bit ID and `s` data bytes is at most `55 + 10·s` bits long with worst-case bit stuffing, so 135 bits for 8 bytes ([Davis et al.][davis07]). The same formula without its stuffing term gives 111 bits (arithmetic).

| | 500 kbit/s (HS-CAN, Hyundai C-CAN) | 125 kbit/s (Ford MS-CAN) |
|---|---|---|
| Bit time | 2 µs | 8 µs |
| 8-byte frame, no stuffing (111 bits) | 0.222 ms | 0.888 ms |
| 8-byte frame, worst-case stuffing (135 bits) | 0.27 ms | 1.08 ms (stated by [Davis et al.][davis07]) |
| Worst-case frames per second at 100 % load | about 3,700 | about 925 |
| 1 % of the bus | about 37 frames/s | about 9 frames/s |

All but one value are arithmetic.

### 4.2 Existing load on the car

- **Rule of thumb.** CiA: keep the average bus load at or below 50 %; short peaks above that are acceptable ([CiA][cia-design]).
- **Typical figures.** Davis et al. write that before formal timing analysis, 30–40 % utilisation was typical in cars, and that analysis can allow about 80 % ([Davis et al.][davis07]).
- **These cars.** Miller and Valasek saw a typical Ford Escape 2010 message repeat about 14–28 times a second, with frames every few milliseconds. They give no total load ([Miller & Valasek][mv13]). **No measured bus load was found for any of the four supported cars.** It has to be measured: can-utils' `canbusload` reports load per interface, with an exact bit-stuffing option `-e` ([can-utils `canbusload.c`][canbusload]).
- **Priority protects most traffic.**
  - A frame waiting to go can be blocked by at most one lower-priority frame already on the bus ([Davis et al.][davis07]). That is 0.27 ms at 500 kbit/s and 1.08 ms at 125 kbit/s (arithmetic).
  - Diagnostic IDs 0x7xx are near the bottom of the 11-bit priority range. Inference: diagnostic frames mostly use idle bus time and delay only messages with higher IDs.
  - In openpilot's 2011 Ford CGEA 1.2 powertrain and body CAN databases, no message uses an ID from 0x700 to 0x7FF ([PT][odbc-ford-cgea-pt], [body][odbc-ford-cgea-body]). In Ford's newer base database the 0x7xx IDs are tester requests and replies, for example `TesterPhysicalReqABS` at 0x760 and `TesterPhysicalResABS` at 0x768 ([`ford_lincoln_base_pt.dbc`][odbc-ford-base]). In openpilot's 2015 Hyundai C-CAN database, the only message from 0x700 up is 0x7C0 ([`hyundai_2015_ccan.dbc`][odbc-hy-ccan]).

### 4.3 What a scan adds under the proposed pacing

All arithmetic, using worst-case 135-bit frames and ignoring how long units take to answer, which only lowers the load:

- **Single-frame exchanges.** One request plus one answer is two frames. With one request at a time per bus and a gap `g` after each answer, the added load is at most `2 × frame time / g`:
  - HS-CAN, g = 20 ms: 2 × 0.27 / 20 = **2.7 %**.
  - MS-CAN, g = 50 ms: 2 × 1.08 / 50 = **4.3 %**.
- **Multi-frame answers.** While a long answer streams, the load is at most `frame time / STmin`:
  - STmin 10 ms: 2.7 % on HS-CAN, 10.8 % on MS-CAN for the length of that answer.
  - STmin 0: the answer goes out back to back, close to 100 % of the bus for the burst. It is still low priority.
  - Example: 20 fault codes in UDS take 3 + 20 × 4 = 83 bytes. That is one First Frame plus 11 Consecutive Frames, about 3 ms of bus time on HS-CAN and 13 ms on MS-CAN.
- **Result.** These defaults keep the scan's average addition to about 3 % on HS-CAN and about 4–5 % on MS-CAN. On a bus already at 30–40 %, the total stays under CiA's 50 %. openpilot's parallel queries and its 256-frame discovery burst go well beyond this. That is acceptable for a one-off at start-up, but a scan doesn't need it.
- **An implementation option.** can-isotp has a built-in rate limiter (`rate_limit_enable`, `rate_limit_max_bitrate`) ([can-isotp][canisotp]).

### 4.4 Other ways to disturb the bus

- **Wrong bit rate.**
  - Elm warns that monitoring a CAN bus at the wrong baud rate with silent mode off disturbs the data on it ([ELM327][elm]).
  - ISO 15765-4's start-up check is stricter for testers that do probe: on any CAN error the tester must stop driving the bus within 12 µs, at most 100 µs, and must not send dominant bits while disconnected ([ISO 15765-4][iso15765-4] §4.2.1).
  - Listen-only first, as the [bench-gear note](bench-gear.md) says.
- **Bus-off.** Linux's automatic restart after bus-off is off by default ([kernel SocketCAN docs][k-can]). Keep it off: inference, an auto-restarting node at a wrong rate keeps disturbing the bus.
- **Termination.** Add none. The STN datasheet calls termination on an OBD device's CAN drivers unnecessary and even harmful ([STN21xx][stn]). Ford's network check expects the car's own two terminators ([Ford note](ford-diagnostics.md)).
- **Same-ID collisions.**
  - If the scan transmits on an ID a unit also sends, two nodes contend for the same ID. Inference: that causes bit errors, or another unit acting on the scan's frame as if it came from the real sender.
  - **0x7C0 on the 2015 Elantra** is `CAL_SAS11`, sent by the ESC and received by the steering-angle sensor, according to openpilot's database ([`hyundai_2015_ccan.dbc`][odbc-hy-ccan]). The name points to sensor calibration (inference), and the database's link to the MD generation is itself an inference.
  - Request IDs + 8 are answer IDs (0x7E8 and so on) and must not be swept either.
- **Classic controller on a CAN FD bus.** A classic controller cannot decode CAN FD frames. A Kvaser paper at CiA's 2015 conference concludes that FD frames can't be used on a bus while unmodified classic controllers are attached ([Lennartsson, iCC 2015][kvaser-fd]). Espressif says its classic controller treats FD frames as errors ([ESP-IDF TWAI][esp-twai]). Inference: a classic-only controller in normal mode would flag errors on every FD frame. The 2025 Elantra's port is probably classic CAN ([Hyundai note](hyundai-elantra-diagnostics.md)), but check in listen-only mode first.
- **Transmit-line pull-ups.** The STN datasheet warns that an OBD device's transmitter pull-ups (the K-line kind) left on in power-save mode can interfere with the car's network, even stalling the engine ([STN21xx][stn]).

## 5. Slow, busy and silent control units

udsoncan has the UDS response-code names ([udsoncan `ResponseCode.py`][uds-nrc]). SSF 14230-3 has the KWP2000 meanings ([SSF 14230-3][ssf14230-3] §4.4). The "Scan action" column is the proposed default.

| Code | Name | What it means | Scan action |
|---|---|---|---|
| 0x78 | requestCorrectlyReceived-ResponsePending | Unit accepted the request and needs more time | Wait P2* (5.5 s). Accept up to 5 in a row (NI's default) and at most 30 s for the request, then record "no final answer". Send nothing else to that unit meanwhile. |
| 0x21 | busyRepeatRequest | Unit is busy, often serving another tester ([AUTOSAR DCM][autosar-dcm] SWS_Dcm_00727/00729) | Repeat after ≥200 ms, up to 6 tries in all ([ISO 15765-4][iso15765-4] §4.2.2 uses 200 ms and 6). Then record "busy". If several units say this, another tool may be connected: stop and report. |
| 0x23 (KWP) | routineNotComplete | A routine is still running | Should not occur for reads. Record it. |
| 0x22 | conditionsNotCorrect | Unit refuses in the current state. openpilot sees it when a radar refuses to be silenced ([opendbc][odbc-hy-flags]) | No automatic retry. Record it with the engine state. |
| 0x81–0x93 | rpmTooHigh/Low, engineIsRunning (0x83), engineIsNotRunning (0x84), vehicleSpeedTooHigh (0x88), voltageTooHigh/Low (0x92/0x93) … | A specific condition isn't met | Record it. **Never change the car's state to satisfy it.** On 0x93, check the supply voltage. |
| 0x11 / 0x7F | serviceNotSupported / …InActiveSession | Service unknown, or not available in this session | Try the other protocol's fault-code read once (UDS 0x19 ↔ KWP 0x18), as the [Ford note](ford-diagnostics.md) proposes. On 0x7F, record "needs another session: not attempted". |
| 0x12 / 0x7E | subFunctionNotSupported / …InActiveSession | Sub-function unknown or not available here | Try the next allowlisted sub-function (for example 0x19 0x02 if 0x19 0x01 is refused). Then record. |
| 0x13 | incorrectMessageLengthOrInvalidFormat | Request format wrong for this unit | Try the documented alternative once (for example the KWP2000 group "all" as FF00 or FFFF, below). |
| 0x31 | requestOutOfRange | Identifier or mask not supported | Record. Not a fault. |
| 0x33 | securityAccessDenied | Security or a gateway blocks the read | Record "blocked". **Never** try 0x27. |
| 0x25 | noResponseFromSubnetComponent | A gateway reports that the unit behind it didn't answer | Record "no answer (through gateway)". |
| 0x10 | generalReject | Unspecified refusal | Retry once after 200 ms, then record. |
| 0x14 | responseTooLong | The answer would not fit | Record. Ask for the count first next time. |
| — | no answer within P2 (200 ms) | Unit absent, asleep, slow, or busy with an overlapping request | Retry once after ≥200 ms. For a unit expected on this car, also try the other protocol's identification read. Then record "no answer". |
| — | ISO-TP timeout mid-answer (N_Cr) | Answer cut off | Retry the whole request once. |
| — | wrong service ID or garbled answer | Stale or crossed frames | Discard it, drain the receive queue, and retry once. openpilot drains stale frames before every request ([opendbc `uds.py`][odbc-uds-fc]). |

Two details for the fault-code reads:

- **KWP2000 0x18 request bytes.** SSF 14230-3 defines `18 <status> <group high> <group low>`. Status 0x02 means stored codes; the group "all codes" is 0xFFFF there ([SSF 14230-3][ssf14230-3] §8.2). NI's KWP2000 documentation gives 0xFF00 for all codes ([NI ReadDTCByStatus][ni-kwp]). In SSF 14230-3, 0x0000–0xFFFE asks for one specific code, or for a group of the maker's own ([SSF 14230-3][ssf14230-3] §8.2.3.1, Table 8.2.3.1.2; checked 2026-12-31). Inference: a unit that follows it can answer 0xFF00 with "no codes" while it has some. So an empty answer to 0xFF00 proves nothing until 0xFFFF has been asked too. Which one the MD accepts is a bench question. The answer carries a one-byte count, then 2-byte codes, each with a status byte.
- **UDS status mask.** Bits 0x10 and 0x40 mean "test not completed since clear / this cycle" ([udsoncan `dtc.py`][uds-dtc]; [NI][ni-uds-mask]). The [Hyundai note](hyundai-elantra-diagnostics.md) proposes mask 0xFF. If a unit reports every code that shares any bit with the mask, 0xFF would also return codes that have never failed, and the answer could get long. That matching rule is unconfirmed, because no free copy of ISO 14229-1 was read. Inference: ask for the count first (0x19 0x01, same mask), so the length is known before the list (0x19 0x02).

## 6. Sessions and TesterPresent

- **Units start in the default session** after power-up or reset ([py-uds states][pyuds-states]). They return to it after 5 s without a request in any other session (S3Server; [AUTOSAR DCM][autosar-dcm] SWS_Dcm_01670/01679; [ISO 15765-3][iso15765-3]).
- **No TesterPresent in the default session.** S3 exists to keep a *non-default* session alive (same sources). Inference: in the default session there is nothing to keep alive, so a scan sends no periodic TesterPresent. Use `3E 00` (answer required) physically, as a ping only. Never send `3E 80` functionally (section 3).
- **The standard reads need no special session.**
  - OBD-II: the default session ([ISO 15765-4][iso15765-4] §5).
  - KWP2000: after initialisation the standard session (0x81) is active. It must support StartCommunication, StopCommunication, TesterPresent (0x3E), ReadEcuIdentification (0x1A), ReadDTCByStatus (0x18) and ClearDiagnosticInformation (0x14) ([SSF 14230-3][ssf14230-3] §6.1, Table 4.3).
  - Note what that last item means: clearing codes is available in the default session too. **The allowlist, not the session, is what keeps a scan read-only.**
  - Real tools read in the default session: openpilot's Hyundai (`22 F1 00`) and Ford (TesterPresent, then `22 F1 88`) identification reads use no session change ([opendbc Hyundai][odbc-hy-fw]; [opendbc Ford][odbc-ford-fw]). OBDb's 2013–2015 data shows the MD's units answering KWP2000 0x21 directly ([Hyundai note](hyundai-elantra-diagnostics.md)).
- **UDS 0x19 on these Hyundais and Fords: unknown.** No free source says whether these units serve 0x19 in the default session. openpilot's DTC debug script enters the extended session before 0x19 ([openpilot `read_dtc_status.py`][op-readdtc]). That shows some tools do it, not that it is needed.
- **Why the automatic scan should not enter the extended session (0x10 0x03).**
  - Rule 3 only bans the programming session, but the extended session is the door to 0x28, 0x2F, 0x31 and 0x85.
  - openpilot's radar-silencing sequence is exactly "extended session, then 0x28", and its warning says it disables automatic emergency braking ([opendbc `disable_ecu.py`][odbc-disable]; [opendbc Hyundai][odbc-hy-flags]).
  - A unit kept in a non-default session by TesterPresent stays in it ([opendbc `disable_ecu.py`][odbc-disable]).
  - On the Ford Escape, sessions could be opened only when the car was stopped or slow ([Miller & Valasek][mv13]).
  - **Default:** on 0x7F/0x7E, record "needs another session" and leave any escalation to an explicit user action, after an ADR.
- **0x10 0x01 (default session) is harmless and tells you the unit's timing.** Its positive answer carries P2 and P2* ([udsoncan `DiagnosticSessionControl.py`][uds-dsc]). udsoncan can adopt those values (`use_server_timing`) ([udsoncan client][uds-client]). caringcaribou uses it for discovery ([caringcaribou][cc-uds-dsc]). Prefer `3E 00` as the ping, and send 0x10 0x01 only if a unit insists, as the [Ford note](ford-diagnostics.md) proposes.
- **K-line (MD, if needed).** The link is the session. Keep it alive with 0x3E before P3max (5 s), and end it with StopCommunication (0x82) ([SSF 14230-3][ssf14230-3] §6.4; [ISO/DIS 14230-2][iso14230-2]).

## 7. Sleeping units, wake-up and battery

- **How the car sleeps.** Snap-on's guidance:
  - Units normally go to sleep within about 10 minutes of ignition off.
  - A sleeping car should draw under 50 mA.
  - A scan tool left on the always-live pin 16 can keep the car powered, so unplug it before a drain test.
  ([Snap-on][snapon]).
- **Any frame wakes the bus (inference).** A typical CAN transceiver in sleep wakes when it sees a dominant, recessive, dominant pattern on the bus, each phase at least 0.5–3 µs, all within 0.5–2 ms ([NXP TJA1043][tja1043]). Inference: an ordinary frame at 125 or 500 kbit/s contains such phases (one bit lasts 8 µs or 2 µs, and runs of up to five equal bits are normal). So a device transmitting on a sleeping bus wakes the units on it. How long their network management then keeps them awake wasn't researched.
- **The device's own draw.** The STN datasheet calls 2 mA the commonly accepted maximum long-term sleep current for an OBD-attached device ([STN21xx][stn]).
- **Ignition on, engine off.** A 2025 Hyundai owner's manual (NX4) says not to leave the button in ON with the engine stopped, to avoid draining the battery. It turns ACC off by itself after an hour but gives no limit for ON ([Hyundai owner's manual][hy-om]). **No primary source gave the current drawn with the ignition on and the engine off** for any of these cars; measure it on the bench.
- **How long a scan should take (estimate).**
  - The Ford tables list about 10 HS-CAN and 15 MS-CAN candidate units ([Ford note](ford-diagnostics.md)).
  - An answering unit needs 3–4 exchanges at up to 50 ms each, plus the gaps, plus up to about 0.2 s for a 20-frame answer at STmin 10 ms: about 0.3–0.9 s.
  - A silent unit costs 2 × 200 ms plus a 200 ms backoff: about 0.7 s.
  - With both Ford buses scanned in parallel, a full scan comes to about **10–20 s**, plus up to 5 s for each 0x78 (arithmetic).
  - Engineering default: **aim for at most 60 s and stop at 3 minutes** with the engine off, saving partial results. Longer sessions (bench work, sweeps) run with the engine idling, parked, or with a charger, which is the [bench-gear note](bench-gear.md)'s practice.

## 8. Engine running versus engine off

- **Reading is designed to work with the engine running.**
  - The US emissions inspection procedure runs the OBD-II check with the key on and the engine running. It reads readiness (01 01) and, if the warning lamp is commanded on, the stored codes (03). Only the lamp bulb check is done with the engine off ([40 CFR 85.2222][cfr85]).
  - ISO 15031-5 bars 0x78 as an answer to service 01, which shows that live data is expected promptly ([ISO 15031-5][iso15031-5]).
  - Inference: the allowlisted enhanced reads (0x19, 0x22, 0x18, 0x1A, 0x21) are as harmless with the engine running as off. Nothing found says otherwise.
- **What changes with the engine running (inference, to measure).**
  - The bus is likely busier.
  - Units may answer more slowly, with more 0x78.
  - Some may refuse with 0x22 or 0x83 engineIsRunning.
  - A bus error matters more: the STN datasheet's engine-stall warning ([STN21xx][stn]) and ISO 15765-4's 100 µs disconnect rule ([ISO 15765-4][iso15765-4]) are both about not disturbing a running car.
- **Never, as part of a scan, running or not.** This is rule 3's list, and the evidence shows why:
  - On a Ford Escape 2010, a PCM RoutineControl request stopped the engine. It needed no session and worked at any speed. An ABS diagnostic command disabled the brakes, but only at low speed, because the session could only be opened then. A body-module command in a programming session with security access turned the lights off ([Miller & Valasek][mv13]).
  - When a Toyota engine unit was put into reprogramming without first announcing it, other units logged communication fault codes ([Miller & Valasek][mv13]).
  - CommunicationControl (0x28) on a radar disables automatic emergency braking ([opendbc `disable_ecu.py`][odbc-disable]; [opendbc Hyundai][odbc-hy-flags]).
- **Also keep out of the automatic scan (not in rule 3's list).** These are read-like or "harmless-sounding" services that change behaviour ([udsoncan services][uds-services]):
  - 0x10 0x03 (extended session; section 6).
  - 0x2A ReadDataByPeriodicIdentifier: it starts periodic transmissions, which add load.
  - 0x2C DynamicallyDefineDataIdentifier: it writes a definition into the unit.
  - 0x83 AccessTimingParameter, and KWP2000 0x83 accessTimingParameters: they change timing.
  - 0x86 ResponseOnEvent.
  - 0x87 LinkControl: it can change the bit rate.
  - 0x23 ReadMemoryByAddress: read-only, but no use to a scan.
- **Default.** Run the first scans on each car with the engine off. Allow the engine idling once the pacing has been proven on that car. Never scan a moving car (rule 3).

## 9. Safe scan rules

**Research-derived defaults, not a decision.** Each line says where it comes from. Confirm them on the bench (section 10), then record the chosen values in an ADR.

**A. Before the first transmitted frame**

1. **Listen first.** Put every bus in listen-only mode with error reporting, at its expected rate: HS-CAN 500 kbit/s on 6/14, Ford MS-CAN 125 kbit/s on 3/11. Listen for at least 2 s (engineering default).
   - Go on only if clean normal frames arrive with no error frames and no FD frames.
   - Record the IDs in use and the baseline load.
   - (§4.4; [bench-gear note](bench-gear.md); [ELM327][elm].)
2. **Errors mean never transmit.** If the bus is silent (an OBD port behind a gateway), the scan may send exactly one functional `01 00` at 500 kbit/s and must stop at the first error. This is ISO 15765-4's start-up check ([ISO 15765-4][iso15765-4] §4.2).
3. **Hardware state.** No termination. Automatic bus-off restart off. Error-passive or bus-off during a scan: stop and report ([STN21xx][stn]; [kernel][k-can]).
4. **Never transmit on:**
   - any ID seen in normal traffic;
   - the answer ID of a known unit;
   - **0x7C0 on the 2015 Elantra** ([`hyundai_2015_ccan.dbc`][odbc-hy-ccan]).

**B. What may be sent: the allowlist** (extends the [bench-gear note](bench-gear.md)'s list)

5. **The allowlist:**
   - OBD-II: services 01, 02, 03, 07, 0A, and 09 if needed. Never store the VIN from 09 02 (CLAUDE.md rule 2).
   - UDS:
     - 0x19 with sub-functions 0x01, 0x02, 0x03, 0x04, 0x06, 0x0A (count, list, snapshot ID, snapshot, extended data, supported codes);
     - 0x22;
     - 0x3E 0x00 (physical);
     - 0x10 0x01 only if a unit insists.
   - KWP2000:
     - 0x18, 0x17, 0x12, 0x1A, 0x21, 0x3E;
     - 0x10 0x81 only if a unit insists;
     - on K-line, StartCommunication 0x81 and StopCommunication 0x82.

   Everything else is never sent, including the §8 extras (0x10 0x03, 0x2A, 0x2C, 0x83, 0x86, 0x87, 0x23). The allowlist applies to functional and physical requests alike.
6. **Every request is a single frame**, with DLC 8 and padding. The padding is 0xCC (Linux's default) until the reference tool's capture shows what the car's own tools use ([ISO 15765-4][iso15765-4] clause 7; [Linux `isotp.h`][k-isotp-h]).

**C. Addressing and order**

7. **Functional 0x7DF only for Level 1**, on HS-CAN 6/14. Physical addressing for everything else (§3).
8. **Use a per-car address list.** The car notes' tables give it, completed by a bench sweep. **Full ID sweeps are a bench activity, never part of the automatic scan.** A sweep sends at the gaps in rule 13, skips the IDs in rule 4, and resends to check each hit, as caringcaribou does ([caringcaribou][cc-uds-delay]).
9. **Order (engineering default):**
   1. Level 1: `01 00` → `01 01` → `03` → `07` → `0A`, and `02` freeze frame if a code is stored.
   2. Then per bus, physical, in this order: engine → transmission → ABS/ESC → steering → airbag → cluster/gateway → body → climate → infotainment → optional units.
   3. Per unit: identify (UDS `22 F1 00` on Hyundai or `22 F1 88` on Ford, KWP2000 `1A`), then count (`19 01`), then list (`19 02` or KWP2000 `18 02 …`).
   4. **Snapshot and extended-data reads come last, after every unit's list is in**, so a cut-short scan still has every unit's codes.
   5. On the 2015 Elantra, use KWP2000 first and UDS as the fallback. On the 2025 Elantra, use UDS.
   6. On the Fords, scan HS-CAN and MS-CAN in parallel on their separate channels.

**D. Timing**

10. **One request at a time per bus**, and never a second request to a unit that hasn't finished ([AUTOSAR DCM][autosar-dcm] SWS_Dcm_01678).
11. **First-answer timeout (P2Client): 200 ms.** That is P2Server_max of 50 ms plus margin, matching the ELM327 and caringcaribou ([ISO 15765-3][iso15765-3]; [ELM327][elm]; [caringcaribou][cc-uds]). The functional OBD window is 200 ms after the request, kept open while any started multi-frame answer is still arriving ([ISO 15765-4][iso15765-4] §4.2.2).
12. **After 0x78: wait 5,500 ms** (P2*Server_max of 5,000 ms + 10 %). At most 5 pendings in a row ([NI][ni-prop] default) and at most 30 s per request (engineering default).
13. **Gaps after each finished exchange or timeout:**
    - at least **20 ms on HS-CAN**;
    - at least **50 ms on MS-CAN**;
    - at least **55 ms on K-line** (P3min).

    After a functional request, the next request waits until its window has closed. (§4.3 arithmetic; [ISO 15031-5][iso15031-5].)
14. **ISO-TP when receiving:**
    - Send flow control within 25 ms of a First Frame, from the driver ([ISO 15765-4][iso15765-4] Table 6).
    - Block size 0. STmin 0 for 0x7DF OBD requests ([ISO 15765-4][iso15765-4] Table 7). STmin 10 ms for physical enhanced reads ([opendbc][odbc-ipq]; §4.3).
    - Consecutive-frame timeout (N_Cr): 150 ms for OBD, 1,000 ms for enhanced reads.
    - Never send wait frames.
    - Answer every First Frame the scan triggered ([opendbc `vin.py`][odbc-vin]).

**E. Retries and giving up**

15. **Follow the §5 table.** In short:
    - 0x21: wait ≥200 ms, at most 6 tries.
    - 0x78: as in rule 12.
    - Silence: one retry after ≥200 ms, plus the other protocol's identification read for an expected unit, then "no answer".
    - Not supported: try the other protocol's read once.
    - Condition codes, 0x33, 0x31: record, no retry.
16. **Report the outcome per unit.** Each unit ends as one of: answered, no answer, no final answer (pending), busy, refused (code), blocked (0x33), or needs another session (0x7F/0x7E). **Never report "no faults" for a unit that didn't give a positive fault-code answer** ([Ford note](ford-diagnostics.md) makes the same point).
17. **Whole-scan limit: 3 minutes with the engine off.** Then stop and save partial results (§7). Stop cleanly: no new requests, finish or let time out any transfer in progress.

**F. Sessions**

18. Default session only. No periodic TesterPresent. Never a functional `3E 80`. No extended or programming session in the automatic scan (§6).

**G. Power and engine state**

19. **Transmit only while the bus is awake**, that is, while normal traffic is present. Stop if it goes quiet. After the scan, go silent and drop to at most 2 mA ([STN21xx][stn]; §7).
20. **Engine state.** First runs on each car with the engine off. Engine idling is allowed for reads. Never on a moving car. Stop at any new warning light or chime ([bench-gear note](bench-gear.md); CLAUDE.md rule 3).

**H. Logging**

21. **Record per unit:** latency of the first answer, number of 0x78s, retries, negative codes, and the unit's flow-control BS/STmin. These feed the scan report and tune these defaults. Raw logs only in `captures/private/` (CLAUDE.md rule 2).

## 10. What the bench checks must settle

On the Fusion and the 2025 Elantra in December 2026, and on the 2015 Elantra from January 2027. Read-only, parked.

1. **Baseline bus load.** Run `canbusload -e` on HS-CAN and MS-CAN (Fusion) and on the 2025 Elantra's port. Measure with ignition on and engine off, and with the engine idling. Is any bus above 40 %? If so, the gaps in rule 13 should grow.
2. **Normal traffic in 0x700–0x7FF.** Does any appear on each car? On the 2015 Elantra, is 0x7C0 seen, and only during a calibration?
3. **Unit timing.** For each unit: first-answer latency, how often 0x78 appears, and the BS/STmin in its flow control. Does a gateway add delay (Hyundai ICU; Ford cluster), or answer 0x25?
4. **Sessions.** Does each UDS unit serve 0x19 in the default session, or answer 0x7F/0x7E? On the 2015 Elantra, which KWP2000 0x18 group value (FF00 or FFFF) is accepted? How long are the fault-code lists with mask 0xFF versus a mask without 0x10/0x40?
5. **Functional 0x7DF with UDS.** Which units answer a functional `3E 00`, and on which IDs? Run this as a test only, not in the scan.
6. **Reference tool capture.** Through the Y-splitter, what do the reference tools (Autel and FORScan) send: padding byte, STmin in their flow control, gaps, sessions, TesterPresent ([reference-scan-tool note](reference-scan-tool.md); [bench-gear note](bench-gear.md))?
7. **Power.** Current draw with ignition on and engine off (clamp meter). Battery voltage over a 3-minute scan. How long units stay awake after ignition off, with and without the device's last frame.
8. **CAN FD.** Any FD frames at the 2025 Elantra's port? Listen-only, with an FD-capable adapter.
9. **Engine idling.** Do answers slow down, do condition codes appear, and do any warnings show during a scan?

## Confidence

**Medium overall.**

- **High** for the standard timing values: P2 50 ms, P2* 5,000 ms, S3 2,000/5,000 ms, ISO 15765-4's flow-control and timer rules, and K-line P2/P3. They come from official copies and samples of ISO 15765-4, ISO 15031-5 and ISO 15765-3, and agree with py-uds and AUTOSAR.
- **High** for what real stacks do. That comes from their source code: Linux, can-isotp, udsoncan, openpilot, caringcaribou, the ELM327 and NI.
- **Medium** for the bus-load budget. The frame arithmetic is exact. The baseline loads are generic (30–40 %, CiA's 50 %), not measured on these cars.
- **Medium-low** for the 0x7C0 finding. It comes from one openpilot database whose link to the MD generation is an inference.
- **Low** for car-specific behaviour: whether these Hyundais and Fords serve 0x19 in the default session, their real answer times, gateway delays, ignition-on current draw. No Hyundai or Ford diagnostic timing document was found. The bench has to settle all of these.
- The pacing numbers (20/50 ms gaps, STmin 10 ms, 200 ms, 5.5 s, 5 pendings, 6 tries, 3 minutes) are **engineering defaults**. Each is grounded in a cited value or arithmetic, but none is required by a standard.

## Sources

All checked 2026-12-06. Git sources are pinned to the commit read. Where the fetch tool served a stored copy, its date is in brackets if shown.

Standards (official copies, samples and summaries):

- ISO 15765-4:2005, *Diagnostics on CAN — Requirements for emissions-related systems*, first edition (US Code of Federal Regulations incorporation-by-reference copy, Public.Resource.Org). §4.2 start-up and busy handling, §5 default session, §6.3 IDs, Tables 6–7 timing and flow control, clause 7 DLC. <https://law.resource.org/pub/us/cfr/ibr/inc/iso/iso.15765-4.2005.pdf>
- ISO 15031-5:2006 sample (iTeh), §5.2.2.6 P2CAN/P2*CAN, Tables 2–3 K-line timing. <https://cdn.standards.iteh.ai/samples/29108/26fd94cc8a9946dba2d7fad72d342dbf/ISO-15031-5-2006.pdf>
- ISO 15765-3:2004 sample (iTeh), §6.3 Tables 2–6 (UDS-on-CAN timing). [2026-10-26] <https://cdn.standards.iteh.ai/samples/33618/db213b956eb042d9963b0f15cfe34388/ISO-15765-3-2004.pdf>; status page (withdrawn; revised by ISO 14229-3:2012): <https://standards.iteh.ai/catalog/standards/iso/c90bbb76-c862-4147-a3fd-16ce0fc48168/iso-15765-3-2004>
- SSF 14230-3 Issue 2 (2000-02-01), *Keyword Protocol 2000 Part 3, Application Layer, Swedish Implementation Standard*, based on ISO 14230-3 (copy on a GitHub wiki). Table 4.3 service IDs per session, §4.4 response codes, §6.1, §6.4, §8.2. <https://raw.githubusercontent.com/wiki/synfinatic/sv650sds/pdfs/14230-3-updated.pdf>
- ISO/DIS 14230-2 (1996-12-16 draft), *Keyword Protocol 2000 Part 2, Data Link Layer* (copy on the same wiki). Tables 1 and 7. <https://raw.githubusercontent.com/wiki/synfinatic/sv650sds/pdfs/14230-2.pdf>
- AUTOSAR CP R23-11, *Specification of Diagnostic Communication Manager*. SWS_Dcm_00727, 00729, 01567, 01670, 01678, 01679; §7.5.2.3; glossary. <https://www.autosar.org/fileadmin/standards/R23-11/CP/AUTOSAR_CP_SWS_DiagnosticCommunicationManager.pdf>
- py-uds 5.0.0 knowledge base (summary of ISO 14229 / ISO 15765-2):
  - Time parameters [2026-12-05]. <https://uds.readthedocs.io/en/latest/pages/knowledge_base/time_parameters.html>
  - Addressing [2026-12-02]. <https://uds.readthedocs.io/en/latest/pages/knowledge_base/addressing.html>
  - Performance and error handling. <https://uds.readthedocs.io/en/latest/pages/knowledge_base/performance.html>
  - States. <https://uds.readthedocs.io/en/latest/pages/knowledge_base/states.html>
- US eCFR, 40 CFR 85.2222, *On-board diagnostic test procedures* [2026-10-26]. <https://www.ecfr.gov/current/title-40/chapter-I/subchapter-C/part-85/subpart-W>

CAN bus papers and maker documents:

- CAN in Automation, *Designing a CAN network*. <https://can-cia.org/can-knowledge/designing-a-can-network>
- R. Davis, A. Burns, R. Bril, J. Lukkien, "Controller Area Network (CAN) schedulability analysis: Refuted, revisited and revised", *Real-Time Systems* 35:239–272 (2007), DOI 10.1007/s11241-007-9012-7 (course copy). <https://www.cse.chalmers.se/edu/course.2014/EDA421/Documents/Literature/Davis07.pdf>
- K. Lennartsson (Kvaser), "CAN FD filter for Classical CAN controllers", iCC 2015 proceedings, CAN in Automation. <https://www2.can-cia.org/fileadmin/resources/documents/proceedings/2015_lennartsson.pdf>
- NXP, TJA1043 high-speed CAN transceiver data sheet, Rev. 7.0 (2026-09-29). <https://www.nxp.com/docs/en/data-sheet/TJA1043.pdf>
- OBD Solutions, STN21xx datasheet, Rev. C (2019-02-12), §6.2.8–6.2.10 [2026-12-06]. <https://www.scantool.net/scantool/downloads/206/stn2120-ds.pdf>
- Elm Electronics, ELM327 datasheet (AT ST, adaptive timing, response pending, flow control, silent monitoring) [2026-12-06]. <https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf>
- NI Automotive Diagnostic Command Set:
  - `ndDiagSetProperty` (default timeouts, BS, STmin, fill byte, response-pending count). <https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-c-api-ref/page/nddiagsetproperty.html>
  - KWP2000 ReadDTCByStatus. <https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-labview-api-ref/page/readdtcbystatus-vi.html>
  - UDS ReportDTCByStatusMask. <https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-labview-api-ref/page/uds-reportdtcbystatusmask-vi.html>
- Espressif, ESP-IDF v6.1.1, TWAI (classic controller and FD frames; listen-only) [2026-12-05]. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/twai.html>
- Snap-on (D. Coleman), *Parasitic Draw Diagnosis*. <https://www.snapon.com/EN/US/Diagnostics/News-Center/Technical-Focus-Archive/Parasitic-Draw-Diagnosis>
- Hyundai, 2025 Owner's Manual (NX4), *Engine Start/Stop button*. <https://ownersmanual.hyundai.com/full_webhelp/NX4/2025/en_US/topic_zrx_jx3_qyb.html>
- C. Miller, C. Valasek, *Adventures in Automotive Networks and Control Units* (2013): Ford Escape 2010 and Toyota Prius 2010. <https://illmatics.com/car_hacking.pdf>

Open-source stacks (source and docs):

- Linux v6.18:
  - `include/uapi/linux/can/isotp.h` (defaults, `SF_BROADCAST`). <https://github.com/torvalds/linux/blob/v6.18/include/uapi/linux/can/isotp.h#L138-L150>
  - `net/can/isotp.c` (1 s flow-control timeout L126–127; single-frame limit for functional L986–991). <https://github.com/torvalds/linux/blob/v6.18/net/can/isotp.c#L126-L127>
- Linux kernel documentation:
  - ISO 15765-2 (ISO-TP). <https://docs.kernel.org/networking/iso15765-2.html>
  - SocketCAN (bus-off, restart-ms) [2026-12-06]. <https://docs.kernel.org/networking/can.html>
- can-isotp 2.0.7, pure-Python implementation parameters. <https://can-isotp.readthedocs.io/en/latest/isotp/implementation.html>
- udsoncan 1.26.1, client configuration. <https://udsoncan.readthedocs.io/en/latest/udsoncan/client.html>
- python-udsoncan @07d7be1:
  - `ResponseCode.py`. <https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/ResponseCode.py#L7-L64>
  - `configs.py`. <https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/configs.py#L18-L20>
  - `services/DiagnosticSessionControl.py`. <https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/services/DiagnosticSessionControl.py#L108-L110>
  - `common/dtc.py`. <https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/common/dtc.py#L106-L114>
  - `services/` (service IDs 0x23, 0x2A, 0x2C, 0x83, 0x86, 0x87). <https://github.com/pylessard/python-udsoncan/tree/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/services>
- commaai/opendbc @7ee5b97:
  - `isotp_parallel_query.py` (10 ms STmin L71–74). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/isotp_parallel_query.py#L71-L74>
  - `isotp_parallel_query.py` (0x78 handling L141–143, 10 s default L14). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/isotp_parallel_query.py#L141-L143>
  - `uds.py` (functional answer filter L351–357). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/uds.py#L351-L357>
  - `uds.py` (flow control L427–438). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/uds.py#L427-L438>
  - `__init__.py` (TesterPresent frame, 0x00 padding). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/__init__.py#L97-L104>
  - `ecu_addrs.py`. <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ecu_addrs.py#L24-L39>
  - `fw_versions.py` (0.1 s timeouts L203, L253). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_versions.py#L253>
  - `fw_query_definitions.py`. <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_query_definitions.py#L38-L41>
  - `vin.py`. <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/vin.py#L46-L49>
  - `disable_ecu.py`. <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/disable_ecu.py#L10-L26>
  - `hyundai/values.py` (L74–75, L89–90; firmware query L741–745). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L74-L90>
  - `ford/values.py` (firmware query L284–295). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ford/values.py#L284-L295>
  - `dbc/hyundai_2015_ccan.dbc` (0x7C0 `CAL_SAS11`, L144–146). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/hyundai_2015_ccan.dbc#L144-L146>
  - `dbc/ford_cgea1_2_ptcan_2011.dbc`. <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/ford_cgea1_2_ptcan_2011.dbc>
  - `dbc/ford_cgea1_2_bodycan_2011.dbc`. <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/ford_cgea1_2_bodycan_2011.dbc>
  - `dbc/ford_lincoln_base_pt.dbc` (L2118–2124). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/ford_lincoln_base_pt.dbc#L2118-L2124>
- commaai/openpilot @56cead8, `tools/scripts/car/read_dtc_status.py`. <https://github.com/commaai/openpilot/blob/56cead85899ac13e2aa8e049aac86a86d0df25ee/tools/scripts/car/read_dtc_status.py#L30-L33>
- CaringCaribou @092eff3, `documentation/uds.md`:
  - discovery delay L81; default-session probe L94; service-scan timeout L128; TesterPresent mode L219–224. <https://github.com/CaringCaribou/caringcaribou/blob/092eff3c2c95bb7952a2a92ac12b6c1c29035b70/documentation/uds.md>
- linux-can/can-utils @a9e156a, `canbusload.c` (L145–155). <https://github.com/linux-can/can-utils/blob/a9e156a9d329e686179b43010f21e3b03af7e307/canbusload.c#L145-L155>

Project notes (same directory):

- [How the Hyundai Elantras expose their control units](hyundai-elantra-diagnostics.md) (#5).
- [How the Fords expose their control units](ford-diagnostics.md) (#6).
- [Which bench gear to buy](bench-gear.md) (#10).
- [Reference scan tool for the four supported cars](reference-scan-tool.md) (#7).

[iso15765-4]: https://law.resource.org/pub/us/cfr/ibr/inc/iso/iso.15765-4.2005.pdf
[iso15031-5]: https://cdn.standards.iteh.ai/samples/29108/26fd94cc8a9946dba2d7fad72d342dbf/ISO-15031-5-2006.pdf
[iso15765-3]: https://cdn.standards.iteh.ai/samples/33618/db213b956eb042d9963b0f15cfe34388/ISO-15765-3-2004.pdf
[iso15765-3-cat]: https://standards.iteh.ai/catalog/standards/iso/c90bbb76-c862-4147-a3fd-16ce0fc48168/iso-15765-3-2004
[ssf14230-3]: https://raw.githubusercontent.com/wiki/synfinatic/sv650sds/pdfs/14230-3-updated.pdf
[iso14230-2]: https://raw.githubusercontent.com/wiki/synfinatic/sv650sds/pdfs/14230-2.pdf
[autosar-dcm]: https://www.autosar.org/fileadmin/standards/R23-11/CP/AUTOSAR_CP_SWS_DiagnosticCommunicationManager.pdf
[pyuds-time]: https://uds.readthedocs.io/en/latest/pages/knowledge_base/time_parameters.html
[pyuds-addr]: https://uds.readthedocs.io/en/latest/pages/knowledge_base/addressing.html
[pyuds-perf]: https://uds.readthedocs.io/en/latest/pages/knowledge_base/performance.html
[pyuds-states]: https://uds.readthedocs.io/en/latest/pages/knowledge_base/states.html
[cfr85]: https://www.ecfr.gov/current/title-40/chapter-I/subchapter-C/part-85/subpart-W
[cia-design]: https://can-cia.org/can-knowledge/designing-a-can-network
[davis07]: https://www.cse.chalmers.se/edu/course.2014/EDA421/Documents/Literature/Davis07.pdf
[kvaser-fd]: https://www2.can-cia.org/fileadmin/resources/documents/proceedings/2015_lennartsson.pdf
[tja1043]: https://www.nxp.com/docs/en/data-sheet/TJA1043.pdf
[stn]: https://www.scantool.net/scantool/downloads/206/stn2120-ds.pdf
[elm]: https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf
[ni-prop]: https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-c-api-ref/page/nddiagsetproperty.html
[ni-kwp]: https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-labview-api-ref/page/readdtcbystatus-vi.html
[ni-uds-mask]: https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-labview-api-ref/page/uds-reportdtcbystatusmask-vi.html
[esp-twai]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/twai.html
[snapon]: https://www.snapon.com/EN/US/Diagnostics/News-Center/Technical-Focus-Archive/Parasitic-Draw-Diagnosis
[hy-om]: https://ownersmanual.hyundai.com/full_webhelp/NX4/2025/en_US/topic_zrx_jx3_qyb.html
[mv13]: https://illmatics.com/car_hacking.pdf
[k-isotp-h]: https://github.com/torvalds/linux/blob/v6.18/include/uapi/linux/can/isotp.h#L138-L150
[k-isotp-c]: https://github.com/torvalds/linux/blob/v6.18/net/can/isotp.c#L126-L127
[k-isotp-c-sf]: https://github.com/torvalds/linux/blob/v6.18/net/can/isotp.c#L986-L991
[k-isotp-doc]: https://docs.kernel.org/networking/iso15765-2.html
[k-can]: https://docs.kernel.org/networking/can.html
[canisotp]: https://can-isotp.readthedocs.io/en/latest/isotp/implementation.html
[uds-client]: https://udsoncan.readthedocs.io/en/latest/udsoncan/client.html
[uds-nrc]: https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/ResponseCode.py#L7-L64
[uds-configs]: https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/configs.py#L18-L20
[uds-dsc]: https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/services/DiagnosticSessionControl.py#L108-L110
[uds-dtc]: https://github.com/pylessard/python-udsoncan/blob/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/common/dtc.py#L106-L114
[uds-services]: https://github.com/pylessard/python-udsoncan/tree/07d7be1fcfd17e41af9a30f1c5573774e45bcdbd/udsoncan/services
[odbc-ipq]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/isotp_parallel_query.py#L71-L74
[odbc-ipq-78]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/isotp_parallel_query.py#L141-L143
[odbc-uds-func]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/uds.py#L351-L357
[odbc-uds-fc]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/uds.py#L427-L438
[odbc-tp]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/__init__.py#L97-L104
[odbc-ecuaddrs]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ecu_addrs.py#L24-L39
[odbc-fwv]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_versions.py#L253
[odbc-fwq]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_query_definitions.py#L38-L41
[odbc-vin]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/vin.py#L46-L49
[odbc-disable]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/disable_ecu.py#L10-L26
[odbc-hy-flags]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L74-L90
[odbc-hy-fw]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L741-L745
[odbc-ford-fw]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ford/values.py#L284-L295
[odbc-hy-ccan]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/hyundai_2015_ccan.dbc#L144-L146
[odbc-ford-cgea-pt]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/ford_cgea1_2_ptcan_2011.dbc
[odbc-ford-cgea-body]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/ford_cgea1_2_bodycan_2011.dbc
[odbc-ford-base]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/ford_lincoln_base_pt.dbc#L2118-L2124
[op-readdtc]: https://github.com/commaai/openpilot/blob/56cead85899ac13e2aa8e049aac86a86d0df25ee/tools/scripts/car/read_dtc_status.py#L30-L33
[cc-uds]: https://github.com/CaringCaribou/caringcaribou/blob/092eff3c2c95bb7952a2a92ac12b6c1c29035b70/documentation/uds.md#L128
[cc-uds-delay]: https://github.com/CaringCaribou/caringcaribou/blob/092eff3c2c95bb7952a2a92ac12b6c1c29035b70/documentation/uds.md#L81
[cc-uds-dsc]: https://github.com/CaringCaribou/caringcaribou/blob/092eff3c2c95bb7952a2a92ac12b6c1c29035b70/documentation/uds.md#L94
[cc-uds-tp]: https://github.com/CaringCaribou/caringcaribou/blob/092eff3c2c95bb7952a2a92ac12b6c1c29035b70/documentation/uds.md#L219-L224
[canbusload]: https://github.com/linux-can/can-utils/blob/a9e156a9d329e686179b43010f21e3b03af7e307/canbusload.c#L145-L155
