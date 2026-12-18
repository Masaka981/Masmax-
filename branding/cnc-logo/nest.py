#!/usr/bin/env python3
"""Pack every logo part as tightly as possible on one board, to use the least material.

Each part is first turned so its smallest bounding rectangle lines up with the board (long
bars lie flat), then parts are placed one by one, biggest first, in the position that keeps
the used strip at the top of the board as short as possible (a "bottom-left" strip packer
with true-shape collision checks). Letters may be turned too: orientation does not matter
for cutting.

Writes out/masmax_logo_cnc_nested.dxf: the parts in their cutting positions on the board.
"""
import math

import ezdxf
from shapely import affinity
from shapely.prepared import prep
from shapely.ops import unary_union

from generate_logo import OUT, build, polys, to_mm

BOARD_W, BOARD_H = 1220.0, 1220.0   # 4 x 4 ft
EDGE = 10.0        # mm clear at the board edge (clamping / trim)
GAP = 6.0          # mm between parts: a 3 mm bit plus a 3 mm web
STEP = 4.0         # mm search grid


def aligned(p):
    """Rotate p so the long side of its minimum rotated rectangle is horizontal."""
    rect = list(p.minimum_rotated_rectangle.exterior.coords)
    (x0, y0), (x1, y1), (x2, y2) = rect[0], rect[1], rect[2]
    if math.hypot(x1 - x0, y1 - y0) < math.hypot(x2 - x1, y2 - y1):
        (x0, y0), (x1, y1) = (x1, y1), (x2, y2)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    return affinity.rotate(p, -ang, origin="centroid")


def flattest(p, n=2):
    """The n rotation angles (1 degree steps) that make p's bounding box the least tall."""
    hs = []
    for a in range(0, 180):
        b = affinity.rotate(p, a, origin="centroid").bounds
        hs.append((b[3] - b[1], a))
    return [a for _, a in sorted(hs)[:n]]


def orientations(p):
    base = aligned(p)
    cands = [affinity.rotate(base, a, origin="centroid") for a in (0, 90, 180, 270)]
    for a in flattest(p):
        g = affinity.rotate(p, a, origin="centroid")
        cands += [g, affinity.rotate(g, 180, origin="centroid")]
    out = []
    for g in cands:
        if not any(g.symmetric_difference(affinity.translate(o, *offset(o, g))).area < 1 for o in out):
            out.append(g)
    return out


def offset(a, b):
    """Translation that moves a onto b's bounding-box corner (for duplicate checks)."""
    return b.bounds[0] - a.bounds[0], b.bounds[1] - a.bounds[1]


def at(g, x, y):
    a, b, _, _ = g.bounds
    return affinity.translate(g, x - a, y - b)


def min_height(p):
    a = flattest(p, 1)[0]
    b = affinity.rotate(p, a, origin="centroid").bounds
    return b[3] - b[1]


ORDERS = {  # different packing orders; the shortest result is kept
    "area": lambda p: -p.area,
    "height": lambda p: -min_height(p),
}


def nest(pieces):
    """pieces: list of (layer, polygon). Tries each packing order and returns the placement
    (list of (layer, placed polygon), y-down mm) with the shortest used strip."""
    best = None
    for name, key in ORDERS.items():
        placed = nest_order(sorted(pieces, key=lambda t: key(t[1])))
        h = max(g.bounds[3] for _, g in placed)
        print(f"  order by {name:6s}: strip {h + EDGE:.0f} mm")
        if best is None or h < best[0]:
            best = (h, placed)
    return best[1]


def nest_order(order):
    placed, blocked = [], None
    xmax, ymax = BOARD_W - EDGE, BOARD_H - EDGE
    for layer, p in order:
        best = None
        for g in orientations(p):
            w = g.bounds[2] - g.bounds[0]
            h = g.bounds[3] - g.bounds[1]
            x = EDGE
            while x + w <= xmax + 1e-6:
                y = EDGE
                while y + h <= ymax + 1e-6:
                    if best is not None and y + h >= best[0][0]:
                        break
                    cand = at(g, x, y)
                    if blocked is None or not blocked.intersects(cand):
                        score = (y + h, x)
                        if best is None or score < best[0]:
                            best = (score, cand)
                        break
                    y += STEP
                x += STEP
        if best is None:
            raise RuntimeError("parts do not fit on the board")
        placed.append((layer, best[1]))
        blocked = prep(unary_union([q.buffer(GAP, join_style="mitre") for _, q in placed]))
    return placed


def write_dxf(placed, path):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$MEASUREMENT"] = 1
    for name, c in {"EMBLEM": 1, "TITLE": 2, "TAGLINE": 3, "BOARD": 8}.items():
        doc.layers.add(name, color=c)
    msp = doc.modelspace()
    flip = lambda pts: [(x, BOARD_H - y) for x, y in pts]  # DXF is y-up
    for layer, g in placed:
        for p in polys(g):
            for ring in [p.exterior, *p.interiors]:
                msp.add_lwpolyline(flip(list(ring.coords)[:-1]), close=True, dxfattribs={"layer": layer})
    msp.add_lwpolyline([(0, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H)], close=True,
                       dxfattribs={"layer": "BOARD"})
    doc.saveas(path)


def nested_parts():
    groups, _, _ = to_mm(build())
    pieces = [(layer, p) for layer, g in groups.items() for p in polys(g)]
    return nest(pieces)


def main():
    placed = nested_parts()
    used_h = max(g.bounds[3] for _, g in placed) + EDGE
    write_dxf(placed, OUT / "masmax_logo_cnc_nested.dxf")
    print(f"{len(placed)} parts nested in a {BOARD_W:.0f} x {used_h:.0f} mm strip "
          f"(offcut {BOARD_W:.0f} x {BOARD_H - used_h:.0f} mm)")


if __name__ == "__main__":
    main()
