#!/usr/bin/env python3
"""Generate CNC-ready vector files of the mas-max logo for Alucobond (ACM) routing.

Outputs (in ./out):
  masmax_logo_cnc.dxf      - closed polylines in mm, one layer per colour/part
  masmax_logo_cnc.svg      - same geometry, cut lines only (stroke, no fill), mm units
  masmax_logo_preview.svg  - filled colour preview, mm units
  masmax_logo_preview.png  - raster preview

Geometry is drawn on a 720 px reference grid traced from the original artwork,
then scaled to millimetres so the whole design fits inside 500 x 600 mm.
"""
import math
from pathlib import Path

import ezdxf
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path as MplPath
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

# ---------------------------------------------------------------- settings
PANEL_W, PANEL_H = 500.0, 600.0   # mm, base design size; the output is scaled up from this
TITLE_HEIGHT_MM = 80.0            # final height of the "mas -max" letters; sets the overall scale
FRAME_PIECES = 4                  # frame is cut in quarters (joins at the middle of each side)
MARGIN = 15.0                     # mm clear border inside the panel
BAR = 22.0                        # px, stroke width of emblem bars
MIN_GAP_MM = 4.0                  # warn if gaps narrower than this (router bit)
CX = 360.0                        # px, mirror axis
OUT = Path(__file__).resolve().parent / "out"
FONTS = Path(__file__).resolve().parent / "fonts"
TITLE_FONT = "Orbitron-SemiBold.ttf"    # SIL OFL, see fonts/
TAGLINE_FONT = "Orbitron-SemiBold.ttf"  # SIL OFL, see fonts/

# decorative frame (mm): rounded outline on the 500 x 600 limit, with an arc inside each corner
FRAME_BAR = 10.0       # frame bar width
FRAME_RADIUS = 60.0    # outer corner radius
ACCENT_GAP = 7.0       # gap between frame and corner arc
ACCENT_BAR = 8.0       # corner arc width
ACCENT_SPAN = 64.0     # corner arc angle, degrees
FRAME_COLOUR = "blue"  # "blue" or "orange": the sheet the frame is cut from
CONTENT = (42.0, 34.0, 458.0, 566.0)  # box the logo is fitted into (x0, y0, x1, y1)

TAGLINE_LINES = ["Boolean robotics"]

ORANGE = "#E8501E"
BLUE = "#1EB4DC"
BLACK = "#1A1A1A"


def bar(points, width=BAR):
    """Thick polyline with sharp (mitred) corners and flat ends."""
    return LineString(points).buffer(width / 2, cap_style="flat", join_style="mitre", mitre_limit=6)


def stroke(points, widths, smooth=3):
    """Variable-width brush stroke (tapers where width -> 0), Chaikin-smoothed."""
    pts = [(*p, w) for p, w in zip(points, widths)]
    for _ in range(smooth):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out += [tuple(0.75 * u + 0.25 * v for u, v in zip(a, b)),
                    tuple(0.25 * u + 0.75 * v for u, v in zip(a, b))]
        pts = out + [pts[-1]]
    segs = [unary_union([Point(x0, y0).buffer(w0 / 2, 16), Point(x1, y1).buffer(w1 / 2, 16)]).convex_hull
            for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:])]
    return unary_union(segs)


def mirror(geom):
    return affinity.scale(geom, xfact=-1, yfact=1, origin=(CX, 0))


# ---------------------------------------------------------------- emblem
def emblem():
    left = [
        # outer top "wing" triangle: top edge + diagonal
        bar([(345, 500), (112, 500), (252, 612)]),
        # second wing stripe (runs through the body)
        bar([(128, 566), (322, 728)]),
        # small third wing stripe
        bar([(142, 640), (198, 708)]),
        # body bracket
        bar([(230, 652), (230, 738), (318, 798)]),
        # lower leg: vertical then diagonal into the V point
        bar([(252, 770), (252, 868), (318, 1000)]),
        # inner vertical feather
        bar([(342, 836), (342, 1006)]),
    ]
    parts = left + [mirror(g) for g in left]

    # eagle head (left-facing), traced from the original artwork:
    # brow sweeping right to a point, hooked back of the head ("C"),
    # middle stroke pointing right, crescent eye/beak curl, and the neck lines
    brow_and_hook = stroke(
        [(412, 530), (360, 530), (328, 530), (314, 535), (304, 546),
         (290, 539), (275, 549), (266, 568), (268, 592), (281, 613)],
        [1, 14, 18, 18, 16, 15, 16, 16, 14, 3])
    middle = stroke([(272, 580), (300, 582), (330, 589), (360, 598)], [16, 18, 14, 4])
    neck_l = bar([(334, 594), (288, 694)], 20)
    crescent = Point(347, 554).buffer(18, 64).difference(Point(347, 541).buffer(18, 64))
    neck_r = unary_union([bar([(408, 566), (442, 664)], 20),
                          Polygon([(388, 543), (419, 543), (420, 580), (399, 580)])])  # flared top
    parts += [brow_and_hook, middle, neck_l, crescent, neck_r]

    # chamfer the inner feather tops into points
    tips = []
    for x in (342, 2 * CX - 342):
        tips.append(Polygon([(x - BAR, 820), (x + BAR, 820), (x + BAR, 836 + BAR / 2),
                             (x, 836 - 4), (x - BAR, 836 + BAR / 2)]))

    shape = unary_union(parts).difference(unary_union(tips))

    # bottom symbol: ring, two dashes, vertical tick
    ring = Point(CX, 1068).buffer(42, 64).difference(Point(CX, 1068).buffer(22, 64))
    dash_l = Polygon([(252, 1059), (300, 1059), (306, 1068), (300, 1077), (252, 1077), (246, 1068)])
    tick = box(CX - 8, 1126, CX + 8, 1186)
    symbol = unary_union([ring, dash_l, mirror(dash_l), tick])
    return unary_union([shape, symbol])


# ---------------------------------------------------------------- text
def text_shape(text, bold=True, family="DejaVu Sans", tracking=0.0, embolden=0.0, font=None):
    """Outline text; tracking adds extra space between letters, embolden thickens strokes
    (both in font units, size 100)."""
    prop = (FontProperties(fname=str(FONTS / font)) if font
            else FontProperties(family=family, weight="bold" if bold else "normal"))
    width = lambda t: TextPath((0, 0), t, size=100, prop=prop).get_extents().width
    rings, x = [], 0.0
    for ch in text:
        if not ch.isspace():
            tp = TextPath((x, 0), ch, size=100, prop=prop)
            rings += [Polygon(p) for p in tp.to_polygons(closed_only=True) if len(p) >= 4]
        x += width("I" + ch + "I") - width("II") + tracking
    # Fill by contour direction (non-zero rule): outlines run one way, holes the
    # other. This also handles fonts whose outlines overlap (e.g. Exo 2).
    signed = [(r.exterior.is_ccw, r.buffer(0)) for r in rings]
    signed = [(ccw, r) for ccw, r in signed if r.area > 0.5]
    outer_dir = max(signed, key=lambda t: t[1].area)[0]
    fills = unary_union([r for ccw, r in signed if ccw == outer_dir])
    holes = unary_union([r for ccw, r in signed if ccw != outer_dir])
    result = fills.difference(holes)
    if embolden:
        result = result.buffer(embolden, join_style="round")
    # TextPath is y-up; flip to y-down to match the px grid
    return affinity.scale(result, 1, -1, origin=(0, 0))


def fit(geom, x0, x1, y_top, y_bottom=None):
    """Scale geom to span x0..x1 horizontally, top aligned at y_top."""
    minx, miny, maxx, maxy = geom.bounds
    s = (x1 - x0) / (maxx - minx)
    g = affinity.scale(geom, s, s, origin=(minx, miny))
    minx, miny, _, _ = g.bounds
    return affinity.translate(g, x0 - minx, y_top - miny)


def build():
    title = fit(text_shape("mas -max", font=TITLE_FONT, tracking=4), 140, 580, 392)
    lines = []
    for i, line in enumerate(TAGLINE_LINES):
        g = text_shape(line.upper(), font=TAGLINE_FONT, tracking=4)
        minx, _, maxx, _ = g.bounds
        lines.append(affinity.translate(g, -(minx + maxx) / 2, i * 125))
    tagline = fit(unary_union(lines), 52, 668, 1226)
    return {"ORANGE_EMBLEM": emblem(), "BLUE_TITLE": title, "BLACK_TAGLINE": tagline}


def frame():
    """Rounded border, plus a curved bar following the frame inside each corner."""
    r = FRAME_RADIUS
    outer = box(r, r, PANEL_W - r, PANEL_H - r).buffer(r, 128)
    ring = outer.difference(outer.buffer(-FRAME_BAR, 128))
    r_out = r - FRAME_BAR - ACCENT_GAP                  # accent arc radii around each corner centre
    r_in = r_out - ACCENT_BAR
    accents = []
    for cx, cy, mid in [(r, r, 225), (PANEL_W - r, r, 315),
                        (PANEL_W - r, PANEL_H - r, 45), (r, PANEL_H - r, 135)]:
        band = Point(cx, cy).buffer(r_out, 128).difference(Point(cx, cy).buffer(r_in, 128))
        a0, a1 = math.radians(mid - ACCENT_SPAN / 2), math.radians(mid + ACCENT_SPAN / 2)
        wedge = Polygon([(cx, cy)] + [(cx + 2 * r * math.cos(a0 + (a1 - a0) * i / 16),
                                       cy + 2 * r * math.sin(a0 + (a1 - a0) * i / 16)) for i in range(17)])
        accents.append(band.intersection(wedge))
    return unary_union([ring, *accents])


# ---------------------------------------------------------------- output
def to_mm(groups):
    allg = unary_union(list(groups.values()))
    minx, miny, maxx, maxy = allg.bounds
    cx0, cy0, cx1, cy1 = CONTENT
    s = min((cx1 - cx0) / (maxx - minx), (cy1 - cy0) / (maxy - miny))
    w, h = (maxx - minx) * s, (maxy - miny) * s
    ox, oy = (cx0 + cx1 - w) / 2, (cy0 + cy1 - h) / 2
    out = {}
    for k, g in groups.items():
        g = affinity.translate(g, -minx, -miny)
        g = affinity.scale(g, s, s, origin=(0, 0))
        g = affinity.translate(g, ox, oy)  # y-down mm (SVG space)
        out[k] = g.simplify(0.02)
    out["FRAME"] = frame()
    # scale the whole design so the title letters are TITLE_HEIGHT_MM tall
    b = out["BLUE_TITLE"].bounds
    k = TITLE_HEIGHT_MM / (b[3] - b[1])
    out = {name: affinity.scale(g, k, k, origin=(0, 0)) for name, g in out.items()}
    W, H = PANEL_W * k, PANEL_H * k
    if FRAME_PIECES == 4:
        quarters = [box(x0, y0, x1, y1) for x0, x1 in ((0, W / 2), (W / 2, W)) for y0, y1 in ((0, H / 2), (H / 2, H))]
        out["FRAME"] = MultiPolygon([p for q in quarters for p in polys(out["FRAME"].intersection(q))])
    return out, s * k, (W, H)


def polys(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def svg_path(g):
    d = []
    for p in polys(g):
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.coords)
            d.append("M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in c) + " Z")
    return " ".join(d)


def frame_fill():
    return BLUE if FRAME_COLOUR == "blue" else ORANGE


def write_svg(groups, path, filled, size):
    W, H = size
    colours = {"ORANGE_EMBLEM": ORANGE, "BLUE_TITLE": BLUE, "BLACK_TAGLINE": BLACK, "FRAME": frame_fill()}
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" '
        f'viewBox="0 0 {W:.3f} {H:.3f}">',
    ]
    if filled:
        lines.append(f'<rect width="{W:.3f}" height="{H:.3f}" fill="#E9E9EB"/>')
    for k, g in groups.items():
        if filled:
            lines.append(f'<path id="{k}" fill="{colours[k]}" fill-rule="evenodd" d="{svg_path(g)}"/>')
        else:
            lines.append(f'<path id="{k}" fill="none" stroke="{colours[k]}" stroke-width="0.2" '
                         f'd="{svg_path(g)}"/>')
    lines.append("</svg>")
    path.write_text("\n".join(lines))


def write_dxf(groups, path, size):
    W, H = size
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$MEASUREMENT"] = 1
    frame_layer = f"{FRAME_COLOUR.upper()}_FRAME"
    layer = lambda k: frame_layer if k == "FRAME" else k
    aci = {"ORANGE_EMBLEM": 30, "BLUE_TITLE": 4, "BLACK_TAGLINE": 7, frame_layer: 4 if FRAME_COLOUR == "blue" else 30}
    for name, c in aci.items():
        doc.layers.add(name, color=c)
    msp = doc.modelspace()
    flip = lambda pts: [(x, H - y) for x, y in pts]  # DXF is y-up
    for k, g in groups.items():
        for p in polys(g):
            for ring in [p.exterior, *p.interiors]:
                msp.add_lwpolyline(flip(list(ring.coords)[:-1]), close=True, dxfattribs={"layer": layer(k)})
    doc.saveas(path)


def min_gap(g):
    """Narrowest slot in the part: smallest erosion of the negative space that disconnects it."""
    neg = box(*g.buffer(60).bounds).difference(g)
    for gap in [x / 2 for x in range(2, 60)]:
        if len(polys(neg.buffer(-gap / 2))) != len(polys(neg)):
            return gap
    return None


def main():
    OUT.mkdir(exist_ok=True)
    groups, scale, (w, h) = to_mm(build())
    write_dxf(groups, OUT / "masmax_logo_cnc.dxf", (w, h))
    write_svg(groups, OUT / "masmax_logo_cnc.svg", filled=False, size=(w, h))
    write_svg(groups, OUT / "masmax_logo_preview.svg", filled=True, size=(w, h))
    # side-by-side colour options for the frame
    global FRAME_COLOUR
    chosen = FRAME_COLOUR
    for c in ("blue", "orange"):
        FRAME_COLOUR = c
        write_svg(groups, OUT / f"masmax_logo_preview_frame_{c}.svg", filled=True, size=(w, h))
    FRAME_COLOUR = chosen
    print(f"design size: {w:.1f} x {h:.1f} mm, title letters {TITLE_HEIGHT_MM:.0f} mm tall (scale {scale:.4f} mm/px)")
    for k, g in groups.items():
        b = g.bounds
        print(f"  {k:14s} pieces={len(polys(g)):3d}  area={g.area/100:8.1f} cm2  "
              f"bbox={b[2]-b[0]:.1f} x {b[3]-b[1]:.1f} mm  narrowest gap≈{min_gap(g)} mm")


if __name__ == "__main__":
    main()
