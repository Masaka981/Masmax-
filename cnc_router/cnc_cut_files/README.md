# CNC cut files on 4 x 8 ft boards (1220 x 2440 mm), Rev C3: Alucobond only

## Where every cutting file of the whole machine is
| What | File |
|---|---|
| **To send to the Alucobond cutting shop** (order sheet, board layout, one page per part + DXFs) | `python3 cnc_cut_files/make_acp_order.py` → `cnc_cut_files/acp_order/MASMAX_ACP_order.pdf` + `MASMAX_ACP_order.zip` |
| **One zip with everything below** | `python3 cnc_cut_files/make_cut_pack.py` → `CNC_cut_pack.zip` |
| ACP board for the CNC router (all ACP parts, one 4x8 board) | `cnc_cut_files/ACP4_board1.dxf` |
| Board layout, cut list, bar-stock parts and full saw cut list (PDF) | `cnc_cut_files/CNC_cut_sheets_4x8.pdf` |
| Single-part DXFs (ACP parts and bar-stock drill templates), hole lists | `sheet_metal/SM-xx_flat.dxf`, `sheet_metal/SM-xx_holes.csv` |
| Saw cut list: every tube, angle and flat bar + 6 m bars to buy | `cut_list.csv` |
| Drawings of every part and assembly | `drawings/CNC_drawing_set.pdf` |

Only ACP / Alucobond 4 mm sheet is available locally, so **no steel sheet is used**.
- All the ACP parts are nested on **one** 4x8 board (`ACP4_board1.dxf`, 38 pieces, 79 % used). Buy a second board for mistakes and test coupons.
- Every steel part that used to be cut from steel sheet is now **cut from bar stock** (angle or flat bar) with a saw and a drill. The list is on page 2 of the PDF.

The DXF is 1:1 in mm ($INSUNITS = 4) and passes the ezdxf audit with 0 errors.
`CNC_cut_sheets_4x8.pdf` has the board layout, the cut list, the cutting notes and the bar-stock saw list. `png/` holds previews of the pages.
`*_placements.csv` gives the position and rotation of each part, and `cut_summary.json` the totals.

## Layers
| Layer | Cut? | Content |
|---|---|---|
| `CUT_INNER` | yes, **first** (tool inside) | holes and inner cut-outs |
| `CUT_OUTER` | yes, **last** (tool outside, tabs) | part outlines |
| `LABEL` | no (engrave 0.2 mm if wanted) | part number and serial number |
| `SHEET` | no | board outline, for reference |

## Multi-layer panels
"2 x 4 mm" / "3 x 4 mm" ACP parts are 2 or 3 identical layers per panel, so the board carries 2 or 3 pieces of each.
Rout the layers, stack them the same face up (do not flip one over), bond them, then re-drill through all layers (assembly.md step 5.0).
The 3-layer (12 mm) plates are the X motor plate SM-07 and the X nut plate SM-06.

Cutting settings: Ø6 single-flute up-cut carbide bit, 18000 rpm, 2500-3500 mm/min, one pass of 4.2 mm on a spoilboard. Keep the protective film on.

**Unverified:** the nesting packs bounding boxes, so your CAM may nest tighter. Tabs are set in CAM, not in the DXF.

## Regenerate
```
cd cnc_router
python3 cnc_cut_files/make_cut_sheets.py   # needs sheet_metal/SM-xx_flat.dxf (cad/export_all.py)
python3 cnc_cut_files/make_cut_pdf.py
```
