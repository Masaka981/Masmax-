# MASMAX six-axis servo controller - electrical verification report

Revision A - 2026-12-02 - design package `hardware/masmax-servo-controller`

This report separates three kinds of evidence:

* **Verified (automated)** - checked by a tool on the actual design files
  every time `make_outputs.sh` runs; results are in `outputs/reports/`.
* **Verified (by design / review)** - checked against reviewed library data
  or by calculation (`docs/CALCULATIONS.md`).
* **NOT verified - action required** - data that could not be checked
  without the manufacturer datasheets or real hardware. These items must be
  closed before the board is ordered or powered. They are listed in
  section 5.

No statement in this report is based on a Proteus or other simulation of
current capacity, thermal or mechanical behaviour.

---

## 1. Automated checks

| Check | Tool | Result |
|---|---|---|
| Design-rule check: clearances, track and annular widths, holes, copper-to-edge, courtyards, silkscreen, footprint/library consistency | KiCad 7.0.11 DRC (`design/run_drc.py`, zones refilled first) | **0 violations, 0 unconnected pads, 0 footprint errors** (`outputs/reports/drc_report.txt`) |
| Schematic = design source = PCB, pin by pin | `design/verify_netlist.py`: schematic netlist exported by kicad-cli, pad nets read from the routed board, both compared with `design/design.py` | **113 pins / 23 nets identical; 0 unrouted connections** (`outputs/reports/netlist_check.txt`) |
| Servo power never passes through the Nano | `verify_netlist.py` power rules | **PASS**: no Nano pin on +6V, +6V_LOGIC or VIN_RAW; Nano VIN (pin 30) unconnected; all six servo connector pin 2 on the fused +6V rail |
| Narrowest high-current copper, measured on the filled pours | `design/measure_copper.py` | +6V bus 10.2 mm, F1->bus corridor 13.4 mm, VIN_RAW 7.6 mm, GND plane >= 46 mm (`outputs/reports/copper_widths.json`). Required for the 20 A fuse rating on 2 oz copper at 20 C rise: 6.1 mm. **PASS** |
| Firmware logic | `firmware/test_arm/host_test.cpp` (runs the real sketch on a PC) | **19/19 pass**: staggered attach, slew limit, joint limits, command parser, relax/engage |
| Firmware build for ATmega328P @ 16 MHz | avr-gcc 7.3, Arduino AVR core 1.8.6, Servo 1.2.2 (`firmware/MasmaxArmController/build_hex.sh`) | builds with `-Wall -Wextra`, no warnings; 10.6 kB flash (32 %), 674 B RAM |

DRC rule set used: clearance 0.20 mm (pours 0.30-0.40 mm), min track
0.20 mm, min via 0.6 mm / drill 0.3 mm, annular ring 0.15 mm, hole
clearance 0.25 mm, hole-to-hole 0.5 mm, copper-to-edge 0.5 mm, minimum
silk text height 0.8 mm. **Confirm these against the 2 oz rules of the chosen fab.**
Most fabs accept 0.2 mm / 0.2 mm on 2 oz outer layers; tighter limits
need a re-check.

## 2. Requirement traceability

| # | Requirement | Implementation | Evidence |
|---|---|---|---|
| 1.1 | Arduino Nano classic 5 V | A1, socketed (2 x 1x15), library symbol and footprint | KiCad library `MCU_Module:Arduino_Nano_v3.x` / `Module:Arduino_Nano` |
| 1.2 | 6 x MG996R | J2-J7, 1x3 2.54 mm headers: 1 signal, 2 +6V, 3 GND | netlist check |
| 1.3 | HC-05 breakout | J8 1x6 socket: EN, VCC, GND, TXD, RXD, STATE | netlist check; **module pin order: verify (5.4)** |
| 1.4 | 6 V regulated input | XT60PW-M J1 -> F1 -> +6V | netlist check |
| 1.5 | LT1763-5 logic supply | U1 SO-8, input via D2/C5 hold-up | calc. sect. 5; **pinout: verify (5.1)** |
| 1.6 | One integrated two-layer PCB, 2 oz | 110 x 81 mm, 1.2 mm thick, stack-up F.Cu/B.Cu 70 um in the board file | `kicad/*.kicad_pcb` setup/stackup |
| 2 | D2 base, D3 shoulder, D4 elbow, D5 wrist pitch, D6 wrist rotation, D7 gripper | Nano pins 5-10 -> R1-R6 (330 R) -> J2-J7 pin 1 | netlist check; silkscreen "BASE D2" ... "GRIP D7" |
| 2 | D10 = RX from HC-05 TXD | Nano pin 13 -> J8 pin 4 (net BT_TXD) | netlist check |
| 2 | D11 = TX to HC-05 RXD via 1k/2k | Nano pin 14 -> R9 1k -> BT_RXD -> J8 pin 5; R10 2k BT_RXD -> GND (3.33 V) | netlist check; calc. sect. 7 |
| 3.1 | High-current connector + correctly rated fuse | XT60PW-M (keyed); 20 A ATO in FLR holder | calc. sect. 2; **ratings: verify (5.2, 5.3)** |
| 3.2 | 6 V rail feeds all servo connectors directly | top-layer +6V pour F1 -> bus -> every J pin 2 | power-rule check; copper measurement |
| 3.3 | LT1763-5 feeds Nano and HC-05 | U1 OUT -> +5V -> Nano pin 27 (5V) and J8 pin 2 | netlist check |
| 3.4 | Common ground | single GND net: bottom plane + top fill + stitching vias | DRC (no islands left unconnected) |
| 3.5 | Input/output caps, bulk servo caps, power indicator, transient protection | C6/C7/C8 (LDO), C1-C4 2940 uF bulk, C5 1000 uF hold-up, D3 (+6V) / D4 (+5V) LEDs, D1 SMBJ6.5A TVS | calc. sect. 5, 6, 8 |
| 3.6 | Servo power never through the Nano | Nano VIN unused; 5V pin fed by U1 only | power-rule check |
| 3.7 | Size from load calculations | 15 A worst case (6 x 2.5 A **reference**), fuse 20 A, copper for 20 A | calc. sect. 1-4 |
| 3.8 | MG996R 2.5 A is reference only | stated in calculations, schematic notes and here | **measurement required (6.5)** |
| 3.9 | LT1763 pinout/layout from the official datasheet | Datasheet not reachable from the design environment; pinout drawn from datasheet knowledge and flagged | **verify (5.1)** |
| 4 | Complete schematic | `kicad/masmax_servo_controller.kicad_sch`, PDF `outputs/pdf/masmax_schematic.pdf`: 6 functional blocks, labelled power nets (+6V, +6V_LOGIC, +5V, VIN_RAW, GND) | netlist check |
| 5 | Footprints, power distribution, pours, ground plane, spacing, mounting holes, silkscreen, USB access, antenna clearance, DRC | see section 3 | DRC, copper measurement, renders |
| 6 | Proteus ISIS / ARES / 3D / BOM / Gerber / PDF / report | ISIS/ARES: rebuild kit + guide (native files cannot be generated, see `proteus/PROTEUS_GUIDE.md` sect. 0); 3D: STEP + renders; BOM; Gerber + Excellon; PDFs; this report | `outputs/` |
| 7 | No invented pinouts / footprints / ratings / models | All footprints and all symbols except U1 come from the KiCad 7 library. Ratings that could not be checked against a datasheet are marked VERIFY in the BOM and here. Missing simulation models are listed in the Proteus guide. | section 5 |

## 3. Layout review

* **Power entry** (left edge): XT60 -> F1 -> D1 TVS and C1/C2 1000 uF on
  the fused side, all inside the +6V pour. The unfused VIN_RAW copper is
  7.6 mm wide and less than 10 mm long.
* **Servo bus** (top edge): solid top-layer +6V pour, at least 10.2 mm wide,
  running along all six headers. Each header's pin 2 is solidly connected.
  Pin 3 (GND) goes straight down into the unbroken bottom GND plane. C3/C4
  470 uF sit at the far end of the bus.
* **Ground**: the bottom layer is one uninterrupted GND plane. No tracks
  are routed on the bottom layer, so servo return currents have a direct,
  low-inductance path to J1. Only through-holes and vias pierce it.
* **Logic supply** (right): +6V is tapped at the far end of the bus. It
  passes through isolation diode D2 to the hold-up capacitor C5 and U1,
  and the LT1763 decoupling sits at the package. +5V goes to the Nano 5V
  pin and the HC-05.
* **Signals**: D2-D7 leave the Nano between its pin rows. Each route rises
  to its own channel and fans out to its header without crossing another.
  The 330 R resistors sit at the headers.
* **USB access**: the Nano's USB end is flush with the bottom board edge.
* **Antenna clearance**: the HC-05 socket is in the bottom-left corner.
  Mounted upright, the module's antenna end is about 25-37 mm above the
  copper plane, with no metal beside it. Keep metal arm parts and servo
  leads away from the module's antenna end.
* **Mounting**: 4 x M3, non-plated, isolated from GND, 3.45 mm keep-out.
* **Silkscreen**: joint name and Arduino pin at every header; S / + / -
  pin marks; XT60 + / -; HC-05 pin names; fuse rating; LED meanings; USB.
* **Thermal**: LT1763 dissipation is about 90 mW. At 15 A, I^2R in the
  bus is about 0.5 W spread over about 18 cm^2 of 2 oz pour.

## 4. Known limitations (by design)

1. **SoftwareSerial on D10/D11** (required pin assignment) disables
   interrupts while it receives each byte. This can stretch a servo pulse
   by up to about 1 ms at 9600 baud, seen as a brief twitch during
   Bluetooth traffic. The firmware keeps commands short. A later revision
   could move the HC-05 to D0/D1 (hardware UART).
2. **HC-05 TXD (3.3 V) to D10**: ATmega328P V_IH(min) is 0.6 x Vcc =
   3.0 V, so the margin is about 0.3 V. This normally works. A
   level-shifter footprint could be added in rev B.
3. **No reverse-polarity MOSFET**: polarity is enforced by the keyed XT60.
   If the input is reversed anyway, the TVS conducts and the fuse blows,
   but the servos see reverse voltage until it does.
4. The TVS protects against **transients only**, not against a wrong
   supply voltage held on the input.
5. The bulk capacitors **cannot ride through millisecond-scale stall
   currents**; the supply must deliver them.
6. **Thin LDO headroom.** 6.0 V minus the SS34 drop (about 0.4 V) leaves
   about 0.6 V for the LT1763. Full 5.00 V regulation needs the +6V rail at
   >= 5.7 V, which is the -5 % limit of the supply. Below that, +5V follows
   the rail down (the Nano runs down to about 4.5 V). Remedies, if needed:
   set the supply to 6.2-6.3 V, or use an ideal-diode controller in place
   of D2 (calc. sect. 5).

## 5. NOT verified - action required before ordering

The datasheet sites (analog.com, littelfuse.com, docs.arduino.cc,
towerpro.com.tw) were **not reachable** from the environment the design
was produced in. Each item below must be checked by a person against the
current manufacturer document.

| # | Item | What to check | Where it matters |
|---|---|---|---|
| 5.1 | **LT1763-5 S8 pinout** (custom symbol) | Pin Functions table: 1 OUT, 2 SENSE, 3 GND, 4 BYP, 5 SHDN, 6 GND, 7 GND, 8 IN. Also: SHDN may be tied to IN; minimum Cout and ESR range (with and without BYP cap); BYP capacitor value; dropout at 150 mA; reverse-input and reverse-output protection statements; thermal resistance of S8. | U1 symbol, C7/C8 values, calc. sect. 5 |
| 5.2 | XT60PW-M | continuous current rating (>= 20 A), and which pin is + and - on the housing. The design uses pad 2 = + / pad 1 = -, per the KiCad footprint silkscreen. | J1, silkscreen |
| 5.3 | FLR 178.6165 fuse holder + ATO fuse | holder current rating >= 20 A and PCB-thickness limit (KiCad library: <= 1.5 mm - the board is therefore specified as **1.2 mm**; confirm); fuse time-current curve | F1 |
| 5.4 | HC-05 breakout pin order | the board expects EN, VCC, GND, TXD, RXD, STATE (ZS-040 style). Compare with the print on your module. Also check its VCC range (3.6-6 V typical for breakouts) and whether RXD already has a divider. | J8 |
| 5.5 | **MG996R current** | **measure** running, peak and stall current per servo and for the whole arm motion (sect. 6); replace the 2.5 A reference value | fuse, supply, copper, calc. sect. 1 |
| 5.6 | SMBJ6.5A | VRWM 6.5 V, VBR, VC, peak pulse power | D1 |
| 5.7 | SS34 | Vf at 0.15 A, reverse leakage at 6 V | D2, calc. sect. 5 |
| 5.8 | Electrolytics | ripple-current rating, ESR, height (board-to-lid clearance) | C1-C5 |
| 5.9 | 10 uF X7R 1206 25 V | effective capacitance at 5-6 V DC bias >= LT1763 minimum Cout | C6, C7 |
| 5.10 | Servo header contact rating | >= 3 A per contact | J2-J7 |
| 5.11 | Fab capability | 2 oz outer copper with 0.2 mm trace / space, 0.3 mm drill | DRC rules |

## 6. Bring-up and acceptance tests (real hardware)

Use a current-limited bench supply. Record every result.

1. **Bare board.** Check continuity +6V-GND, +5V-GND and VIN_RAW-GND:
   no short (with capacitors fitted, expect a charging reading, then open).
   Check that Nano pins 27 and 4/29 are on +5V and GND, and that pin 30 is
   isolated.
2. **Power, no Nano, no servos, no HC-05.** Supply 6.0 V, limit 0.3 A, no
   fuse fitted, then with the fuse fitted. Expected: D3 and D4 on,
   +6V_LOGIC about 5.6 V, +5V = 5.00 V +/- 2 % at TP2, input current below
   20 mA.
3. **Logic.** Fit the Nano and the HC-05, limit 0.5 A. Expected: +5V stays
   in tolerance and the HC-05 LED blinks. Connect USB at the same time and
   check that the board and PC both still work (no back-feed).
4. **Firmware.** Upload `MasmaxArmController.ino` (D10/D11 are not the
   upload pins, so the HC-05 can stay fitted). Over USB at 115200, `?`
   should answer `POS 90 90 90 90 90 60 SPD 60 ENG 1`. Over Bluetooth at
   9600 the answer should be the same. Probe D11 / HC-05 RXD: about 3.3 V
   high level.
5. **One servo, then six.** Raise the limit step by step. Log the supply
   current with a current probe or a 10 mOhm shunt and scope at the XT60:
   * attach current of each servo (staggered every 250 ms);
   * running current during the worst-case arm motion;
   * stall current per joint (hold the joint gently, for under 2 s).
   **Replace the 2.5 A reference value with these measurements** and
   re-run `design/calc.py`.
6. **Supply sag.** Trigger the scope on +6V while all joints move
   together. Check that the minimum +6V stays above about 5.7 V (LDO
   regulating), or at least about 5.0 V (logic safe). A thermal camera or
   thermocouple on F1, J1 and the bus should show less than 20 C rise at
   the measured continuous current.
7. **Bluetooth under load.** Send commands while all servos move. Check
   that there are no resets and no lost commands, and watch for the
   pulse-stretch twitch (section 4.1).
