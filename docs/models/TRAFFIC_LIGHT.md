# Model 1 – Traffic light

![Assembled traffic light](../images/traffic-light.jpg)

| Connection | Function | Output mask |
|---|---|---|
| M1 | Red | 0x01 |
| M2 | Yellow | 0x04 |
| M3 | Green | 0x10 |
| E8 | Push button | 0x80 (input mask) |

The lamp assignments apply to the forward direction used in testing. Each phase turns off the lamps it does not use.

## Button-triggered operation

Start with all lamps off and wait for E8. Run the sequence red 5 s → red and yellow 2 s → green 5 s → yellow 2 s → red 5 s → off. Wait for the button to be released before starting another cycle. These timings are model parameters. The final button behavior was proposed in discussion. Compare it with the current file.

The `TrafficLight` constructor takes a `DftpUniversalInterface`. Lifecycle management is in `main.py`. The intended launch command is `python -m models.traffic_light.main`.

## Output refresh

The lamps initially went out after a short time even though the host sent PING. Repeated WRITE_OUTPUTS commands kept them on. Automatic refresh every 100 ms in the Arduino firmware resolved the issue during the model test. The application has no refresh logic.
