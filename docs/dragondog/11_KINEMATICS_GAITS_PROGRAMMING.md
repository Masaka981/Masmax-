# 11. Kinematics, walking gaits, MATLAB simulation and firmware (programming manual)

Deliverable: **`cad/dragondog/out/DragonDog_Kinematics_Gaits_Manual.pdf`** (45 pages, built by `manual_pdf.py`).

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
  (creep gait, HC-05 commands w s q e a d x h ?). `firmware/DragonDog/test/host_test.cpp` checks the C++ port on a PC
  against `ref_gait.csv`; `test/avr_timing/` measures the compute time per tick in simavr.
- `cad/dragondog/manual_figs.py`, `manual_pdf.py`: manual figures and PDF.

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
