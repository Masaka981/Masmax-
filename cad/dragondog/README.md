# DragonDog CAD: stage 3 (3-DOF legs, 2-DOF dragon head, articulated tail)

**Status:** development model. Every automated check passes (`out/validation.md`).
**Print only `COUPON_print_first.stl` until the PROV values in `out/params.md` are measured.**

![iso](out/views/iso_head_left_tail_curled.png)

- Legs: design, kinematics, limits, BOM and assembly are in **`docs/dragondog/02_3DOF_LEG_DESIGN.md`**.
- Head, neck and tail: design, head kinematics, loads, BOM additions and assembly are in **`docs/dragondog/03_HEAD_TAIL_DESIGN.md`**.
- **Drawing set (PDF, 12 A3 sheets):** `out/DragonDog_CAD_Documentation.pdf`. It contains the general arrangement, head/neck, tail and leg assemblies, part drawings, BOM, kinematics and validation. Shaded renders are in `out/renders/`.
- Stage 1 analysis and the measurement list: `docs/dragondog/01_ANALYSIS_ARCHITECTURE_DIMENSIONS.md`.

## Per leg

| Joint | Servo | Bearing |
|---|---|---|
| Hip abduction (axis X) | MG996R standing in the body station | 2 × 608 cartridge (body-to-shoulder joint) |
| Hip pitch (axis Y) | MG996R in the shoulder bracket | 608 in the bolt-on outer cheek (two-sided yoke) |
| Knee (axis Y) | MG996R in the thigh, drives the shank through a 1:1 parallelogram | 608 in the shank |

Link lengths: L1 (lateral hip link) = 56.4 mm, L2 (thigh) = 75 mm, L3 (shank) = 80 mm (PROV).
Limits: θ1 −35…+25°, θ2 −45…+105°, θ3 −130…−20°.

## Head and tail

| Part | Actuation | Support | Range |
|---|---|---|---|
| Head yaw (vertical axis, x = 150) | SG90 in the neck mount | Yoke skirt rides on the neck tube (takes the tipping moment) | ±45° |
| Head pitch (axis Y at x = 164, z = 136) | SG90 in the yoke's left arm | Right side: M3 pivot in a brass bushing | −30…+25° |
| Tail, 8 segments + spade | Passive, friction joints (nyloc) | Lateral hinges only: the tail cannot droop | ±12° per joint |

![head](out/views/head_closeup.png)

## Files

| Path | What |
|---|---|
| `params.py` | Every dimension, tagged GIVEN / STD / PROV / DERIVED |
| `parts.py` | Shared parts: abduction joint stack (J frame), tray, cover, ridge, PCB clamp, coupon |
| `legs.py` | Abduction station, shoulder bracket, hip cheek, thigh, shank, knee crank and link; joint groups and posing |
| `head_tail.py` | Neck mount, yaw yoke, head halves, SG90 dummies, tail root and segments; head and tail posing |
| `kinematics.py` | Leg FK / IK / Jacobian / servo mapping; head FK, look-at and servo mapping (run it for the self-test) |
| `matlab/` | The same kinematics for MATLAB/Simulink (`dragondog_head_fk.m` for the head) |
| `build.py` | Builds everything and runs the checks. Exports STL/STEP and drawings. Checks: CAD vs kinematics, all-pairs interference, joint sweeps, left/right legs, workspace, head range sweep, tail curls, head/tail vs legs at every limit corner |
| `drawings_pdf.py` | Generates the PDF drawing set: hidden-line projections (OCCT HLR) with dimensions computed from the model, title blocks, BOM, kinematics, validation, and shaded VTK renders |
| `out/DragonDog_CAD_Documentation.pdf` | The drawing set |
| `out/stl/` | Print-oriented STL. "A" = FL & RR, "B" = FR & RL |
| `out/step/` | STEP for each part, plus the full assembly at HOME |
| `out/views/` | Isometric views (straight and posed), head close-up, exploded head/neck, exploded FL leg, hip/knee section |

Rebuild: `pip install cadquery==2.8.0 && python3 build.py` (about 15 min; add `--quick` for coarser sweeps), then `python3 drawings_pdf.py` (about 5 min; needs `reportlab`, `pypdf`, `vtk`, and on headless Linux `libosmesa6`).

## Print settings (provisional)

PLA, 0.2 mm layers, 4 perimeters, 35 % gyroid.

| Part | Orientation | Notes |
|---|---|---|
| Bearing cartridges, cheeks, shanks, thighs | Bearing axis vertical | Bores print as true circles |
| Shoulder bracket | As exported | Needs supports under the top bridge |
| Station | Bottom down | |
| Cover | Top face down | |
| Head halves | Split face down | Supports under the horns and jaw |
| Tail segments | Flat belly down, pin axis vertical | No supports |
| Neck mount, yaw yoke, tail root | Plate down | Supports under the yoke window and the root clevis |
