# Tower of Hanoi

## Overview

The Tower of Hanoi is a classic fischertechnik Computing model controlled through the Dorfmade FT Connect interface using DFTP.

The model features two motorized axes, an electromagnet, two analog position sensors, and seven digital inputs.

## Hardware Configuration

| Port | Function |
|---|---|
| M1 | Horizontal movement (X-axis) |
| M2 | Vertical movement (Z-axis) |
| M3 | Electromagnet |
| EX | Vertical position potentiometer |
| EY | Horizontal position potentiometer |
| E1 | Magnet contact switch |
| E2 | Upper limit switch |
| E3 | Move left |
| E4 | Move right |
| E5 | Move down |
| E6 | Move up |
| E7 | Confirm / Teach-in |

## Manual Control

The model uses hold-to-run motor control.

- Motors run only while the corresponding direction button is pressed.
- Releasing a button stops the associated motor.
- The upper limit switch prevents further upward movement.
- The contact switch prevents further downward movement.
- Horizontal movement is permitted only above a configurable Z-axis safety threshold.

Motor speed is currently set to 75%.

## Position Teach-in

Three horizontal tower positions can be stored using the confirmation button E7.

| Action | Result |
|---|---|
| Short press | Store the next horizontal position |
| Long press (2 seconds) | Reset all stored positions |

Positions are recorded from the EY potentiometer as raw analog values.

Stored values are represented by the `Settings` dataclass:

```python
@dataclass
class Settings:
    position1: int | None = None
    position2: int | None = None
    position3: int | None = None
```

## Feedback

The electromagnet output M3 is also used for audible feedback through a DFTP output sequence.

- Position 1: one pulse
- Position 2: two pulses
- Position 3: three pulses
- Teach-in reset: four short pulses

Manual control is paused while a feedback sequence is running.

## Implementation Status

**Implemented**
- Manual X/Z-axis control
- Limit and contact switch handling
- Z-axis safety threshold
- Three-position teach-in
- Short-/long-press detection
- Sequence-based confirmation feedback

**Planned**
- Persistent position storage (JSON)
- Automatic positioning
- Disc pickup and release
- Hanoi solving algorithm

## Software

Implementation: `fischertechnik.models.tower_of_hanoi`

The model uses the existing `DftpUniversalInterface` abstraction. No model-specific firmware extensions are required.