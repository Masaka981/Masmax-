"""DragonDog main board: fabrication + documentation outputs from pcb.py.

Writes out/pcb/:
  gerber/DragonDog_MainBoard-B_Cu.gbl, -B_Mask.gbs, -F_Silkscreen.gto, -Edge_Cuts.gm1, .drl (Excellon, NPTH),
  DragonDog_MainBoard_gerbers.zip
  pcb_top.png        top view: silkscreen, pads, part outlines (as assembled, without parts)
  pcb_bottom.png     bottom copper as seen from below (mirrored), the side you solder
  pcb_xray.png       top view with the bottom copper seen through the board (for checking the routing)
  tex_top.png / tex_bottom.png   textures for the 3D view (pcb_3d.py)
  BOM.csv, BOM.md, netlist.txt, drc.txt
"""
import csv
import math
import os
import pickle
import zipfile

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                     # noqa: E402
from matplotlib.textpath import TextPath                            # noqa: E402
from matplotlib.font_manager import FontProperties                  # noqa: E402
from matplotlib.patches import Circle, Rectangle, Polygon, FancyBboxPatch  # noqa: E402
from matplotlib.collections import PatchCollection                  # noqa: E402

import pcb                                                          # noqa: E402

OUT = pcb.OUT
GDIR = os.path.join(OUT, "gerber")
NAME = "DragonDog_MainBoard"
SILK_W = 0.15
FONT = FontProperties(family="DejaVu Sans", weight="bold")


# ===================================================================== silkscreen content
def text_polys(s, x, y, h, rot=0, anchor="c"):
    """Polygons (list of (N,2) arrays) of text s, cap height ~h mm, anchored at (x, y)."""
    tp = TextPath((0, 0), s, size=h / 0.73, prop=FONT)
    polys = [np.array(p) for p in tp.to_polygons() if len(p) > 2]
    if not polys:
        return []
    allp = np.vstack(polys)
    x0, y0 = allp.min(0)
    x1, y1 = allp.max(0)
    ox = {"c": (x0 + x1) / 2, "l": x0, "r": x1}[anchor]
    oy = (0 + h) / 2
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for p in polys:
        q = p - (ox, oy)
        out.append(np.c_[x + q[:, 0] * c - q[:, 1] * sn, y + q[:, 0] * sn + q[:, 1] * c])
    return out


def signed_area(p):
    return 0.5 * float(np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1]) + p[-1, 0] * p[0, 1] - p[0, 0] * p[-1, 1])


def silk_items():
    """Returns (lines [(x1,y1,x2,y2)], circles [(x,y,r)], texts [(s,x,y,h,rot,anchor)])."""
    L, C, T = [], [], []

    def rect(x0, y0, x1, y1):
        L.extend([(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)])

    for p in pcb.ONBOARD:
        x0, y0, x1, y1 = p.body_world()
        if p.kind in ("servo_hdr",):
            continue
        if p.kind == "elco":
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            C.append((cx, cy, (x1 - x0) / 2))
            pp = p.pads[0]
            T.append(("+", pp.x + (pp.x - cx) * 0.9 + (0 if abs(pp.x - cx) > 0.1 else 0), pp.y + (pp.y - cy) * 0.9 + 1.6 * (abs(pp.y - cy) < 0.1), 1.4, 0, "c"))
        elif p.kind == "link":
            a, b = p.pads
            L.append((a.x, a.y + 1.1, b.x, b.y - 1.1))
        elif p.kind == "res_v":
            pd = p.pads[0]
            C.append((pd.x, pd.y, 1.45))
        elif p.kind == "diode_v":                          # standing diode: body over the cathode + bar
            pd = p.pads[0]
            C.append((pd.x, pd.y, 1.45))
            q = p.pads[1]
            dx, dy = pd.x - q.x, pd.y - q.y
            n = math.hypot(dx, dy)
            dx, dy = dx / n, dy / n
            bx, by = pd.x + 1.9 * dx, pd.y + 1.9 * dy
            L.append((bx - 1.1 * dy, by + 1.1 * dx, bx + 1.1 * dy, by - 1.1 * dx))
        else:
            rect(x0, y0, x1, y1)
        # pin-1 mark
        if p.kind in ("nano", "pca", "dip16", "hdr4", "hdr3", "jp2x2", "term2", "term4", "ipak", "hdr2"):
            p1 = p.pads[0]
            C.append((p1.x, p1.y, 1.35 if p.kind not in ("term2", "term4") else 1.6))
    # servo header frames + labels
    for c in range(16):
        prt = pcb.BY_REF[f"J{10 + c}"]
        xs = [pd.x for pd in prt.pads]
        y = prt.pads[0].y
        rect(min(xs) - 1.27, y - 1.27, max(xs) + 1.27, y + 1.27)
        fn = pcb.CH_FUNC[c].replace(" abd", "a").replace(" hip", "h").replace(" knee", "k").replace("head ", "H").replace(
            "tail ", "T").replace("yaw", "y").replace("pitch", "p").replace("U/D", "ud").replace("L/R", "lr")
        if c < 8:
            T.append((f"{c} {fn}", 91.5, y, 0.85, 0, "c"))
        else:
            T.append((f"{c} {fn}", 14.3, y, 0.85, 0, "c"))
    for u, lab in ((pcb.U_FS, "S"), (pcb.U_FV, "+"), (pcb.U_FG, "-")):
        T.append((lab, u, pcb.vi(12) + 2.2, 1.2, 0, "c"))
    for u, lab in ((pcb.U_RS, "S"), (pcb.U_RV, "+"), (pcb.U_RG, "-")):
        T.append((lab, u, pcb.vi(6) - 2.3, 1.2, 0, "c"))
    T.append(("6V A", 97.5, pcb.vi(12) + 4.4, 1.0, 0, "c"))
    T.append(("6V B", 7.5, pcb.vi(6) - 4.4, 1.0, 0, "c"))
    # reference designators
    pos = {"U1": (78.0, 24.0), "U2": (40.6, 50.0), "RN1": (85.09, 53.0), "RN2": (21.59, 57.0), "U3": (43.04, 17.0),
           "J1": (29.5, 11.4), "J2": (13.6, 11.4), "J3": (95.5, 33.0), "J4": (9.5, 33.0), "C1": (36.3, 14.2),
           "C2": (55.6, 22.6), "C3": (25.4, 28.2), "C4": (99.3, 7.3), "C5": (85.0, 41.6), "C6": (20.0, 31.8),
           "R1": (57.5, 11.6), "R2": (52.6, 10.0), "R3": (92.0, 9.4), "R4": (94.6, 9.4), "R5": (76.3, 11.2),
           "R6": (82.6, 11.2), "R7": (25.7, pcb.vi(1)), "R8": (25.7, pcb.vi(2)), "W1": (74.6, 34.4),
           "J5": (51.3, 8.1), "JP1": (65.4, 10.5), "J6": (86.5, 8.1),
           "Q1": (76.0, 44.3), "R9": (88.6, 32.6), "R10": (72.9, 39.4), "D3": (69.4, 42.9), "J7": (64.0, 44.6)}
    for ref, (x, y) in pos.items():
        T.append((ref, x, y, 1.1, 0, "c"))
    # connector function labels
    lab = [("BAT  +   -", 29.5, 13.0, 0.9), ("BUCK IN  A+  A-  B+  B-", 13.6, 13.0, 0.9),
           ("BUCK A OUT  + -", 95.5, 30.9, 0.9), ("BUCK B OUT  - +", 9.5, 30.9, 0.9)]
    for s, x, y, h in lab:
        if h > 0:
            T.append((s, x, y, h, 0, "c"))
    T.append(("5V G RX TX", 51.3, 3.4 + 0.0, 0.85, 0, "c"))
    T.append(("EYES R L G", 86.5, 3.4, 0.85, 0, "c"))
    T.append(("LM2940-5", 43.04, 13.5, 0.9, 0, "c"))
    T.append(("PUMP", 59.6, 42.6, 0.9, 0, "c"))
    T.append(("+ 6V", 60.4, 41.6, 0.8, 0, "c"))
    T.append(("-", 61.9, 39.06, 0.9, 0, "c"))
    T.append(("PUMP DRIVER (A1)", 60.0, 36.6, 0.85, 0, "c"))
    # title block
    T.append(("DragonDog  MAIN BOARD", 64.0, 58.0, 1.45, 0, "c"))
    T.append(("MAS MAX", 64.0, 54.6, 1.6, 0, "c"))
    T.append(("rev 2  105 x 70  1 layer THT", 64.0, 51.6, 0.9, 0, "c"))
    T.append(("FRONT  >", 72.0, 68.0, 1.0, 0, "c"))
    return L, C, T


# ===================================================================== Gerber writer
class Gerber:
    def __init__(self, path, function):
        self.path = path
        self.lines = ["G04 DragonDog main board, generated by pcb_outputs.py (DragonDog project)*",
                      f"G04 #@! TF.FileFunction,{function}*", "G04 #@! TF.Part,Single*", "%FSLAX46Y46*%", "%MOMM*%", "%LPD*%"]
        self.aps = {}
        self.body = []
        self.cur = None
        self.pol = "D"

    @staticmethod
    def f(v):
        return f"{int(round(v * 1e6))}"

    def ap(self, kind, *dims):
        key = (kind,) + tuple(round(d, 4) for d in dims)
        if key not in self.aps:
            code = 10 + len(self.aps)
            self.aps[key] = code
            if kind == "C":
                self.lines.append(f"%ADD{code}C,{dims[0]:.4f}*%")
            else:
                self.lines.append(f"%ADD{code}{kind},{dims[0]:.4f}X{dims[1]:.4f}*%")
        return self.aps[key]

    def use(self, code):
        if self.cur != code:
            self.body.append(f"D{code}*")
            self.cur = code

    def polarity(self, p):
        if p != self.pol:
            self.body.append(f"%LP{p}*%")
            self.pol = p

    def flash(self, code, x, y):
        self.use(code)
        self.body.append(f"X{self.f(x)}Y{self.f(y)}D03*")

    def line(self, code, x1, y1, x2, y2):
        self.use(code)
        self.body.append(f"X{self.f(x1)}Y{self.f(y1)}D02*")
        self.body.append(f"G01X{self.f(x2)}Y{self.f(y2)}D01*")

    def region(self, pts):
        self.body.append("G36*")
        self.body.append(f"X{self.f(pts[0][0])}Y{self.f(pts[0][1])}D02*")
        for x, y in pts[1:]:
            self.body.append(f"G01X{self.f(x)}Y{self.f(y)}D01*")
        self.body.append(f"X{self.f(pts[0][0])}Y{self.f(pts[0][1])}D01*")
        self.body.append("G37*")

    def save(self):
        with open(self.path, "w") as fh:
            fh.write("\n".join(self.lines + self.body + ["M02*"]) + "\n")


def pad_flash(g, pd, grow=0.0):
    if pd.shape == "circle":
        g.flash(g.ap("C", pd.sx + 2 * grow), pd.x, pd.y)
    elif pd.shape == "rect":
        g.flash(g.ap("R", pd.sx + 2 * grow, pd.sy + 2 * grow), pd.x, pd.y)
    elif pd.shape == "oval":
        g.flash(g.ap("O", pd.sx + 2 * grow, pd.sy + 2 * grow), pd.x, pd.y)


def pour_rects(pour):
    """Merge the pour raster into rectangles: runs along v per column, equal runs of adjacent columns merged."""
    F = pcb.F
    nx = pour.shape[0]
    runs_prev, open_r, rects = {}, {}, []
    for i in range(nx + 1):
        runs = set()
        if i < nx:
            col = pour[i].astype(np.int8)
            d = np.diff(np.r_[0, col, 0])
            st, en = np.where(d == 1)[0], np.where(d == -1)[0]
            runs = set(zip(st.tolist(), en.tolist()))
        for r in list(open_r):
            if r not in runs:
                i0 = open_r.pop(r)
                rects.append((i0 * F, r[0] * F, i * F, r[1] * F))
        for r in runs:
            if r not in open_r:
                open_r[r] = i
    return rects


def write_gerbers(tracks, pour):
    os.makedirs(GDIR, exist_ok=True)
    pads = [pd for pd in pcb.PADS if pd.shape != "hole"]
    # copper (bottom)
    g = Gerber(os.path.join(GDIR, f"{NAME}-B_Cu.gbl"), "Copper,L1,Bot")
    for r in pour_rects(pour):
        x0, y0, x1, y1 = r
        g.region([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    for s in tracks:
        x1, y1, x2, y2, w = s.a
        g.line(g.ap("C", w), x1, y1, x2, y2)
    for pd in pads:
        pad_flash(g, pd)
    g.save()
    # solder mask (bottom): openings 0.1 larger than the pads
    g = Gerber(os.path.join(GDIR, f"{NAME}-B_Mask.gbs"), "Soldermask,Bot")
    for pd in pads:
        pad_flash(g, pd, 0.1)
    g.save()
    # silkscreen (top)
    L, C, T = silk_items()
    g = Gerber(os.path.join(GDIR, f"{NAME}-F_Silkscreen.gto"), "Legend,Top")
    ap = g.ap("C", SILK_W)
    for (x1, y1, x2, y2) in L:
        g.line(ap, x1, y1, x2, y2)
    for (x, y, r) in C:
        n = max(16, int(2 * math.pi * r / 0.4))
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            g.line(ap, x + r * math.cos(a0), y + r * math.sin(a0), x + r * math.cos(a1), y + r * math.sin(a1))
    for (s, x, y, h, rot, anc) in T:
        if h <= 0:
            continue
        polys = text_polys(s, x, y, h, rot, anc)
        areas = [signed_area(p) for p in polys]
        outer_sign = np.sign(sum(a for a in areas if abs(a) == max(abs(b) for b in areas)) or 1)
        # per glyph group: outers dark first, then holes clear
        for p, a in zip(polys, areas):
            if np.sign(a) == outer_sign:
                g.polarity("D")
                g.region(p.tolist())
        for p, a in zip(polys, areas):
            if np.sign(a) != outer_sign:
                g.polarity("C")
                g.region(p.tolist())
        g.polarity("D")
    g.save()
    # outline
    g = Gerber(os.path.join(GDIR, f"{NAME}-Edge_Cuts.gm1"), "Profile,NP")
    ap = g.ap("C", 0.1)
    for a, b in (((0, 0), (pcb.BW, 0)), ((pcb.BW, 0), (pcb.BW, pcb.BH)), ((pcb.BW, pcb.BH), (0, pcb.BH)), ((0, pcb.BH), (0, 0))):
        g.line(ap, a[0], a[1], b[0], b[1])
    g.save()
    # drill (Excellon, metric). Single-sided board: every hole is non-plated.
    tools = {}
    for pd in pcb.PADS:
        tools.setdefault(round(pd.drill, 2), []).append((pd.x, pd.y))
    lines = ["M48", "; DragonDog main board drill, all holes NON-PLATED (single-sided board)", "; #@! TF.FileFunction,NonPlated,1,1,NPTH",
             "FMAT,2", "METRIC,TZ"]
    for k, d in enumerate(sorted(tools), 1):
        lines.append(f"T{k}C{d:.3f}")
    lines += ["%", "G90", "G05"]
    for k, d in enumerate(sorted(tools), 1):
        lines.append(f"T{k}")
        for (x, y) in tools[d]:
            lines.append(f"X{x:.3f}Y{y:.3f}")
    lines.append("M30")
    with open(os.path.join(GDIR, f"{NAME}.drl"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(os.path.join(GDIR, "README.txt"), "w") as fh:
        fh.write(f"""DragonDog main board rev 2 - fabrication data (generated by cad/dragondog/pcb_outputs.py)

Board: 105.0 x 70.0 mm, FR-4 1.6 mm, ONE copper layer = BOTTOM (L1), 1 oz (2 oz recommended for the servo rails).
All parts are through-hole on the top side and are soldered on the bottom.
Files:
  {NAME}-B_Cu.gbl          bottom copper
  {NAME}-B_Mask.gbs        bottom solder mask (openings)
  {NAME}-F_Silkscreen.gto  top silkscreen (white)
  {NAME}-Edge_Cuts.gm1     board outline
  {NAME}.drl               Excellon drill, metric, ALL HOLES NON-PLATED
Top side: no copper; solder mask optional (fab default).
Order as a 1-layer board. Tracks: T40 (40 mil = 1.016 mm) minimum, power rails 1.2-2.4 mm; every bend is a round arc (R <= 2 mm),
no sharp corners. Minimum clearance {pcb.CLR:.2f} mm (checked >= {min(pcb.LAST_MINCLR.values()):.2f} mm), min drill 0.8 mm.
Wire link W1: a 0.6 mm tinned copper wire on the top side.
""")
    zp = os.path.join(OUT, f"{NAME}_gerbers.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(GDIR)):
            z.write(os.path.join(GDIR, fn), fn)
    return zp


# ===================================================================== plots
SCALE = 20                                        # px per mm for the raster images
GREEN, GREEN_D, SILK, TIN, COPPER = "#1f6b3a", "#17542d", "#f4f4f0", "#c9c9c4", "#d08a48"


def draw_board(ax, side, tracks, pour, title=None, show_parts=True, xray=False):
    """side 'top' (view from above) or 'bottom' (view from below, mirrored in u)."""
    mir = side == "bottom"

    def X(u):
        return pcb.BW - u if mir else u

    ax.add_patch(Rectangle((0, 0), pcb.BW, pcb.BH, fc=GREEN, ec="k", lw=0.8, zorder=0))
    if side == "bottom" or xray:
        img = np.zeros(pour.T.shape + (4,))
        cu = np.array(matplotlib.colors.to_rgb("#3d8a52" if not xray else "#4d9a62"))
        img[pour.T] = list(cu) + [1.0 if not xray else 0.55]
        ext = (pcb.BW, 0, 0, pcb.BH) if mir else (0, pcb.BW, 0, pcb.BH)
        ax.imshow(img, origin="lower", extent=ext, zorder=1, interpolation="nearest")
        tc = "#5fb072" if not xray else "#e8a060"
        for s in tracks:
            x1, y1, x2, y2, w = s.a
            ax.plot([X(x1), X(x2)], [y1, y2], color=tc, lw=w * ax._px_per_mm, solid_capstyle="round", zorder=2,
                    alpha=1.0 if not xray else 0.85)
    for pd in pcb.PADS:
        if pd.shape == "hole":
            ax.add_patch(Circle((X(pd.x), pd.y), pd.drill / 2, fc="white", ec="0.3", lw=0.6, zorder=4))
            continue
        fc = TIN if (side == "bottom" or xray) else "#3a7a4c"
        if pd.shape == "circle":
            ax.add_patch(Circle((X(pd.x), pd.y), pd.sx / 2, fc=fc, ec="none", zorder=3))
        else:
            ax.add_patch(FancyBboxPatch((X(pd.x) - pd.sx / 2 + (0.0 if pd.shape == "rect" else min(pd.sx, pd.sy) / 2),
                                         pd.y - pd.sy / 2 + (0.0 if pd.shape == "rect" else min(pd.sx, pd.sy) / 2)),
                                        pd.sx - (0 if pd.shape == "rect" else min(pd.sx, pd.sy)),
                                        pd.sy - (0 if pd.shape == "rect" else min(pd.sx, pd.sy)),
                                        boxstyle="round,pad=%f" % (0 if pd.shape == "rect" else min(pd.sx, pd.sy) / 2),
                                        fc=fc, ec="none", zorder=3))
        ax.add_patch(Circle((X(pd.x), pd.y), pd.drill / 2, fc="#111111" if side == "top" else "#222", ec="none", zorder=4))
    if side == "top":
        L, C, T = silk_items()
        lw = SILK_W * ax._px_per_mm
        for (x1, y1, x2, y2) in L:
            ax.plot([x1, x2], [y1, y2], color=SILK, lw=lw, zorder=5, solid_capstyle="round")
        for (x, y, r) in C:
            ax.add_patch(Circle((x, y), r, fill=False, ec=SILK, lw=lw, zorder=5))
        for (s, x, y, h, rot, anc) in T:
            if h <= 0:
                continue
            polys = text_polys(s, x, y, h, rot, anc)
            areas = [signed_area(p) for p in polys]
            if not polys:
                continue
            big = max(abs(a) for a in areas)
            osign = np.sign([a for a in areas if abs(a) == big][0])
            for p, a in zip(polys, areas):
                ax.add_patch(Polygon(p, closed=True, fc=SILK if np.sign(a) == osign else GREEN, ec="none", zorder=6 if np.sign(a) == osign else 7))
    ax.set_xlim(-1, pcb.BW + 1)
    ax.set_ylim(-1, pcb.BH + 1)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=13, loc="left")


def board_figure(path, side, tracks, pour, title, xray=False, dpi=200, w_in=14.0, texture=False):
    fig = plt.figure(figsize=(w_in, w_in * (pcb.BH + 2) / (pcb.BW + 2) + (0 if texture else 0.5)), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1 if texture else 0.94])
    ax._px_per_mm = (fig.get_figwidth() * 72) / (pcb.BW + 2)          # points per mm for line widths
    draw_board(ax, side, tracks, pour, None if texture else title, xray=xray)
    if texture:
        ax.set_xlim(0, pcb.BW)
        ax.set_ylim(0, pcb.BH)
        ax.set_position([0, 0, 1, 1])
        fig.set_size_inches(w_in, w_in * pcb.BH / pcb.BW)
        ax._px_per_mm = fig.get_figwidth() * 72 / pcb.BW
    fig.savefig(path, dpi=dpi, facecolor="white")
    plt.close(fig)


# ===================================================================== BOM / netlist
def bom_rows():
    groups = {}
    for p in pcb.PARTS:
        key = (p.value, p.desc.split(":")[0] if p.kind in ("servo_hdr",) else p.desc)
        if p.kind == "servo_hdr":
            key = ("1 x 3 male header 2.54", "servo connector S / V+ / GND (16 channels, see silkscreen)")
        groups.setdefault(key, []).append(p)
    rows = []
    for (val, desc), ps in groups.items():
        refs = ", ".join(sorted((p.ref for p in ps), key=lambda r: (r.rstrip("0123456789"), int("".join(ch for ch in r if ch.isdigit()) or 0))))
        prov = "; ".join(sorted(set(p.prov for p in ps if p.prov)))
        rows.append([refs, len(ps), val, desc, "off-board" if ps[0].offboard else "PCB", prov])
    extra = [["(sockets)", 1, "DIP-28 600 mil socket", "for the U2 adapter", "PCB", ""],
             ["(sockets)", 2, "1 x 15 female header 2.54", "for the Arduino Nano U1", "PCB", ""],
             ["(sockets)", 2, "jumper shunt 2.54", "on JP1 (HC-05 connected)", "PCB", ""],
             ["(hardware)", 1, "M3 x 8 + M3 nut + washer", "U3 tab to the board", "PCB", ""],
             ["F1", 1, "blade fuse 15 A + inline holder", "battery + lead, before the main switch DD-B31", "off-board",
              "added (PROV)"],
             ["(cable)", 1, "3-core 0.14 mm2, ~40 cm", "eye LEDs D1/D2 <- J6 through the yoke (doc 03: 4-core cable)", "off-board", ""],
             ["(cable)", 1, "2-core 0.5 mm2 + JST-XH 2 / Dupont plug", "J7 -> 6 V diaphragm pump (doc 13)", "off-board",
              "pump driver PROV"],
             ["(cable)", 1, "4-way Dupont cable ~15 cm", "J5 -> HC-05 on the shelf", "off-board", ""],
             ["(cable)", 4, "silicone wire 18 AWG pairs", "J1 battery, J2 -> buck inputs, buck outputs -> J3 / J4", "off-board", ""]]
    return rows + extra


def write_bom():
    rows = bom_rows()
    with open(os.path.join(OUT, "BOM.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Refs", "Qty", "Value / part", "Description", "Where", "Flag"])
        w.writerows(rows)
    md = ["| Refs | Qty | Value / part | Description | Where | Flag |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| " + " | ".join(str(x) for x in r) + " |")
    with open(os.path.join(OUT, "BOM.md"), "w") as fh:
        fh.write("\n".join(md) + "\n")
    return rows


def write_netlist():
    nets = {}
    for p in pcb.PARTS:
        for pd in p.pads:
            if pd.net and not pd.net.startswith("nc:"):
                nets.setdefault(pcb.electrical(pd.net), []).append(pd.name)
    lines = ["DragonDog main board rev 2 netlist (electrical nets; SDA2 joined to SDA by wire link W1)", ""]
    for n in sorted(nets):
        lines.append(f"{n:12s} {' '.join(sorted(nets[n]))}")
    with open(os.path.join(OUT, "netlist.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return nets


def main():
    os.makedirs(OUT, exist_ok=True)
    d = pickle.load(open(os.path.join(OUT, "route.pkl"), "rb"))
    tracks = [pcb.Shape(n, k, *a) for n, k, a in d["tracks"]]
    pcb.LAST_MINCLR = d["minclr"]
    pour = d["pour"]
    zp = write_gerbers(tracks, pour)
    board_figure(os.path.join(OUT, "pcb_top.png"), "top", tracks, pour,
                 "DragonDog main board rev 2 - TOP (parts side, silkscreen), 105 x 70 mm, view from above")
    board_figure(os.path.join(OUT, "pcb_bottom.png"), "bottom", tracks, pour,
                 "BOTTOM copper (solder side), view from below - mirrored")
    board_figure(os.path.join(OUT, "pcb_xray.png"), "top", tracks, pour,
                 "Top view with the bottom copper seen through the board (routing check)", xray=True)
    board_figure(os.path.join(OUT, "tex_top.png"), "top", tracks, pour, None, texture=True, dpi=150)
    board_figure(os.path.join(OUT, "tex_bottom.png"), "bottom", tracks, pour, None, texture=True, dpi=150)
    rows = write_bom()
    nets = write_netlist()
    with open(os.path.join(OUT, "drc.txt"), "w") as fh:
        fh.write("DRC (pcb.py): " + ("OK" if not d["errs"] else "\n".join(d["errs"])) + "\n")
        fh.write("Connectivity: " + ("OK" if not d["cerrs"] else "\n".join(d["cerrs"])) + "\n")
        fh.write("Router failures: " + (str(d["failed"]) if d["failed"] else "none") + "\n")
        fh.write("Min clearance per net (mm): " + ", ".join(f"{k} {v:.3f}" for k, v in sorted(d["minclr"].items(), key=lambda kv: kv[1])) + "\n")
    print("gerbers:", zp, "| BOM rows", len(rows), "| nets", len(nets))


if __name__ == "__main__":
    main()
