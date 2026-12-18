# mas-max logo – CNC cutting files (Alucobond / ACM)

The logo is scaled so that the **"mas -max" letters are 80 mm (8 cm) tall**. The whole logo, with its rounded blue frame, measures **1471 × 1765 mm** when assembled. There is no backing panel: only the logo parts are cut.

Both texts use **Orbitron SemiBold**, a robotic-style font that is free under the SIL Open Font License. A copy is in `fonts/`.

| File | Use |
|---|---|
| `out/masmax_logo_cnc.dxf` | **Send this one to the CNC.** It is in mm (R2010), every shape is a closed polyline, and the parts are drawn in their assembled positions. |
| `out/masmax_logo_cnc.svg` | The same cut lines as an SVG in mm, for VCarve, LightBurn, Inkscape and similar programs |
| `out/masmax_logo_preview.svg` / `.png` | A colour preview of the finished logo |
| `out/masmax_sheet_layout_4x8.pdf` | How the parts fit on 4 × 8 ft sheets, one page per colour |
| `generate_logo.py`, `sheet_layout.py` | Make all of the files above again (`pip install shapely ezdxf matplotlib`) |

## DXF layers

| Layer | What it holds | Size | Cut from |
|---|---|---|---|
| `BLUE_FRAME` | The rounded frame in 4 quarters, plus 4 curved corner bars (8 pieces) | 1471 × 1765 mm assembled, 29 mm bar | Blue ACM |
| `BLUE_TITLE` | The text "mas -max" (7 pieces) | 792 × 80 mm | Blue ACM |
| `ORANGE_EMBLEM` | The eagle emblem plus the ring, dash and tick symbol (14 pieces) | 1005 × 1254 mm | Orange ACM |
| `BLACK_TAGLINE` | The text "BOOLEAN ROBOTICS" (15 pieces) | 1108 × 64 mm | Black ACM or vinyl |

## Sheets needed (4 × 8 ft = 1220 × 2440 mm)
1. **Blue:** the 4 frame quarters fit together in 2 pairs, with the title turned on its side next to them.
2. **Orange:** the eagle emblem. Large offcuts are left over.
3. **Black:** the tagline needs only a strip of about 1130 × 85 mm. Use an offcut, or black vinyl.

## Cutting notes
- **Material:** Alucobond, 3 mm or 4 mm. Cut with the finished (coloured) face up.
- **Tool:** a 3 mm or 6 mm single-flute upcut bit made for aluminium/ACM. Cut on the **outside** of each outline. Use tabs on the small pieces.
- **Gaps:** at this size the narrowest gap is about 10 mm (inside the letters), so either bit works everywhere.
- **Frame:** the frame is too big for one sheet, so it is cut in quarters that meet at the middle of each side. Back each joint with a strip of ACM or aluminium (VHB tape or rivets), or mount the ends tightly edge-to-edge on the wall.
- **Assembly:** mount the parts on the wall or sign with VHB tape or MS-polymer adhesive. Mark the positions from the preview or the DXF.
- **Size:** change `TITLE_HEIGHT_MM` in `generate_logo.py` and run both scripts again. Set `FRAME_PIECES = 1` to cut the frame in one piece when it fits the sheet.
