# Dorfmade FT Connect – Interface Monitor

Local NiceGUI diagnostic interface for DFTP 1.1 / firmware 1.1. No firmware changes are required. This is a standalone monitor module for integration into the existing `ft-universal` repository, not a patch to an existing monitor implementation.

## Installation

Copy `ft_monitor.py` into the repository root (or into `scripts/`). In the existing project virtual environment:

```bash
python -m pip install -e .
python -m pip install 'nicegui>=3,<4'
python ft_monitor.py --simulate
```

Open <http://127.0.0.1:8080>, then click **Connect**. Simulation requires no serial interface or project library. Toggle E1–E8 and adjust the analog sliders to exercise the display. Motor indicators represent requested states only.

For hardware, close other programs using the serial port and run:

```bash
python ft_monitor.py --port /dev/cu.usbserial-XXXX
```

Replace the device path with the actual port, or enter it in the GUI. If installed under `scripts/`, use `python scripts/ft_monitor.py` instead. The server binds only to localhost; do not expose it to the network without a separate security design.

## Features

- Explicit connection/disconnection, firmware and protocol information
- Four individual motors with timed jog, continuous forward/backward, stop, and 25/50/75/100% duty cycle
- STOP ALL; live E1–E8; EX/EY in microseconds and independent min/max capture
- Simulation, exclusive serial connection ownership, serialized I/O
- Sensor polling every 250 ms nominally; valid DFTP requests also refresh the firmware watchdog

Single arrows jog for 50, 100 (default), 200 or 500 ms; double arrows run continuously until stopped. Jog stops only the selected motor. Duration is approximate, not a measured displacement. The serial controller is locked during the brief pulse; other controls including software STOP ALL cannot interrupt an in-progress jog. Speed changes are applied when a direction button is pressed. Min/max capture is reset on connection or on request. No independent heartbeat runs in the background. A browser JavaScript round trip is required before each sensor poll. Serial errors close the session and attempt STOP_ALL; disconnect and server shutdown also attempt STOP_ALL. The hardware watchdog remains a fallback, not a guaranteed emergency stop. Never leave a powered model unattended. Use a free-running motor for the initial test and keep the physical motor power switch accessible. Motor commands are not automatically retried.

The monitor uses the existing `DftpProtocol` rather than `DftpUniversalInterface` deliberately: a separate Python heartbeat thread would continue refreshing the watchdog even when the GUI stops working. Do not run the monitor alongside a model program on the same port.

## Verification

```bash
python -m unittest -v test_ft_monitor
```

The included tests cover the simulated controller, individual motor commands, STOP_ALL, validation, exclusive ownership, sensor readings, disconnect and communication failure. The GUI itself and the actual serial hardware still need a local smoke test. In particular, test browser closure, USB loss, watchdog shutdown, all motor directions and PWM/analog timing before operating a model. A delayed network disconnect or blocked serial I/O can delay a software stop. The firmware's safe analog-abort behavior remains an open issue.

## Next steps

Optional additions: serial port discovery, sequence tests, charts and device diagnostics. Teach-in and model automation are outside the initial scope.
