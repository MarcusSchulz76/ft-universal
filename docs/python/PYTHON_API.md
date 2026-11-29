# Python API

## Installation and startup

Run these commands from the project directory with Python 3. The project has used Python 3.13 so far.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m pytest tests/test_dftp_packet.py
```

For tests, install the development dependencies if needed. Use `pip install -e '.[dev]'` if the current `pyproject.toml` provides that extra. DFTP uses PySerial, and legacy Knobloch support uses PyUSB. Keep `.venv`, `*.egg-info/`, `__pycache__/`, and `.pytest_cache/` out of Git.

On a Mac, the serial port is typically `/dev/cu.usbserial-*`. On a Pi, it is typically `/dev/ttyUSB0` or `/dev/ttyACM0`. Check the actual port on your system. The transport waits about two seconds after opening the port to allow for the Nano to reset. Docker is optional. When using it, explicitly configure USB device access and permissions.

## Example

```python
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport
from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface

with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    print(protocol.get_info())
    interface = DftpUniversalInterface(protocol)
    interface.start()
    try:
        print(interface.read_digital(8))
    finally:
        interface.stop()
```

Replace `PORT` with the actual serial port. Use one protocol object per connection. Stop the interface before closing the transport.

## API overview

| DftpProtocol | Return value |
|---|---|
| ping(payload=b'') | bytes |
| get_info() | DftpDeviceInfo |
| write_outputs(outputs) | None |
| exchange(outputs) | int (digital inputs) |
| read_inputs() | int |
| read_analog_x(), read_analog_y() | int (µs) |
| stop_all() | None |
| execute_sequence(sequence, repeats, interval_us) | None |
| stop_sequence() | None |
| sequence_status() | DftpSequenceStatus |

`DftpDeviceInfo` contains the protocol and firmware versions, interface type enum, motor count, input counts, and maximum sequence length. `DftpSequenceStatus` exposes `running` and `executed_steps`.

`DftpUniversalInterface` provides `start()`, `stop()`, `motor(number)`, `set_motor(number, direction)`, `stop_all()`, and `read_digital(number)`. Motor objects provide `forward()`, `backward()`, and `stop()`. The higher-level analog and sensor abstraction and sequence integration still need implementation and documentation work.

## Error handling

The transport uses a read timeout, currently 1 s per read. `_read_exact()` collects partial responses. `_request()` checks the response bit, ID, command, and status. The decoder checks the magic bytes, length, and CRC. A lock covers the entire transaction. Commands that trigger motion are never retried automatically after an ambiguous response. Remaining work includes checking the number of bytes written, enforcing an absolute transaction deadline, handling state after a failed write command, and protecting concurrent lifecycle calls.

The heartbeat thread sends PING every 500 ms. On error, it stores the exception and sets the stop event. `stop()` terminates the thread and attempts STOP_ALL. A connection failure can prevent shutdown. Model programs must propagate errors and disconnect motor power manually if needed.
