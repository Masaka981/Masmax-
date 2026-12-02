# Bill of materials - MASMAX Six-Axis Servo Controller rev A

Generated from `design/design.py`. Parts marked *VERIFY* need their rating or pinout checked against the manufacturer datasheet before ordering. Equivalent parts are acceptable if they meet the same ratings and footprint.

| Item | Qty | References | Value | Description | Manufacturer | MPN / ordering | Footprint | Verification |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | J1 | XT60PW-M | 6V DC input, XT60 PCB right-angle male, keyed (polarised) | Amass | XT60PW-M | Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal | VERIFY rating on datasheet |
| 2 | 1 | F1 | ATO 20A | PCB blade-fuse holder (FLR) with 20A ATO/ATC fuse | Littelfuse | 178.6165.0002 holder + ATO 20A 32V fuse | Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165 | VERIFY rating on datasheet |
| 3 | 1 | D1 | SMBJ6.5A | 600W unidirectional TVS, VRWM 6.5V, on fused +6V rail | Littelfuse | SMBJ6.5A | Diode_SMD:D_SMB | VERIFY rating on datasheet |
| 4 | 2 | C1 C2 | 1000uF 16V | Bulk servo reservoir at input | Panasonic | EEU-FR1C102 (or equiv. low-ESR 10mm) | Capacitor_THT:CP_Radial_D10.0mm_P5.00mm | VERIFY rating on datasheet |
| 5 | 2 | C3 C4 | 470uF 16V | Bulk servo reservoir at far end of servo bus | Panasonic | EEU-FR1C471 (or equiv. low-ESR 8mm) | Capacitor_THT:CP_Radial_D8.0mm_P3.50mm | VERIFY rating on datasheet |
| 6 | 1 | J2 | SERVO_BASE | MG996R connector BASE (D2): 1=signal(orange) 2=+6V(red) 3=GND(brown) | any | 1x3 2.54mm male header, gold, >=3A/contact | Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical | VERIFY rating on datasheet |
| 7 | 6 | R1 R2 R3 R4 R5 R6 | 330 | Series resistor, servo signal BASE | any | 0805 330R 1% 0.125W | Resistor_SMD:R_0805_2012Metric | KiCad library part |
| 8 | 1 | J3 | SERVO_SHOULDER | MG996R connector SHOULDER (D3): 1=signal(orange) 2=+6V(red) 3=GND(brown) | any | 1x3 2.54mm male header, gold, >=3A/contact | Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical | VERIFY rating on datasheet |
| 9 | 1 | J4 | SERVO_ELBOW | MG996R connector ELBOW (D4): 1=signal(orange) 2=+6V(red) 3=GND(brown) | any | 1x3 2.54mm male header, gold, >=3A/contact | Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical | VERIFY rating on datasheet |
| 10 | 1 | J5 | SERVO_WRIST_PITCH | MG996R connector WRIST_PITCH (D5): 1=signal(orange) 2=+6V(red) 3=GND(brown) | any | 1x3 2.54mm male header, gold, >=3A/contact | Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical | VERIFY rating on datasheet |
| 11 | 1 | J6 | SERVO_WRIST_ROT | MG996R connector WRIST_ROT (D6): 1=signal(orange) 2=+6V(red) 3=GND(brown) | any | 1x3 2.54mm male header, gold, >=3A/contact | Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical | VERIFY rating on datasheet |
| 12 | 1 | J7 | SERVO_GRIPPER | MG996R connector GRIPPER (D7): 1=signal(orange) 2=+6V(red) 3=GND(brown) | any | 1x3 2.54mm male header, gold, >=3A/contact | Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical | VERIFY rating on datasheet |
| 13 | 1 | A1 | Arduino_Nano_v3.x | Controller, plugged into two 1x15 sockets; powered on its 5V pin | Arduino | A000005 (Nano classic, ATmega328P) + 2x 1x15 2.54mm female header | Module:Arduino_Nano | KiCad library part |
| 14 | 1 | D2 | SS34 | Isolation diode: servo dips cannot pull down the LDO input | Vishay / onsemi | SS34 | Diode_SMD:D_SMA | KiCad library part |
| 15 | 1 | C5 | 1000uF 16V | Logic hold-up reservoir behind D2 | Panasonic | EEU-FR1C102 (or equiv.) | Capacitor_THT:CP_Radial_D10.0mm_P5.00mm | VERIFY rating on datasheet |
| 16 | 2 | C6 C7 | 10uF 25V X7R | LT1763 input capacitor | Murata | GRM31CR71E106KA12 (or equiv.) | Capacitor_SMD:C_1206_3216Metric | VERIFY rating on datasheet |
| 17 | 1 | U1 | LT1763-5 | 500mA low-noise LDO, fixed 5V, SO-8 | Analog Devices | LT1763CS8-5#PBF | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm | CUSTOM SYMBOL - verify pinout |
| 18 | 1 | C8 | 10nF 50V X7R | LT1763 BYP-to-OUT noise bypass capacitor | any | 0805 10nF 50V X7R | Capacitor_SMD:C_0805_2012Metric | VERIFY rating on datasheet |
| 19 | 1 | R7 | 1k5 | +6V LED resistor | any | 0805 1k5 1% | Resistor_SMD:R_0805_2012Metric | KiCad library part |
| 20 | 1 | D3 | RED | +6V servo rail present | any | 0805 red LED | LED_SMD:LED_0805_2012Metric | KiCad library part |
| 21 | 2 | R8 R9 | 1k | +5V LED resistor | any | 0805 1k 1% | Resistor_SMD:R_0805_2012Metric | KiCad library part |
| 22 | 1 | D4 | GREEN | +5V logic rail present | any | 0805 green LED | LED_SMD:LED_0805_2012Metric | KiCad library part |
| 23 | 1 | J8 | HC-05 | HC-05 breakout (ZS-040 style): 1 EN/KEY, 2 VCC, 3 GND, 4 TXD, 5 RXD, 6 STATE | any | 1x6 2.54mm female header | Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical | VERIFY rating on datasheet |
| 24 | 1 | R10 | 2k | Divider bottom: 5V x 2k/3k = 3.33V at HC-05 RXD | any | 0805 2k 1% | Resistor_SMD:R_0805_2012Metric | KiCad library part |
| 25 | 2 | - |  | Female header 1x15, 2.54 mm (Nano socket) | any | 1x15 2.54mm female header | - | VERIFY |
| 26 | 1 | - |  | ATO/ATC blade fuse 20 A, 32 V (plugs into F1 holder) | Littelfuse | ATO 257/287 series 20 A (verify) | - | VERIFY |
| 27 | 1 | - |  | XT60 female cable connector + 14 AWG lead to 6 V supply | Amass | XT60H-F (verify) | - | VERIFY |
| 28 | 4 | - |  | M3 standoffs + screws (isolated mounting) | any | M3 | - | VERIFY |

Not fitted / not in BOM: TP1-TP3 (bare test pads), H1-H4 (mounting holes).
