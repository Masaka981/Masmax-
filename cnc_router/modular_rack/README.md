# Modular 3D-printed helical rack m2: any length, pieces ≤ 300 mm

Same tooth form as the machine rack BP-09 and the test pinion TG-07: helical m2, β 20°, normal pressure angle 20°,
section 24 x 24, pitch line 22 mm from the back face. Pieces line up end to end with **continuous pitch**, so you can build any length.

![chain](png/RK_01_chain.png)

## How the pieces line up
- **Whole number of pitches:** every piece is an exact number of transverse pitches long (pt = π·2/cos20° = **6.6864 mm**). The helical teeth repeat every pitch, so pieces placed shoulder to shoulder continue the pitch exactly. The end cut goes through a tooth; the two halves meet and form one full tooth.
- **Dovetail joint below the tooth roots**, so the teeth are not weakened:
  - The tongue is on the right (+X) end: 10 mm long, 8 → 12 mm high, and it runs across 22 of the 24 mm face width.
  - The socket is in the left end of the next piece; its last 2 mm are closed, forming an end wall.
  - **Slide the next piece on sideways (across the face width) until the end wall stops on the tongue.** The faces are then flush. The dovetail fixes the height and stops the pieces pulling apart.
  - Pieces print **lying on their side**, teeth horizontal, so the tooth profile is in the layer plane (best tooth shape) and the dovetail has no overhang.
  - Along X the joint can open 0 to about 0.7 mm. This absorbs printer length error. Set the exact pitch with the joint gauge, then tighten the bolts.
- **Piece types** (max 300 mm including the tongue):

| Type | Ends | Max teeth (length) | Standard file |
|---|---|---|---|
| S start | plain left end, tongue right | 43 (287.5 + 10 tongue = 297.5 mm) | `stl/RK-S43_RH.stl` |
| M middle | socket left, tongue right | 43 (297.5 mm) | `stl/RK-M43_RH.stl` (print as many as you need) |
| E end | socket left, plain right end | 44 (294.2 mm) | `stl/RK-E44_RH.stl`, or a custom length from the planner |
| X single | both plain | 44 | planner |
| G8 joint gauge | 8-tooth inverted rack | - | `stl/RK-G8_joint_gauge_RH.stl` |

LH versions are in `stl/*_LH.stl`. Use the same hand as your pinion; right-hand (RH) teeth lean like a normal screw thread. RH matches the test pinion TG-07.

- **Mounting:** use either method:
  - M5 heat-set inserts (Ø6.4 x 10) in the back face, 20 mm from each end and at most 90 mm apart.
  - Ø5.5 holes across the face width, counterbored Ø9.5 x 5, between the inserts, for bolting to the side of a bar or angle.

![joint](png/RK_02_joint_back.png)

## Any length: the planner
```
cd cnc_router/modular_rack
python3 modular_rack.py --length 2500            # RH, max 300 mm per piece
python3 modular_rack.py --length 1800 --hand LH --max 250
```
It writes `plans/L<length>_<hand>/plan.md` (the piece order, positions and quantities) and the STL files for that rack: S43, as many M43 as needed, and one end piece with the remaining teeth.
If the last piece would be very short, it shares the teeth with the previous one. The total is rounded up to whole teeth; cut the plain end if you need an exact length.

Ready-made plans (RH):

| Length | Pieces | Actual length |
|---|---|---|
| 500 mm | S38 + E37 | 501.5 mm |
| 1000 mm | S43 + 2x M43 + E21 | 1003.0 mm |
| 2000 mm | S43 + 5x M43 + E42 | 2005.9 mm |
| 3000 mm (machine Y rack length) | S43 + 9x M43 + E19 | 3002.2 mm |

## Checks (`check_modular_rack.py`, results in `RK_check.txt`)
- Dovetail at the butt joint: **0 mm³** overlap. The joint can open up to **≈ 0.7 mm**; height play is less than 0.3 mm. The end wall stops the sliding piece exactly flush (pushing 0.1 mm further collides).
- Tooth band of S43 + M43 + E21 compared with a one-piece rack of the same length: **0.000 mm³ mismatch**, so the pitch is continuous across the joints.
- Test pinion rolling across a joint: **0 mm³** interference at every step.
- Joint gauge: seats with 0 overlap on a correct joint. On a joint opened by 0.3 mm it does not seat (58 mm³ overlap), so it finds the error.

![gauge](png/RK_03_joint_gauge.png)

## Print and assemble
1. **Material:** PETG or PA-CF. Print **on the side face, as the STL is oriented** (teeth horizontal), straight along X or Y on the Kobra 3 Max (420 mm bed). Use the settings in `../print_profiles/rack_fast.ini`: 0.28 mm layers, 3 walls, 20 % gyroid. That is about **2 h 57 min per 297.5 mm piece** (see `../print_profiles/PRINT_TIMES.md`); the teeth are solid walls. No supports needed; the socket end wall is a short bridge.
2. **Calibrate first:** print one M43 and measure over 40 teeth with calipers. The distance should be **267.46 mm** (40 x 6.6864). If it differs by more than 0.3 mm, set the X/Y scale in the slicer, for example 100.15 %. Turn on elephant-foot compensation, or the socket mouth will be tight.
3. Melt in the M5 inserts.
4. Lay the base bar or board straight, using a string line or straight edge. Bolt the S piece. Slide M onto the tongue sideways until it stops, then push it back against the shoulder.
5. Press the **joint gauge** across the joint, so its teeth sit fully in both pieces. Tighten the M piece's bolts, then remove the gauge. Repeat for each joint, and finish with the E piece.
6. Run the pinion along the whole length by hand: no tight spot or knock at the joints.

## Strength
Tooth bending at the machine's cutting demand (273 N per side), Lewis method: about 12 MPa in the rack teeth and about 17 MPa in a printed pinion.
That is OK for PA-CF but marginal for PETG. A printed rack is for tests, light machines or the stage-1 build at light cuts. The steel rack BP-09 stays the recommendation for the CNC.
Limit the motor current when running a printed pinion (see `../test_gearbox/TEST_GEARBOX.md`).

⚠ Not verified: your printer's length accuracy (calibrate, step 2), the long-term creep of printed teeth under load, and the allowable stress of your filament.

## Files
| File | Content |
|---|---|
| `modular_rack.py` | parametric generator and planner (pitch, section, joint size, clearances at the top) |
| `stl/`, `step/` | standard pieces S43 / M43 / E44 and gauge, RH and LH |
| `plans/` | ready plans 500 / 1000 / 2000 / 3000 mm with their STL |
| `check_modular_rack.py`, `RK_check.txt` | joint, continuity and rolling checks |
| `png/` | renders |
