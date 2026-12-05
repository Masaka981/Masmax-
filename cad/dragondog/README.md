# DragonDog CAD: stage 2 (3-DOF legs, 12 × MG996R)

**Status:** development model. Every automated check passes (`out/validation.md`).
**Print only `COUPON_print_first.stl` until the PROV values in `out/params.md` are measured.**

![iso](out/views/iso_HOME.png)

Design, kinematics, limits, BOM and assembly: **`docs/dragondog/02_3DOF_LEG_DESIGN.md`**.
Stage 1 analysis and the measurement list: `docs/dragondog/01_ANALYSIS_ARCHITECTURE_DIMENSIONS.md`.

## Per leg

| Joint | Servo | Bearing |
|---|---|---|
| Hip abduction (axis X) | MG996R standing in the body station | 2 × 608 cartridge (body-to-shoulder joint) |
| Hip pitch (axis Y) | MG996R in the shoulder bracket | 608 in the bolt-on outer cheek (two-sided yoke) |
| Knee (axis Y) | MG996R in the thigh, drives the shank through a 1:1 parallelogram | 608 in the shank |

Link lengths: L1 (lateral hip link) = 56.4 mm, L2 (thigh) = 75 mm, L3 (shank) = 80 mm (PROV).
Limits: θ1 −35…+25°, θ2 −45…+105°, θ3 −130…−20°.

## Files

| Path | What |
|---|---|
| `params.py` | Every dimension, tagged GIVEN / STD / PROV / DERIVED |
| `parts.py` | Shared parts: abduction joint stack (J frame), tray, cover, ridge, PCB clamp, coupon |
| `legs.py` | Abduction station, shoulder bracket, hip cheek, thigh, shank, knee crank and link; joint groups and posing |
| `kinematics.py` | FK / IK / Jacobian / servo mapping (run it for the round-trip self-test) |
| `matlab/` | The same kinematics for MATLAB/Simulink |
| `build.py` | Builds everything and runs the checks: CAD-vs-FK, 10k-pair interference, joint sweeps, left/right legs, workspace. Exports STL/STEP and drawings |
| `out/stl/` | Print-oriented STL. "A" = FL & RR, "B" = FR & RL |
| `out/step/` | STEP per part plus the full assembly at HOME |
| `out/views/` | Isometric, exploded FL leg, hip/knee section |

Rebuild: `pip install cadquery==2.8.0 && python3 build.py` (about 3 min). Add `--quick` for 10° sweeps.

## Print settings (provisional)

PLA, 0.2 mm layers, 4 perimeters, 35 % gyroid.

| Part | Orientation | Notes |
|---|---|---|
| Bearing cartridges, cheeks, shanks, thighs | Bearing axis vertical | Bores print as true circles |
| Shoulder bracket | As exported | Needs supports under the top bridge |
| Station | Bottom down | |
| Cover | Top face down | |
