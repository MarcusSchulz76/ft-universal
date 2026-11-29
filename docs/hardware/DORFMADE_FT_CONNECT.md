# Hardware – Dorfmade FT Connect

The adapter connects the classic Universal Interface 30520 to a modern computer while retaining its original motor and sensor connections.

![Prototype in its enclosure](../images/prototype.jpg)

## Construction

- Arduino Nano with ATmega328P, 5 V logic, and USB serial.
- 50 × 50 mm perfboard, two 11-pin headers with one pair unused, and the original FT connector or cable.
- Use the original motor power supply at the Universal Interface. USB powers only the Nano. See the [pinout](PINOUT.md) for the ground reference.
- The 3D-printed enclosure was originally designed at 70 × 65 × 32 mm, with 2 mm walls, a 3 mm base and lid, and M3 threaded inserts. The current development versions are lid V5 and base V6. Check the dimensions against the CAD files before building.

## Hardware compatibility

| Interface | Part number | Status |
|---|---|---|
| Universal Interface | 30520 | Tested successfully |
| Centronics Interface | 30566 | Digital operation tested successfully |

### Centronics Interface (30566)

The tool machine (`ToolMachine`) ran successfully on the Centronics Interface using the existing firmware and Python implementation.

The following functions passed testing.

- [x] M1 motor control (turntable)
- [x] M2 motor control (both directions)
- [x] Digital inputs E3, E4, and E5
- [x] Automatic output refresh
- [x] Complete sensor-based work cycle

The following tests are pending.

- [ ] Analog inputs EX and EY
- [ ] Autonomous stepper motor sequences
- [ ] Watchdog and safety shutdown

Dorfmade FT Connect therefore supports two vintage fischertechnik interfaces with the same firmware and Python library.

## Hardware behavior

The input and output registers share the CLOCK line. LOAD_OUT latches the complete output pattern, and LOAD_IN latches the digital inputs. The firmware inverts DATA_IN. EX/EY use the same data line, so analog measurements and other register operations must run separately.

The outputs require periodic refreshes. Lamps go out after a short time without refresh, about half a second in testing. The exact electrical trigger mechanism and required minimum pulse widths still need to be fully characterized.

## Build and safety

The pin assignments were tested successfully on the prototype. A complete schematic with a connector view and wiring details is in preparation.
