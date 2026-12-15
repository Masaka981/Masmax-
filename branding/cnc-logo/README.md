# mas-max logo – CNC cutting files (Alucobond / ACM)

Only the logo parts are cut; there is no backing panel. A decorative black frame with cut-off corners surrounds the logo, and the whole design is exactly **500 × 600 mm** (50 × 60 cm).

The fonts are **Montserrat Bold** for "mas -max" and **Exo 2 Bold** in capitals for "BOOLEAN ROBOTICS". Both are free fonts under the SIL Open Font License, and copies are in `fonts/`.

| File | Use |
|---|---|
| `out/masmax_logo_cnc.dxf` | **Send this one to the CNC.** It is in mm (R2010) and every shape is a closed polyline. |
| `out/masmax_logo_cnc.svg` | The same cut lines as an SVG in mm, for VCarve, LightBurn, Inkscape and similar programs |
| `out/masmax_logo_preview.svg` / `.png` | A colour preview, to show the customer before cutting |
| `out/masmax_sheet_layout_4x8.pdf` | Where the one logo sits on a 4 × 8 ft sheet, and the offcuts left |
| `generate_logo.py` | Makes all of the files above again (`pip install shapely ezdxf matplotlib`) |

## DXF layers

| Layer | What it holds | Size | Suggested ACM colour |
|---|---|---|---|
| `ORANGE_EMBLEM` | The eagle emblem plus the ring, dash and tick symbol (14 pieces) | 344 × 429 mm | Orange (e.g. RAL 2004) |
| `BLUE_TITLE` | The text "mas -max" | 271 × 28 mm | Sky blue / cyan |
| `BLACK_TAGLINE` | The text "BOOLEAN ROBOTICS" | 320 × 20 mm | Black |
| `BLACK_FRAME` | The frame plus 4 corner accent bars (5 pieces) | 500 × 600 mm | Black |

## Cutting notes
- **Material:** Alucobond, 3 mm or 4 mm. Cut with the finished (coloured) face up.
- **Tool:** a 3 mm single-flute upcut bit made for aluminium/ACM. Cut on the **outside** of each outline. Use tabs on the small pieces.
- **Narrowest gaps:** the emblem and the "mas -max" text are about 4.5–5 mm, so a 3 mm bit cuts them cleanly.
- **Tagline:** capitals are 20 mm tall with strokes about 4.6 mm wide. The narrowest gap is about 4 mm, so the same 3 mm bit cuts it. Use tabs: it has 15 small pieces.
- **Frame:** a 10 mm bar. The emblem and letters fit inside it on the sheet, so cutting the frame wastes almost no extra material.
- **Assembly:** mount the parts directly on the wall or sign with VHB tape or MS-polymer adhesive. Print the preview at full size and use it as a placement template.
- **Scaling:** change `PANEL_W`, `PANEL_H` or `MARGIN` in `generate_logo.py`, then run it again.
