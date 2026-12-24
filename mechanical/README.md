# PORT-CRANE: mechanical design (print, buy, build)

This folder turns the PORT-CRANE model into something you can manufacture and test: parametric OpenSCAD
sources, ready-to-slice STL files, a bill of materials, a cut list, assembly steps, and close-up renders and an
animation of every mechanism that moves.

| | |
|---|---|
| Full illustrated build document | [`docs/crane/PORT-CRANE_mechanical_design.pdf`](../docs/crane/PORT-CRANE_mechanical_design.pdf) |
| Mechanism animation (60 s) | [`docs/crane/PORT-CRANE_mechanisms.mp4`](../docs/crane/PORT-CRANE_mechanisms.mp4) |
| Printable parts (STL, print orientation) | [`stl/`](stl/) |
| Parametric source | [`cad/params.scad`](cad/params.scad) (dimensions) · [`cad/parts.scad`](cad/parts.scad) (parts) |
| Renders | [`docs/img/`](docs/img/) |

![Assembly](docs/img/overview.jpg)

## 1. How each motion works

| Motion | Mechanism | Drive ratio | Firmware |
|---|---|---|---|
| **Gantry** (crane along the quay) | Two printed **bogies** per rail, 4 mini V-wheels each, in the grooves of a 2020 rail lying on the deck. Per rail, a GT2 belt is **fixed at both rail ends**; the NEMA17 (shaft down) and two idlers on the `omega_mount` form an omega loop, so the motor pulls itself along the belt. Both motors get the same STEP/DIR (A slot cloned to X). | 20T GT2: 40 mm/rev, 1/8 step | `gSpm 4000` |
| **Trolley** (across the quay) | Printed **trolley plate** on 4 mini V-wheels on the +Y face of the 2040 boom (top wheels fixed, bottom eccentric). Both belt ends are clamped to the trolley; the motor at the boom root and a tensioning idler at the boom tip close the loop. | 20T GT2: 40 mm/rev, 1/8 step | `tSpm 4000` |
| **Hoist** (spreader up/down) | NEMA17 → steel **worm** → 20-tooth brass **worm wheel** → 8 mm shaft in two 608 bearings → Ø20 printed **drum** with two rope compartments. The worm is self-locking: the load cannot back-drive it. | 1:20 worm, 2 falls: 31.4 mm of lift per drum turn, 1/2 step | `hSpm 25465` |
| **Reeving** | Each of the 2 ropes: drum → trolley sheave A → down round the spreader sheave → up over trolley sheave B → tied to the boom tip. Trolley travel moves rope through the sheaves without changing the spreader height. Spreader sheave pitch Ø25.6 = sheave spacing 42 − trolley sheave Ø16.4, so the 4 falls hang vertical. | — | `ropeL0 70` (anti-sway) |
| **Spreader** | P20/15 electromagnet in a pocket grips a steel washer glued in the container roof. A KW12 roller lever reaches through the plate: **landed** switch. A striker post trips the **hoist-top** switch on the trolley yoke. Four guide clips centre it on the box. | — | `landSw 1`, `hTop 385` |

Home switches (all KW12 roller-lever micro-switches, normally open to GND, pull-ups in the firmware):

| Switch | Mounted on | Tripped by | Sets |
|---|---|---|---|
| Gantry home (X−) | land-side, −Y `bogie` (2 × M2 in its outer wall) | striker tab of the `rail_belt_clamp` at the rail's −Y end | `g = 0` |
| Trolley home (Y−) | outer face of the `trolley_plate` (2 × M2) | edge of the `hoist_frame` top plate | `t = 0` |
| Hoist top (Z+) | `trolley_yoke` boss (2 × M2) | striker post on the `spreader` | `h = hTop` |
| Landed | pocket in the `spreader` (2 × M2) | container roof | landed flag |

### Coordinates

The CAD is drawn in a world frame: X across the quay (boom axis), Y along the rails, Z up from the desk. The
firmware coordinates are offset to the home switches:

* trolley: `t = X − 21` (switch trips with the trolley centre at X = 21);
* gantry: `g = Y_crane + 23` (switch trips with the crane centre at Y = −23);
* hoist: `h` = height of the spreader underside above the desk (no offset). The quay deck and ship deck are at
  Z = 40, so a stack of *n* containers has its top at `40 + 30·n`.

Console slots (firmware `t`): backreach 30, 70 · truck lanes 250, 300, 350 · ship rows 550, 590, 630, 670.
Bays (firmware `g`): 100, 250, 400.

## 2. Printed parts

PETG (or ABS/ASA), 0.4 mm nozzle, 0.2 mm layers, **4 walls**, 5 top/bottom layers, no supports. Each STL is
already in its print orientation, flat face down. Masses are estimates at about 40 % gyroid infill.

| Part | Qty | Size X×Y×Z (mm) | Infill | ≈ g each | What it does |
|---|---|---|---|---|---|
| `bogie` | 4 | 54 × 70 × 29 | 40 % | 22 | 4 V-wheels in the rail, holds the sill; gantry home switch |
| `omega_mount` | 2 | 82 × 64 × 23 | 40 % | 27 | gantry NEMA17 (shaft down) + 2 idlers, bolts to the sill |
| `rail_belt_clamp` | 4 (2 mirrored) | 66 × 48 × 14 | 40 % | 13 | belt end at a rail end, M5 into the tapped extrusion; striker tab |
| `trolley_plate` | 1 | 90 × 80 × 20.5 | 50 % | 36 | trolley carriage: 4 V-wheels, 2 belt clamps, home switch |
| `trolley_yoke` | 1 | 64 × 78 × 25 | 50 % | 29 | 4 rope sheaves under the boom, hoist-top switch |
| `rope_sheave` | 4 | Ø20 × 6 | 100 % | 1 | trolley sheave, 623 bearing pressed in |
| `spreader_sheave` | 2 | Ø28 × 6 | 100 % | 2 | spreader sheave, 623 bearing pressed in |
| `hoist_frame` | 1 | 45 × 131 × 57 | 50 % | 35 | 2 × 608 seats, slotted NEMA17 plate for the worm mesh |
| `hoist_drum` | 1 | Ø28 × 80 | 60 % | 18 | rope drum, 2 × M3 set screws (nut traps) |
| `trolley_motor_mount` | 1 | 52 × 54 × 29 | 50 % | 21 | trolley NEMA17 on the boom root, belt-tension slots |
| `boom_tip_bracket` | 1 | 80 × 74 × 30 | 50 % | 24 | tensioning idler fork + 2 rope dead-end posts |
| `boom_hanger` | 2 | 44 × 34 × 68 | 50 % | 23 | hangs the boom under the portal cross beams |
| `spreader` | 1 | 30 × 145 × 50 | 50 % | 22 | magnet pocket, 2 sheaves, landed switch, striker |
| `spreader_guide` | 4 (2 mirrored) | 13 × 11 × 11 | 100 % | 0.4 | corner guide clips |
| `container40` | 12+ | 28 × 139 × 30 | 15 % | 14 | 40 ft box, 1:87, prints roof-down; glue a DIN 433 M8 washer in the recess |
| `electronics_tray` | 1 | 85 × 69 × 9 | 30 % | 13 | Arduino Uno + CNC shield V3 |

Total ≈ 450 g for the crane + ≈ 170 g for 12 containers. Press-fit the bearings with a vise; if a 623 is loose,
a drop of CA glue. Ream the 5.4 mm holes with a 5.5 drill if the wheels bind.

## 3. Bought parts

### Aluminium cut list (V-slot, cut square, deburr)

| Qty | Profile | Length | Use | Ends |
|---|---|---|---|---|
| 2 | 2020 | 880 | quay rails | tap M5 both ends (rail_belt_clamp) |
| 2 | 2020 | 290 | sills (bogie to bogie) | — |
| 4 | 2020 | 463 | legs | — |
| 2 | 2020 | 290 | top cross beams | — |
| 2 | 2020 | 280 | low portal beams (h = 160) | — |
| 1 | 2040 | 890 | boom | tap M5 in the 2 centre holes at the tip end |

### Motion hardware

| Item | Qty | Where |
|---|---|---|
| NEMA17 42 × 40 mm stepper, 1.5 A, 5 mm shaft | 4 | gantry ×2, trolley, hoist |
| GT2 20T pulley, bore 5, 6 mm belt | 3 | gantry ×2, trolley |
| GT2 smooth idler 20T size, bore 3 | 5 | gantry ×4, boom tip |
| GT2 6 mm belt (open) | 5 m | gantry 2 × ≈ 1.0 m, trolley ≈ 1.9 m |
| Mini V-wheel kit (wheel + 2 × 625 bearings) | 20 | bogies 16, trolley 4 |
| Eccentric spacer, 6.35 mm | 10 | bogie outer wheels 8, trolley bottom wheels 2 |
| Aluminium spacer 6.35 mm, M5 | 10 | fixed wheels |
| Worm gear set, module 1, ratio 1:20: steel worm (bore 5) + brass wheel (bore 8) | 1 | hoist |
| 608 ZZ bearing | 2 | drum shaft |
| Steel shaft Ø8 × 125 mm (or ground silver steel) + 2 shaft collars | 1 | drum shaft |
| 623 ZZ bearing | 6 | rope sheaves |
| Braided Dyneema line 0.3 mm (≥ 8 kg) | 5 m | 2 hoist ropes |
| Electromagnet P20/15, 12 V (M4 thread) | 1 | spreader |
| KW12 roller-lever micro-switch | 4 | home ×3, landed |
| DIN 433 M8 steel washer, Ø15 × 1.6 | 12+ | one per container roof |

### Fasteners (rounded up)

| Item | Qty | Where |
|---|---|---|
| M5 × 30 + nyloc nut + 2 washers | 20 | V-wheel axles |
| M5 × 10 + drop-in T-nut | 60 | corner brackets, bogie → sill, omega mount, hoist frame, motor mount, hangers |
| M5 × 12 | 8 | rail clamps (into the tapped rail ends), boom tip bracket |
| 2020 corner bracket (cast or printed) | 24 | portal joints |
| M3 × 8 | 16 | NEMA17 faces |
| M3 × 25 + nyloc | 5 | idler axles |
| M3 × 80 + nyloc | 3 | sheave axles (trolley ×2, spreader ×1) |
| M3 × 20 + nut | 6 | belt-clamp pinch screws, yoke → plate |
| M3 × 8 + nut | 2 | drum set screws |
| M2 × 12 self-tapping | 8 | switches |
| M2 × 6 self-tapping | 4 | spreader guide clips |
| M4 × 6 | 1 | magnet to spreader |

Electronics are as in [`docs/crane/DESIGN.md`](../docs/crane/DESIGN.md) §4: Arduino Uno + CNC Shield V3,
4 × A4988 (X/A/Y at 1/8 step, **Z at 1/2 step: MS1 jumper only**), 12 V 5 A supply, NC E-stop, MOSFET for the magnet.

## 4. Assembly

1. **Print and prepare.** Print everything in §2. Press the 623s into the 6 sheaves and the 608s into the
   hoist frame. Tap the rail ends and the boom tip M5.
2. **Base.** 18 mm board 1030 × 1020 with a 22 mm deck (quay) on the land side, so the deck top is 40 mm above
   the desk. Screw the two rails to the deck with corner brackets, **300 mm apart (centres)** and parallel to
   ±0.3 mm. Measure the gap at both ends.
3. **Bogies.** Fit 4 V-wheels per bogie: fixed spacers on the inner (−X) side, eccentric spacers on the
   outer (+X) side. Slide each bogie onto its rail from the end and turn the eccentrics until there is no play
   but you can still turn a wheel with two fingers.
4. **Sills and gantry drives.** Drop a 290 mm sill into the U-channels of each pair of bogies (2 × M5 + T-nuts
   per bogie). Bolt an `omega_mount` to the −X side of each sill, centred. Fit the NEMA17 shaft-down with its
   pulley 10 mm above the rail top, and the two idlers.
5. **Portal.** Stand the 4 legs on the sills, add the two low portal beams (h = 160) and the two top cross
   beams. Square the frame with a set square before tightening the brackets.
6. **Boom and trolley.** Fit the 4 V-wheels to the `trolley_plate` (top fixed, bottom eccentric) and slide it
   onto the boom from the tip end **before** the tip bracket goes on. Bolt the `trolley_yoke` up into the plate's
   foot flange (2 × M3) and fit its 4 sheaves on two M3 × 80 axles. Bolt the two `boom_hanger`s to the boom's
   −Y face at X = 200 and 500, then lift the boom and bolt the hangers up into the cross beams. Fit the
   `boom_tip_bracket` and the `trolley_motor_mount` (motor face out, pulley 25.5 mm from the boom centre line).
7. **Hoist.** Put the worm wheel, the two drum set-screw nuts and the drum on the 8 mm shaft, thread it through
   the `hoist_frame` bearings and lock it with the collars. Bolt the frame under the boom root (2 × M5 into the
   bottom slot). Fit the hoist NEMA17 with the worm on its shaft; slide the motor in its vertical slots until
   the worm meshes with just perceptible backlash, then tighten.
8. **Belts.**
   * *Gantry (×2):* clamp one end in the −Y `rail_belt_clamp` (teeth into the grip, pinch screw), thread it
     over the first idler, round the motor pulley, over the second idler, and clamp it at the +Y end pulling it
     taut by hand. Both belts the same tension (pluck them: same note).
   * *Trolley:* clamp one end in the trolley's −X clamp, run it to the boom root, round the motor pulley, back
     along the top to the tip idler, round it, and into the +X clamp. Tension by sliding the idler axle in its
     slot (or the motor in its slots).
9. **Reeving (×2).** Tie each rope through its anchor hole in the drum and wind 3 turns on. Take it over
   trolley sheave A, down under its spreader sheave, up over trolley sheave B and tie it round the dead-end post
   at the boom tip (M3 screw as a cleat). Adjust the two knots until the spreader hangs level.
10. **Switches and wiring.** Screw the 4 KW12s on (M2 self-tapping). Gantry home on the land-side −Y bogie;
    trolley home on the trolley plate; hoist top on the yoke; landed in the spreader. Run the spreader cable
    (4 × 28 AWG) along the boom with festoon clips and a loop from the trolley.
11. **Containers.** Glue a washer into each container's roof recess with CA or epoxy, flush with the roof.

## 5. Calibration and first test

1. Set the driver currents first (A4988 Vref ≈ 0.6 V), motors unplugged. Jumpers: X/A/Y 1/8, Z 1/2.
2. Power up with the E-stop pressed, connect the console, release, `$H` to home. The gantry homes towards −Y,
   the trolley towards the boom root, the hoist upwards.
3. **Steps/mm.** Jog the gantry 200 mm and measure; `gSpm = 4000 × 200 / measured`. Same for the trolley. For
   the hoist, lower 200 mm from `hTop` and measure the spreader height with a ruler.
4. **hTop.** After homing, lower the empty spreader onto the deck: `$ST` should read `h ≈ 40`. If it reads
   `40 + e`, set `hTop` to `385 − e`.
5. **Anti-sway.** With a container on, move the trolley 100 mm and watch the swing; if the spreader still sways,
   lengthen or shorten `ropeL0` in 5 mm steps.
6. **Pick & place.** Put a container in truck lane 250 and run *quay → ship row* from the console.

## 6. Regenerating files

```bash
sudo apt install openscad        # 2021.01 or newer
./make_stl.sh                    # stl/*.stl, print orientation
./make_stl.sh assembly           # build/asm/*.stl, assembly frame (for the renders)
python3 tools/stlcheck.py --reseat stl/*.stl   # size, bed contact, watertight, mass; centres the parts
tools/render/export_params.sh    # build/params.json for the renderer
# renders, video and PDF (needs node, playwright + chromium, three@0.149, ffmpeg):
node tools/render/render_stills.js docs/img
node tools/render/render_video.js ../docs/crane/PORT-CRANE_mechanisms.mp4
node tools/render/make_pdf.js ../docs/crane/PORT-CRANE_mechanical_design.pdf
```

Change a bought part (say a 1:30 worm or a different V-wheel) in `cad/params.scad`, re-run, and every part
that depends on it follows. Then update the matching firmware parameter (`hSpm` etc.).
