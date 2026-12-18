#!/usr/bin/env python3
"""Make out/masmax_layout_4x4.pdf: the assembled logo inside a 4 x 4 ft (1220 x 1220 mm) area,
then how every part is cut from one 4 x 4 ft ACM board in a single colour."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MPath
from shapely import affinity

import nest
from generate_logo import AREA_H, AREA_W, LOGO_COLOUR, OUT, SIDE_MARGIN, build, polys, to_mm

SHEET_W, SHEET_H = 1220.0, 1220.0   # 4 x 4 ft
EDGE = 10.0                          # clamp / trim margin at sheet edge
GAP = 10.0                           # space between parts (3 mm bit + safety)
COLOURS = {"EMBLEM": LOGO_COLOUR, "TITLE": LOGO_COLOUR, "TAGLINE": LOGO_COLOUR}


def draw_geom(ax, g, colour):
    """Filled outline with its holes."""
    for poly in polys(g):
        verts, codes = [], []
        for ring in [poly.exterior, *poly.interiors]:
            c = [(x, SHEET_H - y) for x, y in ring.coords]
            verts += c
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts, codes), facecolor=colour, edgecolor="#333", lw=0.2))


def draw_sheet(ax, placed, title, edge=True):
    ax.add_patch(Rectangle((0, 0), SHEET_W, SHEET_H, facecolor="#F4F4F4", edgecolor="black", lw=1.2))
    if edge:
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
    ax.text(SHEET_W / 2, -95, f"{SHEET_W:.0f} mm (4 ft)", ha="center", fontsize=8)
    ax.annotate("", (-50, 0), (-50, SHEET_H), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text(-95, SHEET_H / 2, f"{SHEET_H:.0f} mm (4 ft)", va="center", rotation=90, fontsize=8)
    ax.set_title(title, fontsize=11, fontweight="bold", loc="left")


def usage(placed, kinds=None):
    return sum(g.area for n, g in placed if kinds is None or n in kinds)


def page(pdf, placed, title, notes, edge=True, extra=None):
    fig = plt.figure(figsize=(8.27, 11.69))  # A4 portrait
    ax = fig.add_axes([0.03, 0.03, 0.58, 0.92])
    draw_sheet(ax, placed, title, edge)
    if extra:
        extra(ax)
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


def main():
    groups, _, (W, H) = to_mm(build())
    sheet = SHEET_W * SHEET_H
    m2 = lambda a: f"{a / 1e6:.2f} m²"
    common = [
        "LOGO SIZE (NO FRAME)",
        f"  {W:.0f} × {H:.0f} mm assembled",
        f"  \"mas -max\" letters {size(groups['TITLE'])[1]:.0f} mm tall",
        "",
        "BOARD",
        "  One Alucobond board, 4 × 4 ft =",
        "  1220 × 1220 mm, single colour",
        f"  {EDGE:.0f} mm edge margin (dashed line)",
        "",
    ]
    out = OUT / "masmax_layout_4x4.pdf"
    with PdfPages(out) as pdf:
        # ---- page 1: assembled logo centred in the 4 x 4 ft area
        ox, oy = (AREA_W - W) / 2, (AREA_H - H) / 2
        assembled = [(k, affinity.translate(g, ox, oy)) for k, g in groups.items()]

        def margins(ax):
            y = AREA_H / 2
            for x0, x1 in ((0, ox), (ox + W, AREA_W)):
                ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=0.7, color="#C00"))
                ax.text((x0 + x1) / 2, y + 20, f"{x1 - x0:.0f} mm", ha="center", fontsize=7, color="#C00")
            ax.annotate("", (ox, AREA_H + 25), (ox + W, AREA_H + 25), arrowprops=dict(arrowstyle="<->", lw=0.7))
            ax.text(AREA_W / 2, AREA_H + 40, f"logo {W:.0f} mm", ha="center", fontsize=7)

        page(pdf, assembled, "Assembled logo in a 4 × 4 ft area", [
            "AREA",
            f"  4 × 4 ft = {AREA_W:.0f} × {AREA_H:.0f} mm",
            "",
            "LOGO (NO FRAME)",
            f"  {W:.0f} × {H:.0f} mm",
            f"  \"mas -max\" letters {size(groups['TITLE'])[1]:.0f} mm tall",
            "",
            "CLEAR SPACE",
            f"  Left and right  {ox:.0f} mm each",
            f"  (at least {SIDE_MARGIN:.0f} mm required)",
            f"  Top and bottom  {oy:.0f} mm",
            "",
            "  The height (4 ft) is what limits",
            "  the size: a wider logo would be",
            "  taller than 1220 mm.",
        ], edge=False, extra=margins)
        # ---- page 2: every part packed tightly on one board
        placed = [(layer, g) for layer, g in nest.nested_parts()]
        nest.write_dxf(placed, OUT / "masmax_logo_cnc_nested.dxf")
        strip = max(g.bounds[3] for _, g in placed) + nest.EDGE
        used = usage(placed)
        count = lambda layer: sum(len(polys(g)) for l, g in placed if l == layer)

        def strip_line(ax):
            ax.plot([0, SHEET_W], [SHEET_H - strip] * 2, color="#C00", lw=0.8, ls="--")
            ax.text(SHEET_W / 2, SHEET_H - strip - 45, f"used strip {SHEET_W:.0f} × {strip:.0f} mm",
                    ha="center", fontsize=7, color="#C00")
            ax.text(SHEET_W / 2, (SHEET_H - strip) / 2, f"FREE OFFCUT\n{SHEET_W:.0f} × {SHEET_H - strip:.0f} mm",
                    ha="center", va="center", fontsize=9, color="#888")

        page(pdf, placed, "Cutting: all parts packed on one 4 × 4 ft board", common + [
            "ON THIS BOARD",
            f"  Eagle emblem   {count('EMBLEM')} pieces",
            f"  \"mas -max\"     {count('TITLE')} pieces",
            f"  Tagline        {count('TAGLINE')} pieces",
            f"  {nest.GAP:.0f} mm gap between parts (3 mm bit)",
            "  Parts are turned to pack tightly;",
            "  file: masmax_logo_cnc_nested.dxf",
            "",
            "MATERIAL",
            f"  Used strip  {SHEET_W:.0f} × {strip:.0f} mm",
            f"     = {100 * strip / SHEET_H:.0f}% of the board",
            f"  Metal in parts {m2(used)}",
            f"  Free offcut {SHEET_W:.0f} × {SHEET_H - strip:.0f} mm",
            "  in one piece, for other jobs.",
            "",
            "  The strip cannot be shorter: the",
            "  largest part (left half of the",
            "  eagle) is 392 mm even laid flat.",
        ], extra=strip_line)
    print(f"wrote {out}  (logo {W:.0f} x {H:.0f} mm, all parts on one board)")


if __name__ == "__main__":
    main()
