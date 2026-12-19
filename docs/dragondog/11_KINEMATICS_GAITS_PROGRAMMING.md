# 11. Kinematics, walking gaits, MATLAB simulation and firmware (programming manual)

Deliverable: **`cad/dragondog/out/DragonDog_Kinematics_Gaits_Manual.pdf`** (88 pages, book edition, built by
`manual_pdf.py` with the typesetting engine `manual_book.py`).

**Book edition:** four parts (Kinematics, Walking gaits, From equations to servos, Simulation in MATLAB) and
appendices A-E (formula sheet, symbols, MATLAB library, firmware, gait.py). Equations are typeset with LaTeX and
colour-coded (blue = joint angles, orange = robot lengths, green = positions, red = forces/torques, purple = gait
timing). Every programmed equation is in a Result box and repeated on the formula sheet; worked examples use
numbers computed from the code; code is syntax-coloured MATLAB / C++ / Python with line numbers, and console output
is shown in terminal boxes. New chapters: head kinematics (FK, look-at IK) and tail kinematics (cable -> joint bends
-> segment positions). New MATLAB examples `matlab/example_01_leg_ik.m` .. `example_04_head_tail.m` (output in
`out/manual/octave_example_*.txt`).

Build requirements: `latex` + `dvipng` (apt: texlive-latex-base, texlive-latex-recommended, dvipng,
preview-latex-style), Python `pygments`, `reportlab`, `matplotlib`. Rendered equations are cached in
`out/manual/tex/` (not in git).

The chapter table below describes the first edition (45 pages); the book edition keeps that content and
renumbers the chapters.

## What is in the manual

| Ch. | Content |
|---|---|
| 1-2 | Files, conventions, body frame, leg chain, parameters, named poses (HOME, STAND, LOW-LOAD, WALK) |
| 3 | Forward kinematics, derived step by step, worked example FL at HOME = (135.2, 119.4, -98.7) |
| 4 | Inverse kinematics (closed form, knee-backward branch), worked example FL at the WALK foot |
| 5 | Jacobian (analytic), det J = -L2 L3 v sin(theta3) (checked numerically), singular poses, static torque tau = J^T F, foot forces (3 and 4 feet), stability margin |
| 6 | Body pose with the feet planted: R = Rz(yaw) Ry(-pitch) Rx(roll), p_B = R^T (p_W - o) |
| 7 | Creep gait: phase, foot trajectories, body sway, gait check WALK vs STAND, turning error, start / stop / stand-up, trot |
| 8 | Servo angles, knee parallelogram, pulse width, PCA9685 counts, channel map (PROV), calibration |
| 9 | Control loop, C++ API, the example sketch, build size, measured AVR compute time, host test, safety |
| 10 | MATLAB / Octave simulation of one leg: run instructions, console output, 4 screenshots, code |
| 11 | MATLAB / Octave simulation of the whole dog: console output, 5 screenshots, code |
| 12 | Simulation video timeline and 11 stills |
| 13 | Verification table and limitations |
| A-C | Listings: all MATLAB functions, the firmware, gait.py |

## New files

- `cad/dragondog/gait.py`: stateless creep / trot gait, support margin, foot forces, analytic Jacobian, torque check
  (`python3 gait.py`; `--export-ref` writes `matlab/ref_gait.csv`).
- `cad/dragondog/matlab/`: `sim_one_leg.m`, `sim_whole_dog.m`, plus `dragondog_jacobian`, `_sway`, `_gait_feet`,
  `_support_margin`, `_foot_forces`, `_pwm`, `_walk_feet`, `_gait_check`, `_draw_robot`. Screenshots in `matlab/figs/`.
  `test_dragondog_kinematics.m` now also checks the gait against Python. Runs in MATLAB and GNU Octave.
- `firmware/DragonDog/DragonDog/DragonDog.ino` + `DragonDogKinematics.h`: Arduino Nano + PCA9685 example firmware
  (creep gait, CRAWL mode, body rotation; HC-05 commands w s q e a d x h c i k j l u o b ?). `firmware/DragonDog/test/host_test.cpp` checks the C++ port on a PC
  against `ref_gait.csv`; `test/avr_timing/` measures the compute time per tick in simavr.
- `cad/dragondog/manual_figs.py`, `manual_book.py`, `manual_pdf.py`: manual figures, book typesetting engine and PDF.

## Findings and changes (flagged)

1. **WALK stance (new, PROV).** Feet 20 mm outboard of the abduction axis, 155 mm below the hip axis:
   N = (±132, ±53, -135) mm, joints (-26.2, 34.1, -65.7) deg. This is the nominal foot of every gait.
2. **Creep torque was underestimated.** The stage 9 mass budget used W/3 per foot. With one leg up, the two
   diagonal feet carry close to W/2 each. With the real load share the creep peaks at:

   | Stance | Peak torque in the creep (% of MG996R stall at 6 V) |
   |---|---|
   | STAND pose | 75-85 % (do not walk in STAND) |
   | WALK stance | 48-57 % (55-65 % at 4.8 V) |

   The minimum stability margin is ≥ 15 mm in every case. `mass_budget.py` and `out/mass_budget.md` are updated
   (section 3b). Sheet DD-900-03 is updated in the drawing PDF.
3. **Gait parameters (PROV, tune on the robot):**
   - T = 3.0 s, swing 1/6 of the cycle, step height 20 mm, sway 24 mm.
   - Forward / backward 30 mm/s, sideways 10 mm/s, turn ≤ 5 deg/s. At 6 deg/s, theta1 comes within 1 deg of its
     limit.
4. **Firmware start / stop.**
   - The body sway fades in over 1 s before the first lift-off (SWAY_IN).
   - Stop: the speed ramps to 0, the cycle finishes, then the sway fades out (SWAY_OUT).
   - Without this, the body would jump 24 mm sideways at the start, and the feet could jump up to about 37 mm at the
     stop.
   - I2C runs at 400 kHz.
5. **AVR timing (measured in simavr, ATmega328P at 16 MHz):** 8.7 ms of compute per 20 ms tick. The 12 PCA9685
   writes are estimated at 1.8 ms at 400 kHz (an estimate, not measured).
6. **Trot is not supported** by the MG996R at 2.98 kg. It is kept in gait.py and dragondog_params.m for comparison.

## Verification

| Check | Result |
|---|---|
| Python vs MATLAB vs C++ (double precision) | feet 5e-8 mm, joints 5e-9 deg |
| C++ in float, as on the AVR | feet 5e-5 mm, joints 4e-5 deg |
| Stance-foot slip in the world frame (MATLAB whole dog) | 6e-14 mm |
| Video: IK clamps / foot error over all 4918 frames | 0 / 0 mm |
| Firmware build for Arduino Nano | 45 % flash, 28 % RAM |

## Video

`cad/dragondog/out/video/DragonDog_assembly_and_maneuvers.mp4` was re-rendered:

- Shows stage 9 / rev K: lettering, servo leads, split parts.
- The walking now uses the creep gait from `gait.py` in the WALK stance.
- New stand-up sequence: lower the feet, step in, then rise.
- Then walk, turn, side step, body pose, head, tail, cutaway, and walk + turn.
- 163.9 s long.

## Limitations

- The torque check is static. MG996R gears have backlash, so a loaded foot sags by a few mm.
- L3, the pulse range, the channel map, the calibration and the centre of mass are PROV.
- See chapter 13 of the manual.

## Crawl mode and body rotation (stage 9 firmware update)

- **CRAWL stance (PROV):** feet (±132, ±73) mm, i.e. 20 mm further out, and the body 20 mm lower (feet at
  z = -115 in the body frame). Speeds x 2/3 (20 mm/s, 6.7 mm/s, 3.3 deg/s). Creep check: peak static torque 0.79 N m =
  73 % of MG996R stall at 6 V, min stability margin 14.5 mm, all joint limits ok. Lower is not recommended: 30 mm
  lower needs 81 %, 40 mm lower 83 % (`crawl_check.py` stance sweep; manual chapter 10).
- **Command `c`** (standing only): one creep cycle in place steps each foot out 20 mm, then the body lowers 20 mm at
  10 mm/s with all feet planted; `c` again reverses it (rise first, then step in).
- **Body rotation `i k` (pitch), `j l` (roll), `u o` (yaw), `b` level:** 2 deg per key, ramped at 15 deg/s,
  standing only. A pose is accepted only if every leg is reachable, inside its joint limits and below 75 % of stall
  with W/4 per foot (`Controller::poseOk`). Caps WALK 15/7/12 deg, CRAWL 20/12/12 deg (roll/pitch/yaw).
- **Firmware restructured (flagged):** the whole state machine is now `dd::Controller` in `DragonDogKinematics.h`;
  the sketch only does I/O. Feet are **stateful** (a stance foot stays where it landed): the stateless gait dragged
  stance feet up to 15 mm when the speed changed. At a constant speed the controller equals `gaitFeetN()` to
  8e-13 mm (host test). Speed ramps changed from 20 mm/s^2 to full speed in 2.5 s (12 mm/s^2, 4 mm/s^2,
  2 deg/s^2; the minimum is 1.6 s, derived in chapter 10). A stop now steps every leg once at zero speed.
- **Checks:** `firmware/DragonDog/test/crawl_sim.cpp` runs the controller on `test/crawl_script.txt`; over 88 s:
  0 unreachable targets, 0 joint-limit clamps, stance-foot slip 0.01 mm, margin >= 12.6 mm, peak 73 % of stall.
  Build 20 060 bytes flash (65 %), 935 bytes RAM; controller tick 11.9 ms on the ATmega328P (simavr) + ~1.8 ms I2C.
- **Video:** `cad/dragondog/out/video/DragonDog_crawl_and_body_rotation.mp4` (`animate_crawl.py`), driven tick by
  tick by the controller output.
