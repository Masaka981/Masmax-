# DragonDog: 3-DOF leg redesign (brief §13)

**Status:** superseded in part by stage 4 (`04_STAGE4_SIDE_SHOULDERS_TAIL.md`): the hip-pitch servo now lies in a side pod, X_H = 132, L1 = 86.4, and all knees point backward. The joint mechanisms, servo choice and bearing concept described here still apply. The CAD in `cad/dragondog/` is at stage 4. Every check in `cad/dragondog/out/validation.md` passes.
Values tagged PROV in `out/params.md` (servo, horn, shank length, electronics) are still placeholders until measured.
**Only the tolerance coupon should be printed until those are confirmed.**

![iso](../../cad/dragondog/out/views/iso_HOME.png)

---

## 1. Architecture

There are 12 × MG996R servos, 3 per leg. The four legs are mirror images: FL and RR use the "A" parts, FR and RL use the "B" parts.

| Joint | Axis | Servo location | Support | Drive |
|---|---|---|---|---|
| **1 Hip abduction/adduction** | Body **X** (fore-aft) | In the body end station, standing (long axis vertical), output facing forward on front legs and backward on rear legs | **Two 608 bearings** in a bolt-on cartridge on the station end wall (Option A). This is the body-to-shoulder joint the brief requires | Spline → horn → coupler → M6 bolt clamped through both inner races. The servo transmits torque only |
| **2 Hip pitch** | **Y** in the shoulder frame (rotates with joint 1) | In the **shoulder bracket**, standing, output facing outward | Spline on the inner side plus **one 608** in a bolt-on outer **cheek**. The thigh is carried between two supports (a yoke) | Horn bolted directly to the thigh hub |
| **3 Knee pitch** | **Y**, at the end of the thigh | In the **thigh**, close to the hip (low leg inertia) | Knee pivot on **one 608** in the shank hub, on an 8 mm sleeve over an M6 bolt fixed to the thigh | **Parallelogram (1:1)**: the servo crank and the shank "elbow" crank have the same radius (16 mm) and are joined by a coupler parallel to the thigh |

The hip abduction axis (X) and the hip pitch axis (Y) **intersect** at the hip origin H. This gives a closed-form IK.

**Why a parallelogram knee?** The knee servo rides on the thigh, so the knee angle **equals** the servo crank angle (offset by β). The mapping is linear and independent of hip pitch, which keeps control simple in MATLAB/Simulink. Its heavy part sits next to the hip, not at the knee.

**Why the thigh and shank cannot collide:** they run in different planes. The thigh is at y = 74.9–84.9 and the shank at 85.4–93.4 (FL), so the shank can fold past the thigh. The knee range is limited instead by the coupler reaching the thigh (at −140°) and by the parallelogram dead point.

## 2. Joint frames, link lengths, directions

Body frame **B**: X forward, Y left, Z up. The origin is on the centreline at the underside of the body (the hip stations). Units are mm and degrees.

| Symbol | Value | Meaning |
|---|---|---|
| H (FL) | (183.25, 33.00, 20.00) | Hip origin: intersection of the abduction and hip pitch axes. Other legs: (±183.25, ±33, 20) |
| **L1 lateral hip link** | **56.4** | Abduction axis → leg plane, measured along the hip pitch axis (derived from the packaging) |
| **L2 thigh** | **75.0** | Hip pitch axis → knee axis (GIVEN, owner-confirmed) |
| **L3 shank** | **80.0** | Knee axis → foot centre (**PROV**: needs your measurement M13) |
| foot radius | 10.0 | Rubber cap (PROV) |
| β | 175° | Shank crank angle from the shank axis (parallelogram) |
| knee servo offset | 34.5 | Hip axis → knee servo axis along the thigh = coupler length offset (coupler 40.5 mm) |

**Joint directions. They mean the same on every leg, so gait code is mirror-symmetric:**

| Joint | Positive direction | Zero |
|---|---|---|
| θ1 abduction | Foot moves **away** from the body's sagittal plane (FL: rotation about +X) | Leg plane vertical |
| θ2 hip pitch | Thigh swings **away from the body centre** (forward on front legs, backward on rear legs; FL: rotation about −Y) | Thigh straight down |
| θ3 knee | **Negative = flexed** (foot moves back toward the body centre) | Shank in line with the thigh |

Frame chain for the FL leg, written in the hip frame (axes parallel to B, origin H):

```
T_foot = Trans(H) · Rx(θ1) · Trans(0, L1, 0) · R(−Y, θ2) · Trans(0, 0, −L2) · R(−Y, θ3) · Trans(0, 0, −L3)
```

For the other legs, conjugate with M = diag(sx, sy, 1), where sx = ±1 is front/rear and sy = ±1 is left/right. `matlab/dragondog_fk.m` returns all five frames.

## 3. Forward kinematics

FL leg, foot relative to H:

```
u  = L2 sin θ2 + L3 sin(θ2+θ3)        (fore-aft, in the leg plane)
v  = L2 cos θ2 + L3 cos(θ2+θ3)        (depth below the hip, in the leg plane)
x  = u
y  = L1 cos θ1 + v sin θ1
z  = L1 sin θ1 − v cos θ1
```

Any leg: p_B = H_leg + diag(sx, sy, 1) · [x, y, z].

**This was verified against the CAD.** The posed foot centre in the assembly matches this formula to 0.0000 mm on all four legs (validation §1).

## 4. Inverse kinematics (closed form)

Given a FL-frame target (x, y, z) relative to H (for other legs, first apply x ← sx·Δx, y ← sy·Δy):

```
v  = sqrt(y² + z² − L1²)                         (requires y² + z² ≥ L1²)
θ1 = atan2(z, y) − atan2(−v, L1)
c3 = (x² + v² − L2² − L3²) / (2 L2 L3)
θ3 = −acos(c3)                                   (knee-flexed branch)
θ2 = atan2(x, v) − atan2(L3 sin θ3, L2 + L3 cos θ3)
```

- It is valid for the walking branch: knee flexed (θ3 ≤ 0) and the foot below the hip pitch axis (v > 0).
- A round trip FK → IK over random poses inside the limits, on all 4 legs, returns the angles to 5 × 10⁻¹³ degrees (`python3 kinematics.py`).
- The same functions are in MATLAB: `dragondog_ik.m`, plus `test_dragondog_kinematics.m`. I could not run the MATLAB files here (no MATLAB or Octave in this environment). Their maths was cross-checked numerically against the Python model (max difference 6 × 10⁻¹⁴ mm), so please run the test script once on your machine.

**Servo mapping** (`dragondog_servo.m`, `kinematics.joint_to_servo`):

```
s1 = 90 + d1·θ1 + o1
s2 = 90 + d2·(θ2 − 35) + o2
s3 = 90 + d3·(θ3 + β − 90) + o3          (linear, because of the parallelogram)
```

d = ±1 (direction) and o (trim) come from calibration for each servo. With mirrored legs, expect d to flip between left and right and between front and rear. **Confirm every sign on the robot before walking.**

## 5. Travel limits (from the CAD collision sweep)

`build.py` sweeps each joint in 5° steps from HOME, with the other joints at HOME. It then:
- moves both front legs together in abduction, to find where the left and right legs meet;
- tests all 27 min/HOME/max combinations;
- shrinks any limit that fails a combined pose.

A 5° margin is kept from every contact.

| Joint | Final limit | What sets it |
|---|---|---|
| θ1 | **−35° … +25°** | The left and right legs meet beyond −40° and +30° when both move together. A single leg alone is free to ±60° |
| θ2 | **−45° … +105°** | −55°: the thigh reaches the body. Above +105°: the knee crank reaches the shoulder bracket when the knee is extended |
| θ3 | **−130° … −20°** | −140°: the coupler reaches the thigh. −20°: parallelogram dead-point margin (crank angle ψ = 45…155°, dead points at 0/180°) |

Workspace check, all inside these limits:
- 60/60 targets reachable in a walking box: foot 90–135 mm below the hip, stride ±40 mm, lateral ±15 mm.
- A single leg can lift 40 mm from a 120 mm stance.
- Turning uses θ1 together with the stride.

## 6. Load and torque check (provisional mass)

The estimated mass is **≈ 2.05 kg**:
- printed parts ≈ 660 g
- 12 × MG996R = 660 g
- 16 × 608 = 190 g
- hardware ≈ 100 g
- electronics ≈ 150 g
- 2S battery ≈ 130 g
- head and tail ≈ 150 g

With two feet on the ground (trot), each foot carries about 10 N. MG996R stall torque is about 1.08 N·m at 6 V.

| Pose (θ1, θ2, θ3) | Body height | Knee | Hip pitch | Abduction |
|---|---|---|---|---|
| HOME (0, 35, −80): the CAD reference | 108 mm | 0.57 N·m (53 %) | 0.14 | 0.57 N·m (53 %) |
| **Recommended STAND (−12, 30, −60)** | 133 mm | **0.40 (37 %)** | 0.03 | **0.27 (25 %)** |

- **The knee and abduction servos are the critical joints.** Stand with the knee less flexed, and tilt each foot slightly inward (θ1 ≈ −12°) to bring the load closer under the abduction axis. This keeps the static load under about 40 % of stall and leaves margin for dynamic peaks.
- At the HOME pose, dynamic peaks (×1.5–2) would reach the stall torque.
- Weigh the robot once it is built (M30) and update this table.

## 7. Bill of materials: complete robot at stage 2

**Existing parts you already have:** 8 × MG996R, main PCB, 2 × buck converters, HC-05, rubber foot caps, and the 608 sample (rusted, do not use).

### Printed (PLA). File names are in `cad/dragondog/out/stl/`

| Part | Qty | Notes |
|---|---|---|
| abd_station | 2 | Front and rear are identical |
| abd_station_cap | 2 | |
| abd_cartridge | 4 | Two 608 each |
| abd_coupler | 4 | |
| abd_spacer | 4 | 0.1 mm shorter than the shoulder (preload) |
| shoulder_bracket A / B | 2 / 2 | A = FL, RR; B = FR, RL |
| bracket_cap A / B | 2 / 2 | |
| hip_cheek A / B | 2 / 2 | One 608 each |
| thigh A / B | 2 / 2 | |
| shank A / B | 2 / 2 | One 608 each |
| knee_crank A / B | 2 / 2 | |
| knee_link | 4 | |
| tray, top_cover, dorsal_ridge | 1 each | |
| pcb_clamp | 2 | |
| COUPON_print_first | 1 | Fit test, print before everything else |

Printed mass is about 1.10 kg as solid volume, or about 660 g at 35 % infill.

### Actuators and bearings

| Item | Total | Existing | **New** |
|---|---|---|---|
| MG996R servo | 12 | 8 | **4** |
| SG90 servo (head yaw + pitch, see doc 03) | 2 | 0 | **2** |
| 608ZZ bearing: abduction 8 + hip cheek 4 + knee 4 | 16 | 0 usable | **16** |
| 25T round disc servo horn (hole pattern TBC, M8) | 12 | some | up to **12** |

### Fasteners and small hardware (all new)

| Item | Qty | Where |
|---|---|---|
| M6×30 hex bolt, ISO 4017 | 4 | Abduction stack |
| M6 nut, ISO 4032 | 4 | Abduction coupler (captive) |
| M6×25 hex bolt, ISO 4017 | 4 | Hip pitch (head keyed in the thigh) |
| M6×25 socket head, ISO 4762 | 4 | Knee pivot |
| M6 washer DIN 433 (OD 11) | 8 | Hip and knee, on the 608 inner race |
| M6 nyloc DIN 985 | 8 | Hip and knee |
| 8 mm OD metal tube (ID ≥ 6.2) | 4 × 20.8 mm + 8 × 8.3 mm | True 8 mm bearing seats |
| 4 mm OD × 3.1 mm ID brass tube | 8 × 4.1 mm | Coupler bushings |
| M3×10 socket head + M3 nut + washer | 4 | Knee crank pins |
| M3×14 socket head + M3 nut + washer | 4 | Shank crank pins |
| M3×4 heat-set inserts | ~68 | Station (24), tray (8), bracket caps (8), cheeks (8), knee servo ears (16), PCB pillars (4) |
| M3×8 / M3×10 socket head | ~40 / ~30 | Caps, ears, cartridge flanges, cheeks, tray joints |
| M2×6 / M2×12 screws | 16 / 32 | Crank and coupler to horn / thigh to hip horn |
| Ø3×20 steel pin | 1 | Assembly lock pin (tool, reusable) |

## 8. Assembly (one leg; see the exploded drawing)

![exploded](../../cad/dragondog/out/views/exploded_leg_FL.png)

1. **Abduction cartridge.**
   - Press two 608 bearings into the cartridge, one from each side, onto the shoulder.
   - Bolt the cartridge to the station end wall (4 × M3×10 into inserts).
2. **Abduction servo.**
   - Fit the horn to the servo with thread-locker.
   - Put the M6 nut into the coupler from the horn side, then screw the coupler to the horn (4 × M2).
   - Drop the servo into the station pocket from the top, with its ears in the slots.
   - Fit the station cap.
3. **Shoulder bracket onto the abduction stack.** The hip pitch servo must **not** be fitted yet.
   - Insert the spacer and the 20.8 mm sleeve.
   - Put the M6×30 bolt into the bracket hub's hex pocket. Pass it through the empty servo pocket and the access holes into the nut.
   - Push the Ø3 lock pin through the cartridge flange into the coupler.
   - Tighten by turning the bracket, then remove the pin. The pin's position is also **θ1 = 0** for calibration.
4. **Hip pitch servo.**
   - Slide the servo into the bracket from the inner side, ears first against the ledges.
   - Fit the bracket cap (bottom hook plus 2 × M3 at the top).
   - Fit the horn.
5. **Thigh.**
   - Put the M6×25 hex bolt into the thigh hub pocket from the horn side.
   - Screw the thigh to the hip horn (4 × M2×12) at θ2 = 35° (servo at 90°).
6. **Knee servo.**
   - Insert it through the thigh window from the inner side, with the ears on the inner face.
   - Fix it with 4 × M3×8 into inserts.
7. **Hip cheek.**
   - Press a 608 into the cheek.
   - Slide the cheek over the 8.3 mm sleeve on the hip bolt and screw it to the bracket bridge (2 × M3).
   - Fit the washer and nyloc, and tighten while holding the thigh (not the servo).
8. **Shank.**
   - Press a 608 into the shank.
   - Put the M6×25 socket screw through the thigh knee boss from the inner side, with its sleeve.
   - Fit the shank, washer and nyloc.
9. **Parallelogram.**
   - Screw the crank to the knee horn (4 × M2×6) at ψ = 90° (servo at 90°).
   - Fit the M3 nuts into the crank and shank pockets.
   - Join the link with brass bushings and M3 screws.
   - The link must move freely, with no binding at any knee angle.
10. **Cable routing.** Knee and hip leads go along the bracket bridge into the station's front port, then through the central cable well to the tray.

**Servo replacement:**
- Knee servo: 4 screws plus the crank.
- Hip pitch servo: cheek, thigh, then the bracket cap.
- Abduction servo: station cap, after removing the leg's abduction bolt.

## 9. Known limitations and open points

1. **Size.** The overall length at HOME is **487 mm** without head and tail (body 280). This is because the abduction cartridge and the shoulder bracket sit **outside** the 280 mm body at each end. If you want it shorter:
   - The abduction stack can move **inside** the body. That shortens the electronics tray from 169 to about 125 mm, so the PCB would have to stand on edge.
   - Or I can drop to one 608 at the abduction joint.
   
   Tell me if you want either. I have not changed this silently.
2. **Width.** The leg planes are at ±89 mm, about 214 mm overall. L1 = 56.4 mm is set by keeping the left and right hip pitch servos clear of each other during abduction.
3. **The servo is the backlash floor.** MG996R gear backlash (about 0.5–1°) remains in every joint. The bearings remove radial and tilt play only. At the knee, the parallelogram adds two pin joints. These use brass bushings, so slop there should stay below the servo's own backlash.
4. **Electronics impact (decision needed):**
   - **PWM channels.** 12 leg servos + nozzle + 2 head servos = **15**. An Arduino Uno's Servo library drives at most 12. Recommended: a **PCA9685 16-channel servo driver** (new part, I²C), or an Arduino Mega.
   - **Power.** 12 × MG996R can draw well over **10 A** in peaks (stall ≈ 2.5 A each). Two XL4015 modules (5 A each, less without heatsinks) are **not sufficient** for the servo rail. Recommended: a dedicated servo supply of about 15–20 A (for example 2 × 10 A UBEC), with the XL4015 kept for logic.
   - I have not added either part to the design. Please confirm.
5. **Firmware.** The current firmware is 2-DOF with 8 servos. It needs the 3-DOF IK above and 12 servo channels. This is a separate task; the maths here is ready for it, and for MATLAB/Simulink.
6. Still provisional: the shank length L3, every MG996R and horn dimension (M1–M9), the ear hole pattern, and the fits (coupon). Every value is tagged in `out/params.md` and the whole model rebuilds from them.
7. The head (2 × SG90), neck and tail are now modelled: see **`03_HEAD_TAIL_DESIGN.md`** (stage 3).

## 10. Files

| File | Content |
|---|---|
| `cad/dragondog/params.py` | All dimensions, tagged |
| `cad/dragondog/legs.py` | 3-DOF leg and abduction station parts, joint groups, posing |
| `cad/dragondog/kinematics.py` | FK, IK, Jacobian, servo mapping, limits, self-test |
| `cad/dragondog/matlab/*.m` | `dragondog_params`, `_fk` (with frames), `_ik`, `_servo`, test script |
| `cad/dragondog/build.py` | Build, interference checks and sweeps, limits, STL/STEP export, drawings |
| `cad/dragondog/out/validation.md` | Latest check results |
| `cad/dragondog/out/joint_limits.md` | Final joint limits |
| `cad/dragondog/out/step/DragonDog_assembly_stage3_HOME.step` | Full assembly with all 14 servos, head and tail |
| `cad/dragondog/out/views/` | Isometric, exploded leg, and hip/knee section (cut through the hip pitch axis plane; the hip yoke is on the right, the knee pivot on the left) |
