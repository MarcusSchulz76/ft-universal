<p align="center">
  <img src="assets/ft-universal-logo.png" alt="ft-universal logo" width="800px">
</p>

# Dorfmade FT Connect

**1985 meets 2026** · Development snapshot, 17 November 2026 · DFTP 1.0

USB adapter and Python library for classic fischertechnik Computing models. An Arduino Nano controls the Universal Interface 30520 and handles time-critical hardware operations. Model programs run on a Mac or Raspberry Pi. Docker is optional.

![Dorfmade FT Connect](docs/images/connect-box.jpg)

## Getting started

- [Project status and test results](docs/PROJECT_STATUS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Hardware](docs/hardware/DORFMADE_FT_CONNECT.md) and [pinout](docs/hardware/PINOUT.md)
- [Firmware](docs/firmware/FIRMWARE.md)
- [DFTP 1.0 – normative protocol specification](docs/protocol/DFTP.md)
- [Python API and installation](docs/python/PYTHON_API.md)
- Models include the [traffic light](docs/models/TRAFFIC_LIGHT.md) and [tool machine](docs/models/TOOL_MACHINE.md).
- [Roadmap](docs/ROADMAP.md) and [changelog](CHANGELOG.md)

## Safety and project scope

This hobby project is intended for low-voltage models and has no safety certification. Operate mechanical models only under supervision. Check the limit switches and directions of rotation before automatic operation. Motion timeouts are still pending. Provide a way to disconnect motor power immediately.

This documentation covers an unreleased development milestone. The firmware after the output refresh rework and the complete Python source tree were unavailable as files when the documentation was written. Confirmed changes come from hardware tests and the development history.
