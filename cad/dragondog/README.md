# DragonDog CAD: stage 9 (MASMAX lettering, 10 x 4 mm wire passages, mass budget + servo check), stage 8 (shoulder review + close-up video; station / tray / cover split into M3-bolted pieces, every print < 3 h), stage 7 (wiring from every servo to the battery, charging port; MG996R on all 4 ear holes, M3 nuts, tail cables; round barrel body, side shoulders, knees backward, continuum tail)

**Status:** development model. Every automated check passes (`out/validation.md`).
**Print only `COUPON_print_first.stl` until the PROV values in `out/params.md` are measured.**

![hero](out/renders/hero_head_left_tail_curled.png)

- **Kinematics, gaits and programming (current):**
  - **Programming manual, book edition** `out/DragonDog_Kinematics_Gaits_Manual.pdf` (`manual_pdf.py` +
    `manual_book.py`; needs latex, dvipng, preview-latex-style, pygments): colour-coded LaTeX derivations of FK / IK /
    Jacobian / statics / body pose / head / tail with Result boxes, a formula sheet and worked examples, creep gait, servo mapping and calibration, firmware, MATLAB one-leg and whole-dog
    simulations with screenshots and code.
  - `gait.py` (creep gait, real foot-load share, torque check), `matlab/sim_one_leg.m`, `matlab/sim_whole_dog.m`,
    Arduino firmware in `firmware/DragonDog/` (checked against Python to 5e-8 mm).
  - **New WALK stance (PROV)** feet (±132, ±53, -135): creep peaks at 48-57 % of MG996R stall at 6 V. The STAND pose
    needs 75-85 % with the real load share (the stage 9 W/3 estimate was low): do not walk in STAND.
  - Video re-rendered with the stage 9 parts and the creep gait.
  - Details: **`docs/dragondog/11_KINEMATICS_GAITS_PROGRAMMING.md`**.
- **Stage 9:**
  - **Raised MASMAX lettering**: each side view reads "MAS MAX" (front station MAS left / MAX right, rear station MAX left / MAS right)
    (6.5 mm letters, 1 mm proud, PROV; one row at z 50 … 56.5 above the shoulder pods, clear of them over the whole
    abduction range and visible from the side). The PDF renders draw the letters dark. Renders: `out/renders/lettering_*.png`.
  - **Wire passages ≥ 10 × 4 mm, rectangular**: abduction lead groove 5 × 3.4 -> 10 × 4, hip-lead drop notch
    8.2 -> 10.2, tray harness ports now rectangular 10 × 6, shelf cable pass 8 -> 10, yaw cable hole 7 -> 10 × 8,
    eye-LED hole ⌀4 -> 10 × 4 slot.
  - **Mass and servo check** (`mass_budget.py` -> `out/mass_budget.md`, sheet DD-900-03): robot **2.98 kg**. MG996R
    legs can stand and creep-walk at 6 V in the WALK stance (corrected with the real load share, see above); a trot is beyond them.
  - Design and flags: **`docs/dragondog/10_STAGE9_LETTERING_MASS_WIRING_HOLES.md`**.
- **Stage 8:**
  - **Shoulder (abduction) joint reviewed** (`shoulder_review.py` -> `out/shoulder_review.md`): coaxial by construction,
    no clash over theta1 -40..+30, 0.8 mm running gap, 608 loads 7 % of static rating. Close-up video with transparent
    station / pod, exploded stack and a section: `out/video/DragonDog_shoulder_joint_closeup.mp4` (`shoulder_video.py`).
  - **Split parts, every print < 3 h** (Kobra 3 Max profile, longest 2 h 48 after the stage 9 lettering): stations = end plate + 2 halves (each half
    keeps its servo pocket and both 608 seats), tray = 3 pieces, cover = 2 halves (printed on the seam face), all joined
    with M3 screws + nuts (+24). Cover lip ring now joined to the dome (was loose). Rump prints standing.
  - Design and flags: **`docs/dragondog/09_STAGE8_SHOULDER_REVIEW_SPLIT_PARTS.md`**. Sheets DD-215-01, DD-110-11, DD-120-11.
- Stage 7:
  - **All 16 servo leads are routed and modelled** (yellow), from each servo's lead boot to the PCB.
  - Leads cross joints only in **service loops** between tie points. The build sizes each loop from the joint limits.
  - Every servo mount now has room for the lead boot, so each servo still goes in. The hip-pitch mount uses a new
    **hip lead key**, DD-213-01.
  - New **battery bay** on the shelf (HC-05 moved in front of it) and an **8 mm charging port** in the left flank.
  - Design and flags: **`docs/dragondog/08_STAGE7_WIRING_BATTERY_CHARGING.md`**. Drawing sheet: DD-170-01.
- Stage 6: all 12 MG996R are fixed through their **4 ear holes** (48 × 10 mm, from the supplied drawings),
  the abduction servos on 2 new ear bars (DD-113-01); **M3 screws + nuts everywhere** (96, no heat-set inserts; M6 at the pivots);
  the **4 tail cables are modelled** from the drum anchor and groove wrap through the PTFE liners and all 10 segments to the knots.
  Design, flags and winding: **`docs/dragondog/07_STAGE6_SERVO_MOUNTS_NUTS_TAIL_CABLES.md`**.
- Stage 5: rounded superellipse (barrel) body with no sharp edges; 608 pair housed in the station end wall,
  so the hip abduction joint is shorter (≈16.7 mm exposed, was 30.7); closed, rounded (R10 capsule-profile) shoulder pods; electronics shelf.
  Design, flags and assembly: **`docs/dragondog/05_STAGE5_ROUND_BODY_SHORT_HIPS.md`**.
- Stage 4: side shoulders, knees backward, continuum tail: `docs/dragondog/04_STAGE4_SIDE_SHOULDERS_TAIL.md`.
- Leg joint mechanisms (stage 2): `docs/dragondog/02_3DOF_LEG_DESIGN.md`.
- Head and neck (stage 3): `docs/dragondog/03_HEAD_TAIL_DESIGN.md` (its passive tail is replaced).
- **Release files, part numbers, exploded views:** `docs/dragondog/06_RELEASE_FILES_PART_NUMBERS.md`.
- **Drawing set (PDF, 25 A3 sheets, rev K: mass budget DD-900-03, shoulder review DD-215-01, split parts DD-110-11 / DD-120-11, exploded views, part numbers, MG996R mounting DD-260-01, tail cable routing DD-460-01, wiring DD-170-01):** `out/DragonDog_CAD_Documentation.pdf`. Shaded renders: `out/renders/`.
- Stage 1 analysis and measurement list: `docs/dragondog/01_ANALYSIS_ARCHITECTURE_DIMENSIONS.md`.

## Per leg

| Joint | Servo | Bearing |
|---|---|---|
| Hip abduction (axis X) | MG996R standing in the body station, bolted to 2 ear bars (4 × M3×8) | 2 × 608 in the station end wall and boss |
| Hip pitch (axis Y) | MG996R **lying in the side pod** (long axis X, output outward), 4 × M3×12 + nuts | 608 in the bolt-on hip cheek (two-sided) |
| Knee (axis Y) | MG996R in the thigh (4 × M3×12 + nuts), 1:1 parallelogram to the shank. **Knee points backward on all four legs** | 608 in the shank |

Link lengths: L1 = 86.4 mm (stage 3: 56.4, flagged), L2 (thigh) = 75 mm, L3 (shank) = 80 mm (PROV).
Hip axes at x = ±132 (inside the 280 mm body), leg planes at y = ±119.4.
Limits: see `out/joint_limits.md` (CAD sweep). HOME (0, 40, −80); recommended STAND (−15, 40, −80).

## Head and tail

| Part | Actuation | Range |
|---|---|---|
| Head yaw / pitch | 2 × SG90 (stage 3) | ±45° / −30…+25° |
| Tail: 10 ball-jointed segments, log-spiral taper 0.92 | 4 cables, 2 × MG90S on 12 mm drums (UD high, LR low; 200° wrap), PTFE liners, knots in segment 10; tapered TPU core return | 16° stop per joint in any direction; per-direction limits in `out/joint_limits.md` |

![tail](out/views/iso_head_left_tail_curled.png)

## Files

| Path | What |
|---|---|
| `params.py` | Every dimension, tagged GIVEN / STD / PROV / DERIVED |
| `parts.py` | Shared parts: body envelope (superellipse sections), abduction joint stack, tray, domed cover, electronics shelf, dorsal ridge, rump fairing, PCB clamp, coupon |
| `legs.py` | Stations, shoulder pods, hip cheek, thigh, shank, knee crank and link; joint groups and posing |
| `head_tail.py` | Neck mount, yaw yoke, head halves, SG90 dummies; head posing |
| `wiring.py` | Stage 7: servo-lead routes, service loops and their length budget, lead lengths, battery / HC-05 / DC-jack reference models |
| `tail.py` | Continuum tail: segments, tail mount, drive cassette and drums, cable routes and cable solids for any pose; tail posing |
| `kinematics.py` | Leg FK / IK / Jacobian / servo mapping; head FK and look-at; tail cable model and FK (run it for the self-test) |
| `matlab/` | The same kinematics for MATLAB/Simulink (`dragondog_tail.m` for the tail) |
| `build.py` | Builds everything, runs the checks, exports STL/STEP/views/limits |
| `mass_budget.py` | Stage 9: robot mass (slicer weights + bought parts) and leg / head / tail servo torque check -> `out/mass_budget.md` |
| `lettering_render.py` | Stage 9: close-up renders of the MASMAX lettering |
| `pcb.py`, `pcb_outputs.py`, `pcb_schematic.py`, `pcb_3d.py` | Main board (doc 12): 105x70 single-layer THT PCB, netlist, router, GND pour, DRC; Gerbers + drill, BOM, schematic PDF, STEP and 3D renders incl. the red LED eyes; rev 2 adds the pump MOSFET driver (Q1, J7, gate A1) -> `out/pcb/` |
| `drawings_pdf.py` | Generates the PDF drawing set (HLR projections, dimensions from the model, BOM, kinematics, validation, VTK renders) |
| `out/step/` | STEP per printed part, named `<part no>_<name>.step` |
| `out/stl/`, `out/3mf/` | Print-oriented STL and 3MF per part, same names |
| `out/assembly/` | Coloured assembly STEP + GLB (HOME and exploded), sub-assembly STEPs (IGES/VRML/mesh via `release.py`) |
| `out/BOM.csv`, `out/BOM.md` | Bill of materials with part numbers |
| `partnumbers.py`, `exploded.py`, `release.py` | Part-number register, exploded layouts, release export |
| `out/views/` | Isometric/side/rear views, exploded leg, head and tail, hip/knee section |
| `animate.py`, `out/video/DragonDog_assembly_and_maneuvers.mp4` | Final assembly video, 168 s MP4 (1280x720, 30 fps): exploded parts -> assembly incl. the populated main board rev 1 (close-up), red LED eyes in the head and tail cable threading; power-on (eyes blink, then glow at the firmware PWM levels); creep walk, turn in place, side steps, body pitch/roll/height/yaw, head and tail maneuvers, tail-drive cutaway. Poses come from the CAD posing code + `kinematics.ik` within the joint limits. The board / eye meshes are added to the mesh cache from `pcb_3d.py` |
| `firefight.py`, `out/video/DragonDog_firefighting_concept.mp4` | CONCEPT simulation (doc 13): the robot walks to 3 demo fires and puts them out with a water jet from the mouth. Ballistic aim solved with the head joints; real creep gait / IK. The water payload is NOT in the CAD; its pump driver is on main board rev 2 (doc 12 §8) |
| `animate_crawl.py`, `crawl_check.py`, `out/video/DragonDog_crawl_and_body_rotation.mp4` | 88 s MP4: WALK vs CRAWL (feet out 20 mm, body 20 mm lower), crawl forward and turn, body pitch/roll/yaw; every frame is the joint output of the firmware `dd::Controller` (run on the PC by `firmware/DragonDog/test/crawl_sim.cpp`), checked by `crawl_check.py` |

Rebuild: `pip install cadquery==2.8.0 && python3 build.py` (several hours with the lofted body; add `--quick` for coarser sweeps), then
`python3 drawings_pdf.py` (needs `reportlab`, `pypdf`, `vtk`, and on headless Linux `libosmesa6`). Video: `python3 animate.py --workers 4` (needs `vtk` and `ffmpeg`; about 15 min).

## Print settings (provisional)

PLA, 0.2 mm layers, 4 perimeters, 35 % gyroid (tail segments ~50 %).

**Print time per part (stage 8 rule: every part under 3 h):** `python3 print_times.py` slices every `out/stl/*.stl` with
PrusaSlicer and `slicer/kobra3max_pla.ini` (Anycubic Kobra 3 Max, normal speeds; edit it for your printer) and writes
`out/print_times.md`. The STL files are already in print orientation. The station, tray and cover are split into
M3-bolted pieces (doc 09).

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
| Ear bars (DD-113-01, ×8) | Flat (5 mm thick) | Nut pockets up |
