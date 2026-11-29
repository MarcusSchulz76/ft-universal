# Project status – 17 November 2026

## Milestone

The adapter, firmware, DFTP client, and two original models work on the Mac. Raspberry Pi is a target platform. A full end-to-end test of the current DFTP implementation with a model on the Pi has yet to be documented here.

| Area | Status |
|---|---|
| Nano adapter and enclosure | Assembled and working |
| Packet codec | 11 unit tests passed before the later additions to the packet properties |
| PING, GET_INFO, WRITE_OUTPUTS, READ_INPUTS, EXCHANGE | Hardware tests passed |
| READ_ANALOG_X/Y | Hardware tests passed |
| STOP_ALL | Used successfully |
| EXECUTE_SEQUENCE, SEQUENCE_STATUS | 400 steps in each direction at 10 ms passed before output refresh was introduced |
| STOP_SEQUENCE | Implemented, standalone hardware test pending |
| Automatic output refresh | The user confirmed that the traffic light stays on |
| Traffic light | Phases and button operation tested during development. Verify the final button behavior in the repository. |
| Tool machine | The user confirmed a complete work cycle |
| Centronics 30566 | Available, integration pending |

## Observations

- Optimized EXCHANGE worked after matching the 2 µs/100 µs write timing. E1 correctly read as `00000001`. The individual timing change responsible has yet to be isolated.
- Static outputs dropped out after a short time. PING and short READ_INPUTS clock pulses were insufficient. Repeated WRITE_OUTPUTS worked, and the firmware refresh every 100 ms fixed the issue in the traffic light test.
- In the sequence test on 17 November 2026 at 16:05, the controller completed all 400 output steps in each direction, taking about four seconds per direction. The motor appeared to run very smoothly. The counter measures output steps independently of mechanical position.

## Next regression tests

- [ ] Rerun all packet tests, including those for properties.
- [ ] Retest sequences after the introduction of output refresh, including long intervals.
- [ ] Test the firmware watchdog on connection loss with refresh enabled and a sequence active.
- [ ] Check STOP_SEQUENCE and STOP_ALL during an analog measurement, then verify that operation can resume.
- [ ] Test the tool machine with motion timeouts and limit switch faults.
- [ ] Test Raspberry Pi and optionally Docker with USB passthrough.

### PWM Motor Control

- [x] PWM using the existing SequenceController
- [x] Motor operation at 25 % duty cycle
- [x] Endurance test with 40000 sequence steps
- [ ] Motor operation at 50 % and 75 %
- [ ] Simultaneous PWM control of multiple motors
- [ ] Lamp dimming
- [ ] PWM frequency optimization

## Scope of this document

The uploaded C++ source predates the latest refresh rework. The change was described in discussion and confirmed in practice. A comparison with the final Git commit is still pending. The Python API documentation is based on the excerpts provided. A full repository checkout and a fresh test run were unavailable when it was written.
