---
status: accepted
---

# ESP32-C6 with two TJA1051T/3 transceivers, classic CAN only

Motorphile v1 runs on an Espressif ESP32-C6-DevKitC-1 (N8, 8 MB flash). Two TJA1051T/3 transceiver modules connect its two on-chip CAN controllers to HS-CAN (pins 6/14, 500 kbit/s) and Ford MS-CAN (pins 3/11, 125 kbit/s), so both buses are read at the same time. Power comes from pin 16 through a fuse, an SMBJ33A TVS diode, reverse-polarity protection and a 65 V-input Pololu D45V5F5 regulator feeding 5 V to the board.

We chose it over a Raspberry Pi Zero 2 W with a CAN HAT and over the ready-made ESP32-CAN-X2 for three reasons:
- it is ready to scan about a second after being plugged in, and can be unplugged at any time;
- it is the cheapest, and sleeps far below the car's key-off budget;
- the C6's CAN controller doesn't have the listen-only erratum of the ESP32, S3 and C3, which matters for a tool that must never disturb the bus.

The TJA1051T/3 tolerates ±58 V on the bus pins, where the common SN65HVD230 module tolerates only −4 to +16 V.

Decided on "Choose the board, CAN parts and language" (#14), from `docs/research/boards-and-can-parts.md` and `docs/research/power-from-obd.md`.

## Consequences

- **No CAN FD in v1.** The C6's controllers treat FD frames as errors. If the December bench check finds CAN FD at the 2025 Elantra's port, this ADR is revisited; the ESP32-C5 is the upgrade path.
- **K-line later, only if needed.** Room is left for an L9637 K-line transceiver, bought only if the January bench check shows that the 2015 Elantra's body units answer on pin 7.
- **USB to the laptop is a serial port.** The laptop reads the scan report over the device's Wi-Fi, like the phone; USB is for flashing and a text/JSON dump.
- **Firmware sleeps, and never transmits on CAN unless a scan is started.** Bus traffic wakes the car's control units.
