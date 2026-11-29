# Dorfmade FT Connect Protocol (DFTP)

**Protocol version:** 1.0  
**Status:** Implemented development milestone — hardware tests documented 2026-11-17; regression tests pending.

DFTP is a binary request/response protocol for controlling classic fischertechnik interfaces through the Dorfmade FT Connect USB adapter. The host application defines output patterns and movements, while the Arduino handles hardware communication and sequence timing locally.

## Serial connection

| Parameter | Value |
| --- | --- |
| Transport | USB serial |
| Baud rate | 115200 |
| Data bits | 8 |
| Parity | None |
| Stop bits | 1 |
| Byte order | Little endian |
| Maximum request payload | 160 bytes |
| Packet inter-byte timeout | 100 ms |

Opening the serial port may reset the Arduino Nano. Allow time for the bootloader to finish before sending requests (the example client waits 2 seconds). Do not mix textual debug output with the binary protocol.

## Packet format

```text
+-------+-------+---------+------------+--------+---------+-------+-------+
| 0xAA  | 0x55  | Command | Request ID | Length | Payload | CRC L | CRC H |
+-------+-------+---------+------------+--------+---------+-------+-------+
| 1 B   | 1 B   | 1 B     | 1 B        | 1 B    | N bytes | 1 B   | 1 B   |
+-------+-------+---------+------------+--------+---------+-------+-------+
```

| Field | Type | Description |
| --- | --- | --- |
| Magic | 2 bytes | Fixed synchronization bytes `AA 55` |
| Command | `uint8` | Command identifier |
| Request ID | `uint8` | Host-selected identifier echoed in the response |
| Length | `uint8` | Number of payload bytes, excluding header and CRC |
| Payload | Byte array | Command-specific data |
| CRC | `uint16` | CRC-16/CCITT-FALSE, low byte first |

Packet size is `7 + Length` bytes. The length field can represent 255 bytes, but the current firmware accepts request payloads of at most 160 bytes. A PING response may contain 161 payload bytes including its status byte.

### CRC

- Algorithm: CRC-16/CCITT-FALSE (CRC-16/IBM-3740)
- Polynomial: `0x1021`
- Initial value: `0xFFFF`
- Input/output reflection: false
- Final XOR: `0x0000`
- Check value for ASCII `123456789`: `0x29B1`
- Covered bytes: Command, Request ID, Length, Payload (not Magic or CRC).

Invalid CRCs and oversized requests are silently discarded by the current parser. Incomplete packets are discarded after a 100 ms inter-byte timeout. The host must handle missing responses with a timeout.

## Responses

Every valid request receives a response, except where a transport failure prevents delivery. Analog requests are answered after the measurement completes.

```text
Response command = Request command | 0x80
Response payload = Status byte + optional response data
```

The request ID is echoed unchanged. Request command IDs range from `0x00` to `0x7F`; response IDs range from `0x80` to `0xFF`. The host should initially use one outstanding request at a time. Do not automatically retry commands with side effects after an ambiguous timeout.

### Status codes

| Value | Name | Meaning |
| --- | --- | --- |
| `0x00` | `OK` | Successful operation |
| `0x01` | `UNKNOWN_COMMAND` | Unsupported command |
| `0x02` | `INVALID_LENGTH` | Incorrect payload length |
| `0x03` | `INVALID_PARAM` | Invalid parameter value |
| `0x04` | `BUSY` | Conflicting operation in progress |
| `0x05` | `TIMEOUT` | Analog measurement timed out |

## Command reference

Response data below excludes the mandatory status byte. `—` denotes an empty payload or empty response data.

| ID | Command | Request payload | Success response data |
| --- | --- | --- | --- |
| `0x01` | `GET_INFO` | — | 9 bytes, see below |
| `0x02` | `PING` | Arbitrary bytes | Echo of request payload |
| `0x10` | `WRITE_OUTPUTS` | `uint8 outputs` | — |
| `0x11` | `READ_INPUTS` | — | `uint8 inputs` |
| `0x12` | `EXCHANGE` | `uint8 outputs` | `uint8 inputs` |
| `0x13` | `STOP_ALL` | — | — |
| `0x14` | `SET_MOTOR` | `uint8 motor,direction, speed`  | — |
| `0x20` | `READ_ANALOG_X` | — | `int32 duration_us` |
| `0x21` | `READ_ANALOG_Y` | — | `int32 duration_us` |
| `0x30` | `EXECUTE_SEQUENCE` | Sequence descriptor | — |
| `0x31` | `STOP_SEQUENCE` | — | — |
| `0x32` | `SEQUENCE_STATUS` | — | `uint8 running`, `uint32 executed_steps` |
| `0x40` | `GET_COUNTER` | TBD | Reserved, not implemented |
| `0x41` | `RESET_COUNTER` | TBD | Reserved, not implemented |

### GET_INFO (`0x01`)

All fields are unsigned single bytes.

| Offset | Field | Current value |
| --- | --- | --- |
| 0 | Protocol major | 1 |
| 1 | Protocol minor | 0 |
| 2 | Firmware major | 1 |
| 3 | Firmware minor | 0 |
| 4 | Interface type | 1 (Universal Interface) |
| 5 | Motor output count | 4 |
| 6 | Digital input count | 8 |
| 7 | Analog input count | 2 |
| 8 | Maximum sequence length | 128 |

Current response data: `01 00 01 00 01 04 08 02 80`.

### Digital I/O (`0x10`–`0x13`)

The output byte represents all four motor output pairs of the Universal Interface. A write replaces the complete output state; it is not a masked update. Digital inputs are returned as a single byte.

`WRITE_OUTPUTS` and `EXCHANGE` are rejected with `BUSY` during an active sequence or analog measurement. `READ_INPUTS` is available during a sequence, but not during analog measurement. The optimized `EXCHANGE` implementation was tested successfully with motor output and digital input E1 after adjusting clock timing. The exact timing requirement remains to be isolated.

`STOP_ALL` stops the sequence and invokes the driver's `stopAll()` method. In the current implementation `STOP_SEQUENCE` does the same thing, including de-energizing all outputs.

### Analog inputs (`0x20`, `0x21`)

These commands measure the EX or EY input and return the raw measurement duration in microseconds as a signed 32-bit integer. Conversion to resistance, temperature or other physical units belongs to the host application.

The response is deferred until measurement completion. Requests are rejected with `BUSY` while another analog measurement or a sequence is active. A failed measurement returns status `TIMEOUT` with the signed measurement result (negative value).

### EXECUTE_SEQUENCE (`0x30`)

The sequence controller executes arbitrary output patterns with a fixed interval. It does not need to know whether the connected model contains a stepper motor, lamps or another actuator.

| Offset | Field | Type | Description |
| --- | --- | --- | --- |
| 0 | Repeat | `uint32` | Number of complete sequence repetitions, at least 1 |
| 4 | Interval | `uint32` | Time between output writes in microseconds, at least 2000 |
| 8 | Sequence length | `uint16` | Number of output bytes, 1–128 |
| 10 | Sequence | `uint8[N]` | Complete output patterns |

Payload length must equal `10 + N`. The current controller copies the sequence into its own buffer. A successful response acknowledges acceptance, not completion. The first step is eligible immediately; subsequent writes are scheduled using `micros()`. Timing is cooperative, not hard real-time.

A new sequence is rejected while a sequence or analog measurement is active. On normal completion the last output pattern remains active and is refreshed until STOP_ALL or watchdog shutdown. Use `STOP_ALL` to de-energize outputs.

#### Example: full-step motor sequence

```python
import struct

phases = bytes([0x05, 0x06, 0x0A, 0x09])
payload = struct.pack('<IIH', 500, 3000, len(phases)) + phases
```

Payload (hex):

```text
F4 01 00 00  B8 0B 00 00  04 00  05 06 0A 09
```

This schedules 2,000 output writes at a nominal 3 ms interval, taking approximately 6 seconds. These patterns are for the tested wiring; other motor wiring may require different patterns. To reverse direction, reverse the phase order, taking the current phase into account when continuity matters.

### SEQUENCE_STATUS (`0x32`)

| Offset | Field | Type | Description |
| --- | --- | --- | --- |
| 0 | Running | `uint8` | 0 = stopped/completed, 1 = running |
| 1 | Executed steps | `uint32` | Number of output writes since the last successful start |

The counter counts output writes, not verified physical motor movement. It resets when a new sequence starts and may wrap after 2^32 writes. The current status does not distinguish normal completion from manual cancellation.

## Python packet encoding

```python
import binascii
import struct


def encode_request(command: int, request_id: int, payload: bytes = b'') -> bytes:
    if not 0 <= command <= 0x7F:
        raise ValueError('Invalid request command')
    if not 0 <= request_id <= 0xFF:
        raise ValueError('Invalid request ID')
    if len(payload) > 160:
        raise ValueError('Payload too large')
    body = bytes([command, request_id, len(payload)]) + payload
    crc = binascii.crc_hqx(body, 0xFFFF)
    return b'\xAA\x55' + body + struct.pack('<H', crc)
```

### Wire example: PING

Request ID `0x01`, payload ASCII `FT`:

- Request: `AA 55 02 01 02 46 54 40 F0`
- Response: `AA 55 82 01 03 00 46 54 E6 DD`

## Command allocation

| Range | Purpose |
| --- | --- |
| `0x00`–`0x0F` | System and identification |
| `0x10`–`0x1F` | Digital I/O |
| `0x20`–`0x2F` | Analog I/O |
| `0x30`–`0x3F` | Sequence control |
| `0x40`–`0x4F` | Counters (planned) |
| `0x50`–`0x7F` | Reserved for future extensions |

## Current limitations and roadmap

- Core commands have been exercised on hardware. An isolated STOP_SEQUENCE test and regression tests after output refresh remain open.
- A 2000 ms firmware communication watchdog is implemented; each CRC-valid packet rearms it. It stops the sequence and clears outputs on expiry, deferring while an analog measurement is active. Host heartbeat uses PING every 500 ms. Firmware refreshes the latest output pattern every 100 ms to keep the historical interface active. Verify watchdog behavior after the refresh change; loss of Arduino power prevents firmware-controlled shutdown.
- Hardware end-stop monitoring and pulse counters are planned, not implemented.
- Cancellation of an in-progress analog measurement requires further driver integration. The current STOP handler calls `stopAll()` and replies `BUSY` to the pending analog request, but does not explicitly cancel the driver's measurement state.
- Serial transmission and hardware access can introduce timing jitter; the interval is not a hard real-time guarantee.
- Centronics and other interface variants are future extensions.

## Architecture

```mermaid
flowchart TD
    A[Python application / Model API] --> B[DFTP host protocol]
    B <-->|USB serial| C[SerialProtocol]
    C --> D[SequenceController]
    C --> E[UniversalInterface]
    D --> E
    E --> F[fischertechnik Universal Interface]
```

The protocol is designed to keep model-specific logic on the host and hardware timing on the microcontroller. See [firmware notes](../firmware/FIRMWARE.md) and [project status](../PROJECT_STATUS.md).

Host API: `DftpPacket.status` exposes the status enum; `DftpPacket.response_data` excludes the status byte. `DftpInterfaceType.UNIVERSAL_INTERFACE = 1`; value 2 for ROBO_CONNECT_BOX exists in the host enum but is not implemented by this firmware.
