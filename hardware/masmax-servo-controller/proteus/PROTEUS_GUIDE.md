# MASMAX servo controller - Proteus 8 (ISIS / ARES) guide

## 0. What is and is not in this folder

**Not included: native Proteus project files (`.pdsprj`).** Proteus stores
ISIS schematics, ARES layouts and 3D settings in a proprietary binary
format. That format can only be written by Proteus, a licensed Windows
application, and it was not available where this design was produced.
Any `.pdsprj` file produced elsewhere would be fabricated, so none is
supplied.

**What is included:** the complete, verified design in an open EDA format
(KiCad 7, under `../kicad`), its fabrication outputs, and a Proteus rebuild
kit generated from the same single source of truth (`../design/design.py`).
With the kit, the design can be entered into Proteus and checked
pin-for-pin:

| File | Use in Proteus |
|---|---|
| `kit/connections_by_part.csv` | Every part pin and the net it must connect to. Wire ISIS from this list. |
| `kit/netlist_by_net.csv` | Every net and its pins. Use it to cross-check the ISIS netlist (Tools > Netlist Compiler) line by line. |
| `kit/placement.csv` | X/Y/rotation of every part (mm, board top-left origin). Use it to place parts in ARES identically to the verified layout. |
| `kit/packages/*.csv` | Exact pad tables (position, shape, size, drill) of every package that ARES does not provide as standard, taken from the KiCad 7 library. Use them to build ARES packages. |
| `kit/board_outline.dxf` | 110 x 81 mm board outline with R3 corners, for ARES DXF import. |
| `kit/copper_zones.csv` | Outlines, nets, priorities and clearances of the +6V, VIN_RAW and GND copper pours. |
| `simulation/MasmaxArmController.ino.hex` / `.elf` | Firmware compiled for ATmega328P @ 16 MHz, for the ISIS simulation. |

The Gerber/drill files in `../outputs` are the verified manufacturing data.
If you rebuild the layout in ARES, compare your ARES Gerbers against them
before ordering (any Gerber viewer can overlay the two sets).

## 1. ISIS schematic

### 1.1 Parts

Use *Pick Devices* (P) and search by keyword. The device names below are
the ones found in typical Proteus 8 libraries; **confirm the exact name in
your installation** and pick the one whose package matches the
"ARES package" column.

| Ref | Part | Pick Devices keyword | Simulation model | ARES package |
|---|---|---|---|---|
| R1-R6 | 330 R | `RES` | yes | 0805 (2.0 x 1.25 mm) |
| R7, R8, R9, R10 | 1k5, 1k, 1k, 2k | `RES` | yes | 0805 |
| C1, C2, C5 | 1000 uF 16 V | `CAP-ELEC` | yes | radial D10 mm, pitch 5.0 mm -> `packages/CP_Radial_D10.0mm_P5.00mm.csv` |
| C3, C4 | 470 uF 16 V | `CAP-ELEC` | yes | radial D8 mm, pitch 3.5 mm -> `packages/CP_Radial_D8.0mm_P3.50mm.csv` |
| C6, C7 | 10 uF 25 V | `CAP` | yes | 1206 |
| C8 | 10 nF | `CAP` | yes | 0805 |
| D3, D4 | LED red / green | `LED-RED`, `LED-GREEN` | yes | 0805 LED (pad 1 = cathode) |
| D2 | SS34 Schottky | `SS34`; if absent, any 3 A Schottky model (e.g. `1N5822`) for simulation only | depends on library | SMA (DO-214AC) -> `packages/D_SMA.csv` (pad 1 = cathode) |
| D1 | SMBJ6.5A TVS | `SMBJ`; if absent, use a zener-style symbol and set *Exclude from simulation* | usually none | SMB (DO-214AA) -> `packages/D_SMB.csv` (pad 1 = cathode) |
| F1 | ATO 20 A + FLR holder | `FUSE` | yes (ideal) | custom -> `packages/FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165.csv` |
| J1 | XT60PW-M | `CONN-SIL2` (2-pin) | n/a | custom -> `packages/AMASS_XT60PW-M_1x02_P7.20mm_Horizontal.csv` |
| J2-J7 | servo header 1x3 | `CONN-SIL3` | n/a | 1x3 2.54 mm SIL header |
| J8 | HC-05 socket 1x6 | `CONN-SIL6` | n/a | 1x6 2.54 mm SIL socket |
| U1 | LT1763-5 (SO-8) | not in the standard libraries -> **create** (sect. 1.2) | **none** | SO-8 (3.9 x 4.9 mm, 1.27 mm pitch) -> `packages/SOIC-8_3.9x4.9mm_P1.27mm.csv` |
| A1 | Arduino Nano classic | Proteus 8.x may list Arduino boards; for the PCB create a 30-pin module part (sect. 1.2) | for simulation use `ATMEGA328P` (sect. 3) | custom -> `packages/Arduino_Nano.csv` |
| TP1-TP3 | test pads | `TESTPIN` / `TP`, or a 1-pin connector | n/a | round pad 2.0 mm, drill 1.0 mm |
| H1-H4 | M3 holes | none: place in ARES as holes | n/a | 3.2 mm non-plated, 3.45 mm keep-out radius |

### 1.2 Parts that must be created (Library > Make Device)

**U1 - LT1763-5, SO-8.** Create an 8-pin symbol with these pin numbers.
They were taken from the LT1763 datasheet (S8 package, fixed-output
version). **Check them against the "Pin Functions" table of the current
Analog Devices datasheet before you order boards.** This is the one pinout
in the design that does not come from a reviewed library.

| Pin | Name | Electrical type | Net |
|---|---|---|---|
| 1 | OUT | power output | +5V |
| 2 | SENSE | input | +5V (tied to OUT at the package) |
| 3 | GND | power | GND |
| 4 | BYP | passive | LDO_BYP (10 nF to OUT) |
| 5 | SHDN | input | +6V_LOGIC (always on) |
| 6 | GND | power | GND |
| 7 | GND | power | GND |
| 8 | IN | power input | +6V_LOGIC |

Set the property *Exclude from Simulation*: Proteus has no LT1763 model.
In the simulation, drive the +5V net from a DC source / POWER terminal
(sect. 3).

**A1 - Arduino Nano (PCB part).** Create a 30-pin device whose pin numbers
match the official Nano numbering. This is the numbering used by the
reviewed KiCad symbol `MCU_Module:Arduino_Nano_v3.x` and the footprint
`Module:Arduino_Nano`:

| Pin | Signal | Pin | Signal | Pin | Signal |
|---|---|---|---|---|---|
| 1 | D1/TX | 11 | D8 | 21 | A2 |
| 2 | D0/RX | 12 | D9 | 22 | A3 |
| 3 | RESET | 13 | **D10 -> HC-05 TXD** | 23 | A4 |
| 4 | **GND** | 14 | **D11 -> R9 -> HC-05 RXD** | 24 | A5 |
| 5 | **D2 -> R1 -> BASE** | 15 | D12 | 25 | A6 |
| 6 | **D3 -> R2 -> SHOULDER** | 16 | D13 | 26 | A7 |
| 7 | **D4 -> R3 -> ELBOW** | 17 | 3V3 | 27 | **+5V (from U1)** |
| 8 | **D5 -> R4 -> WRIST PITCH** | 18 | AREF | 28 | RESET |
| 9 | **D6 -> R5 -> WRIST ROT** | 19 | A0 | 29 | **GND** |
| 10 | **D7 -> R6 -> GRIPPER** | 20 | A1 | 30 | VIN - **leave unconnected** |

Package: two rows of 15 pads, 2.54 mm pitch, rows 15.24 mm apart, pad
1.6 mm, drill 1.0 mm, pad 1 square. The exact coordinates are in
`kit/packages/Arduino_Nano.csv`. The USB connector is at the pin 15/16
end.

### 1.3 Wiring

1. Place all parts, then wire every pin exactly as `kit/connections_by_part.csv`
   says. Use net labels with the **same names** (`+6V`, `+6V_LOGIC`, `+5V`,
   `VIN_RAW`, `GND`, `PWM_BASE`, `SERVO_BASE`, `BT_TXD`, `BT_RXD`, ...).
   Proteus treats labels with the same name as one net.
2. For `+5V`, `+6V` and `GND`, use POWER / GROUND terminals labelled
   `+5V`, `+6V` and `GND`. In Proteus, terminals named like this join the
   same nets as the labels above.
3. Mark every pin listed as `(no connect)` with a no-connect (X) marker.
4. Tools > Netlist Compiler, then compare the result with
   `kit/netlist_by_net.csv`: **23 nets**, and every pin list identical.
   This is the same check `design/verify_netlist.py` runs automatically
   on the KiCad version.

## 2. ARES PCB

1. **Board.** 2 layers, **1.2 mm** FR4 (the FLR fuse holder accepts PCBs up to 1.5 mm only), **2 oz (70 um) copper both sides**,
   HAL lead-free finish.
2. **Outline.** Import `kit/board_outline.dxf` onto the Board Edge layer
   (File > Import DXF in ARES), or draw a 110 x 81 mm rectangle with R3
   corners. The origin is the top-left corner; `placement.csv` gives Y both
   downwards (KiCad) and upwards (ARES default).
3. **Design rules** (the values the verified layout passes):
   clearance 0.20 mm (0.40 mm for the +6V/VIN_RAW pours), minimum track
   0.20 mm (signals 0.3 mm, +5V 0.4-0.6 mm), via 0.8/0.4 mm, copper-to-edge
   0.5 mm, hole-to-hole 0.5 mm. **Check these against your fab's 2 oz
   rules**: many fabs need >= 0.2 mm (8 mil) trace and space on 2 oz
   outer layers.
4. **Placement.** Place every part at the X / Y / rotation in
   `placement.csv`. Rotations are KiCad CCW degrees with KiCad's
   footprint orientation; after placing, check each part's pad 1 against
   the PCB PDF (`../outputs/pdf/masmax_pcb_layers.pdf`). The layout
   rules behind the placement:
   * XT60 on the left edge (cable entry), fuse straight after it, TVS and
     bulk capacitors directly on the fused rail.
   * The six servo headers in one row along the top edge, 9.5 mm apart,
     pin 1 (signal) towards the board centre, pin 2 (+6V) in the middle,
     pin 3 (GND) towards the edge.
   * Nano with its USB connector at the bottom board edge, so it can be
     reached for programming.
   * HC-05 socket in the bottom-left corner, mounted upright.
5. **Copper pours** (`kit/copper_zones.csv`): bottom layer = solid GND
   plane over the whole board, no tracks on the bottom; top layer =
   `+6V servo bus` and `VIN_RAW` (priority 2, solid pad connection), then
   GND fill over the rest (priority 0, thermal relief). Use solid (not
   thermal) connections on J1, F1, D1, C1-C4, J2-J7, TP1, TP3.
6. **Routing.** Route everything on the top layer, as in the reference
   layout (see the PCB PDF). The six servo signals leave the Nano between
   its pin rows and fan out to the servo row without crossing. Add GND
   stitching vias where top-layer GND islands form.
7. **Checks.** Run ARES DRC and the connectivity checker. Then compare your
   Gerbers with `../outputs/gerbers`.
8. **3D Visualizer.** Assign 3D models (ARES 3D view): radial capacitors
   D10 x 16 mm and D8 x 11.5 mm, headers 8.5 mm, Nano on 8.5 mm sockets,
   XT60 about 8.2 mm, ATO fuse standing about 19 mm. The HC-05 stands upright
   about 37 mm above the socket. Reference renders are in `../outputs/3d`.

## 3. Simulation (ISIS, mixed-mode)

Proteus can simulate the **logic** of this board: PWM generation, command
parsing and Bluetooth serial data. Build a separate simulation sheet:

| Board part | Simulation stand-in |
|---|---|
| Arduino Nano (A1) | `ATMEGA328P`. Properties: *Program File* = `simulation/MasmaxArmController.ino.hex` (or the `.elf` for source-level debugging), *Clock Frequency* = 16 MHz, CKDIV8 unprogrammed (the clock must not be divided by 8). |
| D2..D7 | ATmega328P **PD2, PD3, PD4, PD5, PD6, PD7** |
| D10 (BT RX) / D11 (BT TX) | ATmega328P **PB2 / PB3** |
| USB serial (115200) | PD0 (RXD) / PD1 (TXD) to a second VIRTUAL TERMINAL (optional) |
| 6 x MG996R | `MOTOR-PWMSERVO` on each PWM net through the 330 R. Set its minimum / maximum pulse properties to match the firmware (Servo library default 544-2400 us for 0-180 deg). |
| HC-05 | `VIRTUAL TERMINAL`, 9600 baud 8N1: its TXD to PB2, its RXD to the R9/R10 divider node. Or use `COMPIM` to link a real PC COM port / Bluetooth serial port. |
| LT1763, +6V supply, fuse, TVS | not modelled: tie VCC/AVCC of the ATmega328P to a +5 V POWER terminal |
| Scope | `OSCILLOSCOPE` on two PWM nets to check pulse width and the 250 ms staggered start |

Test sequence: run, type `?` in the virtual terminal and press Enter. The
reply should be `POS 90 90 90 90 90 60 SPD 60 ENG 1`. Then send
`J0 150`: the base servo turns at the 60 deg/s slew limit. Send `R`: all
pulses stop. Send `E`: the pulses restart one channel every 250 ms.

**What the simulation does NOT show.** A Proteus simulation **does not and
cannot prove**:

* that the copper, connector, fuse or supply can carry the servo current;
* MG996R running, peak or stall current, torque or speed under load (the
  servo model is an ideal PWM-to-angle element, not an electromechanical
  model);
* LT1763 dropout, hold-up time, thermal behaviour or stability (no model);
* TVS clamping, fuse opening time, or EMI and ground bounce on the real
  board;
* Bluetooth range or antenna performance;
* mechanical behaviour of the arm.

These need the bench tests in `../docs/ELECTRICAL_VERIFICATION_REPORT.md`,
section 6.

## 4. Manual operations summary

1. Create the U1 (LT1763-5) symbol and SO-8 package link. **Verify its
   pinout against the ADI datasheet.**
2. Create the Arduino Nano 30-pin PCB part, the XT60PW-M and the FLR fuse-holder
   packages from `kit/packages/*.csv`. Use the CP radial, SMA and SMB tables
   too if your ARES library lacks those packages.
3. Wire ISIS from `connections_by_part.csv` and check the netlist (23 nets).
4. Import the outline, set the stack-up and rules, place from
   `placement.csv`, pour the zones, route the top layer, run DRC.
5. Mark U1 and D1 as *Exclude from Simulation*; build the simulation
   sheet of section 3.
6. Compare your ARES Gerbers with the verified set before ordering.
