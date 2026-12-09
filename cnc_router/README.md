# DIY 4 x 8 ft CNC router, Rev B: RHS 100x50 roller guides, sheet-metal gantry, 86HS78 motors

A gantry CNC router for full 1220 x 2440 sheets of MDF and plywood up to 18 mm, designed to be built in Dar es Salaam from local steel, a laser/press-brake shop, a lathe for one shaft, and imported drive parts.
Everything is generated from one parametric CAD model (`cad/params.py`), so the calculations, CAD, drawings, DXF, BOM and cut list agree with each other.

## Key numbers (Rev B)

| Item | Value |
|---|---|
| Bed / travel X x Y x Z | 1450 x 2700 / 1450 x 2700 x 150 mm |
| Overall footprint | **2016 x 3347 mm** |
| Bed top height | 856 mm |
| Frame | S235 SHS 40 x 40 x 2, 19 legs, 9 cross members, 5 stringers (as Rev A) |
| Linear guides | **RHS 100 x 50 x 3 ("4 x 2 in") tube as the track** on all axes; 48 roller units, each = 4 mm sheet clevis SM-18 + **2 x 6200-2RS** + M10 axle |
| Y axis | 2 rail tubes FR-14 bolted and shimmed on the side tubes; 10 roller units per side box; dual helical rack m2, **4:1 HTD 5M belt** (15T/60T, 425-5M-15), one 86HS78 per side. Thrust 611 N per side at 5 m/min vs 277 N worst demand (SF 2.2) |
| Gantry | **sheet-metal side boxes** (6 mm laser-cut plate: A-shaped side plate, top/inner plates, web, end plates) carrying the beam, X motor and Y drive; beam = 2 x RHS 100x50x3 |
| X axis | 16 roller units in a 6 mm plate box around the beam; SFU1610 BK12/BF12; 86HS78 on a U-bracket **welded to the side plate** (does not hang on the screw). Max 4.9 m/min |
| Z axis | fixed RHS column bolted to the carriage through a 50 x 20 spine; 6 mm box on 12 roller units; SFU1605, NEMA 23 |
| Motors X, Y1, Y2 | customer's **86HS78-4204A14-B35-09**: 86 mm square, 78 mm body, 69.6 bolt square, 73 pilot, Ø14 shaft with 5 mm key, 35 mm long, 4.2 A |
| Tool-tip deflection at 240 N peak | X 0.17, Y 0.17, Z 0.30 mm (calc §5) |
| Roller units | max contact pressure on the tube 318 MPa (first-yield limit 392); bearing static SF ≥ 7 |
| Moving masses | gantry 141 kg, X carriage + Z 46 kg, Z box 15.6 kg; machine ≈ 530 kg |
| Electrical | 4 drivers at 4.2 A, PSU 48 V 800 W, LinuxCNC + Mesa 7i96S |

## Rev B changes (from your reference photos and notes)

| # | Change | Why |
|---|---|---|
| 1 | Profile rails and blocks replaced by **RHS 100x50x3 tube + 6200-2RS roller units** on X, Y and Z | your request. Loads, life, contact stress and stiffness checked (calc §2-3, §5) |
| 2 | Gantry sides, X carriage and Z carriage made from **laser-cut 6 mm sheet metal** like your reference machine (A-shaped side plates, boxes around the tubes) | your request |
| 3 | X motor on a **U-bracket SM-07 welded to the side plate**; the screw end is held by BK12 inside | your note "fixed on structure, avoid it to hang" |
| 4 | Motors modelled to the label: **86HS78** (86 mm frame, 78 mm body, Ø14 keyed shaft, 35 mm long) | your note "correct dimensions" |
| 5 | Y reduction 3:1 → **4:1** (15T/60T, belt 425-5M-15) | the motor has about 4.5 Nm, not 8.5 Nm; at 3:1 the SF would drop below 2 |
| 6 | Y rail tube **bolted with shims, not welded**; running faces ground bare, not painted | tube straightness (EN 10219 allows 5 mm over 3.3 m), weld distortion |
| 7 | Z column fixed, Z box moves (box of 6 mm plate on 12 rollers) | keeps the roller units on the fixed tube; dust stays off the running faces |
| 8 | Dust shoe Ø120 with a flat back | clearance to the Z screw and BF12 |

## Things to check (FLAGS, not verifiable from here)

1. **Motor holding torque** is not on the label. 4.5 Nm is assumed. Measure it: 300 mm arm on the shaft, ≥ 15 N at 4.2 A on one phase.
2. **Step angle:** "-09" probably means 0.9°. Count the steps per revolution. If it is 0.9°, double the X/Y steps/mm (assembly.md §9).
3. **Torque curve** of the 86HS78 is assumed (calc §7.1).
4. **Tube straightness and wear:** choose the straightest tubes, shim, and string-line (assembly.md §2). Inspect the running faces at 50 h. If they wear, add bright flat-bar strips.
5. **Roller preload** (~120 N) is set by feel. Bearing load share (60 %) is assumed.
6. **Belt rating** (HTD 5M 15 mm on 15T): check the supplier table. Belt load on the motor shaft is ≈ 190 N vs ≈ 220 N typical.
7. **X feed is limited to 4.9 m/min** by the screw critical speed. Use ≤ 0.12 mm/tooth, or replace BF12 with a second BK12 (7.2 m/min).
8. **Z back-drive:** the 15.6 kg Z box can creep down with the drivers off. Keep the drivers enabled, or use a NEMA 23 with a brake.
9. **Weld distortion** of the 6 mm boxes: use a jig and stitch welding. Slotted holes and shims take up what is left.
10. **Assembly order:** bolt the Z spine to SM-05 before closing the carriage box around the beam.
11. Vacuum hold-down (≈ 6 kPa) and costs (blank in BOM.csv) are as in Rev A. CAD is CadQuery; STEP opens in FreeCAD.

## Files

| Path | What |
|---|---|
| `calculations.md` | Rev B checks: CAD masses and CG, roller-unit stiffness, roller loads per axis, 6200 life and static SF, contact stress on the tube, axle, members, tool-tip deflection budget, tube straightness, drives (86HS78, 4:1 Y, X critical speed, Z), sheet metal, PSU, flags. Rev A in `calc/archive/` |
| `BOM.csv` | 103 lines: item, part number, description, material, size, qty, unit cost (blank), supplier type, make/buy/print, sub-assembly |
| `cut_list.csv` | every tube / flat bar / angle cut + 6 m stock bar count |
| `assembly.md` | build sequence, torque table, squareness and alignment checks, commissioning (steps/mm) |
| `drawings/CNC_drawing_set.pdf` | complete set, 45 sheets incl. CNC-08 roller unit (also one PDF per sheet in `drawings/pdf/`, previews in `drawings/png/`) |
| `drawings/verification.md` | drawn dimensions vs model/params, balloons vs BOM, quantities, sheet index |
| `cad/params.py` | single parameter file; `cad/parts/*.py` one file per part; `cad/assembly.py` top-level assembly (+ `--check` interference) |
| `cad/step/` | STEP: full assembly, 5 sub-assemblies, and every part in `cad/step/parts/` |
| `sheet_metal/` | DXF flat pattern per SM part (layers CUT / BEND / ANNOT, K = 0.38, R = t) + hole tables (CSV) |
| `printed_parts/` | STL per printed part + `print_settings.md` (all printed parts are non-structural) |

| `renders/CNC_3D_renders.pdf` | 18-page book of coloured shaded 3D views: assembled machine, exploded machine, each sub-assembly assembled + exploded, Y drive, Z/spindle, roller unit |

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
| 17 | CNC-SM-07 | SM-07 X motor U-bracket | A3 |
| 18 | CNC-SM-08 | SM-08 Side-box inner plate | A3 |
| 19 | CNC-SM-09 | SM-09 Z box front plate | A3 |
| 20 | CNC-SM-10 | SM-10 Z motor shelf | A3 |
| 21 | CNC-SM-11 | SM-11 Z ball-nut bracket | A3 |
| 22 | CNC-SM-12 | SM-12 Side-box end plate | A3 |
| 23 | CNC-SM-13 | SM-13 Leg foot plate | A3 |
| 24 | CNC-SM-14 | SM-14 Side-box web | A3 |
| 25 | CNC-SM-15 | SM-15 X limit target | A3 |
| 26 | CNC-SM-16 | SM-16 Y drive lower plate | A3 |
| 27 | CNC-SM-17 | SM-17 Anti-lift strip | A3 |
| 28 | CNC-SM-18 | SM-18 Roller clevis | A3 |
| 29 | CNC-SM-19 | SM-19 X carriage rear plate | A3 |
| 30 | CNC-SM-20 | SM-20 X carriage top/bottom plate | A3 |
| 31 | CNC-SM-21 | SM-21 Z box side plate | A3 |
| 32 | CNC-PP-01 | PP-01 Dust shoe | A3 |
| 33 | CNC-PP-02 | PP-02 NEMA 34 (86HS78) rear cover | A3 |
| 34 | CNC-PP-03 | PP-03 NEMA 23 rear cover | A3 |
| 35 | CNC-PP-04 | PP-04 Y limit-switch post | A3 |
| 36 | CNC-PP-05 | PP-05 Tube cable clip | A3 |
| 37 | CNC-PP-06 | PP-06 Drag-chain end adapter | A3 |
| 38 | CNC-PP-07 | PP-07 Pinion guard | A3 |
| 39 | CNC-PP-08 | PP-08 Travel-end bumper | A3 |
| 40 | CNC-PP-09 | PP-09 Electronics standoff | A3 |
| 41 | CNC-D-FB-02 | Machined stock details: FB-02, FB-03, FB-04, FB-05, FB-06 | A3 |
| 42 | CNC-D-FR-14 | Machined stock details: FR-14, FR-10, FR-13, MC-01 | A3 |
| 43 | CNC-D-AL-01 | Machined stock details: AL-01, AL-02, AL-04, AL-05 | A3 |
| 44 | CNC-99 | Parts list (bill of materials) | A2 |
| 45 | CNC-99-2 | Parts list (bill of materials) - continued | A2 |
