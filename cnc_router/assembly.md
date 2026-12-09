# Assembly instructions: DIY 4x8 CNC router

Read these with the drawings: **CNC-02-1/-2** (exploded views, balloon = BOM item), **CNC-03..07** (sub-assemblies), detail sheets **CNC-SM-xx / CNC-PP-xx / CNC-D-xx**, wiring **CNC-E01**. Item numbers in brackets, e.g. (FR-01), are part numbers in BOM.csv.

## 0. Tools, consumables, torque table

**Tools:** welder (MIG or stick, 2 mm wall: use 2.5 mm rod / 0.8 mm wire, low current), angle grinder, drill press, M5/M6/M8/M10 taps, a 1 m steel straight-edge (or the rail itself), dial indicator 0.01 mm on a magnetic base, a 600 mm machinist level (0.05 mm/m) or a good 0.3 mm/m builder's level, 5 m tape, feeler gauges, torque wrench 5-60 Nm.

| Joint | Fastener | Torque (Nm) | Notes |
|---|---|---|---|
| HGW35CC blocks to SM-01 / SM-05 | M10 8.8 + washer + nyloc | 40 | blue threadlocker if tapped |
| HGR35 rails into tapped FB-01/FB-02/FB-03 (8 mm steel, 1 d thread) | M8 12.9 | 25 | Tighten centre-out, 3 passes. Do not exceed: the 8 mm thread in S235 strips near 35 Nm |
| HGR20 rails into FR-13 rivnuts/tapped | M5 8.8 | 6 | |
| HGW20CC blocks to SM-09 | M6 8.8 | 10 | |
| NEMA 32 flange | M5 8.8 | 5 | |
| NEMA 23 flange | M5 | 4 | |
| BK12 / BF12 | M5 / M6 8.8 | 6 / 10 | after alignment |
| Ball nut flange | M5 8.8 x6 | 5 | blue threadlocker |
| Flange bearings BP-23 | M10 | 30 | |
| SM-02 to SM-01 (Y drive, pinion mesh) | M8 8.8 | 22 | after mesh shimming |
| Y drive spacers HW-10 | M8 | 20 | |
| Pulley / coupler set screws | M5 / M4 grub | 3 / 2 | on a flat or key, blue threadlocker |
| Racks into FB-04 | M6 countersunk | 10 | |
| Spindle clamp BP-17 | M6 | 10 (clamp screw), 12 (mount) | |
| ER11 collet nut | | 20-24 | use two spanners, never the spindle lock alone |
| Levelling feet lock nut | M12 | 40 | after levelling |
| Rivet nuts M5/M6 in 2-3 mm sheet | | 4 / 7 | max. or they spin |

## 1. Frame weldment SA-1 (drawing CNC-07)

1. Cut all tube, flat bar and angle to **cut_list.csv** (square ends ±0.5 mm; deburr). Mark every piece with its part number.
2. Lay the two side tubes (FR-01) and the cross members (FR-02, 9 pcs at the pitches on CNC-07) upside down on a flat floor. Shim the floor flat (±1 mm) first.
3. Tack only. Check the top rectangle **diagonals: difference ≤ 1 mm** over ≈ 3.6 m. Adjust and re-tack.
4. Tack the legs (FR-04, 19 pcs) square to the top (check two faces with a square), then the stretchers (FR-05/06/07) at 150 mm and the diagonals (FR-08/FR-09, cope ends to fit).
5. Weld in a balanced sequence: short welds alternating left/right and front/back, letting each cool. 3 mm fillet all round. Recheck the diagonals after every 10 welds.
6. Turn the frame over, fit levelling feet (SM-13 plate + BP-18) and level it: **side rail tops level to ≤ 0.2 mm over the length and ≤ 0.2 mm side to side** (machinist level on a straight-edge).
7. Weld the stringers (FR-03) on top of the cross members.
8. Weld the rail seat bars FB-01 onto FR-01 (stitch 30 @ 150, alternate sides). Then **flatten the top face of FB-01**: check with the straight-edge and feeler gauge; file/grind high spots to **≤ 0.05 mm per 300 mm**. This is the most important step for accuracy.
9. Weld the rack spacer bars FB-04 to the outside of FR-01.
10. Wire-brush, prime and paint. Mask FB-01/FB-04 tops and all tapped holes.

## 2. Y rails and racks

1. Lay the **left** Y rail (BP-01) on FB-01 as the datum. Push its reference edge against a temporary straight-edge clamped to FB-01, or align to a tight 0.3 mm fishing line using a dial. Target **straightness ≤ 0.05 mm per 1 m**.
2. Spot-drill through the rail holes, remove the rail, drill Ø6.8 and tap M8 into FB-01 (8 mm). Fit and torque (table).
3. Right rail: set **parallel to the left rail within 0.05 mm over the length** (rail span 1570 mm), measured with a dial on a block of the left rail and a spanning bar or a long gauge bar. Height difference between rails **≤ 0.1 mm** (level across). Drill, tap, torque.
4. Racks (BP-09, 3 x 1000 per side): mount the middle segment first. Join segments using a spare piece of rack (or the pinion) across the joint as a pitch gauge, so the tooth pitch continues across the joint. Pitch line **22 mm from the rack back**, parallel to the rail within 0.05 mm (dial on a Y block running along the rack face).
5. Fit the rack chip covers (AL-03) and the Y limit posts (PP-04 with BP-19 and PP-08) at both ends of each rail.

## 3. Bed SA-5 (CNC-06)

1. Plenum MD-01: three pieces of 18 mm MDF, glued at the joints. Glue and screw it to the stringers (FR-03): this makes the two boards act together (calculations §9).
2. Rout the vacuum grooves and the four zone dividers (CNC-06 diagram), seal the board edges and the grooves with diluted PVA (two coats). Fit the 4 zone valves and the PVC manifold (VC-02).
3. Lay MD-02 (bleeder / spoilboard). Fit the Al edge angles (AL-01/AL-02) in the routed rebate with wood screws. Fit M8 threaded inserts at the 150 mm grid (HW-01).
4. After the machine runs, **surface MD-02** with a 25-40 mm surfacing bit, 0.3-0.5 mm deep. Keep through-cuts ≥ 40 mm inside the bed edge (AL-02).

## 4. Y gantry SA-2 (CNC-03)

1. Weld the twin beam: two FR-10 tubes with the front web SM-14 and rear web SM-12 on a flat table. Clamp to the table and check twist **≤ 0.3 mm** across the ends before welding; weld in short alternating stitches.
2. Weld the X rail seat bars FB-02 to the front of both beam tubes. Flatten as in 1.8. Mount the two X rails (BP-02) **parallel within 0.02 mm, pitch 180 mm** (dial on a block of the upper rail reading the lower rail).
3. Weld the gantry feet: foot tube FR-11 + stub FR-12 + side gusset box (SM-04 x2 per side) to the beam ends, with the beam on its blocks. The beam must be square to the feet (check with a large square; ≤ 0.2 mm over 300 mm).
4. Bolt the four Y blocks per side (BP-03) to the carriage plates SM-01. Lower the gantry onto the Y rails and bolt SM-01 to the feet.
5. **Y drive (3:1 reduction, per side):**
   1. Press the bearings BP-23 onto the pinion shaft MC-01. Bolt bearing 1 under SM-02 (2x M10), bearing 2 under SM-16.
   2. Fit the 45T pulley (BP-21) on the shaft key between the plates. Fit the 4 spacers (HW-10) between SM-02 and SM-16 and bolt through.
   3. Fit the motor (BP-06) under SM-16 in its slots with the 15T pulley (BP-20). Align the pulleys with a straight-edge across both flanges (≤ 0.3 mm offset).
   4. Fit the belt (BP-22, 355-5M-15). **Tension:** push the belt mid-span with 15 N (1.5 kg spring scale); it should deflect ≈ 1.6 mm (1/64 of the span). Lock the motor screws. Do not over-tension: the motor bearing is rated ≈ 220 N.
   5. Fit the pinion (BP-08, split anti-backlash) on the top of the shaft. Set the anti-backlash spring to half preload.
   6. Bolt SM-02 to the SM-01 down-flange (2x M8). **Mesh:** move the whole drive with shim washers between SM-02 and SM-01 until the pinion is fully in mesh with no tight spot along the full rack length (rotate by hand end to end). Backlash with the split pinion: zero, smooth. Torque 22 Nm.
   7. Fit the pinion guard PP-07 and the motor cover PP-02.
6. **Gantry square (racking):** with motors unpowered, push the gantry against both front Y bumpers. Measure the diagonals from the tool position to two marks on the bed at the far corners (or use the 3-4-5 method with a tape: 600/800/1000 mm). Adjust by moving one side by one tooth if needed. Target: diagonals of a 1000 x 1000 square within **0.3 mm**. Then set the two Y home switches so both sides trip at the same place (LinuxCNC gantry homing squares the gantry at every home).

## 5. X carriage SA-3 and X screw (CNC-04)

1. Weld the Z columns FR-13 to SM-05, square within 0.1 mm per 100 mm (check two faces). Bolt the 4 X blocks (BP-04).
2. Mount the carriage on the X rails. Fit BK12 (motor end) and BF12 (other end) and the ball screw (BP-10) with the nut on SM-06.
3. **Align the screw:** with the BK/BF bolts loose, run the carriage by hand to each end and tighten the support there. Shim SM-06 so the nut runs without radial force. Check: the hand force to move the carriage must not change along the travel. A dial on the screw at mid-travel: run-out ≤ 0.05 mm.
4. Fit the motor on SM-07 with the 55 mm standoffs (HW-09) and the coupler (BP-15). Fit SM-15 targets and the X sensors (2 mm gap).

## 6. Z axis SA-4 (CNC-05)

1. Bolt the Z rails (FR-13 faces) parallel within 0.02 mm (dial on one block reading the other rail). Bolt SM-09 to the 4 blocks.
2. Fit BK12/BF12 on the FB-05 seat bars, screw BP-11, nut bracket SM-11, align as in 5.3.
3. Fit the motor bracket SM-10, NEMA 23 and coupler. Fit the clamp BP-17 and spindle BP-16.
4. **Tram the spindle:** put a dial in the collet on a bent rod, sweep a Ø150 circle on the surfaced bed: front-back and left-right difference **≤ 0.05 mm**. Shim between SM-09 and the clamp.
5. Fit the dust shoe PP-01 (brush down 3-5 mm below the collet nut).

## 7. Electrical (CNC-E01)

1. Mount the enclosure on the frame end, away from the dust. All mains work by a qualified electrician.
2. Wire the E-stop chain first and test it: pressing either E-stop must drop K1 and cut the motor PSU and the VFD.
3. Drivers: set current to the motor label (FLAG: depends on the motor bought), 1/8 microstep (1600 steps/rev).
4. Run motor and sensor cables in separate drag chains or ≥ 100 mm apart. Shields to the cabinet star point only.
5. Sensor gap 2 mm to the target; check each switch lights its input in LinuxCNC (HALshow).

## 8. Commissioning and checks

| Axis | Steps/mm (1/8 microstep) | Max velocity to set | Acceleration |
|---|---|---|---|
| X (SFU1610, lead 10) | 160.0 | 5.4 m/min (screw critical speed, fixed-supported) | 800 mm/s² |
| Y1, Y2 (3:1, pinion PD 42.57) | 35.8936 | 15-20 m/min | 500 mm/s² |
| Z (SFU1605, lead 5) | 320.0 | 3 m/min | 500 mm/s² |

1. Jog each axis slowly first; confirm the direction and that each limit switch stops the axis before the bumper.
2. Home both Y joints; confirm the gantry squares itself.
3. **Calibration:** draw a 1000 mm line with a pen in the spindle and measure with a steel rule, or cut a 1000 x 1000 square in MDF. Correct the steps/mm (Y is not a round number: use the exact value above, then fine-tune).
4. **Squareness test:** diagonals of the 1000 x 1000 test square within 0.3 mm. If not, re-square the gantry (4.6) and re-set the Y home switches.
5. **Circle test:** a Ø200 circle should measure round within 0.1 mm in X and Y. Oval in 45° means backlash or loose pulley; check the split pinion and the ball nut.
6. Surface the spoilboard (3.4).
7. First cuts: 6 mm 2-flute, 18 000 rpm, 6 mm deep, 3.6 m/min; check the chip load and the noise before going to 9 mm per pass.

## 9. Maintenance

- Every 8 h of cutting: vacuum the rails and racks, check the dust shoe.
- Weekly: grease the blocks (NLGI 2, 2 strokes each), lightly oil the racks, check belt tension and set screws.
- Monthly: re-check the gantry squareness (test square) and the spindle tram; check all rail bolts with the torque wrench.
