# DragonDog CAD: stage 5 (round barrel body, short stiff hip joints; side shoulders, knees backward, continuum tail)

**Status:** development model. Every automated check passes (`out/validation.md`).
**Print only `COUPON_print_first.stl` until the PROV values in `out/params.md` are measured.**

![hero](out/renders/hero_head_left_tail_curled.png)

- **Stage 5 (current):** rounded superellipse (barrel) body with no sharp edges; 608 pair housed in the station end wall,
  so the hip abduction joint is shorter (≈16.7 mm exposed, was 30.7); closed, rounded (R10 capsule-profile) shoulder pods; electronics shelf.
  Design, flags and assembly: **`docs/dragondog/05_STAGE5_ROUND_BODY_SHORT_HIPS.md`**.
- Stage 4: side shoulders, knees backward, continuum tail: `docs/dragondog/04_STAGE4_SIDE_SHOULDERS_TAIL.md`.
- Leg joint mechanisms (stage 2): `docs/dragondog/02_3DOF_LEG_DESIGN.md`.
- Head and neck (stage 3): `docs/dragondog/03_HEAD_TAIL_DESIGN.md` (its passive tail is replaced).
- **Drawing set (PDF, 13 A3 sheets, rev E):** `out/DragonDog_CAD_Documentation.pdf`. Shaded renders: `out/renders/`.
- Stage 1 analysis and measurement list: `docs/dragondog/01_ANALYSIS_ARCHITECTURE_DIMENSIONS.md`.

## Per leg

| Joint | Servo | Bearing |
|---|---|---|
| Hip abduction (axis X) | MG996R standing in the body station | 2 × 608 in the station end wall and boss |
| Hip pitch (axis Y) | MG996R **lying in the side pod** (long axis X, output outward) | 608 in the bolt-on hip cheek (two-sided) |
| Knee (axis Y) | MG996R in the thigh, 1:1 parallelogram to the shank. **Knee points backward on all four legs** | 608 in the shank |

Link lengths: L1 = 86.4 mm (stage 3: 56.4, flagged), L2 (thigh) = 75 mm, L3 (shank) = 80 mm (PROV).
Hip axes at x = ±132 (inside the 280 mm body), leg planes at y = ±119.4.
Limits: see `out/joint_limits.md` (CAD sweep). HOME (0, 40, −80); recommended STAND (−15, 40, −80).

## Head and tail

| Part | Actuation | Range |
|---|---|---|
| Head yaw / pitch | 2 × SG90 (stage 3) | ±45° / −30…+25° |
| Tail: 10 ball-jointed segments, log-spiral taper 0.92 | 4 cables, 2 × MG90S on 12 mm drums (UD and LR), tapered TPU core return | 16° stop per joint in any direction; per-direction limits in `out/joint_limits.md` |

![tail](out/views/iso_head_left_tail_curled.png)

## Files

| Path | What |
|---|---|
| `params.py` | Every dimension, tagged GIVEN / STD / PROV / DERIVED |
| `parts.py` | Shared parts: body envelope (superellipse sections), abduction joint stack, tray, domed cover, electronics shelf, dorsal ridge, rump fairing, PCB clamp, coupon |
| `legs.py` | Stations, shoulder pods, hip cheek, thigh, shank, knee crank and link; joint groups and posing |
| `head_tail.py` | Neck mount, yaw yoke, head halves, SG90 dummies; head posing |
| `tail.py` | Continuum tail: segments, tail mount, drive cassette and drums; tail posing |
| `kinematics.py` | Leg FK / IK / Jacobian / servo mapping; head FK and look-at; tail cable model and FK (run it for the self-test) |
| `matlab/` | The same kinematics for MATLAB/Simulink (`dragondog_tail.m` for the tail) |
| `build.py` | Builds everything, runs the checks, exports STL/STEP/views/limits |
| `drawings_pdf.py` | Generates the PDF drawing set (HLR projections, dimensions from the model, BOM, kinematics, validation, VTK renders) |
| `out/stl/` | Print-oriented STL |
| `out/step/` | STEP for each part, plus the full assembly at HOME |
| `out/views/` | Isometric/side/rear views, exploded leg, head and tail, hip/knee section |

Rebuild: `pip install cadquery==2.8.0 && python3 build.py` (about 55 min; add `--quick` for coarser sweeps), then
`python3 drawings_pdf.py` (needs `reportlab`, `pypdf`, `vtk`, and on headless Linux `libosmesa6`).

## Print settings (provisional)

PLA, 0.2 mm layers, 4 perimeters, 35 % gyroid (tail segments ~50 %).

| Part | Orientation | Notes |
|---|---|---|
| Cheeks, shanks, thighs | Bearing axis vertical | |
| Shoulder pods | As exported | Supports in the servo window |
| Stations, tray | Bottom down | Supports under the boss flare and the rounded belly |
| Electronics shelf | Flat | |
| Domed cover | As exported | Supports under the dome, or split on short beds |
| Head halves | Split face down | Supports under the horns and jaw |
| Tail segments | Axis vertical, as exported | Socket end down |
| Tail mount, cassette | As exported | |
