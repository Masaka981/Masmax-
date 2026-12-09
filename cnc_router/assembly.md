# Assembly instructions: DIY 4x8 CNC router, Rev B (tube-and-roller guides, sheet-metal gantry)

Read these together with the drawings:
- **CNC-02-1/-2**: exploded views. Balloon numbers are BOM item numbers.
- **CNC-03..07**: sub-assemblies.
- **CNC-08**: roller unit.
- **CNC-SM-xx / CNC-PP-xx / CNC-D-xx**: detail sheets.
- **CNC-E01**: wiring.

Part numbers such as (FR-14) are the numbers used in BOM.csv. Calculation references (calc §x) point to `calculations.md`.

## 0. Tools, consumables, torque table

**Tools:**
- Welder. Use MIG or stick: low current on the 2 mm frame tube, normal on 6 mm plate.
- Angle grinder with flap discs.
- Drill press.
- M5, M6, M8 and M10 taps.
- A 1 m steel straight-edge.
- 0.3 mm braided fishing line for string-lining.
- Dial indicator (0.01 mm) on a magnetic base.
- A 600 mm machinist level (0.05 mm/m).
- Feeler gauges (0.02-1 mm).
- Torque wrench, 5-60 Nm.
- 5 m tape.
- Spring scale (0-5 kg).

| Joint | Fastener | Torque (Nm) | Notes |
|---|---|---|---|
| Roller axle HW-12 (ISO 7380 M10 10.9 + nyloc) | M10 | **25** | clamps the bearing inner rings; more crushes the 4 mm clevis |
| Roller clevis SM-18 to the carrier plates | M8 8.8 + washer + nyloc | 22 | 2 per unit; slots allow ±2 mm before final tightening |
| FR-14 Y rail tube to FR-01 (through both tubes) | M8 8.8 | 20 | after string-lining and shimming |
| Z spine FB-03 to SM-05 | M10 8.8 (tapped 25 deep in FB-03) | 40 | 4 bolts, blue threadlocker |
| X carriage box plates SM-05/SM-19/SM-20 | M8 8.8 | 22 | |
| 86HS78 motor flange | M5 8.8 | 5 | |
| NEMA 23 flange | M5 | 4 | |
| BK12 / BF12 | M5 / M6 8.8 | 6 / 10 | after alignment |
| Ball nut flange | M5 8.8 x6 | 5 | blue threadlocker |
| Flange bearings BP-23 | M10 | 30 | |
| SM-02 / SM-16 Y drive plates to the side box | M8 8.8 | 22 | after pinion mesh shimming |
| Y drive spacers HW-10 | M8 | 20 | |
| Pulley / coupler set screws | M5 / M4 grub | 3 / 2 | on a flat or key, blue threadlocker |
| Racks to FB-04 hangers | M6 countersunk | 10 | |
| Spindle clamp BP-17 | M6 | 10 (clamp screw), 12 (mount) | |
| ER11 collet nut | | 20-24 | use two spanners |
| Levelling-foot lock nut | M12 | 40 | after levelling |

## 1. Frame weldment SA-1 (drawing CNC-07)

1. Cut all tube, flat bar and angle to **cut_list.csv**: square ends ±0.5 mm, deburred. Mark each piece with its part number.
   - The two Y rail tubes FR-14 (RHS 100x50x3, 3306 mm) must each be **one piece**.
   - Buy at least 3 lengths of 6 m RHS 100x50x3 and choose the straightest for FR-14 (calc §6). Lay each length on edge on a flat floor and stretch a string along it. Reject any length bowed more than 1.5 mm over 3.3 m.
2. Lay the two side tubes (FR-01) and the cross members (FR-02, 9 pcs, pitches on CNC-07) upside down on a flat floor. Shim the floor flat to ±1 mm first.
3. Tack only. Check the **diagonals of the top rectangle: difference ≤ 1 mm**. Adjust and re-tack.
4. Tack the legs (FR-04) square to the top (check two faces). Then tack the stretchers (FR-05/06/07) at 150 mm and the diagonals (FR-08/FR-09; cope the ends to fit).
5. Weld in a balanced sequence: short welds alternating left/right and front/back, letting each cool. Use a 3 mm fillet all round. Recheck the diagonals every 10 welds.
6. Weld the stringers (FR-03) on top of the cross members, and the rack hangers FB-04 to the outside of FR-01 (stitch 30 @ 150).
7. Turn the frame over and fit the levelling feet (SM-13 + BP-18). Level the top of the side tubes to **≤ 0.5 mm** (the shims in step 2.2 do the fine work).
8. Wire-brush, prime and paint the frame.

## 2. Y rail tubes and racks

1. **Running faces.** On each FR-14, grind the mill scale off four faces: top, inner side, outer side, and the outboard underside where the anti-lift rollers run. Use a flap disc held flat and do not dig in. Check each face with the straight-edge. Wipe with light oil. **Do not paint the running faces.**
2. **Lay, straighten, level.** Lay FR-14 flat on FR-01, centred 10 mm outboard of the side-tube centre (CNC-07).
   - Stretch a fishing line along the inner running face, 10 mm away from it, held on two blocks at the ends. Push or pull the tube until the gap to the line is the same everywhere, within **0.2 mm**.
   - Level the top face with the machinist level on the straight-edge. Put shim stock (HW-13) between FR-14 and FR-01 at each cross member. Target **≤ 0.2 mm over the length**.
3. **Bolt.** At each cross member, drill Ø9 through FR-14 and FR-01 together (vertical, through both walls of both tubes) and fit M8 bolts. Do **not** weld FR-14: welding bows it.
4. **Right tube.** Repeat for the right side. The two tubes must be **parallel within 0.3 mm**: measure the inner-face spacing at every cross member, nominally 1550 mm. Set their top faces **level with each other within 0.2 mm**. Check the diagonals between marks on the two tubes.
5. **Racks** (BP-09, 3 x 1000 per side): bolt the middle segment to the FB-04 hanger first.
   - Join the next segments using a spare piece of rack across the joint as a pitch gauge.
   - The pitch line is **22 mm from the rack back**. It must be parallel to the rail tube's outer face within 0.1 mm: run a dial along the rack face with its base on the rail tube.
6. Fit the Y limit posts PP-04 (on the rail tube top) with the sensors BP-19 and the bumpers PP-08.

## 3. Bed SA-5 (CNC-06)

Unchanged from Rev A:
1. Glue and screw the plenum MD-01 to the stringers.
2. Rout the vacuum grooves and the zone dividers, and seal them.
3. Lay the spoilboard MD-02 and fit the edge angles AL-01/AL-02 and the M8 inserts.
4. Surface MD-02 once the machine runs.

## 4. Roller units (CNC-08), 48 + 4 spare

1. Clevis SM-18 (laser-cut, 2 bends): check the inside gap is 22 mm and the two axle slots line up. Pass a Ø10 rod through both slots.
2. **Stack on the axle**, from the head:
   - clevis leg
   - spacer washer 10x16x1.5
   - 6200-2RS
   - 6200-2RS
   - spacer washer
   - clevis leg
   - washer
   - nyloc nut
3. Tighten to **25 Nm**. The legs close about 1 mm and clamp the inner rings. The outer rings must turn freely and smoothly.
4. Use bearings with normal clearance (CN). **Do not use C3.** Reject any bearing that feels rough.

## 5. Y gantry SA-2 (CNC-03)

1. **Side boxes**, one per side, 6 mm laser-cut plate. Tack them in a jig on a flat table: the outer side plate SM-01, top plate SM-04, inner plate SM-08, end plates SM-12 and web SM-14. Then fit the edge stiffeners FB-02 (30x8) inside the sloped edges of SM-01.
   - Check that the roller mounting faces are square and flat to **≤ 0.2 mm** before you weld.
   - Weld with short alternating runs.
   - The box must sit square: the inner faces of SM-01 and SM-08 must be parallel within 0.2 mm, and SM-04 must be at 90° to both.
2. **Beam.** Put the two side boxes on the Y rail tubes, held on temporary blocks at the correct height. Fit the two beam tubes FR-10 (RHS 100x50x3, 1826 mm, lying flat) between the side plates, at z 950 and 1150 (pitch 200).
   - Clamp a straight-edge along the X running faces (top of the upper tube, front faces). Tack both ends, check that the beam is square to the side boxes (≤ 0.3 mm over 300 mm), and stitch-weld the tubes to SM-01 and onto the web SM-14.
   - Grind the X running faces as in 2.1: the top of the upper tube, the bottom of the lower tube, and the front and rear faces of both tubes.
3. **Y roller units, 10 per side.** Mount them through the slotted holes in SM-04 (4 top units), SM-08 (2 inner), SM-01 (2 outer) and the strip SM-17 (2 anti-lift, under the outboard overhang of the rail tube).
   - The **top units carry the weight**: set them so the gantry rests level on all four.
   - **Side units (inner/outer):** fit the inner ones at the slot end nearest the tube. Slide the outer ones in until there is no play and the bearings turn by hand with light drag. That is about 120 N preload (calc §2), roughly 0.02 mm past contact. Tighten.
   - **Anti-lift units:** set **0.02-0.05 mm clearance** to the underside of the tube with a feeler gauge. They are a crash stop only, because gravity keeps the top units loaded in every cutting case (calc §3.1).
   - Push the gantry along the full length by hand. The force must stay constant, with no tight spots and no bearing turning freely. If a spot is tight, the tube is high there: re-shim FR-14 (step 2.2).
4. **Y drive (4:1 reduction, per side):**
   1. Press the bearings BP-23 onto the pinion shaft MC-01. Bolt bearing 1 under SM-02 (2x M10) and bearing 2 under SM-16.
   2. Fit the **60T** pulley (BP-21) on the shaft key between the plates. Fit the 4 spacers (HW-10) between SM-02 and SM-16 and bolt through.
   3. Fit the 86HS78 motor (BP-06) under SM-16 in its slots, with the 15T pulley (BP-20) on the 14 mm keyed shaft. Push the pulley up to about 2 mm from the motor flange: this keeps the radial load on the motor bearing low. Align the pulleys with a straight-edge across both flanges (≤ 0.3 mm offset).
   4. Fit the belt (BP-22, **425-5M-15**). **Tension:** push the belt at mid-span with **15 N** (1.5 kg on the spring scale); it should deflect about 1.6 mm. Lock the motor screws. Do not over-tension: the belt load on the motor shaft is about 190 N, against a rating of about 220 N (calc §7.2).
   5. Fit the split anti-backlash pinion (BP-08) on the top of the shaft. Set the spring to half preload.
   6. Bolt SM-02 to the side box. **Mesh:** add shim washers until the pinion is fully in mesh with no tight spot along the whole rack (turn it by hand from end to end). Torque to 22 Nm.
   7. Fit the pinion guard PP-07 and the motor covers PP-02.
5. **X screw and motor.**
   1. Bolt the risers FB-06 to the lower beam tube. Fit BF12 at the left end and BK12 at the right end.
   2. The X motor sits on the U-bracket SM-07, which is **welded to the outer face of the right side plate** SM-01. The motor is carried by the structure and does not hang on the screw.
   3. Fit the coupler BP-15 (14-10 mm) and the ball screw BP-10.
6. **Gantry square:** with the motors unpowered, push the gantry against both front Y bumpers.
   - Check the square with a 1000 x 1000 diagonal test. If needed, move one side by one rack tooth.
   - Target: **diagonals equal within 0.3 mm**.
   - Then set the two Y home switches so both sides trip at the same place. LinuxCNC gantry homing re-squares the gantry at every home.

## 6. X carriage SA-3 (CNC-04)

**Order matters:** the Z spine is bolted to the front plate **before** the box is closed around the beam.

1. Weld the Z column FR-13 (RHS 100x50x3, 540 mm) to the spine flat bar FB-03 (50x20), welding along the back face. Keep the column straight: tack, check, then stitch alternately. Grind the running faces of FR-13: front, back and both 50 mm sides.
2. Tap FB-03 M10 at the 4 positions given by SM-05 (transfer the holes). Bolt FB-03 to the front plate SM-05 with **4 x M10 at 40 Nm**. Check that the column is square to SM-05 within 0.1 mm per 100 mm on two faces.
3. Mount the 16 carriage roller units on SM-05 (front), SM-19 (rear) and the two SM-20 plates (top/bottom), 4 per plate.
4. Close the box around the beam: put the top and bottom SM-20 plates on the beam, bolt SM-05 and SM-19 to the SM-20 flanges, and fit the nut plate SM-06.
5. **Preload:** first the top/bottom pairs, then front/rear, as in 5.3. There must be no play at the tool when you rock the carriage by hand, and the carriage must roll the full travel with constant force.
6. Fit the ball nut on SM-06. **Align the screw:** with the BK/BF bolts loose, run the carriage by hand to each end and tighten the support there. Shim SM-06 so the nut runs without radial force. Check that the run-out at mid-travel is ≤ 0.05 mm.
7. Fit the X limit targets SM-15 and the X sensors (2 mm gap), and the drag-chain adapter PP-06.

## 7. Z axis SA-4 (CNC-05)

1. Fit BF12 (bottom) and BK12 (top) to the front face of FR-13, then the screw BP-11.
2. Assemble the moving box: front plate SM-09 and the two side plates SM-21. Fit the packers FB-05 under the front rollers, and the 12 roller units (2 stations 160 mm apart; at each station 2 front, 2 back and 1 each side).
3. Slide the box over the column from below, then preload the units as in 5.3. Bolt the nut bracket SM-11 to the ball nut.
4. Fit the motor shelf SM-10 on top of the column, the NEMA 23 and the coupler BP-15 (8-10 mm).
5. Fit the clamp BP-17 and the spindle BP-16.
6. **Tram the spindle:** put a dial in the collet on a bent rod and sweep a Ø150 circle on the surfaced bed. The front-back and left-right difference must be **≤ 0.05 mm**. Shim between SM-09 and the clamp.
7. Fit the dust shoe PP-01 so the brush is 3-5 mm below the collet nut. Its flat back clears the Z screw.

## 8. Electrical (CNC-E01)

1. Mount the enclosure on the frame end, away from the dust. All mains work must be done by a qualified electrician.
2. Wire the E-stop chain first and test it: pressing either E-stop must drop K1 and cut the motor PSU and the VFD.
3. **Motor wiring (86HS78-4204A14, from the label):** A+ red, A- green, B+ yellow, B- blue. Set the drivers to **4.2 A peak**, idle current 50 %, 1/8 microstep. NEMA 23: use its label current.
4. Keep the drivers **enabled when idle**. The Z box (15.6 kg) can back-drive the 5 mm lead screw (calc §7.4).
5. Run motor and sensor cables in separate drag chains or at least 100 mm apart. Connect the shields at the cabinet star point only.
6. Set the sensor gap to 2 mm from the target. Check each switch lights its input in LinuxCNC (HALshow).

## 9. Commissioning and checks

**First check the motor step angle.** The label suffix "-09" may mean 0.9°. Mark the shaft, send 200 full steps (driver set to full step), and see whether the shaft turns one revolution (1.8°) or half a revolution (0.9°). For a 0.9° motor, double the X and Y values below.

| Axis | Steps/mm (1.8°, 1/8 microstep = 1600 steps/rev) | Max velocity to set | Acceleration |
|---|---|---|---|
| X (SFU1610, lead 10) | 160.0 | **4.9 m/min** (screw critical speed, calc §7.3) | 800 mm/s² |
| Y1, Y2 (4:1, pinion PD 42.57) | **47.8584** (= 1600 / 33.4322) | 12-15 m/min | 500 mm/s² |
| Z (SFU1605, lead 5) | 320.0 | 3 m/min | 500 mm/s² |

1. Jog each axis slowly first. Confirm the direction, and that each limit switch stops the axis before the bumper. If a motor turns the wrong way, swap A+ and A- at its driver.
2. Home both Y joints and confirm that the gantry squares itself.
3. **Calibration:** cut a 1000 x 1000 square in MDF, or draw a 1000 mm line with a pen. Correct the steps/mm. The Y value is not a round number: start from the exact value above.
4. **Squareness:** the diagonals of the test square must be equal within 0.3 mm. If not, re-square the gantry (5.6).
5. **Circle test:** a Ø200 circle should be round within 0.1-0.15 mm.
   - Ovality at 45°: backlash, a loose pulley, or a roller unit without preload.
   - Flats at the quadrants: re-check the roller preload on that axis.
6. Surface the spoilboard (section 3). This also takes the beam sag (0.2 mm at the centre, calc §4) out of the work.
7. **First cuts:** 6 mm 2-flute, 18 000 rpm, 6 mm deep, 3.6 m/min. Stay at or below 0.12 mm/tooth on X moves (X is limited to 4.9 m/min).

## 10. Maintenance

- **Every 8 h of cutting:** vacuum the tube running faces and the racks. Wipe the running faces with a lightly oiled rag. Dust packed under a roller acts like a bump.
- **Weekly:** check that no roller turns freely when you rock each axis (a free roller means preload was lost: reset it). Lightly oil the racks. Check the belt tension and the set screws.
- **At 50 h, then monthly:** inspect the running faces for a polished or flaking track (calc §3.4). Check the gantry squareness with the test square, and the spindle tram.
- **Bearings:** replace on condition (rough feel or play). 6200-2RS bearings are cheap and stocked by local bearing shops; keep 8 spares.
- If the running faces wear, bond or tack 20 x 3 bright cold-drawn flat bar on them, and pack the roller clevises out by 3 mm with shims.
