# mas-max logo – CNC cutting files (Alucobond / ACM)

Only the logo parts are cut; there is no backing panel. The whole logo measures **380 × 570 mm**, which is inside the 50 × 60 cm limit.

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
| `ORANGE_EMBLEM` | The eagle emblem plus the ring, dash and tick symbol (14 pieces) | 366 × 456 mm | Orange (e.g. RAL 2004) |
| `BLUE_TITLE` | The text "mas -max" | 285 × 31 mm | Sky blue / cyan |
| `BLACK_TAGLINE` | The text "Boolean robotics through Mas Max" | 380 × 17 mm | Black |

## Cutting notes
- **Material:** Alucobond, 3 mm or 4 mm. Cut with the finished (coloured) face up.
- **Tool:** a 3 mm single-flute upcut bit made for aluminium/ACM. Cut on the **outside** of each outline. Use tabs on the small pieces.
- **Narrowest gaps:** the emblem and the "mas -max" text are about 5 mm, so a 3 mm bit cuts them cleanly.
- **Tagline:** the letters are only 17 mm tall, and gaps inside some letters (such as the `e`) are about 1 mm. A 3 mm bit cannot cut them cleanly. Choose one of these:
  1. cut it with a 1–1.5 mm bit;
  2. V-carve or engrave it into the wall/sign surface; or
  3. print it as vinyl. This is the cleanest result at this size.
- **Assembly:** mount the parts directly on the wall or sign with VHB tape or MS-polymer adhesive. Print the preview at full size and use it as a placement template.
- **Scaling:** change `PANEL_W`, `PANEL_H` or `MARGIN` in `generate_logo.py`, then run it again.
