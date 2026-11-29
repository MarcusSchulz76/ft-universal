# Model 2 – Tool machine

![Tool machine with turntable and lift mechanism](../images/tool-machine.jpg)

Original Computing model with a worm drive, turntable, and rack-driven lift. A full work cycle was tested successfully on 17 November 2026.

| Connection | Function |
|---|---|
| M1 | Turntable, forward |
| M2 | Lift, backward = up, forward = down |
| E3 | Workpiece position |
| E4 | Lower limit switch |
| E5 | Upper limit switch |
| M3 | Optional operating indicator, unused in the example program |

## Work cycle

```mermaid
flowchart TD
    A[Initialize] --> B[Raise lift until E5]
    B --> C[Advance turntable to next E3 position]
    C --> D[Lower lift until E4]
    D --> E[Wait 1 s]
    E --> F[Raise lift until E5]
    F --> G[Wait 1 s]
    G --> H[Advance to next workpiece]
    H --> I[Wait 1 s]
    I --> D
```

`next_material()` starts M1, waits for E3 = False as the turntable leaves the current position, then waits for E3 = True at the next position. It stops M1 in `finally`. The polling interval is 10 ms plus communication time. If E3 is initially inactive, the turntable advances to the next detected position.

`lift_up()` and `lift_down()` first check the corresponding limit switch and move only if the lift has yet to reach its target. Both stop the motor in `finally`. The current model program controls motion from the host.

## Safety and pending work

**Operate only under supervision for now.** The loops shown have no motion timeouts. If a limit switch fails, the heartbeat keeps the motor running. Add timeouts using `time.monotonic()` before further operation. On error, abort the work cycle and attempt STOP_ALL. Start the turntable only when the lift is safely raised. Check for conflicting limit switch states and investigate switch bounce and mechanical overrun.

A future firmware command could run a motor autonomously until a specified input state or edge, with a timeout and safe stop. The current Python approach remains the reference.

The `ToolMachine` class is in the `models.tool_machine` package.
