# Wiring plan

Have a licensed electrician check the mains wiring, earthing and safety circuit before power-up. Follow the manuals of the parts you buy: terminal names differ.

```mermaid
flowchart LR
  M[230 V single-phase] --> Q0[Lockable isolator] --> F1[RCD + 16 A breaker]
  F1 --> K1[K1 contactor] --> K2[K2 contactor] --> VFD[VFD 0.75 kW] --> MOT[1 HP motor]
  F1 --> P36[36 V supply] --> KD[K1 + K2 third poles, DC] --> DM[DM556 driver] --> ST[NEMA 23 feed]
  F1 --> P24[24 V supply] --> SR[Safety relay]
  ES[E-stops, 2 channels] --> SR
  GS[Guard switches, 2 channels] --> SR
  SR --> K1 & K2
  P24 --> P5[5 V converter] --> NANO[Nano feed controller]
  P5 --> UNO[UNO + CNC shield, GRBL]
  PX[Shaft sensor] --> NANO --> UNO --> DM
  NANO -->|run permit| VFD
```

## Safety circuit

- **Two latching emergency stops** (one at each end), each with two normally closed contacts, wired in series per channel.
- **Four guard switches**, direct-opening type, each with two normally closed contacts in the same two channels: feed and slitter, former and pull rollers, cut-off and bottom former, chain and cams.
- The **safety relay** needs a manual reset. Resetting must never start the machine; the operator then presses Start.
- **K1 and K2 are in series**, so one welded contactor cannot keep the machine running. Loop a normally closed auxiliary (mirror) contact of each through the relay's reset/feedback input.
- Poles 1 and 2 of each contactor switch L and N to the VFD. Pole 3 switches the 36 V **after** the supply, so stored charge cannot keep driving the stepper. Check that the contactor is rated for 36 V DC at 6 A.
- GRBL, the Nano, the VFD stop input and the feed-hold button are **not** safety devices.
- Cutting VFD power lets the motor coast. Measure the stopping time. If a person can open a guard and reach a hazard before it stops, use a guard lock or move the guard further away.
- Emergency stop does not stop a turning paper roll: the band brake must hold it with the dancer at rest.
- Fit an undervoltage-safe start: after a power cut the machine must stay off until reset and Start are pressed.

## Connections

| From | To | Notes |
|---|---|---|
| UNO D2 (X step), D5 (X dir), D8 (enable) | DM556 PUL+, DIR+, ENA+ | Take from the shield's X pins, no plug-in driver fitted. PUL-, DIR-, ENA- to GND. Leave ENA unconnected if the driver will not enable |
| DM556 | NEMA 23 | Set 8 microsteps (1,600 steps/rev). Set current to the motor label |
| Nano TX, RX, GND | UNO D0, D1, GND | Unplug to program |
| Nano D2 | Shaft sensor | LOW for the 82 degree feed window. Use an open-collector (NPN) sensor so 24 V never reaches the pin |
| Nano D3 | Safety relay auxiliary contact to GND | Information only |
| Nano D4 | Fault reset button to GND | |
| Nano D5 to D8 | Four-way size switch to GND | Small, medium, large, custom |
| Nano D10 | 5 V relay module (HIGH = on) | Contact in series with the VFD run input |
| VFD run input | Start/Stop buttons, latched | Set VFD to not restart after power loss |
| Vacuum pump and valve, 24 V | P24 through K2 auxiliary relay | Valve switched by a cam-operated microswitch |
| Width and gusset DRO scales | Own displays | Battery or USB powered. No link to the controller |

## Installation

- Mains in the left of the enclosure, signals on the right. Shield the motor and stepper cables, and earth the shield.
- Earth the frame, motor, gearbox, enclosure and VFD to one busbar.
- Use a VFD with **single-phase 230 V input and three-phase 230 V output**, and connect the motor for 230 V (usually delta). It also runs from one phase and neutral of a three-phase supply.
- Use an RCD type that the VFD manual allows. Type AC is not suitable.
- After power-off, wait the time in the VFD manual before opening it.
