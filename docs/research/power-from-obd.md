# How to power the device from the OBD-II port safely

Ticket: How to power the device from the OBD-II port safely (#31)

**Question.** The device is a plug-in tool: it goes into the OBD-II port of a parked car, scans, and is unplugged again. It's built from off-the-shelf modules only. How should it take its power from the port? That covers:

- what pin 16 supplies, how the reference cars fuse it, and what pins 4 and 5 are for;
- which automotive transients the input must survive, and which of them a plug-in tool on a parked car can actually meet;
- which off-the-shelf fuses, TVS diodes, reverse-polarity parts, regulators, ready-made boards and cases fit, and what they cost in Saudi Arabia;
- how much current the likely boards draw, how fast that drains the battery if the device is left plugged in, and whether a power switch, an ignition-sense input or a sleep mode is needed.

**Research only: nothing here is built yet.** All sources were checked on 2026-12-06. Where the fetch tool served a stored copy, the copy's date is given in the Sources list. No data from a real car is in this note. Figures marked "estimate" or "inference" are my own, not from a source.

## Short answer

- **Pin 16 is battery positive and always live**, ignition on or off. Pin 4 is chassis ground and pin 5 is signal ground ([Wikipedia OBD summary][wiki-obd]; [Snap-on][snapon]). The ELM327 reference design powers itself from pins 16 and 5, and uses pin 4 only where a car has no pin 5 ([ELM327 datasheet][elm]).
- **The cars fuse the port at 10–15 A, and on some cars the fuse also feeds other control units.** The 2012 Fusion's fuse is 15 A and the 2009 Expedition's is 15 A. The Elantra fuses read are 10 A, shared with the body control unit and others ([Ford Fusion manual][om-fusion]; [Ford Expedition manual][om-exp]; [Hyundai CN7 manual][om-cn7]; [Hyundai MD manual][om-md]).
  - Inference: the car's fuse protects the car's wiring, not the device. The device needs its own fuse, far below 10 A. A short inside it could otherwise blow a fuse that also feeds the car's own control units.
- **What a plug-in tool on a parked car realistically meets** (details in the transients section):
  - Every time: spikes when the plug goes in.
  - Often: small switching pulses from other loads, and a cranking dip if the engine is started while plugged in.
  - Sometimes: a 24–26 V jump start for up to a minute, or reverse polarity on the bench.
  - Rarely: a clamped 35 V load dump, and only with the engine running.
  - The unclamped 79–101 V load dump is not worth designing for in this tool. If it ever happens, the device's fuse and TVS diode give way and the car is unharmed.
- **Recommended power chain, research-derived and not a decision:**
  - Pin 16 → resettable fuse (Littelfuse 60R050, 0.5 A hold, 60 V) → TVS diode SMBJ33A to ground → series Schottky (1N5819) or a Pololu ideal-diode board → 47–100 µF / 63 V electrolytic capacitor → **Pololu D45V5F5** (5.2–65 V in, 5 V, 0.5 A).
  - The 5 V output feeds the board, whose own regulator makes 3.3 V. A D45V5F3 gives 3.3 V directly instead.
  - A resistor divider to an ADC pin lets firmware watch the battery voltage.
  - **Parts cost about US$12–20 (SAR 45–75)** including an OBD plug and shell, plus shipping (estimate; detail in the cost table).
  - For a Raspberry Pi Zero 2 W, swap the regulator for a Pololu D42V55F5 (60 V, 6 A, US$47.95) and use a bigger fuse. That's about US$55–65 in parts.
- **Why those ratings** (an inference from the sources):
  - The TVS diode must stay off during a 26 V jump start and a 35 V clamped load dump. The SMBJ33A starts conducting at 36.7 V minimum.
  - Its worst clamp is 53.3 V, so the regulator has to be rated above that. Common 36–40 V boards and regulators are too low for this chain.
- **Leaving it plugged in is the bigger everyday risk.**
  - An ESP32 running a Wi-Fi access point draws roughly 50–75 mA from the battery (estimate from Espressif's figures). That is about the whole car's normal key-off draw (about 50 mA, [Snap-on][snapon]). A Pi Zero 2 W draws roughly 170 mA (estimate).
  - **Firmware sleep is needed; a separate ignition-sense wire isn't**, since the standard port has no ignition pin.
    - The device sleeps after a few minutes idle with the battery at engine-off voltage.
    - It shuts down below about 11.6–12 V.
    - It never transmits on CAN unless the user starts a scan, because CAN traffic wakes the car's control units.
  - A wake button is needed. A physical power switch is optional.
- **Saudi availability.**
  - Pololu sells direct with international shipping but has no Saudi or Gulf distributor. TME ships to Saudi Arabia for US$19.90 (standard, up to 3 kg).
  - AliExpress search pages show the generic parts (TVS packs, XL7015 80 V buck boards, OBD plug shells, fuse holders) at about US$1–4.
  - **Amazon.sa refuses automated reading**, so no Amazon.sa price is confirmed. A few Saudi-facing marketplace pages (Fruugo Saudi Arabia, desertcart) could be read but were stale stored copies.

## What the port supplies

### Pins 16, 4 and 5

- **Pin roles.** The J1962 connector gives pin 16 to battery voltage: +12 V on the Type A connector, +24 V on Type B. Pin 4 is chassis ground and pin 5 is signal ground ([Wikipedia OBD summary][wiki-obd]). All four reference cars are 12 V cars, so they use Type A.
- **Always on.** Snap-on's parasitic-draw guide says pin 16 is permanently live, which is why a scan tool left plugged in stays powered ([Snap-on][snapon]).
- **The standards themselves weren't readable.**
  - SAE's abstract says J1962 sets the contact allocation and electrical requirements for both the car's connector and the tester's plug. It says J1962 is technically equivalent to ISO/DIS 15031-3 ([SAE J1962 abstract][sae-j1962]).
  - The ISO 15031-3:2004 preview contains only front matter. Its contents page lists contact allocation (section 6) and the Type A and Type B annexes, but not their text ([ISO 15031-3 preview][iso15031]).
  - So **no standard-backed figure for the current pin 16 must deliver was found**. Secondary pinout pages repeat the pin roles without a current rating ([pinouts.ru][pinouts]). In practice the cars' own fuses (below) set the limit, and the device needs well under 1 A.
- **Which ground to use.**
  - The ELM327 example circuit takes power from pin 16 and pin 5. It goes through a protecting diode (1N4001) and a filter capacitor into a 7805 regulator. Pin 4 is used only on cars without pin 5 ([ELM327 datasheet][elm]).
  - Inference: tie the device's ground and the CAN transceiver's ground to pin 5. Check with a meter that pins 4 and 5 are near 0 Ω apart on each car before tying them together.
- **There is no standard ignition pin.** Pin 1 is manufacturer-specific. Audi and VW use it as a switched +12 V that tells a tool whether the ignition is on, but that isn't a rule for other makes ([Wikipedia OBD summary][wiki-obd]).

### How the reference cars fuse it

The fuse tables below come from owner's manuals. The Hyundai tables are not for the exact market or year of the reference cars.

| Car | Fuse listed for the diagnostic connector | Shared with | Source | Caveat |
|---|---|---|---|---|
| Ford Fusion 2012 | No. 20, 15 A, "on-board diagnostic connector" (passenger compartment panel) | Nothing else listed | [2012 Fusion Owner's Guide, US, 2nd printing][om-fusion] | US manual; the GCC car may differ |
| Ford Expedition 2009 | No. 20, 15 A, "adjustable pedals, datalink" | Adjustable pedals | [2009 Expedition Owner's Guide, US, 1st printing][om-exp] | "Datalink" read as the connector (inference) |
| Hyundai Elantra 2025 (CN7) | MODULE1 10 A and MODULE5 10 A both list the data link connector (driver's side panel) | Several other control units | [Hyundai CN7 2025 owner's manual, general market][om-cn7] | China-market car; the manual says not every entry applies to every car |
| Hyundai Elantra 2015 (MD) | I.O.D 4, 10 A, lists the data link connector with the body control unit, cluster, TPMS and A/C control | Body control unit, cluster, TPMS, A/C | [Hyundai 2012 Elantra (MD) owner's manual, US][om-md] | 2012 US manual; the 2015 GCC manual wasn't found |

**Consequences (inference).**

- On the Hyundais, a fault in the device that blows the shared fuse would also take out the cluster and body control unit until the fuse is replaced. That is the main reason for a small, preferably resettable, fuse inside the device.
- The cars' 10–15 A fuses do nothing to protect the device's own thin wiring.

### Normal voltage at pin 16

- **Engine off:** about 12.8 V with a full battery. **Engine running:** about 13.5 V, varying by car ([WiCAN sleep-mode docs][wican-sleep]). MPS puts normal running voltage at 13–14 V ([MPS crank note][mps-crank]).
- **Upper limit:** MCC's load-dump guide uses 16 V as the maximum supply voltage of a 12 V system ([MCC AN5001][mcc-an]).
- **Ripple:** ISO 16750-2 tests superimposed AC at 2 V peak-to-peak on 12 V systems ([TI SNOAA13][ti-snoaa13]). The 2023 edition extends the frequency range to 200 kHz ([ISO 16750-2:2023 preview][iso16750]).

## Transients the input must survive

### What the standards specify (12 V systems)

- **ISO 7637-2: switching pulses on the supply line.** They come from other loads on the same supply switching on and off.
  - **Pulse 1** (negative, from disconnecting an inductive load): −75 to −100 V (some notes give up to −150 V), 10 Ω source, 2 ms ([TI TIDUC41][ti-tiduc41]; [Nexperia IAN50007][nex-ian50007]; [ADI LTC4380 article][adi-ltc4380]).
  - **Pulse 2a** (positive): +37 to +50 V, 2 Ω, 50 µs ([TI TIDUC41][ti-tiduc41]; [TI SNOAA13][ti-snoaa13]).
  - **Pulses 3a and 3b** (fast bursts, negative and positive): about 100–150 V, 50 Ω, 100 ns, repeated ([TI TIDUC41][ti-tiduc41]; [TI SNOAA13][ti-snoaa13]).
  - TI notes that pulse levels vary with the carmaker and the vehicle ([TI TIDUC41][ti-tiduc41]).
- **Load dump (ISO 16750-2 §4.6.4).** The alternator is charging and the battery connection is suddenly lost.
  - **Test A (unsuppressed):** 79–101 V, source resistance 0.5–4 Ω, 40–400 ms ([TI SNOAAA1][ti-snoaaa1]; [Nexperia IAN50007][nex-ian50007]). MCC adds that it needs at least 10 pulses ([MCC AN5001][mcc-an]).
  - **Test B (centrally suppressed):** some alternators clamp the dump themselves. For 12 V systems the standard limits it to 35 V ([ADI LTC4380 article][adi-ltc4380]; [MCC AN5001][mcc-an]; [Littelfuse automotive TVS note][lf-auto-tvs]). MCC says at least five pulses one minute apart.
  - ADI says newer alternators are clamped internally with avalanche diodes, and that many carmakers set their own limits ([ADI LTC4380 article][adi-ltc4380]). Whether the four reference cars have clamped alternators wasn't found.
- **Jump start.** ISO 16750-2 sets 24 V for 60 s in its 2012 edition ([TI SNOAA13][ti-snoaa13]; [ADI LTC4380 article][adi-ltc4380]; [ST TA0338][st-ta0338]). The 2023 edition (fifth edition, July 2023) raises this to **26 V for 60 s**, for 12 V systems only ([ISO 16750-2:2023 preview][iso16750]).
- **Reverse polarity.** −14 V for 60 s ([TI SNOAA13][ti-snoaa13]; [TI TIDUC41][ti-tiduc41]; [ST TA0338][st-ta0338]). ADI notes a −4 V variant for when there is no series fuse ([ADI LTC4380 article][adi-ltc4380]).
- **Cranking.**
  - In a cold crank the battery can drop to about 3 V or 4.5 V for 15–50 ms, depending on the car. A warm crank or start-stop dips to about 6–7 V ([MPS crank note][mps-crank]). ADI uses a 6 V minimum for 12 V systems ([ADI LTC4380 article][adi-ltc4380]).
  - MPS's own measurement shows several seconds of alternator ripple after the dip before the voltage settles near 13.5 V ([MPS crank note][mps-crank]).
- **Hot-plug spikes (not an ISO pulse, but the most frequent event for a plug-in tool).**
  - When power arrives through leads onto a board with only low-ESR ceramic capacitors, the leads' inductance and the capacitors ring. In Pololu's test a 12 V bench supply on 36-inch leads peaked near 40 V. A 13 V battery with shorter leads peaked near 25 V ([Pololu LC spikes][pololu-lc]).
  - Pololu's remedies: shorter leads, a soft-start switch, or a large electrolytic capacitor (about 100 µF) in parallel with the ceramics ([Pololu LC spikes][pololu-lc]).
  - Pololu warns that such spikes can approach the 65 V limit of its D45V5Fx regulators, and suggests 33 µF electrolytic as a starting point ([Pololu D45V5F5][pololu-d45v5f5]).

### What a plug-in tool on a parked car can meet

The "when" and "target" columns are my assessment (inference), based on the standards above and on how the device is used: plugged in on a parked car, engine off or idling, then unplugged.

| Event | Level | When it can happen to this device | Design target |
|---|---|---|---|
| Normal supply | 12–12.8 V engine off; 13–14 V running; ≤16 V | Always | Run |
| Hot-plug ringing | Up to 2–3× the supply with ceramic-only input | **Every time it's plugged in** | Survive: bulk electrolytic capacitor + TVS diode |
| ISO 7637-2 pulses 1, 2a, 3a/3b | −150…+150 V, low energy (2–50 Ω source) | Key on, other loads switching (locks, relays, fans) on the same fused branch | Survive: TVS diode |
| Cranking dip | 3–7 V for 15–50 ms, then ripple | If the engine is started with the device plugged in (moving from engine-off to idle scans) | A reset is acceptable; no corrupted storage |
| Superimposed AC ripple | ~2 V p-p | Engine running | Run |
| Jump start | 24–26 V for 60 s | Only if someone jump-starts the car while it's plugged in (avoidable: unplug first) | Survive **without the TVS diode conducting** |
| Clamped load dump (Test B) | ≤35 V, up to 400 ms, several pulses | Only with the engine running and a battery terminal coming loose | Survive: regulator rated above the clamp; TVS diode stays off |
| Unclamped load dump (Test A) | 79–101 V, 0.5–4 Ω, 40–400 ms | Engine running, battery disconnected, alternator without central suppression | **Not designed for.** The TVS diode and fuse give way; the car's own fuse protects the car |
| Reverse polarity | −14 V for 60 s | Bench supply wired backwards; a car battery or jump leads reversed | Survive: TVS diode crowbars and the resettable fuse trips |

### How to pick the TVS diode and the regulator

The sources give these rules:

- **Stand-off voltage.** The TVS diode's stand-off voltage must sit above the highest supply it has to tolerate. MCC uses 16 V as the minimum for 12 V systems, but MCC's guide doesn't consider a jump start ([MCC AN5001][mcc-an]).
- **Clamp below the regulator's limit.** The clamping voltage must stay below what the protected part can take. MCC quotes about 37–40 V for typical linear regulators and 40–60 V for DC-DC converters ([MCC AN5001][mcc-an]).
- **A TVS diode alone is hard to size for an unsuppressed load dump.** It may not have the peak power for the pulse length, and it degrades with each event. TI makes the same point and recommends a series power-path controller instead ([MCC AN5001][mcc-an]; [TI SNOAAA1][ti-snoaaa1]).
- **Load-dump-rated diodes** are the SM8S, SLD and TPSMD class, with 2000 W or more over long pulses ([MCC AN5001][mcc-an]; [Littelfuse automotive TVS note][lf-auto-tvs]).
- **600 W parts are enough for the ISO 7637-2 pulses** at 12 V ([Littelfuse automotive TVS note][lf-auto-tvs]).
- **Failure mode.** ST notes that TVS diodes (Transils) fail short and so keep protecting, while varistors can fail open ([ST TA0338][st-ta0338]).

Applying them to this device (inference):

1. **Stand-off of at least 26 V**, so the jump start in the 2023 edition doesn't make the diode conduct for 60 s.
2. **Minimum breakdown voltage above 35 V**, so the diode doesn't try to absorb a centrally clamped load dump on its own. The SMBJ33A/SMCJ33A starts conducting at 36.7 V minimum. The SMBJ28A (31.1 V) and SMBJ30A (33.3 V) would conduct during a 35 V clamped dump ([Littelfuse SMCJ-HR datasheet][lf-smcj]; [RS SMBJ33A][rs-smbj33a]).
3. **Regulator rated above the worst clamp.**
   - The SMBJ33A clamps at up to 53.3 V at its 11.3 A rated pulse current ([RS SMBJ33A][rs-smbj33a]), so the regulator should take at least about 55–60 V.
   - That rules out 36–40 V parts: Pololu D24V (36 V), LM2596 modules (40 V listed), the Autosport Labs ESP32-CAN-X2 board (40 V peak), and the Waveshare ESP32-S3 CAN boards (36 V) ([Pololu step-down list][pololu-sd]; [ubuy LM2596 listing][ubuy-lm2596]; [CNX on ESP32-CAN-X2][cnx-x2]; [Waveshare ESP32-S3-CAN-2CH][ws-2ch]).
   - Those parts could only be used with a lower clamp. That leaves almost no margin above a 24–26 V jump start, which they would have to accept.
4. **Compromise** if a 50 V regulator is used (Pololu D36V6F5 or D36V28F5): pair it with an SMBJ28A, which has a 28 V stand-off and clamps at 45.4 V max. The diode would then conduct during a 35 V clamped dump. That's acceptable on a parked car where the engine is mostly off, but it is a known weak point ([Littelfuse SMCJ-HR datasheet][lf-smcj]).

| TVS (Littelfuse, unidirectional) | Stand-off V | Breakdown min V | Clamp max V | Peak current A, SMB (600 W) / SMC (1500 W) |
|---|---|---|---|---|
| SMBJ/SMCJ24A | 24 | 26.7 | 38.9 | — / 38.6 |
| SMBJ/SMCJ26A | 26 | 28.9 | 42.1 | 14.3 / 35.7 |
| SMBJ/SMCJ28A | 28 | 31.1 | 45.4 | — / 33.1 |
| SMBJ/SMCJ30A | 30 | 33.3 | 48.4 | — / 31.0 |
| **SMBJ/SMCJ33A** | **33** | **36.7** | **53.3** | **11.3** / 28.2 |

Voltages and SMC currents are from the [Littelfuse SMCJ-HR datasheet][lf-smcj]; the SMB currents are from [DigiKey SMBJ26A][dk-smbj26a] and [RS SMBJ33A][rs-smbj33a]. SMB and SMC parts share the voltage columns. "—" means the SMB figure wasn't read.

## Off-the-shelf parts

### Fuse

- **Resettable fuse, Littelfuse 60R series.** 60 V DC rating, 40 A interrupt current ([Littelfuse 60R datasheet][lf-60r]).
  - **60R050**: 0.5 A hold, 1.0 A trip, trips in 4 s at 2.5 A, 0.5–1.17 Ω.
  - **60R075**: 0.75 A hold, 1.5 A trip, 0.25–0.6 Ω.
  - The 60R050XU costs €0.62 at Farnell Ireland, in stock ([Farnell 60R050XU][farnell-60r]).
  - Inference: its resistance also limits the current into the TVS diode during reverse polarity, and the fuse resets afterwards. That suits a tool that will meet a backwards bench supply sooner or later.
- **Blade fuse, Littelfuse MINI (32 V).** The smallest rating listed is 2 A. It is rated 32 V DC with 1000 A interrupting rating. It opens at 200 % of its rating in 0.15–5 s ([Littelfuse MINI fuse catalogue page][lf-mini]).
  - Inline holders sell on AliExpress for about US$1 a piece or per pack, at a promotional price ([AliExpress fuse holders][ali-fuse]). A blade fuse is better suited to the bench lead than inside the device.

### Reverse polarity: diode, P-MOSFET or ideal diode

- **Options compared.** TI's note compares a series diode (simplest, but costs its forward drop), a Schottky (lower drop), a P-channel MOSFET in the supply line and an N-channel MOSFET in the ground return. The MOSFETs drop only on-resistance × current ([TI SLVA139][ti-slva139]).
- **Automotive view (Nexperia).** A PN diode is simplest and cheapest, and suits loads under about 1 A. A Schottky suits up to about 3 A, but its leakage rises steeply with temperature. A high-side P-MOSFET is cheap to drive. A high-side N-MOSFET has the lowest loss but needs a charge pump ([Nexperia IAN50001][nex-ian50001]).
- **Series diode or fuse plus TVS diode.** ST shows two schemes:
  - A fuse with a TVS diode across the supply: on reverse polarity the TVS diode conducts and the fuse opens.
  - A series diode: its reverse rating must survive the negative ISO 7637 pulses, about 150 V ([ST TA0338][st-ta0338]).
- **Part examples.**
  - The 1N5819 Schottky is rated 40 V and 1 A, drops 0.6 V at 1 A, and takes a 25 A surge ([Vishay 1N5817–19][vishay-1n5819]).
  - The ELM327 reference design uses a 1N4001 ([ELM327 datasheet][elm]).
- **Ready-made boards (Pololu).**
  - Ideal-diode reverse-voltage protectors for 4–60 V, protected to −60 V: the #5382 (10 A) costs US$3.79.
  - The MOSFET protector #5358 handles 4–75 V, is protected to −75 V, and costs US$4.95.
  - The page showed most of these as out of stock, backordered or rationed ([Pololu reverse-voltage protection][pololu-rvp]).
  - AliExpress has many "anti-reverse / ideal diode" boards, mostly for high-current solar use. Their controllers aren't named ([AliExpress anti-reverse boards][ali-rvp]).
- **For this device (inference):** current stays under 0.5 A, so loss doesn't matter. The simplest robust order is fuse → TVS diode to ground → series Schottky.
  - With the TVS diode ahead of the Schottky, negative pulses and reverse polarity forward-bias the TVS diode, which then crowbars against the resettable fuse.
  - The Schottky then only ever sees a few volts in reverse, so a 40 V part is enough.
  - The Pololu ideal-diode board is the low-drop alternative. Its lower drop also helps the device ride through a cranking dip.

### Regulators

| Part | Input range | Output | Quiescent | Reverse protection | Enable | Price | Fit |
|---|---|---|---|---|---|---|---|
| **Pololu D45V5F5** (#5433) | 5.2–65 V (65 V abs. max) | 5 V, ~0.5 A | <0.2 mA | No | No | US$5.75 | **ESP32 or STM32 path** with SMBJ33A ([Pololu D45V5F5][pololu-d45v5f5]) |
| Pololu D45V5F3 (#5432) | 4–65 V | 3.3 V, ~0.5 A | <0.2 mA | No | No | US$5.75 | 3.3 V-only boards ([Pololu D45V5F3][pololu-d45v5f3]) |
| Pololu D36V6F5 (#3792) | 5.2–50 V | 5 V, 0.6 A | <0.1 mA | No | SHDN, <2 µA off | US$6.95 | With SMBJ28A only (compromise above) ([Pololu D36V6F5][pololu-d36v6f5]) |
| Pololu D36V28F5 (#3782) | 5.3–50 V | 5 V, 3.2 A | 2–3 mA | To −40 V | EN | US$31.95 | Pi path, with SMBJ28A ([Pololu D36V28F5][pololu-d36v28f5]) |
| **Pololu D42V55F5** (#5571) | 5–60 V | 5 V, ~6 A | <0.4 mA | Yes | EN, <0.1 mA off | US$47.95 (family price) | **Pi path** with SMBJ33A ([Pololu D42V55F5][pololu-d42v55f5]; [Pololu step-down list][pololu-sd]) |
| XL7015 buck board (generic) | 5–80 V (85 V abs. max) | Adjustable, 0.8 A (0.6 A at 5 V from 48 V) | 2.5 mA | No | Chip has EN | US$1–2 on AliExpress | Cheapest; clone quality unknown ([XL7015 datasheet][xl7015]; [AliExpress XL7015][ali-xl7015]) |
| "12 V → 5 V 5 A, 8–60 V" potted board (generic) | 8–60 V | 5 V, 5 A | Not stated | Not stated | Not stated | SAR 74 + 17.99 shipping, ships from China (stale copy) | Chip unknown ([Fruugo SA listing][fruugo-buck]) |
| LM2596 boards (generic) | 4–40 V | 1.25–30 V, 3 A | — | — | — | SAR 84 (ubuy) | **Too low** for this chain ([ubuy LM2596 listing][ubuy-lm2596]) |

Notes:

- Pololu lists the D45V5Fx family at 65 V and the APM81815 carriers at 72 V, both around US$6–7. The D24V family stops at 36 V ([Pololu step-down list][pololu-sd]).
- Pololu's efficiency figure (80–90 %) is from the D36V28F5 page ([Pololu D36V28F5][pololu-d36v28f5]). The other pages weren't read for efficiency.
- **XL7015 boards have a trimmer.** Inference: set and check the output at 5.0 V on the bench before any board is connected.

### Ready-made boards and cables with an automotive power input

| Product | What it is | Power input | Price | Notes |
|---|---|---|---|---|
| MeatPi WiCAN | ESP32-C3 OBD-II dongle, open hardware | 7.5–16 V operating range | US$42 (Crowd Supply) | Optional sleep at a voltage threshold (default 13.1 V after 3 min), <1 mA asleep ([Crowd Supply][wican-cs]; [WiCAN sleep][wican-sleep]). It is a whole device, not a module; its 16 V operating range doesn't say what its transient protection is |
| Autosport Labs ESP32-CAN-X2 | ESP32-S3, two CAN (TWAI + MCP2515) | 6–20 V, 40 V peak | US$54.95 (maker page) | ~330 mW typical ([Autosport Labs][asl-x2]; [CNX article][cnx-x2]). 40 V peak is below an SMBJ26A/33A clamp |
| Waveshare ESP32-S3-CAN-2CH | ESP32-S3, two isolated CAN, DIN case | 7–36 V | US$19.99 | TVS and surge protection listed; reverse polarity not mentioned ([Waveshare][ws-2ch]) |
| Freematics ONE+ | ESP32 OBD dongle | Not stated | Not listed | 20 mA (Wi-Fi off) / 50 mA (Wi-Fi on) at 80 MHz; ~10 mA low-power mode; 60 × 48 × 20 mm ([Freematics][freematics]) |
| Dash-cam "OBD hardwire" cables | OBD plug → 5 V 3 A USB-C, mode switch | 12.8–36 V ("ACC" mode, on only while charging) or 11.6–36 V ("monitoring" mode, cuts out at 11.6 V) | SAR 79 (desertcart, Saudi store) / SAR 89 + 50.49 shipping (Fruugo, from China) | Power only. The CAN pins aren't passed through, and the internal protection isn't stated ([desertcart][dc-obdcable]; [Fruugo][fruugo-obdcable]). Its "ACC" mode would switch off during engine-off scans |
| Macchina M2, Macchina OBD2 breakout | Dev board / breakout with 12 V input | — | US$99 / US$28 | Out of stock, seller on a break ([bench-gear note][note-bench]) |

Inference: none of the ready-made boards gives a documented protection chain that meets the targets above. Even with one of them, the same fuse, TVS diode and capacitor front end belongs ahead of it, and their 16–40 V input limits force the lower-clamp compromise.

### Saudi availability and prices

- **Pololu.** Ships internationally by FedEx, UPS or USPS. The buyer pays all duties, and customs can add six weeks or more ([Pololu ordering][pololu-order]). The distributor list has no entry for Saudi Arabia, the UAE or any other Gulf country ([Pololu distributors][pololu-dist]). No Amazon.sa listing for Pololu regulators turned up in a search index.
- **TME (Poland).** Ships to Saudi Arabia: standard air US$19.90 up to 3 kg in 2–4 working days, express US$36.90. Duty is not included ([TME transport to SA][tme-ship]).
  - Its Saudi catalogue shows only a few Pololu regulators: D36V50F5 at US$59.89 and D24V22F5 at US$35.91. The D45V5F5 wasn't seen ([TME Pololu, SA][tme-pololu]).
  - TME also lists the Minitools OBD enclosures (below). One of its pages warned of order delays from Middle East air traffic restrictions ([TME A-OBD-A][tme-a-obd-a]).
- **DigiKey** lists Saudi Arabia among its shipping destinations. Rates weren't read ([DigiKey international shipping][dk-ship]).
- **AliExpress search pages could be read.** Prices are in USD, and many are first-order promotional prices ("US$1.09, was …").
  - TVS diode lots (SMBJ20A–54A, 20–100 pieces) cost about US$1 ([AliExpress SMBJ33A][ali-smbj]).
  - XL7015 80 V buck boards cost about US$1–2 ([AliExpress XL7015][ali-xl7015]).
  - Fuse holders cost about US$1 ([AliExpress fuse holders][ali-fuse]).
  - OBD plug shells cost US$1–4 ([AliExpress OBD shells][ali-shell]).
  - Genuine-brand origin of unbranded TVS lots can't be checked from the listing (inference: buy the TVS diodes from TME or a distributor).
- **Saudi-facing marketplaces.** These pages could be read, but most were stored copies with past delivery dates, so the prices are indicative only:
  - Fruugo Saudi Arabia: a 19-piece SMBJ26A pack for SAR 119 + 14.99 shipping, from China ([Fruugo SMBJ26A][fruugo-smbj]); the 8–60 V buck board above.
  - desertcart.com.sa: the OBD dash-cam cable above.
- **Amazon.sa refused automated reading** (robots rules), so no Amazon.sa price is confirmed here. noon was not retried after the [bench-gear note][note-bench] found it unreadable.
- **Local electronics shops** weren't found online with readable stock lists.
- SAR figures use the 3.75 peg ([SAMA][sama]).

## Current budget and battery drain

| Board (as used here) | Current at its own rail | Source | Estimated draw from the 12.6 V battery | Per day |
|---|---|---|---|---|
| ESP32, Wi-Fi soft-AP serving a phone | RX 95–100 mA; TX 180–240 mA bursts (3.3 V) | [ESP32 datasheet][esp32-ds] | **~50–75 mA** (estimate) | ~1.2–1.8 Ah |
| ESP32, modem sleep (station mode only) / deep sleep | 20–68 mA / 10 µA (chip only) | [ESP32 datasheet][esp32-ds] | Deep sleep: set by the dev board's regulator, USB chip and LEDs (not read) | — |
| STM32G431 at 170 MHz (no radio) | 25.5 mA (3.3 V) | [STM32G431 datasheet][stm32-ds] | ~10–15 mA (estimate) | ~0.3 Ah |
| Raspberry Pi Zero 2 W | 350 mA typical active (5.1 V); 2 A supply recommended | [Raspberry Pi docs][rpi-docs] | **~170 mA** (estimate); up to ~1 A peak | ~4 Ah |
| CAN transceiver TJA1051 (5 V) | 5 mA recessive, 50 mA dominant (70 max), 1 mA silent | [TJA1051 datasheet][tja1051] | +2–3 mA | — |
| CAN transceiver SN65HVD230 (3.3 V) | 10 mA; 0.37 mA standby | [SN65HVD230 datasheet][sn65hvd230] | +3 mA | — |
| *Comparison:* ELM327 reference circuit | 29.8 mA at 12–15 V; 17.6 mA in low power; <1 mA after the datasheet's modifications | [ELM327 datasheet][elm] | 30 mA | 0.7 Ah |
| *Comparison:* WiCAN asleep | <1 mA | [WiCAN sleep][wican-sleep] | <1 mA | <0.03 Ah |
| *Comparison:* the whole car, key off, after its control units sleep | ~50 mA is "a good guide"; a control unit left awake can add up to 150 mA | [Snap-on][snapon] | 50 mA | 1.2 Ah |

How the estimates were made (inference):

- The board's 3.3 V current also flows at 5 V through the dev board's linear regulator.
- The buck regulator is taken as 80–85 % efficient. Pololu gives 80–90 % for the D36V28F5 ([Pololu D36V28F5][pololu-d36v28f5]).
- Worked example: ESP32 at 100–130 mA × 5 V + transceiver ≈ 0.55–0.75 W, ÷ 0.85 ≈ 0.65–0.9 W, ÷ 12.6 V ≈ 50–75 mA.
- ESP-IDF's modem-sleep modes are for station mode only. The soft-AP doesn't support all power-saving features ([ESP-IDF Wi-Fi guide][esp-wifi]). So a device that is its own access point should be counted at receive current all the time it's awake.

**What that means if it's left plugged in** (inference):

- An awake ESP32 device roughly doubles the car's normal key-off draw. A Pi Zero 2 W more than triples it.
- Over a week that is about 10 Ah (ESP32) or about 30 Ah (Pi). Compare that with the Ah rating on each car's battery label (not read).
- Odyssey's fleet examples show a week-long parasitic draw pulling a battery under 10.5 V. They put typical low-voltage disconnect points at 12.1–12.3 V ([Odyssey parasitic-draw paper][odyssey]).

**Waking the car is worse than the device's own draw.**

- Snap-on shows a car drawing about 500 mA while its network cycles before sleeping. Sleep takes up to about 10 minutes, and the network restarts if anything wakes it ([Snap-on][snapon]).
- CAN transceivers in sleep mode wake their control unit when they see a valid wake-up pattern on the bus ([TI TCAN1043-Q1][tcan1043]).
- Inference: a device that keeps sending (polling, TesterPresent) on a parked car keeps the car's control units awake. That costs far more than the device itself.

**Do we need a switch, an ignition-sense input or sleep?** All inference, with the source for each threshold:

- **Ignition-sense wire: no.** The standard pins have none (pin 1 is manufacturer-specific, see above). Pin 16's voltage tells engine running (~13.5 V) from engine off (~12.8 V) ([WiCAN sleep][wican-sleep]). It can't tell key-on-engine-off from key-off, and both are scan states here.
- **Battery-voltage input: yes, cheap.** A resistor divider from the protected supply to an ADC pin, as the ELM327 does for its voltage reading (47 kΩ / 10 kΩ, up to about 28 V; [ELM327 datasheet][elm]). Scale it for the chosen chip's ADC.
- **Firmware sleep: yes.**
  1. Never transmit on CAN unless the user starts a scan.
  2. Turn Wi-Fi off and sleep after N minutes with no phone connected and no scan running.
  3. Sleep at once below about 11.6–12.0 V. The dash-cam cables cut at 11.6 V ([desertcart][dc-obdcable]); Odyssey cites 12.1–12.3 V ([Odyssey][odyssey]).
  4. Wake on a button press.
  - WiCAN's voltage-plus-delay rule (13.1 V, 3 minutes) is a ready model for an always-plugged device ([WiCAN sleep][wican-sleep]). This device mostly scans with the engine off, so an idle timer matters more than a voltage threshold.
- **Physical power switch: optional.** Unplugging is the normal "off".
  - The board's deep-sleep current with all its extras is the real number to check (board ticket).
  - A regulator enable pin can cut a board completely, but then the chip can't wake itself.
  - The Pololu D45V5F5 has no enable pin; the D36V6F5 (SHDN) and the D42V55F5 (EN) do ([Pololu D36V6F5][pololu-d36v6f5]; [Pololu D42V55F5][pololu-d42v55f5]).
  - Pololu's SV pushbutton power switch (4.5–32 V recommended, 40 V max, <0.01 µA off, microcontroller OFF input) would have to sit after the regulator's clamp stage, because 40 V is below the SMBJ33A's 53.3 V clamp ([Pololu SV pushbutton switch][pololu-pbsw]).
- **Raspberry Pi caveats.**
  - The Zero family lacks the low-voltage detection the larger Pis have. Raspberry Pi warns that power drop-outs can corrupt storage ([Raspberry Pi docs][rpi-docs]).
  - Inference: a cranking dip will reset a Pi. Its SD card needs a read-only or otherwise resilient file system before it goes near a car.

**A side note for the boards ticket.** The bus pins of an SN65HVD230 only take −4 to +16 V ([SN65HVD230 datasheet][sn65hvd230]). A TJA1051's bus pins take ±58 V ([TJA1051 datasheet][tja1051]). Inference: a wiring slip that puts pin 16, or a 24–26 V jump start, onto a CAN line kills the former but not the latter.

## Case and connector

- **OBD plug shells.**
  - Generic J1962 male shells with screws: Elecbee sells one for US$2.13 (contents and dimensions not stated) ([Elecbee J1962M][elecbee]), and many are on AliExpress for US$1–4 ([AliExpress OBD shells][ali-shell]).
  - SparkFun's OBD-II male connector (#09911) is listed at DigiKey for US$2.66, with a 12-week lead time ([DigiKey SparkFun 09911][dk-sparkfun]).
  - Electrokit (Sweden) sells a male OBD-II connector with housing that holds a small PCB, for SEK 79. Board dimensions aren't given ([Electrokit][electrokit]).
- **Purpose-made OBD enclosures (Minitools / Savix, Italy).** The SEP-A-OBD series is ABS (UL94 V-0) or clear polycarbonate. It takes a separate 16-pin male OBD connector, the SEP-A-OBD-E2 ([Minitools catalogue][minitools]).
  - At TME the A-OBD-A enclosure (48 × 88 × 24 mm outside) costs US$1.99, with 136 in stock ([TME A-OBD-A][tme-a-obd-a]).
  - The A-OBD-E2 male connector costs US$3.18, with 897 in stock (TME Canada page) ([TME A-OBD-E2][tme-a-obd-e2]).
  - Inference: an ESP32 dev board or a Pi Zero 2 W (65 × 30 mm) might fit the 88 mm case. Check the inside dimensions in the drawing before ordering.
- **Plug-on-a-lead instead.** A male OBD pigtail into a small project box keeps weight and leverage off the car's socket, and fits any board. The [bench-gear note][note-bench] already lists a male open-wire pigtail on Amazon.sa.
  - Inference: the lead's inductance makes hot-plug ringing worse ([Pololu LC spikes][pololu-lc]), so the bulk capacitor matters more here.
- **Reference sizes.** Freematics' ESP32 dongle is 60 × 48 × 20 mm ([Freematics][freematics]). That's about the size a plug-mounted ESP32 device should aim for.

## Recommended power-input chain

**Research-derived, not a decision.** It goes into an ADR only after the boards ticket picks a board.

```
OBD pin 16 ──F1──┬────D2────┬───────────── U1 VIN    U1 VOUT (5 V) ── board 5 V / VIN
(battery +)      │          │                                          (board LDO → 3.3 V)
                 D1         C1                   R1
                 │          │          ┌─────────┴─ from D2 output
                 │          │          │  R2 ── MCU ADC (battery voltage)
OBD pin 5 ───────┴──────────┴──────────┴───── U1 GND ── board GND ── CAN transceiver GND
(signal ground; pin 4 only if pin 5 is missing, per ELM327)

F1  resettable fuse, Littelfuse 60R050 (0.5 A hold, 60 V)
D1  TVS SMBJ33A, cathode to the fused line (or SMCJ33A for more pulse margin)
D2  Schottky 1N5819 (40 V, 1 A), or Pololu #5382 ideal-diode board
C1  47–100 µF electrolytic, ≥63 V, close to U1, in parallel with U1's ceramics
U1  Pololu D45V5F5 (5.2–65 V in, 5 V, ~0.5 A) — or D45V5F3 for a 3.3 V-only board
R1/R2  divider scaled to the ADC; add a series resistor at the pin
```

Why each part (inference built on the sources above):

- **F1** limits the device to well under the car's 10–15 A fuse. It trips on reverse polarity, when D1 conducts, and resets afterwards. 60 V covers everything except the unclamped load dump.
- **D1** stays off at 26 V for 60 s (jump start) and at 35 V (clamped load dump), because its minimum breakdown is 36.7 V. It clamps hot-plug ringing and the ISO 7637-2 pulses below 53.3 V, and it crowbars reverse polarity.
- **D2** stops C1 and U1 seeing the forward drop of D1 during a negative pulse or reverse polarity. It only ever sees a few volts in reverse.
- **C1** damps hot-plug ringing, as Pololu recommends for the D45V5Fx ([Pololu D45V5F5][pololu-d45v5f5]). It also holds the input up for a moment during short dips.
- **U1** is rated 65 V, above D1's worst clamp. Its quiescent current is under 0.2 mA, so it adds little to sleep current.
- **What it doesn't cover:** the unclamped 79–101 V load dump, which D1 and F1 aren't sized for, and a full cold-crank dip. The device resets in a cold crank. That needs a buck-boost or a much larger hold-up ([MPS crank note][mps-crank]), and isn't worth it for a scan tool.

**Rough cost, ESP32 or STM32 path.**

| Part | Reference price | Source |
|---|---|---|
| F1 Littelfuse 60R050XU | €0.62 | [Farnell][farnell-60r] |
| D1 SMBJ33A | £0.16 each (pack of 25, £4.00) | [RS][rs-smbj33a] |
| D2 1N5819, or Pololu #5382 | Estimate <US$0.30 / US$3.79 | [Pololu reverse-voltage protection][pololu-rvp] |
| C1 47–100 µF 63 V electrolytic | Estimate US$0.30 | — |
| U1 Pololu D45V5F5 | US$5.75 | [Pololu D45V5F5][pololu-d45v5f5] |
| Divider resistors, wake button, LED, wire | Estimate US$1–2 | — |
| OBD male plug + case | US$1–4 (AliExpress shell), or US$3.18 + US$1.99 (Minitools at TME) | [AliExpress OBD shells][ali-shell]; [TME A-OBD-E2][tme-a-obd-e2]; [TME A-OBD-A][tme-a-obd-a] |
| **Parts subtotal** | **About US$12–20 (SAR 45–75)** | Estimate |
| Shipping | TME standard US$19.90 to Saudi Arabia; Pololu international shipping (cost not read); duties extra | [TME][tme-ship]; [Pololu ordering][pololu-order] |

**Pi Zero 2 W path.**

- Changes from the ESP32 path:
  - U1 becomes a Pololu D42V55F5: 60 V, 6 A, reverse protection built in so D2 can go, and an EN pin. Family price US$47.95.
  - F1 becomes a 60R075 or a 2 A MINI blade fuse, so the Pi's peaks don't trip it.
- That comes to about US$55–65 in parts (estimate).
- The cheaper compromise is a D36V28F5 (US$31.95, 50 V) with an SMBJ28A in place of the SMBJ33A. It accepts that D1 conducts during a 35 V clamped load dump ([Pololu D36V28F5][pololu-d36v28f5]; [Littelfuse SMCJ-HR datasheet][lf-smcj]).

**Cheapest path.** An XL7015 board (80 V, about US$1–2 on AliExpress) in place of U1, set to 5.0 V on the bench first. Its 2.5 mA quiescent current is still small next to the board ([XL7015 datasheet][xl7015]). Clone quality is the risk.

**Bench checks before the car** (practice, not from a source). They need a current-limited supply that reaches at least 26 V, ideally 35 V. The [bench-gear note][note-bench] only budgets a fixed 12 V adapter.

1. At 12.6 V, measure input current in each mode: Wi-Fi active, idle, asleep.
2. Step from 12.6 V down to about 5 V and back, to stand in for a crank. The device should reset cleanly and never corrupt storage.
3. Hold 26 V for 60 s. D1 should stay cold and U1 keep running.
4. If the supply allows, apply 35 V briefly. It should run, with D1 cold.
5. Apply −14 V with the supply limited to about 1 A. F1 should trip, D1 conduct, and the device survive. Then confirm F1 resets.
6. Plug and unplug from the 12 V bench socket many times. If a scope is available, look at the spike at U1's input.

## Alternative: don't use pin 16 at all

The device could run from a USB power bank and use only pin 5 as the CAN ground reference. That's how the [bench-gear note][note-bench] wires the USB-CAN adapters: pin 16 insulated and unused.

Inference:

- This removes every supply transient and the battery-drain question, at the cost of a battery to keep charged.
- The CAN pins still need transceivers that survive a fault to battery voltage (side note above).
- This is a reasonable fallback for early car tests, before the power front end is built and bench-tested.

## Open questions

1. **Which board** (separate boards ticket). The board decides the regulator path (ESP32/STM32 or Pi), the 5 V or 3.3 V feed, the transceiver's bus-pin ratings, and its real deep-sleep current with regulator, USB chip and LEDs.
2. **The reference cars' own fuse tables.** The Fusion and Expedition tables come from US manuals; the Elantra tables from a 2012 US MD manual and a general-market CN7 manual. Check each car's fuse box label. Find which CN7 fuse (MODULE1 or MODULE5) actually feeds pin 16.
3. **Pins 4 and 5 on each car.** Are both fitted, and how many ohms apart? Measure with the meter plan in the [bench-gear note][note-bench].
4. **Clamped or unclamped alternators.** Whether the four cars' alternators have central load-dump suppression (Test B) wasn't found. It only matters for scans with the engine running.
5. **Pin 16's current requirement in J1962 / ISO 15031-3.** The standard text wasn't readable. The device's under-1 A draw makes this academic, but the figure would be worth having.
6. **Saudi prices and stock.** Amazon.sa and noon couldn't be read. The Fruugo and desertcart pages were stale stored copies. Pololu's shipping cost to Saudi Arabia wasn't read. TME's stock of the D45V5F5 wasn't confirmed.
7. **Bench supply.** The chain's tests need a supply that reaches 26–35 V with a current limit. Is one available, or does it go on the shopping list?
8. **ESP32 soft-AP average current** with the chosen firmware: the 50–75 mA estimate needs a measurement.

## Confidence

**Medium overall.**

- **High** for the transient levels: ISO 16750-2 load dump Test A and B, jump start, reverse polarity, ISO 7637-2 pulse ranges. Several independent maker notes (TI, ADI, Nexperia, MCC, ST, Littelfuse) agree, and the 2023 jump-start change comes from the standard's own preview.
- **High** for part ratings, read from datasheets and maker pages: SMBJ/SMCJ voltages, 60R fuses, Pololu regulators, ESP32, STM32, TJA1051 and SN65HVD230 currents, and Raspberry Pi current.
- **Medium** for what applies to the reference cars. Fuse tables are from US or general-market manuals, not the exact cars. Whether their alternators are clamped is unknown.
- **Medium** for the recommended chain. It follows from the sources' selection rules, but the 35 V-breakdown argument and the "accept the unclamped load dump" choice are my judgement, and nothing has been bench-tested.
- **Low** for Saudi prices and delivery: Amazon.sa and noon were unreadable, the marketplace pages were stale, and the AliExpress prices are mostly promotional.

## Sources

All checked 2026-12-06. Where the fetch tool served a stored copy, its capture date is in brackets ("unknown" where the tool gave none).

Project notes:

- Motorphile, "Which bench gear to buy" (#10), `docs/research/bench-gear.md`.
- Motorphile, "How the Hyundai Elantras expose their control units" (#5), `docs/research/hyundai-elantra-diagnostics.md`.
- Motorphile, "How the Fords expose their control units" (#6), `docs/research/ford-diagnostics.md`.

Standards and standard summaries:

- SAE, J1962_201607 Diagnostic Connector, abstract. <https://saemobilus.sae.org/standards/j1962_201607-diagnostic-connector>
- ISO 15031-3:2004 preview (front matter only), ANSI webstore. <https://webstore.ansi.org/preview-pages/ISO/preview_ISO+15031-3-2004.pdf> [unknown]
- iTeh Standards, ISO 16750-2:2023 catalogue page and preview. <https://standards.iteh.ai/catalog/standards/iso/6ba3ffbe-bac2-4715-bdae-3e78e92681e5/iso-16750-2-2023>
- Wikipedia, On-board diagnostics (J1962 pinout summary). <https://en.wikipedia.org/wiki/On-board_diagnostics> [2026-11-16]
- pinouts.ru, OBD-II pinout (secondary; last updated 2022-06-28). <https://pinouts.ru/CarElectronics/car_obd2.shtml>

Application notes on automotive transients and protection:

- Texas Instruments, SNOAA13, "TLV1805-Q1 EVM ISO testing results", Feb 2019. <https://ti.com/lit/pdf/snoaa13>
- Texas Instruments, TIDUC41, "Automotive 12- and 24-V Battery Input Protection Reference Design", Nov 2016. <https://ti.com/lit/ug/tiduc41/tiduc41.pdf> [2026-12-03]
- Texas Instruments, SNOAAA1, "Protection against Unsuppressed Load Dump in Automotive Systems using LM74930-Q1", Nov 2023. <https://ti.com/lit/pdf/snoaaa1>
- Texas Instruments, SLVA139, "Reverse Current/Battery Protection Circuits", Jun 2003. <https://www.ti.com/lit/an/slva139/slva139.pdf>
- Analog Devices, D. Eddleman, "Low Quiescent Current Surge Stopper: Robust Automotive Supply Protection for ISO 7637-2 and ISO 16750-2 Compliance", 2017. <https://www.analog.com/en/resources/technical-articles/low-quiescent-current-surge-stopper-robust-automotive-supply-protection.html> [2026-12-06]
- MCC (Micro Commercial Components), "Quick Guide on Automotive Load Dump Protection (ISO 16750-2), Part 1", AN5001 Rev02. <https://solutions.mccsemi.com/hubfs/AN0005%20Load%20Dump%20Part%201%20PDF%20June%202026_v002.pdf> [2026-12-06]
- Littelfuse, "Automotive Circuit Protection using Littelfuse Automotive TVS Diodes", 2015. <https://www.mouser.com/pdfdocs/Littelfuse_TVS_Diode_Automotive_Circuit_Protection_Using_Automotive_TVS_Diodes_Application_Notepdf.pdf> [2026-12-06]
- Nexperia, IAN50007, "Conducted battery line transients". <https://www.nexperia.com/applications/interactive-app-notes/IAN50007_Conducted_battery_line_transients>
- Nexperia, IAN50001, "Reverse battery protection in automotive applications", updated 2021-11-29. <https://www.nexperia.com/applications/interactive-app-notes/IAN50001_automotive-reverse-battery-protection>
- STMicroelectronics, TA0338, "Designing robust protection of automotive power rails against overvoltage and reverse polarity battery hazards", Nov 2009. <https://www.st.com/resource/en/technical_article/ta0338-designing-robust-protection-of-automotive-power-rails-against-overvoltage-and-reverse-polarity-battery-hazards-stmicroelectronics.pdf>
- Monolithic Power Systems, "Design Considerations to Sustain Automotive Crank Conditions". <https://www.monolithicpower.com/en/learning/resources/design-considerations-to-sustain-automotive-crank-conditions>
- Pololu, "Understanding Destructive LC Voltage Spikes". <https://www.pololu.com/docs/0J16/all>

Owner's manuals (fuse tables):

- Ford, 2012 Fusion Owner's Guide (US, 2nd printing), p. 257, via manualsdir. <https://www.manualsdir.com/manuals/602113/ford-2012-fusion-v2.html?page=257>
- Ford, 2009 Expedition Owner's Guide (US, 1st printing), p. 326, via manualsdir. <https://manualsdir.com/manuals/602228/ford-2009-expedition-v1.html?page=326>
- Hyundai, CN7 2025 owner's manual (general market), "Fuse/relay panel description". <https://ownersmanual.hyundai.com/full_webhelp/CN7/2025/en_GN/id0456403cf46.html>
- Hyundai, 2012 Elantra owner's manual (US), p. 343, via manualsdir. <https://www.manualsdir.com/manuals/772766/hyundai-2012-elantra.html?page=343>

Parts: datasheets and maker pages:

- Littelfuse, SMCJ-HR series datasheet (1500 W), rev. 2020-03-10, via Mouser. <https://www.mouser.com/datasheet/2/240/media-3323685.pdf> [2026-12-04]
- DigiKey, Littelfuse SMBJ26A. <https://www.digikey.com.mx/en/products/detail/littelfuse-inc/SMBJ26A/285998>
- RS Components UK, Littelfuse SMBJ33A. <https://uk.rs-online.com/web/p/tvs-diodes/7645613> [2026-10-04]
- Littelfuse, 60R series PPTC datasheet (2008), via Mouser. <https://www.mouser.com/catalog/specsheets/littelfuse_60r.pdf> [2026-11-25]
- Farnell Ireland, Littelfuse 60R050XU. <https://ie.farnell.com/littelfuse/60r050xu/polyfuse-ptc-radial-0-5a/dp/1822252>
- Littelfuse, MINI blade fuse 32 V catalogue page (2012), via RS. <https://docs.rs-online.com/fc43/0900766b8002e90e.pdf> [2026-12-05]
- Vishay, 1N5817–1N5819 datasheet, rev. 2020-07-01. <https://www.vishay.com/docs/88525/1n5817.pdf> [2026-12-05]
- Pololu, Reverse Voltage Protection and Ideal Diodes. <https://www.pololu.com/category/329/reverse-voltage-protection-and-ideal-diodes> [2026-12-06]
- Pololu, Step-Down Voltage Regulators (family list). <https://www.pololu.com/category/131/step-down-voltage-regulators>
- Pololu, D45V5F5 (#5433). <https://www.pololu.com/product/5433> (read via the product-info page) [2026-12-06]
- Pololu, D45V5F3 (#5432). <https://www.pololu.com/product/5432>
- Pololu, D36V6F5 (#3792). <https://www.pololu.com/product/3792> [2026-12-05]
- Pololu, D36V28F5 (#3782). <https://www.pololu.com/product/3782> [2026-12-06]
- Pololu, D42V55F5 (#5571). <https://www.pololu.com/product/5571> (read via the product-info page) [2026-12-03]
- Pololu, Mini Pushbutton Power Switch with Reverse Voltage Protection, SV (#2809). <https://www.pololu.com/product/2809> [2026-12-04]
- XLSEMI, XL7015 datasheet rev 1.4 (via ChipDip). <https://static.chipdip.ru/lib/952/DOC005952744.pdf>
- Espressif, ESP32 datasheet v5.3. <https://documentation.espressif.com/esp32_datasheet_en.pdf> [2026-12-06]
- Espressif, ESP-IDF v5.5 Wi-Fi driver guide (power saving, AP sleep). <https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32/api-guides/wifi.html> [2026-12-01]
- STMicroelectronics, STM32G431 datasheet DS12589 rev 6 (Oct 2021). <https://www.st.com/resource/en/datasheet/stm32g431rb.pdf> [2026-12-06]
- Raspberry Pi, documentation, "Raspberry Pi hardware" (power supply). <https://www.raspberrypi.com/documentation/computers/raspberry-pi.html> [2026-12-06]
- NXP, TJA1051 datasheet rev 9 (2017-11-28). <https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf> [2026-12-06]
- Texas Instruments, SN65HVD230 datasheet rev O (Apr 2018). <https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf> [2026-12-06]
- Texas Instruments, TCAN1043-Q1 datasheet rev G (Dec 2024). <https://www.ti.com/lit/ds/symlink/tcan1043-q1.pdf>
- Elm Electronics, ELM327 datasheet (v2.2 command set). <https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf> [2026-12-06]

Battery drain:

- Snap-on UK, D. Coleman, "Parasitic Draw Diagnosis" (Tech Focus). <https://www.snapon.com/EN/UK/Diagnostics/News-Centre/technical-focus/Parasitic-Draw-Diagnosis> [2026-12-06]
- Odyssey (EnerSys), "Parasitic Draw Best Practices" white paper. <https://www.odysseybattery.com/wp-content/uploads/sites/2/Parasitic-Draw-White-Paper.pdf>
- MeatPi, WiCAN firmware docs, "Sleep Mode". <https://meatpihq.github.io/wican-fw/config/sleep-mode> [2026-12-05]

Ready-made boards, cases and connectors:

- Crowd Supply, MeatPi WiCAN. <https://www.crowdsupply.com/meatpi-electronics/wican> [unknown]
- Autosport Labs, ESP32-CAN-X2 product page. <https://autosportlabs.com/product/esp32-can-x2-dual-can-bus-automotive-grade-development-board/embed>
- CNX Software, "Autosport Labs ESP32-CAN-X2 board…", 2024-06-17 (news article, for the power specs the maker page didn't show). <https://www.cnx-software.com/2024/06/17/autosport-labs-esp32-can-x2-board-combines-two-can-bus-transceivers-with-automotive-grade-power-supply/> [2026-12-05]
- Waveshare, ESP32-S3-CAN-2CH. <https://www.waveshare.com/esp32-s3-can-2ch.htm?sku=35815> [unknown]
- Freematics, ONE+. <https://freematics.com/products/freematics-one-plus/>
- Elecbee, Male OBD2 16-pin plug shell J1962M. <https://www.elecbee.com/en-52032-automobile-male-obd2-16-pin-connector-plug-shell-obd-plug-j1962m>
- DigiKey, SparkFun 09911 OBD-II connector. <https://www.digikey.com/en/products/detail/sparkfun-electronics/09911/17828258> [2026-10-27]
- Electrokit, OBD2 connector male with housing. <https://www.electrokit.com/en/obd2-kontakt-hane-med-kapsling>
- Savix / Minitools, OBD2 modular cases catalogue, v4.0 (2025-02-21). <https://store.minitools.com/media/pdf/new-obd2-modular-cases-diagnostic-connectors-for-electronics-datasheet.pdf>
- TME (Saudi Arabia), Minitools A-OBD-A. <https://www.tme.eu/sa/en/details/a-obd-a/multipurpose-enclosures/minitools/>
- TME (Canada), Minitools SEP-A-OBD-E2. <https://www.tme.com/ca/en/details/a-obd-e2/enclosures-other-accessories/minitools/sep-a-obd-e2/> [unknown]

Shops, shipping and currency:

- Pololu, Ordering Information. <https://pololu.com/ordering> [2026-12-04]
- Pololu, Distributors. <https://www.pololu.com/distributors> [2026-12-06]
- TME (Saudi Arabia), means and cost of transport. <https://www.tme.eu/sa/en/how-to-buy/7198/means-and-cost-of-transport/>
- TME (Saudi Arabia), Pololu catalogue. <https://www.tme.eu/sa/en/katalog/p,pololu_959/>
- DigiKey, international shipping rates. <https://www.digikey.com/en/help-support/delivery-information/international-shipping-rates>
- AliExpress search, "xl7015 step down module". <https://www.aliexpress.com/w/wholesale-xl7015-step-down-module.html>
- AliExpress search, "smbj33a". <https://www.aliexpress.com/w/wholesale-smbj33a.html>
- AliExpress search, "ideal diode module anti reverse". <https://www.aliexpress.com/w/wholesale-ideal-diode-module-anti-reverse.html>
- AliExpress search, "mini blade fuse holder inline". <https://www.aliexpress.com/w/wholesale-mini-blade-fuse-holder-inline.html> [2026-11-17]
- AliExpress search, "obd2 male connector shell pcb". <https://www.aliexpress.com/w/wholesale-obd2-male-connector-shell-pcb.html>
- Fruugo Saudi Arabia, "12V to 5V DCDC Step Down Converter 5A, Wide 8V60V Input". <https://www.fruugosaudiarabia.com/12v-to-5v-dcdc-step-down-converter-5a-wide-8v60v-input-voltage-regulator-module/p-459932593-968227209> [unknown; delivery dates shown were Feb–Mar 2026]
- Fruugo Saudi Arabia, "19PCS SMBJ26A … TVS Diode". <https://www.fruugosaudiarabia.com/19pcs-smbj26a-do214aa-tvs-diode-26v-unidirectional-transient-voltage-suppressor/p-458420965> [unknown; delivery dates shown were Jan–Feb 2026]
- Fruugo Saudi Arabia, "Hardwire kit with OBD power cable for dash cam 12-24V". <https://www.fruugosaudiarabia.com/hardwire-kit-with-obd-power-cable-for-dash-cam-12-24v/p-409988459> [unknown]
- desertcart Saudi Arabia, "XMSJSIY OBD Power Cable for Dash Camera Type C". <https://www.desertcart.com.sa/products/565916240-xmsjsiy-obd-power-cable-for-dash-camera-type-c-obd2.md> [unknown]
- ubuy Saudi Arabia, "DC-DC 1.25-35V LM2596 Step-Down Buck Converter". <https://www.ubuy.com.sa/en/product/3VJJT9FKM-dc-dc-1-25-35v-lm2596-step-down-buck-dc-dc-converter-power-supply-module> [unknown]
- Amazon.sa search for "SMBJ33A": refused (robots rules). <https://www.amazon.sa/s?k=SMBJ33A&language=en>
- Saudi Central Bank (SAMA), "SAMA Affirms Commitment to Exchange Rate Policy" (2020), as used in the bench-gear note. <https://www.sama.gov.sa/en-US/MediaCenter/News/Pages/news-557.aspx>

Leads (not sources):

- diag.net thread on whether Kia/Hyundai diagrams show pin 16 as something other than battery power. The thread concluded the diagrams were drawn from the back of the connector, so the pin numbers were mirrored. A reminder to ring out pins with a meter rather than trust a diagram's orientation. <https://diag.net/discussion/sw7clmfwjn3fbw6y5nxf9rxbjc> [2026-12-06]
- CNX Software on Longan Labs' CANBed RP2040 (9–28 V input via the CAN connector). Its 28 V limit sits below the 35 V clamped load dump. <https://cnx-software.com/?p=94215> [unknown]

[note-bench]: bench-gear.md
[wiki-obd]: https://en.wikipedia.org/wiki/On-board_diagnostics
[pinouts]: https://pinouts.ru/CarElectronics/car_obd2.shtml
[sae-j1962]: https://saemobilus.sae.org/standards/j1962_201607-diagnostic-connector
[iso15031]: https://webstore.ansi.org/preview-pages/ISO/preview_ISO+15031-3-2004.pdf
[iso16750]: https://standards.iteh.ai/catalog/standards/iso/6ba3ffbe-bac2-4715-bdae-3e78e92681e5/iso-16750-2-2023
[ti-snoaa13]: https://ti.com/lit/pdf/snoaa13
[ti-tiduc41]: https://ti.com/lit/ug/tiduc41/tiduc41.pdf
[ti-snoaaa1]: https://ti.com/lit/pdf/snoaaa1
[ti-slva139]: https://www.ti.com/lit/an/slva139/slva139.pdf
[adi-ltc4380]: https://www.analog.com/en/resources/technical-articles/low-quiescent-current-surge-stopper-robust-automotive-supply-protection.html
[mcc-an]: https://solutions.mccsemi.com/hubfs/AN0005%20Load%20Dump%20Part%201%20PDF%20June%202026_v002.pdf
[lf-auto-tvs]: https://www.mouser.com/pdfdocs/Littelfuse_TVS_Diode_Automotive_Circuit_Protection_Using_Automotive_TVS_Diodes_Application_Notepdf.pdf
[nex-ian50007]: https://www.nexperia.com/applications/interactive-app-notes/IAN50007_Conducted_battery_line_transients
[nex-ian50001]: https://www.nexperia.com/applications/interactive-app-notes/IAN50001_automotive-reverse-battery-protection
[st-ta0338]: https://www.st.com/resource/en/technical_article/ta0338-designing-robust-protection-of-automotive-power-rails-against-overvoltage-and-reverse-polarity-battery-hazards-stmicroelectronics.pdf
[mps-crank]: https://www.monolithicpower.com/en/learning/resources/design-considerations-to-sustain-automotive-crank-conditions
[pololu-lc]: https://www.pololu.com/docs/0J16/all
[om-fusion]: https://www.manualsdir.com/manuals/602113/ford-2012-fusion-v2.html?page=257
[om-exp]: https://manualsdir.com/manuals/602228/ford-2009-expedition-v1.html?page=326
[om-cn7]: https://ownersmanual.hyundai.com/full_webhelp/CN7/2025/en_GN/id0456403cf46.html
[om-md]: https://www.manualsdir.com/manuals/772766/hyundai-2012-elantra.html?page=343
[lf-smcj]: https://www.mouser.com/datasheet/2/240/media-3323685.pdf
[dk-smbj26a]: https://www.digikey.com.mx/en/products/detail/littelfuse-inc/SMBJ26A/285998
[rs-smbj33a]: https://uk.rs-online.com/web/p/tvs-diodes/7645613
[lf-60r]: https://www.mouser.com/catalog/specsheets/littelfuse_60r.pdf
[farnell-60r]: https://ie.farnell.com/littelfuse/60r050xu/polyfuse-ptc-radial-0-5a/dp/1822252
[lf-mini]: https://docs.rs-online.com/fc43/0900766b8002e90e.pdf
[vishay-1n5819]: https://www.vishay.com/docs/88525/1n5817.pdf
[pololu-rvp]: https://www.pololu.com/category/329/reverse-voltage-protection-and-ideal-diodes
[pololu-sd]: https://www.pololu.com/category/131/step-down-voltage-regulators
[pololu-d45v5f5]: https://www.pololu.com/product/5433
[pololu-d45v5f3]: https://www.pololu.com/product/5432
[pololu-d36v6f5]: https://www.pololu.com/product/3792
[pololu-d36v28f5]: https://www.pololu.com/product/3782
[pololu-d42v55f5]: https://www.pololu.com/product/5571
[pololu-pbsw]: https://www.pololu.com/product/2809
[pololu-order]: https://pololu.com/ordering
[pololu-dist]: https://www.pololu.com/distributors
[xl7015]: https://static.chipdip.ru/lib/952/DOC005952744.pdf
[esp32-ds]: https://documentation.espressif.com/esp32_datasheet_en.pdf
[esp-wifi]: https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32/api-guides/wifi.html
[stm32-ds]: https://www.st.com/resource/en/datasheet/stm32g431rb.pdf
[rpi-docs]: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html
[tja1051]: https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf
[sn65hvd230]: https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf
[tcan1043]: https://www.ti.com/lit/ds/symlink/tcan1043-q1.pdf
[elm]: https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf
[snapon]: https://www.snapon.com/EN/UK/Diagnostics/News-Centre/technical-focus/Parasitic-Draw-Diagnosis
[odyssey]: https://www.odysseybattery.com/wp-content/uploads/sites/2/Parasitic-Draw-White-Paper.pdf
[wican-sleep]: https://meatpihq.github.io/wican-fw/config/sleep-mode
[wican-cs]: https://www.crowdsupply.com/meatpi-electronics/wican
[asl-x2]: https://autosportlabs.com/product/esp32-can-x2-dual-can-bus-automotive-grade-development-board/embed
[cnx-x2]: https://www.cnx-software.com/2024/06/17/autosport-labs-esp32-can-x2-board-combines-two-can-bus-transceivers-with-automotive-grade-power-supply/
[ws-2ch]: https://www.waveshare.com/esp32-s3-can-2ch.htm?sku=35815
[freematics]: https://freematics.com/products/freematics-one-plus/
[elecbee]: https://www.elecbee.com/en-52032-automobile-male-obd2-16-pin-connector-plug-shell-obd-plug-j1962m
[dk-sparkfun]: https://www.digikey.com/en/products/detail/sparkfun-electronics/09911/17828258
[electrokit]: https://www.electrokit.com/en/obd2-kontakt-hane-med-kapsling
[minitools]: https://store.minitools.com/media/pdf/new-obd2-modular-cases-diagnostic-connectors-for-electronics-datasheet.pdf
[tme-a-obd-a]: https://www.tme.eu/sa/en/details/a-obd-a/multipurpose-enclosures/minitools/
[tme-a-obd-e2]: https://www.tme.com/ca/en/details/a-obd-e2/enclosures-other-accessories/minitools/sep-a-obd-e2/
[tme-ship]: https://www.tme.eu/sa/en/how-to-buy/7198/means-and-cost-of-transport/
[tme-pololu]: https://www.tme.eu/sa/en/katalog/p,pololu_959/
[dk-ship]: https://www.digikey.com/en/help-support/delivery-information/international-shipping-rates
[ali-xl7015]: https://www.aliexpress.com/w/wholesale-xl7015-step-down-module.html
[ali-smbj]: https://www.aliexpress.com/w/wholesale-smbj33a.html
[ali-rvp]: https://www.aliexpress.com/w/wholesale-ideal-diode-module-anti-reverse.html
[ali-fuse]: https://www.aliexpress.com/w/wholesale-mini-blade-fuse-holder-inline.html
[ali-shell]: https://www.aliexpress.com/w/wholesale-obd2-male-connector-shell-pcb.html
[fruugo-buck]: https://www.fruugosaudiarabia.com/12v-to-5v-dcdc-step-down-converter-5a-wide-8v60v-input-voltage-regulator-module/p-459932593-968227209
[fruugo-smbj]: https://www.fruugosaudiarabia.com/19pcs-smbj26a-do214aa-tvs-diode-26v-unidirectional-transient-voltage-suppressor/p-458420965
[fruugo-obdcable]: https://www.fruugosaudiarabia.com/hardwire-kit-with-obd-power-cable-for-dash-cam-12-24v/p-409988459
[dc-obdcable]: https://www.desertcart.com.sa/products/565916240-xmsjsiy-obd-power-cable-for-dash-camera-type-c-obd2.md
[ubuy-lm2596]: https://www.ubuy.com.sa/en/product/3VJJT9FKM-dc-dc-1-25-35v-lm2596-step-down-buck-dc-dc-converter-power-supply-module
[sama]: https://www.sama.gov.sa/en-US/MediaCenter/News/Pages/news-557.aspx
