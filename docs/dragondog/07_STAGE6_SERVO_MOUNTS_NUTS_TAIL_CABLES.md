# DragonDog stage 6: MG996R held by all 4 ear holes, M3 nuts everywhere, tail cables modelled

**Status:** development model. Result of the full build: `cad/dragondog/out/validation.md` (summary in section 6).
As before, print the tolerance coupon first. It now also tests the M3 nut traps.

**Drawing set:** `cad/dragondog/out/DragonDog_CAD_Documentation.pdf`, revision G (20 A3 sheets). It has two new sheets:
- **DD-260-01** MG996R mounting (4 ear holes) and M3 nut traps;
- **DD-460-01** tail cable routing and drum winding.

## 1. What was asked and what changed

| Request | Stage 5 | Stage 6 |
|---|---|---|
| The MG996R is mounted by its **4 ear holes** (user drawings), not 2 | Abduction servo: ear tab in a slot, held down by the cap (no screws). Hip and knee servos: ears screwed into 4 inserts, at a hole pitch (49.5) that did not match the servo | All 12 MG996R are fixed through **all 4 ear holes at 48 × 10 mm** with M3 screws and nuts. Details in section 2 |
| **M3 nuts all over** (M4/M6/M8 only where reasonable) | ~90 heat-set inserts | **No inserts left.** 96 M3 screws go into 96 M3 nuts in printed hex pockets or side slots. M6 stays at the 12 pivot bolts (through the 608s). See section 3 |
| Show how the **thread runs over the tail and round the drive pulley** | The cables were only described in text, and the up/down cables would have run through the left/right servo | The 4 cables are modelled as 0.8 mm threads, from the drum anchor through the groove wrap, eyelet, PTFE liner and the 10 segments to the knot. They are rendered in blue and drawn to scale on sheet DD-460-01, and the build checks their clearance and travel. See section 4 |

## 2. MG996R dimensions and the three mounts

Values from the two supplied drawings (photo 1 / photo 2) and what the model uses:

| Dimension | Photo 1 | Photo 2 | Model | Note |
|---|---|---|---|---|
| Case length | 40 | 40.8 | 40.7 | unchanged |
| Case width | 20 | 20 | **20.0** (was 19.7) | pockets grow by 0.3 |
| Length over ears | 52.8 | 53.4 | **53.4** (was 54.5) | |
| Ear hole pitch along | 47.8 | 48.2 | **48.0** | printed holes d3.4 in d4.4 ear holes: ±0.5 float covers both |
| Ear hole pitch across | 10.2 | 9.9 | **10.0** | |
| Ear hole diameter | – | 4.4 | 4.4 | |
| Ear thickness | – | 2.5 | 2.5 | |
| Case bottom to ear underside | 26.5 | 26.7 | **26.7** (was 27.0) | |
| Case bottom to spline top | – | 38.4 + 3.5 = 41.9 | 42.9 (kept, PROV) | **flag:** photo 2 is 1 mm shorter. Measure your servos and set `SV_H_SPLINE` |

**Mounts:**

1. **Abduction (standing in the station):** the servo is bolted on the bench to **two ear bars** (new part
   **DD-113-01**, 8 per robot, all identical). Each bar takes 2 × M3×8 through one ear tab, with the nuts in hex pockets
   on the bar's underside. The servo and its two bars then drop into a new slot in the station. The slot is 21.4 mm wide,
   its corners are chamfered, and it leaves at least 1.5 mm of wall everywhere below the top 1.5 mm. A rib on the station
   cap clamps the upper bar.
2. **Hip pitch (lying in the shoulder pod):** 4 × M3×12 from outside through the ears. The nuts slide into 5.8 × 2.7
   slots that open on the pod top (upper holes) and bottom (lower holes), 7 mm below the ear seat.
3. **Knee (in the thigh):** 4 × M3×12 from the ear side (inner face). The nuts slide into slots that open on the thigh
   side faces, 2.5 mm below the outer face. This keeps them clear of the knee-bolt head pocket and the 608 land.

Screws and nuts are included in the model and in every interference and motion check.

## 3. M3 nuts instead of inserts (fastener schedule)

| Joint | Screw | Nut trap | Qty |
|---|---|---|---|
| Abduction servo ears | M3×8 | hex pocket in the ear bar | 16 |
| Hip servo ears | M3×12 | slot from the pod top / bottom | 16 |
| Knee servo ears | M3×12 | slot from the thigh sides | 16 |
| Hip cheek → pod bridge | M3×14 (was 2 inserts) | slot from the bridge top / bottom | 8 |
| Station cap | M3×14, rear outer pair M3×16 (through the rump) | slots at z 55 | 8 |
| Tray → station | M3×8 | hex pocket 3.5 deep on the servo side of the rear wall (fit before the servo) | 8 |
| PCB clamps | M3×10 | slot from the pillar side | 4 |
| Electronics shelf | M3×8 | slot from the rail inner face | 4 |
| Buck converters on the shelf | M3×10 (were self-tapping) | hex pocket under the shelf | 8 |
| Head halves | M3×10 | hex pocket at the inner end of the split boss | 3 |
| Head pivot | M3×16 button | hex pocket in the pivot boss | 1 |
| Tail mount | M3×10 | slot from the flange side edge | 4 |
| **Total** | **96** | **96 nuts** | |

**Kept as they are (flag):**
- M6 at the 12 pivot bolts.
- M2 for the servo-horn screws: the stock MG996R and SG90 horns have M2-size holes. An aluminium 25T horn with M3
  holes can be fitted later; the coupler and thigh-hub holes would then grow to d3.4.
- M2 self-tapping screws for the SG90/MG90S ears, which only take M2.
- The 8 M3 crank/link pins (DD-B14) were already M3 with captive nuts.

**Nut trap sizes are PROV:** AF 5.8 and slot thickness 2.7 (`M3_TRAP_AF`, `M3_TRAP_T`). The coupon (DD-900-10) now has
hex pockets and side slots at AF 5.6 / 5.8 / 6.0, plus a 2.6–2.9 slot-thickness gauge.

## 4. Tail cables: how each thread runs

![cables](../../cad/dragondog/out/renders/tail_cables_iso.png)

- **Drum A (up/down)** is the high drum, next to the body centre. **Drum B (left/right)** is the low drum, next to the
  end wall. **Flag:** the up/down servo is raised 18 mm (case bottom z 5 → 23). In stage 5 the up/down cables, leaving
  drum A at z 35–39, would have run straight through the left/right servo (z 14–41). They now run at z 53–57, above
  drum B and the left/right servo.
- Each drum has 2 grooves, one per cable of the pair, widened 1.2 → 1.6 mm. Each cable is anchored by a figure-8 knot
  in a seat on the drum top. From the knot it runs down a vertical hole and out a radial hole into its groove, and lies
  **200°** round the groove. Cables leaving the +y side wrap anticlockwise (seen from above), cables leaving the −y side
  wrap clockwise. So turning a drum pays one cable of its pair out and takes the other in.
- From the tangent point each cable runs straight to the end wall. The **down** cable first passes a PTFE eyelet on a
  post of the cassette, which turns it down past drum B.
- At the end wall each cable enters an **11.5 mm PTFE liner** (2.5 × 1). The liner runs through the wall hole into the
  stop in the tail mount. These liners replace the long sheaths of the stage-5 BOM: the mount is rigid on the wall, so
  no flexible sheath is needed.
- The cable then passes through the mount and the slanted holes of segments 1–10 at a constant clock position (up = top,
  left = robot left). It leaves segment 10 through a new radial knot exit and is knotted in a seat on the surface.
  **Fix:** the stage-5 knot pocket was inside the part and could not be reached.
- **Sense:** turning drum A anticlockwise (from above) takes in UP and pays out DOWN, so the tail curls up. Turning drum
  B anticlockwise takes in RIGHT and pays out LEFT, so the tail curls right. Check the sense on the bench and set the
  signs in the firmware.
- **Travel:** a full curl changes the cable length by about 18.1 mm on the pulling cable and 18.2 mm on the other, about
  90° of drum. With 200° wrapped at zero, at least 110° stays on the drum and no cable winds past 290°, so the groove
  never overlaps itself.

The winding steps are on sheet DD-460-01.

## 5. Other flags

1. **Station cap screws moved:** outer pair (137.5, ±13) → **(132.2, ±16.5)**, so their nut slots open into the central recess.
2. **Tray screws moved:** (±38, 12/52) → **(±30, 14/52)**, so their nuts sit on the servo side of the station rear wall.
3. **Tail mount flange 4 → 6 mm**, to hold the nut slots.
4. **Head split bosses Ø7.5 → Ø9**, to hold the nut pockets.
5. **PCB pillars 4.5 mm longer inboard**, to hold the nut slots.
6. **Buck standoffs Ø6.5 → Ø7.5** (M3 + nut instead of self-tapping).
7. New part **DD-113-01** (ear bar, ×8).
8. BOM:
   - DD-B16 is now an M3 screw list (96 screws);
   - DD-B17 is now 96 M3 nuts (were heat-set inserts);
   - DD-B20 is now 4 liners of 11.5 mm plus a 5 mm eyelet.

## 6. Validation

Full build (`build.py`, about 4 h 10 min): **every check passes (FAIL = 0)**. Details: `cad/dragondog/out/validation.md`.

- **CAD vs FK:** 0.0000 mm error at all four feet, the head and the tail.
- **Static interference at HOME:** 192 bodies and 18 332 pairs, including all 96 M3 screws, the nuts, the 8 ear bars, the
  cables, the eyelet and the liners. Result: **0 intersections**.
- **Joint limits:** sweeps plus all 27 (min, HOME, max) corners, front and rear leg. **Flag, changed from stage 5:**

  | Joint | Stage 5 | Stage 6 | Why |
  |---|---|---|---|
  | θ1 | −40…30 | −40…30 | unchanged |
  | θ2 | −35…130 | **−30…130** | the sweep finds the first contact (pod group vs thigh) at −40°; with the 5° margin the limit is −30 |
  | θ3 | −130…−20 | **−135…−20** | the thigh is now clear to −140° |

  STAND (−15, 40, −80) and HOME stay inside. The walking box (60/60) and single-leg lift still pass. Updated in
  `kinematics.py` and `matlab/dragondog_params.m`.
- **Head:** 156/156 poses clear, and clear of the front legs at their limit corners.
- **Tail:** the curl limits are the same as stage 5 (up/down 100 %, left/right 70 %, diagonals down 80 % / up 50 %).
- **Tail cables:** 0 contacts, straight and at the curl limit in all 8 directions. Each cable stays clear of everything
  except its own groove, anchor hole, eyelet, liner and segment holes.
- **Cable travel:**
  - pay-out up to 18.2 mm, against 36.4 mm allowed;
  - take-up up to 18.1 mm, against 28.3 mm allowed;
  - zero-pose wrap 200°.
- **Packaging:** the PCB, both XL4015 and the HC-05 still fit.
- **Torque:** the head and tail servos are within their limits.

Joint limits: `out/joint_limits.md`.
