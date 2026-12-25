# Cutting, gluing and folding stations

![Assembly](stations/assembly.svg)

Build and test these three as separate units on a bench, **turned by hand**, before fitting the motor. They bolt to the main frame later without changes.

Positions: **x** along the paper from the cut line, **y** across from the fixed side of the bag, **z** height above the floor. The paper runs at z = 990. The fixed side is 200 mm from the inside of the left frame rail.

## Settings

| Setting | Rule | Small | Medium | Large |
|---|---|---|---|---|
| Seam glue wheel centre, y | -(G + 40) | -80 | -110 | -120 |
| Bottom glue pad width (printed) | W - G - 20 | 40 | 50 | 100 |
| Bottom glue pad centre, x | G / 2 | 20 | 35 | 40 |
| Bottom glue pad centre, y | W / 2 | 50 | 70 | 100 |
| Arm shafts above and below z = 990 | G / 2 + 12 | 32 | 47 | 52 |
| Upper arm reach past the bag edge | G - 2 | 38 | 68 | 78 |
| Lower arm reach past the bag edge | G / 2 - 12 | 8 | 23 | 28 |
| Moving side tuck pivot, y | W + 12 | 112 | 152 | 212 |

For an in-between size, use the next smaller set of arm plates and print a new glue pad. **Keep W at least G + 40.** On squarer bags the bottom flaps come to a point and there is no room for a reliable glue patch.

## 1. Cutting station

A raked blade on a moving beam slides past a fixed blade, like scissors. The cam pulls it down and springs lift it, so it stays open if a cable or link fails.

| Item | Value |
|---|---|
| Stroke | 25 mm (12.5 mm cam lift x 2:1 lever) |
| Paper opening, blade up | 6.2 mm |
| Overlap, blade down | 2 mm |
| Cutting force | about 130 N sharp, 520 N very dull (calculated) |

**Weld**
1. Lower beam: 390 mm RHS across the paper, x = -55 to -5, z = 930 to 980.
2. Weld a 60 mm RHS stub to its downstream face at each end, centred at y = -65 and y = 265.
3. Moving beam and yoke: 390 mm RHS each. Do not weld them to anything.
4. Weld with the parts clamped flat, then check the blade faces are straight within 0.1 mm. File or shim if not.

**Lathe**
- 2 guide rods: 16 mm x 400, M12 thread 30 mm long at both ends, shouldered to clamp the beam and yoke.
- 2 bronze bushes: 22 mm OD x 56 long, 36 mm flange, bore 16 H8. They pass vertically through the stubs at x = 30. Bore after fitting so both are parallel, 330 mm apart.
- Lever pivot, 12 mm, with a 16 mm OD bush. Roller pins, 15 mm, for the 6202 bearings.
- 5 cam hubs: 30 mm bore, 8 mm keyway, 4 holes M6 on 60 mm PCD.

**Assemble**
1. Fit rods, bushes, beam and yoke. The beam must slide down under its own weight without sticking.
2. Fit the lower blade, edge at z = 990. Its countersunk screws must sit below the surface.
3. Fit the upper blade. The **low corner is at y = -20**. Shim to 0.05 mm or less between the blades along the whole length.
4. Bolt an 18 mm wood or plastic block, 200 x 44 mm, with 4 mm foam below it, under the moving beam. It backs up the glue pad.
5. Fit two springs from yoke to lower beam, about 100 N in total with the blade up.
6. Join yoke and lever with an M10 rod with left/right or slotted ends. Set 2 mm overlap at the bottom.

## 2. Gluing station

**Seam glue.** A 60 mm wheel, 12 mm wide with a fine knurl, turns in a tray under the flat web at x = -1050 (100 mm after the feed roller). It is chained 1:1 to the feed roller, so its rim runs at paper speed. It glues the underside of the flap, which ends up inside the seam. A scraper set to 0.1 mm controls the film. Lower the tray whenever the machine stops.

**Bottom glue.** The pad rests under the glue surface and rises 25 mm as the blade falls. It stamps a 20 mm deep patch on the tube while the paper is still. A rack on each guide rod turns a pinion, which lifts a rack on each leg of the pad frame, so no extra cam is needed.

**3D print** (PETG)
- Glue pads: 20 mm long (x), widths above, 25 mm high including a foot that screws to the pad frame. Ribs 3 mm wide, 3 mm apart, 3 mm deep. The foot offset puts the centre at x = 20, 35 or 40; the frame is at x = 30.
- 2 pinions: module 1.5, 16 teeth, 10 mm wide, 8 mm bore, axis at y = -46 and y = 246, z = 895.
- 4 racks: module 1.5, 50 mm long.
- Bottom glue tray: outside x = 6.5 to 58.5, y = -19 to 219, z = 931 to 974. Walls 2 mm along the long sides and 3 mm at the ends. Print in two halves or fold from thin sheet. Keep the glue level at z = 967 to 970.

**Order of fitting:** tray, frame over the tray, racks, then the pad. Turn by hand and check that the frame never touches the tray, the foam block or the beam.

## 3. Folding station

Four arms swing 90 degrees. A 25 mm cable pull from each cam lever turns a 32 mm drum; a spring opens the arm again. Motorcycle brake cable works.

| Step | What happens |
|---|---|
| 1 | Side tucks push both side flaps in |
| 2 | Lower arm folds the lower flap up. Its reach stops short of the wet glue |
| 3 | Side tucks and lower arm move out |
| 4 | Upper arm folds the upper flap down onto the glue and holds for 1.5 s |

`build.py` checks that these arms never touch each other through a full turn. The smallest calculated gap is 1.2 mm, between the upper and lower arm on the small bag, so **timing and arm positions matter**.

**Parts**
- 2 side plates at y = -45 and y = 245, bolted to a support beam. The wide slots are at x = 188.
- 2 main arm shafts, 10 mm x 330. 2 tuck shafts, 10 mm x 48, upright, at x = 188.
- 4 printed or lathe-made bearing blocks for the main shafts, clamped through the narrow slots.
- 4 printed hubs for the main arms, 20 mm wide, at y = 20 and y = 80. The arm plate's paper side sits 11.5 mm from the shaft centre. Bolt centres past the bag edge: 20.5 mm (upper), -24 mm (lower, behind the shaft).
- 2 printed tuck hubs, same 11.5 mm offset, on C-shaped brackets. One is fixed, one slides with the width.
- 4 cable drums, 31.8 mm at the cable centre.

**Set up**
1. Slide the mandrel until its face is at x = 200, and lock it.
2. Set the arm shafts with a gauge block, then the arm reach.
3. Closed, each arm must stop 0.5 mm from the mandrel face. Fit a stop screw to each.
4. Fit a strong extension spring in line with each cable, so a jam stretches the spring instead of bending the arm.

## Cams

`stations/cams.dxf` has four profiles. Cut on the CNC, bolt to the hubs with the 4 mm marks in line, and fit so the shaft turns **clockwise as drawn**. If you look from the other end, flip all of them.

Key all cams from one mark. The shaft centre is x = 285, z = 420.

## Bench tests, by hand crank

Fit the blade guard first: a fixed cover with a paper slot no higher than 6 mm, at least 100 mm before the blade. Never reach in with the crank fitted. Take the crank off before any adjustment.

| Test | Pass |
|---|---|
| Turn 20 times with no paper | Nothing touches |
| Cut 20 hand-made tubes per size, with gussets in | Clean cut, no torn plies |
| Stamp glue on 20 tubes | Patch the right size, no drips, none on the rails or lower arm |
| Seam stripe on 5 m of web | Even, inside the 20 mm flap |
| Fold 20 bottoms, tube put on the mandrel by hand | Square, flat, corners tucked |
| Hold for a counted 1.5 s, then release | Bottom stays shut |
| Dry, then load 5 bags per size with 1 kg | No bottom opens |

If the 1.5 s hold fails, change the glue before changing any metal.

## Still to design

- Jaws, mandrel slide and its cam, support rails and bag drop. Move the mandrel and tube by hand for the bench tests.
- The tube former and gusset plates' mountings.
- Printed parts are given as sizes, not as print files.
- Full guards, which must be fitted with their interlock switches before the motor is connected.
