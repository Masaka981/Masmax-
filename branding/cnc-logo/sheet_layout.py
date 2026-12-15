#!/usr/bin/env python3
"""Make out/masmax_sheet_layout_4x8.pdf: how the logo parts sit on a 4 x 8 ft (1220 x 2440 mm) ACM sheet."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MPath
from shapely import affinity
from shapely.geometry import box

from generate_logo import BLACK, BLUE, ORANGE, OUT, PANEL_H, PANEL_W, build, polys, to_mm

SHEET_W, SHEET_H = 1220.0, 2440.0   # 4 x 8 ft
EDGE = 10.0                          # clamp / trim margin at sheet edge
GAP = 10.0                           # space between parts (3 mm bit + safety)
PANEL_FILL = "#C9CED6"
COLOURS = {"ORANGE_EMBLEM": ORANGE, "BLUE_TITLE": BLUE, "BLACK_TAGLINE": BLACK}


def parts():
    """Each part moved to start at (0, 0), y-down mm."""
    groups, _, _ = to_mm(build())
    out = {"PANEL": box(0, 0, PANEL_W, PANEL_H)}
    for k, g in groups.items():
        minx, miny, _, _ = g.bounds
        out[k] = affinity.translate(g, -minx, -miny)
    return out


def size(g):
    a, b, c, d = g.bounds
    return c - a, d - b


def one_set(p, x, y):
    """Place one complete logo set in a column starting at (x, y); return placed parts and next y."""
    placed = [("PANEL", affinity.translate(p["PANEL"], x, y))]
    y += PANEL_H + GAP
    placed.append(("ORANGE_EMBLEM", affinity.translate(p["ORANGE_EMBLEM"], x, y)))
    ew, eh = size(p["ORANGE_EMBLEM"])
    # the two text strips sit beside / below the emblem
    tw, th = size(p["BLUE_TITLE"])
    gw, gh = size(p["BLACK_TAGLINE"])
    y_after = y + eh + GAP
    placed.append(("BLUE_TITLE", affinity.translate(p["BLUE_TITLE"], x, y_after)))
    placed.append(("BLACK_TAGLINE", affinity.translate(p["BLACK_TAGLINE"], x, y_after + th + GAP)))
    return placed, y_after + th + GAP + gh + GAP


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
        if name == "PANEL":
            a, b, c, d = g.bounds
            ax.add_patch(Rectangle((a, SHEET_H - d), c - a, d - b, facecolor=PANEL_FILL, edgecolor="#333", lw=0.6))
            ax.text((a + c) / 2, SHEET_H - (b + d) / 2, "BACKING PANEL\n500 × 600 mm",
                    ha="center", va="center", fontsize=6.5, color="#333")
        else:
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


def main():
    p = parts()
    sheet = SHEET_W * SHEET_H
    ew, eh = size(p["ORANGE_EMBLEM"])
    tw, th = size(p["BLUE_TITLE"])
    gw, gh = size(p["BLACK_TAGLINE"])

    # page 1 - one set, top-left corner
    one, y_end = one_set(p, EDGE, EDGE)
    one_bbox_h = y_end - GAP - EDGE
    used_bbox = PANEL_W * one_bbox_h
    left_w, left_h = SHEET_W - 2 * EDGE - PANEL_W - GAP, SHEET_H - 2 * EDGE - one_bbox_h - GAP

    # page 2 - as many full sets as fit (2 columns x N rows)
    many, cols = [], 0
    x = EDGE
    while x + PANEL_W <= SHEET_W - EDGE:
        y = EDGE
        while True:
            trial, y2 = one_set(p, x, y)
            if y2 - GAP > SHEET_H - EDGE:
                break
            many += trial
            y = y2
        cols += 1
        x += PANEL_W + GAP
    sets = sum(1 for n, _ in many if n == "PANEL")

    m2 = lambda a: f"{a / 1e6:.3f} m²"
    common = [
        "PARTS PER LOGO SET",
        f"  Backing panel        {PANEL_W:.0f} × {PANEL_H:.0f} mm",
        f"  Orange eagle emblem  {ew:.0f} × {eh:.0f} mm (14 pcs)",
        f"  Blue \"mas -max\"      {tw:.0f} × {th:.0f} mm (7 pcs)",
        f"  Black tagline        {gw:.0f} × {gh:.0f} mm (28 pcs)",
        "",
        "SHEET",
        "  Alucobond 4 × 8 ft = 1220 × 2440 mm",
        f"  Area {m2(sheet)}",
        f"  {EDGE:.0f} mm edge margin (dashed line),",
        f"  {GAP:.0f} mm gap between parts",
        "",
    ]
    out = OUT / "masmax_sheet_layout_4x8.pdf"
    with PdfPages(out) as pdf:
        page(pdf, one, "Sheet 1 – one logo set on a 4 × 8 ft sheet", common + [
            "SPACE USED (1 SET)",
            f"  Area taken by the set  500 × {one_bbox_h:.0f} mm",
            f"     = {m2(used_bbox)}  ({100 * used_bbox / sheet:.0f}% of sheet)",
            f"  Actual metal in parts  {m2(usage(one))}",
            f"     ({100 * usage(one) / sheet:.0f}% of sheet)",
            "",
            "OFFCUTS LEFT FOR OTHER JOBS",
            f"  Right strip  {left_w:.0f} × {SHEET_H - 2 * EDGE:.0f} mm",
            f"  Bottom       {PANEL_W:.0f} × {left_h:.0f} mm",
            "",
            "NOTE ON COLOURS",
            "  If all parts come from one sheet,",
            "  the emblem and text must be painted",
            "  or wrapped in vinyl afterwards.",
            "  With coloured sheets: cut the emblem",
            "  from orange ACM, the title from blue,",
            "  the tagline from black (or use vinyl),",
            "  and the panel from white/silver ACM.",
        ])
        page(pdf, many, f"Sheet 2 – maximum: {sets} logo sets per 4 × 8 ft sheet", common + [
            f"FULL NESTING ({cols} columns)",
            f"  Complete sets per sheet:  {sets}",
            f"  Metal in parts  {m2(usage(many))}",
            f"     ({100 * usage(many) / sheet:.0f}% of sheet)",
            f"  Backing panels  {100 * usage(many, {'PANEL'}) / sheet:.0f}% of sheet",
            "",
            "  Free strip on the right side:",
            f"  {SHEET_W - EDGE - (EDGE + cols * PANEL_W + (cols - 1) * GAP) - GAP:.0f}"
            f" × {SHEET_H - 2 * EDGE:.0f} mm",
            "",
            "Layout is for planning only;",
            "final nesting is done in the CNC",
            "software with the DXF file.",
        ])
    print(f"wrote {out}  (sets per sheet: {sets}, one-set height {one_bbox_h:.0f} mm)")


if __name__ == "__main__":
    main()
