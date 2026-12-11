# CNC cut files on 4 x 8 ft boards (1220 x 2440 mm)

Every flat part (SM-xx) is nested onto one 4 x 8 ft board per material and thickness.
The DXFs are 1:1 in mm ($INSUNITS = 4) and pass the ezdxf audit with 0 errors.

| File | Material | Pieces | Stock needed |
|---|---|---|---|
| `ACP4_board1.dxf` | Alucobond / ACP 4 mm | 32 | 1 full board (74 % used) |
| `STEEL6_board1.dxf` | S235 steel 6 mm | 15 | strip 1220 x 512 |
| `STEEL4_board1.dxf` | S235 steel 4 mm | 49 | strip 1220 x 432 |
| `STEEL3_board1.dxf` | S235 steel 3 mm | 19 | strip 1220 x 188 |
| `STEEL2_board1.dxf` | S235 steel 2 mm | 2 | strip 1220 x 60 |

`CNC_cut_sheets_4x8.pdf` has the layouts, cut lists and cutting notes. `png/` holds previews of each page.
`*_placements.csv` gives the position and rotation of each part, and `cut_summary.json` the totals.

## Layers
| Layer | Cut? | Content |
|---|---|---|
| `CUT_INNER` | yes, **first** (tool inside) | holes and inner cut-outs |
| `CUT_OUTER` | yes, **last** (tool outside, tabs on the router) | part outlines |
| `BEND` | no | bend lines on the steel parts |
| `LABEL` | no (engrave 0.2 mm if wanted) | part number and serial number |
| `SHEET` | no | board outline, for reference |

## Notes
- **Doubled ACP panels** ("2 x 4 mm ACP") are two identical layers per panel, so the board carries 2 pieces for each panel.
  Stack the two layers the same face up (do not flip one over) and check that the holes line up.
- ACP: use a Ø6 single-flute carbide bit at 18000 rpm and 2500-3500 mm/min, one pass of 4.2 mm on a spoilboard. Keep the protective film on.
- Steel: cut by plasma or laser. On plasma, holes smaller than 1.5 x the thickness come out poor, so drill those instead.
- The steel parts use only a strip of a board. Order a part sheet, use a remnant, or move the parts (each is a closed outline) onto your own offcut.
- **Unverified:** the nesting packs bounding boxes, so the cutter's CAM may nest tighter. Tabs and kerf compensation are set in CAM, not in the DXF.

## Regenerate
```
cd cnc_router
python3 cnc_cut_files/make_cut_sheets.py   # needs sheet_metal/SM-xx_flat.dxf (cad/export_all.py)
python3 cnc_cut_files/make_cut_pdf.py
```
