# DragonDog stage 5: round (barrel) body, short and stiff hip abduction joints

**Status:** development model. Every automated check passes (`cad/dragondog/out/validation.md`).
As before, print the tolerance coupon and measure the PROV values in `out/params.md` before you print structural parts.

![hero](../../cad/dragondog/out/renders/hero_head_left_tail_curled.png)

**Drawing set:** `cad/dragondog/out/DragonDog_CAD_Documentation.pdf` (13 A3 sheets, revision E).

## 1. What changed

| Request | Stage 4 | Stage 5 |
|---|---|---|
| Body not box-shaped from the side; rounded like a dog's back and belly, no sharp or perpendicular corners | Flat-sided tray with an R5 belly edge, domed cover sitting on a vertical side wall, box-like stations | The whole body is one **superellipse "barrel" envelope**. Belly and back curve continuously into the flanks (exponent ≈ 3 at mid-body, so near-cylindrical), and blend to a flatter section at the stations for strength. Tray, cover, stations, caps, neck plate and rump fairing are all cut from the same envelope, so the seams are flush and nothing has a sharp edge |
| Hip abduction joint (the yellow joint where the leg meets the body) shorter, stronger, better looking | The 608 pair sat in a separate bolted cartridge in front of the station. About 30.7 mm of joint stood out of the body | The **two 608s sit directly in a thick (6 mm) station end wall**, backed by a flared external boss (Ø30.5, flared to Ø33.5 at the root, chamfered). The cartridge part is gone. The servo/coupler stack moves 14 mm into the body. Exposed joint length is **≈ 16.7 mm (was 30.7)**: less overhang, so less bending on the bearings |
| (follows from the above) | Open shoulder pod | **Closed shoulder pod**: an inner wall towards the body plus a bridge in front of the servo makes the pod a closed box, which is much stiffer in torsion. Its edges have R4 fillets |

**Unchanged:** body 280 × 105 mm (GIVEN), thigh 75 mm, MG996R in all 12 leg joints, two 608 per abduction joint
(Option A), PCB 105 × 70, 2 × XL4015, HC-05, L1 = 86.4 mm, hip axes x = ±132 mm, HOME / STAND poses, head, tail.

## 2. Flags: changes you should review

1. **`J_INSET` = 14 mm (PROV).** The abduction servo, horn and coupler move 14 mm toward the body centre
   (X_J0 87.5 → 73.5 mm). This is what makes the joint short.
2. **The tray between the stations is shorter: 169 → 137 mm.** The electronics had to be re-laid:
   - PCB 105 × 70 is now centred and raised 4 mm (`PCB_LIFT`), so its underside clears the rounded belly;
   - the 2 × XL4015 and the HC-05 now lie flat on a new **electronics shelf** (`elec_shelf`, z = 34 mm, 4 × M3) above the PCB.
     Wire runs are shorter, and the shelf is a new printed part.
   Build checks verify that the PCB (16 mm components), bucks (18 mm) and HC-05 fit inside the envelope, tray, shelf and cover.
3. **Station end wall 4 → 6 mm** (`STN_END_WALL`). It now carries the 608 pair.
4. **`abd_cartridge_x4` is removed.** The bearings press straight into the printed station. Print the station
   bearing seats with the coupon offsets. The coupler bore through the inner wall is **Ø23**, so you can press the
   inner 608 in from inside the station. The coupler lock pin is removed (the coupler is captured axially by the bearings and the hub).
5. **Latent stage-1…4 issue, now fixed:** the inner 608 (Ø22) could not physically pass through the old Ø21.5 bore. The new Ø23 bore fixes this.
6. **Shoulder pod is closed; the hip-pitch servo now goes in from outside**, before the hip cheek is fitted.
   The cheek is held by two screws through the new bridge in front of the servo (z = Z_A+7 and Z_A−5).
7. **The rear station narrows over x = 80–88 mm** (front: 100–108 mm) to make room for the rear pod. Its half-width beside the pods stays W_STN = 47.5 mm.
8. **Screw positions changed:**
   - station cap: (±71.5, ±38) and (±137.5, ±13);
   - tray-to-station: (±38, 12) and (±38, 52);
   - dorsal ridge tabs: x = −50…50 every 25 mm.
9. **Joint limits from the new CAD sweep:** θ1 −40…30° (unchanged from stage 4; with the box-shaped closed pod it
   was −40…25, and the rounded pod of revision b wins the 5° back), θ2 **−35**…130° (stage 4: −25…130; more forward swing), θ3 −130…−20° (unchanged).
   STAND (−15, 40, −80) and HOME are inside. Tail curl per direction (fraction of cable travel): up / down 100 %,
   up-left 50 % / up-right 50 %, left 70 % / right 70 %, down-left / down-right 80 % (rear legs checked at their wider θ1 range). Updated in `kinematics.py` and `matlab/dragondog_params.m`.
10. Front pod front face is now at x ≈ 178 mm (bridge in front of the servo). The automated head-vs-leg check covers it.

## 2b. Rounder shoulder pods (stage 5 revision b)

The shoulder pod carrying the hip-pitch MG996R is no longer a box with R4 edges:

- side profile (X-Z) is a rounded rectangle with **R10 corners** on a 25.1 mm tall pod, close to a full stadium (`POD_R`);
- outer face edges R3 (`POD_R_OUT`, keeps the flat seat under the servo ears);
- inner face edges R5 (`POD_R_IN`, leaves ≥ 1.8 mm wall at the servo-pocket corners);
- the cheek bridge and the hip-cheek arm follow the same rounded nose;
- hub-plate corners are R2.5; the rear pod's inboard beam has R5 corners.

Mass drops by about 9 % (front pod 43.6 → 39.6 cm³, rear 48.1 → 44.6 cm³). Wall at the servo pocket stays ≥ 1.8 mm.
**Flag:** the two cheek screws move from z = Z_A + 7 / Z_A − 5 to **Z_A ± 4.5** so the heat-set inserts keep ≥ 1.7 mm
wall inside the rounded nose. Material was only removed, so clearances can only grow. The full build was rerun: the rounded edge lets abduction reach +30° again (box pod: +25°).

## 3. Abduction joint stack (from the body outward)

MG996R (standing in the station) → horn → coupler (through the Ø23 bore) → **608 (inner, in the end wall)** →
**608 (outer, in the boss)** → hub (x 149.3–156.7) → 6 mm hub plate → shoulder pod.
Bearings: inner 608 at x 130.5–137.5 mm, outer 608 at x 141.5–148.5 mm (11 mm between centres, same as stage 4). Both now sit inside the station and boss, not in a bolted cartridge, so the load path from the hub to the body has no screw joint, and the hub is about 14 mm closer to the bearings.
The joint still has servo-gear backlash: it is **not** zero-backlash.

## 4. Assembly order (changed steps)

1. Press the inner 608 into the station end wall from inside, then press the outer 608 into the boss from outside (use the draw-bolt press).
2. Pass the coupler through both bearings and fit it onto the servo horn. Stand the servo in its slot and close the station cap.
3. Bolt the hub and hub plate to the pod. Slide the hip-pitch servo into the pod from outside, then fit the hip cheek with its two bridge screws.
4. Fit the PCB on its raised clamps, then the electronics shelf with the bucks and HC-05. Then fit the domed cover, the ridge and the rump fairing.

## 5. Printing

| Part | Orientation | Notes |
|---|---|---|
| Stations | Bottom down | Supports under the boss flare. Bearing seats: use coupon offsets |
| Tray | Bottom down | Supports under the rounded belly edge |
| Top cover | As exported | Supports under the dome |
| Electronics shelf | Flat | New part |

Everything else is as in stage 4 (`04_STAGE4_SIDE_SHOULDERS_TAIL.md`).

## 6. Validation

See `cad/dragondog/out/validation.md`: CAD-vs-FK, static interference, joint sweeps (legs, head, tail), electronics
packaging, mass and torque. Joint limits from the CAD sweep are in `out/joint_limits.md`.
