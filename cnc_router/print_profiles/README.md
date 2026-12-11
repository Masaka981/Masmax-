# Print profiles for the Anycubic Kobra 3 Max (gears and racks) - every part ≤ 3.5 h

All gear and rack parts were sliced with these profiles (PrusaSlicer 2.7, PETG, 0.4 mm nozzle).
**Every part prints in under 3.5 h; the longest is the gearbox housing at 3 h 00 min.** Full table: `PRINT_TIMES.md`.

| Profile | Used for | Layer | Walls | Infill | Top / bottom |
|---|---|---|---|---|---|
| `gear_strong.ini` | sun, planets, carrier + shaft, carrier ring, test pinion, spacer | 0.16 mm | 4 | 100 % rectilinear | 6 / 5 |
| `housing_fast.ini` | housing + ring gear, cover | 0.28 mm | 3 | 20 % gyroid | 4 / 4 |
| `rack_fast.ini` | all racks and joint gauges | 0.28 mm | 3 | 20 % gyroid | 4 / 4 |

Base (`kobra3max_petg_base.ini`):
- **Machine:** 420 x 420 x 500 bed.
- **PETG:** 240 / 80 °C, max flow 18 mm³/s.
- **Speeds:** outer wall 120 mm/s, inner walls 200, infill 250, travel 400.
- **Acceleration:** 3000 (outer wall), 5000 (inner walls), 8000 (infill).

These are moderate PETG speeds, chosen for strong layers; the printer itself can go faster.

## Using them in Anycubic Slicer Next (or Orca / PrusaSlicer)
- Print every STL **as it is oriented in the file**: all parts are already laid out to need no supports.
  - The racks lie on their side with the teeth horizontal.
  - The housing prints floor down; the cover prints flange down.
- Copy the layer, wall and infill values from the table into your PETG profile for the Kobra 3 Max.
  - If your speeds are higher than the base above, your times will be shorter.
  - If you use PA-CF, slow down about 20 % and re-check the time in the slicer.
- Planets: print **2 + 1** (one plate of all 3 is about 3 h 21 min: inside the limit, but with no margin).
- The racks are 297.5 mm long and fit straight on the 420 mm bed.
- Slicer estimates are usually within ±10-15 %. The longest part (3.0 h) leaves about 30 min of margin. If your printer runs over:
  - **Racks:** make shorter pieces with `python3 ../modular_rack/modular_rack.py --length <L> --max 250` (about 2 h 30 min per piece).
  - **Housing:** use 0.3 mm layers.

## Re-check the times
```
sudo apt install prusa-slicer
./make_print_times.sh            # re-slices every gear/rack STL, rewrites PRINT_TIMES.md
./slice_times.sh gear_strong.ini my_part.stl
```
