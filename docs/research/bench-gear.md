# Which bench gear to buy

Ticket: Which bench gear to buy (#10)

**Question.** Which build and test gear does v1 development need, matched to the buses the reference cars expose? That means a USB-to-CAN adapter (or two) that can listen and send on HS-CAN (pins 6/14, 500 kbit/s) and Ford MS-CAN (pins 3/11, 125 kbit/s), ideally CAN FD-capable, with Linux and macOS tooling. It also means a way to reach pins 3/11, a K-line interface in case the 2015 Elantra's body units live there, a breakout or splitter, a multimeter plan, a safe bench supply, and prices and availability in Saudi Arabia. The bench gear shares a US$300 budget with the eventual device.

**Research only: nothing here is built yet.** All sources were checked on 2026-12-06. Where the fetch tool served a stored copy, the copy's date is given in the Sources list. No data from a real car is in this note.

## Short answer

- **Minimal kit, about US$75–100 at reference prices (SAR 280–375), depending on whether a meter is needed:**
  - Two identical STM32G431 CANable-type adapters, ideally the isolated Makerbase "CANable Pro V2.0" (US$28.48 each at a reseller).
  - One male OBD-II plug with open wires.
  - Lever connectors or a terminal strip, two 120 Ω resistors and hook-up wire.
  - A multimeter, if one isn't already at hand.
  - One adapter goes on 6/14 and one on 3/11, so the Fusion's HS-CAN and MS-CAN can be logged at the same time as `can0` and `can1` under Linux SocketCAN. The STM32G431 has a CAN FD controller, so the same adapter can check the 2025 Elantra's port for FD frames, using the beta slcan FD firmware or a third-party gs_usb FD firmware (both to be proven on the bench first).
- **Fuller kit, about US$170–200 (SAR 640–750):**
  - Adds an OBDLink EX USB (US$69.95). It covers K-line (ISO 9141-2 / ISO 14230-4) for the 2015 Elantra, gives a second MS-CAN route, and runs FORScan reference scans on the Fords under Windows.
  - Adds a 16-pin Y-splitter, to log what a commercial tool sends in listen-only mode.
  - Adds a bench "car socket": a female OBD pigtail, a 12 V adapter and an inline fuse.
  - Optionally adds a KKL (FTDI) K-line cable as a fallback.
- **K-line gear isn't deadline-critical.** The 2015 Elantra is only available from January 2027 ([Hyundai note][note-hy]). Only the Fusion and the 2025 Elantra are tied to 31 December 2026, and both need only CAN.
- **Saudi prices and stock could not be confirmed.**
  - Amazon.sa and noon refuse automated reading (robots rules or errors), so no SAR price or delivery date was read from them.
  - A web search index does show Amazon.sa listings for every item class in the kit (shopping table below). That shows the listings exist; it doesn't show stock, price or delivery date.
  - The open-hardware makers' own shops are sold out or closed: Openlight Labs (CANable) is sold out, and Macchina's Tindie shop is "taking a break". So the realistic sources are clones on Amazon.sa or AliExpress.
  - **Check by hand by about 12 December** that the delivery date shown is on or before 18 December.
- **Not recommended for this budget:**
  - PEAK PCAN-USB (US$256, classic CAN only).
  - Kvaser: the Leaf Light HS v2 is end-of-life and has no silent mode; the Leaf v3 costs US$358–370.
  - Macchina M2: out of stock.
  - OBDLink MX+: US$139.95, Bluetooth.
  - Cheap ELM327 "HS/MS switch" cables.
  - Waveshare USB-CAN-B: its Linux interface isn't documented.
  - Do-it-yourself ESP32/MCP2515 boards: there isn't time before 20 December.

## What the cars need from the gear

From the two finished notes ([Ford note][note-ford], [Hyundai note][note-hy]):

| Car | When available | Buses at the port | Gear consequence |
|---|---|---|---|
| Ford Fusion 2012 (GCC) | Until 31 Dec 2026 | HS-CAN 6/14 at 500 kbit/s; MS-CAN 3/11 at 125 kbit/s (Ford convention, to confirm) | Two CAN channels, one per pair, ideally logged together |
| Ford Expedition 2009 (GCC) | Not available | Same two buses | Same gear; answers stay unconfirmed |
| Hyundai Elantra 2025 (China, CN7) | Until 31 Dec 2026 | Classic CAN 6/14, UDS; CAN FD at the port probably not | One CAN channel; an FD-capable controller settles the FD question |
| Hyundai Elantra 2015 (GCC, MD) | From January 2027 | Classic CAN 6/14 (500 kbit/s expected), KWP2000 on CAN; body units possibly on K-line (pin 7) or on manufacturer pins | One CAN channel; K-line interface if pin 7 is fitted; second channel for any CAN pair on manufacturer pins |

## USB-to-CAN adapters compared

| Option | CAN channels | CAN FD | Linux | macOS | Silent / listen-only | Reference price | Verdict |
|---|---|---|---|---|---|---|---|
| **Makerbase CANable V2.0 / Pro V2.0** (STM32G431 + TJA1051T/3; Pro is isolated) | 1 | Yes in hardware; FD firmware is beta or third-party (below) | SocketCAN: gs_usb with candleLight firmware, or slcan | python-can (slcan or gs_usb), SavvyCAN (LAWICEL) | slcan: `M1` silent mode; gs_usb: driver flag, firmware support to test | Pro V2.0 US$28.48 (reseller) | **Recommended, ×2** |
| **CANable / candleLight clones, STM32F0** (e.g. Amazon.sa "CANable … TJA1051T/3" and "… ADM3053 Isolated") | 1 | No | gs_usb native (`can0`) | python-can gs_usb | Driver flag; firmware support to test | Openlight originals US$29–70, sold out | Good fallback for the MS-CAN channel |
| Openlight CANable 2.0 / Pro | 1 | 2.0: FD in beta slcan | as above | as above | as above | US$35 / US$60–70 | Sold out at the maker |
| Linux Automation candleLight FD (STM32G0B1) | 1 (footprint for 2) | Yes, gs_usb FD | gs_usb FD (kernel ≥ 5.18) | python-can gs_usb | as above | €46 + shipping (ex-VAT) | Good, but shipping from Germany by 20 Dec is unconfirmed |
| OBDLink EX (STN chip) | HS-CAN, MS-CAN, K-line, J1850, switched electronically | No | Serial (FTDI) with AT/ST commands; not SocketCAN | not listed by maker | ELM-style silent monitoring | US$69.95 | **Fuller kit**: K-line and Ford tool |
| Macchina M2 (SAM3X) | 2 CAN + single-wire CAN + 2 LIN/K + J1850 | not stated | SavvyCAN-style firmware | — | — | US$99 | Out of stock; seller on a break |
| PEAK PCAN-USB | 1 | No (PCAN-USB FD is a separate model; not checked) | PEAK's Linux driver | third-party MacCAN | — | US$256 | Over budget |
| Kvaser Leaf Light HS v2 / Leaf v3 | 1 | v2: no; v3: not checked | Linux, SocketCAN | — | v2: **no silent mode** | v2 EOL; v3 US$358–370 | Over budget |
| Waveshare 2-CH CAN HAT (2× MCP2515, isolated) | 2 | No | SocketCAN via SPI on a Raspberry Pi | — | Kernel listen-only | US$21.99 | Only if a Raspberry Pi is already owned |
| ESP32 TWAI, MCP2515 do-it-yourself | 1 each | No | needs own firmware / SPI host | — | ESP32: listen-only mode | parts only | Too slow to build before 20 Dec |

Details behind the table:

- **CANable family.**
  - The CANable 2.0 has USB-C, a 4-pin screw terminal (CAN-H, CAN-L, 5 V out, GND) and a switch for its on-board termination. Its stock firmware is slcan with beta FD support at 2 or 5 Mbit/s data rate; the alternative candleLight firmware doesn't carry FD frames ([canable.io][canable]; [Openlight CANable 2.0][ol-c2]).
  - The CANable Pro adds 2.5 kV isolation between USB and the bus ([canable.io][canable]).
  - Openlight Labs lists the CANable 2.0 at US$35, the Pro at US$60–70, the original at US$29 and an OBD pigtail at US$10, all sold out ([Openlight shop][ol-all]).
  - Makerbase's CANable V2.0 uses an STM32G431C8T6 and a TJA1051T/3 transceiver. It runs candleLight or slcan firmware, its termination is set with a jumper cap, and it accepts canable.io's firmware builds ([Makerbase manual V1.00][mks-manual]). Zephyr's board page confirms the STM32G431's on-chip FDCAN controller ([Zephyr MKS CANable V2.0][zephyr-mks]).
  - A UK reseller lists the isolated "MKS Makerbase CANable Pro V2.0" (STM32G431, signal and power isolation, CAN FD up to 5 Mbit/s) at US$28.48 and in stock ([onetwo3d][onetwo3d]). Pengutronix notes that the TJA1051T/3 transceiver is already CAN FD-capable ([Pengutronix, candleLight FD][ptx-fd]).
- **candleLight firmware and the STM32G431.**
  - Mainline candleLight_fw supports STM32F042/F072 boards. Its README says STM32G431 devices such as the CANable-MKS 2.0 are not supported, and that STM32G0B1 support isn't in mainline yet ([candleLight_fw][candle-fw]).
  - canable.io's updater nevertheless offers its own CANable 2.0 builds: slcan with FD (July 2022) and candleLight (July 2021) ([CANable 2.0 updater][canable-upd]).
  - Two third-party routes give gs_usb with FD on these chips; **neither is tested here**:
    - Elmue's "CANable 2.5" firmware claims bug-free candleLight with CAN FD on the STM32G431, tested on Makerbase boards ([Elmue CANable 2.5][elmue]).
    - CANnectivity (Zephyr-based) implements gs_usb with CAN FD ([CANnectivity][cannectivity]). Zephyr has a board definition for the MKS CANable V2.0.
- **Linux driver support.**
  - The kernel's gs_usb driver gained CAN FD in Linux 5.18 ([Pengutronix, candleLight FD][ptx-fd]).
  - It has a listen-only mode flag that a device must advertise ([gs_usb.c copy][gsusb-src]). Whether a given clone's firmware advertises it has to be tested (see "Bench set-up off the car").
  - The Linux Automation candleLight FD (STM32G0B1, TJA1051T/3, D-Sub 9) is sold at €54.74 including 19 % VAT (€46.00 before VAT) plus shipping ([LXA shop][lxa-shop]; [Pengutronix][ptx-fd]; [candleLightFD README][lxa-readme]).
- **Host software.**
  - **python-can, gs_usb interface:** works on Windows, Linux and macOS through pyusb/libusb, at fixed bit rates that include 125k and 500k ([python-can gs_usb][pc-gsusb]).
  - **python-can, slcan interface:** has a `listen_only` option that sends the slcan `L` command. Its FD support only knows the CANable 2.0's 2M and 5M data rates ([python-can slcan][pc-slcan]).
  - **Caution: the CANable 2.0 slcan firmware's README lists `M1` for silent mode and no `L` command** ([canable2-fw README, mirror][c2fw]). So python-can's `listen_only=True` may not make a CANable 2.0 silent; test it on the bench.
  - **ISO-TP and UDS:** the kernel has had ISO-TP sockets since Linux 5.10 ([can-isotp sockets][isotp-sock]). udsoncan runs over those sockets on Linux, or over the pure-Python ISO-TP layer with any python-can bus, which works on macOS too ([udsoncan connections][uds-conn]).
  - **SavvyCAN:** V220 added CAN FD for LAWICEL (slcan) devices and listen-only for Qt SerialBus plugins ([SavvyCAN releases][savvy]). Qt's SocketCAN plugin is Linux-only, so on macOS SavvyCAN would use the slcan firmware.
- **Classic controllers and FD frames.** Espressif states the ESP32 TWAI can't handle FD frames and treats them as errors. It also documents a listen-only mode that neither transmits nor acknowledges ([ESP-IDF TWAI][esp-twai]). Inference: a classic-only adapter (STM32F0 candleLight) in listen-only mode on a bus carrying FD frames will show bus errors rather than frames. That is a hint, not proof; an FD-capable adapter is needed to see the frames.
- **Commercial adapters.**
  - PEAK PCAN-USB: 5 kbit/s–1 Mbit/s classic CAN, D-Sub 9, Windows drivers and PEAK's own Linux driver; macOS only through third-party MacCAN ([PEAK PCAN-USB][peak]). Grid Connect sells it at US$256, or US$314 isolated ([Grid Connect][gridconnect]). An Amazon.sa listing exists (shopping table).
  - Kvaser Leaf Light HS v2 OBD-II: end-of-life, **no silent mode**, Linux and SocketCAN supported. Its replacement, the Leaf v3 OBD-II, costs US$370 ([Kvaser Leaf Light HS v2 OBD-II][kvaser-obd]). The bare-board Leaf v3 CB costs US$358 ([Kvaser Leaf Light HS v2 CB][kvaser-cb]).
- **Macchina M2.** US$99, with 2 CAN, 1 single-wire CAN, 2 LIN/K-line and 1 J1850 interface. It is out of stock and the Tindie seller is "taking a break" ([Tindie M2][m2-tindie]). The maker's own catalogue and docs pages couldn't be fetched (approval was needed). Not buyable in time.
- **Waveshare.**
  - The 2-CH CAN HAT (2× MCP2515 + SN65HVD230, isolated, jumper termination) costs US$21.99 ([Waveshare 2-CH CAN HAT][ws-2ch]). The 2-CH CAN FD HAT (MCP2518FD) runs FD under Linux with `ip link … fd on` ([Waveshare 2-CH CAN FD HAT wiki][ws-2chfd]). Both need a Raspberry Pi.
  - The USB-CAN-B (dual-channel USB) documents only example code, not a SocketCAN driver ([Waveshare USB-CAN-B wiki][ws-usbcanb]). Avoid it for this work.
- **Innomaker's two-channel USB2CAN** is sold as a SocketCAN device needing no driver ([RS, Innomaker MS125][rs-inno]). Its Saudi availability wasn't found, and FD isn't stated.

## Reaching Ford MS-CAN on pins 3/11

**Recommended: two SocketCAN adapters on an open-wire OBD plug.** Wire a male OBD-II pigtail into lever connectors as follows:

| OBD pin | Signal (Ford convention, [Ford note][note-ford]) | Goes to |
|---|---|---|
| 6 | HS-CAN high | Adapter A, CAN-H |
| 14 | HS-CAN low | Adapter A, CAN-L |
| 3 | MS-CAN high | Adapter B, CAN-H |
| 11 | MS-CAN low | Adapter B, CAN-L |
| 5 | Signal ground | Adapter A GND and adapter B GND |
| 16 | Battery +12 V | **Insulate and leave unconnected.** Never touch the adapters' 5 V terminal with it |
| 4, 7, others | Chassis ground, K-line, OEM | Insulate. Pin 7 is used later by the K-line tool |

Notes on the wiring:

- **Ring out the pigtail first.** Open-wire pigtails don't share a colour code, so check with the multimeter which wire goes to which pin.
- **Termination stays off at the car.** The car's bus is already terminated: Ford expects 54–66 Ω across a pair at the DLC ([Ford GSB][ford-gsb]). canable.io says to switch the adapter's terminator off on a bus that is already terminated ([canable getting started][canable-gs]).
- **On the Hyundais, leave adapter B unconnected** until a measurement shows a CAN pair on 3/11 or other manufacturer pins.

Under Linux this gives `can0` (HS, 500k) and `can1` (MS, 125k), both logged with `candump` at the same time.

**ELM327- and STN-class adapters.**

- **ELM327.** It has one CAN channel. Its protocol B (USER1) defaults to 11-bit CAN at 125 kbit/s, adjustable with `AT PB` ([ELM327 datasheet][elm]).
  - "HS/MS switch" ELM327 cables reroute pins 3/11 to that single channel by a hand switch. One is listed on Amazon.sa.
  - Clone quality varies, and clones may report any version number. Version 1.3 can't be used with the Linux can327 SocketCAN driver, and listen-only (`AT CSM`) needs 1.4b or later ([can327][can327]).
  - Not recommended for MS-CAN: one wrong switch position while transmitting puts 500k frames onto a 125k bus.
- **STN (OBDLink).**
  - The STN2120 has separate high-speed and medium-speed CAN channels, plus ISO 9141 / ISO 14230 K-line. The STN2100 has no MS-CAN ([STN21xx datasheet][stn]). Whether the two CAN channels can run at once isn't stated.
  - OBDLink's protocol commands select MS-CAN as protocols 51–54 at 125 kbit/s, and K-line as protocols 21–25 (ISO 9141 and ISO 14230 with 5-baud or fast init) ([OBDLink MX protocol commands][mx-cmds]).
  - The **OBDLink EX** (US$69.95, USB) lists HS-CAN, Ford MS-CAN, ISO 14230-4, ISO 9141-2 and J1850. It switches between networks electronically rather than with a toggle switch, which OBDLink says avoids transmitting on the wrong network ([OBDLink EX][obdlink-ex]). Its support page offers an FTDI virtual COM port driver, and warns that the latest batch misbehaves with some computers ([OBDLink EX support][obdlink-ex-sup]).
  - **Inference:** FTDI chips appear under Linux as `/dev/ttyUSB*` serial ports ([kernel usb-serial][usb-serial]). So the EX can be driven from Linux with AT/ST commands over a serial port, but not as a SocketCAN interface.
  - The **OBDLink MX+** (US$139.95, Bluetooth) also supports MS-CAN ([OBDLink MX+][obdlink-mxp]). The **OBDLink SX** (US$49.95) is discontinued and lacks MS-CAN ([OBDLink SX][obdlink-sx]).
- **FORScan** reaches Ford MS-CAN only through J2534-2 devices, OBDLink EX/MX/MX+, ELS27, CANtieCAR or a modified ELM327. It recommends the OBDLink EX USB and vLinker FS USB on Windows. It runs on Windows (x86/x64), iOS and Android ([FORScan][forscan]).
- **vLinker FS USB** costs US$39.99 and auto-switches HS-CAN and MS-CAN. Its product page names no K-line support and lists Windows only ([Vgate vLinker FS USB][vlinker]). It is cheaper than the EX but doesn't cover the K-line question.

## K-line for the 2015 Elantra (only if pin 7 is fitted)

- **First, look before buying.** Whether pin 7 carries a terminal can be seen in the connector, and its voltage measured (check plan below). The car is only available from January, so this purchase can wait.
- **STN/ELM route (OBDLink EX).**
  - The ELM327 command set does slow (5-baud) and fast initialisation itself (`AT SI`, `AT FI`; protocols 3, 4 and 5). It sets the slow-init address with `AT IIA` and the ISO 14230 header bytes with `AT SH`, so the tester can address a non-OBD unit. Key-word checking can be relaxed with `AT KW0`, and the K-line baud rate set with `AT IB` ([ELM327 datasheet][elm]).
  - The STN chips accept the same command set ([STN21xx datasheet][stn]).
  - Inference: this is the lowest-effort way to try the KWP2000 0x1A / 0x21 / 0x18 reads on body-unit addresses over K-line from Linux.
- **KKL (FTDI) cable route.** A "VAG-COM KKL 409.1" cable is a bare USB-serial K-line transceiver. The host software has to produce the wake-up pattern.
  - gkbus is a Python library for KWP2000 over K-line on any native serial port. It says genuine FTDI adapters work best. It also does KWP2000 over CAN on Linux through SocketCAN and the kernel's ISO-TP module ([gkbus][gkbus]).
  - Several KKL cables are listed on Amazon.sa and noon. Their chips (genuine FTDI or not) can't be checked from the listings.
- **Macchina M2** would cover K-line too, but it isn't buyable in time.

## Breakout, splitter and wiring

- **Male open-wire pigtail (recommended, cheapest).** It plugs into the car and breaks out the pins you need. Openlight sold one for US$10 (sold out, [Openlight shop][ol-all]). Amazon.sa lists a 1 m "16-Pin Male Open End" cable (shopping table).
- **Breakout boxes with banana jacks and per-pin LEDs** (GODIAG GT100 and generic "protocol detector" boxes) are listed on Amazon.sa and noon. The GT100 costs AU$165 from an Australian seller and has per-pin status LEDs ([AZ Scanners GT100][gt100]).
  - Inference: an LED on a CAN line is an extra load. Prefer a plain pigtail for logging, or check that the LEDs on 3/6/11/14 can be disabled.
- **16-pin Y-splitter (fuller kit).** It lets a commercial tool and adapter A share the port, so the requests the tool sends can be logged in listen-only mode. That shows which DTC service each module accepts (an open question in both car notes).
  - Cheap splitters and extensions don't always carry all 16 pins. Ring out 3, 6, 7, 11 and 14 before use.
- **Macchina's OBD2 breakout board** (male input, two female outputs, routing blocks, switchable termination, 12 V input; US$28) would be ideal, but it is out of stock ([Tindie][m2-breakout]).

## Multimeter check plan

Do these steps in order, on a parked car.

1. **Look.** Note which of the 16 cavities hold terminals (1, 3, 6, 7, 8, 9, 11–15 are the interesting ones). Take photos without any VIN label in frame.
2. **Key off: power and ground.** Pin 16 to pin 4/5 should read battery voltage (J1962 pin roles as in the [Hyundai note][note-hy], from the ELM327 datasheet's example circuit).
3. **Key on, engine off: bus voltages to pin 5.**
   - A CAN pair sits near 2.5 V common-mode, and a dominant bit has a differential above 1.2 V ([TI SLYT529][ti-debug]). So with traffic, a DC meter should show CAN-H a little above 2.5 V and CAN-L a little below (inference).
   - Measure 6, 14, 3 and 11, and any other fitted manufacturer pin. Pin 7, if fitted, should read something other than 0 V (inference: K-line idles high).
   - This step is safe with the battery connected and confirms where the CAN pairs are.
4. **Optional: resistance, the way Ford does it.**
   - Ford's network bulletin expects 54–66 Ω across a pair at the DLC, and says **the battery must be disconnected** for the measurement ([Ford GSB "No Network Communications"][ford-gsb]). TI gives about 45–65 Ω for a correctly terminated bus ([TI SLYT529][ti-debug]).
   - Measure 6↔14 and 3↔11.
   - Disconnecting the battery on a borrowed car may reset clocks, radios or adaptations. If the owner prefers not to, rely on step 3; a key-off resistance reading with the battery connected is only indicative.
5. **On the bench**, the same meter checks the adapters: two 120 Ω terminators in parallel read about 60 Ω.

## Bench set-up off the car

1. **Software dry run with no hardware.** The kernel's virtual CAN driver (`ip link add type vcan`) gives a CAN interface for testing scripts ([kernel SocketCAN docs][kcan]). udsoncan and can-isotp run on it unchanged.
2. **Two-adapter loop.**
   - Join adapter A and B (H to H, L to L, GND to GND) and switch both terminators on; the meter should read about 60 Ω.
   - Bring both up at 500k, send with `cangen` on one and receive with `candump` on the other ([Pengutronix, first steps][ptx-first]). Repeat at 125k.
3. **Prove listen-only before the car.**
   - Put B in listen-only (`ip link set can1 type can bitrate 500000 listen-only on`, options per the [kernel SocketCAN docs][kcan]; or `M1` on slcan firmware) and send from A.
   - With B silent there is nobody to acknowledge, so A should report errors and B should still receive. A listen-only node sends no acknowledgements ([ESP-IDF TWAI][esp-twai]; [can327][can327]).
   - If B acknowledges, its listen-only mode doesn't work: **don't use it on a car until fixed.**
   - If setting `listen-only on` is refused, the firmware doesn't advertise the mode ([gs_usb.c copy][gsusb-src]).
4. **FD check.** With FD firmware on the G431 adapters (`fd on dbitrate 2000000`, as in [Pengutronix's candleLight FD example][ptx-fd]), send FD frames from A to B. Do this before relying on FD listening on the Elantra.
5. **12 V bench socket (fuller kit).**
   - Wire a female OBD pigtail with pin 16 to +12 V through an inline 1 A fuse, and pins 4/5 to 0 V. Add adapter wiring on 6/14 with 120 Ω at each end.
   - This powers the OBDLink EX, and later the Motorphile board, off the car.
   - The 12 V source can be a fixed 12 V ≥ 1 A adapter or a current-limited bench supply. The fuse rating is a practice, not from a source.
6. **Termination off** on both adapters before going to the car.

## Safety on a parked car

- **Parked and stationary only.** Engine off, key on (or idling only where the car notes ask for it), handbrake on. Never on a moving car (CLAUDE.md rule 3).
- **Listen-only first, on every pair, every time.**
  - Bring each interface up listen-only with error reporting (`listen-only on berr-reporting on`, [kernel SocketCAN docs][kcan]). Watch with the filter Pengutronix uses, `candump any,0:0,#FFFFFFFF` ([Pengutronix, first steps][ptx-first]); the `#FFFFFFFF` part is can-utils' error-frame mask, so error frames show too.
  - Clean frames with no errors mean the bit rate is right. If there are only errors, try the next likely rate, still listen-only.
- **Never transmit at an unconfirmed bit rate.** Elm Electronics warns that monitoring with silent mode off at the wrong baud rate disturbs the bus ([ELM327 datasheet][elm]). On ELM/STN adapters, set the protocol explicitly rather than letting auto-search try rates on pins 3/11.
- **Termination off** on the adapters ([canable getting started][canable-gs]).
- **Bus-off.** A CAN controller can go bus-off. Set `restart-ms` only after the bit rate is confirmed ([kernel SocketCAN docs][kcan]). Inference: an auto-restarting node at the wrong rate would keep disturbing the bus.
- **Reads only: build the scanner as an allowlist.**
  - OBD-II modes 01, 03, 07 and 09. Mode 09 returns the VIN: never store or commit it.
  - UDS: 0x22 ReadDataByIdentifier, 0x19 ReadDTCInformation (sub-functions 0x01 and 0x02), 0x3E TesterPresent, and 0x10 0x01 (default session) only.
  - KWP2000: 0x1A, 0x21, 0x18 and 0x3E, plus the K-line StartCommunication.
  - Anything not on the list is never sent. That covers OBD 0x04 and every write, clear, reset, security, routine, communication-control and programming service in CLAUDE.md rule 3, with their KWP2000 equivalents.
- **Address sweeps** use one harmless read per ID, with a pause between requests. Stop at the first sign of trouble on the dash (warning lights, chimes).
- **Battery.** Key-on sessions drain the battery. Keep them short, or connect a charger (practice, not from a source).
- **Laptop on battery power** while connected through a non-isolated adapter, and not on an inverter charger, to avoid ground loops (practice). The isolated CANable Pro type removes most of that risk.
- **Data.** Raw logs go only to the git-ignored `captures/private/` (CLAUDE.md rule 2).

## Shopping list

Prices: "maker/reseller" is the reference price read from the source; SAR = USD × 3.75 ([SAMA peg][sama]). **Saudi prices weren't read** (Amazon.sa and noon refuse automated reading), so "Confirmed?" means only whether the Saudi listing was seen in a search index. Each listing has to be opened by hand to check the price, stock, seller and a delivery date on or before 18 December. "Estimate" marks my own rough figures with no source.

### Minimal kit

| Item | Why | Price | Where in Saudi Arabia | Confirmed? |
|---|---|---|---|---|
| USB-CAN adapter A: STM32G431 CANable, ideally isolated "Makerbase CANable Pro V2.0" | HS-CAN 6/14 at 500k; FD check on the 2025 Elantra | US$28.48 (SAR 107) at [onetwo3d][onetwo3d] | Amazon.sa listing "USB to Can Module … for Cangaroo" ([B0CQNNRSVP][amz-cangaroo]) may be this type: check for "STM32G431" / "CANable 2.0" / "CAN FD" in the photos or text. Otherwise Makerbase's AliExpress store, if its delivery estimate is before 18 Dec | Listing seen; type, price and stock **not confirmed** |
| USB-CAN adapter B: same model as A (or a classic candleLight clone) | MS-CAN 3/11 at 125k, logged together with A | as A; classic clones: [Amazon.sa non-isolated TJA1051T/3][amz-canable] or [isolated ADM3053 "CANABLE PRO"][amz-canable-pro] | Amazon.sa | Listings seen; **not confirmed** |
| Male OBD-II plug with open wires | Tap 3, 5, 6, 11, 14 (and 7 later) | US$10 (SAR 37.50) at [Openlight][ol-all] (sold out) | [Amazon.sa "16-Pin Male Open End" 1 m][amz-pigtail-m] | Listing seen; **not confirmed** |
| Lever connectors or terminal strip, hook-up wire, 2× 120 Ω resistors, labels | Wiring; bench loop | Estimate US$5–10 | Any electronics shop; Amazon.sa | Estimate |
| Digital multimeter (skip if owned) | Pin and termination checks | Estimate US$15–25 | Amazon.sa, noon, hardware shops | Estimate |
| **Total** | | **About US$75–100 (SAR 280–375) at reference prices** | | Saudi total unknown |

### Fuller kit (adds to the minimal kit)

| Item | Why | Price | Where in Saudi Arabia | Confirmed? |
|---|---|---|---|---|
| OBDLink EX (USB) | K-line (ISO 9141-2 / 14230-4) for the 2015 Elantra; second MS-CAN route; FORScan reference scans on the Fords (Windows) | US$69.95 (SAR 262) at [OBDLink][obdlink-ex] | [Amazon.sa listing][amz-obdlink-ex] | Listing seen; **not confirmed** |
| 16-pin Y-splitter, all pins wired | Log a commercial tool's requests in listen-only | not read | [Amazon.sa "Male to 2 Female"][amz-splitter] | Listing seen; check that pins 3, 6, 7, 11, 14 are wired |
| Female OBD-II socket pigtail + 12 V ≥ 1 A adapter + inline fuse holder with 1 A fuse | Bench "car socket" to power the EX and later the Motorphile board | Estimate US$15–20 | [Amazon.sa J1962F pigtail][amz-pigtail-f]; adapter and fuse locally | Pigtail listing seen; rest estimate |
| Optional: KKL 409.1 FTDI cable | Fallback K-line from Linux (gkbus) if the EX route fails | not read | Amazon.sa ([example][amz-kkl]); noon ([OUTAD KKL][noon-kkl]) | Listings seen; chip unknown |
| Optional, only if a Raspberry Pi is owned: Waveshare 2-CH CAN HAT | Two isolated channels in one board | US$21.99 (SAR 82) at [Waveshare][ws-2ch] | [Amazon.sa listing][amz-ws2ch] | Listing seen; **not confirmed** |
| **Total with EX, splitter and bench socket** | | **About US$170–200 (SAR 640–750)** | | Saudi total unknown |

**Leaves room in the budget.** The minimal kit uses about a third of the shared US$300. The fuller kit leaves about US$100 for the eventual device.

## Availability and the 20 December deadline

- **Order by about 12 December.** Prefer Amazon.sa offers fulfilled in Saudi Arabia that show a delivery date. Treat AliExpress and overseas shops (Linux Automation in Germany, UK resellers) as backup only, unless they show a delivery estimate on or before 18 December.
- **Maker shops are not an option this month.** Openlight Labs is sold out ([Openlight shop][ol-all]). Macchina's Tindie store is on a break, and Tindie shows no shipping rate for the destination ([Tindie M2][m2-tindie]; [Tindie breakout][m2-breakout]).
- **Pages that couldn't be read:**
  - Amazon.sa and noon search and product pages, and desertcart.com.sa product pages (robots rules or client errors).
  - macchina.cc and docs.macchina.cc (approval needed, not given).
  - git.kernel.org, elixir.bootlin.com and sources.debian.org (blocked or bot checks). The gs_usb source was read from an OpenBMC mirror instead.
  - ftdichip.com and scantool.net's STN family manual.

## Open questions

1. **Saudi prices, stock and delivery dates** for every row of the shopping table. Each needs checking by hand.
2. **Which chip the Amazon.sa "CANable" listings carry.** STM32G431 is FD-capable; STM32F042/F072 is classic only.
3. **Listen-only on the actual firmware.** Does the shipped candleLight or slcan firmware advertise gs_usb listen-only? Does python-can's `L` work, or only `M1`? Settle with the bench test above.
4. **FD firmware on the G431 boards under Linux gs_usb** (Elmue CANable 2.5 or CANnectivity). Untested. The fallback is slcan FD through python-can or SavvyCAN.
5. **OBDLink EX under Linux.** The FTDI serial port is an inference. Does selecting MS-CAN (STP 51–54) and K-line init work as documented? Does the batch issue on the support page affect it?
6. **Hyundai pins.** Are pins 3/11 or other manufacturer pins fitted on either Elantra, and is pin 7 fitted on the 2015 car? This decides whether adapter B and the K-line tool are needed there.
7. **What the owner already has**: a multimeter, a Raspberry Pi, a Windows laptop for FORScan, a 12 V supply.
8. **Battery disconnection.** Is the owner willing to disconnect the battery for Ford's resistance check on the Fusion?

## Confidence

**Medium overall.**

- **High** for what each adapter class can do. That comes from maker pages, datasheets and the kernel and python-can docs: the STN2120's separate MS-CAN channel, OBDLink EX's protocols, gs_usb FD since 5.18, the ESP32 treating FD frames as errors, ELM327's silent-monitoring warning, and Ford's 54–66 Ω figure.
- **Medium-low** for the FD route on the cheap G431 clones (beta or third-party firmware) and for listen-only on clone firmware. Both must be proven on the bench.
- **Low** for Saudi prices, stock and delivery dates, which couldn't be read.

## Sources

All checked 2026-12-06. Where the fetch tool served a stored copy, its capture date is in brackets.

Project notes:

- Motorphile, "How the Fords expose their control units" (#6), branch `research/ford-diagnostics`, `docs/research/ford-diagnostics.md` (read with `gh api`).
- Motorphile, "How the Hyundai Elantras expose their control units" (#5), branch `research/hyundai-elantra-diagnostics`, `docs/research/hyundai-elantra-diagnostics.md` (read with `gh api`).

Adapters, firmware and drivers:

- canable.io, product overview (CANable 2.0, CANable, CANable Pro). <https://canable.io/> [2026-12-06]
- canable.io, Getting Started. <https://canable.io/getting-started.html>
- canable.io, CANable 2.0 updater. <https://canable.io/updater/canable2.html>
- Openlight Labs shop, all products. <https://openlightlabs.com/collections/all>
- Openlight Labs, CANable 2.0 product page. <https://openlightlabs.com/collections/frontpage/products/canable-2-0>
- Makerbase, CANable V2.0 Use Manual V1.00 (2023-03-25), via Kamami. <https://download.kamami.pl/p1192913-Makerbase%20CANable%20V2.0%20Use%20Manual.pdf> [2026-12-06]
- Zephyr Project, MKS CANable V2.0 board. <https://docs.zephyrproject.org/latest/boards/makerbase/mks_canable_v20/doc/index.html>
- onetwo3d (UK reseller), MKS Makerbase CANable Pro V2.0. <https://onetwo3d.co.uk/product/mks-makerbase-canable-v1-0-usb-to-can-adapter>
- candle-usb/candleLight_fw README. <https://github.com/candle-usb/candleLight_fw> [2026-11-01]
- CANable 2.0 slcan firmware README (gitee mirror; upstream not confirmed). <https://gitee.com/xujun0621/canable2-fw>
- Elmue, CANable 2.5 firmware (Slcan and Candlelight). <https://github.com/Elmue/CANable-2.5-firmware-Slcan-and-Candlelight> [2026-09-21]
- CANnectivity, gs_usb firmware on Zephyr. <https://github.com/CANnectivity/cannectivity> [2026-11-26]
- Pengutronix, "candleLight FD – Open Hardware USB-to-CAN-FD interface", 2023-08-17. <https://pengutronix.de/en/blog/2023-08-17-candlelight-fd-open-hardware-usb-to-can-fd-interface.html>
- Pengutronix, "First Steps using the candleLight", 2022-02-17. <https://pengutronix.de/en/blog/2022-02-17-first-steps-using-the-candlelight.html>
- linux-automation/candleLightFD README. <https://github.com/linux-automation/candleLightFD/blob/main/README.md> [2026-10-07]
- Linux Automation GmbH shop, candleLight FD. <https://wwwlag2.kriton.pengutronix.de/catalogue/candlelightfd_3/>
- Linux `drivers/net/can/usb/gs_usb.c` (OpenBMC mirror, revision 8dd3cdea). <https://grok.openbmc.org/raw/openbmc/linux/drivers/net/can/usb/gs_usb.c?r=8dd3cdea>
- Linux kernel documentation, SocketCAN. <https://docs.kernel.org/networking/can.html>
- Linux kernel documentation, can327 (ELM327 driver for SocketCAN). <https://docs.kernel.org/networking/device_drivers/can/can327.html>
- Linux kernel documentation, USB serial. <https://docs.kernel.org/usb/usb-serial.html>
- python-can 4.6.1, gs_usb interface. <https://python-can.readthedocs.io/en/stable/interfaces/gs_usb.html> [2026-12-06]
- python-can 4.6.1, slcan interface. <https://python-can.readthedocs.io/en/stable/interfaces/slcan.html>
- can-isotp 2.0.7, IsoTp sockets. <https://can-isotp.readthedocs.io/en/latest/isotp/socket.html>
- udsoncan, Connections. <https://udsoncan.readthedocs.io/en/latest/udsoncan/connection.html> [2026-12-06]
- SavvyCAN releases (V220). <https://github.com/collin80/SavvyCAN/releases> [2026-10-16]
- Espressif, ESP-IDF v6.1.1, TWAI (ESP32). <https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/twai.html> [2026-12-05]
- PEAK-System, PCAN-USB. <https://www.peak-system.com/products/hardware/external-pc-interfaces/pcan-usb/?&L=1>
- Grid Connect, CAN USB Adapter (PCAN-USB). <https://gridconnect.com/products/can-usb-adapter-pcan-usb>
- Kvaser, Leaf Light HS v2 OBD-II. <https://kvaser.com/product/kvaser-leaf-light-hs-v2-obdii/>
- Kvaser, Leaf Light HS v2 CB. <https://www.kvaser.com/products/kvaser-leaf-light-hs-v2-cb/>
- Macchina on Tindie, M2 Under-the-Dash. <https://www.tindie.com/products/macchina/m2-under-the-dash-4>
- Macchina on Tindie, OBD2 breakout board. <https://www.tindie.com/products/macchina/obd2-breakout-board/>
- Waveshare, 2-CH CAN HAT. <https://www.waveshare.com/2-ch-can-hat.htm>
- Waveshare wiki, 2-CH CAN FD HAT. <https://www.waveshare.com/wiki/2-CH_CAN_FD_HAT>
- Waveshare wiki, USB-CAN-B. <https://www.waveshare.com/wiki/USB-CAN-B>
- RS Components, Innomaker "Two channels USB2CAN" (MS125). <https://cz.rs-online.com/web/p/moduly-hat-a-doplnky-raspberry-pi/2526693> [2026-10-18]

OBD adapters, K-line and Ford tools:

- Elm Electronics, ELM327 datasheet (v2.2 command set). <https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf>
- OBD Solutions, STN21xx datasheet, Rev. C, 2019-02-12. <https://www.scantool.net/scantool/downloads/206/stn2120-ds.pdf>
- OBDLink MX Protocol Commands (2011-12-29). <https://www.scantool.net/downloads/118/mx_protocol_commands.pdf> [2026-12-06]
- OBDLink EX product page. <https://www.obdlink.com/products/obdlink-ex/>
- OBDLink EX support page. <https://www.obdlink.com/support/ex/>
- OBDLink MX+ product page. <https://www.obdlink.com/products/obdlink-mxp/>
- OBDLink SX product page. <https://www.obdlink.com/products/obdlink-sx/> [2026-12-06]
- FORScan home. <https://forscan.org/home.html>
- Vgate, vLinker FS USB. <https://vgatemall.com/products-detail/i-19/>
- gkbus 0.6.16 documentation. <https://gkbus.readthedocs.io>
- AZ Scanners, GODIAG GT100 OBDII breakout box. <https://www.azscanners.com.au/godiag-gt100-obdii-breakout-box>

Electrical checks and currency:

- Ford, "No Network Communications" GSB V1, 2015-12-07 (NHTSA copy). <https://static.nhtsa.gov/odi/inv/2017/INRD-EA17004-10136.pdf> [2026-12-05]
- Texas Instruments, "Basics of debugging the controller area network (CAN) physical layer", Analog Applications Journal 3Q 2013. <https://www.ti.com/lit/pdf/slyt529>
- Saudi Central Bank (SAMA), "SAMA Affirms Commitment to Exchange Rate Policy" (2020). <https://www.sama.gov.sa/en-US/MediaCenter/News/Pages/news-557.aspx>

Saudi listings. These were seen only as search-index results, because the pages refuse automated reading. Price, stock and delivery are not confirmed.

- Amazon.sa, "1 Piece USB to Can Module CAN Bus Analyzer … for Cangaroo". <https://www.amazon.sa/-/en/Analyzer-Indicator-Cangaroo-Protocol-Analysis/dp/B0CQNNRSVP>
- Amazon.sa, "CANable … CANdleLight TJA1051T/3 NonIsolated". <https://www.amazon.sa/-/en/Converter-Debugger-Analyzer-CANdleLight-NonIsolated/dp/B0D6QPPDZ5>
- Amazon.sa, "CANable … CANdleLight ADM3053 Isolated Version CANABLE PRO". <https://www.amazon.sa/-/en/Converter-Debugger-Analyzer-CANdleLight-Isolated/dp/B0CR9P5YTS>
- Amazon.sa, "OBD2 … 16-Pin Male Open End Bare Wire … 1 m". <https://www.amazon.sa/-/en/XMSJSIY-Extension-Pigtail-Diagnostic-Vehicle/dp/B0CSSX6LYM>
- Amazon.sa, "iKKEGOL … J1962F Female to Open Cable". <https://www.amazon.sa/-/en/iKKEGOL-Universal-Pigtail-Harness-Underdash/dp/B0B214S8C8>
- Amazon.sa, "16 Pin OBD2 … Splitter … Male To 2 Female". <https://www.amazon.sa/-/en/Splitter-Connector-Portable-Response-Diagnostic/dp/B0CGF975XL>
- Amazon.sa, "OBDLink ScanTool EX USB". <https://www.amazon.sa/-/en/OBDLink-ScanTool-USB-Professional-MultiECUScan/dp/B098TK3CKL>
- Amazon.sa, "lydesor … KKL … FTDI FT232RL … OBD2 USB Cable". <https://www.amazon.sa/-/en/lydesor-KKL-Diagnostic-FIATECUSCAN-Compatible/dp/B0DMTJ9TGZ>
- Amazon.sa, "2-Channel Isolated CAN Bus Expansion HAT … MCP2515 + SN65HVD230". <https://www.amazon.sa/-/en/2-Channel-CAN-HAT-Compatible-SN65HVD230/dp/B08BFZMHJ4>
- noon Saudi, "OUTAD USB KKL Cable". <https://www.noon.com/saudi-en/usb-kkl-cable-for-audi-volkswagen-obd2-obdii-car-diagnostic-scanner/N13244097A/p/>
- Also seen on Amazon.sa, not recommended: GRIDCONNECT PCAN-USB (<https://www.amazon.sa/-/en/GRIDCONNECT-CAN-USB-Adapter-GC-CAN-USB/dp/B078VRJS5X>); Waveshare dual-channel USB-CAN (<https://www.amazon.sa/-/en/Waveshare-Dual-Channel-Analyzer-Industrial-Isolation/dp/B0BCHZ612B>); ELM327 USB with MS/HS switch (<https://www.amazon.sa/-/en/ELM327-Interface-Connector-Automotive-Diagnostic/dp/B0DT4QN5B1>); Vgate vLinker FS USB (<https://www.amazon.sa/-/en/Vgate-vLinker-FS-USB-Adapter/dp/B0952P4MLP>); GODIAG GT100 (<https://www.amazon.sa/-/en/GODIAG-Automotive-Connector-Multi-Function-Indicator/dp/B08J43529R>).

Leads (not sources):

- FORScan forum thread on the OBDLink EX (2019–2020): users report the EX as slower than ELS27 adapters and say it doesn't support Ford's UBP bus. <https://forum.forscan.org/viewtopic.php?p=40538>
- Pibiger "SavvyCAN-FD-C" USB-CAN FD analyzer, listed on Amazon.sa; its internals and Linux support aren't documented in any listing read. <https://amazon.sa/-/en/Pibiger-SavvyCAN-FD-Series-SavvyCAN-FD-C/dp/B0CGPSDG8V>

[note-ford]: https://github.com/0Yasser/Motorphile/blob/research/ford-diagnostics/docs/research/ford-diagnostics.md
[note-hy]: https://github.com/0Yasser/Motorphile/blob/research/hyundai-elantra-diagnostics/docs/research/hyundai-elantra-diagnostics.md
[canable]: https://canable.io/
[canable-gs]: https://canable.io/getting-started.html
[canable-upd]: https://canable.io/updater/canable2.html
[ol-all]: https://openlightlabs.com/collections/all
[ol-c2]: https://openlightlabs.com/collections/frontpage/products/canable-2-0
[mks-manual]: https://download.kamami.pl/p1192913-Makerbase%20CANable%20V2.0%20Use%20Manual.pdf
[zephyr-mks]: https://docs.zephyrproject.org/latest/boards/makerbase/mks_canable_v20/doc/index.html
[onetwo3d]: https://onetwo3d.co.uk/product/mks-makerbase-canable-v1-0-usb-to-can-adapter
[candle-fw]: https://github.com/candle-usb/candleLight_fw
[c2fw]: https://gitee.com/xujun0621/canable2-fw
[elmue]: https://github.com/Elmue/CANable-2.5-firmware-Slcan-and-Candlelight
[cannectivity]: https://github.com/CANnectivity/cannectivity
[ptx-fd]: https://pengutronix.de/en/blog/2023-08-17-candlelight-fd-open-hardware-usb-to-can-fd-interface.html
[ptx-first]: https://pengutronix.de/en/blog/2022-02-17-first-steps-using-the-candlelight.html
[lxa-readme]: https://github.com/linux-automation/candleLightFD/blob/main/README.md
[lxa-shop]: https://wwwlag2.kriton.pengutronix.de/catalogue/candlelightfd_3/
[gsusb-src]: https://grok.openbmc.org/raw/openbmc/linux/drivers/net/can/usb/gs_usb.c?r=8dd3cdea
[kcan]: https://docs.kernel.org/networking/can.html
[can327]: https://docs.kernel.org/networking/device_drivers/can/can327.html
[usb-serial]: https://docs.kernel.org/usb/usb-serial.html
[pc-gsusb]: https://python-can.readthedocs.io/en/stable/interfaces/gs_usb.html
[pc-slcan]: https://python-can.readthedocs.io/en/stable/interfaces/slcan.html
[isotp-sock]: https://can-isotp.readthedocs.io/en/latest/isotp/socket.html
[uds-conn]: https://udsoncan.readthedocs.io/en/latest/udsoncan/connection.html
[savvy]: https://github.com/collin80/SavvyCAN/releases
[esp-twai]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/twai.html
[peak]: https://www.peak-system.com/products/hardware/external-pc-interfaces/pcan-usb/?&L=1
[gridconnect]: https://gridconnect.com/products/can-usb-adapter-pcan-usb
[kvaser-obd]: https://kvaser.com/product/kvaser-leaf-light-hs-v2-obdii/
[kvaser-cb]: https://www.kvaser.com/products/kvaser-leaf-light-hs-v2-cb/
[m2-tindie]: https://www.tindie.com/products/macchina/m2-under-the-dash-4
[m2-breakout]: https://www.tindie.com/products/macchina/obd2-breakout-board/
[ws-2ch]: https://www.waveshare.com/2-ch-can-hat.htm
[ws-2chfd]: https://www.waveshare.com/wiki/2-CH_CAN_FD_HAT
[ws-usbcanb]: https://www.waveshare.com/wiki/USB-CAN-B
[rs-inno]: https://cz.rs-online.com/web/p/moduly-hat-a-doplnky-raspberry-pi/2526693
[elm]: https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf
[stn]: https://www.scantool.net/scantool/downloads/206/stn2120-ds.pdf
[mx-cmds]: https://www.scantool.net/downloads/118/mx_protocol_commands.pdf
[obdlink-ex]: https://www.obdlink.com/products/obdlink-ex/
[obdlink-ex-sup]: https://www.obdlink.com/support/ex/
[obdlink-mxp]: https://www.obdlink.com/products/obdlink-mxp/
[obdlink-sx]: https://www.obdlink.com/products/obdlink-sx/
[forscan]: https://forscan.org/home.html
[vlinker]: https://vgatemall.com/products-detail/i-19/
[gkbus]: https://gkbus.readthedocs.io
[gt100]: https://www.azscanners.com.au/godiag-gt100-obdii-breakout-box
[ford-gsb]: https://static.nhtsa.gov/odi/inv/2017/INRD-EA17004-10136.pdf
[ti-debug]: https://www.ti.com/lit/pdf/slyt529
[sama]: https://www.sama.gov.sa/en-US/MediaCenter/News/Pages/news-557.aspx
[amz-cangaroo]: https://www.amazon.sa/-/en/Analyzer-Indicator-Cangaroo-Protocol-Analysis/dp/B0CQNNRSVP
[amz-canable]: https://www.amazon.sa/-/en/Converter-Debugger-Analyzer-CANdleLight-NonIsolated/dp/B0D6QPPDZ5
[amz-canable-pro]: https://www.amazon.sa/-/en/Converter-Debugger-Analyzer-CANdleLight-Isolated/dp/B0CR9P5YTS
[amz-pigtail-m]: https://www.amazon.sa/-/en/XMSJSIY-Extension-Pigtail-Diagnostic-Vehicle/dp/B0CSSX6LYM
[amz-pigtail-f]: https://www.amazon.sa/-/en/iKKEGOL-Universal-Pigtail-Harness-Underdash/dp/B0B214S8C8
[amz-splitter]: https://www.amazon.sa/-/en/Splitter-Connector-Portable-Response-Diagnostic/dp/B0CGF975XL
[amz-obdlink-ex]: https://www.amazon.sa/-/en/OBDLink-ScanTool-USB-Professional-MultiECUScan/dp/B098TK3CKL
[amz-kkl]: https://www.amazon.sa/-/en/lydesor-KKL-Diagnostic-FIATECUSCAN-Compatible/dp/B0DMTJ9TGZ
[amz-ws2ch]: https://www.amazon.sa/-/en/2-Channel-CAN-HAT-Compatible-SN65HVD230/dp/B08BFZMHJ4
[noon-kkl]: https://www.noon.com/saudi-en/usb-kkl-cable-for-audi-volkswagen-obd2-obdii-car-diagnostic-scanner/N13244097A/p/
