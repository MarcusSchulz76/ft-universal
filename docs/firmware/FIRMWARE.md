# Firmware

The firmware runs on an Arduino Nano with an ATmega328P and uses USB serial at 115200 baud. The latest reported firmware version is 1.0. Check Git before assigning a new version number.

| File | Responsibility |
|---|---|
| UniversalInterface.h/.cpp | Register access, analog measurement, output refresh |
| SequenceController.h/.cpp | Autonomous sequences |
| SerialProtocol.h/.cpp | DFTP parser, responses, watchdog |
| Main sketch (.ino) | Initialization and cooperative loop |

## Timing and refresh

`writeOutputs()` sends eight bits, most significant bit first. For each bit, set CLOCK LOW, set DATA_OUT, wait 2 µs, set CLOCK HIGH, and wait 100 µs. After eight bits, set LOAD_OUT HIGH, wait 100 µs, then set LOAD_OUT and CLOCK LOW. The optimized `exchange()` also uses LOAD_IN and reads DATA_IN before each write clock pulse. The read-only path uses `pulseClock()` with 2 µs each for HIGH and LOW.

The latest working change stores `currentOutputs` and `lastOutputUpdate` in `writeOutputs()` and `exchange()`. `update()` writes the most recent output state again after 100 ms unless an analog measurement is in progress. `stopAll()` writes zero and updates the stored state.

```cpp
void UniversalInterface::update() {
    if (isAnalogBusy()) return;
    if (millis() - lastOutputUpdate >= OUTPUT_REFRESH_MS) {
        writeOutputs(currentOutputs);
    }
}
```

```cpp
void loop() {
    ft.updateAnalog();
    protocol.update();
    sequencer.update();
    ft.update();
}
```

These snippets show the reported change. Verify them against the final Git revision. During fast sequences, each sequence write updates the refresh timestamp. During slow sequences, the refresh repeats the most recent output pattern while leaving the sequence counter untouched.

## Two monitoring mechanisms

1. The vintage interface requires regular output refreshes. Its exact internal trigger condition still needs verification.
2. When 2000 ms have elapsed since the last packet with a valid CRC, the firmware calls `sequencer.stop()` followed by `ft.stopAll()`. If an analog measurement is active, the watchdog waits for it to finish. The analog timeout is 30 ms. The intended host heartbeat sends PING every 500 ms.

Any packet with a valid CRC, including queries other than PING, can reset the firmware watchdog. Avoid continuing to poll blindly after a host error. The firmware requires Arduino power to perform a shutdown and provides no certified emergency stop function.

## Sequence controller

A sequence supports up to 128 output bytes, a minimum interval of 2000 µs, and a uint32 repeat count. `update()` uses `micros()` to schedule steps without blocking. The last output state persists until STOP_ALL or a watchdog timeout. The step counter tracks completed output writes and the controller has no encoder feedback. Timing is cooperative and offers no hard real-time guarantees.

## Analog measurement

Non-blocking measurements use TRIGGER_X/Y and DATA_IN, report results in µs, and return -1 on timeout. Analog measurements share signal lines with digital operations. In the source snapshot, STOP during `analogPending` cancels the response and leaves driver-level cancellation unspecified. Resolve and test this interaction.

## PWM motor control

The existing SequenceController supports pulse-width modulation (PWM) as well as stepper motor control. PWM requires no firmware changes.

A PWM period consists of four output states, each lasting 2500 µs. This yields a nominal PWM frequency of 100 Hz.

| Duty cycle | Output sequence for M1 |
|---|---|
| 25 % | 01 00 00 00 |
| 50 % | 01 01 00 00 |
| 75 % | 01 01 01 00 |
| 100 % | 01 01 01 01 |

The same technique can dim lamps.

### Endurance test (17 November 2026)

- **Model** Tool machine (ToolMachine)
- **Motor** M1 (turntable)
- **Duty cycle** 25 %
- **Sequence** 01 00 00 00
- **Repeats** 10000
- **Sequence interval** 2500 µs
- **Nominal runtime** 100 seconds
- **Sequence steps** 40000

#### Results

- The motor ran smoothly at a substantially lower speed.
- The motor produced a faint audible hum.
- The motor showed no perceptible warming.
- The test required no firmware changes.

### Limitations

- Analog measurements are unavailable while a sequence is running.
- The minimum sequence interval limits the PWM frequency.
- The duty cycle stays fixed while a sequence is running.
- The last output state persists when the sequence ends.
- Motor speed does not vary in proportion to the duty cycle.

### Tests and extensions

- [x] PWM using the existing SequenceController
- [x] Motor control at 25 % duty cycle
- [x] Endurance test with 40000 sequence steps
- [X] Motor control at 50 % and 75 % duty cycle
- [ ] Simultaneous PWM control of multiple motors
- [X] Lamp dimming
- [ ] PWM frequency optimization
- [ ] Dynamic duty cycle changes
- [ ] Integration with analog position control

## Pending tests

Test output refresh after STOP or a watchdog timeout, run sequence regression tests including long intervals, verify timing with a logic analyzer, and test safe cancellation of analog measurements.
