# Measuring your servo's gears

The gear set in `out/` was built from **estimates** taken from your photographs. Teeth this small
(about 0.8 to 1.3 mm per tooth) cannot be counted or sized reliably from a phone photo, so you need to
measure the original gears before printing. It takes about 30 minutes.

**Tools:** digital calipers (0.01 mm), a fine marker, a phone camera with macro mode or a cheap USB
microscope, and a sheet of mm graph paper.

Record every number in a copy of `params_mg996r.json`, then run `python3 build.py your_copy.json`.

## 1. Disassemble and lay out in order

1. Remove the 4 long screws on the bottom of the case.
2. Lift the **top** cover slowly. Gears often stay stuck in the cover by grease: hold them in place.
3. Photograph the open gearbox from straight above (like your photo 8) before you touch anything.
4. Take the gears out one by one and lay them on the graph paper **in the order you removed them, the same side up**.
   Note which pin each one came from (pin A near the motor end, pin B in the middle, output).

## 2. Count teeth (every wheel and every pinion)

- Put a marker dot on one tooth. Count all the way round, twice. Both counts must agree.
- For large wheels, photograph them flat in macro mode, zoom in on screen and count in groups of 10.

## 3. Tip diameter and module

For every wheel and pinion, measure the **outside (tip) diameter** `da` at 3 places, then take the average.

```
module estimate     m  = da / (z + 2)
```
Round `m` to the nearest standard small module: **0.2, 0.25, 0.3, 0.35, 0.4, 0.5**.
Two gears that mesh **always** have the same module. Then:
```
profile shift       x  = (da - m*(z + 2)) / (2*m)        (usually between -0.5 and +0.5)
```
Pinions with 10 to 14 teeth normally have a positive shift (+0.3 to +0.5); the wheels they drive often have the
same amount negative.

**Cross-check with the span measurement.** Close the caliper jaws over `k` teeth (the number shown in the
`span W (k)` column of `REPORT.md`). Your reading should match the calculated `W` within about 0.03 mm.
If not, the module or the shift is wrong.

## 4. Centre distances

With the gears removed, measure between the steel pins:
```
centre distance = (outside reading across both pins) - pin diameter
```
Do this for output to pin B, pin B to pin A, and pin B to the motor shaft. For meshing gears it must equal
```
a = m * (z1 + z2) / 2          (when x1 + x2 = 0)
```
within 0.05 mm. If it does not, recheck the tooth counts and the module. If you have the real centre distances,
set each `angle_deg` in `axes_EST` so the layout matches the photo.

## 5. Heights (the stack-up)

With the gears back in the case (cover off), use the depth rod of the calipers to measure from the case's top
face down to the top face of every wheel and pinion. Then measure each face width (thickness) directly.
Fill in `z0` (bottom of that toothed section, measured from the case top face, negative = below it) and `face`.

## 6. Pins and bores

- Pin diameter: usually 2.0 mm, sometimes 1.5 or 2.5. Measure the steel pin, not the plastic hole.
- Motor pinion bore = motor shaft diameter (only needed if you want to make a pinion).

## 7. Output gear

- Spline: count the teeth (MG996R: 25T) and measure the outside diameter over the spline.
- The screw thread in the top (normally M3).
- **Underside**: the shape of the socket that grips the potentiometer shaft (a slot or a D). Measure its width,
  length and depth, and the diameter of the journal that runs in the case bearing.

## 8. Housing cavity

Inside length and width of the gear cavity, and the depth from the case top face to the inside of the cover.
These go in `housing_inner_EST`, and the build then checks every gear against the walls.

## 9. Rebuild

Set every `_EST` flag you have verified to `false`, run the build, and only print when `REPORT.md` says
**PASS**. If a mesh fails, the measured numbers disagree with each other: recheck that pair.

Not sure about a value? Send me the photos on graph paper and your caliper readings, and I'll fill in the file.
