#!/usr/bin/env python3
"""Generate CNC-ready vector files of the mas-max logo for Alucobond (ACM) routing.

Outputs (in ./out):
  masmax_logo_cnc.dxf      - closed polylines in mm, one layer per part
  masmax_logo_cnc.svg      - same geometry, cut lines only (stroke, no fill), mm units
  masmax_logo_preview.svg  - filled colour preview, mm units
  masmax_logo_preview.png  - raster preview

Geometry is drawn on a 720 px reference grid traced from the original artwork,
then scaled to millimetres so the whole design fits inside 500 x 600 mm.
"""
from pathlib import Path

import ezdxf
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path as MplPath
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

# ---------------------------------------------------------------- settings
AREA_W, AREA_H = 1220.0, 1220.0   # mm, the logo must fit inside 4 ft x 4 ft
SIDE_MARGIN = 80.0                # mm, minimum clear space left and right
BAR = 22.0                        # px, stroke width of emblem bars
MIN_GAP_MM = 4.0                  # warn if gaps narrower than this (router bit)
CX = 360.0                        # px, mirror axis
OUT = Path(__file__).resolve().parent / "out"
FONTS = Path(__file__).resolve().parent / "fonts"
TITLE_FONT = "Orbitron-SemiBold.ttf"    # SIL OFL, see fonts/
TAGLINE_FONT = "Orbitron-SemiBold.ttf"  # SIL OFL, see fonts/


TAGLINE_LINES = ["Boolean robotics"]

ORANGE = "#E8501E"
BLUE = "#1EB4DC"
BLACK = "#1A1A1A"
LOGO_COLOUR = ORANGE   # every part is cut from one board of this colour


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
    return {"EMBLEM": emblem(), "TITLE": title, "TAGLINE": tagline}


# ---------------------------------------------------------------- output
def to_mm(groups):
    """Scale the px design to millimetres as large as fits the area (with the side margins),
    top-left at (0, 0)."""
    minx, miny, maxx, maxy = unary_union(list(groups.values())).bounds
    s = min((AREA_W - 2 * SIDE_MARGIN) / (maxx - minx), AREA_H / (maxy - miny))
    out = {}
    for k, g in groups.items():
        g = affinity.translate(g, -minx, -miny)
        out[k] = affinity.scale(g, s, s, origin=(0, 0)).simplify(0.02)  # y-down mm (SVG space)
    return out, s, ((maxx - minx) * s, (maxy - miny) * s)


def polys(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def svg_path(g):
    d = []
    for p in polys(g):
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.coords)
            d.append("M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in c) + " Z")
    return " ".join(d)


def write_svg(groups, path, filled, size):
    W, H = size
    colours = {k: LOGO_COLOUR for k in groups}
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
    aci = {"EMBLEM": 1, "TITLE": 2, "TAGLINE": 3}  # distinct screen colours only, so parts are easy to tell apart
    for name, c in aci.items():
        doc.layers.add(name, color=c)
    msp = doc.modelspace()
    flip = lambda pts: [(x, H - y) for x, y in pts]  # DXF is y-up
    for k, g in groups.items():
        for p in polys(g):
            for ring in [p.exterior, *p.interiors]:
                msp.add_lwpolyline(flip(list(ring.coords)[:-1]), close=True, dxfattribs={"layer": k})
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
    tb = groups["TITLE"].bounds
    print(f"design size: {w:.1f} x {h:.1f} mm, title letters {tb[3] - tb[1]:.1f} mm tall (scale {scale:.4f} mm/px)")
    for k, g in groups.items():
        b = g.bounds
        print(f"  {k:14s} pieces={len(polys(g)):3d}  area={g.area/100:8.1f} cm2  "
              f"bbox={b[2]-b[0]:.1f} x {b[3]-b[1]:.1f} mm  narrowest gap≈{min_gap(g)} mm")


if __name__ == "__main__":
    main()
