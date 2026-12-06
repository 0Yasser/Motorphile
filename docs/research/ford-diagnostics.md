# How the Fords expose their control units

Ticket: How the Fords expose their control units (#6)

**Question.** On the GCC-market Ford Fusion 2012 and Ford Expedition 2009, which buses reach the OBD-II port, which diagnostic protocols the control units speak, which control units each car has (with bus and diagnostic CAN IDs), what could stop a third-party Level 2 scan, whether Level 3 looks reachable, and where the GCC cars may differ from the US cars.

Research only: nothing here is built yet. Every source below was read on 2026-12-06 unless it says otherwise. No data from a real car of ours is in this note: the only real-car data cited is published test data from the open OBDb project, and it carries no identifiers.

## Answer in brief

- **Both cars put two CAN buses on the OBD-II port, and nothing else.** Ford's workshop manual for each car names exactly two networks at the data link connector (DLC): high-speed CAN (HS-CAN) and medium-speed CAN (MS-CAN) ([2012 Fusion D&O][fus12-do]; [2009 Expedition notes][exp09-notes]). No SCP/J1850, ISO 9141 or UBP bus is listed for either car.
- **Pins and speeds come from Ford convention, not from these cars' own pinout pages.** HS-CAN is on pins 6/14 at 500 kbit/s and MS-CAN on pins 3/11 at 125 kbit/s ([Abrites Ford manual][abrites]; [OpenXC hardware][openxc-hw]). The wiring-diagram pages that would show these two cars' DLC pinout are images that couldn't be read. The bench checks on the Fusion should confirm it (see "Open questions for work on the cars").
- **The instrument cluster is the only gateway, and no source shows it forwarding diagnostic requests.** It sits on both buses and passes normal messages between them ([2012 Fusion gateway][fus12-gw]; [2009 Expedition topology][exp09-topo]). Scan tools reach MS-CAN modules directly on pins 3/11: FORScan lists Ford MS-CAN as needing a capable adapter ([FORScan][forscan]). **A Level 2 scan that only uses pins 6/14 misses every MS-CAN body, audio and climate module.**
- **The documented protocol is ISO 14229 (UDS) over ISO 15765-2, but the DTC formats are mixed.** The 2009 Expedition manual names ISO 11898, ISO 15765 and ISO 14229 ([2009 Expedition notes][exp09-notes]). Both cars' manuals write some network codes with a failure-type byte (`U0100:00`, the ISO 14229 three-byte form) and others without it (`U0100`), depending on the module ([2012 Fusion DTC charts][fus12-dtc]; [2009 Expedition DTC index][exp09-udtc]). So some modules may answer only an older Ford or KWP2000-style DTC request. This is unconfirmed; the bench checks on the Fusion must settle it.
- **No source found shows a security step for reading DTCs.** FORScan reads and resets DTCs in all modules and puts only configuration and programming behind its Extended License ([FORScan][forscan]). Level 3 extras need write, routine or security services that CLAUDE.md rule 3 gates: on-demand self-tests, PATS/key functions, module installation and programming. Ford's definitions for its own data values aren't public.
- **GCC content is narrower than the US manuals.** Ford's module lists include Lincoln/Mercury, hybrid, AWD and US-only content. One secondary price guide shows the Saudi 2012 Fusion as 2.5 L, front-drive only, and the Saudi 2009 Expedition as 5.4 L V8, 4WD only ([DriveArabia Fusion][da-fus]; [DriveArabia Expedition][da-exp]). Which optional modules a given car has can only be settled by scanning it.

## 1. Buses at the OBD-II port

| | Ford Fusion 2012 | Ford Expedition 2009 |
|---|---|---|
| Networks at the DLC | HS-CAN, MS-CAN ([D&O][fus12-do]) | HS-CAN, MS-CAN ([notes][exp09-notes]) |
| Gateway | Instrument panel cluster (IPC), the only one ([gateway][fus12-gw]) | Instrument cluster (IC), marked as gateway in the topology table ([topology][exp09-topo]) |
| Termination | PCM, SJB, IPC are marked as terminating modules (the table rows are partly garbled) ([topology][fus12-topo]) | IC (both buses), PCM (HS-CAN), SJB (MS-CAN) ([topology][exp09-topo]) |
| HS-CAN pins / speed | 6 (+), 14 (−), 500 kbit/s: Ford convention, not read from this car's wiring diagram | same |
| MS-CAN pins / speed | 3 (+), 11 (−), 125 kbit/s: Ford convention, not read from this car's wiring diagram | same |
| SCP (J1850 PWM, pins 2/10), ISO 9141 (pin 7), UBP | Not listed: the manual names only the two CAN networks | Not listed |

Supporting points:

- **ISO 15765-4.** The J1962 pinout gives pins 6/14 to ISO 15765-4 CAN. Pins 3 and 11 are left to the manufacturer; the summary gives Ford's older "DCL" link as one example of their use ([Wikipedia OBD summary][wiki-obd]). The same summary says every car sold in the US must use ISO 15765-4 CAN. Both cars are North American designs.
- **Pins 3/11 and the bus speeds.** Ford's own OpenXC project puts Ford's "secondary" bus on pins 3/11 ([OpenXC hardware][openxc-hw]) and describes vehicle CAN buses as 125 kbit/s (medium speed) to 500 kbit/s (high speed) ([OpenXC concepts][openxc-con]). Abrites' Ford/Mazda manual lists HS-CAN as 500 kbit/s on pins 6–14, MS-CAN as 125 kbit/s on pins 3–11, K-line on pin 7 and J1850 PWM on pins 2–10, and says CAN applies "after 2006" ([Abrites][abrites]). OBDLink's protocol presets 51–54 are "MS CAN" at 125 kbit/s ([OBDLink MX commands][mx-cmds]). The STN2120 interpreter chip has a separate Ford MS-CAN channel; the STN2100 has none ([STN21xx datasheet][stn]).
- **A passive check of both buses.** A Ford general service bulletin says the total network resistance measured at the DLC should be between 54 and 66 Ω, i.e. two 120 Ω terminators ([Ford GSB "No Network Communication"][ford-gsb]). Measuring 6↔14 and 3↔11 with the ignition off is a no-contact way to confirm both buses are on the expected pins.
- **Other Fords differ.** Later Fords moved the body module onto HS-CAN and added a separate gateway module. OBDb shows the Fusion's `0x726` answering on the standard pins from model year 2013 ([OBDb Ford-Fusion][obdb-fus]). Ford's 2013–2020 Fusion chart lists a GWM at `0x716` ([2013–2020 Fusion chart][fus13-chart]). Neither change applies to these two cars.

## 2. Diagnostic protocols

- **Transport.** ISO 15765-2 (ISO-TP) on 11-bit identifiers. Legislated OBD uses the functional ID `0x7DF` and physical IDs `0x7E0`–`0x7E7`, and each ECU answers on its ID plus 8 ([Wikipedia OBD-II PIDs][wiki-pids]). Ford's enhanced diagnostics use the same pattern across the `0x7xx` range:
  - OBDb test data shows replies at `0x728`, `0x768`, `0x7E8` and `0x7E9` for requests to `0x720`, `0x760`, `0x7E0` and `0x7E1` ([OBDb Ford-Expedition][obdb-exp]; [OBDb Ford-Fusion][obdb-fus]). OBDb doesn't record which pins were used. It serves apps that use ordinary OBD adapters, so these replies are presumably from pins 6/14; that is an inference.
  - openpilot's Ford firmware query assumes the reply arrives on the request ID + 8 ([opendbc fw_query_definitions][opendbc-fwq]).
- **Level 1.** SAE J1979 / ISO 15765-4 via `0x7DF` on HS-CAN. US 2009 Expeditions in OBDb answer Mode 01 from `0x7E0` (PCM) and `0x7E1` (TCM) ([OBDb Ford-Expedition][obdb-exp]). US 2010 and 2011 Fusions answer only from `0x7E0`; the 2009 Fusion, with a different gearbox, also answered from `0x7E1` ([OBDb Ford-Fusion][obdb-fus]). Whether the GCC calibrations support the same Mode 01/03/07/09 set wasn't found in any source.
- **Level 2.** The 2009 Expedition manual names ISO 14229 (unified diagnostic services) as the standard for how DTCs, data values and active commands are handled ([2009 Expedition notes][exp09-notes]). In UDS the stored-DTC read is ReadDTCInformation `0x19`, sub-function `0x02` (reportDTCByStatusMask), with `0x01` giving a count first ([python-udsoncan services][udsoncan]).
- **The mixed DTC formats.**
  - The 2012 Fusion manual says its modules use a five-character DTC plus a two-character failure type, and that continuous-memory DTCs add a two-character status. Yet its network-DTC chart writes 26 rows without the failure type. Those rows come from the ABS, 4X4, TCM, ACM, FCIM, FDIM, DDM, DSM, PAM, ILCM, GPSM and SJB, while the IPC, PSCM, RCM, OCSM, APIM and HCM rows carry it ([2012 Fusion DTC charts][fus12-dtc]).
  - On the 2009 Expedition, only the APIM, ACM and audio DSP rows carry a failure type. The ABS, IC, TCM, 4X4, VDM, RCM, SJB, LTM, PAM, DSM, PRB, RCU, RETM and SDARS rows don't ([2009 Expedition DTC index][exp09-udtc]).
  - A two-byte DTC plus a status byte is the KWP2000 (ISO 14230-3) ReadDiagnosticTroubleCodesByStatus format ([NI KWP2000 ReadDTCByStatus][ni-kwp]). That fits some of these modules using Ford's pre-UDS diagnostic specification.
  - **Unconfirmed**: no free primary source found states which request each Ford module of this era accepts (for example `0x19 0x02` versus a KWP-style `0x18`). The scanner should try `0x19` first and treat a "service not supported" negative response (`0x7F 0x19 0x11`) as a reason to try the older read, not as "no faults".
- **Read-only services only.** A Level 2 scan needs only TesterPresent `0x3E`, a default-session DiagnosticSessionControl `0x10 0x01` if a module insists, ReadDataByIdentifier `0x22` and the DTC reads above. Clearing (`0x14`), security access (`0x27`) and routines (`0x31`) stay out of the automatic scan (CLAUDE.md rule 3). The service IDs are in the [udsoncan services list][udsoncan].

## 3. Control units: Ford Fusion 2012

**Sources and confidence.**

- **Module list and bus.** These come from the 2012 Fusion workshop manual's network topology for non-hybrid cars ([topology][fus12-topo]). Its per-module "does not respond" tests list the same modules, plus hybrid-only ones ([MCN index][fus12-mcn]; [charm.li index][fus12-charm-idx]). The 2009 Fusion manual groups the carried-over modules onto the same buses ([2009 Fusion D&O][fus09-do]). For the power steering module, Ford's reply to NHTSA confirms HS-CAN on the 2010–2012 Fusion/MKZ/Milan ([Ford PE14-030 response][nhtsa-pe14030]).
- **No Ford address table for this car could be read.** The manual's "Module Address" page was out of reach: the mirror URL is longer than the fetch tool allows.
- **IDs therefore come from three places:**
  - Ford's module-address charts for sister cars of the same era: [2009 Mustang chart][mus09-chart] (revision dated 2008-05-23), [Focus chart][focus-chart] (generation not stated; it has SJB/FCIM/FDIM/OCSM, like these cars), [2013–2020 Fusion chart][fus13-chart];
  - published real-car replies ([OBDb][obdb-fus]);
  - openpilot's Ford addresses ([opendbc values.py][opendbc-values], [fingerprints.py][opendbc-fp]).
- **Confidence scale.**
  - *High*: a Ford chart for a same-era car *and* real-car replies.
  - *Medium*: one or two Ford charts for sister cars.
  - *Low*: only the later-generation chart, or community lists.
- Response IDs are request + 8 throughout (see section 2).

| Control unit | Bus | Protocol (expected) | Request | Response | Confidence | GCC 2.5 L FWD? |
|---|---|---|---|---|---|---|
| PCM (powertrain) | HS | J1979 + UDS | `0x7E0` | `0x7E8` | High (ISO 15765-4; all three charts; OBDb 2010 replies) | Yes |
| ABS | HS | UDS (manual's U-codes lack failure type, see §2) | `0x760` | `0x768` | High (all three charts; OBDb 2010 replies; opendbc) | Yes |
| IPC (cluster, gateway) | HS + MS | UDS | `0x720` | `0x728` | High (all three charts; OBDb 2010 replies on HS pins) | Yes |
| PSCM (electric steering) | HS | UDS | `0x730` | `0x738` | Medium (2013–20 chart; opendbc) | Yes (EPAS on 2010–12 Fusion, [PE14-030][nhtsa-pe14030]) |
| RCM (airbags) | HS | UDS | `0x737` | `0x73F` | Medium (Focus, 2013–20 charts) | Yes |
| OCSM (occupant classification) | HS | UDS | `0x765` | `0x76D` | Medium (Focus, 2013–20 charts) | Unknown (a US advanced-airbag item; may be fitted anyway) |
| TCM | HS (if equipped) | J1979 + UDS | `0x7E1` | `0x7E9` | Medium (legislated range; OBDb 2010/2011 Fusions don't answer) | Probably not: on 2010–11 US Fusions the PCM answers alone, so gearbox control looks PCM-integrated. Inference |
| 4X4 (AWD) module | HS (if equipped) | ? | unknown | unknown | — | No (GCC car is FWD) |
| HCM (headlamps) | HS (if equipped) | UDS | `0x734` | `0x73C` | Low (2013–20 chart only) | Probably not (likely Lincoln content; inference) |
| BECM, ACCM, DC/DC | HS (hybrid) | — | — | — | — | No (hybrid only) |
| SJB / GEM (body) | MS | UDS? (U-codes lack failure type) | `0x726` | `0x72E` | Medium–high (Mustang 2009 and Focus charts; OBDb's 2010 Fusion `0x726` requests on the HS pins are filed unsupported, consistent with MS-CAN) | Yes |
| ACM (audio) | MS | mixed (see §2) | `0x727` | `0x72F` | Medium–high (all three charts) | Yes |
| FCIM (front controls) | MS | ? | `0x7A7` | `0x7AF` | Medium (Focus, 2013–20 charts) | Yes (listed without "if equipped") |
| FDIM (front display) | MS | ? | `0x7A6` | `0x7AE` | Medium (Focus chart; the 2013–20 chart has an FCDIM at `0x7A5` instead) | Yes (listed without "if equipped") |
| HVAC | MS (if equipped) | UDS | `0x733` | `0x73B` | Medium (Focus chart) | Unknown (manual and automatic climate may differ) |
| PAM (rear parking aid) | MS (if equipped) | ? | `0x736` | `0x73E` | Low–medium (2013–20 chart) | Yes: "reverse sensors" per [DriveArabia][da-fus] |
| APIM (SYNC) | HS + MS (if equipped) | UDS | `0x7D0` | `0x7D8` | Medium–high (Focus, 2013–20 charts; opendbc) | Yes: SYNC per [DriveArabia][da-fus] |
| Audio DSP | MS (if equipped) | ? | `0x783` | `0x78B` | Low (2013–20 chart) | Unknown (the Saudi car lists a 12-speaker Sony system) |
| GPSM (navigation GPS) | MS (if equipped) | ? | `0x701` | `0x709` | Low (2013–20 chart) | Unknown |
| SOD-L / SOD-R (blind spot) | MS (if equipped) | ? | `0x7C4` / `0x7C6` | `0x7CC` / `0x7CE` | Low (2013–20 chart) | Unknown |
| DSM (driver seat memory) | MS (if equipped) | ? | `0x744` | `0x74C` | Low (2013–20 chart) | Unknown (the Saudi car lists a power driver seat; memory not stated) |
| DDM (driver door) | MS (if equipped) | ? | `0x740` | `0x748` | Low (2013–20 chart) | Probably not (likely Lincoln content; inference) |
| DCSM (climate seats) | MS (if equipped) | ? | unknown | unknown | — | Probably not (inference) |
| ILCM (interior lighting) | MS (if equipped) | ? | unknown | unknown | — | Probably not (likely Lincoln content; inference) |

The manual's own lists carry these modules. HCM, ILCM, DDM, DCSM and DSP read like Lincoln MKZ / Mercury Milan content, because the same platform manual and NHTSA filing cover those cars ([PE14-030][nhtsa-pe14030]); that is an inference, not something the manual says.

## 4. Control units: Ford Expedition 2009

**Sources and confidence.**

- **Module list and bus.** These come from the 2009 Expedition workshop manual's network topology table and symptom chart ([topology][exp09-topo]; [symptom chart][exp09-sym]). The [charm.li D&O copy][exp09-charm-do] and the [pinpoint-test list][exp09-mcn] agree with them.
- **The manual covers the Lincoln Navigator too.** It marks the audio DSP as Navigator-only.
- **Its DTC index adds module variants:** APIM V1 and V2, a video parking-aid section, DATC and EMTC climate modules, and the 6R80 gearbox ([DTC index][exp09-dtcidx]).
- **Alternative scan-tool coverage.** A scan-tool maker's coverage list for the Expedition names the same family, for example PRB, LTM, RETM, RCU and VDM ([FCOM coverage][fcom-exp]).
- **IDs: same method and confidence scale as for the Fusion.** OBDb holds US 2007, 2009 and 2010 Expedition replies from `0x720`, `0x760`, `0x7E0` and `0x7E1` on the standard pins ([OBDb Ford-Expedition][obdb-exp]).

| Control unit | Bus | Protocol (expected) | Request | Response | Confidence | GCC 2009 4WD? |
|---|---|---|---|---|---|---|
| PCM | HS | J1979 + UDS | `0x7E0` | `0x7E8` | High (charts; OBDb 2009 replies) | Yes |
| TCM (6-speed automatic) | HS | J1979 + UDS? (U-codes lack failure type) | `0x7E1` | `0x7E9` | High (legislated range; OBDb 2009 replies to Mode 01 and `0x22`) | Yes |
| ABS (with AdvanceTrac/RSC) | HS | UDS? (U-codes lack failure type) | `0x760` | `0x768` | High (charts; OBDb 2009 replies) | Yes |
| IC (cluster, gateway) | HS + MS | UDS? (U-codes lack failure type) | `0x720` | `0x728` | High (charts; OBDb 2009 replies on HS pins) | Yes |
| RCM (airbags) | HS | ? (U-codes lack failure type) | `0x737` | `0x73F` | Medium (Focus, 2013–20 Fusion charts). The 2009 Mustang chart gives its RCM the address `58`, which isn't in the CAN `0x7xx` range, so check this one | Yes |
| 4X4 control module | HS (if equipped) | ? | unknown (community lists suggest `0x761`, unconfirmed) | unknown | Low | Yes (the Saudi car is 4WD-only per [DriveArabia][da-exp]) |
| VDM (vehicle dynamics) | HS (if equipped) | ? | unknown (community lists suggest `0x721`, unconfirmed) | unknown | Low | Unknown |
| APIM (SYNC) | HS + MS | UDS (some U-codes carry failure type) | `0x7D0` | `0x7D8` | Medium (Focus, 2013–20 charts; OBDb sees `0x7D0` only on 2016+ Expeditions) | Unknown (whether SYNC was offered in the GCC in 2009 wasn't found) |
| SJB / GEM (body, TPMS receiver) | MS | ? (U-codes lack failure type) | `0x726` | `0x72E` | Medium–high (Mustang 2009 and Focus charts; OBDb's 2007–10 Expedition `0x726` requests on HS pins are filed unsupported, consistent with MS-CAN) | Yes |
| HVAC (EATC or EMTC) | MS | ? | `0x733` | `0x73B` | Medium (Focus chart) | Yes |
| ACM (audio) | MS | UDS (some U-codes carry failure type) | `0x727` | `0x72F` | Medium–high (all three charts) | Yes |
| SDARS (satellite radio) | MS (if equipped) | ? | `0x782` | `0x78A` | Medium (2009 Mustang chart) | Probably not (the service was North American; inference) |
| Audio DSP | MS | UDS | `0x783` | `0x78B` | Low | No (the manual says Navigator only) |
| RCU (rear audio controls) | MS (if equipped) | ? | unknown | unknown | — | Unknown (likely with rear DVD) |
| RETM (rear entertainment) | MS (if equipped) | ? | unknown | unknown | — | Possible: rear DVD optional per [DriveArabia][da-exp] |
| LTM (power liftgate) | MS (if equipped) | ? | unknown | unknown | — | Possible: a 2006 Ford Middle East release lists a power liftgate option ([Ford ME release][ford-me-2006]) |
| PAM (rear parking aid) | MS (if equipped) | ? | `0x736` | `0x73E` | Low–medium (2013–20 Fusion chart) | Possible: "reverse sensors" optional per [DriveArabia][da-exp] |
| DSM (driver seat memory) | MS (if equipped) | ? | `0x744` | `0x74C` | Low | Unknown |
| DCSM (climate seats) | MS (if equipped) | ? | unknown | unknown | — | Unknown |
| PRB (power running boards) | MS (if equipped) | ? | unknown | unknown | — | Unknown |

No OCSM and no PSCM appear in the 2009 Expedition's lists; it has hydraulic steering. That is consistent with the Ford coverage list above.

## 5. What could block a Level 2 scan

1. **MS-CAN hardware (the real obstacle).**
   - About half of each car's modules are on MS-CAN, pins 3/11 at 125 kbit/s.
   - The IPC/IC gateway passes normal messages between the buses but isn't documented as forwarding diagnostic requests ([2012 Fusion gateway][fus12-gw]).
   - Tools reach MS-CAN modules over those pins with MS-CAN-capable hardware ([FORScan][forscan]; [STN21xx][stn]).
   - Motorphile's board needs two CAN channels, or one channel switchable between 6/14 at 500 kbit/s and 3/11 at 125 kbit/s.
2. **Protocol variants.** Some modules may not accept UDS `0x19`; see §2. This is the main software risk, and the scan must not report "no faults" when a module refuses the request.
3. **Unknown addresses.** Ford's per-car address table couldn't be read, and several Expedition modules have no sourced ID. Read-only discovery handles this: send TesterPresent or a default-session request to every 11-bit request ID in `0x700`–`0x7F7` on each bus and record which reply on ID + 8, as caringcaribou's UDS discovery does ([caringcaribou UDS][cc-uds]).
4. **Security.** None found for reading. Ford's manual lists Ford's IDS "or equivalent scan tool" as the tool for network diagnosis ([2012 Fusion network diagnosis notes][fus12-dnotes]). FORScan's DTC reading needs no licence ([FORScan][forscan]).
5. **Ignition state.** The modules must be awake: key on, engine off, car parked. CLAUDE.md rule 3 forbids testing on a moving car.

## 6. Is Level 3 reachable?

**Partly, read-only; the rest needs services that the project gates or that only Ford can provide.**

- **Reachable read-only.** Every module's stored DTCs with their status bytes, and module identity data via `0x22` (openpilot reads Ford's software-number and as-built identifiers that way, [opendbc values.py][opendbc-values]). Manufacturer data values (`0x22` DIDs) are readable, but their meanings are Ford-proprietary. OBDb publishes community-decoded ones under CC BY-SA 4.0, which would bind Motorphile to share-alike terms if reused ([OBDb Ford-Fusion][obdb-fus]).
- **Gated by CLAUDE.md rule 3.**
  - Ford's manuals call stored codes "continuous memory" DTCs ([2012 Fusion DTC charts][fus12-dtc]; [2012 Fusion inspection][fus12-notes]). Ford procedures also run module self-tests, for example after an SJB is replaced on the 2009 Expedition ([2009 Expedition SJB replacement][exp09-sjb]). On a UDS module a self-test is a routine, most likely RoutineControl `0x31` (unconfirmed), so it needs an explicit user action.
  - PATS/key functions involve Ford's outcode/incode security exchange ([Abrites][abrites]).
  - Module installation (PMI), as-built writes and reprogramming are writes. Ford's dealer software IDS covers cars up to the 2017 model year. As-built data comes from Ford's Motorcraft service site ([Gears magazine, secondary][gears]).
- **Not reachable from outside Ford.** Ford's online calibration and as-built services and its diagnostic database (fault descriptions per module, data-value definitions) are reachable only through Ford's tools or tool makers' licensed data.

## 7. Where the GCC cars may differ

- **Fusion 2012.**
  - One secondary price guide shows the Saudi car as one model: 2.5 L four-cylinder, 6-speed automatic, front-wheel drive, with no V6 or AWD. It lists SYNC, a 12-speaker Sony system, reverse sensors, tyre-pressure monitoring and a power driver seat ([DriveArabia Saudi 2012 Fusion][da-fus]).
  - That rules out the 4X4 and hybrid modules and probably the separate TCM.
  - HCM, ILCM, DDM and DCSM look like Lincoln/Mercury content, but that is an inference.
- **Expedition 2009.**
  - The same guide shows the Saudi Expedition and Expedition EL with the 5.4 L V8, 6-speed automatic and 4WD, with optional rear DVD, reverse sensors and PowerFold third row, and RSC available ([DriveArabia Saudi 2009 Expedition][da-exp]).
  - A Ford Middle East launch release for the 2007 model lists AdvanceTrac with RSC as standard, and navigation and a power liftgate as options ([Ford ME release, 2006][ford-me-2006]).
  - SDARS (North American satellite radio) is probably absent; the audio DSP is Navigator-only.
- **Emissions and Level 1.** No source was found on how GCC PCM calibrations differ: readiness monitors, EVAP, and the Mode 09 information. All the published Mode 01 replies cited here come from US cars.
- **How sure.** The US module lists and bus assignments are Ford's own text: high confidence for the bus of each module *type*. The GCC option content rests on one secondary price site and one press release: low–medium confidence. Exactly which modules a given GCC car has can only be settled by scanning it.

## Open questions for work on the cars

A reference scan with a commercial tool answers only item 7 and part of item 2 (which modules exist and answer). The rest needs bench gear on the car: an OBD-II breakout, a multimeter and a USB-to-CAN adapter that can reach both buses. The Fusion is available only in December 2026; the Expedition is not available, so its answers stay unconfirmed.

1. **Pins and buses.** Confirm the passive termination check (54–66 Ω) on 6↔14 and 3↔11, then confirm CAN traffic at 500 kbit/s on 6/14 and 125 kbit/s on 3/11 (listen-only, key on, engine off).
2. **Who answers.** Sweep `0x700`–`0x7F7` on both buses with a harmless read and record every request→response pair. Compare with the tables above, especially the unknown IDs: Expedition 4X4, VDM, LTM, RETM, RCU, PRB, DCSM; Fusion ILCM, DCSM.
3. **Gateway behaviour.** Do the IPC/IC and the APIM answer diagnostics on both buses or one? Does any MS-CAN module answer through the gateway from pins 6/14?
4. **DTC service per module.** For each module, record whether `0x19 0x02` works or comes back with a "not supported" negative response. If it's refused, find which older read works (for example KWP-style `0x18`). Optionally capture a FORScan session on the same car into `captures/private/` (never committed) to see what Ford-capable tools send.
5. **DTC format.** Two-byte versus three-byte DTCs per module, and the status bits used.
6. **Level 1 on GCC calibrations.** Mode 01 PID `0x01`/`0x41` readiness support, Mode 03/07, Mode 09 support. Don't store the VIN that Mode 09 returns.
7. **Fitted options.** Which optional modules each GCC car really has (SYNC/APIM, OCSM, TPMS, DSP, PAM, LTM, RETM).

## Confidence

**Medium overall.**

- **High** for the bus picture. Ford's manual text names exactly HS-CAN and MS-CAN for both cars, the IPC/IC as sole gateway, and each module's bus.
- **Medium** for pins and speeds. They come from Ford and tool-maker convention rather than these cars' wiring diagrams.
- **Medium–low** for many CAN IDs. They come from sister-car Ford charts and published real-car replies. Only PCM, TCM, ABS and cluster are seen answering on these model years.
- **Low** for which DTC service each module accepts and for GCC option content.

The Ford manual pages were read through third-party mirrors of commercial repair databases (charm.li / Operation CHARM, LEMON, autorepairshq, workshop-manuals.com, ffguide, fofusion2). They reproduce Ford's text but are unofficial and can garble tables; one termination table here is visibly garbled.

## Leads (not sources)

- **dotGiff/car-diag issues [#79][lead-cd79], [#80][lead-cd80], [#81][lead-cd81].** Another hobby project targeting the 2010–12 Fusion. Its tables agree with most IDs above. One issue cites a community log of an ACM answering `0x19` with three-byte DTCs. No car test is recorded there yet.
- **[carcoding.app Ford ECU map][lead-carcoding].** A Ford-wide ID list from an app's database, with no model years. It is the only place the `0x761` (transfer case) and `0x721` (VDM) guesses come from.
- **[FORScan forum: PSCM on a 2011 Fusion][lead-forscan-pscm].** Forum thread, unconfirmed.

## Sources

Ford workshop-manual text (via third-party mirrors; near-primary):

- Ford 2012 Fusion WSM, Information Bus, Description and Operation (charm.li). <https://charm.li/Ford/2012/Fusion%20FWD%20L4-2.5L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/Description%20and%20Operation/> (checked 2026-12-06)
- Ford 2012 Fusion WSM, Information Bus index with pinpoint tests (charm.li). <https://charm.li/Ford/2012/Fusion%20FWD%20L4-2.5L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/> (checked 2026-12-06)
- Ford 2012 Fusion WSM, Communications Network, Network Topology (LEMON). <https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Network%20Topology/> (checked 2026-12-06)
- Ford 2012 Fusion WSM, Gateway Module (LEMON). <https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Gateway%20Module/> (checked 2026-12-06)
- Ford 2012 Fusion WSM, Module Communications Network index (LEMON). <https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/> (checked 2026-12-06)
- Ford 2012 Fusion WSM, Communications Network DTC Charts (LEMON). <https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/DTC%20Charts/> (checked 2026-12-06)
- Ford 2012 Fusion WSM, Communications Network diagnosis, Notes (special tools) (LEMON). <https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/Notes/> (checked 2026-12-06)
- Ford 2012 Fusion WSM, Communications Network, Inspection and Verification (LEMON). <https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/Inspection%20and%20Verification> (checked 2026-12-06)
- Ford 2009 Fusion WSM, Information Bus, Description and Operation (autorepairshq mirror). <https://manuals.autorepairshq.com/Ford/2009/Fusion%20AWD%20L4-2.3L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/Description%20and%20Operation> (checked 2026-12-06)
- Ford 2009 Expedition WSM, Communications Network, Network Topology (LEMON). <https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Network%20Topology/> (checked 2026-12-06)
- Ford 2009 Expedition WSM, Communications Network, Notes (LEMON). <https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Notes/> (checked 2026-12-06)
- Ford 2009 Expedition WSM, Communications Network, Symptom Chart (LEMON). <https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/Symptom%20Chart> (checked 2026-12-06)
- Ford 2009 Expedition WSM, Module Communications Network index (LEMON). <https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/> (checked 2026-12-06)
- Ford 2009 Expedition WSM, Information Bus, Description and Operation (charm.li). <https://charm.li/Ford/2009/Expedition%202WD%20V8-5.4L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/Description%20and%20Operation/> (checked 2026-12-06)
- Ford 2009 Expedition WSM, DTC index, Module Communications Network (LEMON). <https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Quick%20Lookups/DTC%20Index/Module%20Communications%20Network%20Systems%20DTCS/> (checked 2026-12-06)
- Ford 2009 Expedition WSM, DTC index (LEMON). <https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Quick%20Lookups/DTC%20Index/> (checked 2026-12-06)
- Ford 2009 Expedition WSM, Smart Junction Box removal and installation (workshop-manuals.com mirror). <https://workshop-manuals.com/ford/expedition_2wd/v8-5.4l/power_and_ground_distribution/relays_and_modules_power_and_ground_distribution/power_distribution_module/component_information/service_and_repair/> (checked 2026-12-06)
- Ford 2009 Mustang WSM 418-01 Module Configuration, module chart (forum-hosted PDF, revision 2008-05-23). <https://themustangsource.com/forums/attachments/repair-service-help-739/2009-gt500-smart-junction-box-issues-550845/2009-mustang418-01moduleconfigurationdiagnoses-217272d1703021066> (checked 2026-12-06)
- Ford Focus WSM, Module Configuration and Parameter Chart (ffguide.net; generation not stated). <https://www.ffguide.net/module_configuration_diagnosis_and_testing-687.html> (checked 2026-12-06)
- Ford Fusion 2013–2020 WSM, Module Configuration chart (fofusion2.com). <https://www.fofusion2.com/ford_fusion_module_configuration_system_operation_and_component_description_description_and_operation-2618.html> (checked 2026-12-06)

Ford documents filed with NHTSA (primary):

- Ford response to NHTSA PE14-030 (EPAS, 2010–2012 Fusion/MKZ, 2010–2011 Milan), quoting WSM 211-00A. <https://static.nhtsa.gov/odi/inv/2014/INRD-PE14030-61127P.pdf> (checked 2026-12-06)
- Ford General Service Bulletin "No Network Communication" (2015), filed in NHTSA EA17-004. <https://static.nhtsa.gov/odi/inv/2017/INRD-EA17004-10136.pdf> (checked 2026-12-06)

Ford and tool-maker documentation:

- OpenXC (Ford), Vehicle Interface hardware. <https://openxcplatform.com/vehicle-interface/hardware.html> (checked 2026-12-06)
- OpenXC (Ford), Vehicle Interface concepts. <https://openxcplatform.com/vehicle-interface/concepts.html> (checked 2026-12-06)
- Abrites, Diagnostics for Ford/Mazda User Manual v3.8. <https://abrites.com/uploads/canonical/1590063933/355/> (checked 2026-12-06)
- OBDLink MX Protocol Commands (2011-12-29). <https://www.scantool.net/downloads/118/mx_protocol_commands.pdf> (checked 2026-12-06)
- OBD Solutions, STN21XX datasheet rev. C (2019-02-12). <https://www.scantool.net/scantool/downloads/206/stn2120-ds.pdf> (checked 2026-12-06)
- FORScan home page (protocols, adapters, functions). <https://forscan.org/home.html> (checked 2026-12-06)
- obdtester FCOM coverage list, Ford Expedition. <https://obdtester.com/fcom-diagnostics-coverage/ford/expedition> (checked 2026-12-06)
- NI Automotive Diagnostic Command Set, KWP2000 ReadDTCByStatus. <https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-labview-api-ref/page/readdtcbystatus-vi.html> (checked 2026-12-06)

Open-source code and data:

- OBDb, Ford-Fusion signal sets and test cases (commit `01872c755069127282b8ea06fb45f4fbe14c8584`, CC BY-SA 4.0). <https://github.com/OBDb/Ford-Fusion> (checked 2026-12-06)
- OBDb, Ford-Expedition signal sets and test cases (commit `269bdad16c2d17992eb1c7db9143145b95d038b8`, CC BY-SA 4.0). <https://github.com/OBDb/Ford-Expedition> (checked 2026-12-06)
- commaai/opendbc, `opendbc/car/ford/values.py` (commit `7ee5b97b6e8b6d456c2c257bf55ec481d99de42c`). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ford/values.py> (checked 2026-12-06)
- commaai/opendbc, `opendbc/car/ford/fingerprints.py` (same commit). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ford/fingerprints.py> (checked 2026-12-06)
- commaai/opendbc, `opendbc/car/fw_query_definitions.py` (same commit; default response offset 0x8). <https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_query_definitions.py> (checked 2026-12-06)
- python-udsoncan, services reference. <https://udsoncan.readthedocs.io/en/latest/udsoncan/services.html> (checked 2026-12-06)
- caringcaribou, UDS module documentation. <https://github.com/CaringCaribou/caringcaribou/blob/master/documentation/uds.md> (checked 2026-12-06)

Standard summaries:

- Wikipedia, OBD-II PIDs (ISO 15765-4 addressing summary). <https://en.wikipedia.org/wiki/OBD-II_PIDs> (checked 2026-12-06)
- Wikipedia, On-board diagnostics (SAE J1962 pinout summary). <https://en.wikipedia.org/wiki/On-board_diagnostics> (checked 2026-12-06)

Market content (secondary):

- DriveArabia, 2012 Ford Fusion, Saudi Arabia prices and specs. <https://www.drivearabia.com/carprices/ksa/ford/ford-fusion/2012/> (checked 2026-12-06)
- DriveArabia, 2009 Ford Expedition, Saudi Arabia prices and specs. <https://new.drivearabia.com/carprices/ksa/ford/ford-expedition/2009> (checked 2026-12-06)
- Ford Middle East release on the 2007 Expedition (2006-11-08, republished by Al Bawaba). <https://www.albawaba.com/news/2007-ford-expedition-bolder-more-capable-and-offers-more-standard-safety-features> (checked 2026-12-06)
- Gears magazine, "Programming Part II: Ford" (2020). <https://gearsmagazine.com/magazine/programming-part-ii-ford/> (checked 2026-12-06)

Leads (not sources):

- dotGiff/car-diag issue #79. <https://github.com/dotGiff/car-diag/issues/79> (checked 2026-12-06)
- dotGiff/car-diag issue #80. <https://github.com/dotGiff/car-diag/issues/80> (checked 2026-12-06)
- dotGiff/car-diag issue #81. <https://github.com/dotGiff/car-diag/issues/81> (checked 2026-12-06)
- carcoding.app, Ford ECU map. <https://carcoding.app/en/ecu/brand/ford/> (checked 2026-12-06)
- FORScan forum, "Cannot connect to PSCM module - 2011 Fusion". <https://forum.forscan.org/viewtopic.php?t=22690> (not opened; search result only, 2026-12-06)

[fus12-do]: https://charm.li/Ford/2012/Fusion%20FWD%20L4-2.5L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/Description%20and%20Operation/
[fus12-charm-idx]: https://charm.li/Ford/2012/Fusion%20FWD%20L4-2.5L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/
[fus12-topo]: https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Network%20Topology/
[fus12-gw]: https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Gateway%20Module/
[fus12-mcn]: https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/
[fus12-dtc]: https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/DTC%20Charts/
[fus12-dnotes]: https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/Notes/
[exp09-sjb]: https://workshop-manuals.com/ford/expedition_2wd/v8-5.4l/power_and_ground_distribution/relays_and_modules_power_and_ground_distribution/power_distribution_module/component_information/service_and_repair/
[fus12-notes]: https://lemon-manuals.la/Ford/2012/Fusion%20Hybrid/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/Inspection%20and%20Verification
[fus09-do]: https://manuals.autorepairshq.com/Ford/2009/Fusion%20AWD%20L4-2.3L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/Description%20and%20Operation
[exp09-topo]: https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Network%20Topology/
[exp09-notes]: https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Description%20And%20Operation/Communications%20Network/Notes/
[exp09-sym]: https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/Diagnosis%20And%20Testing/Communications%20Network/Symptom%20Chart
[exp09-mcn]: https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Accessories%20%26%20Equipment/Communication%20Devices/Module%20Communications%20Network/
[exp09-charm-do]: https://charm.li/Ford/2009/Expedition%202WD%20V8-5.4L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Information%20Bus/Description%20and%20Operation/
[exp09-udtc]: https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Quick%20Lookups/DTC%20Index/Module%20Communications%20Network%20Systems%20DTCS/
[exp09-dtcidx]: https://lemon-manuals.la/Ford/2009/Expedition%20RWD/Repair%20and%20Diagnosis/Quick%20Lookups/DTC%20Index/
[mus09-chart]: https://themustangsource.com/forums/attachments/repair-service-help-739/2009-gt500-smart-junction-box-issues-550845/2009-mustang418-01moduleconfigurationdiagnoses-217272d1703021066
[focus-chart]: https://www.ffguide.net/module_configuration_diagnosis_and_testing-687.html
[fus13-chart]: https://www.fofusion2.com/ford_fusion_module_configuration_system_operation_and_component_description_description_and_operation-2618.html
[nhtsa-pe14030]: https://static.nhtsa.gov/odi/inv/2014/INRD-PE14030-61127P.pdf
[ford-gsb]: https://static.nhtsa.gov/odi/inv/2017/INRD-EA17004-10136.pdf
[openxc-hw]: https://openxcplatform.com/vehicle-interface/hardware.html
[openxc-con]: https://openxcplatform.com/vehicle-interface/concepts.html
[abrites]: https://abrites.com/uploads/canonical/1590063933/355/
[mx-cmds]: https://www.scantool.net/downloads/118/mx_protocol_commands.pdf
[stn]: https://www.scantool.net/scantool/downloads/206/stn2120-ds.pdf
[forscan]: https://forscan.org/home.html
[fcom-exp]: https://obdtester.com/fcom-diagnostics-coverage/ford/expedition
[ni-kwp]: https://www.ni.com/docs/en-US/bundle/automotive-diagnostic-command-set-toolkit-labview-api-ref/page/readdtcbystatus-vi.html
[obdb-fus]: https://github.com/OBDb/Ford-Fusion
[obdb-exp]: https://github.com/OBDb/Ford-Expedition
[opendbc-values]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ford/values.py
[opendbc-fp]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/ford/fingerprints.py
[opendbc-fwq]: https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_query_definitions.py
[udsoncan]: https://udsoncan.readthedocs.io/en/latest/udsoncan/services.html
[cc-uds]: https://github.com/CaringCaribou/caringcaribou/blob/master/documentation/uds.md
[wiki-pids]: https://en.wikipedia.org/wiki/OBD-II_PIDs
[wiki-obd]: https://en.wikipedia.org/wiki/On-board_diagnostics
[da-fus]: https://www.drivearabia.com/carprices/ksa/ford/ford-fusion/2012/
[da-exp]: https://new.drivearabia.com/carprices/ksa/ford/ford-expedition/2009
[ford-me-2006]: https://www.albawaba.com/news/2007-ford-expedition-bolder-more-capable-and-offers-more-standard-safety-features
[gears]: https://gearsmagazine.com/magazine/programming-part-ii-ford/
[lead-cd79]: https://github.com/dotGiff/car-diag/issues/79
[lead-cd80]: https://github.com/dotGiff/car-diag/issues/80
[lead-cd81]: https://github.com/dotGiff/car-diag/issues/81
[lead-carcoding]: https://carcoding.app/en/ecu/brand/ford/
[lead-forscan-pscm]: https://forum.forscan.org/viewtopic.php?t=22690
