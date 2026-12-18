# mas-max logo – CNC cutting files (Alucobond / ACM)

The logo is cut **without a frame or backing panel**. It must fit inside a **4 × 4 ft (1220 × 1220 mm)** area with at least 80 mm clear on the left and right. The height is what limits it, so the logo measures **864 × 1220 mm** when assembled, leaving 178 mm on each side. The "mas -max" letters are 62 mm tall.

Both texts use **Orbitron SemiBold**, a robotic-style font that is free under the SIL Open Font License. A copy is in `fonts/`.

| File | Use |
|---|---|
| `out/masmax_logo_cnc.dxf` | **Send this one to the CNC.** It is in mm (R2010), every shape is a closed polyline, and the parts are drawn in their assembled positions. |
| `out/masmax_logo_cnc.svg` | The same cut lines as an SVG in mm, for VCarve, LightBurn, Inkscape and similar programs |
| `out/masmax_logo_preview.svg` / `.png` | A colour preview of the finished logo |
| `out/masmax_layout_4x4.pdf` | The assembled logo in the 4 × 4 ft area, then how the parts fit on 4 × 4 ft sheets, one page per colour |
| `generate_logo.py`, `sheet_layout.py` | Make all of the files above again (`pip install shapely ezdxf matplotlib`) |

## DXF layers

| Layer | What it holds | Size | Cut from |
|---|---|---|---|
| `BLUE_TITLE` | The text "mas -max" (7 pieces) | 617 × 62 mm | Blue ACM |
| `ORANGE_EMBLEM` | The eagle emblem plus the ring, dash and tick symbol (14 pieces) | 784 × 978 mm | Orange ACM |
| `BLACK_TAGLINE` | The text "BOOLEAN ROBOTICS" (15 pieces) | 864 × 50 mm | Black ACM |

## Sheets needed (4 × 4 ft = 1220 × 1220 mm)
1. **Blue:** the title needs only a strip of about 637 × 82 mm.
2. **Orange:** the eagle emblem, 784 × 978 mm, fits on one 4 × 4 ft sheet.
3. **Black:** the tagline needs only a strip of about 884 × 70 mm.

## Cutting notes
- **Material:** Alucobond, 3 mm or 4 mm. Cut with the finished (coloured) face up.
- **Tool:** a 3 mm or 6 mm single-flute upcut bit made for aluminium/ACM. Cut on the **outside** of each outline. Use tabs on the small pieces.
- **Gaps:** the narrowest gap is about 8.5 mm (inside the letters), so either bit works everywhere.
- **Assembly:** mount the parts on the wall or sign with VHB tape or MS-polymer adhesive. Mark the positions from the preview or the DXF.
- **Size:** change `AREA_W`, `AREA_H` or `SIDE_MARGIN` in `generate_logo.py` and run both scripts again.
