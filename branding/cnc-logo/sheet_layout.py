#!/usr/bin/env python3
"""Make out/masmax_sheet_layout_4x8.pdf: how the logo parts are nested on 4 x 8 ft (1220 x 2440 mm)
ACM sheets, one sheet per colour."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MPath
from shapely import affinity

from generate_logo import BLACK, BLUE, ORANGE, OUT, build, polys, to_mm

SHEET_W, SHEET_H = 1220.0, 2440.0   # 4 x 8 ft
EDGE = 10.0                          # clamp / trim margin at sheet edge
GAP = 10.0                           # space between parts (3 mm bit + safety)
COLOURS = {"ORANGE_EMBLEM": ORANGE, "BLUE_TITLE": BLUE, "BLACK_TAGLINE": BLACK}


def draw_geom(ax, g, colour):
    for poly in polys(g):
        verts, codes = [], []
        for ring in [poly.exterior, *poly.interiors]:
            c = [(x, SHEET_H - y) for x, y in ring.coords]
            verts += c
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts, codes), facecolor=colour, edgecolor="#333", lw=0.2))


def draw_sheet(ax, placed, title):
    ax.add_patch(Rectangle((0, 0), SHEET_W, SHEET_H, facecolor="#F4F4F4", edgecolor="black", lw=1.2))
    ax.add_patch(Rectangle((EDGE, EDGE), SHEET_W - 2 * EDGE, SHEET_H - 2 * EDGE, fill=False,
                           edgecolor="#999", lw=0.5, ls="--"))
    for name, g in placed:
        draw_geom(ax, g, COLOURS[name])
    ax.set_xlim(-160, SHEET_W + 60)
    ax.set_ylim(-140, SHEET_H + 60)
    ax.set_aspect("equal")
    ax.axis("off")
    # dimensions
    ax.annotate("", (0, -50), (SHEET_W, -50), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text(SHEET_W / 2, -95, "1220 mm (4 ft)", ha="center", fontsize=8)
    ax.annotate("", (-50, 0), (-50, SHEET_H), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text(-95, SHEET_H / 2, "2440 mm (8 ft)", va="center", rotation=90, fontsize=8)
    ax.set_title(title, fontsize=11, fontweight="bold", loc="left")


def usage(placed, kinds=None):
    return sum(g.area for n, g in placed if kinds is None or n in kinds)


def page(pdf, placed, title, notes):
    fig = plt.figure(figsize=(8.27, 11.69))  # A4 portrait
    ax = fig.add_axes([0.03, 0.03, 0.58, 0.92])
    draw_sheet(ax, placed, title)
    fig.text(0.63, 0.93, "\n".join(notes), va="top", fontsize=8.5, family="DejaVu Sans", linespacing=1.55)
    pdf.savefig(fig)
    plt.close(fig)


def at(g, x, y):
    """Move g so its bounding box starts at (x, y)."""
    a, b, _, _ = g.bounds
    return affinity.translate(g, x - a, y - b)


def size(g):
    a, b, c, d = g.bounds
    return c - a, d - b


SHEETS = [  # layer, colour name, what it is
    ("BLUE_TITLE", "blue", "\"mas -max\""),
    ("ORANGE_EMBLEM", "orange", "eagle emblem"),
    ("BLACK_TAGLINE", "black", "\"BOOLEAN ROBOTICS\""),
]


def main():
    groups, _, (W, H) = to_mm(build())
    sheet = SHEET_W * SHEET_H
    m2 = lambda a: f"{a / 1e6:.2f} m²"
    common = [
        "LOGO SIZE (NO FRAME)",
        f"  {W:.0f} × {H:.0f} mm assembled",
        f"  \"mas -max\" letters {size(groups['BLUE_TITLE'])[1]:.0f} mm tall",
        "",
        "SHEETS",
        "  Alucobond 4 × 8 ft = 1220 × 2440 mm",
        f"  {EDGE:.0f} mm edge margin (dashed line)",
        "",
    ]
    out = OUT / "masmax_sheet_layout_4x8.pdf"
    with PdfPages(out) as pdf:
        for i, (layer, colour, what) in enumerate(SHEETS, 1):
            g = at(groups[layer], EDGE, EDGE)
            w, h = size(g)
            assert w <= SHEET_W - 2 * EDGE and h <= SHEET_H - 2 * EDGE, f"{layer} does not fit the sheet"
            right, below = SHEET_W - 2 * EDGE - w - GAP, SHEET_H - 2 * EDGE - h - GAP
            notes = common + [
                "ON THIS SHEET",
                f"  {what}",
                f"  {w:.0f} × {h:.0f} mm, {len(polys(g))} pieces",
                f"  Metal in parts {m2(g.area)} ({100 * g.area / sheet:.0f}% of sheet)",
                "",
                "OFFCUTS LEFT",
            ]
            if right > 50:
                notes.append(f"  Right strip {right:.0f} × {SHEET_H - 2 * EDGE:.0f} mm")
            notes.append(f"  Bottom      {SHEET_W - 2 * EDGE:.0f} × {below:.0f} mm")
            if h < 200:
                notes += ["", "  Only a strip of about",
                          f"  {w + 2 * EDGE:.0f} × {h + 2 * EDGE:.0f} mm is needed: use a part",
                          "  sheet or offcut if you can."]
            page(pdf, [(layer, g)], f"Sheet {i} of {len(SHEETS)} – {colour} ACM: {what}", notes)
    print(f"wrote {out}  (logo {W:.0f} x {H:.0f} mm on {len(SHEETS)} sheets)")


if __name__ == "__main__":
    main()
