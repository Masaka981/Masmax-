| Refs | Qty | Value / part | Description | Where | Flag |
|---|---|---|---|---|---|
| U1 | 1 | Arduino Nano (ATmega328P) | Arduino Nano V3 on 2 x 15 female headers (USB to the front) | PCB |  |
| U2 | 1 | PCA9685PW on DIP-28 adapter | PCA9685PW (TSSOP-28) soldered on a TSSOP-28 to DIP-28 600 mil adapter, in a DIP-28 socket | PCB | SMD chip on an adapter: the only 16-ch PWM driver; adapter = THT part |
| RN1, RN2 | 2 | 8 x 220R isolated (4116R-2-221) | Bourns 4116R-2-221 or equal, DIP-16 isolated; or 8 discrete 220R | PCB | series resistors PROV |
| J10, J11, J12, J13, J14, J15, J16, J17, J18, J19, J20, J21, J22, J23, J24, J25 | 16 | 1 x 3 male header 2.54 | servo connector S / V+ / GND (16 channels, see silkscreen) | PCB |  |
| J1 | 1 | BAT 2S | 2-pole screw terminal 5.08: battery after main switch DD-B31 (+ inline fuse F1) | PCB |  |
| J2 | 1 | BUCK IN A/B | 4-pole screw terminal 5.08: inputs of both XL4015 bucks | PCB |  |
| J3 | 1 | BUCK A OUT 6V | 2-pole screw terminal 5.08: buck A output, front servo rail | PCB |  |
| J4 | 1 | BUCK B OUT 6V | 2-pole screw terminal 5.08: buck B output, rear servo rail | PCB |  |
| U3 | 1 | LM2940CT-5.0 | 5 V 1 A low-dropout regulator, TO-220 lying flat, M3 x 8 + nut | PCB | logic supply added (PROV) |
| C1 | 1 | 470n | ceramic 470 nF 50 V, 5.08 | PCB |  |
| C2 | 1 | 47u 16V | electrolytic 47 uF 16 V, D6.3 (LM2940 output, ESR 0.1-1 ohm) | PCB |  |
| C5 | 1 | 1000u 10V | electrolytic 1000 uF 10 V low ESR, D10 x 12.5 (front rail) | PCB |  |
| C6 | 1 | 1000u 10V | electrolytic 1000 uF 10 V low ESR, D10 x 12.5 (rear rail) | PCB |  |
| C3, C4 | 2 | 100n | ceramic 100 nF, 5.08 | PCB |  |
| R7 | 1 | 4k7 | I2C SDA pull-up 1/4 W | PCB |  |
| R8 | 1 | 4k7 | I2C SCL pull-up 1/4 W | PCB |  |
| W1 | 1 | link | wire link (tinned copper 0.6 mm) on the top side: SDA over SCL | PCB | single layer: wire link |
| J5 | 1 | HC-05 | 1 x 4 header to HC-05 (VCC GND RXD TXD), Dupont cable | PCB |  |
| JP1 | 1 | BT/USB | 2 x 2 header + 2 shunts: HC-05 on D0/D1; pull both shunts for USB upload | PCB |  |
| R1 | 1 | 1k | divider top 1/4 W | PCB |  |
| R2 | 1 | 2k2 | divider bottom 1/4 W | PCB |  |
| R5 | 1 | 330R | left eye LED resistor 1/4 W | PCB |  |
| R6 | 1 | 330R | right eye LED resistor 1/4 W | PCB |  |
| J6 | 1 | EYES | 1 x 3 header to the eye LEDs (EYE_R, EYE_L, GND), 3 cores of the head cable | PCB |  |
| R3 | 1 | 20k | battery sense divider top 1/4 W | PCB |  |
| R4 | 1 | 10k | battery sense divider bottom 1/4 W | PCB |  |
| Q1 | 1 | IRLU024N | N-MOSFET logic level, I-PAK standing: 55 V, 17 A, 0.080 ohm at VGS 5 V (pump low-side switch) | PCB | pump driver PROV: any logic-level I-PAK N-FET, Rds(on) < 0.1 ohm at 4.5 V |
| R9 | 1 | 100R | MOSFET gate series resistor 1/4 W | PCB | pump driver PROV |
| R10 | 1 | 100k | MOSFET gate pull-down 1/4 W (pump off while the Nano resets) | PCB | pump driver PROV |
| D3 | 1 | 1N5819 | Schottky 40 V 1 A, DO-41 standing: pump flyback diode (cathode = pad 1 = V6A) | PCB | pump driver PROV |
| J7 | 1 | PUMP | 1 x 2 header (or JST-XH 2) to the 6 V diaphragm pump: 1 = PUMP+ (6 V), 2 = PUMP- (switched) | PCB | pump driver PROV |
| D1 | 1 | LED red 5 mm | left eye, head socket (42, +20.5, 6.5) | off-board |  |
| D2 | 1 | LED red 5 mm | right eye, head socket (42, -20.5, 6.5) | off-board |  |
| (sockets) | 1 | DIP-28 600 mil socket | for the U2 adapter | PCB |  |
| (sockets) | 2 | 1 x 15 female header 2.54 | for the Arduino Nano U1 | PCB |  |
| (sockets) | 2 | jumper shunt 2.54 | on JP1 (HC-05 connected) | PCB |  |
| (hardware) | 1 | M3 x 8 + M3 nut + washer | U3 tab to the board | PCB |  |
| F1 | 1 | blade fuse 15 A + inline holder | battery + lead, before the main switch DD-B31 | off-board | added (PROV) |
| (cable) | 1 | 3-core 0.14 mm2, ~40 cm | eye LEDs D1/D2 <- J6 through the yoke (doc 03: 4-core cable) | off-board |  |
| (cable) | 1 | 2-core 0.5 mm2 + JST-XH 2 / Dupont plug | J7 -> 6 V diaphragm pump (doc 13) | off-board | pump driver PROV |
| (cable) | 1 | 4-way Dupont cable ~15 cm | J5 -> HC-05 on the shelf | off-board |  |
| (cable) | 4 | silicone wire 18 AWG pairs | J1 battery, J2 -> buck inputs, buck outputs -> J3 / J4 | off-board |  |
