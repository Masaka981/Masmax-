# 6. Steady bed

A tabletop model (about 1:6) of a stretcher that stays level on rough ground and leans against braking. Two MPU-6050 sensors
feed three servos. Three soft springs take the fast shaking that servos are too slow for.

**Model only. Never carry a person on it.** Nothing here has been built yet: see [What is tested](#what-is-tested).

| You need | Where |
|---|---|
| Program | `firmware/BedStabilizer/` (settings in `Config.h`) |
| Monitor and measuring page | `tools/bed-monitor.html`, opened in Chrome or Edge on a computer |
| Files to print and laser cut | `hardware/bed/stl/`, `hardware/bed/laser/` |
| Simulation video, servos off and on | [`docs/media/steady-bed-simulation.mp4`](media/steady-bed-simulation.mp4) |
| Shopping list | `hardware/bed/bom.csv` |

## How it works

| Movement | Who handles it | How |
|---|---|---|
| Floor tilts on a bump or slope | Servos | The floor sensor sees the tilt and the arms move the opposite way. The bed sensor removes what is left |
| Fast shaking | Springs | They are soft enough that quick vibration does not get through. Grease stops the bed bouncing on |
| Braking | Servos | The floor sensor feels it and the front of the bed rises, up to 7°, so the dummy is pressed into the mattress and slides less |

An accelerometer cannot tell braking from a slope. The program uses the gyro for quick changes and gravity only slowly, so a
short stop is not mistaken for a hill. Braking for more than a few seconds will still slowly fool it.

## Print and cut

| File | Copies | Material | Walls / infill |
|---|---|---|---|
| `axle_block.stl` | 4 | PETG | 4 / 60% |
| `bracket.stl` | 3 | PETG | 3 / 40% |
| `arm.stl` | 3 | PETG | 4 / 100% |
| `ball_cup.stl` | 3 | PETG | 4 / 100% |
| `strut_rod.stl`, `strut_sleeve.stl` | 3 + a spare | PETG, standing, 5 mm brim | 4 / 100% |
| `wheel.stl` | 4 | TPU | 3 / 30% |
| `rail.stl` | 2 | PLA | 4 / 100% |

The STL files already lie the right way up, and none should need supports. Laser parts, drawn at exact size: 6 mm floor, 5 mm deck, 3 mm tray. Before
printing, measure one servo and its plastic horn: the bracket window is 23.2 x 12.6 mm, and the pocket in the arm fits a
horn 16 mm long, 7 mm wide at the hub and 4.2 mm at the tip.

## Wiring

Use the half of the breadboard nearest the battery. Each column joins five holes. Count from the right-hand edge of the
floor (right as seen by someone facing forward).

| Column | What goes there |
|---|---|
| 1 | Battery +, capacitor long leg, red wire of all three servos |
| 3 | Battery −, capacitor striped side, brown wire of front and left servo, short wire to column 4 |
| 4 | Short wire from column 3, brown wire of right servo, Arduino GND, GND of both sensors |
| 8 | Arduino 5V, VCC of both sensors |
| 10 | Arduino A4, SDA of both sensors |
| 12 | Arduino A5, SCL of both sensors |

| Straight to the Arduino | Pin |
|---|---|
| Orange wire of front / left / right servo | D9 / D10 / D11 |
| AD0 of the **floor** sensor (leave it open on the bed sensor) | 3.3V |
| Optional calibrate button, to GND | D7 |

- Never power the servos from the Arduino's 5V pin. The two supplies share only GND.
- A capacitor the wrong way round can burst. Check it twice.
- Mount both sensors **chip side down**, the printed Y arrow to the front and the X arrow to the left. Another way
  round works too: change `BED_AXES` or `FLOOR_AXES` in `Config.h`.
- The bed sensor's wires must be thin and hang in a loose loop. A stiff cable pulls on the bed and spoils the result.

## First power-up

1. Leave the arms off and the bed sensor unplugged. Upload `BedStabilizer`, open the monitor page and connect. Close the
   Arduino Serial Monitor first: only one program can use the port.
2. Switch the servo battery on. All three shafts turn to the middle and hold.
3. Fit the arms as level as the teeth allow. Battery off, USB out, then finish the build and wire the bed sensor.
4. Power on, connect, and **turn leveling off**. Check:

| Do this | You should see | If not |
|---|---|---|
| Lift the trolley's left side | Bed and floor "side to side" both go up | That sensor is turned the wrong way: arrows, or `..._AXES` |
| Lower its nose | Bed and floor "front to back" both go up | Same |
| Press Raise for each arm | That arm goes up | Two servo wires swapped, or set `SERVO_DIR` to −1 for that arm |
| Nudge each arm | Arm level | More than 120 µs: move it one tooth on the shaft |

5. Turn leveling on, stand the trolley still on a level table, and press **Calibrate level**. This is saved.
6. Tilt the floor slowly by hand. The bed stays level. If it tips further, switch off and repeat step 4.

Lift the trolley by its floor. Pulling the bed up pulls the struts apart.

## Measure it

Build a track about 2 m long. Drive it by hand or pull it with a string, at the same speed every time.

| Track | How | Row to read |
|---|---|---|
| Rough road | 8 mm high strips, 7 cm long, under the left and right wheels in turn, 85 mm apart | Average tilt |
| Washboard | Flat sticks 4 mm high across the track, every 28 mm | Shaking |
| Braking | Smooth floor. Push, then stop within about 10 cm. The page must show at least 0.08 g for the floor | Strongest push |

1. Press **Start the test**. It asks for one drive with the servos off and one with them on.
2. Each result is the bed as a percentage of the floor. **Lower is better.** 100% means the bed moves as much as the floor.
3. Repeat each track three times and note all three. If they differ by more than the gain you see, you cannot claim the gain.
4. **Save recording** gives a CSV file with every reading, for a report.

The servos should clearly lower tilt. They will hardly change shaking: compare that with the floor, or swap the
springs for solid tubes to see what the springs do. Shaking is a plain average (RMS), not a medical comfort value.

## Tuning

Change one value in `Config.h`, upload, and repeat the same track.

| Problem | Change |
|---|---|
| Bed trembles or hums | Lower `KD_S`, then `KP` |
| Bed follows bumps late | Raise `LEAD_S` in steps of 0.01. Too much makes it overshoot |
| Bed keeps bouncing | More or thicker grease in the struts |
| Slides or sticks, then jumps | Sand the strut rods |
| Leans when you only push off gently | Raise `LEAN_DEADBAND_G` |
| Bed still tilted when parked | Calibrate again |
| Arduino restarts when the servos move | Weak cells, a missing capacitor, or servos on the 5V pin |

## Commands

115200 baud. Each line may end with a `*` checksum, as in [the telemetry protocol](03-telemetry-protocol.md).

| Send | Does |
|---|---|
| `CAL` | Calibrate level (standing still) |
| `STAB,0` / `STAB,1` | Leveling off / on |
| `BRAKE,0` / `BRAKE,1` | Leaning against braking off / on |
| `TEST,10` / `STOP` | Measuring test with two 10 s drives (3 to 120 s) / stop |
| `LEG,F,30` | Hold one arm (`F`, `L`, `R`) at an angle for 3 s |
| `TRIM,L,10` | Add microseconds to one arm's middle, and save. `0` clears it |
| `STAT`, `PING` | Slowest loop in µs, name |

| Receive | Fields |
|---|---|
| `B` (20 a second) | ms, bed roll, bed pitch, floor roll, floor pitch (deg), bed shake, floor shake (m/s²), forward (g), lean (deg), arms F, L, R (deg), flags |
| `R` (after each drive) | `OFF` or `ON`, tilt bed, floor, %, shake bed, floor, %, push bed, floor, %, samples |
| `I` | Messages |

Roll is positive with the left side up, pitch with the nose down. Flags: 1 leveling, 2 bed sensor, 4 floor sensor, 8 braking.

## What is tested

| Checked | Result |
|---|---|
| Compiled program on an emulated Uno, with noisy, crooked, drifting sensors and servos with delay | Passes (`firmware/test/bed.mjs`). Slowest loop 6 ms of 10 ms |
| 3D motion simulation, servos on (off) | Bumps: bed tilts 0.45 (1.22) times as much as the floor. Braking at 0.2 g: average push 0.08 (0.16) g. Washboard: shaking 0.61 (0.53) of the floor's |
| Monitor page | Tested with data recorded from the emulator, not with a USB board |
| Real hardware, printed fits, strength of printed parts | **Not tested** |

On the washboard the servos make the shaking slightly worse in the simulation. The real model will do less well than the
simulations: use the numbers you measure, not these.
