# Aerial Rotor

## Historical Background

The aerial rotor is a classic fischertechnik Computing model documented in 1984. It demonstrates closed-loop position control using two potentiometers and a DC motor.

The rotor automatically follows the position of a manually operated control wheel.

## Hardware Configuration

| Port | Component | Function |
|---|---|---|
| EX | Potentiometer | Desired position |
| EY | Potentiometer | Actual rotor position |
| M1 | DC motor | Rotor movement |

## Original Control Algorithm

The controller continuously reads the desired and actual positions and calculates the absolute position error.

- The sign of the error determines the direction of rotation.
- An error greater than 10 units results in continuous motor operation.
- Within the braking range, the motor is operated using short pulses.
- The pulse duration decreases as the rotor approaches the target position.
- The motor is switched off when the target position is reached.

This feedback mechanism reduces overshooting and prevents regulating oscillation caused by mechanical inertia.

## Implementation with ft-universal

The modern implementation replaces the original BASIC timing loops with deterministic motor sequences executed by the Arduino firmware.

The host application communicates with the Universal Interface using the Dorfmade Fischertechnik Protocol (DFTP).

### Proposed Enhancements

- Configurable position tolerance (deadband)
- Configurable braking range
- Variable motor duty cycle
- Independent potentiometer calibration
- Measurement filtering
- Mechanical travel limits
- Motor stall detection
- Position and error logging
- Emergency stop and communication watchdog

## Project Objectives

- Demonstrate closed-loop position control.
- Validate both analog inputs.
- Demonstrate sequence-based motor speed control.
- Evaluate the timing accuracy of the Arduino firmware.
- Provide a reusable example for future positioning applications.

## Reference

fischertechnik Computing, *Aerial Rotor*, Artur Fischer Forschung, 1984, p. 34.