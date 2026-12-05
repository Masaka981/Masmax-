# DragonDog CAD: Phase 4, stage 1 (hip joints + body)

**Status:** development model. **Do not print anything except `COUPON_print_first.stl` yet.**
Values tagged PROV in `out/params.md` are placeholders until the measurements M1–M31 arrive
(see `docs/dragondog/01_ANALYSIS_ARCHITECTURE_DIMENSIONS.md`).

Confirmed by the owner: Option A (two 608 per hip), thigh = 75 mm hip-to-knee, body = 280 mm (body only).

![iso](out/views/iso.png)

## Files

| Path | What |
|---|---|
| `params.py` | Every dimension, tagged GIVEN / STD / PROV / DERIVED |
| `parts.py` | Parametric CadQuery parts |
| `build.py` | Builds, validates (stack, interference, sweep, packaging, mass), exports |
| `out/stl/` | Print-oriented STL (development, PROV) |
| `out/step/` | STEP per part + `DragonDog_assembly_stage1.step` (opens in Fusion/SolidWorks/FreeCAD/Onshape) |
| `out/validation.md` | Latest check results |
| `out/views/hip_section_FL.png` | Section through the front-left hip axis |

Rebuild: `pip install cadquery==2.8.0 && python3 build.py`. Change a value in `params.py` and everything follows.

## What is modelled

- **Hip stations** (front and rear): a closed box holding both hip MG996R. Each servo is located by its case and its ears, which sit in slots, and clamped by a top cap. The servo pocket and the cartridge locating counterbore are in the same part, so they share one datum.
- **Bearing cartridge** (×4): two 608 bearings with a 4 mm shoulder between them. The flange is bolted to the station wall with 4 × M3 into heat-set inserts, located by a Ø30 spigot. A Ø3 neutral lock-pin hole runs through the flange.
- **Coupler** (×4): bolted to the servo horn with 4 × M2. It carries a captive M6 nut and passes torque only.
- **Spacer** (×4): sits between the inner races. It is 0.1 mm shorter than the shoulder, which gives a light preload.
- **Thigh** (L/R ×2 each): the hub, with the M6 bolt head keyed in a hex pocket, and a 75 mm beam to the knee pivot. **The knee servo mount is not modelled yet** (it needs M12–M18).
- **Tray**: the electronics bay. The PCB drops in onto edge ledges and is held by 2 clamp bars, so no PCB holes are needed. The 2 buck converters stand on edge in slotted posts along the +Y wall. There is an HC-05 clip cradle, floor vents and cable openings to both stations.
- **Top cover**: vented, with ribs that hold the bucks down. The dorsal ridge is a separate part, so the cover prints without supports.
- **Not yet modelled:** knee drive, shin, feet, head (2 × SG90), tail, neck and tail mounts.

## Hip joint: how it goes together (per corner)

```
servo ─ horn ─ COUPLER(nut) │wall│ CARTRIDGE[608 | shoulder | 608] ─ THIGH(bolt head)
                 M6 bolt + 8 mm sleeve pass through everything; the stack is clamped by the bolt
```
1. Press both 608s into the cartridge, one from each side, until they seat on the shoulder. Bolt the cartridge to the station (4 × M3×10).
2. Fit the horn to the servo with its centre screw and thread-locker. Put the M6 nut into the coupler from the horn side, then screw the coupler to the horn (4 × M2×10).
3. Drop the servo into its pocket from the top, with the ears in their slots. The coupler passes through the wall hole into the cartridge. Fit the cap (M3).
4. Put the spacer and the 8 mm sleeve into the bearings from outside.
5. Pass the M6×30 bolt through the thigh's hex pocket and the sleeve into the nut.
6. **Insert a Ø3 pin through the lock-pin hole in the cartridge flange into the coupler.** This reacts the tightening torque into the body, not into the servo gears. Tighten the bolt by turning the thigh. Remove the pin. The same pin also defines the neutral position (thigh vertical) for calibration.

## Print settings (provisional)

PLA, 0.2 mm layers, 4 perimeters, 30–40 % gyroid infill.

| Part | Orientation (as exported) | Supports |
|---|---|---|
| Hip station | On its side, so the bearing and counterbore axes are vertical and print as true circles | None expected (short bridges over the ear slots) |
| Cartridge | Spigot down | Build-plate only, under the 1.5 mm flange overhang |
| Coupler | Horn face down | None (bridges over the nut pocket) |
| Thigh | Outer face down | None |
| Tray | Floor down | None |
| Top cover | Top face down | None |
| Station cap | Plate down | None |

## Hardware for this stage (all new parts)

| Item | Qty |
|---|---|
| 608ZZ bearing (new; the sample is rusted) | 8 |
| M6×30 hex bolt, ISO 4017 | 4 |
| M6 nut, ISO 4032 | 4 |
| 8 mm OD metal tube, ID ≥ 6.1, cut to 20.8 mm | 4 |
| M3 heat-set inserts (M3×4) | 16 (cartridges) + 8 (caps) + 8 (tray) + 4 (PCB pillars) |
| M3×10 screws | 36 |
| M2×10 screws (coupler to horn) | 16 |
| Round 25T servo horn, hole pattern TBC (M8) | 4 |

## Known open points

- Every servo, horn and electronics dimension is still a catalogue value or a placeholder.
- The hip joint sticks out **30.7 mm per side** beyond the 105 mm body, so the thighs sit at y = ±79.5 mm. This is the cost of Option A.
- The hips are at x = ±119.1 mm, a 238 mm spacing. The firmware `bodyLen` must be set to the measured value after the build.
- The printed parts come to about 700 g as solid volume. Printed at 35 % infill, expect roughly 400–450 g for this stage.
