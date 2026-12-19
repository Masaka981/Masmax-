# MG996R replacement gears: design, CAD and engineering verdict

Parametric, 3D-printable replacement gear train for the Tower Pro type **MG996R** servo used in the crane.
One script makes everything from a single parameter file: STEP and STL models, the meshed assembly,
dimensioned drawings, and a check report.

```
pip install cadquery shapely matplotlib
python3 build.py                     # uses params_mg996r.json, writes out/resin/
python3 build.py my.json --process fdm02
```

| Output | What it is |
|---|---|
| `out/resin/step/G1..G4_*.step` | each gear, for editing in any CAD program (Fusion, FreeCAD, SolidWorks) |
| `out/resin/stl/G1..G4_*.stl` | each gear, in print orientation (flat on the bed) |
| `out/resin/step/assembly.step` | the full train, positioned and meshed, with the original motor pinion G0 for reference |
| `out/resin/drawings.pdf` | assembly sheet plus one dimensioned sheet per gear, with inspection data (span over k teeth) |
| `out/resin/REPORT.md` | mesh, interference, housing-fit, printability and strength checks: **PASS** |
| `MEASURING.md` | how to measure your original gears so the model matches your servo exactly |

---

## 1. Read this first: three engineering findings

**1. The dimensions are estimates until you measure.** From your photos I identified the layout (below),
but each tooth is only about 0.8 to 1.3 mm wide, and the pictures are blurred, so tooth counts and
modules cannot be read precisely. The model is fully self-consistent: every mesh is conjugate, there is
no interference anywhere in the mesh cycle, and nothing collides in 3D. It is **not yet proven to match your
servo**. Follow `MEASURING.md`, put your numbers in the JSON and rebuild. Every downstream value updates.

**2. A normal FDM printer cannot make these gears.** At module 0.25 to 0.4 a tooth is 0.3 to 0.7 mm thick
at the pitch circle and narrower at the tip. A 0.4 mm nozzle lays one line about 0.45 mm wide, so
it cannot form an involute tooth. The report's printability table:

| Process | Gears it can form |
|---|---|
| **MSLA resin printer** (0.035-0.05 mm XY) | all of them: **the recommended workshop process** |
| SLS / MJF nylon PA12 (online service) | all of them (minimum wall about 0.3-0.5 mm, check with the service) |
| FDM, 0.2 mm nozzle | only the output wheel (module 0.4), and only roughly |
| FDM, 0.4 mm nozzle | none |

If you only have an FDM printer, the gears can be ordered in PA12 (SLS/MJF) from an online print service for
very little, or printed on a friend's resin printer.

**3. Printed polymer cannot carry the full MG996R torque in the last stages.** The MG996R stalls at
about 11 kg·cm (1.08 N·m) at 6 V. Near the output the tooth forces reach 70 N or more on teeth smaller
than 1 mm. With identical geometry a gear's capacity scales with the material's allowable stress:

| Material | Allowable bending (MPa) | Capacity relative to the original zinc-alloy gear |
|---|---|---|
| Tough / ABS-like resin | 15 | 25 % |
| PA12 nylon (SLS/MJF) | 20 | 33 % |
| PA6-CF / PA12-CF nylon (FDM) | 22 | 37 % |
| PETG / ABS (FDM) | 11-12 | 20 % |
| POM acetal (plastic servo gears) | 25 | 42 % |
| Zinc alloy (clone "metal" gears) | 60 | 100 % |
| Brass | 90 | 150 % |

So the recommended build for a crane is a **hybrid**:

- **Print** the high-speed, low-torque gears: G1 (and G2 if your load is light).
- **Keep the metal** G3 and output gear G4, or buy a spare MG996R metal gear set. These sell as spares for
  a few dollars, which is cheaper than any printed gear that would carry the same load.
- If your servo's intermediate gears turn out to be **plastic** (grey, light, a knife scratches them), your servo
  was already running plastic there. A PA12 or resin copy then replaces like with like at about 80 % of the
  original strength.

The full calculation (Lewis bending at 50 % of stall continuous and at full stall, per tooth set) and the
torque capacity of each gear in each material are in `out/resin/REPORT.md`.

---

## 2. What was reverse-engineered from the photos

Your photos 4 to 8 show a **4-stage spur train on two steel idler pins**, the standard MG995/MG996R layout:

```
 motor pinion G0 (brass, 10T) ─► G1 wheel   [pin B, bottom level]
                                 G1 pinion ─► G2 wheel   [pin A, middle level]
                                              G2 pinion ─► G3 wheel   [pin B, upper level, above G1]
                                                           G3 pinion ─► G4 output wheel [output shaft, top level]
                                                                        G4: 25T spline on top, pot socket underneath
```

- **Pin B** carries two gears stacked on top of each other (G1 bottom, G3 top). This is visible in photos 6 and 7.
- **Photo 4** shows a damaged compound gear with a piece broken out of the wheel rim. That is the failure this project replaces.
- The output gear (photo 6) has a metal spline shaft. The intermediate gears look grey and matte.

| Gear | Section | Teeth (EST) | Module | Shift x | Tip Ø | Face |
|---|---|---|---|---|---|---|
| G0 motor pinion (keep) | | 10 | 0.25 | +0.45 | 3.23 | 1.9 |
| G1 1st compound | wheel / pinion | 50 / 12 | 0.25 / 0.30 | -0.45 / +0.30 | 12.78 / 4.38 | 1.4 / 2.6 |
| G2 2nd compound | wheel / pinion | 44 / 12 | 0.30 / 0.30 | -0.30 / +0.30 | 13.62 / 4.38 | 1.4 / 3.0 |
| G3 3rd compound | wheel / pinion | 44 / 12 | 0.30 / 0.40 | -0.30 / +0.30 | 13.62 / 5.84 | 1.4 / 3.2 |
| G4 output | wheel | 40 | 0.40 | -0.30 | 16.56 | 2.6 |

Total reduction **224 : 1** (5.0 × 3.67 × 3.67 × 3.33). This is consistent with the MG996R's rated speed of
about 0.14 s/60° at 6 V with a motor of roughly 16,000 rpm. Pressure angle 20°. Centre distances: output to pin B
10.40 mm, pin B to pin A 8.40 mm, pin B to motor 7.50 mm.

## 3. How the geometry is made (why it will mesh)

- **Generated, not drawn, involutes.** `gearlib.py` simulates a rack cutter rolling across the blank
  (the same principle as hobbing) and subtracts every cutter position. This automatically gives the true
  involute flank, the trochoidal root fillet (rounded cutter tip 0.38·m: much stronger root than a sharp corner),
  undercut where it would occur, and exact profile shift.
- **Profile shift** of +0.30 to +0.45 on the 10 to 12 tooth pinions removes undercut (minimum for 12T is +0.30)
  and thickens their roots. The wheels carry the equal negative shift, so the centre distances stay at standard values.
- **Backlash** is built into the tooth: each tooth is thinned by half the total backlash for the chosen process
  (resin 0.04 mm, FDM 0.08-0.12 mm). This stops binding when the print is slightly oversize, and keeps backlash
  small enough for good servo position holding.
- **Checks run on every build** (`REPORT.md`):
  - each mesh rotated through one full tooth pitch in 48 steps: tooth overlap must be exactly 0
  - contact ratio ≥ 1.2 (achieved 1.42 to 1.50, so there is always more than one tooth in contact: quieter and smoother)
  - tip-to-root clearance, face-width engagement and module match per mesh
  - a full 3D boolean intersection between every pair of parts in the meshed assembly, which catches
    non-meshing collisions too (it caught a hub hitting G1's rim, now fixed)
  - wall margin of each gear against the housing cavity
  - validity of every CAD solid

## 4. Material and print settings

**Recommended: MSLA resin**, a tough/ABS-like or nylon-like engineering resin (not standard brittle resin).

| Setting | Value |
|---|---|
| Layer height | 0.03 mm (0.025 if your printer allows it) |
| Orientation | gear axis vertical, as exported (teeth formed at full XY resolution, all teeth identical) |
| Supports | short light supports under the hub only; no supports touching any tooth |
| Bottom-layer compensation | on (elephant's foot would ruin the bottom wheel's teeth) |
| Post-process | wash, dry fully, post-cure per resin datasheet, then **slowly** run a 2.0 mm drill or reamer through the bore by hand |
| Inspection | measure span W over k teeth (drawing sheet). Accept within -0.06 / -0.00 mm of nominal. |

**Ordering online (SLS/MJF PA12):** upload the STLs with `--process fdm02` tolerances (more clearance), in natural
or dyed black. It is the most wear-resistant printed option and is self-lubricating.

**FDM (only if nothing else is possible):** use a 0.2 mm hardened nozzle, PA6-CF or PA12-CF dried at 70 °C for 6 h,
0.05 mm layers, 100 % infill, 0.2 mm line width, enclosure, gear flat on the bed. Expect noisy, short-lived gears.
They are only suitable for light test loads.

**Lubricant:** a plastic-compatible grease (PTFE or silicone-based, e.g. the white RC servo grease). Avoid
petroleum grease on resin parts.

## 5. Assembly instructions

> Work on a clean white surface. The pins and small gears are easy to lose.

1. **Centre the potentiometer first.** Connect the servo to the controller and send a 1500 µs pulse (servo
   "90°"). With the output gear removed the motor would spin, so do this with the gears still installed, then
   mark the output shaft position against the case with a marker line.
2. Remove the 4 bottom screws and lift off the top cover, holding the gears down. Take a photo.
3. Remove the gears in reverse order: G4 output, G3 (top of pin B), G2 (pin A), G1 (bottom of pin B). Keep the motor pinion G0 on the motor.
4. Clean old grease and metal or plastic debris out of the case with a brush and isopropyl alcohol.
   Any debris left in the case will chew up the new gears.
5. Check the pins are straight and tight. Roll each pin on glass; a bent pin will wobble.
6. Test-fit every new gear on its pin **dry**. It must spin freely with no side play you can feel. If it is tight, ream the bore.
   If it is loose by more than about 0.05 mm, reprint with less `bore_clearance`.
7. Grease the teeth lightly (a thin film; excess grease drags and attracts debris).
8. Install in order:
   1. **G1** on pin B, large wheel **down**, meshing with the motor pinion.
   2. **G2** on pin A, wheel down, meshing with G1's pinion.
   3. **G3** on pin B **on top of G1**, wheel down, meshing with G2's pinion.
   4. **G4 output** last: align its pot socket with the potentiometer shaft flat so that your marker line from
      step 1 lines up again, then press it down onto the pot shaft and into the case bearing.
9. Turn G4 gently by hand through about 30° each way. You should feel smooth meshing with no tight spots.
   Do not force it: back-driving a 224:1 train puts stall-level forces on the teeth.
10. Refit the cover. Check that it seats fully **before** you tighten the screws; a lifted cover means a gear is
    riding on another gear's teeth. Tighten the 4 screws evenly and gently.
11. **Run-in test:** 5 V supply, no load, sweep 0° to 180° slowly for 10 minutes. Listen for clicking (a binding mesh)
    and watch the current: idle sweeps should draw under about 200 mA. Then run the crane at 25 %, 50 % and 100 % of
    its working load, opening the case after the first hour to inspect the teeth for wear and white stress marks.

## 6. Crane loading: protect the gears

Most MG996R gears strip from **shock and holding load**, not from lifting:

- **Required torque** at the servo = load (kg) × drum or arm radius (cm), in kg·cm. Keep this **at or below 5 kg·cm**
  (half of stall) with metal gears, and well below that with any printed stage (see the capacity table in `REPORT.md`).
- A servo holding a hanging load sits near stall: the gears carry full torque and the motor heats up.
  Add a **counterweight**, a **ratchet or brake**, or drive the hoist through a **worm gear**, which is self-locking.
  This removes the static load from the servo gears entirely.
- Ramp the PWM (no step commands) to avoid the shock loads that snap teeth like the one in photo 4.
- If the crane really needs more than about 5 kg·cm continuously, move to a 20 to 35 kg·cm servo (DS3218, DS3235
  class) rather than reinforcing the MG996R.

## 7. Changing the design

Everything is in `params_mg996r.json`:

- `gears[*].wheel / pinion`: teeth `z`, module `m`, shift `x`, `face` width, height `z0`
- `axes_EST`: shaft layout (computed from the meshes; you set the direction angles)
- `process_tolerances`: backlash and bore clearance per process
- `loads`: stall torque, design fraction, and `crane_required_torque_Nm` (add it to get a printed-or-metal
  plan for your actual load)
- `housing_inner_EST`: cavity used for the fit check

Run `python3 build.py`. A failed check makes the script exit with an error, and `REPORT.md` says exactly what failed.
