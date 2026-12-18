# mas-max logo – CNC cutting files (Alucobond / ACM)

The logo is cut **without a frame or backing panel**. It must fit inside a **4 × 4 ft (1220 × 1220 mm)** area with at least 80 mm clear on the left and right. The height is what limits it, so the logo measures **864 × 1220 mm** when assembled, leaving 178 mm on each side. The "mas -max" letters are 62 mm tall.

Both texts use **Orbitron SemiBold**, a robotic-style font that is free under the SIL Open Font License. A copy is in `fonts/`.

| File | Use |
|---|---|
| `out/masmax_logo_cnc.dxf` | **Send this one to the CNC.** It is in mm (R2010), every shape is a closed polyline, and the parts are drawn in their assembled positions. |
| `out/masmax_logo_cnc.svg` | The same cut lines as an SVG in mm, for VCarve, LightBurn, Inkscape and similar programs |
| `out/masmax_logo_preview.svg` / `.png` | A preview of the finished logo |
| `out/masmax_layout_4x4.pdf` | Page 1: the assembled logo in the 4 × 4 ft area. Page 2: all parts nested on one 4 × 4 ft board |
| `generate_logo.py`, `sheet_layout.py` | Make all of the files above again (`pip install shapely ezdxf matplotlib`) |

## DXF layers

All parts are cut from **one 4 × 4 ft board in a single colour** (orange by default; set `LOGO_COLOUR` in `generate_logo.py`). The layers only separate the parts.

| Layer | What it holds | Size |
|---|---|---|
| `EMBLEM` | The eagle emblem plus the ring, dash and tick symbol (14 pieces) | 784 × 978 mm |
| `TITLE` | The text "mas -max" (7 pieces) | 617 × 62 mm |
| `TAGLINE` | The text "BOOLEAN ROBOTICS" (15 pieces) | 864 × 50 mm |

## Board needed
One Alucobond board, **4 × 4 ft (1220 × 1220 mm)**. The eagle sits in the top corner and both texts fit in the strip below it, with 10 mm between parts and 10 mm from the board edge. Page 2 of `out/masmax_layout_4x4.pdf` shows the layout. About 12% of the board is used, leaving a 406 × 978 mm offcut on the right.

## Cutting notes
- **Material:** Alucobond, 3 mm or 4 mm. Cut with the finished (coloured) face up.
- **Tool:** a 3 mm or 6 mm single-flute upcut bit made for aluminium/ACM. Cut on the **outside** of each outline. Use tabs on the small pieces.
- **Gaps:** the narrowest gap is about 8.5 mm (inside the letters), so either bit works everywhere.
- **Assembly:** mount the parts on the wall or sign with VHB tape or MS-polymer adhesive. Mark the positions from the preview or the DXF.
- **Size:** change `AREA_W`, `AREA_H` or `SIDE_MARGIN` in `generate_logo.py` and run both scripts again.
