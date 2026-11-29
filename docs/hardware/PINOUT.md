# Pinout – work in progress

This is the logical mapping for the tested FT-30520 adapter. The Arduino pins were checked against `UniversalInterface.h`. The FT pin numbers and jumpers reflect the wiring used so far. A physical view of the connector is still pending.

| FT pin | Nano | Function |
|---|---|---|
| 1 | GND | Common ground reference |
| 3 | D12 | DATA_IN, inverted |
| 9 | D6 | TRIGGER_X |
| 10 | D7 | TRIGGER_Y |
| 11 | D11 | DATA_OUT |
| 12 | D13 | CLOCK |
| 13 | D8 | LOAD_OUT |
| 14 | D9 | LOAD_IN |
| 5 ↔ 7 | — | Jumper as wired on the prototype |
| 6 ↔ 8 | — | Jumper as wired on the prototype |

The remaining FT pins, connector orientation, voltage level measurements, and cable length still need to be documented. Verify the physical pin order independently of this table.

An unused analog channel required a jumper to the interface's +5 V supply. Verify the exact socket pinout before building. Keep 5 V signals off the Pi's 3.3 V GPIO pins.

## Motor and input masks

| Motor | Bits | Direction masks |
|---|---|---|
| M1 | 0,1 | 0x01 / 0x02 |
| M2 | 2,3 | 0x04 / 0x08 |
| M3 | 4,5 | 0x10 / 0x20 |
| M4 | 6,7 | 0x40 / 0x80 |

`00` turns both outputs in the pair off. The physical direction of rotation depends on the wiring. E1 through E8 map to bits 0 through 7 with the mask `1 << (number - 1)`.
