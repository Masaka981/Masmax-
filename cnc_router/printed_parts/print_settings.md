# Printed parts: list and print settings

**All printed parts are NON-STRUCTURAL.** None of them carries cutting, gravity or drive loads; a failed print never lets a moving part fall or the machine run away.
If a printed part is missing, the machine still works (with more dust or without a cover).

STL files: `printed_parts/PP-xx.stl` (exported from the CAD, units mm, part frame as in `cad/parts/PP-xx.py`). Detail drawings: CNC-PP-xx.

| PN | Part | Qty | Material | Size (mm) | Settings | Why this material |
|---|---|---|---|---|---|---|
| PP-01 | Dust shoe | 1 | PETG | D130 x 53 | 0.6 mm nozzle, 0.3 mm layers, 4 walls, 25% gyroid, no supports (print collar-up), 240/80 °C | tough, easy to print; fine indoors near MDF dust |
| PP-02 | NEMA 32 rear cover | 3 | ASA | 90 x 90 x 28 | 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15% infill, open face down, 250/100 °C, enclosure | UV/heat resistant near motors (≤ 80 °C case) |
| PP-03 | NEMA 23 rear cover | 1 | ASA | 61 x 61 x 24 | 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15% infill, 250/100 °C | UV/heat resistant near motors (≤ 80 °C case) |
| PP-04 | Y limit-switch post | 4 | PETG | 40 x 30 x 83 | 0.4 mm nozzle, 0.2 mm layers, 4 walls, 40% gyroid, 240/80 °C | tough, easy to print; fine indoors near MDF dust |
| PP-05 | Tube cable clip | 30 | PETG | 46 x 15 x 60 | 0.4 mm nozzle, 0.2 mm layers, 100% infill (flex), print on side, 240/80 °C | tough, easy to print; fine indoors near MDF dust |
| PP-06 | Drag-chain end adapter | 4 | PA12-CF (nylon carbon-fibre) | 60 x 40 x 45 | 0.6 mm hardened nozzle, 0.25 mm layers, 5 walls, 40% infill, dry filament, 260/90 °C | stiff and dimensionally stable for chain ends that are pulled every move |
| PP-07 | Pinion guard | 2 | ASA | 59 x 70 x 32 | 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15% infill, 250/100 °C | UV/heat resistant near motors (≤ 80 °C case) |
| PP-08 | Travel-end bumper | 4 | TPU 95A | D20 x 15 | 0.4 mm nozzle, 0.2 mm layers, 3 walls, 30% infill, 25 mm/s, 230 °C | elastic: absorbs the coast-down impact |
| PP-09 | Electronics standoff | 24 | PETG | D10 x 10 | 0.4 mm nozzle, 0.2 mm layers, 100% infill, 240/80 °C | tough, easy to print; fine indoors near MDF dust |

General rules:

- Print flat face down as modelled; no supports unless stated in the drawing note.
- Holes print undersize by 0.1-0.3 mm: drill to the drawing size (Ø3.3 for M4 taps, Ø5.5 / Ø6.6 clearance).
- Dar es Salaam is humid: dry PETG, nylon and TPU before printing (PETG 65 °C 4 h, PA12-CF 80 °C 8 h), and store them in a sealed box with silica gel.
- Local alternatives: PETG is the easiest to find locally; ASA → ABS works (print in an enclosure); PA12-CF → PETG-CF, or print PETG with 6 walls. TPU can be replaced with a 20 mm rubber door stop.
- PP-04 (Y limit post) holds the M12 sensor: the sensor-to-target gap is set with the two M12 nuts, not by the print size. Re-check the gap (2 mm) after a crash.
