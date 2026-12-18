# mas-max logo – CNC cutting files (Alucobond / ACM)

The logo is sized to fit the **4 ft (1220 mm) width of an ACM sheet**. The whole logo, with its rounded blue frame, measures **1200 × 1440 mm** when assembled, and the "mas -max" letters are 65 mm tall. There is no backing panel: only the logo parts are cut.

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
| `BLUE_FRAME` | The rounded frame in one piece, plus 4 curved corner bars (5 pieces) | 1200 × 1440 mm, 24 mm bar | Blue ACM |
| `BLUE_TITLE` | The text "mas -max" (7 pieces) | 646 × 65 mm | Blue ACM |
| `ORANGE_EMBLEM` | The eagle emblem plus the ring, dash and tick symbol (14 pieces) | 820 × 1023 mm | Orange ACM |
| `BLACK_TAGLINE` | The text "BOOLEAN ROBOTICS" (15 pieces) | 904 × 52 mm | Black ACM or vinyl |

## Sheets needed (4 × 8 ft = 1220 × 2440 mm)
1. **Blue:** the frame in one piece, with the title cut from inside it. A 1200 × 970 mm offcut is left at the bottom.
2. **Orange:** the eagle emblem. Large offcuts are left over.
3. **Black:** the tagline needs only a strip of about 925 × 72 mm. Use an offcut, or black vinyl.

## Cutting notes
- **Material:** Alucobond, 3 mm or 4 mm. Cut with the finished (coloured) face up.
- **Tool:** a 3 mm or 6 mm single-flute upcut bit made for aluminium/ACM. Cut on the **outside** of each outline. Use tabs on the small pieces.
- **Gaps:** at this size the narrowest gap is about 8.5 mm (inside the letters), so either bit works everywhere.
- **Frame:** one piece, 1200 mm wide, which fits across the sheet with 10 mm to spare each side. Handle it carefully: it is a long, thin ring. Leave tabs until the whole outline is cut.
- **Assembly:** mount the parts on the wall or sign with VHB tape or MS-polymer adhesive. Mark the positions from the preview or the DXF.
- **Size:** change `LOGO_WIDTH_MM` in `generate_logo.py` and run both scripts again. For a logo wider than 1200 mm, set `FRAME_PIECES = 4` to cut the frame in quarters.
