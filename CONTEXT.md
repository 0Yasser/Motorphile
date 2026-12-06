# Motorphile

A device that plugs into a car's diagnostic port, asks the car's control units what faults they have logged, and reports them.

## The car

**Control unit**:
One of the car's computers (engine, gearbox, ABS, airbags, body, climate, instruments, …) that can log faults and answer diagnostic requests.
_Avoid_: ECU, module, computer (in prose; "ECU" is fine inside protocol names)

**Supported car**:
A make, model, model year and market that Motorphile is designed and tested to scan.
_Avoid_: target vehicle, compatible car

**Reference car**:
The supported car on which every design choice is proven first.
_Avoid_: test car, main car

## Faults

**Fault code**:
A code a control unit logs when it detects a fault, together with its status (active, pending, stored, permanent, warning lamp requested).
_Avoid_: error, DTC (in prose), trouble code

**Fault snapshot**:
The conditions a control unit recorded with a fault code when it was logged (speed, temperatures, mileage, occurrence count, …).
_Avoid_: freeze frame (that is the standard OBD-II form of it), snapshot record

**Fault description**:
The human-readable meaning of a fault code.
_Avoid_: definition, error message

## Scanning

**Scan**:
One pass that asks every reachable control unit in a supported car for its fault codes and fault snapshots.
_Avoid_: diagnosis, read, check

**Scan level**:
How far a scan reaches. Level 1: the standard OBD-II emissions fault codes every car must report. Level 2: every control unit on the car's diagnostic buses, asked with the standard diagnostic requests. Level 3: everything a dealer tool sees, including control units behind a security gateway or reachable only through proprietary protocols.
_Avoid_: depth, mode (OBD-II already uses "mode" for something else)

**Reference scan**:
A full scan of a supported car made with a known-good commercial scan tool, used to check what Motorphile's scans should find.
_Avoid_: ground truth, baseline scan

**Scan report**:
The result of one scan: every control unit that answered or didn't, and every fault code with its status, fault snapshot and fault description where known.
_Avoid_: log, results, output
