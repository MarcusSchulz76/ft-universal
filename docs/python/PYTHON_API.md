# Python API

## Overview

The project provides two distinct ways to communicate with fischertechnik hardware:

- **DFTP / Arduino:** `DorfmadeSerialTransport` → `DftpProtocol` → `DftpUniversalInterface`. The Arduino handles the timing-sensitive control of the Universal Interface.
- **Knobloch / USB (legacy):** `KnoblochUsbTransport` → `KnoblochProtocol` → `KnoblochUniversalInterface` for the Robo Interface or Robo Connect Box.

Both transport implementations follow the `Transport` abstraction, which defines `open()`, `close()`, `write(data)`, and `read(size)`. The protocols are **not interchangeable**: DFTP uses the serial transport, while Knobloch uses USB.

## Installation and connection

From the full project root, using Python 3 (Python 3.13 has been used during development):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

The editable installation requires the packaging configuration in the full repository. DFTP uses `pyserial`; the Knobloch transport uses `pyusb`. Install the project's development dependencies before running tests. Check your actual serial device path (for example, `/dev/cu.usbserial-*` on macOS, or `/dev/ttyUSB0` and `/dev/ttyACM0` on Raspberry Pi).

`DorfmadeSerialTransport(port, baudrate=115200)` opens the serial connection with a one-second read timeout and a one-second write timeout. It waits two seconds for a possible Arduino reset and clears the input buffer. Both concrete transports support context-manager usage.

## Getting started with DFTP

```python
from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.sensor.analog_channel import AnalogChannel
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport

PORT = "/dev/cu.usbserial-140"  # Replace with your actual device path

with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    print(protocol.get_info())

    interface = DftpUniversalInterface(protocol)
    interface.start()
    try:
        print("I1:", interface.read_digital(1))
        print("EX (raw):", interface.read_analog(AnalogChannel.EX))
        interface.motor(1).forward(50)
        # Operate moving mechanisms only under appropriate supervision.
    finally:
        interface.stop()
```

`start()` sends PING and STOP_ALL, then starts a heartbeat thread that sends PING approximately every 500 ms. `stop()` stops the thread and attempts STOP_ALL. A connection error may prevent an emergency stop; disconnect motor power separately when necessary. Do not call `start()` again while the interface is running.

## `DftpProtocol` — low-level API

| Method | Return value / behavior |
|---|---|
| `ping(payload=b"")` | Returns response payload as `bytes` |
| `get_info()` | Returns `DftpDeviceInfo` containing protocol/firmware versions, interface type, and hardware capacities |
| `write_outputs(outputs)` | Writes an output byte (`0…255`); no response payload |
| `exchange(outputs)` | Writes an output byte and returns the digital input byte as `int` |
| `read_inputs()` | Returns the digital input bitmask as `int` |
| `read_analog_x()` / `read_analog_y()` | Returns a signed 32-bit raw reading (`int`); earlier documentation describes this as µs |
| `set_motor(motor, direction, speed=100)` | Motor `1…4`; direction `0=STOP`, `1=FORWARD`, `2=BACKWARD`; permitted speeds: `0, 25, 50, 75, 100` |
| `execute_sequence(sequence, repeats, interval_us)` | Sequence of 1–128 bytes; repetitions `1…0xFFFFFFFF`; minimum interval `2000` µs |
| `sequence_status()` | Returns `DftpSequenceStatus` with `running` and `executed_steps` |
| `stop_sequence()` | Stops the sequence controller |
| `stop_all()` | Sends STOP_ALL |

`DftpProtocol` manages request IDs and locks each complete request/response transaction. `DftpPacket` encodes and decodes packets; responses are validated for response flag, request ID, command, status, and CRC. **Motion commands are not automatically retried after an ambiguous response.**

## `DftpUniversalInterface` — high-level API

| Method | Return value / behavior |
|---|---|
| `start()` / `stop()` | Initialize the interface, or stop the heartbeat and motors |
| `motor(number)` | Returns a `Motor` for M1–M4 (`1…4`) |
| `set_motor(number, direction, speed=100)` | Controls a motor using one of the supported speed levels |
| `stop_all()` | Stops all motors |
| `read_digital(number)` | Returns `bool` for digital input `1…8` |
| `read_analog(channel)` | Returns a raw `int` for `AnalogChannel.EX` or `AnalogChannel.EY` |
| `execute_sequence(sequence, repeat=1, interval_us=2500)` | Starts a sequence; note **`repeat`** here versus **`repeats`** at protocol level |
| `sequence_status()` | Returns `DftpSequenceStatus` |
| `stop_sequence()` | Stops the sequence controller |

The analog channel enumeration uses `AnalogChannel.EX = 1` and `AnalogChannel.EY = 2`. Analog values are **raw measurements**; converting them to physical quantities requires sensor-specific calibration.

### Motor and sensor classes

- `Motor.forward(speed=100)`, `backward(speed=100)`, `stop()`, and `get_direction()`; `MotorDirection` defines `STOP`, `FORWARD`, and `BACKWARD`.
- `DigitalInput(interface, number).read()` delegates to `interface.read_digital(number)`.
- `AnalogInput(interface, channel).read()` delegates to `interface.read_analog(channel)`.
- `TemperatureSensor(analog_input, r0=1500.0, beta=3900.0, t0=25.0)` provides `read_raw()`, `read_resistance()`, and `read()` in °C. **Experimental:** its resistance conversion (`raw * 5000 / 1023`) is explicitly a provisional assumption, not calibrated temperature measurement.

Example digital input:

```python
from fischertechnik.sensor.digital_input import DigitalInput

sensor = DigitalInput(interface, 1)
print(sensor.read())
```

The DFTP interface currently has **no** `interface.digital()` or `interface.analog()` factory methods. Those belong to the separate legacy `KnoblochUniversalInterface`.

## Sequence controller

```python
import time

phases = bytes([0x05, 0x06, 0x0A, 0x09])
interface.execute_sequence(phases, repeat=100, interval_us=2500)

while interface.sequence_status().running:
    time.sleep(0.1)

interface.stop_all()
```

Use these phases only with a suitably wired stepper motor. The interface must already be started. Avoid issuing competing motor commands while a sequence runs. `scripts/dftp_sequence_demo.py` instead calls the low-level method `protocol.execute_sequence(..., repeats=..., interval_us=...)`.

## Legacy Knobloch USB support

`KnoblochUsbTransport(DeviceType.ROBO_CONNECT_BOX)` and `DeviceType.ROBO_INTERFACE` open USB devices with vendor ID `0x146A` and product IDs `0x0004` and `0x0001`, respectively. `KnoblochProtocol` provides `exchange(outputs=0)` and `stop_all()`. `KnoblochUniversalInterface` exposes `start()`, `stop()`, `motor()`, `analog()`, `digital()`, `set_motor()`, `stop_all()`, `read_digital()`, `read_analog()`, and `set_outputs()`.

The legacy implementation uses a different protocol and has different runtime behavior. Do not assume that DFTP examples or wiring can be transferred unchanged.

## Models and examples

The supplied archive contains `TrafficLight`, `ToolMachine`, `AerialRotor`, and `TowerOfHanoi` under `fischertechnik.models`. Each accepts a `DftpUniversalInterface` instance. Their `models/*/main.py` programs show startup using the serial transport, protocol, and interface. The `scripts/` directory also contains DFTP examples for PING/motors, PWM/analog measurements, sequences, and EX/EY calibration.

`TowerOfHanoi` currently provides methods including `initialize()`, `teach_in()`, movement operations, `save_position()`, and `run()`. This is a **model application under development**, not a finalized general-purpose positioning API.

## Error handling and limitations

- The serial transport currently uses one-second read and write timeouts. `_read_exact()` accumulates partial responses until the expected number of bytes is received.
- The protocol validates the request ID, command, status, and CRC. A failed write operation may leave the host and hardware in inconsistent states.
- The heartbeat thread records connection errors. Concurrent calls to lifecycle methods (`start()` / `stop()`) are not explicitly protected.
- In the archive reviewed, `DftpUniversalInterface` contains **two definitions of `_check_running()`**: one nested inside `stop()` and one class-level method. The nested function is not the active method. Verify your latest local version before removing anything.
- `TemperatureSensor` uses a provisional resistance conversion.
- Before unattended operation, test emergency stops, travel limits, watchdog behavior, and error scenarios on the actual hardware.

## Documentation verification status

This version replaces outdated statements that the analog/sensor abstraction and sequence integration have yet to be implemented: these APIs are present in the supplied source. Installation and test configuration in the **complete repository**, and the behavior of each method on real hardware, still require verification.
