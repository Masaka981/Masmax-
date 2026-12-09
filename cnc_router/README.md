# DIY 4 x 8 ft CNC router: 1450 x 2700 bed, 40 x 40 x 2 steel frame

A gantry CNC router for full 1220 x 2440 sheets of MDF and plywood up to 18 mm, designed to be built in a small shop in Dar es Salaam from local steel, a laser/plasma shop, a lathe for one shaft, and imported motion parts.
Everything here is generated from one parametric CAD model (`cad/params.py`), so the calculations, CAD, drawings, DXF, BOM and cut list agree with each other.

## Key numbers

| Item | Value |
|---|---|
| Bed / travel X x Y x Z | 1450 x 2700 / 1450 x 2700 x 150 mm |
| Overall footprint | **2077 x 3318 mm** (target 1600 x 2850 not reachable, see "Changes") |
| Bed top height | 856 mm |
| Frame | S235 square tube **40 x 40 x 2** for every frame member (unchanged), 19 legs, 9 cross members, 5 stringers |
| Rails | HGR35 on X and Y (Y rail span 1570 mm, X rail pitch 180 mm), HGR20 on Z |
| X drive | SFU1610, BK12/BF12, NEMA 32 direct. Max feed 5.4 m/min (screw critical speed, 0.8 SF) |
| Y drive | dual helical rack m2 + split pinion 20T, NEMA 32 per side **through a 3:1 HTD 5M belt** (15T/45T, 355-5M-15), pinion on its own shaft in 2 bearings. Usable thrust 403 N per side at 5 m/min vs 286 N worst demand (SF 2.8) |
| Z drive | SFU1605, NEMA 23 direct; holds a spindle up to 43 kg |
| Spindle | 1.5-2.2 kW air-cooled, ER11, 65 mm clamp |
| Tool-tip deflection, 240 N along Y (worst) | **0.14 mm** (frame + gantry + drive + blocks + Z) |
| Moving masses | gantry 126 kg, X carriage + Z 30 kg, Z 7.2 kg |
| Machine mass | ≈ 500 kg (CAD estimate) |
| Electrical | 4 drivers 48 V ≥ 6 A, PSU 48 V 800 W (calc 710 W), LinuxCNC + Mesa 7i96S |
| Cutting | 6 mm 2-flute, 18 000 rpm, 6-9 mm per pass, 3.6-5.4 m/min |

## Changes from the brief (made for technical reasons, under your go-ahead)

| # | Change | Why (numbers in calculations.md) |
|---|---|---|
| 1 | **Y drive: 3:1 HTD 5M belt reduction**, pinion on a turned Ø15 shaft (MC-01) in two flange bearings (BP-23); new plate SM-16, motors moved 100 mm along Y and 70 mm lower | Direct drive failed: usable thrust 155 N vs 286 N needed (SF 2), position error 0.14-0.28 mm under load, helical pinion loads 104 N axial / 211 N radial on the stepper bearing. With 3:1: SF 2.8, error 0.015-0.03 mm, motor sees belt load only |
| 2 | **Footprint target dropped**: 2077 x 3318 mm | With travel = 1450 x 2700 (fixed), the 1600 x 2850 target leaves 75 mm per side; rails + blocks + beam ends + motors need ≥ 300 mm. Allow ≈ 600 mm extra for access on the front and one side |
| 3 | Centre leg under every cross member | Cross member without it: 1.37 mm (> 1 mm) |
| 4 | Twin-tube gantry beam (2 x FR-10 with webs) | Single tube: 1.37 mm member check, torsion under Y load |
| 5 | Closed gusset boxes at the gantry feet (SM-04) | Racking stiffness |
| 6 | Steel instead of the aluminium angle for rail seats and motor brackets | Angle fails both (calc §5); angle kept for spoilboard edging, rack chip covers, chain trays |
| 7 | Y drag-chain tray lowered to 500 mm | Clearance to the lowered Y motor |

Tube size, bed, travel, rails, screws, motors, pinion and rack spec, spindle, electronics: all as specified.

## Failing members and fixes (from calculations.md §2 and §10)

| Member / check | Result | Fix (applied) |
|---|---|---|
| FR-02a cross member, side-to-side span, no centre leg | 1.37 mm | centre legs under all cross members |
| FR-04 leg alone, 250 N at the top | 1.17 mm | diagonal braces FR-08/FR-09; braced frame FE < 0.12 mm |
| FR-10a gantry beam, single tube | 1.37 mm | twin-tube box beam |
| Y direct drive: thrust, stiffness, motor bearing load | see change 1 | 3:1 belt reduction + own pinion shaft |
| Aluminium angle as rail seat / motor bracket | FAIL | steel flat bar FB-01/02/03, 3 mm steel brackets |
| All other members | ≤ 1 mm at 250 N, spans in calculations.md §2 | - |

Watch items (pass, small margin):
- **X ball screw critical speed:** 5.4 m/min max X feed (fixed-supported, 0.8 SF). This is enough for the MDF feed range, but X rapids are slow. For faster X moves, use BK12 at both ends (fixed-fixed: 7.8 m/min) or an SFU2010.
- **Y motor radial load from the belt:** ≈ 200 N vs ≈ 220 N typical. Do not over-tension (assembly.md 4.5).

## Things I could not verify, or that depend on the parts you buy (FLAGS)

1. **NEMA 32 (86 mm):** this is a rare size. The model assumes a 69.6 mm bolt square, 73 mm pilot, 14 mm shaft (32 mm long) and 118 mm length. The torque curve is assumed (calc §7.1). Check against the motor you buy; NEMA 34 (86 mm) motors usually match.
2. **Motor shaft length:** the Y motor shaft must reach into the 15T pulley (19-21 mm engagement with a 32 mm shaft).
3. **Pinion bore:** order the pinion with a 15 H7 bore and a 5 mm keyway (BP-08), or re-bore it locally.
4. **Spindle mass:** 2.2 kW / 80 mm spindles weigh ≈ 5 kg. The Z axis still works, but the back-drive margin is small (calc §7.4). The design is drawn for the 65 mm, 2.2 kg spindle.
5. **HGR35 rail mass:** the rails are heavy (22 kg on the gantry). HGR25 would save ≈ 10 kg; your call.
6. **Vacuum hold-down** depends on the blower; the ≈ 6 kPa used is an estimate.
7. **Photo of the aluminium angle:** the attached photo was never received. The angle is assumed to be 38.1 x 38.1 x 2.5 mm 6063-T5. Check the wall thickness: below 2 mm, the AL uses in §5 need rechecking.
8. **FreeCAD:** it could not be installed in this environment, so the CAD is parametric **CadQuery** (Python, OpenCascade, the same kernel as FreeCAD). Native files are `cad/*.py`. Every part and assembly is also exported as STEP, which opens directly in FreeCAD (File → Import).
9. **Costs:** unit costs are left blank in BOM.csv. Get local quotes from Kariakoo steel and hardware shops, laser cutters and timber yards.

## Files

| Path | What |
|---|---|
| `calculations.md` | all checks: sections, member deflections with spans, frame and gantry FE, racking, Al angle per use, sheet metal, drives (thrust, critical speed, feeds), PSU, hold-down, fail summary |
| `BOM.csv` | 103 lines: item, part number, description, material, size, qty, unit cost (blank), supplier type, make/buy/print, sub-assembly |
| `cut_list.csv` | every tube / flat bar / angle cut + 6 m stock bar count |
| `assembly.md` | build sequence, torque table, squareness and alignment checks, commissioning (steps/mm) |
| `drawings/CNC_drawing_set.pdf` | complete set (also one PDF per sheet in `drawings/pdf/`, previews in `drawings/png/`) |
| `drawings/verification.md` | drawn dimensions vs model/params, balloons vs BOM, quantities, sheet index |
| `cad/params.py` | single parameter file; `cad/parts/*.py` one file per part; `cad/assembly.py` top-level assembly (+ `--check` interference) |
| `cad/step/` | STEP: full assembly, 5 sub-assemblies, and every part in `cad/step/parts/` |
| `sheet_metal/` | DXF flat pattern per SM part (layers CUT / BEND / ANNOT, K = 0.38, R = t) + hole tables (CSV) |
| `printed_parts/` | STL per printed part + `print_settings.md` (all printed parts are non-structural) |

Regenerate everything: `cd cad && python3 gen_stock_parts.py && python3 bom.py && python3 export_all.py && cd ../calc && python3 cnc_calcs.py && cd .. && python3 drawings/make_drawings.py` (CadQuery 2.x, ezdxf, shapely, matplotlib).

## Drawing sheet index

Numbering: 01 GA, 02 exploded (2 sheets), 03-07 sub-assemblies, E01 wiring, then detail sheets (SM, PP, machined stock), last the parts list.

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
| 9 | CNC-E01 | Electrical schematic: power, E-stop, motion, sensors, spindle | A2 |
| 10 | CNC-SM-01 | SM-01 Y carriage plate | A3 |
| 11 | CNC-SM-02 | SM-02 Y drive upper plate | A3 |
| 12 | CNC-SM-03 | SM-03 Motor bracket gusset | A3 |
| 13 | CNC-SM-04 | SM-04 Gantry side gusset | A3 |
| 14 | CNC-SM-05 | SM-05 X carriage plate | A3 |
| 15 | CNC-SM-06 | SM-06 X ball-nut bracket | A3 |
| 16 | CNC-SM-07 | SM-07 X motor end plate | A3 |
| 17 | CNC-SM-08 | SM-08 Beam end cap | A3 |
| 18 | CNC-SM-09 | SM-09 Z plate | A3 |
| 19 | CNC-SM-10 | SM-10 Z motor bracket | A3 |
| 20 | CNC-SM-11 | SM-11 Z ball-nut bracket | A3 |
| 21 | CNC-SM-12 | SM-12 Beam rear web | A3 |
| 22 | CNC-SM-13 | SM-13 Leg foot plate | A3 |
| 23 | CNC-SM-14 | SM-14 Beam front web strip | A3 |
| 24 | CNC-SM-15 | SM-15 X limit target | A3 |
| 25 | CNC-SM-16 | SM-16 Y drive lower plate | A3 |
| 26 | CNC-PP-01 | PP-01 Dust shoe | A3 |
| 27 | CNC-PP-02 | PP-02 NEMA 32 rear cover | A3 |
| 28 | CNC-PP-03 | PP-03 NEMA 23 rear cover | A3 |
| 29 | CNC-PP-04 | PP-04 Y limit-switch post | A3 |
| 30 | CNC-PP-05 | PP-05 Tube cable clip | A3 |
| 31 | CNC-PP-06 | PP-06 Drag-chain end adapter | A3 |
| 32 | CNC-PP-07 | PP-07 Pinion guard | A3 |
| 33 | CNC-PP-08 | PP-08 Travel-end bumper | A3 |
| 34 | CNC-PP-09 | PP-09 Electronics standoff | A3 |
| 35 | CNC-D-FB-01 | Machined stock details: FB-01, FB-02, FB-03, FB-04, FB-05 | A3 |
| 36 | CNC-D-FR-10 | Machined stock details: FR-10, FR-11, FR-12, FR-13, MC-01 | A3 |
| 37 | CNC-D-AL-01 | Machined stock details: AL-01, AL-02, AL-03, AL-04, AL-05 | A3 |
| 38 | CNC-99 | Parts list (bill of materials) | A2 |
| 39 | CNC-99-2 | Parts list (bill of materials) - continued | A2 |
