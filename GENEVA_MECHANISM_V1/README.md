# GENEVA_MECHANISM_V1 - Six-slot external Geneva mechanism

A printable six-slot external Geneva indexer with a 100 mm wheel, driven by a 12 V, 30 rpm gear motor, and running on four 20.2 × 8 × 8 bearings.
It gives a 60° index per driver revolution with a 240° locked dwell.

| | |
|---|---|
| Wheel | Ø100 × 5 mm, 6 slots 4.6 wide, PLA |
| Centre distance / crank radius | **57.735 / 28.868 mm**, corrected from 50 / 25 (see Engineering Report §4) |
| Pin | Ø4 × 14 hardened steel dowel |
| Index / dwell | 120° / 240° of driver rotation = 0.667 s / 1.333 s at 30 rpm |
| Shafts | printed PETG, Ø7.95 journals, Ø10 body; locating upper + floating lower bearing |
| Envelope | 200 × 120 × 189 mm (incl. motor and feet) |

## Folder map

| Folder | Contents |
|---|---|
| `01_FREECAD_PROJECT/` | `GENEVA_MECHANISM_V1.FCStd` complete project (grouped, placed parts + calibration piece), `design_parameters.json`, `source/` (the parametric generator) |
| `02_INDIVIDUAL_CAD_PARTS/` | one `.FCStd` per part (GNV-001 … GNV-015, P01, P02) |
| `03_COMPLETE_ASSEMBLY/` | assembled and exploded assembly as STEP (true product structure, colours) and FCStd |
| `04_STEP_FILES/` | STEP AP214 for every part + the assembly |
| `05_STL_FILES/`, `06_3MF_FILES/` | printable parts (quantity in the file name, e.g. `_x4`) |
| `07_DXF_FILES/` | true-arc profile sections (one layer per section plane) + kinematic layout |
| `08_TECHNICAL_DRAWINGS/` | A3 drawings per part (front/top/side/iso, dimensions, tolerances) + combined PDF |
| `09_ASSEMBLY_DRAWINGS/` | general assembly, section A-A, exploded view with parts list, key positions |
| `10_BILL_OF_MATERIALS/` | BOM as PDF and XLSX (BOM, print settings, purchased and fastener sheets) |
| `11_ENGINEERING_REPORT/` | Mechanical Design Report + rendered figures |
| `12_MANUFACTURING_GUIDE/` | print orientation and settings, calibration, fits, bearing/shaft/motor installation |
| `13_ASSEMBLY_INSTRUCTIONS/` | 8 illustrated steps, alignment checks, test procedure |
| `14_VALIDATION_REPORT/` | Validation Report, `validation_results.json`, `cad_build_log.json`, motion GIF |

## Regenerating / changing the design

```bash
pip install cadquery-ocp ezdxf trimesh networkx shapely matplotlib reportlab openpyxl
cd 01_FREECAD_PROJECT/source
python3 build_all.py          # ~10 min; add --quick to skip the 3-D motion sweep
```

Edit `params.py` first, e.g. measured bearing size (`BRG_OD`, `BRG_W`), print-fit allowances found with the
GNV-015 calibration piece (`FIT_*`), or the dimensions of your motor (`MOTOR_*`). The build regenerates every
file in the package and re-runs the interference and kinematic checks.

## Important notes
* **Print GNV-015 (calibration piece) first** and measure your bearings and motor before printing the housings, bracket and coupling.
* Current-limit the motor supply: the printed Ø7.95 input journal has a safety factor of about 1.5 at a 1 N·m jam torque.
* The `.FCStd` files were generated with OpenCascade (FreeCAD's kernel) in FreeCAD's file format, because FreeCAD itself
  could not be installed in the build environment. They hold placed `Part::Feature` solids. The parametric source is `source/`.
