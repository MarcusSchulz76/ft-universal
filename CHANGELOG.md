# Changelog

## Unreleased – development snapshot, 17 November 2026

- DFTP 1.0 adds a packet codec with CRC and status and response properties. The formatter now uses packet objects.
- Added the complete Python protocol implementation with serialized request/response transactions and per-instance request IDs.
- DeviceInfo and SequenceStatus are dataclasses. InterfaceType is an IntEnum.
- Optimized EXCHANGE with adjusted clock timing and verified it on hardware.
- Added the firmware watchdog and autonomous SequenceController. Tested 400 steps in each direction successfully.
- Automatic output refresh every 100 ms keeps lamps on when their output pattern is static.
- Added DftpUniversalInterface with a motor abstraction, heartbeat, and lifecycle management. Knobloch support remains a legacy branch.
- Added the first two models, the traffic light and tool machine, with photos and pin assignments.

This document establishes no Git tags or published versions. Use Git history to fill in earlier changes as needed.
