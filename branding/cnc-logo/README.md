# mas-max logo – CNC cutting files (Alucobond / ACM)

The design fits on a **500 × 600 mm** panel (50 × 60 cm). The artwork itself is **379 × 570 mm**, with at least 15 mm of clear space on every side.

| File | Use |
|---|---|
| `out/masmax_logo_cnc.dxf` | **Send this one to the CNC.** It is in mm (R2010) and every shape is a closed polyline. |
| `out/masmax_logo_cnc.svg` | The same cut lines as an SVG in mm, for VCarve, LightBurn, Inkscape and similar programs |
| `out/masmax_logo_preview.svg` / `.png` | A colour preview, to show the customer before cutting |
| `generate_logo.py` | Makes all of the files above again (`pip install shapely ezdxf matplotlib`) |

## DXF layers

| Layer | What it holds | Size | Suggested ACM colour |
|---|---|---|---|
| `ORANGE_EMBLEM` | The eagle emblem plus the ring, dash and tick symbol (14 pieces) | 365 × 456 mm | Orange (e.g. RAL 2004) |
| `BLUE_TITLE` | The text "mas -max" | 285 × 31 mm | Sky blue / cyan |
| `BLACK_TAGLINE` | The text "Boolean robotic through Mas Max" | 379 × 17 mm | Black |
| `PANEL_BORDER` | The 500 × 600 mm backing panel outline | 500 × 600 mm | White or silver |

## Cutting notes
- **Material:** Alucobond, 3 mm or 4 mm. Cut with the finished (coloured) face up.
- **Tool:** a 3 mm single-flute upcut bit made for aluminium/ACM. Cut on the **outside** of each outline. Use tabs on the small pieces.
- **Narrowest gaps:** the emblem and the "mas -max" text are about 5 mm, so a 3 mm bit cuts them cleanly.
- **Tagline:** the letters are only 17 mm tall, and gaps inside some letters (such as the `e`) are about 1.5 mm. A 3 mm bit cannot cut them cleanly. Choose one of these:
  1. cut it with a 1–1.5 mm bit;
  2. V-carve or engrave it into the backing panel; or
  3. print it as vinyl. This is the cleanest result at this size.
- **Assembly:** glue the parts to the backing panel with VHB tape or MS-polymer adhesive. You can use the preview PNG as a placement template.
- **Scaling:** change `PANEL_W`, `PANEL_H` or `MARGIN` in `generate_logo.py`, then run it again.
