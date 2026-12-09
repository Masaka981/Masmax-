"""Drawing engine: hidden-line projection of CAD shapes and ISO-style sheet furniture (border, title block,
dimensions, balloons, tables).  First-angle projection (ISO 128 / ISO 5456-2 method E)."""
import math, datetime
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon as MPoly
from matplotlib.collections import LineCollection
import cadquery as cq
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape, HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.BRepMesh import BRepMesh_IncrementalMesh

SHEETS = {"A3": (420.0, 297.0), "A2": (594.0, 420.0)}
PROJECT = "DIY 4x8 CNC Router (1450 x 2700 bed)"
DESIGNER = "Design: J. Masaka / CAD: generated"
REV = "A"
DATE = datetime.date(2026, 12, 9).isoformat()
TOL = "Linear ±0.2 unless stated; angles ±0.5°; holes +0.2/0; sheet metal bends ±0.5. Remove burrs, break edges 0.3."
LW_VIS, LW_THIN, LW_HID = 0.7, 0.35, 0.3

VIEWS = {  # name: (normal toward viewer, screen x direction)
    "front": ((0, -1, 0), (1, 0, 0)), "top": ((0, 0, 1), (1, 0, 0)), "left": ((-1, 0, 0), (0, -1, 0)),
    "right": ((1, 0, 0), (0, 1, 0)), "rear": ((0, 1, 0), (-1, 0, 0)), "bottom": ((0, 0, -1), (1, 0, 0)),
    "iso": ((1, -1, 1), (1, 1, 0)), "iso2": ((-1, -1, 1), (1, -1, 0)), "isoback": ((1, 1, 1), (-1, 1, 0)),
}

def _ax2(view):
    n, xd = VIEWS[view] if isinstance(view, str) else view
    return gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*n), gp_Dir(*xd))

def to2d(view, p):
    """Project a 3D point onto the view plane (same convention as HLR)."""
    n, xd = VIEWS[view] if isinstance(view, str) else view
    n = np.array(n, float); n /= np.linalg.norm(n); xd = np.array(xd, float); xd /= np.linalg.norm(xd)
    yd = np.cross(n, xd)
    p = np.asarray(p, float)
    return float(p @ xd), float(p @ yd)

def _edges_to_lines(shape, ndisc=16):
    lines = []
    if shape is None or shape.IsNull(): return lines
    for e in cq.Shape.cast(shape).Edges():
        try:
            if e.geomType() == "LINE":
                a, b = e.startPoint(), e.endPoint(); lines.append([(a.x, a.y), (b.x, b.y)])
            else:
                L = e.Length(); n = max(4, min(64, int(L / 3) + 4))
                pts = e.positions(np.linspace(0, 1, n)); lines.append([(p.x, p.y) for p in pts])
        except Exception:
            pass
    return lines

def project(shape, view, hidden=True, poly=False):
    """Hidden-line projection. Returns (visible_lines, hidden_lines) in view-plane mm."""
    s = shape.wrapped if hasattr(shape, "wrapped") else shape
    proj = HLRAlgo_Projector(_ax2(view))
    if poly:
        BRepMesh_IncrementalMesh(s, 1.0, False, 0.5, True)
        algo = HLRBRep_PolyAlgo(); algo.Load(s); algo.Projector(proj); algo.Update()
        h = HLRBRep_PolyHLRToShape(); h.Update(algo)
        vis = _edges_to_lines(h.VCompound()) + _edges_to_lines(h.OutLineVCompound())
        hid = (_edges_to_lines(h.HCompound()) if hidden else [])
        return vis, hid
    algo = HLRBRep_Algo(); algo.Add(s); algo.Projector(proj); algo.Update(); algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    vis = _edges_to_lines(h.VCompound()) + _edges_to_lines(h.OutLineVCompound()) + _edges_to_lines(h.Rg1LineVCompound())
    hid = (_edges_to_lines(h.HCompound()) + _edges_to_lines(h.OutLineHCompound())) if hidden else []
    return vis, hid

def bounds(lines):
    pts = np.array([p for l in lines for p in l]) if lines else np.zeros((1, 2))
    return pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()

STD_SCALES = [1, 2, 2.5, 5, 10, 15, 20, 25, 30, 40, 50]
def pick_scale(w, h, box_w, box_h, enlarge=True):
    """Return k (drawing mm per model mm) from the standard scales that fits w x h in the box."""
    cands = [1/s for s in STD_SCALES] + ([2, 3, 4, 5] if enlarge else [])
    best = min(cands)
    for k in sorted(cands):
        if w * k <= box_w and h * k <= box_h: best = k
    return best
def scale_label(k): return f"1:{1/k:g}" if k <= 1 else f"{k:g}:1"

class Sheet:
    def __init__(self, size, number, title, dwg_no, scale_txt, total, material="-", mass="-"):
        self.W, self.H = SHEETS[size]; self.size = size
        self.fig = plt.figure(figsize=(self.W / 25.4, self.H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.set_xlim(0, self.W); self.ax.set_ylim(0, self.H)
        self.ax.set_aspect("equal"); self.ax.axis("off")
        self.number, self.title, self.dwg_no, self.total = number, title, dwg_no, total
        self.dims = []      # (label, value_drawn) for verification
        self.balloons = []  # item numbers used
        self._frame(scale_txt, material, mass)

    # ---- furniture
    def _frame(self, scale_txt, material, mass):
        a = self.ax
        a.add_patch(Rectangle((20, 10), self.W - 30, self.H - 20, fill=False, lw=1.0))
        a.add_patch(Rectangle((5, 5), self.W - 10, self.H - 10, fill=False, lw=0.3))
        for i in range(1, 8):   # grid references
            x = 20 + (self.W - 30) * i / 8; a.plot([x, x], [10, 15], lw=0.3, c="k"); a.plot([x, x], [self.H - 15, self.H - 10], lw=0.3, c="k")
        for i in range(8):
            a.text(20 + (self.W - 30) * (i + 0.5) / 8, self.H - 13, str(i + 1), ha="center", va="center", fontsize=5)
        tb_w, tb_h = 180.0, 44.0; x0, y0 = self.W - 10 - tb_w, 10
        a.add_patch(Rectangle((x0, y0), tb_w, tb_h, fill=False, lw=0.8))
        rows = [(y0 + 33, 11), (y0 + 22, 11), (y0 + 11, 11), (y0, 11)]
        for y, _ in rows[:-1]: a.plot([x0, x0 + tb_w], [y, y], lw=0.4, c="k")
        def cell(x, y, w, label, val, fs=6.5):
            a.plot([x, x], [y, y + 11], lw=0.4, c="k")
            a.text(x + 1, y + 8.6, label, fontsize=3.8, color="0.3"); a.text(x + 1.5, y + 2.6, val, fontsize=fs)
        cell(x0, y0 + 33, 120, "PROJECT", PROJECT, 6); cell(x0 + 120, y0 + 33, 60, "DRAWING No.", self.dwg_no, 7.5)
        cell(x0, y0 + 22, 120, "TITLE", self.title, 7); cell(x0 + 120, y0 + 22, 30, "SHEET", f"{self.number} of {self.total}"); cell(x0 + 150, y0 + 22, 30, "REV", REV)
        cell(x0, y0 + 11, 30, "SCALE", scale_txt); cell(x0 + 30, y0 + 11, 30, "UNITS", "mm"); cell(x0 + 60, y0 + 11, 30, "DATE", DATE)
        cell(x0 + 90, y0 + 11, 45, "MATERIAL", material, 5); cell(x0 + 135, y0 + 11, 25, "MASS", mass, 5.5); cell(x0 + 160, y0 + 11, 20, "SIZE", self.size)
        cell(x0, y0, 70, "DESIGNER", DESIGNER, 4.8); cell(x0 + 70, y0, 110, "TOLERANCES (ISO 2768-m where not stated)", TOL, 3.3)
        # first-angle projection symbol
        sx, sy = x0 - 22, y0 + 4
        a.add_patch(MPoly([(sx, sy + 2), (sx + 8, sy), (sx + 8, sy + 8), (sx, sy + 6)], closed=True, fill=False, lw=0.5))
        a.add_patch(Circle((sx + 15, sy + 4), 4, fill=False, lw=0.5)); a.add_patch(Circle((sx + 15, sy + 4), 2, fill=False, lw=0.5))
        a.text(sx + 9, sy + 10, "ISO E (1st angle)", fontsize=3.5, ha="center")
        self.tb = (x0, y0, tb_w, tb_h)

    def note(self, x, y, text, fs=6, **kw):
        self.ax.text(x, y, text, fontsize=fs, va="top", family="DejaVu Sans", **kw)

    # ---- views
    def view(self, vis, hid, origin, k, ref=(0, 0), label=None, lw=LW_VIS):
        """Draw projected lines. A model point with view coords ref lands at paper point origin; k = scale."""
        ox, oy = origin; rx, ry = ref
        T = lambda p: (ox + (p[0] - rx) * k, oy + (p[1] - ry) * k)
        if hid:
            self.ax.add_collection(LineCollection([[T(p) for p in l] for l in hid], lw=LW_HID, colors="0.45", linestyles=(0, (2.5, 1.5))))
        if vis:
            self.ax.add_collection(LineCollection([[T(p) for p in l] for l in vis], lw=lw, colors="k", capstyle="round"))
        if label:
            b = bounds(vis); self.ax.text(ox + ((b[0] + b[2]) / 2 - rx) * k, oy + (b[1] - ry) * k - 7, label, ha="center", fontsize=7, weight="bold")
        return T

    def centerline(self, p0, p1):
        self.ax.plot([p0[0], p1[0]], [p0[1], p1[1]], lw=0.3, c="k", ls=(0, (8, 2, 1.5, 2)))

    def dim(self, p0, p1, off, value, label=None, horiz=None, fs=6.5, text=None):
        """Linear dimension between paper points p0, p1, dimension line offset 'off' mm (sign = side)."""
        (x0, y0), (x1, y1) = p0, p1
        if horiz is None: horiz = abs(x1 - x0) >= abs(y1 - y0)
        a = self.ax
        if horiz:
            yd = max(y0, y1) + off if off > 0 else min(y0, y1) + off
            a.plot([x0, x0], [y0, yd + math.copysign(1.5, off)], lw=0.25, c="k"); a.plot([x1, x1], [y1, yd + math.copysign(1.5, off)], lw=0.25, c="k")
            a.annotate("", xy=(x0, yd), xytext=(x1, yd), arrowprops=dict(arrowstyle="<|-|>", lw=0.35, mutation_scale=5, shrinkA=0, shrinkB=0))
            a.text((x0 + x1) / 2, yd + 0.8, text or f"{value:.0f}" if abs(value - round(value)) < 0.05 else text or f"{value:.1f}", ha="center", va="bottom", fontsize=fs)
        else:
            xd = max(x0, x1) + off if off > 0 else min(x0, x1) + off
            a.plot([x0, xd + math.copysign(1.5, off)], [y0, y0], lw=0.25, c="k"); a.plot([x1, xd + math.copysign(1.5, off)], [y1, y1], lw=0.25, c="k")
            a.annotate("", xy=(xd, y0), xytext=(xd, y1), arrowprops=dict(arrowstyle="<|-|>", lw=0.35, mutation_scale=5, shrinkA=0, shrinkB=0))
            a.text(xd - 0.8, (y0 + y1) / 2, text or (f"{value:.0f}" if abs(value - round(value)) < 0.05 else f"{value:.1f}"), ha="right", va="center", rotation=90, fontsize=fs)
        self.dims.append((label or "", round(value, 2)))

    def balloon(self, item, target, pos, r=4.0):
        a = self.ax
        dx, dy = target[0] - pos[0], target[1] - pos[1]; d = math.hypot(dx, dy) or 1
        a.plot([pos[0] + dx / d * r, target[0]], [pos[1] + dy / d * r, target[1]], lw=0.3, c="k")
        a.plot(*target, marker="o", ms=1.6, c="k")
        a.add_patch(Circle(pos, r, fill=True, fc="white", ec="k", lw=0.5, zorder=5))
        a.text(pos[0], pos[1], str(item), ha="center", va="center", fontsize=5.5 if len(str(item)) < 3 else 4.6, zorder=6)
        self.balloons.append(item)

    def table(self, x, y, cols, rows, widths, fs=4.6, rh=4.2, header_fs=None):
        """Table with top-left corner at (x, y)."""
        a = self.ax; W = sum(widths)
        allrows = [cols] + rows
        for i, r in enumerate(allrows):
            yy = y - (i + 1) * rh
            a.plot([x, x + W], [yy, yy], lw=0.3 if i else 0.6, c="k")
            cx = x
            for c, w in zip(r, widths):
                s = str(c); maxc = int(w / (fs * 0.19)) + 1
                if len(s) > maxc: s = s[:maxc - 1] + "…"
                a.text(cx + 0.8, yy + rh * 0.28, s, fontsize=(header_fs or fs) if i == 0 else fs, weight="bold" if i == 0 else "normal")
                cx += w
        a.plot([x, x + W], [y, y], lw=0.6, c="k")
        cx = x
        for w in widths + [0]:
            a.plot([cx, cx], [y, y - len(allrows) * rh], lw=0.3, c="k"); cx += w
        return y - len(allrows) * rh

    def save(self, pdf, png=None):
        pdf.savefig(self.fig)
        if png: self.fig.savefig(png, dpi=60)
        plt.close(self.fig)
