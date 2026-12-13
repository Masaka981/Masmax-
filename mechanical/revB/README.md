# PORT-CRANE Rev B: TT DC motors, aluminium tube frame, 608 bearings, twistlock gripper

Rev B redesigns the [Rev A crane](../README.md) around parts that are cheap and easy to get:

| Rev A | Rev B |
|---|---|
| 4 × NEMA17 steppers + A4988, open loop | 4 × **yellow TT DC gear motors (1:48)**, each with a 20-slot **encoder** disc + LM393 slot sensor, **closed-loop** PI control on 2 × TB6612FNG |
| 2020/2040 V-slot extrusion + V-wheels | **¾ in square aluminium tube, 19.05 × 0.85 mm wall**, printed joints |
| Mini V-wheels, 623 sheaves, worm gear | **608 ZZ bearings** in every rolling part (bogie rollers, guide rollers, idlers, trolley wheels, sheaves, drum shaft) |
| 12 V electromagnet | **Mechanical twistlock gripper**: an SG90 servo turns two twistlocks 90° under slots in the container roof |
| Arduino Uno + CNC shield | **Arduino Mega 2560** (4 encoder interrupts, 4 PWM, servo) |

| | |
|---|---|
| Illustrated build document | [`docs/crane/PORT-CRANE_RevB_mechanical_design.pdf`](../../docs/crane/PORT-CRANE_RevB_mechanical_design.pdf) |
| Mechanism animation | [`docs/crane/PORT-CRANE_RevB_mechanisms.mp4`](../../docs/crane/PORT-CRANE_RevB_mechanisms.mp4) |
| Printable parts (STL, print orientation) | [`stl/`](stl/) (28 parts) |
| Parametric source | [`cad/params.scad`](cad/params.scad) (dimensions) · [`cad/parts.scad`](cad/parts.scad) (parts) |
| Firmware | [`firmware/PortCraneB`](../../firmware/PortCraneB) (same serial protocol as Rev A, so the [console](../../desktop/crane-console.html) works unchanged) |
| Renders | [`docs/img/`](docs/img/) |

![Rev B assembly](docs/img/overview.jpg)

> **Check these against your parts before printing.**
> * **Tube.** "0.75 × 0.85" is read as **¾ in (19.05 mm) square tube with a 0.85 mm wall**. Every joint
>   pocket is `TUBE + 0.45` = 19.5 mm. If your tube measures differently, change `TUBE` and `TUBE_WALL` in
>   `cad/params.scad` and re-export: all pockets, clamps and offsets follow.
> * **TT motor.** TT motors vary between makers. The model uses a gearbox of 37.5 × 22.4 × 18.8 mm, the output
>   shaft 11.25 mm from the gearbox end, D-shaft 5.4/3.7 mm, mounting holes at (20.2, ±8.6) mm from the shaft.
>   Measure yours and correct `TT_GB`, `TT_SX`, `TT_SH` and `TT_HOLES` before printing the motor brackets
>   (`gantry_drive`, `trolley_drive`, `hoist_motor_mount`), the `gt2_pulley`, `enc_disc` and `shaft_coupler`.
>   Print one `gt2_pulley` first and check that it is tight on the shaft.

## 1. How each motion works

| Motion | Mechanism | Ratio | Firmware |
|---|---|---|---|
| **Gantry** (crane along the quay) | 4 printed **bogies**, each with 2 × 608 **load rollers** on M8 axles rolling on top of a tube rail. The two land-rail bogies also carry 4 × 608 **guide rollers** on vertical M8 bolts that grip the rail sides; the sea side floats, so the crane cannot bind if the rails are not perfectly parallel. Per rail, a GT2 belt is **fixed at both rail ends**; a TT motor under the `gantry_drive` with two 608 idlers forms an **omega** loop, so the motor pulls itself along the belt. Land and sea motors are separate; the firmware keeps them in step from their encoders and stops with `SKEW` if they differ by more than `skew` mm. | 24T GT2 = 48 mm/turn; 40 counts/turn | `gCpm 833` |
| **Trolley** (across the quay) | Two **trolley trucks**, one on each girder tube, each with 2 flanged **wheels on 608s** (cantilever M8 axles). The inner flanges keep the gauge. Two 19.05 tube **cross tubes** join the trucks and carry 4 **sheave hangers**. A horizontal GT2 loop runs from the `trolley_drive` (TT motor at the boom root) to the 608 **tip idler** and back; both ends are clamped on the +Y truck. | 48 mm/turn | `tCpm 833` |
| **Hoist** | TT motor → `shaft_coupler` → **M8 threaded rod** in two 608s in the `hoist_block`s → Ø20 **drum** (two rope compartments). Stopped, the TB6612 shorts the motor (brake) and the 1:48 gearbox holds the load. | 1 turn = 62.8 mm of rope = 31.4 mm of lift | `hCpm 1273` |
| **Reeving** | Each of the 2 ropes: drum → trolley sheave A → down round the spreader sheave → up over trolley sheave B → tied at the boom tip. Trolley travel moves rope through the sheaves without changing the spreader height. 6 sheaves on 608s. | 2 falls per rope | `ropeL0 60` (anti-sway) |
| **Hoist limit** | **Screw limit switch**, as on real hoists: an M8 nut in the `limit_slider` rides on the drum rod (1.25 mm per turn), guided in the `hoist_limit` slot; at the top it presses a KW12. Homing reference and over-travel stop. | — | `hTop 495` |
| **Spreader** | An SG90 hangs upside down in the spreader. Its double horn drives two **parallelogram links** to the **cranks** of two **twistlocks** at y = ±55. Open (45°) the twistlock head lines up with the 6.6 × 12.6 slot in the container roof; locked (135°) it is turned 90° and hooks under the roof. A KW12 **landed** switch closes when the spreader sits on a box; `L1` (lock) and `L0` (unlock) are refused unless it is closed. 4 guide clips centre the spreader. | — | `lkDeg 135`, `ulDeg 45`, `dwell 600` |

Home switches (KW12 roller-lever micro-switches, normally open to GND, firmware pull-ups):

| Switch | Mounted on | Tripped by | Sets |
|---|---|---|---|
| Gantry home | land-side, −Y `bogie` (2 × M2) | post on the −Y `rail_end` | `g = 0` |
| Trolley home | −X end of the +Y `trolley_truck` (2 × M2) | rib on top of the +Y `hoist_block` | `t = 0` |
| Hoist top | `hoist_limit` (2 × M2) | `limit_slider` (screw limit) | `h = hTop` |
| Landed | pocket in the `spreader` (2 × M2) | container roof | landed flag |

### Coordinates

X across the quay (boom axis), Y along the rails, Z up from the desk. Firmware coordinates: trolley
`t = X − 34`, gantry `g = Y_crane + 22`, hoist `h` = height of the spreader underside above the desk. Quay and
ship deck are at Z = 40 and a container is 30 high. Slots and bays are the same as Rev A and the console:
backreach t = 30, 70 · truck lanes 250, 300, 350 · ship rows 550, 590, 630, 670 · bays g = 100, 250, 400.

## 2. Electronics and wiring

Arduino Mega 2560, 2 × TB6612FNG (VM = 6–7.4 V for the TT motors, VCC = 5 V), 6 V 3 A supply for the motors
and a separate 5 V 2 A (or a UBEC) for the SG90 and the logic, common GND. NC E-stop between A0 and GND
(the firmware then short-brakes every motor; for a hard cut also put a contact in series with the motor supply).

| Function | Mega pin | Notes |
|---|---|---|
| M0 gantry, land rail | PWM D5, IN D22/D23, encoder D2 | TB6612 #1 channel A |
| M1 gantry, sea rail | PWM D6, IN D24/D25, encoder D3 | TB6612 #1 channel B |
| M2 trolley | PWM D7, IN D26/D27, encoder D21 | TB6612 #2 channel A |
| M3 hoist | PWM D8, IN D28/D29, encoder D20 | TB6612 #2 channel B |
| STBY (both TB6612) | D30 | HIGH = drivers on (`$OFF`/`$ON`) |
| Gantry / trolley / hoist-top / landed switches | D31 / D32 / D33 / D34 | to GND, internal pull-ups |
| Twistlock servo SG90 | D9 | 5 V from the separate supply |
| Beacon LED · E-stop · reset · buzzer | D13 · A0 · A2 · A3 | |
| Encoder sensors (LM393 "H206" boards) | VCC 5 V, GND, D0 → encoder pin | 4 boards |

Encoders are counted on both edges (`CHANGE`): 20 slots → 40 counts per output-shaft turn. A slot sensor
has one channel, so each count takes the sign of the direction the motor is being driven; this is why the
motors are braked, not left to coast, when they stop. Each motor runs
its own loop every 10 ms: feed-forward `Ff × v` + `kP × error` + `kI × ∫error`, plus `pwmMin` to get
over the motor's dead band. At rest within one count the motor is braked. If an axis falls more than `ferr` mm
behind (jam, belt slipping) the crane stops with `STALL`.

## 3. Printed parts

PETG, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 5 top/bottom layers. Each STL is already in print orientation.
Only `gantry_drive` needs supports (under the motor pocket). Bearings press in with a vise; ream the 608 seats
with a 22 mm reamer or sand lightly if they are too tight.

| Part | Qty | Size X × Y × Z (mm) | Infill | ≈ g each | What it does |
|---|---|---|---|---|---|
| `bogie` | 4 | 58 × 64 × 76 | 50 % | 40 | 2 × 608 load rollers; land ones + 4 × 608 guide rollers; sill passes through, leg plugs in on top |
| `rail_end` | 4 | 106 × 23 × 89 | 40 % | 15 | rail end cap, deck screws, gantry belt clamp, home striker post |
| `gantry_drive` | 2 | 119 × 78 × 56 | 50 % | 35 | clamps the sill; TT motor + encoder; 2 × 608 omega idlers. **Supports** |
| `tee` | 8 | 26 × 26 × 46 | 50 % | 9 | leg → portal beam (4), leg → top tie (4) |
| `girder_saddle` | 4 | 26 × 26 × 48 | 50 % | 7 | open-top U: hangs a girder beside a leg (M4 × 60 through) |
| `cross_clamp` | 4 | 26 × 26 × 48 | 50 % | 8 | end tie under each girder end |
| `trolley_truck` | 2 | 110 × 48 × 58 | 50 % | 42 | 2 wheel axles, 2 cross-tube sockets; +Y one: belt clamps + home switch |
| `trolley_wheel` | 4 | Ø32 × 17 | 100 % | 3 | flanged wheel on a 608 |
| `sheave` | 6 | Ø31 × 9 | 100 % | 2 | rope sheave on a 608 (4 trolley, 2 spreader) |
| `sheave_hanger` | 4 | 80 × 24 × 26 | 50 % | 13 | sheave axle under a cross tube |
| `belt_tyre` | 5 | Ø30 × 9 | 100 % | 1 | flanged belt idler tyre over a 608 (4 gantry, 1 tip) |
| `gt2_pulley` | 3 | Ø21 × 8 | 100 % | 1 | GT2 24T on the TT D-shaft (2 gantry, 1 trolley) |
| `enc_disc` | 4 | Ø25 × 7 | 100 % | 0.5 | 20-slot encoder disc, **print in black** |
| `trolley_drive` | 1 | 40 × 59 × 83 | 50 % | 11 | trolley TT motor at the boom root, slides for belt tension |
| `tip_bracket` | 1 | 61 × 108 × 37 | 50 % | 30 | tip idler (608) + 2 rope dead-end posts |
| `hoist_block` | 2 | 30 × 46 × 34 | 60 % | 10 | 608 for the drum rod, clamps a girder |
| `hoist_drum` | 1 | Ø32 × 92 | 60 % | 17 | Ø20 drum, 2 compartments, M8 nuts in hex pockets |
| `hoist_motor_mount` | 1 | 47 × 70 × 40 | 50 % | 12 | hoist TT coaxial with the rod |
| `shaft_coupler` | 1 | Ø16 × 19 | 100 % | 2 | TT D-shaft → M8 rod |
| `hoist_limit` | 1 | 30 × 50 × 59 | 50 % | 8 | screw-limit body, KW12 seat |
| `limit_slider` | 1 | 16 × 37 × 10 | 100 % | 2 | M8 nut carrier, presses the switch |
| `spreader` | 1 | 30 × 145 × 32 | 50 % | 17 | SG90 pocket, 2 sheave axles, 2 twistlock bores, landed switch |
| `spreader_guide` | 4 | 12 × 11 × 11 | 100 % | 0.4 | corner guide clips |
| `twistlock` | 2 | 11 × 6 × 15 | 100 % | 0.3 | twistlock (PETG or, better, PA/CF) |
| `lock_crank` | 2 | 17 × 17 × 4 | 100 % | 0.2 | crank on the twistlock D-flat |
| `lock_link` | 2 | 5 × 60 × 2 | 100 % | 0.4 | horn → crank links (M2 pins) |
| `container40` | 12+ | 28 × 139 × 30 | 15 % | 14 | 40 ft box 1:87 with 2 roof slots for the twistlocks |
| `electronics_tray` | 1 | 118 × 135 × 9 | 30 % | 35 | Mega + 2 × TB6612 tray |

Total ≈ 560 g for the crane + ≈ 170 g for 12 containers.

## 4. Bought parts

### Aluminium tube cut list (19.05 × 19.05 × 0.85 mm, cut square, deburr inside and out)

| Qty | Length (mm) | Use |
|---|---|---|
| 2 | 880 | quay rails (lying on the deck, 300 mm apart) |
| 2 | 264 | sills (bogie to bogie, along Y) |
| 4 | 522 | legs (from the bogie socket to the top tee) |
| 2 | 274 | low portal beams (along X, Z = 160) |
| 2 | 250 | top ties (along Y over the legs, Z = 645) |
| 2 | 960 | girders (boom, along X, Z = 560) |
| 2 | 206 | end ties (along Y under the girder ends) |
| 2 | 200 | trolley cross tubes |

≈ 8.2 m in all: buy 3 × 3 m lengths. Check the leg length on the assembled bogie + tee before cutting all four.

### Motion hardware

| Item | Qty | Where |
|---|---|---|
| TT DC gear motor 1:48, 3–6 V, **double shaft** | 4 | gantry × 2, trolley, hoist |
| LM393 slot-type speed sensor board ("H206") | 4 | encoders |
| 608 ZZ bearing (8 × 22 × 7) | 33 | bogie load rollers 8, guide rollers 8, omega idlers 4, tip idler 1, trolley wheels 4, sheaves 6, drum rod 2 |
| GT2 6 mm open belt | 5 m | gantry 2 × ≈ 0.98 m, trolley ≈ 1.75 m (+ clamping ends) |
| M8 threaded rod | 300 mm | drum shaft (cut to 276) |
| M8 nut | 4 | 2 in the drum, 1 in the limit slider, 1 lock nut |
| M8 bolts + nyloc nuts (round lengths up to what you have through the printed part) | 31 | bogie load axles 8 × M8 × 65, guide rollers 8 × M8 × 40, trolley wheels 4 × M8 × 30, trolley sheaves 4 × M8 × 40, spreader sheaves 2 × M8 × 30, idlers 5 × M8 × 35 |
| M8 washers | 60 | one each side of every 608 inner race (or use the printed race spacers) |
| SG90 micro servo (metal gear MG90S recommended) | 1 | twistlocks |
| KW12 roller-lever micro-switch | 4 | home × 2, hoist top, landed |
| Braided Dyneema line 0.3–0.5 mm | 5 m | 2 hoist ropes |

### Fasteners

| Item | Qty | Where |
|---|---|---|
| M3 × 8 set screw (grub) or M3 × 10 + nut in the nut slots | 40 | every tube joint |
| M3 × 6 / M3 × 25 | 12 | TT motors (2 × M3 × 25 each through the gearbox), sensor boards |
| M3 × 16 + nut | 12 | hoist blocks, hoist limit, rail-end belt clamps, rope posts |
| M4 × 35 + nyloc | 12 | bogie → sill and leg pins (drill through the tube on assembly) |
| M4 × 60 + nyloc | 4 | girder saddles (through girder and leg) |
| M2 × 10 self-tapping | 10 | switches, twistlock retaining screws |
| M2 × 8 pins (or bolts + nyloc) | 4 | lock links |
| Wood screws 3.5 × 20 | 16 | rail ends and electronics tray to the base board |

### Electronics

Arduino Mega 2560, 2 × TB6612FNG breakout, 6 V 3 A supply (motors), 5 V 2 A UBEC (servo + logic), NC
mushroom E-stop, reset push button, 5 V buzzer, amber LED + 220 Ω, optional HC-05 Bluetooth, Dupont and
28 AWG cable, 4-core flexible cable for the trolley/spreader festoon.

## 5. Assembly

1. **Print and prepare.** Press 608s into the wheels, sheaves, tyres and hoist blocks. Press the encoder discs
   onto the second (back) shaft of each TT motor and the pulleys onto the output shafts. Cut and deburr the
   tubes.
2. **Base.** 18 mm board 1030 × 1020 with a 22 mm deck so that the deck top is 40 mm above the desk. Lay the two
   rails 300 mm apart (centres) and screw the four `rail_end`s down; the rails must be parallel to ±0.5 mm (the
   floating sea side takes the rest).
3. **Bogies.** Bolt the load rollers in on their M8 axles. On the two land bogies fit the 4 guide rollers on
   vertical M8 bolts; adjust with washers so they touch the rail sides without pinching. Set the bogies on
   the rails, slide the sills through, square them and drill/pin with M4 × 35.
4. **Gantry drives.** Clamp a `gantry_drive` on each sill, centred, motor hanging underneath with the pulley
   in line with the belt. Fit the 2 idlers.
5. **Portal.** Plug the legs into the bogie sockets (pin with M4). Add the 4 lower tees and portal beams, and the
   4 top tees and top ties. Square the frame before tightening the set screws.
6. **Girders.** Hang each girder in its two saddles (M4 × 60 through girder and leg), join the girder ends with
   the end ties and cross clamps.
7. **Trolley.** Fit the wheels to the trucks (inner flanges inside the girders), push the cross tubes in, set
   the trolley on the girders and add the 4 sheave hangers + sheaves.
8. **Hoist.** Clamp the two `hoist_block`s on the girders at X = −45 and drill Ø9 through the girders on the rod
   line. Put the rod through: block, drum (2 nuts in the hex pockets), block, limit slider nut. Fit the coupler
   and the `hoist_motor_mount` with the hoist TT on the +Y side, and the `hoist_limit` + KW12 on the −Y side.
9. **Trolley drive and tip.** Clamp the `trolley_drive` on the girders at the boom root, the `tip_bracket` at the
   tip, fit the tip idler.
10. **Belts.**
    * *Gantry (× 2):* clamp one end in the −Y `rail_end`, over the first idler, round the pulley, over the second
      idler, clamp in the +Y `rail_end` pulled taut. Same tension both sides (pluck: same note).
    * *Trolley:* clamp one end on the +Y truck, round the drive pulley, along to the tip idler, round, and back to
      the second clamp. Tension by sliding the `trolley_drive` back along the girders.
11. **Reeving (× 2).** Tie each rope to its drum compartment and wind 3 turns on. Over trolley sheave A, down round
    the spreader sheave, up over sheave B, tie to the post at the tip. Adjust until the spreader hangs level.
12. **Spreader.** Fit the SG90 upside down, centre it (90°), fit the horn and links; with the servo at
    `ulDeg` the twistlock heads must line up with the container roof slots.
13. **Switches and wiring.** Screw on the 4 KW12s, wire as in §2, run the trolley/spreader cable as a festoon.

## 6. Calibration and first test

1. Upload `firmware/PortCraneB` (board: Arduino Mega 2560, library: Servo). Open the console or a serial
   terminal at 9600 baud: `$INFO` → `@INFO PORT-CRANE 2.0B`.
2. **Directions.** With the E-stop released, `J 20 0 0` must move the gantry towards +Y, `J 0 20 0` the trolley
   towards the sea, `J 0 0 20` the spreader up. If one runs backwards, `$SET gInv 1` (or `tInv`, `hInv`), or
   swap its motor wires. (The slot sensors have one channel, so the firmware counts in the direction it is
   driving the motor; flipping `Inv` keeps motor and count directions together.)
3. **Dead band.** `$SET kP 0`, `$SET kI 0`, then raise `pwmMin` until the slowest jog just moves each axis;
   restore `kP 120`, `kI 150`.
4. **Counts per metre.** `$H` to home, `M 400 * *`, measure the travel; `gCpm = 833 × 400 / measured`. Same for
   the trolley (`tCpm`). For the hoist lower 200 mm and measure with a ruler (`hCpm`).
5. **Feed-forward.** Jog at full speed and watch `$ST`: if an axis lags behind its target all the time, raise
   its `Ff` by 10 %; if it overshoots, lower it.
6. **hTop.** After homing, lower the empty spreader onto the deck: `$ST` should show `h ≈ 40`. If it shows
   `40 + e`, set `hTop` to `495 − e`.
7. **Twistlocks.** Land on a container: `L1` must turn the heads 90° (`lkDeg`), `L0` back (`ulDeg`). Adjust in
   5° steps until they turn freely in the slots. `$SAVE`.
8. **Pick & place.** Put a container in truck lane 250 and run *quay → ship row* from the console.

The host test `firmware/test/crane_b_test.cpp` runs the firmware against a simulated crane (DC motor model
with dead band, uneven land/sea motors, rope pendulum, switches and twistlocks): homing, moves, skew and stall
stops, landing, locking and a full pick & place. CI runs it on every push.

## 7. Regenerating files

```bash
sudo apt install openscad        # 2021.01 or newer
./make_stl.sh                    # stl/*.stl, print orientation
./make_stl.sh assembly           # build/asm/*.stl, assembly frame (for the renders)
python3 tools/stlcheck.py --reseat stl/*.stl   # size, bed contact, watertight, mass
tools/render/export_params.sh    # build/params.json for the renderer
# renders, video and PDF (run from a folder with playwright + chromium, three@0.149, marked; needs ffmpeg):
node tools/render/render_stills.js docs/img
node tools/render/render_video.js ../../docs/crane/PORT-CRANE_RevB_mechanisms.mp4
node tools/render/make_pdf.js ../../docs/crane/PORT-CRANE_RevB_mechanical_design.pdf
```
