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
from shapely.geometry import MultiPolygon, box

from generate_logo import (BLACK, BLUE, FRAME_BAR, FRAME_COLOUR, FRAME_PIECES, ORANGE, OUT, PANEL_W,
                           build, frame_fill, polys, to_mm)

SHEET_W, SHEET_H = 1220.0, 2440.0   # 4 x 8 ft
EDGE = 10.0                          # clamp / trim margin at sheet edge
GAP = 10.0                           # space between parts (3 mm bit + safety)
COLOURS = {"ORANGE_EMBLEM": ORANGE, "BLUE_TITLE": BLUE, "BLACK_TAGLINE": BLACK, "FRAME": frame_fill()}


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


def frame_pairs(frame, W, H, k):
    """Split the frame into its 4 quarters (each with its corner arc) and fit them together in
    two interlocking pairs: an L-shaped quarter tucks into the corner of the opposite one."""
    quads = {}
    for name, (x0, y0) in {"TL": (0, 0), "TR": (W / 2, 0), "BL": (0, H / 2), "BR": (W / 2, H / 2)}.items():
        q = box(x0, y0, x0 + W / 2, y0 + H / 2)
        quads[name] = affinity.translate(
            MultiPolygon([p for p in polys(frame) if q.contains(p.representative_point())]), -x0, -y0)
    d = FRAME_BAR * k + GAP
    while True:
        a = quads["TL"].union(affinity.translate(quads["BR"], d, d))
        b = quads["TR"].union(affinity.translate(quads["BL"], -d, d))
        ok = (quads["TL"].distance(affinity.translate(quads["BR"], d, d)) >= GAP and
              quads["TR"].distance(affinity.translate(quads["BL"], -d, d)) >= GAP)
        if ok:
            return [("FRAME", a), ("FRAME", b)]
        d += 5


def main():
    groups, _, (W, H) = to_mm(build())
    k = W / PANEL_W
    sheet = SHEET_W * SHEET_H
    m2 = lambda a: f"{a / 1e6:.2f} m²"
    pct = lambda a: f"{100 * a / sheet:.0f}%"
    out = OUT / "masmax_sheet_layout_4x8.pdf"
    common = [
        "LOGO SIZE",
        f"  {W:.0f} × {H:.0f} mm assembled",
        f"  \"mas -max\" letters {size(groups['BLUE_TITLE'])[1]:.0f} mm tall",
        "",
        "SHEETS",
        "  Alucobond 4 × 8 ft = 1220 × 2440 mm",
        f"  {EDGE:.0f} mm edge margin (dashed line),",
        f"  {GAP:.0f} mm min. gap between parts",
        "",
    ]
    with PdfPages(out) as pdf:
        # ---- sheet 1: blue frame + title
        if FRAME_PIECES == 1:
            # the title sits inside the frame, in its assembled place
            placed = [(n, affinity.translate(groups[n], EDGE, EDGE)) for n in ("FRAME", "BLUE_TITLE")]
            assert W <= SHEET_W - 2 * EDGE and H <= SHEET_H - 2 * EDGE, "frame does not fit the sheet"
            frame_notes = [
                f"  Frame in one piece, {W:.0f} × {H:.0f} mm,",
                "  plus 4 curved corner bars.",
                "  \"mas -max\" (7 pieces) is cut from",
                "  inside the frame.",
            ]
            left = SHEET_H - 2 * EDGE - H - GAP
            frame_notes += ["", "OFFCUT LEFT", f"  {SHEET_W - 2 * EDGE:.0f} × {left:.0f} mm at the bottom,",
                            "  plus the inside of the frame."]
        else:
            pairs = frame_pairs(groups["FRAME"], W, H, k)
            placed, y = [], EDGE
            for name, g in pairs:
                placed.append((name, at(g, EDGE, y)))
                y += size(g)[1] + GAP
            pair_w = max(size(g)[0] for _, g in pairs)
            title = affinity.rotate(groups["BLUE_TITLE"], 90, origin="centroid")
            tx = EDGE + pair_w + GAP + 40
            placed.append(("BLUE_TITLE", at(title, tx, EDGE + 40)))
            assert y - GAP <= SHEET_H - EDGE and tx + size(title)[0] <= SHEET_W - EDGE, "blue parts do not fit"
            frame_notes = [
                "  Frame in 4 quarters, each with its",
                "  curved corner bar (8 pieces). The",
                "  quarters fit together in 2 pairs.",
                "  \"mas -max\" title, turned on its side.",
                "",
                "JOINING THE FRAME",
                "  The quarters meet at the middle of",
                "  each side. Back each joint with a",
                "  strip of ACM or aluminium.",
            ]
        used = usage(placed)
        page(pdf, placed, f"Sheet 1 of 3 – {FRAME_COLOUR} ACM: frame + \"mas -max\"", common + [
            "ON THIS SHEET",
            *frame_notes,
            "",
            f"  Metal in parts {m2(used)} ({pct(used)})",
        ])
        # ---- sheet 2: orange emblem
        emblem = at(groups["ORANGE_EMBLEM"], EDGE, EDGE)
        ew, eh = size(emblem)
        used = emblem.area
        page(pdf, [("ORANGE_EMBLEM", emblem)], "Sheet 2 of 3 – orange ACM: eagle emblem", common + [
            "ON THIS SHEET",
            f"  Eagle emblem {ew:.0f} × {eh:.0f} mm,",
            f"  {len(polys(emblem))} pieces, laid out as assembled",
            "  (the CNC software can nest them",
            "  tighter).",
            "",
            f"  Metal in parts {m2(used)} ({pct(used)})",
            "",
            "OFFCUTS LEFT",
            f"  Right strip {SHEET_W - 2 * EDGE - ew - GAP:.0f} × {SHEET_H - 2 * EDGE:.0f} mm",
            f"  Bottom      {ew:.0f} × {SHEET_H - 2 * EDGE - eh - GAP:.0f} mm",
        ])
        # ---- sheet 3: black tagline
        tag = at(groups["BLACK_TAGLINE"], EDGE, EDGE)
        gw, gh = size(tag)
        page(pdf, [("BLACK_TAGLINE", tag)], "Sheet 3 of 3 – black ACM: tagline", common + [
            "ON THIS SHEET",
            f"  \"BOOLEAN ROBOTICS\" {gw:.0f} × {gh:.0f} mm,",
            f"  {len(polys(tag))} pieces",
            "",
            "  Only a strip of about",
            f"  {gw + 2 * EDGE:.0f} × {gh + 2 * EDGE:.0f} mm is needed: use an",
            "  offcut or a part sheet if you can,",
            "  or black vinyl instead of ACM.",
        ])
    print(f"wrote {out}  (logo {W:.0f} x {H:.0f} mm on 3 sheets)")


if __name__ == "__main__":
    main()
