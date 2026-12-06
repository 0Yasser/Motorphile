# How the Hyundai Elantras expose their control units

Ticket: How the Hyundai Elantras expose their control units (#5)

**Question.** The two reference cars are a 2015 Hyundai Elantra (GCC, Gulf spec) and a 2025 Hyundai Elantra (China market). For each one: which buses reach the OBD-II connector (pins, CAN or CAN FD, bit rates, K-line)? Which diagnostic protocols do the control units speak? Which control units exist, and on which request and response CAN IDs? Does a security gateway stop a third-party Level 2 scan, and does Level 3 look reachable? Does the 2025 car need CAN FD on the OBD port? Where do the GCC and China cars differ from the better-documented US, EU and Korean cars, and how sure are the sources?

**Research only: nothing here is built yet.** All sources were checked on 2026-12-06 unless a line says otherwise. No vehicle data from a real car is reproduced here. Where an open dataset holds real-car responses, this note gives only which addresses and services answered, never the values.

## Short answer

**Elantra 2015, GCC (generation MD).**
- The OBD connector carries classic CAN with 11-bit IDs on pins 6/14. The rate is probably 500 kbit/s, but no source we found states it for the MD.
- The engine, transmission, ABS/ESC, steering (MDPS) and TPMS units answer there. Apart from the OBD-II services, they speak KWP2000-style services on CAN (0x21) and don't answer UDS 0x22.
- The body units (BCM, smart key, cluster, A/C, audio) did not answer on the addresses newer Hyundais use. They may sit on B-CAN or M-CAN, or on K-line (pin 7). This is **unconfirmed**.
- No CAN FD. No security gateway was found.
- Level 2 needs at least classic CAN and KWP2000 on CAN. It may also need K-line, or the OEM-pin CAN buses, to reach the body units.

**Elantra 2025, China (Beijing Hyundai CN7 facelift, launched August 2023).**
- The OBD connector is expected to carry classic CAN on pins 6/14, carrying UDS (ISO 14229) and China 6 OBD (ISO 15765-4).
- The control units are expected on the standard Hyundai addresses: 0x7E0, 0x7E1, 0x7D1, 0x7D4, 0x7C4, 0x7D0, 0x7C6, 0x7B3, 0x7A0 and 0x770. US cars of the same generation answer unauthenticated UDS reads on all of these through the OBD port.
- **CAN FD on the OBD port: probably not**, but this is not confirmed for the China car. One unconfirmed report says the China car's radar CAN is CAN FD, which is an internal bus.
- Hyundai's security gateway, where fitted, blocks actuator tests, special functions, coding and calibration. Sources say it does not block reading fault codes. China's new cybersecurity rule GB 44495-2024 targets writes, not reads.
- So Level 2 looks reachable. Level 3 likely needs OEM certificates or credentials. Neither car has been seen by us directly. Work on the cars has to confirm all of this (see "What work on the cars must settle").

## Which cars these are

- **2015 GCC Elantra = fifth generation, MD.** Launch's Hyundai function list has an "Elantra(MD)" row for its General (non-US) area covering 2012–2016, with 1.6, 1.8 and 2.0 MPI petrol engines (and a 1.6 diesel). It is separate from the USA-area MD/UD rows ([Launch HYUNDAI V01.15 function list](https://cdn.shopify.com/s/files/1/0085/7699/1298/files/HYUNDAI_V01.15_Diagnostic_Function_List_FULL.pdf), checked 2026-12-06). No source found lists GCC trims or options. Treat ESC, TPMS, smart key and automatic A/C as per-car options until the reference car shows them.
- **2025 China Elantra = Beijing Hyundai's facelifted seventh generation (CN7), built in China.**
  - Beijing Hyundai launched it at the Chengdu motor show on 2023-08-25. It has a 1.5-litre multipoint-injection engine and a CVT, on Hyundai's third-generation platform ([China Daily, 2023-08-28](https://www.chinadaily.com.cn/a/202308/28/WS64ec5f4ba31035260b81ea1b.html)).
  - Beijing Hyundai's Elantra site lists an 84.5 kW 1.5 L engine, a CVT, and 17 driver-assistance functions, including FCA-JT, HDA and LKA. It also lists two 10.25-inch screens, a connected-car system built with a Chinese telecom company with OTA updates, and a Bluetooth phone key ([elantra.beijing-hyundai.com.cn](https://elantra.beijing-hyundai.com.cn/)).
  - It is **not** the next generation. That one appeared in an MIIT filing in October 2026, with a 2,750 mm wheelbase against CN7's 2,720 mm ([ifeng/IT之家, 2026-10-16](https://tech.ifeng.com/c/8xH0F3ptcxi)).
  - Chinese model-year labels don't follow the build year. Sohu's database lists the 1.5 CVT car as 2023款 and 2026款 ([Sohu Auto](https://db.auto.sohu.com/model_1988)). The facelift is the car Motorphile's reference car most likely is.
  - Hyundai's internal code for the China version (some call it "CN7C") was not found in any source.

## How to read the confidence column

- **High**: a primary source or real-car data for this generation **and** this market.
- **Medium**: real-car data or OEM documents for this generation in another market (US, EU, Korea, Australia), or for a Beijing Hyundai car of the same era.
- **Low**: inference from other Hyundai/Kia cars, or a single unconfirmed report.

The open datasets used:

- **commaai/opendbc** (openpilot's car layer) reads firmware versions from Hyundai control units. It uses UDS ReadDataByIdentifier 0xF100 and expects each response on the request ID + 8 ([opendbc `values.py` L736–799](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L736-L799), [`fw_query_definitions.py`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_query_definitions.py)). Its firmware table lists which address answered on real cars.
- **OBDb** (`OBDb/Hyundai-Elantra`) holds test cases built from real cars' responses, by model year. Each records which request header got data back ([OBDb Hyundai-Elantra @3599d32](https://github.com/OBDb/Hyundai-Elantra/tree/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases)). OBDb doesn't record the market. Its data is CC BY-SA 4.0, and the project asks anyone shipping a product with it to contact them first ([OBDb README](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/README.md)). This note only cites it.

## Elantra 2015, GCC (MD)

### Buses at the OBD-II connector

- **Pins 6 (CAN-H) / 14 (CAN-L): classic CAN, 11-bit IDs.**
  - The OBD connector pin roles used here (6/14 CAN, 7 K-line, 15 L-line, 16 battery, 4/5 ground) come from the ELM327 datasheet's J1962 example circuit ([ELM327 datasheet](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf)).
  - ISO 15765-4 OBD runs at 250 or 500 kbit/s with 11- or 29-bit IDs (same datasheet, protocols 6–9).
  - OBDb test cases for MY2013–2015 Elantras show the units answering on 11-bit IDs 0x7E8, 0x7E9, 0x7D9, 0x7DC and 0x7DE ([OBDb MY2014 command support](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases/2014/command_support.yaml), [MY2015](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases/2015/command_support.yaml)).
  - **Bit rate: 500 kbit/s expected, not confirmed.** No source we found states it for the MD.
- **Pin 7 (K-line): unconfirmed.**
  - A commercial wiring-diagram index for the 2012 Elantra lists K-line among the data lines, alongside B-CAN, C-CAN, M-CAN and a "CCP" CAN. It does not say which of them reach the connector ([portal-diagnostov listing](https://portal-diagnostov.com/computer-data-lines-hyundai-elantra-gls-2012-system-wiring-diagrams)). This is a secondary source: a lead only.
- **Other CAN buses on manufacturer pins: unconfirmed.** A technician on diag.net read a 2017 (AD) Elantra diagram as putting M-CAN on a connector pin; he later found he had misread the pin positions, so which pin carries it is unclear ([diag.net thread](https://diag.net/discussion/sw7clmfwjn3fbw6y5nxf9rxbjc)). That is a forum lead and a different generation. If the MD does the same, its body units could be on OEM pins (1, 3, 8, 9, 11, 12, 13) rather than behind a gateway.
- **Gateway: none found.**
  - A September 2015 service document for the 2016MY Kia Sorento (UM) describes a central gateway built into the IGPM. It has a dedicated D-CAN for diagnostics and separate C-, P-, B- and M-CAN buses ([PS423, NHTSA copy](https://static.nhtsa.gov/odi/tsbs/2015/MC-10089105-5448.pdf)).
  - The MD (2010–2016) dates from before that on Hyundai's compact cars. No document we found shows a gateway on it. We infer the C-CAN is wired straight to pins 6/14.
- **CAN FD: no.** Nothing in this generation uses it. The first CAN FD Hyundai/Kia platforms in opendbc are 2021+ models ([opendbc `values.py`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L171-L176)).

### Protocols

- **OBD-II (ISO 15765-4)**: the engine (0x7E0) answers mode 01 PIDs, and the transmission (0x7E1) answers mode 01 readiness ([OBDb MY2015](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases/2015/command_support.yaml)).
- **KWP2000-style services over ISO-TP on CAN.**
  - On MY2013–2015 cars, the engine, ABS/ESC, MDPS and the 0x7D6 unit returned data for service 0x21 (ReadDataByLocalIdentifier). opendbc uses 0x21 for its KWP2000 queries ([`fw_query_definitions.py`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_query_definitions.py)).
  - The same units did **not** return data for UDS 0x22 requests (e.g. 0x22 0104 on 0x7D1, 0x22 0101 on 0x7D4, 0x22 E001 on 0x7E0) ([OBDb MY2013–2015](https://github.com/OBDb/Hyundai-Elantra/tree/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases)).
  - The next generation (AD, 2017–2020) answers UDS 0x22 on most units but still uses 0x21 on the MDPS (same dataset). So the switch to UDS happened at the AD generation.
- **Fault-code reading: not observed in any open data.** The KWP2000 read-DTC service (0x18) is the likely route for the KWP units, but this is unverified. The scan must try 0x18 and UDS 0x19 0x02, both read-only, on each address.

### Control units

| Control unit | Bus | Protocol | Request ID | Response ID | Confidence |
|---|---|---|---|---|---|
| Engine (ECM) | CAN, pins 6/14 | OBD-II + KWP2000-style 0x21 | 0x7E0 (0x7DF functional) | 0x7E8 | Medium (OBDb, MY2013–2015, market not recorded) |
| Automatic transmission (TCM; automatics only) | CAN, pins 6/14 | OBD-II (mode 01); enhanced protocol unknown | 0x7E1 | 0x7E9 | Medium (OBDb) |
| ABS / ESC | CAN, pins 6/14 | KWP2000-style 0x21 | 0x7D1 | 0x7D9 | Medium (OBDb) |
| Steering (MDPS) | CAN, pins 6/14 | KWP2000-style 0x21 | 0x7D4 | 0x7DC | Medium (OBDb) |
| TPMS (if fitted) | CAN, pins 6/14 | KWP2000-style 0x21 0x06 returns tyre pressures and temperatures | 0x7D6 | 0x7DE | Low (OBDb MY2014–2015; role inferred from the data, GCC fitment unknown) |
| Airbag (SRS) | probably CAN | unknown | 0x7D2? | 0x7DA? | Low (common Hyundai assignment, **not verified** in any source found) |
| BCM / smart key / immobilizer / cluster / A/C / audio | B-CAN, M-CAN or K-line? | unknown | unknown | unknown | Low: 0x7A0 (BCM) and 0x7C6 (cluster), which answer on 2016+ Elantras, gave no data on MY2013–2015 cars ([OBDb](https://github.com/OBDb/Hyundai-Elantra/tree/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases)) |

### Where the GCC car may differ

- **Addressing probably doesn't change by market; software does.**
  - Hyundai units carry a market code in their software ID: USA, EUR, KOR, CHN, AUS, GEN, and **MES** (Middle East) appear among the camera IDs in opendbc.
  - Middle-East-market units (on a 2022 Azera and a 2022 Santa Fe) answered on the same 0x7C4 address as other markets ([opendbc `fingerprints.py` L18–21, L309](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/fingerprints.py#L18-L21)).
  - These are newer cars, so for the MD it is an inference.
- **Level 1 may be partial.**
  - We found no OBD mandate covering GCC cars in 2015. The GSO adopted ISO 15765-4 as a Gulf Standard on 2014-12-25, but a standard isn't a regulation ([GSO ISO 15765-4:2014](https://www.gso.org.sa/store/standards/GSO:672156?lang=en)).
  - The UAE only requires Euro 6b for new models from 2026-01-01 ([GSO/UAE workshop, 2025-09-18](https://www.gso.org.sa/wp-content/uploads/2025/11/Workshop-The-Implementation-of-new-vehicle-emission-limits-in-the-UAE.pdf)).
  - The GCC ECM may run a non-OBD General calibration with fewer PIDs or readiness monitors. This is unconfirmed; the scan should list supported PIDs (mode 01 PID 0x00).
- **Options.** TPMS, ESC versus plain ABS, smart key and automatic climate vary by trim. GCC fitment isn't documented in any source found.

## Elantra 2025, China (CN7 facelift)

### Buses at the OBD-II connector

- **Pins 6/14: classic CAN, 11-bit IDs, expected.**
  - OBDb test cases for MY2021–2026 Elantras show 10 units answering UDS reads through the OBD port: 0x770, 0x7A0, 0x7B3, 0x7C6, 0x7D1, 0x7D4, 0x7E0 and 0x7E1, plus 0x7E2 and 0x7E4 on hybrids. They answer in classic 8-byte ISO-TP frames ([OBDb MY2025 command support](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases/2025/command_support.yaml)).
  - Even the Ioniq 5, a CAN FD platform in opendbc, answers at the OBD port in classic 8-byte frames ([OBDb Hyundai-Ioniq-5 test cases @8007c89](https://github.com/OBDb/Hyundai-Ioniq-5/tree/8007c89154534c2aad881f66a124cc4a18d7fcd1/tests/test_cases), [opendbc `values.py` L359](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L359)). Inference: Hyundai's gateway gives the OBD port classic CAN even when buses inside use CAN FD.
  - The China car itself is unseen.
- **Bit rate: 500 kbit/s nominal expected.** comma's panda runs every bus at 500 kbit/s nominal and 2 Mbit/s CAN FD data rate by default ([panda `can_common.h` L118–120](https://github.com/commaai/panda/blob/2ac5253ddb7f7533b7f082796cb7016ef71fdd1e/board/drivers/can_common.h#L118-L120)), and opendbc doesn't override this for Hyundai. So Hyundai buses, CAN FD ones included, very likely run at those rates. This is an inference.
- **CAN FD inside the car: global facelift no, China facelift possibly on one bus.**
  - An open opendbc port of the 2024–25 Elantra (US, Australian and Canadian data) declares the facelift a classic-CAN platform ([opendbc PR #1537 head e251ee4, `values.py` L213–217](https://github.com/commaai/opendbc/blob/e251ee45e20e85bbecb658c03968d13f519c5034/opendbc/car/hyundai/values.py#L213-L217)). It is unmerged.
  - One comment on that PR says the 2024 Chinese-market Elantra's radar CAN is CAN FD ([PR #1537 discussion](https://github.com/commaai/opendbc/pull/1537), comment undated in the page view). This is **unconfirmed**. It is the radar's own bus, reached at the camera, not the OBD port.
  - The China-only Kia Carnival is CAN FD inside, but its global platform is too ([opendbc `values.py` L556–560](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L556-L560)).
- **K-line: none expected.** No CN7 dataset uses it. Check whether pin 7 is populated.
- **DoIP (Ethernet diagnostics): no evidence.** Check whether pins 3/11/12/13 are populated.
- **Gateway in the path: likely.**
  - CN7 has an "ICU" (Integrated Central Control Unit). Hyundai's service campaigns for it list DTCs named for CAN time-outs, including one called "Gateway" ([TSB 21-01-056H, July 2021](https://static.nhtsa.gov/odi/tsbs/2021/MC-10200074-0001.pdf), [TSB 22-01-076H-1, Oct 2022](https://static.nhtsa.gov/odi/tsbs/2022/MC-10225460-0001.pdf)).
  - opendbc notes the CN7's ABS answers only through the OBD-port connection, not on the camera's bus ([`values.py` L783–787](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L783-L787)). Requests at the port therefore reach units on more than one internal bus.
  - Which unit routes them is not confirmed.

### Protocols

- **OBD-II (ISO 15765-4).**
  - China 6 OBD is based on California OBD II. China 6a applied nationwide from 2021-01-01 and 6b from July 2023 ([DieselNet China light-duty, rev. 2026.04](https://dieselnet.com/standards/cn/ld.php)).
  - US CN7 cars answer the functional 0x7DF request and a wide set of mode 01 PIDs ([OBDb MY2025](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases/2025/command_support.yaml)).
  - Level 1 on the China car should be complete. This is an inference from the regulation.
- **UDS (ISO 14229) on every unit seen.**
  - The camera, radar, ESC and MDPS answer ReadDataByIdentifier 0xF100 with a software ID ([opendbc `fingerprints.py` L939–968](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/fingerprints.py#L939-L968)).
  - The body, cluster, HVAC, ESC, MDPS, engine and transmission units answer 0x22 reads ([OBDb MY2021–2026](https://github.com/OBDb/Hyundai-Elantra/tree/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases)).
  - None of them answered the old KWP2000-style 0x21 on MY2021+ cars.
- **Fault codes: UDS 0x19 expected, not observed in open data.** Confirm in the scan.

### Control units

The US, Australian and Canadian facelift (2024–25) shows the same four ADAS and chassis addresses as the 2021–23 car ([opendbc PR #1537 `fingerprints.py` L944–957](https://github.com/commaai/opendbc/blob/e251ee45e20e85bbecb658c03968d13f519c5034/opendbc/car/hyundai/fingerprints.py#L944-L957)). On the facelift the camera runs cruise control, and the radar is a plain sensor.

| Control unit | Bus | Protocol | Request ID | Response ID | Confidence |
|---|---|---|---|---|---|
| Engine (ECM; 1.5 MPi in China) | OBD-port CAN | OBD-II + UDS | 0x7E0 (0x7DF functional) | 0x7E8 | Medium (US CN7 data; China calibration unseen) |
| Transmission (TCM; CVT/IVT) | OBD-port CAN | OBD-II + UDS | 0x7E1 | 0x7E9 | Medium (OBDb) |
| ESC / ABS | OBD-port CAN | UDS | 0x7D1 | 0x7D9 | Medium (opendbc + OBDb, US) |
| Steering (MDPS) | OBD-port CAN | UDS | 0x7D4 | 0x7DC | Medium (opendbc + OBDb, US) |
| Front camera (MFC: lane keeping, collision avoidance) | OBD-port CAN | UDS | 0x7C4 | 0x7CC | Medium (opendbc, US/EU/AUS/CAN units) |
| Front radar (cruise, HDA trims) | OBD-port CAN | UDS | 0x7D0 | 0x7D8 | Medium for equipped trims. The China car's radar may differ (CAN FD report above) |
| Instrument cluster | OBD-port CAN | UDS | 0x7C6 | 0x7CE | Medium (OBDb; opendbc lists 0x7C6 as cluster) |
| HVAC control | OBD-port CAN | UDS | 0x7B3 | 0x7BB | Medium (OBDb; opendbc lists 0x7B3 as HVAC) |
| Body control (BCM/IBU, with TPMS data) | OBD-port CAN | UDS | 0x7A0 | 0x7A8 | Medium (OBDb: tyre data and "body control" type) |
| ICU / junction box (door, lock and lamp status) | OBD-port CAN | UDS | 0x770 | 0x778 | Medium (OBDb) |
| Airbag (SRS) | probably OBD-port CAN | UDS expected | 0x7D2? | 0x7DA? | Low (**not verified** in any source found) |
| Parking assist | OBD-port CAN? | UDS | 0x7B1? | 0x7B9? | Low (opendbc: "may exist on all platforms", [`values.py` L792](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L790-L796)) |
| Corner radar (blind spot), if fitted | OBD-port CAN? | UDS | 0x7B7? | 0x7BF? | Low (opendbc extra address, not seen on CN7) |
| Head unit / connected system (China-specific) | M-CAN via gateway? | UDS? | 0x780? | 0x788? | Low. A 2015 Hyundai multimedia-CAN DBC defines head-unit physical diagnostic messages on these IDs ([opendbc `hyundai_2015_mcan.dbc`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/hyundai_2015_mcan.dbc)), model unstated |

Not on the China 1.5 MPi car, or not answering:
- 0x7E2/0x7EA (hybrid control) and 0x7E4/0x7EC (hybrid battery) appear only on hybrid model years.
- 0x7E7/0x7EF answered wheel-speed reads only in model years whose data include hybrids; its role is unclear.
- 0x7D6 (the old TPMS address) and 0x744 gave no data on MY2021+ cars ([OBDb](https://github.com/OBDb/Hyundai-Elantra/tree/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases)).

**A China-built analogue.** The Beijing Hyundai Custin (2023, camera software marked CHN) is a classic-CAN car in opendbc. It answered UDS 0xF100 reads on 0x7C4, 0x7D0, 0x7D1 and 0x7D4, with the ABS answering only through the OBD port ([`fingerprints.py` L357–370](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/fingerprints.py#L357-L370), [`values.py` L390, L783–787](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py#L783-L787)). This supports the expectation that China-built Hyundais keep the global addressing.

### Security gateway and Level 2 / Level 3

**What Hyundai/Kia's gateway restricts:**
- CarmanScan's DAP4CS add-on lists Hyundai/Kia/Genesis models with a security gateway "since 2018". **Elantra is on the list**, with no years or markets given. Without authorisation, the gateway refuses **special functions and actuator tests** with NRC 0x33. Authorisation uses certificates Hyundai/Kia issue to approved tool makers, checked offline ([DAP4CS SGW page](https://dap4cs.com/sgw)).
- Hella Gutmann says that on newer Kias, **reading and deleting fault codes and viewing parameters work without authentication**, while camera calibration and injector coding need the gateway unlocked ([Hella Gutmann, 2025-02-27](https://www.hella.com/techworld/au/lounge/cyber_security_management_renault_kia)).
- Hyundai Motor America says bi-directional tests and special functions need a NASTF credential, and immobiliser and smart-key work needs PINs available only to registered security professionals ([Hyundai J2534 Diagnostic Tool page, 2025-10-20](https://hyundaitechinfo.com/external/files/j2534_diagnostics_and_reprogramming/J2534_Diagnostics.pdf)).
- Hunter dates Hyundai/Kia/Genesis gateways from 2018+ ([Hunter SGW handout, rev. 07/26](https://globalassets.hunter.com/download/assets/AH08640-00_SecureGateway-Handout_%28RevA_07-26%29.pdf/cfce70107aeb11f1b2450a4934c9f094)). Bosch's 2024 list of gateway-unlock models does not include the Elantra ([Aftermarket Matters, 2024-06-18](https://www.aftermarketmatters.com/collision-repair/collision-product-news/bosch-unlocks-secure-gateway-access-to-hyundai-kia-genesis-vehicles/)).
- US CN7 cars answered unauthenticated UDS reads from 10 units at the OBD port ([OBDb MY2025](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases/2025/command_support.yaml)).

**China.**
- GB 44495-2024 (vehicle cybersecurity) applies from 2026-01-01 ([IT之家, 2024-09-04](https://www.ithome.com/0/793/286.htm)).
- Its clause 7.1.4.4 requires authentication or access control when **write** commands for key configuration and calibration go through the diagnostic interface. Clause 7.1.4.1 asks for access control on external interfaces generally. Reads aren't singled out ([chinesestandard.net summary of GB 44495-2024](https://www.chinesestandard.net/PDF.aspx/GB44495-2024)).
- A car built in 2025 on a 2023 type approval most likely predates it. The phase-in for existing types was not confirmed.

**Conclusion.**
- **Level 2 (read fault codes on every unit with standard requests) looks reachable on both cars.** On the 2025 car: medium confidence, from US data and the tool makers' statements. On the 2015 car: medium for the CAN units. It is low for the body units, which may need K-line or OEM-pin CAN.
- **Level 3 is not reachable with standard requests.** It would need Hyundai's gateway certificates or NASTF-style credentials for actuation, coding, calibration and immobiliser functions, if the China car has the gateway at all (unknown). On the 2015 car it would also need whatever bus the body units use.
- Motorphile is read-only by rule, so Level 3 functions are out of scope anyway.

### Where the China car may differ

- **Powertrain.** The China car has a 1.5 MPi engine and a CVT; the US car has a 2.0 MPi and an IVT. The ECM and TCM software differ; the same addresses are expected.
- **Infotainment.** The China car's connected system and head unit are China-specific (see above). Their diagnostic address is unknown.
- **ADAS.** The China car advertises HDA, FCA-JT and LKA, so camera and radar are present on equipped trims. The radar may come from a different supplier on a CAN FD private bus (unconfirmed report).
- **Software IDs.** These should carry the CHN market code, as the Custin's and the China Carnival's do ([`fingerprints.py`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/fingerprints.py#L368)).
- **TPMS.** China made TPMS fitment mandatory for M1 cars under GB 26149-2017 (in force 2018-01-01; fitment date not checked) ([codeofchina GB 26149-2017](https://codeofchina.com/standard/GB26149-2017.html)). Expect TPMS data in the BCM (0x7A0).
- **Gateway.** Whether Beijing Hyundai fits the security-gateway software is unknown.

## What this means for the hardware choice

This is not a decision; that goes in `docs/adr/`.

- **Both cars need classic CAN on pins 6/14, 11-bit IDs, very likely at 500 kbit/s, with ISO-TP.** That alone covers Level 1 on both cars, Level 2 on the 2025 car, and the chassis and powertrain units on the 2015 car.
- **The 2015 car may also need K-line (ISO 14230), or access to OEM-pin CAN buses, for its body units.** Settle this with the scan before committing hardware.
- **CAN FD at the OBD port: probably not needed for these two cars.** It is not ruled out for the China car. A CAN FD-capable controller and transceiver would also cover other Hyundai/Kia cars if the port ever runs FD.

## What work on the cars must settle

The reference scan with a commercial tool answers only which control units exist and which answered. Steps 1 to 6 below need bench gear on the car: an OBD-II breakout and a USB-to-CAN adapter (and a K-line interface for step 6). The 2025 car is available only in December 2026, the 2015 car from January 2027.

All steps are read-only, with the car parked and the engine off or idling. The scan sends no 0x04, 0x10 programming session, 0x11, 0x14, 0x27, 0x28, 0x2E, 0x2F, 0x31, 0x34–0x37, 0x3D or 0x85 (CLAUDE.md rule 3). Stay in the default session; TesterPresent (0x3E) is fine.

1. **Connector population and levels on both cars.** Which pins are fitted (1, 3, 6, 7, 8, 9, 11–15), and their idle voltages. On the MD: is pin 7 (K-line) fitted? Are there CAN pairs on OEM pins?
2. **Passive listen on each CAN pair** at 500 kbit/s and then 250 kbit/s. Are there any CAN FD frames at the port of the 2025 car? Is there any traffic at all, or is the port silent until asked (a gateway)? Store raw logs only in `captures/private/`.
3. **Level 1.** Send a functional 0x7DF mode 01 PID 0x00 request, then mode 03 and mode 07. Which addresses answer? On the GCC car, how complete is the PID support?
4. **Address sweep with one harmless read.** Send UDS 0x22 F100 (Hyundai software ID), then a KWP2000-style 0x1A or 0x21 for the MD units that don't answer UDS. Sweep physical IDs 0x700–0x7EF and record every answer on request + 8. This settles the airbag (0x7D2?), parking, blind-spot and head-unit addresses, and the MD body units.
5. **Fault-code service per unit.** Try UDS 0x19 0x02 with status mask 0xFF, and KWP2000 0x18 on the MD units. Record which one each unit accepts and any negative response code. NRC 0x33 from a gateway on a read would mean the gateway also blocks reads.
6. **On the MD only, if pin 7 is fitted.** Try a K-line wake-up (ISO 14230 fast init, then 5-baud) and listen for responses, to find which body units live there.
7. **Write down from the car's papers** (never the VIN) the China car's model-year label (年款), trim and fitted options, and the GCC car's trim and options. This tells which optional units should exist.

## Sources

All checked 2026-12-06 unless stated. Git sources are pinned to the commit read.

1. commaai/opendbc @7ee5b97 (2026-12-04): Hyundai [`values.py`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/values.py) (platforms, CAN FD class, FW query config, extra ECU addresses), [`fingerprints.py`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/hyundai/fingerprints.py) (per-address firmware IDs, market codes), [`fw_query_definitions.py`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/car/fw_query_definitions.py), [`hyundai_2015_mcan.dbc`](https://github.com/commaai/opendbc/blob/7ee5b97b6e8b6d456c2c257bf55ec481d99de42c/opendbc/dbc/hyundai_2015_mcan.dbc). Checked 2026-12-06.
2. commaai/opendbc PR #1537 "HKG: Elantra 2024-25 Port" (unmerged), head e251ee4 (2026-07-30): [`values.py`](https://github.com/commaai/opendbc/blob/e251ee45e20e85bbecb658c03968d13f519c5034/opendbc/car/hyundai/values.py#L213-L230), [`fingerprints.py`](https://github.com/commaai/opendbc/blob/e251ee45e20e85bbecb658c03968d13f519c5034/opendbc/car/hyundai/fingerprints.py#L944-L991), and the [discussion](https://github.com/commaai/opendbc/pull/1537) with the unconfirmed China CAN FD comment. Checked 2026-12-06.
3. commaai/panda @2ac5253 (2026-11-27): [`board/drivers/can_common.h`](https://github.com/commaai/panda/blob/2ac5253ddb7f7533b7f082796cb7016ef71fdd1e/board/drivers/can_common.h#L118-L120), default nominal and data bit rates. Checked 2026-12-06.
4. OBDb/Hyundai-Elantra @3599d32 (2026-12-06): [test cases by model year](https://github.com/OBDb/Hyundai-Elantra/tree/3599d325a56ff49c1073471ed50eacdca06c8a2f/tests/test_cases), [signal set](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/signalsets/v3/default.json), [README and licence notice](https://github.com/OBDb/Hyundai-Elantra/blob/3599d325a56ff49c1073471ed50eacdca06c8a2f/README.md). CC BY-SA 4.0. Checked 2026-12-06.
5. OBDb/Hyundai-Ioniq-5 @8007c89 (2026-12-06): [test cases](https://github.com/OBDb/Hyundai-Ioniq-5/tree/8007c89154534c2aad881f66a124cc4a18d7fcd1/tests/test_cases) (classic ISO-TP frames at the OBD port of a CAN FD platform). Checked 2026-12-06.
6. Elm Electronics, [ELM327 datasheet](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf) (ISO 15765-4 protocol variants; J1962 pin roles in the example circuit). Checked 2026-12-06.
7. ISO, [ISO 15765-4:2021 catalogue page](https://www.iso.org/standard/78384.html) (scope: CAN between the in-vehicle network and the diagnostic connector). Checked 2026-12-06.
8. GSO, [GSO ISO 15765-4:2014](https://www.gso.org.sa/store/standards/GSO:672156?lang=en) (approved 2014-12-25). Checked 2026-12-06.
9. GSO / UAE, [Workshop: implementation of new vehicle emission limits in the UAE](https://www.gso.org.sa/wp-content/uploads/2025/11/Workshop-The-Implementation-of-new-vehicle-emission-limits-in-the-UAE.pdf) (2025-09-18). Checked 2026-12-06.
10. DieselNet, [China: light-duty vehicle emissions](https://dieselnet.com/standards/cn/ld.php) (rev. 2026.04). Checked 2026-12-06.
11. Service document [PS423, Electrical, 2016MY Sorento (UMa): IGPM central gateway](https://static.nhtsa.gov/odi/tsbs/2015/MC-10089105-5448.pdf) (Sept 2015, NHTSA copy). Checked 2026-12-06.
12. Hyundai Motor America, [TSB 21-01-056H, ICU software update, 2021 Elantra (CN7)](https://static.nhtsa.gov/odi/tsbs/2021/MC-10200074-0001.pdf) (July 2021) and [TSB 22-01-076H-1](https://static.nhtsa.gov/odi/tsbs/2022/MC-10225460-0001.pdf) (Oct 2022), NHTSA copies. Checked 2026-12-06.
13. Hyundai Motor America, [J2534 Diagnostic Tool page](https://hyundaitechinfo.com/external/files/j2534_diagnostics_and_reprogramming/J2534_Diagnostics.pdf) (2025-10-20). Checked 2026-12-06.
14. CarmanScan DAP4CS, [Hyundai/KIA Security Gateway (SGW)](https://dap4cs.com/sgw). Checked 2026-12-06.
15. Hella Gutmann, [Cyber security management available for Renault and Kia](https://www.hella.com/techworld/au/lounge/cyber_security_management_renault_kia) (2025-02-27). Checked 2026-12-06.
16. Hunter Engineering, [Secure Gateway handout AH08640-00](https://globalassets.hunter.com/download/assets/AH08640-00_SecureGateway-Handout_%28RevA_07-26%29.pdf/cfce70107aeb11f1b2450a4934c9f094) (rev. 07/26). Checked 2026-12-06.
17. Aftermarket Matters, [Bosch unlocks secure-gateway access to Hyundai/Kia/Genesis vehicles](https://www.aftermarketmatters.com/collision-repair/collision-product-news/bosch-unlocks-secure-gateway-access-to-hyundai-kia-genesis-vehicles/) (2024-06-18). Checked 2026-12-06.
18. IT之家, [GB 44495-2024 and two related mandatory standards from 2026-01-01](https://www.ithome.com/0/793/286.htm) (2024-09-04), and chinesestandard.net, [GB 44495-2024 summary](https://www.chinesestandard.net/PDF.aspx/GB44495-2024) (clauses 7.1.4.1, 7.1.4.4). Checked 2026-12-06.
19. codeofchina, [GB 26149-2017](https://codeofchina.com/standard/GB26149-2017.html). Checked 2026-12-06.
20. Launch, [HYUNDAI V01.15 Diagnostic Function List](https://cdn.shopify.com/s/files/1/0085/7699/1298/files/HYUNDAI_V01.15_Diagnostic_Function_List_FULL.pdf) (Elantra MD market and engine rows). Checked 2026-12-06.
21. China Daily, [Beijing Hyundai presents latest models](https://www.chinadaily.com.cn/a/202308/28/WS64ec5f4ba31035260b81ea1b.html) (2023-08-28); Beijing Hyundai, [Elantra site](https://elantra.beijing-hyundai.com.cn/); Sohu Auto, [Elantra model years](https://db.auto.sohu.com/model_1988); ifeng/IT之家, [next Elantra MIIT filing](https://tech.ifeng.com/c/8xH0F3ptcxi) (2026-10-16). Checked 2026-12-06.
22. Leads only, not sources: portal-diagnostov, [2012 Elantra computer data lines listing](https://portal-diagnostov.com/computer-data-lines-hyundai-elantra-gls-2012-system-wiring-diagrams); diag.net, [DLC pins on a 2017 Elantra](https://diag.net/discussion/sw7clmfwjn3fbw6y5nxf9rxbjc). Checked 2026-12-06.
