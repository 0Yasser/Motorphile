# Bench tools

Host-side Python scripts for the work on the cars in the research notes: the steps in "What work on the cars must settle" ([Hyundai note](../../docs/research/hyundai-elantra-diagnostics.md)) and "Open questions for work on the cars" ([Ford note](../../docs/research/ford-diagnostics.md)), with the gear from the [bench-gear note](../../docs/research/bench-gear.md).

They are bench tools for a laptop, **not firmware**: the firmware toolchain isn't chosen yet. They run on Windows, Linux and macOS through [python-can](https://python-can.readthedocs.io/en/stable/).

| File | What it does |
|---|---|
| `silent_test.py` | On the bench: proves an adapter sends no acknowledgement in silent mode, and records it as silent-proven |
| `listen.py` | On the car: logs one or two CAN pairs listen-only, prints a live summary, confirms the bit rate |
| `obd2.py` | On the car: the standard OBD-II read (level 1), or a log of the engine speed to go with a sound recording |
| `sweep.py` | On the car: one harmless read per request ID; which control units answer |
| `dtcs.py` | On the car: each control unit's fault codes, KWP2000 `18` or UDS `19 02` |
| `allowlist.py` | The safety core: the only path to transmit, and the read-only request allowlist |
| `bus.py` | Opens an adapter listen-only or normal on `socketcan`, `gs_usb`, `slcan` or `virtual` |
| `isotp.py`, `privacy.py`, `state.py`, `session.py` | ISO-TP client, VIN masking and capture folder, local state, shared options |
| `tests/` | pytest, no hardware: python-can's `virtual` bus and fake control units |

## Install

```bash
python -m venv .venv                     # .venv/ is git-ignored
.venv/bin/python -m pip install -r tools/bench/requirements.txt     # Windows: .venv\Scripts\python
.venv/bin/python -m pytest tools/bench/tests                        # dry run, no hardware
```

Python 3.11 or later. Pick the interface with `--interface`, `--channel` and `--bitrate`:

| Interface | OS | `--channel` | Notes |
|---|---|---|---|
| `socketcan` | Linux | `can0` | The kernel sets bit rate and mode with `ip link`; the tools read them back and refuse a mismatch. Best choice on Linux (candleLight firmware appears as `can0` through the kernel's gs_usb driver). |
| `gs_usb` | Windows, macOS, Linux | `0`, `1` (device index) | candleLight firmware through libusb. python-can's docs: "a pyusb backend driver library such as libusb must be installed", and on Windows "a tool such as Zadig can be used to set the USB device driver to libusbK" ([python-can gs_usb][pc-gsusb]). Classic CAN only. |
| `slcan` | all | `COM5`, `/dev/ttyACM0`, `/dev/tty.usbmodem…` | CANable slcan firmware. Silent mode is `M1` on the CANable 2.0 firmware; python-can's own `listen_only` sends `L` instead ([bench-gear note](../../docs/research/bench-gear.md)). Pick with `--slcan-silent M1` or `L`; the test proves which one works. Reports no error frames. |
| `virtual` | all | any name | python-can's in-process bus, for trying the scripts without hardware. Never proven silent. |

## Safety rules

These come from CLAUDE.md rule 3, the bench-gear note's "Safety on a parked car" and `docs/research/safe-scanning.md`. The scripts enforce what they can. The rest is on you.

- **Parked and stationary only.** Engine off with the key on, or idling only where a car note asks for it. Handbrake on. Never on a moving car. The exception for the engine is `obd2.py --engine-log`, which records it running: it checks the vehicle speed itself, and stops if the car moves.
- **Read-only allowlist.** Every frame goes through `allowlist.GatedBus.send`, which refuses anything not on the list before it reaches the bus. There's no flag to widen the list: a new request means a change to `allowlist.py`, reviewed in a pull request. The list allows:
  - OBD-II modes `01`, `03`, `07`, `0A` and `09`. The VIN (`09 02`) is always masked.
  - UDS: `22` with the DIDs `F100`, `F186`, `F187`, `F18A`, `F18C`, `F190` (VIN, masked), `F191`, `F194` and `F195`; `19` sub-functions `01`, `02`, `04`, `06` and `0A`; `3E 00` / `3E 80`; `10 01` (default session only: no extended or programming session).
  - KWP2000: `1A 80`–`9F` (`90` is the VIN, masked), `21`, `18` and `3E`.
  - Frames: only single-frame requests and flow control, on 11-bit IDs `0x700`–`0x7FF`. The functional ID `0x7DF` carries standard OBD-II requests only (never `3E 80` or any UDS/KWP2000 request).
  - Never on IDs that carry normal traffic on a supported car (`NEVER_TRANSMIT_IDS` in `allowlist.py`): `0x7C0` on the 2015 Elantra. The sweep skips them.
  - Everything else is refused, including `04`, `10 02`, `11`, `14`, `27`, `28`, `2E`, `2F`, `31`, `34`–`37`, `3D`, `85` and the KWP2000 equivalents. `tests/test_allowlist.py` checks every one.
- **Silent mode proven on the bench first.** `listen.py` refuses an adapter that `silent_test.py` hasn't proven silent.
- **Never transmit at an unconfirmed bit rate.** `obd2.py`, `sweep.py` and `dtcs.py` refuse unless `listen.py` logged clean traffic at that bit rate on that adapter in the last two hours, or you pass `--bitrate-confirmed <same rate>`. They also listen for 2 s before the first request, and abort on any error frame before sending anything.
- **Never send on an ID that is in use.** The sweep skips IDs, and response IDs, that carried traffic in that 2 s listen, and the response IDs of units that already answered.
- **Paced and stoppable.** At least 50 ms between requests (`--gap`). The tools stop at the first error frame, and on Ctrl-C.
- **Stop at the first sign of trouble on the dash** (warning lights, chimes).
- **Termination off** on the adapters at the car: the car's bus is already terminated.
- **Laptop on battery**, not on an inverter charger, with a non-isolated adapter.
- **Captures stay private** (CLAUDE.md rule 2). Everything is written to `captures/private/`, which is git-ignored, and the tools refuse a folder that git would pick up. Response bytes are stored only with `--keep-payloads`, and VIN-shaped strings are masked even then. Nothing from `captures/private/` goes in a commit, a pull request or a ticket.

## Wiring

**Bench, for `silent_test.py` (no car):** join adapter A and B CAN-H to CAN-H, CAN-L to CAN-L, GND to GND. Switch both on-board 120 Ω terminators on. With both unpowered, a meter across H and L reads about 60 Ω. Nothing else goes on the wires.

**Car, through a male OBD-II pigtail into lever connectors** ([bench-gear note](../../docs/research/bench-gear.md)). Ring the pigtail out with the meter first: open-wire pigtails share no colour code.

| OBD pin | Signal | Goes to |
|---|---|---|
| 6 | HS-CAN high | adapter A CAN-H |
| 14 | HS-CAN low | adapter A CAN-L |
| 3 | MS-CAN high (Ford) | adapter B CAN-H |
| 11 | MS-CAN low (Ford) | adapter B CAN-L |
| 5 | signal ground | adapter A GND and adapter B GND |
| 16 | battery +12 V | **insulate, leave unconnected**; never near the adapters' 5 V terminal |
| 4, 7, others | chassis ground, K-line, manufacturer pins | insulate |

Both adapters' terminators go **off**. On the Hyundais, leave adapter B unconnected until a measurement shows a CAN pair on 3/11 or another manufacturer pin.

## The order

Always in this order: `silent_test` → `listen` → `obd2` → `sweep` → `dtcs`.

### 1. `silent_test.py`: on the bench, for each adapter that will listen

Adapter A transmits and adapter B is the one being proven. The test runs three steps:

1. **Control.** B is in normal mode. A sends 3 frames, and B must receive them all.
2. **Silent.** B is set silent and A sends 3 frames. With nobody to acknowledge them, A gets acknowledgement errors and keeps retrying. B passes on none of them: A's error flag starts right after the empty ACK slot, so B sees a form error and drops the frame.
3. **Control again.** B is back in normal mode. A's frames from step 2 now go through late, and 3 new frames must arrive.

The verdict:

- **PASS** needs steps 1 and 3 to work, B to pass on nothing in step 2, and A to be seen failing to get an acknowledgement in step 2. That shows as ACK errors from A, or as step 2's frames arriving late. B is then recorded as silent-proven in `tools/bench/.bench-state.json` (git-ignored). The record is keyed by interface, channel, USB serial number and silent method.
- **FAIL** deletes any earlier record.
- **INCONCLUSIVE** records nothing.

A two-adapter bench can't show B *receiving* while silent: with no acknowledgement there is no valid frame to receive. `listen.py` shows that at the car.

The bench-gear note expects B to "still receive" in step 2. The test is built on the stricter reading of CAN error signalling above: a frame B passes on in step 2 counts as a FAIL. If real adapters behave otherwise, the test says FAIL or INCONCLUSIVE; it never says PASS.

Run it once per bit rate you'll listen at, and swap A and B to prove the other adapter too:

```bash
# Windows: A = candleLight (gs_usb device 0), B = CANable 2.0 slcan firmware on COM5
python tools/bench/silent_test.py --interface gs_usb --a-channel 0 --b-interface slcan --b-channel COM5 --bitrate 500000

# Linux: both on socketcan. A with error reporting, so its ACK errors show:
sudo ip link set can0 type can bitrate 500000 berr-reporting on && sudo ip link set can0 up
python tools/bench/silent_test.py --interface socketcan --a-channel can0 --b-channel can1 --bitrate 500000
#   the test prints the `ip link` command for B's mode at each step and waits for Enter
```

Then switch both terminators **off** before going to the car.

### 2. `listen.py`: at the car, listen-only, each pair, every time

The key goes on, engine off. Each adapter is opened silent: by `ip link … listen-only on` on socketcan (checked), by the gs_usb listen-only flag (refused if the firmware doesn't offer it), or by the proven slcan command. Every frame is logged to `captures/private/<time>-<label>.log` (candump `-L` style, with the label in place of the interface name). Once a second it prints frames per second, distinct IDs, CAN FD frames and error frames.

Clean traffic with no error frames (at least 20 frames) **confirms the bit rate** for that adapter. Error frames or no traffic confirm nothing: try the next likely rate, still listen-only (Hyundai: 500k, then 250k).

```bash
# Linux, Ford HS-CAN and MS-CAN at once
sudo ip link set can0 type can bitrate 500000 listen-only on berr-reporting on && sudo ip link set can0 up
sudo ip link set can1 type can bitrate 125000 listen-only on berr-reporting on && sudo ip link set can1 up
python tools/bench/listen.py --interface socketcan --channel can0 --bitrate 500000 --label hs \
                                                   --channel can1 --bitrate 125000 --label ms --duration 60

# Windows, one gs_usb adapter on 6/14
python tools/bench/listen.py --interface gs_usb --channel 0 --bitrate 500000 --label hs --duration 60
```

CAN FD (2025 Elantra): socketcan logs FD frames if the adapter runs FD firmware and the interface is set up with `fd on dbitrate 2000000`. slcan logs them with `--data-bitrate 2000000` on CANable 2.0 FD firmware. On a classic-only adapter, FD frames show as error frames or not at all, so they confirm nothing.

### 3. `obd2.py`: the standard OBD-II read

Asks every unit that takes part in OBD-II at once, on `7DF`: supported live data (`01 00`, then `01 20` and so on), warning lamp and code count (`01 01`), then stored, pending and permanent emissions codes (`03`, `07`, `0A`). Only on the pair on pins 6 and 14. A unit that doesn't support a request stays silent on `7DF`, so silence is shown as "no answer", never as "none". It sends nothing if another scan tool is already talking on the OBD-II IDs, and nothing after `01 00` if no unit answers that.

```bash
# socketcan: the interface must leave listen-only first (this is the first tool that transmits)
sudo ip link set can0 down && sudo ip link set can0 type can bitrate 500000 listen-only off berr-reporting on && sudo ip link set can0 up
python tools/bench/obd2.py --interface socketcan --channel can0 --bitrate 500000 --label hs
```

Output: a summary on stdout, and `captures/private/<time>-<label>-level1.json`.

**Engine log, to go with a sound recording.** `--engine-log 60` asks the engine unit (`7E0`) for the engine speed for 60 s instead, and writes `captures/private/<time>-<label>-engine.csv` with the clock time, engine speed and coolant temperature.

- Use it only after steps 2 to 5 ran clean on this car with the engine off.
- Park outdoors, handbrake on, gearbox in park or neutral, and keep hands and phone clear of the belts and fan.
- Start the log, start recording on the phone, then blip the throttle once. The jump shows in the sound and in the log, so the two can be lined up. On a cold start the start itself is the marker: don't rev a cold engine.
- It logs nothing until the engine unit reports a vehicle speed of 0, and stops if that changes, if the engine unit goes quiet for 5 s, or at an error frame. If starting the engine stops the log, start the log again with the engine running.
- Sound recordings from a real car go in `captures/private/` too, never in the repository.

```bash
python tools/bench/obd2.py --interface socketcan --channel can0 --bitrate 500000 --label warm-idle --engine-log 60
```

### 4. `sweep.py`: one harmless read per request ID

By default, `22 F1 00` (UDS ReadDataByIdentifier, Hyundai software ID) goes to each ID from `0x700` to `0x7EF`, skipping `0x7DF`. The tool waits up to 150 ms for a response on the ID + 8. A negative response still shows the unit is there. For KWP2000 units (2015 Elantra) add `--request "1A 87"` or `--request "21 01"`. For the Ford's full range, add `--end 0x7F7`. `--dry-run` prints the plan without opening the bus.

```bash
# socketcan: out of listen-only, as in step 3
python tools/bench/sweep.py --interface socketcan --channel can0 --bitrate 500000 --label hs
```

Output: a table on stdout, and `captures/private/<time>-<label>-sweep.json` with every ID, its result, the NRC, the response length, any other diagnostic IDs seen, and the skipped IDs with a reason.

### 5. `dtcs.py`: fault codes, unit by unit

Each unit is asked KWP2000 `18 02 FF 00` first, because the 2015 Elantra's units speak KWP2000. If a unit doesn't answer, or refuses in a way that means "not this request" (NRC `0x10` to `0x13`, `0x31`, `0x7E`, `0x7F`, `0x80`), it is asked UDS `19 02 FF`. Any other refusal (busy, conditions not correct, access denied) is recorded, and the unit is left alone. `--first uds` turns the order round, for newer cars.

An empty answer to `18 02 FF 00` doesn't prove there are no faults. SSF 14230-3 spells "all codes" `FF FF`, and reads `FF 00` as one specific code. So the tool then asks `18 02 FF FF` too, if the allowlist has it, and prints a note if that wasn't answered.

Codes are printed as SAE J2012 codes (P/C/B/U and four characters), with the UDS failure-type byte in hex and the status bits decoded. A refusal or silence is never shown as "no faults". There are no fault descriptions: that's a separate decision.

```bash
python tools/bench/dtcs.py --interface socketcan --channel can0 --bitrate 500000 --label hs \
    --from-sweep captures/private/20261206-201500-hs-sweep.json
python tools/bench/dtcs.py --interface gs_usb --channel 0 --bitrate 500000 --ids 0x7E0 0x7D1 0x7D4
```

## What goes on the ticket afterwards

Facts only, typed by hand. Never attach files from `captures/private/`.

- The car as make, model, model year and market (e.g. "2012 Ford Fusion, GCC"). No VIN, plate, location, odometer or owner.
- Which DLC pins are fitted, their idle voltages, and the resistance across each pair if it was measured.
- For each pair: the confirmed bit rate, traffic yes/no, roughly how many distinct IDs, CAN FD frames yes/no, and any error frames.
- Sweep: the request used, and every request → response ID pair that answered, positive or negative with its NRC.
- Level 1: which units answered on `7DF`, how much live data each supports, and which of `03`, `07` and `0A` each answered.
- For each unit: which fault-code service it accepts (`19 02`, `18`, or neither with its NRC), for `18` which spelling of "all codes" (`FF 00`, `FF FF` or both), 2- or 3-byte codes, and the status availability mask.
- No response bytes, no software or serial numbers, no fault-code lists from the car.
- Which adapter, firmware and silent method passed `silent_test.py`.

## Limits

- **Not covered:** the OBD-II freeze frame (mode `02`, not on the allowlist), K-line, and 29-bit diagnostic IDs (refused by the allowlist for now).
- **Untested without hardware:** the slcan and gs_usb openers are tested against fakes that behave like python-can 4.6.1 and gs-usb 0.3.1. Only `silent_test.py` on the bench shows what real firmware does.

[pc-gsusb]: https://python-can.readthedocs.io/en/stable/interfaces/gs_usb.html
