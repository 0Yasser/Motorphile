# Which boards and CAN parts fit

Ticket: Which boards and CAN parts fit (#9)

**Question.** Which off-the-shelf boards and CAN parts can build Motorphile? The device is a read-only plug-in tool. It has to:

- reach classic CAN on pins 6/14 at 500 kbit/s and Ford MS-CAN on pins 3/11 at 125 kbit/s, either both at once or switched;
- optionally handle CAN FD, and K-line on pin 7;
- serve an English and Arabic (right-to-left) scan report to a phone over Wi-Fi with no app, and to a laptop over USB;
- run on the OBD port's 12 V;
- be buyable in Saudi Arabia (Amazon.sa, noon, AliExpress, local shops);
- cost well under about US$150, because it shares a US$300 budget with the bench gear.

Firmware is planned in Rust. This note covers the candidates, how mature their Rust support is (with dates), and 2–3 shortlisted combinations. Microcontrollers and single-board computers (Raspberry Pi with Linux) are compared on equal terms.

**Research only: nothing here is built yet.** All sources were checked on 2026-12-06. Where the fetch tool served a stored copy, the Sources list gives the copy's date if one was shown. No data from a real car is in this note. "Inference" marks conclusions drawn from the sources rather than stated in them. "Estimate" marks figures with no source.

## Short answer

- **Two classic CAN channels on one chip, with Wi-Fi:** the **ESP32-C6** has two TWAI (CAN 2.0) controllers ([ESP-IDF TWAI, C6][idf-twai-c6]; [ESP32-C6 datasheet][c6-ds]). The **ESP32-C5** has two controllers that also handle **CAN FD** ([ESP-IDF TWAI, C5][idf-twai-c5]; [ESP32-C5 datasheet][c5-ds]). The ESP32, ESP32-S3 and ESP32-C3 have one TWAI each and no FD ([ESP32][idf-twai-esp32], [S3][idf-twai-s3], [C3][idf-twai-c3]).
- **Rust support differs by chip:**
  - The TWAI driver for the ESP32-C6, with both controllers and a listen-only mode, is in the released **esp-hal 1.2.3** (2026-11-26). It sits behind the `unstable` feature and has existed since 0.17.0 (2024-04-18) ([crates.io esp-hal][cr-esphal]; [esp-hal CHANGELOG][esphal-cl]).
  - The ESP32-C5's **CAN FD driver** was merged on 2026-09-29 and is on esp-hal's `main` branch only. It is not in any release yet ([esp-hal git log][esphal-git]; [esp-hal `canfd` docs (main)][esphal-canfd]).
  - Wi-Fi comes from **esp-radio 1.0.0-beta.2** (2026-09-17), which is still a pre-release ([crates.io esp-radio][cr-espradio]).
- **Raspberry Pi with Linux is a real alternative.**
  - A **Pi Zero 2 W** (US$15) with a two-channel MCP2515 HAT gives two SocketCAN interfaces through mature kernel drivers. The Waveshare **2-CH CAN HAT+** also takes 7–36 V and powers the Pi ([Waveshare 2-CH CAN HAT+][ws-2chplus]).
  - Software is ordinary std Rust: [socketcan 4.0.0][cr-socketcan], [automotive 0.6.0][cr-automotive], and the kernel's ISO-TP.
  - Costs: boot time (no primary figure for the Zero 2 W), SD-card risk when the plug is pulled (mitigated by Raspberry Pi OS's overlay file system), about 350 mA typical draw, and a driver that loads every bus frame into the MCP2515's two receive buffers.
- **Ready-made boards:** the **Autosport Labs ESP32-CAN-X2** (US$54.95; ESP32-S3; TWAI plus MCP2515; automotive supply rated up to 40 V) is the closest off-the-shelf fit ([Autosport Labs][asl-x2]). The **WiCAN Pro** (US$89) covers MS-CAN and K-line through an OBD interpreter chip it doesn't name ([Crowd Supply][wican-pro-cs]). The Macchina A0, Freematics ONE+, LilyGO T-2CAN and CANBed boards miss one requirement or another (see below).
- **K-line** needs a transceiver on a UART. The ST **L9637** is active, costs US$2.06 and comes only in SO-8; the one ready-made module found (MikroE ISO 9141 Click) is out of stock ([ST L9637][st-l9637]; [ST eStore][st-l9637-price]; [MikroE][mikroe-9141]).
- **Arabic RTL needs nothing on the device beyond UTF-8 HTML marked `lang="ar" dir="rtl"`.** The phone's browser shapes and renders the text with its own fonts; iOS ships several Arabic system fonts ([W3C][w3c-dir]; [Apple system fonts][apple-fonts]). Flash matters only for the fault-description data: full long descriptions need about 8 MB of flash, titles fit in 4 MB (estimate below).
- **Power:** the OBD pin 16 supply can see a centrally suppressed load dump of 35 V, and 79–101 V unsuppressed ([TI SNOAAA1][ti-loaddump]). Use a regulator rated to at least 40 V, plus a fuse and a TVS.
- **Shortlist (not a decision), device cost at reference prices:**
  1. ESP32-C6 with two 3.3 V transceiver modules: about US$45–90. The ESP32-C5 is its CAN FD upgrade.
  2. Raspberry Pi Zero 2 W with the Waveshare 2-CH CAN HAT+: about US$70–100.
  3. ESP32-CAN-X2: about US$75–110 with OBD plug and shipping.

  Each needs about US$5 more for K-line if the 2015 Elantra needs it. Saudi prices could be read only from desertcart, which marks prices up 2–3× over the makers' prices.

## What the device needs (from the car notes)

| Need | Source | Consequence for the board |
|---|---|---|
| Classic CAN on pins 6/14, 500 kbit/s, 11-bit, ISO-TP, UDS and KWP2000-on-CAN, all four cars | [Hyundai note](hyundai-elantra-diagnostics.md), [Ford note](ford-diagnostics.md) | One CAN controller with a transceiver |
| Ford MS-CAN on pins 3/11, 125 kbit/s, about half the Ford modules | [Ford note](ford-diagnostics.md) §1, §5 | A second controller, or one controller switched between pin pairs |
| K-line on pin 7 for the 2015 Elantra's body units: **unconfirmed** | [Hyundai note](hyundai-elantra-diagnostics.md) | UART + K-line transceiver, optional until the car is checked |
| CAN FD at the 2025 Elantra's port: probably not, not ruled out | [Hyundai note](hyundai-elantra-diagnostics.md) | FD-capable controller and transceiver are optional insurance |
| Read-only scans; listen-only for first contact on an unknown bus | CLAUDE.md rule 3; [bench note](bench-gear.md) | Controller needs a listen-only (bus-monitoring) mode |
| Fault descriptions from OBDex, generic codes only | [Fault-description note](fault-description-sources.md) | Flash for the description data (estimate below) |
| Report to a phone (no app) and a laptop over USB, English + Arabic | Ticket #9 | Wi-Fi soft-AP + small web server; a USB device function |
| Device + bench gear under US$300; bench gear about US$75–100 minimal, US$170–200 fuller | [Bench note](bench-gear.md) | Device well under about US$150 |

## Platform comparison

Rust maturity is judged from crate releases, changelogs and source. **Nothing was compiled or run for this note.**

| Platform | CAN channels | CAN FD | K-line route | Wi-Fi | USB to laptop | Rust support (with dates) | Reference price | Saudi availability |
|---|---|---|---|---|---|---|---|---|
| **ESP32-C6** dev board + 2× 3.3 V transceiver | **2 TWAI, simultaneous** ([IDF][idf-twai-c6]) | No: FD frames read as errors ([IDF][idf-twai-c6]) | UART + L9637 | Wi-Fi 6, 2.4 GHz only ([datasheet][c6-ds]) | Fixed USB Serial/JTAG: serial only ([IDF][idf-usj]) | esp-hal 1.2.3 (2026-11-26) TWAI, `unstable`, TWAI0+TWAI1, listen-only; C6 TWAI since 0.17.0 (2024-04-18). esp-radio 1.0.0-beta.2 (2026-09-17). Upstream Rust (RISC-V) | US$4.99–8.49 (Waveshare C6 dev kit) ([Waveshare][ws-c6]) | desertcart.com.sa SAR 74 in stock ([desertcart][dc-c6]); several Amazon.sa listings seen in search (unread) |
| **ESP32-C5** dev board + 2× FD transceiver | **2 CAN FD controllers** (CTU CAN FD core) ([IDF][idf-twai-c5]; [datasheet][c5-ds]) | **Yes**, both; Espressif tested 4 Mbit/s data phase ([IDF issue][idf-17453]) | UART + L9637 | Wi-Fi 6, 2.4 + 5 GHz ([datasheet][c5-ds]) | Fixed USB Serial/JTAG: serial only ([datasheet][c5-ds]) | CAN FD driver on esp-hal `main` only (merged 2026-09-29, #6280), `unstable`, async, listen-only; **not in 1.2.3**. esp-hal has no TWAI driver entry for C5; the CAN FD driver covers both controllers ([esp-metadata][esphal-meta]). Wi-Fi 6 on C5 since esp-radio 1.0.0-beta.1 (2026-09-15) | US$8.99–9.99 (Waveshare C5-Pico) ([Waveshare][ws-c5pico]); Espressif DevKitC-1 about US$15 (secondary: [Hackster][hackster-c5]) | Not found on Amazon.sa or desertcart; AliExpress unreadable |
| **ESP32-S3** dev board | 1 TWAI; second via MCP2515/MCP2518FD on SPI | Only via MCP2518FD | UART + L9637 | 2.4 GHz ([ESP32-CAN-X2 page][asl-x2]) | **USB OTG** (device classes via embassy-usb) + USB Serial/JTAG ([esp-metadata][esphal-meta]) | esp-hal TWAI (`unstable`). Xtensa → Espressif's Rust fork via `espup` ([esp-rs book][esp-toolchain]) | not read | Many Amazon.sa listings for ESP32-S3-DevKitC-1-N16R8 (unread) ([example][amz-s3]) |
| ESP32 / ESP32-C3 | 1 TWAI | No | UART + L9637 | 2.4 GHz | ESP32: USB-UART bridge only; C3: fixed USB Serial/JTAG | as above (ESP32 Xtensa, C3 RISC-V) | cheap | Many Amazon.sa listings |
| **STM32G474** (Nucleo-G474RE) + separate Wi-Fi chip | **3 FDCAN** ([ST][st-g474]) | **Yes** | UART + L9637 | **None on chip**; needs e.g. an ESP32 as a second MCU | USB FS device (embassy-usb) | embassy-stm32 0.6.0 (2026-03-20): FDCAN with bus-monitoring mode and FD frames; many FDCAN fixes since, unreleased ([embassy CHANGELOG][emb-stm32-cl]). embassy-net-esp-hosted 0.3.0 controls Wi-Fi as station only (connect/scan), no soft-AP in its API ([source][emb-esphosted]) | US$19.90 ([ST eStore][st-nucleo-price]) + ESP32 board | Not checked |
| STM32G431 (WeAct core board) | 1 FDCAN, 128 KB flash ([ST][st-g431]; [Zephyr][zephyr-weact431]) | Yes | UART | None | USB FS device | as above | not read | Not checked |
| **RP2350 Pico 2 W** + 2× MCP2515 or MCP2518FD on SPI | 2 (SPI chips) | With MCP2518FD | UART + L9637 | 2.4 GHz; cyw43 supports AP mode ([cyw43 README][emb-cyw43]) | USB device: CDC-ACM, CDC-NCM, mass storage (embassy-usb) ([embassy-usb][emb-usb]) | embassy-rp 0.10.0, cyw43 0.7.0 (2026-03-20). CAN chip crates are blocking embedded-hal 1.0: mcp2515 0.3.0 (2024-10-20), mcp25xx 0.4.0 (2025-09-09), mcp2517 0.4.1 (2026-09-25, MCP2517FD/MCP2518FD with CAN FD) ([crates.io][cr-mcp]) | Pico 2 W US$7 ([Raspberry Pi][rpi-pico2w]); Waveshare Pico-CAN-B (MCP2515) US$11.99 each ([Waveshare][ws-picocanb]) | Not checked |
| **Raspberry Pi Zero 2 W** + Waveshare 2-CH CAN HAT+ | 2 (MCP2515 ×2) as `can0`/`can1` ([wiki][ws-2chplus-wiki]) | With an MCP2518FD HAT instead | PL011 UART after `disable-bt` + L9637 ([overlays][rpi-overlays]) | 2.4 GHz ([RPi][rpi-zero2w]); NetworkManager hotspot | **USB gadget**: Ethernet via `rpi-usb-gadget`; serial or mass storage via configfs ([RPi news][rpi-gadget]; [OTG whitepaper][rpi-otg]) | std Rust (aarch64 Linux is Tier 1, [rustc][rust-tiers]); socketcan 4.0.0 (2026-09-05); automotive 0.6.0 (2026-11-06); kernel mcp251x / mcp251xfd drivers | Pi US$15 ([RPi][rpi-zero2w]); HAT+ £22.90 incl. VAT, sold out ([Pi Hut][pihut-2chplus]) | Pi: desertcart SAR 175 ([desertcart][dc-pizero]); Amazon.sa listings ([example][amz-pizero]). Waveshare HATs: Amazon.sa listings ([2-CH CAN HAT][amz-ws2ch]) |
| Raspberry Pi 4 (1 GB) / 3A+ | via HAT, or USB-CAN adapters on Pi 4's host ports | via HAT / adapter | UART | Dual-band | Pi 4: USB-C peripheral mode only when not powering the board ([OTG whitepaper][rpi-otg]); 3A+ listed as gadget-capable ([RPi news][rpi-gadget]) | as Zero 2 W | Pi 4 1 GB US$35 ([RPi, Feb 2026][rpi-price-feb]); 3A+ not read | Amazon.sa listings for Pi models (unread) |

### Ready-made OBD and dual-CAN boards

| Board | CAN | FD | K-line | Power input | USB | Price, stock | Fit |
|---|---|---|---|---|---|---|---|
| **Autosport Labs ESP32-CAN-X2** (Rev D) | 2: ESP32-S3 TWAI + on-board MCP2515, two transceivers | No | Add L9637 to a spare UART | "Automotive grade", up to 40 V | USB-C (S3 native USB + JTAG) | US$54.95, in stock / backorder ([Autosport Labs][asl-x2]) | **Good**: both Ford buses, automotive PSU; needs an OBD pigtail |
| **MeatPi WiCAN Pro** | HS-CAN, MS-CAN, single-wire CAN through an OBD interpreter chip it doesn't name; ESP32-S3 host | not stated | Yes (ISO 9141-2, ISO 14230-4) | Powered from the OBD port only | USB-C (CH342F USB-serial) | US$89 + US$18 worldwide shipping, pre-order ([Crowd Supply][wican-pro-cs]; [update 3][wican-pro-sch]) | **Possible**: every bus covered, but CAN access goes through an unidentified chip's command set; firmware GPL-3.0 ([wican-fw][wican-fw]) |
| Macchina A0 | ESP32, so one TWAI (inference); channel count not stated by sellers | No | No | From the OBD port | not stated | US$90.50 ([SparkFun][sf-a0]) | **No**: no MS-CAN route |
| LilyGO T-2CAN (and T-2CAN-FD) | ESP32-S3 + MCP2515 (FD version: MCP2518FD) ([README][t2can]) | FD version | Add | Maker: DC 5–12 V ([LilyGO][lilygo-t2can]); a secondary article says 12–24 V | USB-C | US$24.36, sold out | **Doubtful**: a 5–12 V input rating is below a running car's charging voltage (inference) |
| Longan CANBed RP2040 / CANBed Dual | RP2040 + one CAN / Dual: GD32E103 CAN controller, 2 channels | Dual: yes | Add | RP2040: 9–28 V (secondary, [CNX][cnx-canbed]); Dual: 9–28 V | USB | RP2040 US$15.90 ([Longan][longan]); Dual **discontinued** ([Seeed][seeed-canbed-dual]) | **No / gone** |
| Freematics ONE+ | CAN at 500 and 250 kbit/s only listed | — | KWP2000 fast and 5-baud | — | — | not listed ([Freematics][freematics]) | **No**: no 125 kbit/s MS-CAN listed |

## ESP32 family in detail

- **TWAI count and FD.** Per ESP-IDF v6.1.1:
  - ESP32, ESP32-S3 and ESP32-C3: one TWAI each.
  - ESP32-C6: two TWAI, classic only. FD frames are treated as errors.
  - ESP32-C5: two controllers that also accept FD frames with up to 64 data bytes and bit-rate switching ([C6][idf-twai-c6], [C5][idf-twai-c5], [S3][idf-twai-s3], [C3][idf-twai-c3], [ESP32][idf-twai-esp32]).
  - The C5 datasheet (v1.5) lists two CAN FD controllers compatible with ISO 11898-1:2015 ([C5 datasheet][c5-ds]).
  - In an ESP-IDF issue, Espressif staff say FD exists only on the C5 because of its hardware. They report tests at a 4 Mbit/s data phase with a normal transceiver, and a user reports 5 Mbit/s on both interfaces ([esp-idf #17453][idf-17453]).
  - All of these chips offer a listen-only mode that neither transmits nor acknowledges ([C6][idf-twai-c6]).
- **Rust drivers (esp-hal).**
  - Latest release: **esp-hal 1.2.3 on 2026-11-26**, MIT/Apache-2.0. Drivers behind the `unstable` feature can change in minor releases ([docs.rs][docsrs-esphal]; [README][esphal-readme]).
  - **TWAI** (`esp_hal::twai`) is `unstable` ([docs.rs twai][docsrs-twai]).
    - It has existed for the C6 since 0.17.0, with async from the same release ([CHANGELOG][esphal-cl]).
    - In 1.2.3 it has a `ListenOnly` mode and a `TWAI1` instance, so both C6 controllers are usable (checked in the 1.2.3 crate source).
    - On ESP32, S2, S3 and C3, a source comment calls it an erratum: in listen-only mode the controller could still send a dominant error frame. The driver works around it by presetting the receive error counter to 128, which keeps the node error-passive. The C6 is not in that list. For a read-only tool this matters: prefer a chip without the erratum, or verify the workaround on the bench (inference).
    - It implements the `embedded-can` traits.
    - Later `main` commits, not yet released, count bus errors and lost frames (2026-10-02) and allow changing the bit rate and mode of a stopped driver (2026-10-15) ([esp-hal git log][esphal-git]).
  - **CAN FD** (`esp_hal::canfd`, ESP32-C5) was merged on **2026-09-29**. It was extended to the ESP32-H4 and S31 on 2026-11-19. It is **on `main` only**: the 1.2.3 crate has no `canfd` module (checked).
    - It drives the CTU CAN FD core with classic and FD frames.
    - It has a listen-only mode, mask and range filters, and a cancel-safe async receive, and implements the `embedded-can` traits for classic frames ([esp-hal `canfd` docs (main)][esphal-canfd]; source at [esp-hal `main` @4eafe04][esphal-git]).
  - **Metadata at `main` @4eafe04 (2026-12-03):**
    - The C6 has a `twai` driver with two instances.
    - The C5 has a `canfd` driver with two instances and no `twai` driver.
    - All of these drivers are marked "partial" ([esp-metadata][esphal-meta]).
- **Wi-Fi.**
  - **esp-radio** is at **1.0.0-beta.2 (2026-09-17)**. It requires esp-hal's `unstable` feature and lists Wi-Fi on ESP32, C2, C3, C5, C6, C61, S2 and S3 ([esp-radio README][espradio-readme]; [crates.io][cr-espradio]).
  - Basic C5 Wi-Fi arrived in 0.18.0 (2026-04-16) and C5 Wi-Fi 6 in 1.0.0-beta.1 ([esp-radio CHANGELOG][espradio-cl]).
  - esp-hal's `embassy_access_point` example starts an open AP with DHCP and serves HTTP. Its comments warn that Android may ask whether to keep a network with no internet ([example][esphal-ap-ex]).
- **USB.**
  - The C3, C5 and C6 have only the **USB Serial/JTAG** controller. It is fixed-function hardware: a serial port plus JTAG, and it can't act as a network or mass-storage device ([ESP-IDF][idf-usj]).
  - The ESP32-S3 also has a **USB OTG** controller ([esp-metadata][esphal-meta]). esp-hal ships embassy-usb serial examples for it.
  - Inference: embassy-usb's CDC-NCM network and mass-storage classes should run on the S3 too, but no example was found.
- **Toolchain.** RISC-V chips (C3, C5, C6) build with stable upstream Rust. Xtensa chips (ESP32, S2, S3) need Espressif's compiler fork, installed with `espup` ([esp-rs book][esp-toolchain]).
- **Getting two channels from a one-TWAI chip.**
  - (a) Add an MCP2515 or MCP2518FD on SPI. That is what the ESP32-CAN-X2 does.
  - (b) Switch: wire two transceivers, one per pin pair, and re-route the TWAI pins between them through the GPIO matrix, keeping the unused transceiver in standby. This is an inference, not tested.
- **Power and temperature.** The ESP32-C6 datasheet (v1.6) asks for at least 0.5 A of supply current and gives a Wi-Fi TX peak of 354 mA at 3.3 V. The chip is rated −40 to 105 °C ambient ([C6 datasheet][c6-ds]).

## STM32G4 in detail

- **CAN.** The STM32G431CB has one FDCAN, 128 KB flash and USB FS ([ST G431CB][st-g431]). The STM32G474RE has three FDCAN controllers, 512 KB flash and USB FS ([ST G474RE][st-g474]).
- **Rust (embassy-stm32).**
  - Last release 0.6.0 (crates.io 2026-03-20).
  - The FDCAN driver supports FD frames, internal and external loopback, restricted operation and **bus-monitoring mode**, which is listen-only ([fdcan.rs @6cf84e8][emb-fdcan]).
  - The unreleased changelog lists many FDCAN fixes since 0.6.0. Examples: prescalers that silently produced a wrong bit rate, and swapped range-filter bounds. In practice the git version would be needed ([embassy-stm32 CHANGELOG][emb-stm32-cl]).
- **Wi-Fi is the weak point.**
  - The STM32 has none, so Wi-Fi needs a second chip.
  - embassy-net-esp-hosted (0.3.0, 2026-03-20) can drive an ESP32 running Espressif's ESP-Hosted firmware. Its control API offers scan/connect/disconnect but no access-point call ([control.rs][emb-esphosted]).
  - So the phone page would have to come from a second firmware on the ESP32, talking to the STM32 over UART or SPI. Inference: two firmwares and two toolchains for one device.
- **Boards.** NUCLEO-G474RE costs US$19.90 at ST's eStore ([ST eStore][st-nucleo-price]). The WeAct STM32G431 core board has USB-C and no CAN transceiver ([Zephyr][zephyr-weact431]).

## RP2040 / RP2350 in detail

- **CAN.** There is no CAN peripheral, so CAN comes from SPI chips: MCP2515 (classic) or MCP2517FD/MCP2518FD (FD).
- **Board.** The Pico 2 W costs US$7, has 4 MB flash and Infineon CYW43439 Wi-Fi, and accepts 1.8–5.5 V input ([Pico 2 W launch][rpi-pico2w]; [Pico 2 page][rpi-pico2]).
- **Rust.**
  - `cyw43` supports AP mode with WPA2/WPA3 on the Pico W and Pico 2 W ([cyw43 README][emb-cyw43]).
  - `embassy-usb` offers CDC-ACM serial, CDC-NCM Ethernet and mass storage. Embassy has an RP `usb_ethernet` example ([embassy-usb README][emb-usb]).
  - CAN chip crates, all blocking `embedded-hal` 1.0 with no async API:
    - `mcp2515` 0.3.0 (2024-10-20);
    - `mcp25xx` 0.4.0 (2025-09-09);
    - `mcp2517` 0.4.1 (2026-09-25; CAN 2.0 and FD, MCP2518FD standby pin; 2,048 downloads) ([crates.io][cr-mcp]; crate sources checked).
  - A Rust port of the PIO software-CAN `can2040` exists (0.1.5, 2024-04-30). It is a lead only, not checked.
- **Modules.**
  - Waveshare's Pico-CAN-B has an MCP2515 with a 3.3 V SIT65HVD230 transceiver and costs US$11.99 ([Waveshare][ws-picocanb]).
  - Common blue "MCP2515 + TJA1050" modules use the TJA1050, which NXP lists as end-of-life ([NXP TJA1050][nxp-tja1050]). Check logic levels before wiring one to a 3.3 V MCU (inference).

## Raspberry Pi (Linux, SocketCAN) in detail

| | Zero 2 W | 3 Model A+ | 4 Model B (1 GB) | 5 (1 GB) |
|---|---|---|---|---|
| Price | US$15 ([RPi][rpi-zero2w]) | not read | US$35 ([RPi, Feb 2026][rpi-price-feb]) | US$45 (same) |
| Recommended PSU / typical bare-board current | 2 A / 350 mA ([RPi docs][rpi-docs-power]) | 2.5 A / 350 mA | 3.0 A / 600 mA | 5.0 A / 800 mA |
| Wi-Fi | 2.4 GHz | 2.4 + 5 GHz ([RPi][rpi-3aplus]) | 2.4 + 5 GHz | 2.4 + 5 GHz |
| USB to laptop (gadget) | micro-USB data port, fully supported ([OTG whitepaper][rpi-otg]) | listed by Raspberry Pi as supported ([RPi news][rpi-gadget]) | USB-C, only when not used to power the board | USB-C in device mode |
| Production lifetime | until at least January 2030 | until at least January 2030 | — | — |

- **Prices are moving.** Memory costs pushed the 2 GB Pi 4 to US$67.50 and the 2 GB Pi 5 to US$77.50 on 2026-10-01. The 1 GB models stayed at US$35 and US$45 ([RPi, Oct 2026][rpi-price-oct]; [RPi, Feb 2026][rpi-price-feb]). Raspberry Pi said in February that older products such as the Zero were not expected to change.
- **CAN HATs.**

  | HAT | Controller(s) | Channels | FD | Power input | Price |
  |---|---|---|---|---|---|
  | Waveshare RS485 CAN HAT | MCP2515 (12 MHz crystal) + SN65HVD230 | 1 | No | 3.3 V logic | Amazon.sa listings ([example][amz-ws-rs485]) ([wiki][ws-rs485-wiki]) |
  | Waveshare 2-CH CAN HAT | MCP2515 + SN65HVD230, isolated | 2 | No | 5 V | US$21.99 ([Waveshare][ws-2ch]) |
  | **Waveshare 2-CH CAN HAT+** | MCP2515 (16 MHz) + SN65HVD230, isolated, TVS | 2 | No | **7–36 V terminal powers Pi and HAT**; Zero listed as compatible | £22.90 incl. VAT, sold out ([Pi Hut][pihut-2chplus]; [Waveshare][ws-2chplus]; [wiki][ws-2chplus-wiki]) |
  | Waveshare 2-CH CAN FD HAT | MCP2518FD per the Pi Hut, MCP2517FD per Waveshare; MCP2562FD transceiver; isolated | 2 | Yes | 8–26 V terminal | £44.10 incl. VAT ([Pi Hut][pihut-2chfd]; [Waveshare][ws-2chfd]) |
  | SK Pang PiCAN2 Duo | MCP2515 | 2 | No | optional 5 V 3 A SMPS | £48.90 ex VAT ([SK Pang][skp-duo]) |
  | SK Pang PiCAN FD Duo | MCP2518FD (the page's datasheet link is the 2517FD) + MCP2562FD | 2 | Yes | SMPS option, not for Pi 4 | £65.80 ex VAT; £75.30 with SMPS ([SK Pang][skp-fdduo]) |
  | SK Pang PiCAN FD Zero | MCP2518FD + MCP2562FD | 1 | Yes | SMPS 6–20 V in, 1 A out | £56.50 ex VAT ([SK Pang][skp-fdzero]) |

- **Kernel drivers.**
  - Raspberry Pi's overlays include `mcp2515-can0`, `mcp2515-can1` and a generic `mcp251xfd` overlay for the MCP2517FD/MCP2518FD family ([overlays README, rpi-6.12.y][rpi-overlays]).
  - **The MCP2515 under Linux takes every frame.** The mainline `mcp251x` driver sets both receive buffers to accept all messages, with rollover, and counts overflows ([mcp251x.c][linux-mcp251x]). On a busy 500 kbit/s bus, every frame has to cross SPI before the next two arrive.
  - Inference: frames can be lost under load. Test on the car. An MCP2518FD HAT, or a gs_usb USB adapter, is the fallback. On a microcontroller, the MCP2515's hardware filters can be set to the diagnostic IDs instead.
- **Rust on Linux.**
  - `aarch64-unknown-linux-gnu` is a Tier 1 target with host tools ([rustc platform support][rust-tiers]).
  - **socketcan 4.0.0** (2026-09-05, MIT): classic and FD sockets, optional tokio or smol async, netlink control to set the bit rate and **listen-only** (`set_bitrate`, `set_ctrlmode(ListenOnly)`), and ISO-TP socket addresses for the kernel's ISO-TP ([docs.rs][docsrs-socketcan]; crate source checked).
  - **automotive 0.6.0** (2026-11-06, MIT, tokio): async ISO-TP and a UDS client over SocketCAN ([README][automotive-readme]).
  - The kernel has had ISO-TP sockets since Linux 5.10 ([bench note](bench-gear.md)).
- **Boot time to a usable scan: not measured by any primary source for the Zero 2 W.**
  - Raspberry Pi's boot-time whitepaper (Release 1, 2026-06-01) says a CM5 boots the OS in about 7 s with default settings. It lists EEPROM, `config.txt`, kernel, initramfs and read-only-filesystem optimisations, and says multi-second gains are not to be expected ([RPi whitepaper][rpi-boot]).
  - The Zero 2 W has a slower 1 GHz Cortex-A53 and 512 MB of RAM ([RPi][rpi-zero2w]), and the Wi-Fi hotspot has to come up after boot.
  - Inference: expect tens of seconds with stock Raspberry Pi OS Lite, less with a trimmed image. **Measure on the bench.** A microcontroller starts its scan almost at once (inference).
- **Pulling the plug without shutdown.**
  - This is the normal way to use a plug-in tool. A write in progress can corrupt the SD card's file system (inference; no primary statement found).
  - Raspberry Pi OS has a built-in mitigation. raspi-config → Performance Options → **Overlay File System** makes the root file system read-only with changes kept in RAM and lost at power-off, and can separately write-protect the boot partition ([RPi configuration docs][rpi-docs-config]).
  - Scan reports would then live in RAM until they are downloaded. Keeping a scan history across unplugging would need a separate writable partition, which brings the risk back (inference).
- **Phone link.**
  - NetworkManager's `nmcli device wifi hotspot` creates and activates an access point with an SSID, band and password ([nmcli manual][nmcli]). hostapd with dnsmasq is the classic alternative (not checked here). Any Rust web framework works.
  - A captive portal is optional: answer every DNS query with the device's address (inference).
- **Laptop link.**
  - The `rpi-usb-gadget` package is in Raspberry Pi OS Trixie images from 2025-10-20. It makes the Pi appear as a **USB Ethernet device**: RNDIS on Windows, CDC-ECM on macOS and Linux. It doesn't include a CDC-ACM serial port ([RPi news, 2026-01-21][rpi-gadget]).
  - So the laptop's browser opens the same report page as the phone.
  - configfs also offers serial (`/dev/ttyACM0`) and mass-storage gadgets ([OTG whitepaper][rpi-otg]). The `dwc2` overlay selects peripheral mode ([overlays README][rpi-overlays]).
- **K-line.** The `disable-bt` overlay frees UART0 on GPIO 14/15 on Pis before the Pi 5 ([overlays README][rpi-overlays]). Add an L9637 there. The 10.4 kbaud rate and the 5-baud or fast-init wake-up would be generated from Linux (inference).
- **Power.** The 2-CH CAN HAT+ takes 7–36 V and powers the Pi ([wiki][ws-2chplus-wiki]). Its output current isn't stated. The Pi Zero 2 W's recommended supply is 2 A at 5 V, with about 350 mA typical bare-board draw ([RPi docs][rpi-docs-power]).

## CAN transceivers and K-line parts

| Part | What it gives | Notes |
|---|---|---|
| TI SN65HVD230 | 3.3 V supply, up to 1 Mbit/s, ISO 11898-2 | FD not stated; bus-fault range −4 to 16 V; standby mode keeps the receiver on with the driver off ([TI][ti-hvd230]). Classic CAN only. desertcart.com.sa sells one module at SAR 43 ([desertcart][dc-hvd230]); Amazon.sa lists several, including Waveshare's ([example][amz-hvd230]) |
| NXP TJA1051T/3 | VIO pin for 3–5 V logic; timing guaranteed to 5 Mbit/s in the FD data phase | Bus pins protected against automotive transients ([NXP][nxp-tja1051]). The transceiver for an ESP32-C5 or STM32 FD build. Saudi module availability not checked |
| Microchip MCP2562FD | FD transceiver | Used on the Waveshare FD HAT and SK Pang FD HATs (above) |
| NXP TJA1050 | Classic, inputs 3.3/5 V-compatible | **End-of-life** ([NXP][nxp-tja1050]); found on cheap MCP2515 modules |
| ST L9637 (E-L9637D) | ISO 9141 K-line transceiver; 4.5–36 V supply (40 V transient); K pin down to −24 V; SO-8 only; active | US$2.06 at ST eStore ([ST][st-l9637]; [eStore][st-l9637-price]). MikroE "ISO 9141 Click" module (L9637, 3.3/5 V logic jumper) out of stock ([MikroE][mikroe-9141]). So K-line means an SO-8 adapter board and a few passives |
| TI TPIC1021A-Q1 (LIN) | LIN transceiver; the datasheet claims "ISO9141 (K-Line)-like" functions, up to 20 kbit/s | ([TI][ti-tpic1021]). Inference: LIN transceiver modules might stand in for the L9637 at 10.4 kbaud; untested |

## ISO-TP, UDS and KWP2000 in Rust

Motorphile's code is MIT/Apache-2.0 (see the [fault-description note](fault-description-sources.md)), so licence matters.

| Crate | Version (date) | Licence | `no_std` | Notes |
|---|---|---|---|---|
| `automotive_diag` | 0.1.29 (2026-08-19) | MIT/Apache | yes | Service IDs and NRCs for UDS, KWP2000, OBD-II, DoIP; 243 k downloads; definitions only ([crates.io][cr-isotp]) |
| `can-iso-tp` | 0.3.0 (2026-11-12) | MIT/Apache | yes | ISO-TP with blocking and embassy-async drivers, fixed buffers without allocation; first released 2026-02, 588 downloads: young ([README][can-iso-tp]) |
| `uds_protocol` / `uds_session` | 0.7.0 (2026-10-19) | MIT/Apache | yes (session layer: sans-io state machine) | UDS encoding and an ISO 14229-2 session layer; by Luminar ([crates.io][cr-isotp]) |
| `iso-tp` | 0.1.0-alpha.5 (2023-06-05) | MIT/Apache | yes | Stale |
| `socketcan` | 4.0.0 (2026-09-05) | MIT | no (Linux) | Kernel ISO-TP addressing, FD, netlink (above) |
| `automotive` | 0.6.0 (2026-11-06) | MIT | no (tokio) | ISO-TP + UDS client on SocketCAN ([README][automotive-readme]) |
| `ecu_diagnostics` | 0.108.0 (2026-12-02) | **GPL-3.0-only** | no | Has KWP2000 + UDS, but the licence doesn't fit an MIT/Apache repository |
| `isotp-rs` / `iso15765-2` | 0.2.1 (2024) / 0.1.0 (2026-05-30) | GPL-3.0 / MIT or LGPL-3.0 | — | Licence or maturity concerns |

No `no_std` K-line (ISO 14230 on a UART) crate of any maturity was found. `industrial-protocols-kline` 2.0.0 had 70 downloads ([crates.io][cr-isotp]). Inference: write the K-line framing and wake-up by hand, and reuse `automotive_diag` for service IDs.

## Serving the report: Wi-Fi page, Arabic, flash and USB

- **Arabic right-to-left needs no font on the device.**
  - The W3C advises putting `dir="rtl"` and `lang` on the `html` element, not setting direction in CSS, using logical start/end properties, and isolating mixed-direction runs with `bdi` or `dir="auto"` ([W3C][w3c-dir]). A fault code such as "P0420" inside Arabic text is such a run (inference).
  - The phone's browser does the shaping and picks the font. Apple lists Geeza Pro, Damascus, Al Nile, Farah, Mishafi and Noto Nastaliq Urdu as preinstalled iOS fonts ([Apple][apple-fonts]).
  - Android's font list couldn't be read (the AOSP host was blocked). That Android ships an Arabic font is an inference.
  - Flash cost: Arabic in UTF-8 takes about 2 bytes per letter (inference). Only a device-side display or a device-generated PDF would need an embedded font and shaping. Avoid both.
- **Embedded web stack (MCU).**
  - `picoserve` 0.21.0 (2026-11-14, MIT): async `no_std` HTTP server.
  - `edge-http` 0.9.0 and `edge-captive` 0.8.1 (2026-11-28, MIT/Apache): `no_std`, no-alloc HTTP and a captive-portal DNS server. `edge-nal-embassy` connects them to `embassy-net` ([crates.io][cr-web]).
- **Flash for fault descriptions (estimate).** Measured from OBDex's P0 file (3,705 codes) at commit 9ba1ffa:
  - English titles: 176 KB raw, 19 KB compressed (zlib −9).
  - English long descriptions: 2.7 MB raw, 0.56 MB compressed ([OBDex P0 data][obdex-p0]).
  - Scaled to all 9,533 OBDex codes ([fault-description note](fault-description-sources.md)): about 0.45 MB of titles and about 7 MB of long descriptions raw, or about 1.4 MB compressed, per language.
  - Conclusion: titles in English and Arabic fit any 4 MB board. Long descriptions in two languages need about 3 MB compressed, so an **8 MB flash** part (ESP32-C6 N8, C5 N8R8, S3 N16R8), external flash or microSD.
  - The STM32G4's internal flash (128–512 KB) can't hold them. The Pi's SD card has no limit.
- **Laptop over USB, without installing anything.**

  | Route | Works on | Boards |
  |---|---|---|
  | **USB serial (CDC-ACM)** | Windows 10/11 inbox `Usbser.sys` ([Microsoft][ms-usbclasses]). The browser can only read it through Web Serial, which has "limited availability" and needs a secure context ([MDN][mdn-webserial]) | All, including the C3/C5/C6 Serial/JTAG port |
  | **USB network (CDC-NCM / ECM / RNDIS)**, so the laptop opens the same web page | Windows 11 inbox `UsbNcm.sys` for NCM; RNDIS on Windows 10/11 ([Microsoft][ms-usbclasses]); ECM on macOS/Linux ([RPi news][rpi-gadget]). macOS NCM support not checked | ESP32-S3 (OTG), RP2040/RP2350, STM32G4 (embassy-usb NCM), Raspberry Pi (`rpi-usb-gadget`) |
  | **USB mass storage** (report as a file) | Windows 10/11 inbox `Usbstor.sys` ([Microsoft][ms-usbclasses]); every OS (inference) | Same as the network row |
  | **Laptop joins the device's Wi-Fi** | Any laptop with Wi-Fi | All Wi-Fi boards |

  The ESP32-C5 and C6 can offer only the serial route over USB, because their USB is fixed-function ([ESP-IDF][idf-usj]).

## Power from the OBD port

- **What the supply sees.**
  - ISO 16750-2 load dump test A for 12 V systems: 79–101 V for 40–400 ms, unsuppressed.
  - Cars with central suppression clamp it to 35 V ([TI SNOAAA1][ti-loaddump]).
  - Pin 16 is battery +12 V; pins 4/5 are grounds ([bench note](bench-gear.md), from the ELM327 datasheet).
- **Regulators that fit.**
  - Pololu D36V6F5: 5 V 600 mA, 5.2–50 V input, no reverse-voltage protection, US$6.95. Pololu warns that LC spikes on connection can exceed 50 V and advises a ≥33 µF electrolytic capacitor at the input ([Pololu D36V6F5][pololu-6f5]). Enough for an ESP32 (0.5 A, [C6 datasheet][c6-ds]).
  - Pololu D36V28F5: 5 V 3.2 A typical, 5.3–50 V, reverse protection to 40 V, US$31.95 ([Pololu D36V28F5][pololu-28f5]). Enough for a Pi.
  - Built-in supplies: ESP32-CAN-X2 up to 40 V ([Autosport Labs][asl-x2]); Waveshare 2-CH CAN HAT+ 7–36 V ([wiki][ws-2chplus-wiki]); PiCAN FD Zero SMPS 6–20 V ([SK Pang][skp-fdzero]).
  - Amazon.sa's common "12 V→5 V car" buck modules list 6.3–22 V input ([example][amz-buck]). That is below the 35 V suppressed load dump. Inference: avoid them, or put a higher-rated stage in front.
- **Minimum protection (inference from the figures above).**
  - A fuse in the pin-16 line.
  - Reverse-polarity protection, if the regulator lacks it.
  - A TVS from pin 16 to ground whose stand-off is above the highest normal voltage (charging, jump start) and whose clamp is below the regulator's maximum input.
  - A bulk input capacitor.
  - Exact part values belong in the design ADR. This is a plug-in tool, not one left in the car, so standby current matters little.

## Saudi availability and prices

**Method.**

- **Amazon.sa and noon** refuse automated reading (as found in the [bench note](bench-gear.md)). Only search-index listings were seen. They show the listing exists, not price, stock or delivery.
- **AliExpress** pages returned a captcha.
- **desertcart.com.sa** product pages could be read in their Markdown form, as stored copies with no date shown. desertcart is a cross-border reseller, and its prices are 2–3× the makers' prices.

SAR = US$ × 3.75 ([SAMA peg][sama]).

| Item | Maker / reference price | Saudi evidence |
|---|---|---|
| ESP32-C6 dev board (8 MB) | US$4.99–8.49 ([Waveshare][ws-c6]) | desertcart SAR 74, in stock ([desertcart][dc-c6]); Amazon.sa listings ([Waveshare C6][amz-c6]) |
| ESP32-C5 dev board | US$8.99–9.99 ([Waveshare C5-Pico][ws-c5pico]); about US$15 Espressif DevKitC-1 (secondary) | **Not found** on Amazon.sa or desertcart; AliExpress unreadable |
| ESP32-S3-DevKitC-1 N16R8 | not read | Amazon.sa listings ([example][amz-s3]) |
| SN65HVD230 module | — | desertcart SAR 43 for one ([desertcart][dc-hvd230]); Amazon.sa listings ([Waveshare][amz-hvd230]) |
| MCP2515 + TJA1050 module | — | Amazon.sa listing ([3-pack][amz-mcp2515]) |
| L9637 K-line chip | US$2.06 ([ST eStore][st-l9637-price]) | Not found |
| Pololu D36V6F5 / D36V28F5 | US$6.95 / US$31.95 | Not found; generic 6.3–22 V car bucks on Amazon.sa |
| Raspberry Pi Zero 2 W | US$15 ([RPi][rpi-zero2w]) | desertcart SAR 175, in stock ([desertcart][dc-pizero]); Amazon.sa listings ([example][amz-pizero]) |
| Waveshare 2-CH CAN HAT / HAT+ | US$21.99 / £22.90 incl. VAT | Amazon.sa 2-CH CAN HAT listing ([B08BFZMHJ4][amz-ws2ch]); a similar third-party HAT at desertcart costs SAR 313 ([desertcart][dc-2chhat]) |
| Autosport Labs ESP32-CAN-X2 | US$54.95 ([Autosport Labs][asl-x2]) | Not found; international shipping not checked |
| WiCAN Pro | US$89 + US$18 shipping ([Crowd Supply][wican-pro-cs]) | Not found locally |
| OBD-II male plug | US$10 pigtail (sold out) per the [bench note](bench-gear.md); OBD housing with PCB €36.39 (desertcart Cyprus, [Paradisetronic][dc-obdhousing]) | Amazon.sa "16-pin male open end" pigtail listing (see [bench note](bench-gear.md)) |

## Device bill of materials against the budget

The reference prices are the makers'. "Estimate" marks lines with no source. Saudi prices are likely higher (see above).

| | **A. ESP32-C6 build** (C5 for FD) | **B. Pi Zero 2 W + 2-CH CAN HAT+** | **C. ESP32-CAN-X2** |
|---|---|---|---|
| Board | US$5–9 (C5: US$9–15) | Pi US$15 + microSD (estimate US$5–10) | US$54.95 + shipping (unknown) |
| CAN | 2× SN65HVD230 module, estimate US$3–12 (C5: TJA1051T/3 modules, not priced) | HAT+ £22.90 incl. VAT (estimate ≈ US$29) | on board |
| K-line (if needed) | L9637 US$2.06 + SO-8 adapter and passives (estimate US$3) | same | same |
| Power | D36V6F5 US$6.95 + fuse, diode, TVS, capacitor (estimate US$3–5) | from the HAT+ (7–36 V) + fuse and TVS (estimate US$3) | on board (up to 40 V) + fuse (estimate US$1) |
| OBD plug and enclosure | US$10–36 + perfboard and wire (estimate US$5–10) | US$10–36 | US$10–36 |
| **Total** | **about US$45–90** | **about US$70–100** | **about US$75–110** |
| Left of the US$300 after the minimal bench kit (US$75–100) | ample | ample | ample |

With the fuller bench kit (US$170–200), every option still fits. Option B at desertcart prices (SAR 175 + SAR 313 ≈ US$130 before plug and SD card) would use most of the remainder.

## Shortlist (not a decision)

The decision belongs to the grilling ticket "Choose the board, CAN parts and language" and then to `docs/adr/`.

### 1. ESP32-C6 + two 3.3 V CAN transceivers (+ L9637 if K-line is needed); ESP32-C5 as the CAN FD variant

- **For.**
  - Both Ford buses at once on two on-chip controllers.
  - Cheapest build, Wi-Fi AP on the same chip, and a single firmware.
  - Upstream stable Rust (RISC-V).
  - The TWAI driver has been released since April 2024, with listen-only and both instances in 1.2.3.
  - 8 MB flash holds long descriptions in two languages.
  - The ESP32-C5 adds FD on both channels and 5 GHz Wi-Fi without changing the design's shape.
- **Against.**
  - TWAI, and every esp-radio Wi-Fi release, need esp-hal's `unstable` feature, and esp-radio is still a beta.
  - The C5's FD driver is unreleased (git dependency until it ships).
  - USB to the laptop is serial only, so the laptop either joins the Wi-Fi or uses a Chrome or Edge Web Serial page.
  - The C5 wasn't found in Saudi shops.
  - Hand assembly of transceivers, regulator and plug.

### 2. Raspberry Pi Zero 2 W + Waveshare 2-CH CAN HAT+ (MCP2518FD HAT for FD) (+ L9637 on UART0)

- **For.**
  - The most mature CAN stack: kernel SocketCAN, mcp251x/mcp251xfd drivers and kernel ISO-TP.
  - Plain std Rust with tokio (`socketcan`, `automotive`).
  - The HAT+ takes 7–36 V and powers the Pi.
  - USB gadget Ethernet gives the laptop the same web page as the phone.
  - No flash limit, a standard Linux hotspot, and easy debugging over SSH.
  - The same software runs on a Pi 4 with USB-CAN adapters.
- **Against.**
  - Boot to a usable scan is unmeasured: about 7 s on a CM5 with defaults, likely more on a Zero 2 W.
  - Unplugging is a power cut, so it needs the overlay (read-only) root file system and RAM-only reports.
  - About 350 mA typical at 5 V, against tens of mA for an MCU when idle (inference).
  - The MCP2515 under Linux accepts every frame into two buffers, a frame-loss risk on a busy HS-CAN bus.
  - The HAT+ was sold out at the Pi Hut; local prices are 2–3× the makers'.
  - 2.4 GHz only.

### 3. Autosport Labs ESP32-CAN-X2 (ESP32-S3: TWAI + MCP2515, automotive 40 V supply) (+ L9637)

- **For.**
  - Least assembly: two CAN channels and automotive power are already done.
  - The ESP32-S3's USB OTG allows a USB network or mass-storage report for the laptop.
  - 8 MB flash and 8 MB PSRAM.
  - Hardware filters on the MCP2515 can be set to the diagnostic IDs.
- **Against.**
  - Xtensa needs Espressif's compiler fork.
  - The MCP2515 crates are blocking and older (`mcp2515` 0.3.0 dates from 2024-10).
  - The S3's TWAI is one of the chips with the listen-only erratum that esp-hal works around (see "ESP32 family in detail").
  - No FD path without another board.
  - Single US supplier, Saudi delivery unknown.
  - Still needs an OBD pigtail and K-line add-on.

**Runners-up.**

- **Pico 2 W + 2× MCP2518FD:** FD on both channels, mature embassy and full USB device classes. Against: blocking SPI drivers, a young `mcp2517` crate, 4 MB flash.
- **STM32G474 + ESP32:** the best FD controller and driver. Against: Wi-Fi only through a second firmware.
- **WiCAN Pro:** covers HS-CAN, MS-CAN and K-line out of the box. Against: CAN access through an interpreter chip it doesn't name.

## Open questions

1. **K-line:** does the 2015 Elantra need it (pin 7 fitted, body units there)? This decides whether every option grows an L9637 stage. The car is available from January 2027.
2. **CAN FD at the 2025 Elantra's port:** the bench check in December decides whether the ESP32-C5 or an MCP2518FD is worth it.
3. **ESP32-C6 under load:** do both TWAI channels plus a Wi-Fi AP keep up with real HS-CAN traffic without losing frames? When will esp-hal release the C5 `canfd` driver, and when will esp-radio reach 1.0?
4. **Pi Zero 2 W:** boot-to-scan time with a trimmed image; behaviour after repeated power cuts with the overlay file system; MCP2515 overflow counts on a real 500 kbit/s bus.
5. **Laptop link:** is a serial-only USB port (C5/C6) acceptable, or does the laptop need the web page over USB (USB network or mass storage)? macOS support for CDC-NCM was not checked.
6. **Saudi prices and delivery:** Amazon.sa, noon and AliExpress couldn't be read. ESP32-C5 boards, ESP32-CAN-X2, L9637 and Pololu regulators weren't found locally.
7. **WiCAN Pro:** which interpreter chip it uses, and whether it gives raw ISO-TP access on MS-CAN.
8. **LilyGO T-2CAN:** the maker says 5–12 V input and a secondary source says 12–24 V.
9. **Waveshare 2-CH CAN FD HAT:** MCP2517FD (Waveshare) or MCP2518FD (the Pi Hut)? The 2517FD has known errata; not checked here.
10. **Captive portal behaviour on iOS and Android** (the "no internet, keep network?" prompt) with each stack.

## Confidence

**Medium overall.**

- **High** for chip capabilities: TWAI and FDCAN counts, FD support, USB types, Wi-Fi bands, transceiver and L9637 ratings, load-dump figures. These come from vendor docs, datasheets and product pages.
- **Medium** for Rust maturity. It was read from releases, changelogs and source at pinned commits, not compiled or tested. The ESP32-C5 FD driver and esp-radio are pre-release.
- **Medium** for the Raspberry Pi facts: Raspberry Pi's own docs, whitepapers and kernel source. **Low** for Zero 2 W boot time, which wasn't measured anywhere found.
- **Low** for Saudi prices and stock: only desertcart could be read, and only as undated stored copies.

## Sources

All checked 2026-12-06. "Stored copy" gives the capture date the fetch tool showed, where it showed one. Git sources are pinned to the commit read.

Project notes (this branch):

- [How the Hyundai Elantras expose their control units](hyundai-elantra-diagnostics.md) (#5); [How the Fords expose their control units](ford-diagnostics.md) (#6); [Which bench gear to buy](bench-gear.md) (#10); [Which fault-description sources can legally ship](fault-description-sources.md) (#8).

Espressif chips and docs:

- [idf-twai-c6]: ESP-IDF v6.1.1, TWAI, ESP32-C6. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32c6/api-reference/peripherals/twai.html> (stored copy 2026-12-06)
- [idf-twai-c5]: ESP-IDF v6.1.1, TWAI, ESP32-C5. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32c5/api-reference/peripherals/twai.html> (stored copy 2026-12-06)
- [idf-twai-s3]: ESP-IDF, TWAI, ESP32-S3. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html>
- [idf-twai-c3]: ESP-IDF, TWAI, ESP32-C3. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-reference/peripherals/twai.html>
- [idf-twai-esp32]: ESP-IDF, TWAI, ESP32. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/twai.html> (stored copy 2026-12-05)
- [idf-usj]: ESP-IDF, USB Serial/JTAG Controller Console (ESP32-C6). <https://docs.espressif.com/projects/esp-idf/en/stable/esp32c6/api-guides/usb-serial-jtag-console.html> (stored copy 2026-12-01)
- [idf-17453]: espressif/esp-idf issue #17453, ESP32-C5 CAN FD maximum bit rate. <https://github.com/espressif/esp-idf/issues/17453> (stored copy 2026-09-27)
- [c5-ds]: ESP32-C5 datasheet v1.5. <https://documentation.espressif.com/esp32-c5_datasheet_en.html> (stored copy 2026-12-06)
- [c6-ds]: ESP32-C6 datasheet v1.6. <https://documentation.espressif.com/esp32-c6_datasheet_en.html> (stored copy 2026-12-06)
- ESP32-C5-DevKitC-1 v1.2 user guide (N8R8; two USB-C ports). <https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c5/esp32-c5-devkitc-1/user_guide.html> (stored copy 2026-12-06)
- ESP32-C6-DevKitC-1 user guide (N8). <https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/user_guide.html> (stored copy 2026-12-05)
- [esp-toolchain]: The Rust on ESP Book, toolchain installation. <https://docs.espressif.com/projects/rust/book/getting-started/toolchain.html>

esp-rs (Rust for ESP32):

- [cr-esphal]: crates.io, esp-hal versions (1.2.3 on 2026-11-26). <https://crates.io/crates/esp-hal>
- [docsrs-esphal]: docs.rs, esp-hal 1.2.3 (supported devices, stability). <https://docs.rs/crate/esp-hal/latest> (stored copy 2026-12-06)
- [docsrs-twai]: docs.rs, `esp_hal::twai` (unstable). <https://docs.rs/esp-hal/latest/esp_hal/twai/index.html> (stored copy 2026-10-21)
- [esphal-readme]: esp-rs/esp-hal README. <https://github.com/esp-rs/esp-hal> (stored copy 2026-10-29)
- [esphal-cl]: esp-hal CHANGELOG at `main` @4eafe04 (2026-12-03). <https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-hal/CHANGELOG.md>
- [esphal-git]: esp-hal `main` @4eafe04, history of `esp-hal/src/canfd` (#6280, 2026-09-29; #6866, 2026-11-19) and `esp-hal/src/twai` (#6416, #6417). <https://github.com/esp-rs/esp-hal/tree/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-hal/src>
- [esphal-meta]: esp-metadata device files (esp32c5, esp32c6, esp32s3, …) at @4eafe04. <https://github.com/esp-rs/esp-hal/tree/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-metadata/devices>
- [esphal-canfd]: esp-hal `canfd` module docs (main, ESP32-C5). <https://docs.espressif.com/projects/rust/esp-hal/main/esp32c5/esp_hal/canfd/index.html> (stored copy 2026-11-24)
- [esphal-ap-ex]: esp-hal example `examples/wifi/embassy_access_point` at @4eafe04. <https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/examples/wifi/embassy_access_point/src/main.rs>
- [cr-espradio]: crates.io, esp-radio (1.0.0-beta.2, 2026-09-17). <https://crates.io/crates/esp-radio>
- [espradio-readme]: esp-radio README at @4eafe04. <https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-radio/README.md>
- [espradio-cl]: esp-radio CHANGELOG at @4eafe04. <https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-radio/CHANGELOG.md>
- esp-hal 1.2.3 crate source (`src/twai/mod.rs`; no `canfd` module), downloaded from crates.io. <https://static.crates.io/crates/esp-hal/esp-hal-1.2.3.crate>

STM32, embassy, Raspberry Pi Pico:

- [st-g474]: ST, STM32G474RE. <https://www.st.com/en/microcontrollers-microprocessors/stm32g474re.html> (stored copy 2026-12-06)
- [st-g431]: ST, STM32G431CB. <https://www.st.com/en/microcontrollers-microprocessors/stm32g431cb.html> (stored copy 2026-12-05)
- [st-nucleo-price]: ST eStore, NUCLEO-G474RE (US$19.90). <https://estore.st.com/en/nucleo-g474re-cpn.html>
- [zephyr-weact431]: Zephyr, WeAct STM32G431 Core Board. <https://docs.zephyrproject.org/latest/boards/weact/stm32g431_core/doc/index.html>
- [emb-fdcan]: embassy `embassy-stm32/src/can/fdcan.rs` @6cf84e8 (2026-12-06). <https://github.com/embassy-rs/embassy/blob/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-stm32/src/can/fdcan.rs>
- [emb-stm32-cl]: embassy-stm32 CHANGELOG @6cf84e8. <https://github.com/embassy-rs/embassy/blob/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-stm32/CHANGELOG.md>
- [emb-esphosted]: embassy-net-esp-hosted README and `src/control.rs` @6cf84e8. <https://github.com/embassy-rs/embassy/tree/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-net-esp-hosted>
- [emb-cyw43]: cyw43 README @6cf84e8. <https://github.com/embassy-rs/embassy/blob/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/cyw43/README.md>
- [emb-usb]: embassy-usb README and `src/class/` @6cf84e8; RP example `usb_ethernet.rs`. <https://github.com/embassy-rs/embassy/tree/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-usb>
- crates.io metadata for embassy-stm32 0.6.0, embassy-rp 0.10.0, cyw43 0.7.0, embassy-net-esp-hosted 0.3.0, embassy-usb 0.6.0 (all 2026-03-20). <https://crates.io/crates/embassy-stm32>
- [rpi-pico2w]: Raspberry Pi, "Raspberry Pi Pico 2 W on sale now" (2024-11-25; US$7; CYW43439). <https://www.raspberrypi.com/news/raspberry-pi-pico-2-w-on-sale-now/> (stored copy 2026-12-06)
- [rpi-pico2]: Raspberry Pi, Pico 2 product page (4 MB flash, 1.8–5.5 V). <https://www.raspberrypi.com/products/raspberry-pi-pico-2/> (stored copy 2026-12-05)
- [ws-picocanb]: Waveshare, Pico-CAN-B (MCP2515 + SIT65HVD230, US$11.99). <https://www.waveshare.com/Pico-CAN-B.htm> (stored copy 2026-11-20)
- [cr-mcp]: crates.io, mcp2515 0.3.0, mcp25xx 0.4.0, mcp2517 0.4.1 (and crate sources). <https://crates.io/crates/mcp2517>

Raspberry Pi and Linux:

- [rpi-zero2w]: Raspberry Pi, Zero 2 W product page. <https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/> (stored copy 2026-12-06)
- [rpi-3aplus]: Raspberry Pi, 3 Model A+ product page. <https://www.raspberrypi.com/products/raspberry-pi-3-model-a-plus/>
- [rpi-price-feb]: Raspberry Pi, "More memory-driven price rises" (2026-02-02). <https://www.raspberrypi.com/news/more-memory-driven-price-rises/> (stored copy 2026-12-06)
- [rpi-price-oct]: Raspberry Pi, "Price increases for 2GB Raspberry Pi 4 and Raspberry Pi 5" (2026-10-01). <https://www.raspberrypi.com/news/price-increases-for-2gb-raspberry-pi-4-and-raspberry-pi-5/>
- [rpi-docs-power]: Raspberry Pi documentation, Raspberry Pi hardware, power supply table. <https://www.raspberrypi.com/documentation/computers/raspberry-pi.html> (stored copy 2026-12-06)
- [rpi-docs-config]: Raspberry Pi documentation, Configuration, raspi-config Overlay File System. <https://www.raspberrypi.com/documentation/computers/configuration.html> (stored copy 2026-12-06)
- [rpi-boot]: Raspberry Pi, "Optimising boot time on Raspberry Pi single-board computers", Release 1 (2026-06-01). <https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-010196-WP-1-Optimising%20boot%20time%20on%20Raspberry%20Pi%20single-board%20computers.pdf> (stored copy 2026-12-06)
- [rpi-otg]: Raspberry Pi, "Using OTG mode on Raspberry Pi SBCs", Release 1 (2025-10-01). <https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-009276-WP-1-Using%20OTG%20mode%20on%20Raspberry%20Pi%20SBCs.pdf>
- [rpi-gadget]: Raspberry Pi, "USB gadget mode in Raspberry Pi OS: SSH over USB" (2026-01-21). <https://www.raspberrypi.com/news/usb-gadget-mode-in-raspberry-pi-os-ssh-over-usb/> (stored copy 2026-12-06)
- [rpi-overlays]: raspberrypi/linux `rpi-6.12.y` @75fdb7c4ce1c, `arch/arm/boot/dts/overlays/README` (mcp2515, mcp251xfd, disable-bt, dwc2). <https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/README>
- [linux-mcp251x]: Linux `drivers/net/can/spi/mcp251x.c`, torvalds/linux `master` @55b53566aca7. <https://github.com/torvalds/linux/blob/master/drivers/net/can/spi/mcp251x.c>
- [nmcli]: NetworkManager, nmcli manual (`device wifi hotspot`). <https://networkmanager.dev/docs/api/latest/nmcli.html> (stored copy 2026-12-05)
- [rust-tiers]: The rustc book, Platform Support. <https://doc.rust-lang.org/nightly/rustc/platform-support.html> (stored copy 2026-12-05)
- [docsrs-socketcan]: docs.rs, socketcan 4.0.0 (and crate source: `nl/mod.rs`, `addr.rs`). <https://docs.rs/socketcan/latest/socketcan/> (stored copy 2026-11-26)
- [cr-socketcan]: crates.io, socketcan. <https://crates.io/crates/socketcan>
- [automotive-readme]: automotive 0.6.0 README and Cargo.toml (crate source). <https://crates.io/crates/automotive>
- [cr-automotive]: crates.io, automotive. <https://crates.io/crates/automotive>

CAN HATs:

- [ws-2ch]: Waveshare, 2-CH CAN HAT (US$21.99). <https://www.waveshare.com/2-ch-can-hat.htm>
- [ws-2chplus]: Waveshare, 2-CH CAN HAT+ (7–36 V). <https://waveshare.com/2-ch-can-hat-plus.htm>
- [ws-2chplus-wiki]: Waveshare wiki, 2-CH CAN HAT+. <https://www.waveshare.com/wiki/2-CH_CAN_HAT+>
- [pihut-2chplus]: The Pi Hut, 2-Channel Isolated CAN Bus Expansion HAT (HAT+, £22.90). <https://thepihut.com/products/2-channel-isolated-can-bus-expansion-hat-for-raspberry-pi> (stored copy 2026-12-04)
- [ws-2chfd]: Waveshare, 2-CH CAN FD HAT. <https://www.waveshare.com/2-ch-can-fd-hat.htm>
- [pihut-2chfd]: The Pi Hut, 2-Channel Isolated CAN FD Expansion HAT (£44.10). <https://thepihut.com/products/2-channel-isolated-can-fd-expansion-hat-for-raspberry-pi>
- [ws-rs485-wiki]: Waveshare wiki, RS485 CAN HAT. <https://www.waveshare.com/wiki/RS485_CAN_HAT>
- [skp-duo]: SK Pang, PiCAN2 Duo. <https://www.skpang.co.uk/collections/hats/products/pican2-duo-can-bus-board-for-raspberry-pi-2-3>
- [skp-fdduo]: SK Pang, PiCAN FD Duo with RTC. <https://www.skpang.co.uk/products/pican-fd-duo-board-with-real-time-clock-for-raspberry-pi-3> (stored copy 2026-11-16)
- [skp-fdzero]: SK Pang, PiCAN FD Zero. <https://skpang.co.uk/products/pican-fd-zero-for-raspberry-pi-zero> (stored copy 2026-11-28)

Ready-made boards:

- [asl-x2]: Autosport Labs, ESP32-CAN-X2 product page. <https://autosportlabs.com/product/esp32-can-x2-dual-can-bus-automotive-grade-development-board/>
- [wican-pro-cs]: Crowd Supply, WiCAN Pro. <https://www.crowdsupply.com/meatpi-electronics/wican-pro>
- [wican-pro-sch]: Crowd Supply, WiCAN Pro update 3, "Schematics and design features highlight" (2024-08-30). <https://crowdsupply.com/meatpi-electronics/wican-pro/updates/schematics-and-design-features-highlight>
- [wican-fw]: meatpiHQ/wican-fw README. <https://github.com/meatpiHQ/wican-fw> (stored copy 2026-10-27)
- Mouser, MeatPi WiCAN-PRO. <https://www.mouser.in/en/new/meatpi/meatpi-wican-pro-scanner/>
- [sf-a0]: SparkFun, Macchina A0 (US$90.50). <https://www.sparkfun.com/macchina-a0-obd-ii-development-module.html>
- [t2can]: Xinyuan-LilyGO/T-2Can README @b0ded818efa6. <https://github.com/Xinyuan-LilyGO/T-2Can>
- [lilygo-t2can]: LilyGO, T-2CAN product page. <https://lilygo.cc/products/t-2can>
- [longan]: Longan Labs, CANBed products. <https://www.longan-labs.cc/can-bus/canbed.html>
- [seeed-canbed-dual]: Seeed Studio, CANBed DUAL (discontinued). <https://www.seeedstudio.com/CANBed-DUAL-RP2040-based-Arduino-CAN-Bus-dev-board-2-independent-CAN2-0-CAN-FD-p-5377.html>
- [freematics]: Freematics ONE+. <https://freematics.com/products/freematics-one-plus/>

Transceivers, K-line, power:

- [ti-hvd230]: TI, SN65HVD230. <https://www.ti.com/product/SN65HVD230> (stored copy 2026-12-06)
- [nxp-tja1051]: NXP, TJA1051. <https://www.nxp.com/products/TJA1051>
- [nxp-tja1050]: NXP, TJA1050 (end of life). <https://www.nxp.com/products/TJA1050>
- [st-l9637]: ST, L9637. <https://www.st.com/en/automotive-analog-and-power/l9637.html>
- [st-l9637-price]: ST eStore, E-L9637D (US$2.06). <https://estore.st.com/en/e-l9637d-cpn.html>
- [mikroe-9141]: MikroE, ISO 9141 Click. <https://mikroe.com/iso-9141-click>
- [ti-tpic1021]: TI, TPIC1021A-Q1 datasheet. <https://www.ti.com/document-viewer/TPIC1021A-Q1/datasheet>
- [ti-loaddump]: TI, SNOAAA1 "Protection against Unsuppressed Load Dump in Automotive Systems using LM74930-Q1" (Nov 2023). <https://ti.com/lit/pdf/snoaaa1>
- [pololu-6f5]: Pololu, D36V6F5. <https://www.pololu.com/product/3792> (stored copy 2026-12-05)
- [pololu-28f5]: Pololu, D36V28F5. <https://www.pololu.com/product/3782> (stored copy 2026-12-06)

ISO-TP, UDS, web:

- [cr-isotp]: crates.io API search and metadata for automotive_diag, can-iso-tp, uds_protocol, uds_session, iso-tp, ecu_diagnostics, isotp-rs, iso15765-2, industrial-protocols-kline. <https://crates.io/search?q=isotp>
- [can-iso-tp]: can-iso-tp 0.3.0 README (crate source). <https://crates.io/crates/can-iso-tp>
- [cr-web]: crates.io, picoserve 0.21.0, edge-http 0.9.0, edge-captive 0.8.1, edge-nal-embassy 0.9.1. <https://crates.io/crates/edge-captive>
- [w3c-dir]: W3C Internationalization, "Structural markup and right-to-left text in HTML". <https://www.w3.org/International/questions/qa-html-dir> (stored copy 2026-12-06)
- [apple-fonts]: Apple, Fonts for Apple platforms (system fonts list). <https://developer.apple.com/fonts/system-fonts/>
- [mdn-webserial]: MDN, Web Serial API. <https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API> (stored copy 2026-12-05)
- [ms-usbclasses]: Microsoft, "USB device class drivers included in Windows". <https://learn.microsoft.com/windows-hardware/drivers/usbcon/supported-usb-classes> (stored copy 2026-10-28)
- [obdex-p0]: OBDex, `data/generic/P0xxx_enriched.yaml` @9ba1ffa. <https://github.com/foerbsnavi/OBDex/blob/9ba1ffa095f3140d9e21b985b322ddea3134bb60/data/generic/P0xxx_enriched.yaml>

Prices and Saudi listings:

- [ws-c6]: Waveshare, ESP32-C6-DEV-KIT-N8 (US$4.99–8.49). <https://www.waveshare.com/esp32-c6-dev-kit-n8.htm>
- [ws-c5pico]: Waveshare, ESP32-C5-Pico (US$8.99–9.99). <https://www.waveshare.com/esp32-c5-pico.htm>
- [hackster-c5]: Hackster, ESP32-C5-DevKitC-1 at US$15 (secondary). <https://www.hackster.io/news/espressif-s-dual-band-esp32-c5-finally-lands-on-the-15-esp32-c5-devkitc-1-development-board-549233d8db52>
- [sama]: Saudi Central Bank, exchange-rate policy (SAR 3.75 per US$). <https://www.sama.gov.sa/en-US/MediaCenter/News/Pages/news-557.aspx>
- [dc-c6]: desertcart.com.sa, Waveshare ESP32-C6 dev board (SAR 74). <https://www.desertcart.com.sa/products/599159305-esp32-c6-risc-v-microcontroller-development-board-integrated-wifi-6>
- [dc-pizero]: desertcart.com.sa, Raspberry Pi Zero 2 W (SAR 175). <https://www.desertcart.com.sa/products/442913397-raspberry-pi-zero-2-w-a-tiny-computer>
- [dc-hvd230]: desertcart.com.sa, NOYITO SN65HVD230 module (SAR 43). <https://www.desertcart.com.sa/products/374941121-noyito-sn65hvd230-can-bus-module-communication-module-can-bus-transceiver>
- [dc-2chhat]: desertcart.com.sa, 2-Channel Isolated CAN Bus Expansion HAT (bicool, SAR 313). <https://www.desertcart.com.sa/products/733458807-2-channel-isolated-can-bus-expansion-hat-for-raspberry-pi>
- [dc-obdhousing]: desertcart.com.cy, OBD2 connector housing with PCB (Paradisetronic, €36.39). <https://www.desertcart.com.cy/products/641247315-obd2-connector-housing-with-board-pcb-obd-ii-diagnostic-plug>
- [amz-c6]: Amazon.sa, Waveshare ESP32-C6 (ESP32-C6-WROOM-1-N8) dev board. <https://www.amazon.sa/-/en/Waveshare-Microcontroller-Development-Integrated-ESP32-C6-WROOM-1-N8/dp/B0CKTK996T>
- [amz-s3]: Amazon.sa, ESP32-S3-DevKitC-1-N16R8 (example listing). <https://www.amazon.sa/-/en/DWEII-ESP32-S3-DevKitC-1-N16R8-Development-Integrates-Functions/dp/B0CC8NYXRG>
- [amz-pizero]: Amazon.sa, Raspberry Pi Zero 2 W (SC0510). <https://www.amazon.sa/-/en/Raspberry-Pi-SC0510-Zero-2W/dp/B09KLVX4RT>
- [amz-ws2ch]: Amazon.sa, 2-Channel Isolated CAN Bus Expansion HAT (MCP2515 + SN65HVD230). <https://www.amazon.sa/-/en/2-Channel-CAN-HAT-Compatible-SN65HVD230/dp/B08BFZMHJ4>
- [amz-ws-rs485]: Amazon.sa, Waveshare RS485 CAN HAT. <https://amazon.sa/-/en/RS485-CAN-HAT-Long-Distance-Communication/dp/B07DNPFMRW>
- [amz-hvd230]: Amazon.sa, Waveshare SN65HVD230 CAN board. <https://amazon.sa/-/en/Waveshare-SN65HVD230-CAN-Board-Communication/dp/B00KM6XMXO>
- [amz-mcp2515]: Amazon.sa, Comidox MCP2515 + TJA1050 module, 3 pcs. <https://amazon.sa/MCP2515-TJA1050-%D8%A7%D8%B3%D8%AA%D9%82%D8%A8%D8%A7%D9%84-%D9%83%D9%88%D9%85%D9%8A%D8%AF%D9%88%D9%83%D8%B3%D8%8C-%D8%A7%D8%B1%D8%AF%D9%88%D9%8A%D9%86%D9%88/dp/B07J9KZ4L4>
- [amz-buck]: Amazon.sa, DROK 12 V to 5 V 3 A car buck converter (6.3–22 V). <https://www.amazon.sa/-/en/DROK-Converter-Voltage-Regulator-Waterproof/dp/B07P663XJV>

Secondary sources and leads (not primary):

- [cnx-canbed]: CNX Software, CANBed RP2040 (2021-12-15). <https://www.cnx-software.com/2021/12/15/canbed-raspberry-pi-rp2040-board-supports-can-bus-obd-ii-protocol/>
- CNX Software, LilyGO T-2CAN (2025-10-20); its reader comment on TWAI + MCP2515 is a lead only. <https://www.cnx-software.com/2025/10/20/lilygo-t-2can-upgrades-ttgo-t-can485-with-esp32-s3-dual-isolated-can-bus/>
- Kittenlabs, "Extreme Pi Boot Optimization" (2024-09-01), a lead for fast-boot Pi images. <https://kittenlabs.de/blog/2024/09/01/extreme-pi-boot-optimization/>
- can2040 Rust port 0.1.5 (crates.io), not checked. <https://crates.io/crates/can2040>

[idf-twai-c6]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32c6/api-reference/peripherals/twai.html
[idf-twai-c5]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32c5/api-reference/peripherals/twai.html
[idf-twai-s3]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html
[idf-twai-c3]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-reference/peripherals/twai.html
[idf-twai-esp32]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/twai.html
[idf-usj]: https://docs.espressif.com/projects/esp-idf/en/stable/esp32c6/api-guides/usb-serial-jtag-console.html
[idf-17453]: https://github.com/espressif/esp-idf/issues/17453
[c5-ds]: https://documentation.espressif.com/esp32-c5_datasheet_en.html
[c6-ds]: https://documentation.espressif.com/esp32-c6_datasheet_en.html
[esp-toolchain]: https://docs.espressif.com/projects/rust/book/getting-started/toolchain.html
[cr-esphal]: https://crates.io/crates/esp-hal
[docsrs-esphal]: https://docs.rs/crate/esp-hal/latest
[docsrs-twai]: https://docs.rs/esp-hal/latest/esp_hal/twai/index.html
[esphal-readme]: https://github.com/esp-rs/esp-hal
[esphal-cl]: https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-hal/CHANGELOG.md
[esphal-git]: https://github.com/esp-rs/esp-hal/tree/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-hal/src
[esphal-meta]: https://github.com/esp-rs/esp-hal/tree/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-metadata/devices
[esphal-canfd]: https://docs.espressif.com/projects/rust/esp-hal/main/esp32c5/esp_hal/canfd/index.html
[esphal-ap-ex]: https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/examples/wifi/embassy_access_point/src/main.rs
[cr-espradio]: https://crates.io/crates/esp-radio
[espradio-readme]: https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-radio/README.md
[espradio-cl]: https://github.com/esp-rs/esp-hal/blob/4eafe04cc0afff0e1a971beaede14e58aa83632d/esp-radio/CHANGELOG.md
[st-g474]: https://www.st.com/en/microcontrollers-microprocessors/stm32g474re.html
[st-g431]: https://www.st.com/en/microcontrollers-microprocessors/stm32g431cb.html
[st-nucleo-price]: https://estore.st.com/en/nucleo-g474re-cpn.html
[zephyr-weact431]: https://docs.zephyrproject.org/latest/boards/weact/stm32g431_core/doc/index.html
[emb-fdcan]: https://github.com/embassy-rs/embassy/blob/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-stm32/src/can/fdcan.rs
[emb-stm32-cl]: https://github.com/embassy-rs/embassy/blob/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-stm32/CHANGELOG.md
[emb-esphosted]: https://github.com/embassy-rs/embassy/tree/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-net-esp-hosted
[emb-cyw43]: https://github.com/embassy-rs/embassy/blob/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/cyw43/README.md
[emb-usb]: https://github.com/embassy-rs/embassy/tree/6cf84e895f3c70e87dd34df708f8e3fc51c7c5ab/embassy-usb
[rpi-pico2w]: https://www.raspberrypi.com/news/raspberry-pi-pico-2-w-on-sale-now/
[rpi-pico2]: https://www.raspberrypi.com/products/raspberry-pi-pico-2/
[ws-picocanb]: https://www.waveshare.com/Pico-CAN-B.htm
[cr-mcp]: https://crates.io/crates/mcp2517
[rpi-zero2w]: https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/
[rpi-3aplus]: https://www.raspberrypi.com/products/raspberry-pi-3-model-a-plus/
[rpi-price-feb]: https://www.raspberrypi.com/news/more-memory-driven-price-rises/
[rpi-price-oct]: https://www.raspberrypi.com/news/price-increases-for-2gb-raspberry-pi-4-and-raspberry-pi-5/
[rpi-docs-power]: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html
[rpi-docs-config]: https://www.raspberrypi.com/documentation/computers/configuration.html
[rpi-boot]: https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-010196-WP-1-Optimising%20boot%20time%20on%20Raspberry%20Pi%20single-board%20computers.pdf
[rpi-otg]: https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-009276-WP-1-Using%20OTG%20mode%20on%20Raspberry%20Pi%20SBCs.pdf
[rpi-gadget]: https://www.raspberrypi.com/news/usb-gadget-mode-in-raspberry-pi-os-ssh-over-usb/
[rpi-overlays]: https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/README
[linux-mcp251x]: https://github.com/torvalds/linux/blob/master/drivers/net/can/spi/mcp251x.c
[nmcli]: https://networkmanager.dev/docs/api/latest/nmcli.html
[rust-tiers]: https://doc.rust-lang.org/nightly/rustc/platform-support.html
[docsrs-socketcan]: https://docs.rs/socketcan/latest/socketcan/
[cr-socketcan]: https://crates.io/crates/socketcan
[automotive-readme]: https://crates.io/crates/automotive
[cr-automotive]: https://crates.io/crates/automotive
[ws-2ch]: https://www.waveshare.com/2-ch-can-hat.htm
[ws-2chplus]: https://waveshare.com/2-ch-can-hat-plus.htm
[ws-2chplus-wiki]: https://www.waveshare.com/wiki/2-CH_CAN_HAT+
[pihut-2chplus]: https://thepihut.com/products/2-channel-isolated-can-bus-expansion-hat-for-raspberry-pi
[ws-2chfd]: https://www.waveshare.com/2-ch-can-fd-hat.htm
[pihut-2chfd]: https://thepihut.com/products/2-channel-isolated-can-fd-expansion-hat-for-raspberry-pi
[ws-rs485-wiki]: https://www.waveshare.com/wiki/RS485_CAN_HAT
[skp-duo]: https://www.skpang.co.uk/collections/hats/products/pican2-duo-can-bus-board-for-raspberry-pi-2-3
[skp-fdduo]: https://www.skpang.co.uk/products/pican-fd-duo-board-with-real-time-clock-for-raspberry-pi-3
[skp-fdzero]: https://skpang.co.uk/products/pican-fd-zero-for-raspberry-pi-zero
[asl-x2]: https://autosportlabs.com/product/esp32-can-x2-dual-can-bus-automotive-grade-development-board/
[wican-pro-cs]: https://www.crowdsupply.com/meatpi-electronics/wican-pro
[wican-pro-sch]: https://crowdsupply.com/meatpi-electronics/wican-pro/updates/schematics-and-design-features-highlight
[wican-fw]: https://github.com/meatpiHQ/wican-fw
[sf-a0]: https://www.sparkfun.com/macchina-a0-obd-ii-development-module.html
[t2can]: https://github.com/Xinyuan-LilyGO/T-2Can
[lilygo-t2can]: https://lilygo.cc/products/t-2can
[longan]: https://www.longan-labs.cc/can-bus/canbed.html
[seeed-canbed-dual]: https://www.seeedstudio.com/CANBed-DUAL-RP2040-based-Arduino-CAN-Bus-dev-board-2-independent-CAN2-0-CAN-FD-p-5377.html
[freematics]: https://freematics.com/products/freematics-one-plus/
[ti-hvd230]: https://www.ti.com/product/SN65HVD230
[nxp-tja1051]: https://www.nxp.com/products/TJA1051
[nxp-tja1050]: https://www.nxp.com/products/TJA1050
[st-l9637]: https://www.st.com/en/automotive-analog-and-power/l9637.html
[st-l9637-price]: https://estore.st.com/en/e-l9637d-cpn.html
[mikroe-9141]: https://mikroe.com/iso-9141-click
[ti-tpic1021]: https://www.ti.com/document-viewer/TPIC1021A-Q1/datasheet
[ti-loaddump]: https://ti.com/lit/pdf/snoaaa1
[pololu-6f5]: https://www.pololu.com/product/3792
[pololu-28f5]: https://www.pololu.com/product/3782
[cr-isotp]: https://crates.io/search?q=isotp
[can-iso-tp]: https://crates.io/crates/can-iso-tp
[cr-web]: https://crates.io/crates/edge-captive
[w3c-dir]: https://www.w3.org/International/questions/qa-html-dir
[apple-fonts]: https://developer.apple.com/fonts/system-fonts/
[mdn-webserial]: https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API
[ms-usbclasses]: https://learn.microsoft.com/windows-hardware/drivers/usbcon/supported-usb-classes
[obdex-p0]: https://github.com/foerbsnavi/OBDex/blob/9ba1ffa095f3140d9e21b985b322ddea3134bb60/data/generic/P0xxx_enriched.yaml
[ws-c6]: https://www.waveshare.com/esp32-c6-dev-kit-n8.htm
[ws-c5pico]: https://www.waveshare.com/esp32-c5-pico.htm
[hackster-c5]: https://www.hackster.io/news/espressif-s-dual-band-esp32-c5-finally-lands-on-the-15-esp32-c5-devkitc-1-development-board-549233d8db52
[sama]: https://www.sama.gov.sa/en-US/MediaCenter/News/Pages/news-557.aspx
[dc-c6]: https://www.desertcart.com.sa/products/599159305-esp32-c6-risc-v-microcontroller-development-board-integrated-wifi-6
[dc-pizero]: https://www.desertcart.com.sa/products/442913397-raspberry-pi-zero-2-w-a-tiny-computer
[dc-hvd230]: https://www.desertcart.com.sa/products/374941121-noyito-sn65hvd230-can-bus-module-communication-module-can-bus-transceiver
[dc-2chhat]: https://www.desertcart.com.sa/products/733458807-2-channel-isolated-can-bus-expansion-hat-for-raspberry-pi
[dc-obdhousing]: https://www.desertcart.com.cy/products/641247315-obd2-connector-housing-with-board-pcb-obd-ii-diagnostic-plug
[amz-c6]: https://www.amazon.sa/-/en/Waveshare-Microcontroller-Development-Integrated-ESP32-C6-WROOM-1-N8/dp/B0CKTK996T
[amz-s3]: https://www.amazon.sa/-/en/DWEII-ESP32-S3-DevKitC-1-N16R8-Development-Integrates-Functions/dp/B0CC8NYXRG
[amz-pizero]: https://www.amazon.sa/-/en/Raspberry-Pi-SC0510-Zero-2W/dp/B09KLVX4RT
[amz-ws2ch]: https://www.amazon.sa/-/en/2-Channel-CAN-HAT-Compatible-SN65HVD230/dp/B08BFZMHJ4
[amz-ws-rs485]: https://amazon.sa/-/en/RS485-CAN-HAT-Long-Distance-Communication/dp/B07DNPFMRW
[amz-hvd230]: https://amazon.sa/-/en/Waveshare-SN65HVD230-CAN-Board-Communication/dp/B00KM6XMXO
[amz-mcp2515]: https://amazon.sa/MCP2515-TJA1050-%D8%A7%D8%B3%D8%AA%D9%82%D8%A8%D8%A7%D9%84-%D9%83%D9%88%D9%85%D9%8A%D8%AF%D9%88%D9%83%D8%B3%D8%8C-%D8%A7%D8%B1%D8%AF%D9%88%D9%8A%D9%86%D9%88/dp/B07J9KZ4L4
[amz-buck]: https://www.amazon.sa/-/en/DROK-Converter-Voltage-Regulator-Waterproof/dp/B07P663XJV
[cnx-canbed]: https://www.cnx-software.com/2021/12/15/canbed-raspberry-pi-rp2040-board-supports-can-bus-obd-ii-protocol/
