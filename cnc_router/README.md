# DIY 4 x 8 ft CNC router, Rev C: RHS 100x50 roller guides, bolted Alucobond (ACP) gantry, 86HS78 motors

> **Rev C = stage-1 build in 4 mm Alucobond (ACP), no welding on the gantry, X carriage or Z box.** This was your choice, made knowing the trade-off.
> The calculations confirm it: **not recommended for accurate work.** Tool deflection at the 240 N full-slot force is X 1.48 / Y 0.51 / Z 0.82 mm. Rev B (welded 6 mm steel) was 0.17 / 0.17 / 0.30 mm.
> Run the machine with light cuts (lateral force ≤ 40 N, calc §8.4), expect **±0.5-1 mm** on parts, and re-check the roller preload after 2 / 10 / 50 h.
> **Cheapest big upgrade (if steel plate becomes available):** cut only the 4 X-carriage plates (SM-05, SM-19, 2x SM-20) from 6 mm steel, using the same DXF and bolts. Deflection drops to X 0.51 / Y 0.28 / Z 0.44 mm (calc §5). Rev B (all steel) stays in the git history as stage 2.

A gantry CNC router for full 1220 x 2440 sheets of MDF and plywood up to 18 mm, designed to be built in Dar es Salaam from local steel, Alucobond-type panel cut on a sign-shop router, a lathe for one shaft and the sleeves, and imported drive parts.
Everything is generated from one parametric CAD model (`cad/params.py`), so the calculations, CAD, drawings, DXF, BOM and cut list agree with each other.

## Key numbers (Rev C)

| Item | Value |
|---|---|
| Bed / travel X x Y x Z | 1450 x 2700 / 1450 x 2700 x 150 mm |
| Overall footprint | **2013 x 3366 mm** |
| Bed top height | 856 mm |
| Frame | S235 SHS 40 x 40 x 2, 19 legs, 9 cross members, 5 stringers (as Rev A) |
| Linear guides | **RHS 100 x 50 x 3 ("4 x 2 in") tube as the track** on all axes; 48 roller units, each = clevis SM-18 (welded from flat bar 30x4) + **2 x 6200-2RS** + M10 axle |
| Y axis | 2 rail tubes FR-14 bolted and shimmed on the side tubes; 10 roller units per side box; dual helical rack m2; one 86HS78 per side on a **4:1 planetary gearbox** (PLE80 class, BP-25), split pinion directly on the gearbox shaft (no belt). Thrust 618 N per side at 5 m/min vs 273 N worst demand (SF 2.26); gearbox 17 Nm at motor stall vs 40 Nm rated; backlash ≈ 0.05 mm |
| Gantry (Rev C) | **bolted ACP side boxes**: doubled ACP (2 x 4 mm, bonded) A-shaped side plate SM-01 and top plate SM-04; ACP 4 mm web and end plates; steel inner plate SM-08 and anti-lift angle SM-17; steel corner/edge angles AN-01/AN-04. Beam = 2 x RHS 100x50x3, **bolted** through clips AN-05 and steel backing plates SM-23 |
| X axis | 16 roller units in a doubled-ACP box (steel angles AN-02) around the beam; SFU1610 BK12/BF12; 86HS78 on a 3 x ACP plate SM-07 on 4 standoffs into the steel backing bars SM-23 (does not hang on the screw). Max 4.9 m/min |
| Z axis | fixed RHS column bolted to the carriage through a 65 x 20 spine; doubled-ACP box (SM-09, 2x SM-21, 2x SM-24, angles AN-03) on 12 roller units; SFU1605, NEMA 23 |
| ACP details | FR core, 0.5 mm skins; **steel sleeve HW-14 in every hole**; steel backing pad FB-07 (40x6x90) behind each of the 36 roller units on ACP; reduced bolt torques (assembly.md §0) |
| Motors X, Y1, Y2 | customer's **86HS78-4204A14-B35-09**: 86 mm square, 78 mm body, 69.6 bolt square, 73 pilot, Ø14 shaft with 5 mm key, 35 mm long, 4.2 A |
| Tool-tip deflection at 240 N peak | **X 1.48, Y 0.51, Z 0.82 mm** (Rev B steel: 0.17 / 0.17 / 0.30; calc §5) → light cuts, ≤ 40 N lateral (calc §8.4) |
| Roller units | max contact pressure on the tube 318 MPa (first-yield limit 392); bearing static SF ≥ 7 |
| Moving masses | gantry 126 kg, X carriage + Z 39 kg, Z box 12.7 kg; machine ≈ 516 kg |
| Electrical | 4 drivers at 4.2 A, PSU 48 V 800 W, LinuxCNC + Mesa 7i96S |

## Rev C2 change: Y gear reduction instead of the belt

| Removed | Added | Why |
|---|---|---|
| HTD 5M belt 425-5M-15, pulleys 15T/60T, pinion shaft MC-01, 2 flange bearings BP-23, lower plate SM-16, 4 spacers HW-10 | **4:1 planetary gearbox BP-25** (PLE80 class) per Y motor, bolted up under the shelf SM-02 (4x M6, spigot Ø52); split pinion BP-08 (bore 20 + key 6) directly on the Ø20 gearbox shaft | your request. No belt load on the motor bearing (it was at ≈ 190 N of ≈ 220 N), no belt tensioning, 7 fewer part types, sealed gears. Same 4:1 ratio, so the steps/mm and thrust are unchanged |

The Y drag-chain tray AL-04 moved down to z 420 to clear the motor cover. ⚠ Gearbox backlash (≤ 8 arcmin ≈ 0.05 mm at the pinion) is not removed by the split pinion; gearbox dimensions are typical and must be checked with the seller (FLAG 6).

## Rev C3 changes (only Alucobond 4 mm sheet is available locally: no steel sheet at all)

| # | Change | Why |
|---|---|---|
| C3-1 | Steel plates that ACP can replace are now **3 x ACP 4 mm bonded (12 mm)**: X motor plate SM-07 (on 4 standoffs HW-19, no welding) and X nut plate SM-06 (nut on a flat-bar adapter FB-08, joined by 2 angles AN-06) | cut on the same ACP board; calc §8.1 PASS |
| C3-2 | Every other ex-sheet steel part is cut from **bar stock** with a saw and a drill: SM-02 angle 100x100x8, SM-03 flat 40x6, SM-08 flat 80x6, SM-10 flat 100x8, SM-11 angle 60x60x6, SM-13 flat 80x6, SM-15 flat 40x3 (vice-bent), SM-17 angle 80x80x6, SM-23 2 bars 50x6 per side | these carry bearing, gearbox and roller loads that ACP cannot take; angle / flat bar is sold by steel shops like the RHS you already buy |
| C3-3 | Roller clevis SM-18 (48) is **welded from flat bar 30x4** (base + 2 legs, in a jig) | the axle and its preload slots need steel |
| C3-4 | `cnc_cut_files/`: all the ACP parts fit on **one 4x8 board** (79 % used). The PDF also has the bar-stock saw list | your request |

## Rev C changes (stage 1: Alucobond 4 mm instead of welded sheet metal)

| # | Change | Why |
|---|---|---|
| C1 | Box panels in **ACP**: doubled 2 x 4 mm bonded where roller units mount (SM-01, 04, 05, 09, 19, 20, 21, 24), single 4 mm for SM-12 and SM-14 | your fabrication: ACP cannot be welded. Doubling makes the wall about 3.5x stiffer than one sheet (calc §5.0) |
| C2 | **Every welded joint is now bolted**: steel corner angles AN-01/02/03, edge angles AN-04, beam clips AN-05 + backing plates SM-23; SM-20 flat (no bends); SM-21 rear flange is now a separate plate SM-24 | no welding on ACP |
| C3 | Steel **backing pad FB-07** behind every roller unit on ACP, and a **steel sleeve HW-14** in every hole | spreads the bearing load into the skins; stops the core creeping under the bolt clamp |
| C4 | SM-08 inner plate and SM-17 anti-lift angle stay **6 mm steel** (Rev C3: flat bar 80x6 and angle 80x80x6) | no room for a pad at the bed edge; SM-17 shares the M10 leg bolts (steel-ACP-steel sandwich) |
| C5 | Z spine 50 → **65 x 20**; web SM-14 moved to x -162; Y-drive leg top 790 → 782 | clearance for the pads |
| C6 | X motor bracket SM-07 welded to the **steel** backing plate SM-23, not to the side plate | steel-to-steel weld only |
| C7 | Calculations add the ACP wall flex in series with each roller unit, plus skin, bolt-bearing, core-crush and thermal checks | honest stiffness figures; see the summary table in calc §11 |

## Rev B changes (from your reference photos and notes)

| # | Change | Why |
|---|---|---|
| 1 | Profile rails and blocks replaced by **RHS 100x50x3 tube + 6200-2RS roller units** on X, Y and Z | your request. Loads, life, contact stress and stiffness checked (calc §2-3, §5) |
| 2 | Gantry sides, X carriage and Z carriage made from **laser-cut 6 mm sheet metal** like your reference machine (A-shaped side plates, boxes around the tubes) | your request |
| 3 | X motor on a **U-bracket SM-07 welded to the side plate**; the screw end is held by BK12 inside | your note "fixed on structure, avoid it to hang" |
| 4 | Motors modelled to the label: **86HS78** (86 mm frame, 78 mm body, Ø14 keyed shaft, 35 mm long) | your note "correct dimensions" |
| 5 | Y reduction 3:1 → **4:1**. Rev C2: the belt is replaced by a **4:1 planetary gearbox** on each motor, pinion on the gearbox shaft | the motor has about 4.5 Nm, not 8.5 Nm; at 3:1 the SF would drop below 2. Gearbox: no belt load on the motor bearing, no pinion shaft/bearings/lower plate, fewer parts to align |
| 6 | Y rail tube **bolted with shims, not welded**; running faces ground bare, not painted | tube straightness (EN 10219 allows 5 mm over 3.3 m), weld distortion |
| 7 | Z column fixed, Z box moves (box of 6 mm plate on 12 rollers) | keeps the roller units on the fixed tube; dust stays off the running faces |
| 8 | Dust shoe Ø120 with a flat back | clearance to the Z screw and BF12 |

## Things to check (FLAGS, not verifiable from here)

1. **Motor holding torque** is not on the label. 4.5 Nm is assumed. Measure it: 300 mm arm on the shaft, ≥ 15 N at 4.2 A on one phase.
2. **Step angle:** "-09" probably means 0.9°. Count the steps per revolution. If it is 0.9°, double the X/Y steps/mm (assembly.md §9).
3. **Torque curve** of the 86HS78 is assumed (calc §7.1).
4. **Tube straightness and wear:** choose the straightest tubes, shim, and string-line (assembly.md §2). Inspect the running faces at 50 h. If they wear, add bright flat-bar strips.
5. **Roller preload** (~120 N) is set by feel. Bearing load share (60 %) is assumed.
6. **Y gearbox (BP-25)** dimensions are typical for a PLE80-class 4:1 (Ø80 face, 4x M6 on PCD 70, spigot Ø52, output Ø20x40 key 6, input for the 86 mm motor Ø14). Confirm with the seller before drilling SM-02. Its backlash (≤ 8 arcmin ≈ 0.05 mm at the pinion) is not removed by the split pinion: use controller backlash compensation or buy ≤ 5 arcmin.
7. **X feed is limited to 4.9 m/min** by the screw critical speed. Use ≤ 0.12 mm/tooth, or replace BF12 with a second BK12 (7.2 m/min).
8. **Z back-drive:** the 15.6 kg Z box can creep down with the drivers off. Keep the drivers enabled, or use a NEMA 23 with a brake.
9. **Rev C ACP structure:** not recommended for accuracy (see the top of this file). Several values are assumed and must be checked: ACP grade (FR core, 0.5 mm skins, E 70 GPa), the bond efficiency of the doubled panels (70 %), the plate load-spreading widths, and the bedding-in of the bolted joints (calc §5.0, §8). Measure a test square and circle before relying on the machine.
10. **Assembly order:** bolt the Z spine to SM-05 before closing the carriage box around the beam.
11. Vacuum hold-down (≈ 6 kPa) and costs (blank in BOM.csv) are as in Rev A. CAD is CadQuery; STEP opens in FreeCAD.

## Files

| Path | What |
|---|---|
| `calculations.md` | Rev C checks: CAD masses and CG, roller-unit stiffness, roller loads per axis, 6200 life and static SF, contact stress on the tube, axle, members, **ACP wall stiffness (§5.0)**, tool-tip deflection budget with a steel-carriage option, tube straightness, drives (86HS78, 4:1 planetary Y, X critical speed, Z), steel parts and **ACP panels / bolted joints / fabrication rules / operating limits (§8)**, PSU, flags. Rev A in `calc/archive/` |
| `BOM.csv` | 112 lines: item, part number, description, material, size, qty, unit cost (blank), supplier type, make/buy/print, sub-assembly |
| `renders/MASMAX_assembly_video.mp4` | **assembly video** (81 s, with sound): the machine built step by step in the order of the assembly guide, captions per step (`cad/assembly_video.py`) |
| `MASMAX_Assembly_Guide.pdf` | **illustrated assembly guide** (24 pages): a picture per step (new parts in colour, fitted parts see-through), parts list per step, instructions, torque table, CHECK boxes with the targets (`cad/assembly_guide_images.py` + `make_assembly_guide.py`) |
| `MASMAX_BOM.xlsx` / `MASMAX_BOM.pdf` | **bill of materials for buying**: summary, full BOM with price column and totals, shopping list by supplier, bar stock (6 m lengths), saw cut list (`python3 make_bom_docs.py`) |
| `cut_list.csv` | every tube / flat bar / angle cut + 6 m stock bar count |
| `assembly.md` | build sequence, torque table, squareness and alignment checks, commissioning (steps/mm) |
| `drawings/CNC_drawing_set.pdf` | complete set, 47 sheets incl. CNC-08 roller unit (also one PDF per sheet in `drawings/pdf/`, previews in `drawings/png/`) |
| `drawings/verification.md` | drawn dimensions vs model/params, balloons vs BOM, quantities, sheet index |
| `cad/params.py` | single parameter file; `cad/parts/*.py` one file per part; `cad/assembly.py` top-level assembly (+ `--check` interference) |
| `cad/step/` | STEP: full assembly, 5 sub-assemblies, and every part in `cad/step/parts/` |
| `sheet_metal/` | DXF per SM part (layers CUT / BEND / ANNOT) + hole tables (CSV). ACP parts (SM-01, 04, 05, 09, 12, 14, 19, 20, 21, 24) are flat router profiles; doubled parts are cut twice. Steel parts: K = 0.38, R = t |
| `printed_parts/` | STL per printed part + `print_settings.md` (all printed parts are non-structural) |
| `test_gearbox/` | **3D-printed TEST gearbox 4:1** (same interface as BP-25, bolts into SM-02) + **300 mm helical test rack m2** + test pinion: STL/STEP, checks, `TEST_GEARBOX.md`, `TG_test_gearbox.pdf` |
| `modular_rack/` | **Modular printed helical rack m2**: pieces ≤ 300 mm with a dovetail joint and continuous pitch, planner for any length (`python3 modular_rack.py --length 2500`) |
| `print_profiles/` | Kobra 3 Max slicer profiles for the printed gears and racks: **every part ≤ 3.5 h** (`PRINT_TIMES.md`) |
| `printed_clevis/` | **PC-18 3D-printed roller clevis** (test option for SM-18): same mounting, axle and bearings; steel sleeves + shim preload; 0 clashes on the whole machine; 1 h 06 per part, plate of 3 = 3 h 18 (`PRINTED_CLEVIS.md`, `PC_printed_clevis.pdf`) |
| `alu_clevis/` | **AC-18 roller clevis from aluminium angle** 1.5"x1.5"x1/8" (option for SM-18, no welding / sheet / printing): 2 sawn + drilled pieces, same mounting, axle and bearings; slot travel -2.0/+1.2; 0 clashes on the whole machine; cut sheet in `AC_alu_clevis.pdf` (`ALU_CLEVIS.md`) |
| `cnc_cut_files/` | **CNC cut files on a 4 x 8 ft board (1220 x 2440)**: all ACP parts nested on one board (Rev C3: no steel sheet), plus `CNC_cut_sheets_4x8.pdf` with the bar-stock saw list |
| `renders/CNC_animation.mp4` | video (59 s, MASMAX branded, with sound: synthesised music + motor, spindle and cutting sounds synced to the motion, `cad/soundtrack.py`): MASMAX intro card → exploded → assembled → Y motion → **Y drive close-up** (motor → 4:1 gearbox → gold pinion rolling on the rack) → X, Z motion → simulated cut → MASMAX outro card; MASMAX nameplates on the gantry side plates, Z box and front cross member, logo in the corner (`cad/animate.py`) |
| `brand/` | **MASMAX brand logo**: `MASMAX_logo.png` (light backgrounds), `MASMAX_logo_white.png` (dark), `MASMAX_badge.png` (nameplate / decal), `MASMAX_title_card.png`; regenerate with `make_logo.py` |
| `renders/CNC_3D_renders.pdf` | 18-page book of coloured shaded 3D views: assembled machine, exploded machine, each sub-assembly assembled + exploded, Y drive, Z/spindle, roller unit (Rev C: ACP panels silver, steel angles orange, backing pads bright) |

Regenerate everything (from `cnc_router/`): `cd cad && python3 gen_stock_parts.py && python3 bom.py && python3 export_all.py && cd .. && python3 calc/revb_calcs.py && python3 drawings/make_drawings.py && cd cad && xvfb-run -a python3 render.py` (CadQuery 2.x, ezdxf, shapely, matplotlib, VTK).

## Drawing sheet index

| Sheet | Drawing No. | Title | Size |
|---|---|---|---|
| 1 | CNC-01 | General assembly | A2 |
| 2 | CNC-02-1 | Exploded view - complete machine | A2 |
| 3 | CNC-02-2 | Exploded views - sub-assemblies | A2 |
| 4 | CNC-03 | Sub-assembly SA-2: Y gantry | A2 |
| 5 | CNC-04 | Sub-assembly SA-3: X carriage | A2 |
| 6 | CNC-05 | Sub-assembly SA-4: Z axis | A2 |
| 7 | CNC-06 | Sub-assembly SA-5: spoilboard and vacuum table | A2 |
| 8 | CNC-07 | Sub-assembly SA-1: frame weldment (spans) | A2 |
| 9 | CNC-08 | Roller unit (linear guide): SM-18 + 2x 6200-2RS + M10 axle | A3 |
| 10 | CNC-E01 | Electrical schematic: power, E-stop, motion, sensors, spindle | A2 |
| 11 | CNC-SM-01 | SM-01 Gantry side plate | A3 |
| 12 | CNC-SM-02 | SM-02 Y drive shelf | A3 |
| 13 | CNC-SM-03 | SM-03 Y drive shelf gusset | A3 |
| 14 | CNC-SM-04 | SM-04 Side-box top plate | A3 |
| 15 | CNC-SM-05 | SM-05 X carriage front plate | A3 |
| 16 | CNC-SM-06 | SM-06 X ball-nut plate | A3 |
| 17 | CNC-SM-07 | SM-07 X motor plate (3 x ACP) | A3 |
| 18 | CNC-SM-08 | SM-08 Side-box inner plate | A3 |
| 19 | CNC-SM-09 | SM-09 Z box front plate | A3 |
| 20 | CNC-SM-10 | SM-10 Z motor shelf | A3 |
| 21 | CNC-SM-11 | SM-11 Z ball-nut bracket | A3 |
| 22 | CNC-SM-12 | SM-12 Side-box end plate | A3 |
| 23 | CNC-SM-13 | SM-13 Leg foot plate | A3 |
| 24 | CNC-SM-14 | SM-14 Side-box web | A3 |
| 25 | CNC-SM-15 | SM-15 X limit target | A3 |
| 26 | CNC-SM-17 | SM-17 Anti-lift angle | A3 |
| 27 | CNC-SM-18 | SM-18 Roller clevis | A3 |
| 28 | CNC-SM-19 | SM-19 X carriage rear plate | A3 |
| 29 | CNC-SM-20 | SM-20 X carriage top/bottom plate | A3 |
| 30 | CNC-SM-21 | SM-21 Z box side plate | A3 |
| 31 | CNC-SM-23 | SM-23 Beam-end backing bar | A3 |
| 32 | CNC-SM-24 | SM-24 Z box rear plate | A3 |
| 33 | CNC-PP-01 | PP-01 Dust shoe | A3 |
| 34 | CNC-PP-02 | PP-02 NEMA 34 (86HS78) rear cover | A3 |
| 35 | CNC-PP-03 | PP-03 NEMA 23 rear cover | A3 |
| 36 | CNC-PP-04 | PP-04 Y limit-switch post | A3 |
| 37 | CNC-PP-05 | PP-05 Tube cable clip | A3 |
| 38 | CNC-PP-06 | PP-06 Drag-chain end adapter | A3 |
| 39 | CNC-PP-07 | PP-07 Pinion guard | A3 |
| 40 | CNC-PP-08 | PP-08 Travel-end bumper | A3 |
| 41 | CNC-PP-09 | PP-09 Electronics standoff | A3 |
| 42 | CNC-D-FB-03 | Machined stock details: FB-03, FB-04, FB-05, FB-06, FB-07 | A3 |
| 43 | CNC-D-AN-01 | Machined stock details: AN-01, AN-02, AN-03, AN-04, AN-05 | A3 |
| 44 | CNC-D-FR-14 | Machined stock details: FR-14, FR-10, FR-13 | A3 |
| 45 | CNC-D-AL-01 | Machined stock details: AL-01, AL-02, AL-04, AL-05 | A3 |
| 46 | CNC-99 | Parts list (bill of materials) | A2 |
| 47 | CNC-99-2 | Parts list (bill of materials) - continued | A2 |
