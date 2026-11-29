# Architecture

## Layers

```mermaid
flowchart TD
    A[Models: TrafficLight / ToolMachine / Plotter] --> B[DftpUniversalInterface]
    B --> M[Motor / sensor abstractions]
    B --> C[DftpProtocol]
    C --> P[DftpPacket / CRC]
    C --> T[Transport]
    T --> S[DorfmadeSerialTransport]
    S --> F[Arduino: SerialProtocol]
    F --> Q[SequenceController]
    F --> U[UniversalInterface]
    Q --> U
    U --> H[FT Universal Interface 30520]
```

| Layer | Responsibility |
|---|---|
| Models | Workflow, states, geometry, target positions |
| Interface abstraction | Motors, sensors, output byte, lifecycle, heartbeat |
| DftpProtocol | Request/response, lock, status, command data |
| DftpPacket | Binary format, length, CRC, response bit |
| Transport | Byte transfer with interchangeable implementations |
| Arduino | Hardware timing, output refresh, sequences, communication watchdog |

## Design decisions

- Models use composition, as in `TrafficLight(interface)` and `ToolMachine(interface)`.
- Each physical connection has its own protocol instance, request ID counter (1…255, 0, …), and lock. Exactly one request can be outstanding.
- `DftpPacket.payload` retains the original payload. `status` and `response_data` are derived properties.
- The formatter displays valid packet objects. CRC validation occurs before formatting. Log the raw data of invalid packets separately.
- DFTP is the primary development branch. `KnoblochUniversalInterface` remains available as a legacy implementation. Introduce a shared abstraction when needed.
- The firmware refreshes outputs locally so the host heartbeat cannot overwrite autonomous sequences.
- The host controls the model, and the firmware handles time-critical motion. Develop future limit switch handling and analog control around specific models.

## Concurrency

The interface lock protects the local output mask and the associated write. The protocol lock protects the entire transaction, including the request ID. Acquire the interface lock first and the protocol lock second. The heartbeat must avoid writing output patterns. For now, a single owner thread should make lifecycle calls.

The Arduino owns the entire output byte during a sequence. Avoid regular motor commands during a sequence and explicitly resynchronize the local output state after completion, for example by issuing STOP_ALL. Failed writes can leave the host and hardware states out of sync. Error handling and watchdog behavior need further verification before unattended operation.
