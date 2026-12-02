"""
Technical drawings (A3, third-angle projection) generated from the exact B-rep
with OpenCascade hidden-line removal.  Dimensions are placed from the same
parameters that built the geometry.
"""
import math
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

import numpy as np
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.BRepLib import BRepLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCP.TopoDS import TopoDS, TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.GeomAbs import GeomAbs_Plane
from OCP.BRepTools import BRepTools

import params as P
import geneva as G
import parts as PT
import assembly as A
from cadkit import volume, bbox, box, cut, make_trsf, trsf_shape

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVM", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))
pdfmetrics.registerFont(TTFont("DVMB", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"))

A3 = (420 * mm, 297 * mm)
VIEWS = {
    "front": ((0, -1, 0), (1, 0, 0)),
    "top": ((0, 0, 1), (1, 0, 0)),
    "right": ((1, 0, 0), (0, 1, 0)),
    "iso": ((1, -1, 1), (1, 1, 0)),
}
SCALES = [5, 2, 1, 0.5, 0.2, 0.1]   # ISO 5455 preferred scales


# ======================================================================= HLR
def _disc(edge, defl=0.01):
    c = BRepAdaptor_Curve(edge)
    try:
        d = GCPnts_QuasiUniformDeflection(c, defl, c.FirstParameter(), c.LastParameter())
        n = d.NbPoints()
        if n < 2:
            raise RuntimeError
        return [(d.Value(i).X(), d.Value(i).Y()) for i in range(1, n + 1)]
    except Exception:
        p0, p1 = c.Value(c.FirstParameter()), c.Value(c.LastParameter())
        return [(p0.X(), p0.Y()), (p1.X(), p1.Y())]


def _edges(comp):
    out = []
    if comp is None or comp.IsNull():
        return out
    BRepLib.BuildCurves3d_s(comp)
    ex = TopExp_Explorer(comp, TopAbs_EDGE)
    while ex.More():
        out.append(_disc(TopoDS.Edge(ex.Current())))
        ex.Next()
    return out


def hlr(shape, view, hidden=True):
    n, vx = VIEWS[view]
    algo = HLRBRep_Algo()
    algo.Add(shape)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*n), gp_Dir(*vx))))
    algo.Update(); algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    vis = _edges(h.VCompound()) + _edges(h.OutLineVCompound())
    hid = (_edges(h.HCompound()) + _edges(h.OutLineHCompound())) if hidden else []
    return vis, hid


def project_point(p, view):
    n, vx = VIEWS[view]
    n = np.array(n, float); n /= np.linalg.norm(n)
    vx = np.array(vx, float); vx /= np.linalg.norm(vx)
    vy = np.cross(n, vx)
    p = np.array(p, float)
    return float(p @ vx), float(p @ vy)


def _bounds(polys):
    pts = np.concatenate([np.array(p) for p in polys if len(p)])
    return pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max()


# ======================================================================= sheet engine
class Sheet:
    def __init__(self, c, title, dwg_no, material="", qty="", mass="", scale="", sheet="", notes=(),
                 source="Printed", tol_note=None):
        self.c = c
        self.views = {}
        self._frame(title, dwg_no, material, qty, mass, scale, sheet, source, tol_note)
        self._notes(notes)

    # -------------------------------------------------- frame & title block
    def _frame(self, title, dwg, mat, qty, mass, scale, sheet, source, tol_note):
        c = self.c
        c.setLineWidth(0.7); c.rect(20 * mm, 10 * mm, 390 * mm, 277 * mm)
        c.setLineWidth(0.25); c.rect(15 * mm, 5 * mm, 400 * mm, 287 * mm)
        x0, y0, w, h = 250 * mm, 10 * mm, 160 * mm, 42 * mm
        c.setLineWidth(0.5); c.rect(x0, y0, w, h)
        rows = [(x0, y0 + 30 * mm, w, 12 * mm), (x0, y0 + 20 * mm, w, 10 * mm), (x0, y0 + 10 * mm, w, 10 * mm), (x0, y0, w, 10 * mm)]
        for r in rows:
            c.rect(*r)
        for xx in (x0 + 55 * mm, x0 + 105 * mm):
            c.line(xx, y0, xx, y0 + 30 * mm)
        def cell(x, y, lab, val, sz=8.5):
            c.setFont("DV", 5.5); c.drawString(x + 1.5 * mm, y + 6.6 * mm, lab)
            c.setFont("DVB", sz); c.drawString(x + 1.5 * mm, y + 1.8 * mm, str(val))
        c.setFont("DVB", 12); c.drawString(x0 + 2 * mm, y0 + 36 * mm, title[:58])
        c.setFont("DV", 6.5); c.drawString(x0 + 2 * mm, y0 + 31.5 * mm, P.PROJECT + "  -  GENEVA_MECHANISM_V1")
        cell(x0, y0 + 20 * mm, "DRAWING No.", dwg, 10)
        cell(x0 + 55 * mm, y0 + 20 * mm, "MATERIAL", mat, 7.5)
        cell(x0 + 105 * mm, y0 + 20 * mm, "QTY / SOURCE", f"{qty}  {source}", 8)
        cell(x0, y0 + 10 * mm, "SCALE", scale)
        cell(x0 + 55 * mm, y0 + 10 * mm, "MASS (PLA, 100 %)", mass)
        cell(x0 + 105 * mm, y0 + 10 * mm, "UNITS / PROJECTION", "mm   3rd angle")
        cell(x0, y0, "REV / DATE", f"{P.REVISION}   {P.DATE}")
        cell(x0 + 55 * mm, y0, "DRAWN", "build_all.py (OCC)", 7.5)
        cell(x0 + 105 * mm, y0, "SHEET", sheet)
        self._proj_symbol(x0 + 145 * mm, y0 + 14.5 * mm)
        c.setFont("DV", 6)
        tn = tol_note or ("GENERAL TOLERANCES (FDM): linear ±0.2, holes +0.2/0, angles ±0.5°. "
                          "Critical fits as stated - verify with GNV-015 calibration piece. Break sharp edges 0.3.")
        c.drawString(20.8 * mm, 12 * mm, tn)

    def _proj_symbol(self, x, y):
        c = self.c
        c.setLineWidth(0.3)
        c.circle(x + 7 * mm, y, 2.2 * mm); c.circle(x + 7 * mm, y, 1.0 * mm)
        p = c.beginPath(); p.moveTo(x - 3 * mm, y - 1.2 * mm); p.lineTo(x - 3 * mm, y + 1.2 * mm)
        p.lineTo(x + 2.5 * mm, y + 2.2 * mm); p.lineTo(x + 2.5 * mm, y - 2.2 * mm); p.close(); c.drawPath(p)

    def _notes(self, notes):
        if not notes:
            return
        c = self.c
        y = 54 * mm
        c.setFont("DVB", 7.5); c.drawString(23 * mm, y, "NOTES")
        c.setFont("DV", 6.5)
        for i, n in enumerate(notes[:8]):
            c.drawString(23 * mm, y - (i + 1) * 4.2 * mm, f"{i+1}. {n}"[:150])

    # -------------------------------------------------- views
    def add_view(self, name, polys_vis, polys_hid, cx, cy, s, label=None, center=None):
        b = _bounds(polys_vis + polys_hid)
        mx, my = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        if center is not None:
            mx, my = center
        self.views[name] = dict(cx=cx, cy=cy, s=s, mx=mx, my=my,
                                box=((b[0] - mx) * s + cx, (b[1] - mx) * s + cx, (b[2] - my) * s + cy, (b[3] - my) * s + cy))
        c = self.c
        c.setStrokeColorRGB(0.35, 0.35, 0.35); c.setLineWidth(0.18); c.setDash(2.0, 1.2)
        for pl in polys_hid:
            self._poly(name, pl)
        c.setDash(); c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.45)
        for pl in polys_vis:
            self._poly(name, pl)
        self.views[name]["label"] = label
        self.views[name]["below"] = 0

    def labels(self):
        c = self.c
        for name, v in self.views.items():
            if v.get("label"):
                bx = v["box"]
                c.setFont("DVB", 7.5); c.setFillColorRGB(0, 0, 0)
                c.drawCentredString(v["cx"] * mm, (bx[2] - 6 - 7 * v["below"]) * mm, v["label"])

    def P(self, view, x, y):
        v = self.views[view]
        return ((x - v["mx"]) * v["s"] + v["cx"]), ((y - v["my"]) * v["s"] + v["cy"])

    def _poly(self, view, pl):
        if len(pl) < 2:
            return
        p = self.c.beginPath()
        x, y = self.P(view, *pl[0]); p.moveTo(x * mm, y * mm)
        for q in pl[1:]:
            x, y = self.P(view, *q); p.lineTo(x * mm, y * mm)
        self.c.drawPath(p, stroke=1, fill=0)

    # -------------------------------------------------- annotations (paper mm)
    def _arrow(self, x, y, ang):
        c = self.c
        L, Wd = 2.6, 0.9
        a = math.radians(ang)
        bx, by = x - L * math.cos(a), y - L * math.sin(a)
        nx, ny = -math.sin(a) * Wd / 2, math.cos(a) * Wd / 2
        p = c.beginPath(); p.moveTo(x * mm, y * mm); p.lineTo((bx + nx) * mm, (by + ny) * mm)
        p.lineTo((bx - nx) * mm, (by - ny) * mm); p.close(); c.drawPath(p, stroke=0, fill=1)

    def dim(self, kind, view, p1, p2, track, text=None, tol=None):
        c = self.c
        c.setLineWidth(0.18); c.setStrokeColorRGB(0, 0, 0); c.setFillColorRGB(0, 0, 0)
        x1, y1 = self.P(view, *p1); x2, y2 = self.P(view, *p2)
        bx = self.views[view]["box"]
        val = abs(p2[0] - p1[0]) if kind == "h" else abs(p2[1] - p1[1])
        txt = text if text is not None else _fmt(val)
        if tol:
            txt += " " + tol
        c.setFont("DV", 7)
        if kind == "h":
            if track < 0:
                self.views[view]["below"] = max(self.views[view]["below"], -track)
            yd = (bx[3] + 7 * track) if track > 0 else (bx[2] + 7 * track)
            for (x, y) in ((x1, y1), (x2, y2)):
                s = 1 if yd > y else -1
                c.line(x * mm, (y + 1.0 * s) * mm, x * mm, (yd + 1.5 * s) * mm)
            xa, xb = min(x1, x2), max(x1, x2)
            c.line(xa * mm, yd * mm, xb * mm, yd * mm)
            if xb - xa > 7:
                self._arrow(xa, yd, 180); self._arrow(xb, yd, 0)
            else:
                self._arrow(xa, yd, 0); self._arrow(xb, yd, 180)
                c.line((xa - 5) * mm, yd * mm, xa * mm, yd * mm); c.line(xb * mm, yd * mm, (xb + 5) * mm, yd * mm)
            tw = pdfmetrics.stringWidth(txt, "DV", 7) / mm
            tx = (xa + xb) / 2 if tw < (xb - xa) - 4 else xb + 3 + tw / 2
            c.drawCentredString(tx * mm, (yd + 0.9) * mm, txt)
        else:
            xd = (bx[1] + 7 * track) if track > 0 else (bx[0] + 7 * track)
            for (x, y) in ((x1, y1), (x2, y2)):
                s = 1 if xd > x else -1
                c.line((x + 1.0 * s) * mm, y * mm, (xd + 1.5 * s) * mm, y * mm)
            ya, yb = min(y1, y2), max(y1, y2)
            c.line(xd * mm, ya * mm, xd * mm, yb * mm)
            if yb - ya > 7:
                self._arrow(xd, ya, 270); self._arrow(xd, yb, 90)
            else:
                self._arrow(xd, ya, 90); self._arrow(xd, yb, 270)
                c.line(xd * mm, (ya - 5) * mm, xd * mm, ya * mm); c.line(xd * mm, yb * mm, xd * mm, (yb + 5) * mm)
            tw = pdfmetrics.stringWidth(txt, "DV", 7) / mm
            c.saveState(); c.translate((xd - 0.9) * mm, ((ya + yb) / 2 if tw < (yb - ya) - 4 else yb + 3 + tw / 2) * mm)
            c.rotate(90); c.drawCentredString(0, 0, txt); c.restoreState()

    def leader(self, view, pt, ang, length, text):
        c = self.c
        c.setLineWidth(0.18); c.setStrokeColorRGB(0, 0, 0); c.setFillColorRGB(0, 0, 0)
        x, y = self.P(view, *pt)
        a = math.radians(ang)
        ex, ey = x + length * math.cos(a), y + length * math.sin(a)
        c.line(x * mm, y * mm, ex * mm, ey * mm)
        self._arrow(x, y, ang + 180)
        c.setFont("DV", 6.8)
        tw = pdfmetrics.stringWidth(text, "DV", 6.8) / mm
        right = math.cos(a) >= 0
        sx = ex + (tw + 1.5) * (1 if right else -1)
        c.line(ex * mm, ey * mm, sx * mm, ey * mm)
        if right:
            c.drawString((ex + 0.8) * mm, (ey + 0.8) * mm, text)
        else:
            c.drawRightString((ex - 0.8) * mm, (ey + 0.8) * mm, text)

    def centre(self, view, pt, r_model, ext=2.0):
        c = self.c
        x, y = self.P(view, *pt)
        L = r_model * self.views[view]["s"] + ext
        c.setLineWidth(0.15); c.setStrokeColorRGB(0.2, 0.2, 0.6); c.setDash([6, 1.2, 1, 1.2])
        c.line((x - L) * mm, y * mm, (x + L) * mm, y * mm); c.line(x * mm, (y - L) * mm, x * mm, (y + L) * mm)
        c.setDash(); c.setStrokeColorRGB(0, 0, 0)

    def axis(self, view, p1, p2, ext=3.0):
        c = self.c
        x1, y1 = self.P(view, *p1); x2, y2 = self.P(view, *p2)
        L = math.hypot(x2 - x1, y2 - y1); ux, uy = (x2 - x1) / L, (y2 - y1) / L
        c.setLineWidth(0.15); c.setStrokeColorRGB(0.2, 0.2, 0.6); c.setDash([6, 1.2, 1, 1.2])
        c.line((x1 - ux * ext) * mm, (y1 - uy * ext) * mm, (x2 + ux * ext) * mm, (y2 + uy * ext) * mm)
        c.setDash(); c.setStrokeColorRGB(0, 0, 0)

    def text(self, x, y, s, size=7, bold=False, mono=False):
        f = ("DVMB" if bold else "DVM") if mono else ("DVB" if bold else "DV")
        self.c.setFont(f, size); self.c.drawString(x * mm, y * mm, s)


def _fmt(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return s


# ======================================================================= part sheets
CELLS = {"top": (120, 213, 190, 118), "front": (120, 95, 190, 82), "right": (300, 95, 100, 82), "iso": (330, 205, 140, 100)}


def choose_scale(views_b, fit=0.62):
    best = SCALES[-1]
    for s in SCALES:
        ok = True
        for v, b in views_b.items():
            if v == "iso":
                continue
            cw, ch = CELLS[v][2] * fit, CELLS[v][3] * fit
            if (b[1] - b[0]) * s > cw or (b[3] - b[2]) * s > ch:
                ok = False
        if ok:
            best = s
            break
    return best


def scale_text(s):
    return f"{int(s)}:1" if s >= 1 and float(s).is_integer() else (f"{s}:1" if s > 1 else f"1:{_fmt(1 / s)}")


def part_sheet(c, shape, pid, name, spec, sheet_txt, qty, material, source):
    geo = {}
    for v in ("top", "front", "right", "iso"):
        geo[v] = hlr(shape, v, hidden=(v != "iso"))
    bnds = {v: _bounds(g[0] + g[1]) for v, g in geo.items()}
    f, t, r = bnds["front"], bnds["top"], bnds["right"]
    W = max(f[1] - f[0], t[1] - t[0]); Hf, Ht = f[3] - f[2], t[3] - t[2]; Wr = r[1] - r[0]
    s = spec.get("scale")
    if not s:
        s = SCALES[-1]
        for cand in SCALES:
            if cand * W <= 175 and cand * (Hf + Ht) + 80 <= 222 and cand * Wr <= 105:
                s = cand
                break
    vol = volume(shape)
    mass = f"{vol * P.PLA_DENSITY:.1f} g" if source == "Printed" else "-"
    sh = Sheet(c, name, f"{pid}", material, qty, mass, scale_text(s), sheet_txt, spec.get("notes", ()), source)
    yf = 62 + 18 + s * Hf / 2
    yt = yf + s * Hf / 2 + 42 + s * Ht / 2
    xr = min(262 + 22 + s * Wr / 2, 400 - 25 - s * Wr / 2)
    cells = {"front": (135, yf), "top": (135, yt), "right": (xr, max(yf, 62 + 18 + s * Hf / 2))}
    for v in ("top", "front", "right"):
        sh.add_view(v, geo[v][0], geo[v][1], cells[v][0], cells[v][1], s,
                    label={"top": "TOP VIEW", "front": "FRONT VIEW", "right": "RIGHT SIDE VIEW"}[v],
                    center=_vcenter(v, bnds))
    y_low = max(cells["right"][1] + s * Hf / 2 + 30, 140)
    bi = bnds["iso"]
    hav, wav = 278 - y_low - 12, 135
    si = _nice(min(wav / (bi[1] - bi[0]), hav / (bi[3] - bi[2]), s * 1.0))
    sh.add_view("iso", geo["iso"][0], [], 335, (y_low + 278) / 2 + 4, si,
                label=f"ISOMETRIC VIEW (scale {scale_text(si)})")
    for item in spec.get("cl", []):
        if item[0] == "c":
            sh.centre(item[1], item[2], item[3])
        else:
            sh.axis(item[1], item[2], item[3])
    for d in spec.get("dims", []):
        if d[0] in ("h", "v"):
            sh.dim(*d)
        elif d[0] == "L":
            sh.leader(*d[1:])
    for tb in spec.get("tables", []):
        x, y, rows = tb
        for i, rr in enumerate(rows):
            sh.text(x, y - i * 4.2, rr, 6.4, bold=(i == 0), mono=True)
    sh.labels()
    c.showPage()


def _nice(x):
    for v in SCALES:
        if x >= v * 0.999:
            return v
    return round(x, 2)


def _vcenter(v, bnds):
    """Keep orthographic views aligned (third-angle): front/top share X,
    front/right share Y(z)."""
    f, t, r = bnds["front"], bnds["top"], bnds["right"]
    if v == "front":
        return ((f[0] + f[1]) / 2, (f[2] + f[3]) / 2)
    if v == "top":
        return ((f[0] + f[1]) / 2, (t[2] + t[3]) / 2)
    return ((r[0] + r[1]) / 2, (f[2] + f[3]) / 2)


def polar(r, a, c=(0, 0)):
    return (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))


def specs():
    C, R = P.CENTRE_DIST, P.CRANK_R
    hb = (P.SHAFT_BODY_D + P.FIT_HUB_BORE)
    brg = P.BRG_OD + P.FIT_BRG_BORE
    sp = {}
    sp["geneva_wheel"] = dict(
        cl=[("c", "top", (0, 0), 50), ("a", "front", (0, -1), (0, 14))],
        dims=[("L", "top", polar(50, 24), 24, 14, "Ø100.00 ±0.2 (rim lands)"),
              ("h", "top", (-2.3, 49.9), (2.3, 49.9), 1, "4.60", "+0.10/0 (slot ×6)"),
              ("L", "top", (0, G.R_SLOT_END), 250, 32, f"R{G.SLOT_HALF:.2f} slot end at R{G.R_SLOT_END:.2f} ±0.1"),
              ("L", "top", (C - P.LOCK_ARC_R, 0), -20, 26, f"R{P.LOCK_ARC_R:.2f} ±0.05 locking arc ×6, centres R{C:.3f}"),
              ("L", "top", polar(hb / 2, 135), 135, 32, f"Ø{hb:.2f} +0.05/0 D-bore, {hb/2 + 4.325:.2f} across flat"),
              ("L", "top", polar(P.WHEEL_R - 0.3, 30 + 3.6), 60, 18, f"slot mouth chamfer {P.SLOT_MOUTH_CHAMFER}×45°"),
              ("v", "front", (46.5, 0), (46.5, P.WHEEL_T), 1, "5.00", "±0.1"),
              ("v", "front", (10, 0), (10, P.WHEEL_T + P.HUB_H), 2, "13"),
              ("h", "front", (-10, 13), (10, 13), 1, "Ø20"),
              ("L", "right", (10, 9), 30, 12, "M3 set screw hole Ø3.4 + nut slot 5.7×2.6")],
        notes=["6 slots equi-spaced 60°, slot 1 at 30° from X; locking arcs centred on 0°, 60°, ...",
               f"Slot length {P.WHEEL_R - G.R_SLOT_END:.2f} (R{G.R_SLOT_END:.2f} to rim); pin enters tangentially at R{C*math.cos(math.radians(30)):.2f}.",
               "Print flat, hub up, 0.16 mm layers, 4 walls, 40 % gyroid. Do not ream slots; lightly sand only.",
               "D-bore flat at 4.325 from axis mates shaft flat; captive M3 nut + M3x6 set screw."])
    sp["driver_disc"] = dict(
        cl=[("c", "top", (0, 0), 35), ("c", "top", (R, 0), 2), ("a", "front", (0, -9), (0, 6))],
        dims=[("L", "top", polar(35, 50), 50, 14, "Ø70 ±0.2"),
              ("h", "top", (0, 0), (R, 0), -1, f"{R:.3f}", "±0.05 (crank radius)"),
              ("L", "top", polar(1.975, 45, (R, 0)), 30, 16, "Ø3.95 ±0.03 thru - press fit Ø4 m6 dowel"),
              ("L", "top", polar(1.7, 120, polar(PT.CAM_SCREW_R, 140)), 120, 14, "2× Ø3.4 thru R14.5 @140°/220°, hex 5.7AF×2.6 below"),
              ("L", "top", polar(hb / 2, 225), 225, 22, f"Ø{hb:.2f} +0.05/0 D-bore (flat at 180°)"),
              ("L", "top", (35, 0.75), 20, 10, "index notch = pin side"),
              ("v", "front", (35, 0), (35, 5), 1, "5", "±0.1"),
              ("v", "front", (10, -8), (10, 0), 2, "8"),
              ("h", "front", (-10, -8), (10, -8), -1, "Ø20")],
        notes=["Pin hole axis must be perpendicular to disc face within 0.1 mm over 5 mm.",
               "Press Ø4 dowel from top until flush with underside (arbor press or vice).",
               "Print disc face down (hub up) - use 0.16 mm layers; ream pin hole only if dowel won't start."])
    sp["driving_pin"] = dict(
        cl=[("a", "front", (0, -1), (0, 15))],
        dims=[("v", "front", (2, 0), (2, 14), 1, "14", "±0.2"),
              ("h", "front", (-2, 14), (2, 14), 1, "Ø4", "m6"),
              ("L", "front", (1.8, 13.8), 30, 10, "chamfer 0.4×45° both ends")],
        notes=["Purchased: ISO 8734 / DIN 6325 hardened dowel pin Ø4 m6 × 14.",
               "Printed PLA substitute not recommended (see Engineering Report §7)."])
    sp["locking_cam"] = dict(
        cl=[("c", "top", (0, 0), 21)],
        dims=[("L", "top", polar(21, 200), 200, 16, "R21.00 -0.05/0 locking arc"),
              ("L", "top", (C - P.RELIEF_R, 0), 20, 30, f"R{P.RELIEF_R:.2f} relief, centre {C:.3f} on +X (pin side)"),
              ("L", "top", polar((P.SHAFT_BODY_D + 0.6) / 2, 100), 75, 26, "Ø10.6 clearance"),
              ("L", "top", polar(3.25, 140, polar(PT.CAM_SCREW_R, 140)), 140, 14, "2× Ø3.4 thru, CBORE Ø6.5×3"),
              ("v", "front", (-21, 0), (-21, P.CAM_T), -1, "6", "±0.1")],
        notes=["Mount on driver disc with relief centred on the dowel pin (2× M3x10 + nuts).",
               "The convex arc runs 0.40 mm inside the wheel's concave arcs during the 240° dwell."])
    for key, L, bodyz, flats in (("input_shaft", P.IN_SHAFT_TOP - P.SHAFT_BOTTOM, (8.5, 55.0), [(11, 27, "D-flat 0.8 deep (driver hub)"), (P.Z_COUPLING_BOT - 0.5 - 9, None, "D-flat 0.5 deep (coupling)")]),
                                 ("output_shaft", P.OUT_SHAFT_TOP - P.SHAFT_BOTTOM, (8.5, 55.0), [(26, 41, "D-flat 0.8 deep (wheel hub)")])):
        dims = [("v", "front", (5, 0), (5, L), 3, _fmt(L), "±0.2"),
                ("v", "front", (4, 0), (4, bodyz[0]), 1, _fmt(bodyz[0])),
                ("v", "front", (5, bodyz[0]), (5, bodyz[1]), 2, _fmt(bodyz[1] - bodyz[0]), "±0.1"),
                ("v", "front", (4, bodyz[1]), (4, L), 1, _fmt(L - bodyz[1])),
                ("h", "front", (-3.975, 0), (3.975, 0), -1, "Ø7.95", "-0.02/-0.05"),
                ("L", "front", (-5, 30), 180, 12, "Ø10.00 ±0.1 body"),
                ("L", "front", (-3.975, bodyz[1] + 4), 180, 12, "Ø7.95 -0.02/-0.05 locating journal"),
                ("L", "front", (-3.975, 3), 180, 12, "Ø7.95 floating journal"),
                ("L", "front", (-4.7, bodyz[1]), 200, 12, "shoulder (seats on inner race)")]
        for z0, z1, txt in flats:
            dims.append(("L", "right", (0, (z0 + (z1 if z1 else L)) / 2), 0, 14, f"{txt}, z {z0:.1f}–{(z1 if z1 else L):.1f}"))
        sp[key] = dict(cl=[("a", "front", (0, -1), (0, L + 1))], dims=dims, scale=1,
                       notes=["Print vertically (axis Z), PETG preferred, 100 % infill (8+ walls), 0.12 mm layers.",
                              "Lightly sand journals until a bearing slides on by hand; no radial play.",
                              "Bearing at the upper station is the locating bearing; the lower one floats (0.5 mm gap)."])
    sp["bearing_housing"] = dict(
        cl=[("c", "top", (0, 0), 12), ("a", "front", (0, -2), (0, 12))],
        dims=[("h", "top", (-20, 20), (20, 20), 1, "40"), ("v", "top", (20, -20), (20, 20), 1, "40"),
              ("h", "top", (-15, -15), (15, -15), -1, "30", "±0.1 (bolt square)"),
              ("L", "top", polar(1.7, 45, (15, 15)), 45, 10, "4× Ø3.4 thru"),
              ("L", "top", polar(brg / 2, 120), 120, 24, f"Ø{brg:.2f} +0.05/0 bearing seat × 8.0 deep"),
              ("L", "top", polar(7, 200), 200, 22, "Ø14 lip (outer race only)"),
              ("L", "top", polar(1.5, 315, polar(9, 225)), 290, 12, "2× Ø3 push-out holes on R9"),
              ("v", "front", (20, 0), (20, P.HOUSING_H), 1, "11", "±0.1"),
              ("v", "front", (-20, 0), (-20, P.HOUSING_FLOOR), -1, "3", "floor"),
              ("h", "front", (-12, -1.5), (12, -1.5), -1, "Ø24", "-0.1/-0.2 spigot ×1.5")],
        notes=["Bore value is for a 20.2 mm bearing; re-measure and set BRG_OD / FIT_BRG_BORE in params.py.",
               "Print upside-down (bearing opening on the bed) - no supports.",
               "Press bearing in squarely using a flat plate; seat against the Ø14 lip."])
    sp["bearing_retainer"] = dict(
        cl=[("c", "top", (0, 0), 7)],
        dims=[("h", "top", (-20, 20), (20, 20), 1, "40"), ("v", "top", (20, -20), (20, 20), 1, "40"),
              ("h", "top", (-15, -15), (15, -15), -1, "30"), ("L", "top", polar(7, 135), 135, 18, "Ø14 (clears inner race)"),
              ("L", "top", polar(1.7, 45, (15, 15)), 45, 10, "4× Ø3.4 thru"),
              ("v", "front", (20, 0), (20, 3), 1, "3", "±0.1")],
        notes=["Clamps bearing outer race against the housing lip. Tighten M3 screws evenly (0.5 N·m)."])
    sp["motor_coupling"] = dict(
        cl=[("a", "front", (0, -1), (0, 25.5))],
        dims=[("v", "front", (11, 0), (11, P.COUPLING_L), 2, "24.5"),
              ("v", "front", (11, 0), (11, P.COUPLING_LOWER_BORE), 1, "12", "(bore depth)"),
              ("h", "front", (-11, P.COUPLING_L), (11, P.COUPLING_L), 1, "Ø22"),
              ("L", "top", polar(3.1, 135), 135, 18, "Ø6.20 D-bore, flat 2.60 (motor)"),
              ("L", "front", (-4.1, 3), 180, 14, "Ø8.20 D-bore, flat 3.575 (input shaft)"),
              ("L", "right", (0, 6.0), 0, 12, "M3 set screw + nut slot, z 6.0"),
              ("L", "right", (0, 18.75), 0, 12, "M3 set screw + nut slot, z 18.75")],
        notes=["Rigid coupling: requires motor and input shaft coaxial within 0.2 mm (guaranteed by tenons/spigots).",
               "Print vertically, PETG, 100 % infill. Both set screws bear on shaft flats."])
    cx = PT.BRK_CX
    sp["motor_bracket"] = dict(
        cl=[("c", "top", (0, 0), 6.5), ("c", "top", (cx, 0), P.MOTOR_HOLE_PCD / 2)],
        dims=[("h", "top", (cx - 30, 30), (cx + 30, 30), 1, "60"), ("v", "top", (cx + 30, -30), (cx + 30, 30), 1, "60"),
              ("h", "top", (cx, 0), (0, 0), -1, "7.00", "(gearbox axis to shaft axis)"),
              ("L", "top", (6.5, 0), 340, 20, "Ø13 boss clearance (shaft axis = origin)"),
              ("L", "top", polar(1.7, 30, PT.motor_hole_xy()[1]), 60, 12, "6× Ø3.4 on PCD 31 @30°+60k, CBORE Ø6.2×3.2 from below"),
              ("v", "front", (cx + 30, 0), (cx + 30, PT.BRK_H + P.BRACKET_PLATE_T), 1, "55"),
              ("v", "front", (cx + 30, PT.BRK_H), (cx + 30, PT.BRK_H + P.BRACKET_PLATE_T), 2, "6"),
              ("h", "right", (22, 0), (30, 0), -1, "8"),
              ("h", "right", (-26, -1.5), (26, -1.5), -2, "52", "(wall centres)"),
              ("L", "front", (PT.BRK_SCREW_X[0], 3), 200, 14, "4× Ø3.4 ↑14, captive M3 nut slot at 6.0")],
        notes=["Hole pattern is for a JGB37-520 type gearbox - measure your motor and edit MOTOR_* in params.py.",
               "Print upside-down (motor plate on bed). Tenons (36×3×1.5) locate in bridge mortises.",
               "Side windows give hex-key access to coupling set screws."])
    sp["base_plate"] = dict(
        cl=[("c", "top", (P.X_DRIVER, 0), 12), ("c", "top", (P.X_WHEEL, 0), 12)],
        dims=[("h", "top", (-100, 60), (100, 60), 1, "200"), ("v", "top", (100, -60), (100, 60), 1, "120"),
              ("h", "top", (P.X_DRIVER, 0), (P.X_WHEEL, 0), -1, f"{C:.3f}", "±0.05 (shaft centres)"),
              ("h", "top", (-PT.WALL_X, -30), (PT.WALL_X, -30), -2, f"{2 * PT.WALL_X:.0f}"),
              ("v", "top", (-PT.WALL_X, -30), (-PT.WALL_X, 30), -1, "60"),
              ("L", "top", polar(12.15, 110, (P.X_DRIVER, 0)), 115, 20, "2× Ø24.3 +0.1/0 ↓1.6 spigot seat, Ø14 thru"),
              ("L", "top", polar(1.7, 45, (P.X_WHEEL + 15, 15)), 45, 18, "8× Ø3.4 thru, M3 hex pocket 5.7AF×2.6 underside"),
              ("L", "top", polar(2.25, 300, (PT.WALL_X, -30)), 300, 10, "4× Ø4.5 thru"),
              ("L", "top", (-PT.WALL_X + 2.15, 20), 30, 16, "2× mortise 4.3×40.3 ↓2.2"),
              ("L", "top", polar(7.8, 135, (-82, 48)), 135, 8, "4× Ø15.6 ↓0.6 foot rings (underside)"),
              ("v", "front", (100, 0), (100, 6), 1, "6", "±0.2")],
        notes=["Datum A = top face; shaft centre distance 57.735 ±0.05 is the critical dimension.",
               "Print flat, top face up, 0.2 mm layers, 4 walls, 25 % infill. Check flatness < 0.3 mm.",
               "Fit M3 nuts into underside pockets before installing housings."])
    sp["upper_bridge"] = dict(
        cl=[("c", "top", (P.X_DRIVER, 0), 12), ("c", "top", (P.X_WHEEL, 0), 12)],
        dims=[("h", "top", (-98, 32), (98, 32), 1, "196"), ("v", "top", (98, -32), (98, 32), 1, "64"),
              ("h", "top", (P.X_DRIVER, 0), (P.X_WHEEL, 0), -1, f"{C:.3f}", "±0.05"),
              ("L", "top", polar(12.15, 110, (P.X_WHEEL, 0)), 70, 18, "2× Ø24.3 +0.1/0 ↓1.6 + Ø14 thru"),
              ("L", "top", (P.X_DRIVER + PT.BRK_SCREW_X[0], PT.BRK_SCREW_Y + 1.7), 120, 14, "4× Ø3.4 thru (bracket)"),
              ("v", "front", (98, 4), (98, 61), 1, "57"),
              ("v", "front", (98, 55), (98, 61), 2, "6"),
              ("v", "front", (-88, 47), (-88, 55), -1, "8", "(ribs)"),
              ("h", "front", (88, 4), (98, 4), -1, "10"),
              ("h", "right", (29, 47), (32, 47), -1, "3"),
              ("L", "front", (93, 15.7), 330, 12, "4× captive M4 nut slot 7.2×3.4 at +8")],
        notes=["Upper housing seats must be coaxial with base seats within 0.1 mm (tenon/mortise location).",
               "Print upside-down (plate on bed), 0.2 mm layers, 4 walls, 30 % infill.",
               "Fit M3 nuts (housings) and M4 nuts (walls) before assembly."])
    sp["shaft_collar"] = dict(
        cl=[("c", "top", (0, 0), 9)],
        dims=[("L", "top", polar(9, 60), 60, 10, "Ø18"), ("L", "top", polar(4.1, 210), 210, 14, "Ø8.20 +0.05/0"),
              ("v", "front", (9, 0), (9, 8), 1, "8"), ("L", "right", (0, 4), 30, 8, "M3 set screw + nut")],
        notes=["Clamps the inner-race spacer against the locating bearing; tighten after setting end float 0."])
    sp["inner_race_spacer"] = dict(
        cl=[("c", "top", (0, 0), 5.75)],
        dims=[("L", "top", polar(5.75, 60), 60, 8, "Ø11.5 (contacts inner race only)"),
              ("L", "top", polar(4.1, 210), 210, 10, "Ø8.2"), ("v", "front", (5.75, 0), (5.75, 3.5), 1, "3.5", "±0.05")],
        notes=["Passes through the Ø14 retainer bore; transmits collar clamp to bearing inner race."])
    cal_rows = ["COL  DIMPLES  BEARING BORE  PEG (JOURNAL)  DOWEL HOLE  MOTOR D-BORE"]
    for k in range(5):
        cal_rows.append(f" {k+1}      {k+1}        Ø{PT.CAL_BORES[k]:.2f}        Ø{PT.CAL_PEGS[k]:.2f}        Ø{PT.CAL_PIN_HOLES[k]:.2f}       Ø{PT.CAL_D6[k]:.1f}")
    sp["calibration_coupon"] = dict(
        dims=[("h", "top", (-65, 33), (65, 33), 1, "130"), ("v", "top", (65, -33), (65, 33), 1, "66"),
              ("h", "top", (-48, 18), (-24, 18), -1, "24", "(pitch)"),
              ("v", "front", (65, 0), (65, 6), 1, "6"), ("v", "front", (48, 0), (48, 17.9), 2, "17.9")],
        tables=[(262, 150, cal_rows)],
        notes=["Print with the SAME material/settings as the real parts. Choose the column that gives:",
               "bearing: firm hand-press; peg: bearing slides on without play; dowel: needs light press;",
               "D-bore: motor shaft slides in. Enter results in params.py (FIT_* values) and rebuild."])
    sp["bearing_20x8x8"] = dict(
        cl=[("c", "top", (0, 0), 10.1)],
        dims=[("L", "top", polar(10.1, 45), 45, 12, "Ø20.2 (verify)"), ("L", "top", polar(4, 210), 210, 12, "Ø8"),
              ("v", "front", (10.1, 0), (10.1, 8), 1, "8"),
              ("L", "top", polar(6, 120), 120, 18, f"inner race land Ø{P.BRG_IR_OD} (est.)")],
        notes=["Purchased. Non-standard size: measure OD/ID/width before printing housings.",
               "If a 608-2Z (22×8×7) is used set BRG_OD=22, BRG_W=7 and rebuild."])
    sp["dc_gear_motor"] = dict(
        cl=[("c", "top", (cx, 0), P.MOTOR_HOLE_PCD / 2)],
        dims=[("L", "top", polar(18.5, 120, (cx, 0)), 120, 10, "Ø37 gearbox"),
              ("h", "top", (cx, 0), (0, 0), -1, "7.0", "(shaft offset)"),
              ("L", "top", polar(1.5, 30, PT.motor_hole_xy()[0]), 30, 10, "6× M3 on PCD 31"),
              ("v", "front", (3, -P.MOTOR_SHAFT_L), (3, 0), 1, "15", "shaft"),
              ("L", "front", (3, -10), 0, 18, "Ø6 D-shaft, 5.5 across flat")],
        notes=["Reference envelope of a JGB37-520 type 12 V gear motor (30 rpm). Verify before ordering.",
               "Torque: >= 1 N·m rated at output; current-limit the supply (see Engineering Report §7)."])
    return sp


def build_part_drawings(log=print):
    out1 = os.path.join(ROOT, "08_TECHNICAL_DRAWINGS")
    os.makedirs(out1, exist_ok=True)
    sp = specs()
    rows = [(pid, key, name, qty, mat, src) for pid, key, name, fn, qty, mat, src, pr in PT.PART_INFO]
    rows += [(pid, key, name, qty, mat, src) for pid, key, name, fn, qty, mat, src in PT.PURCHASED_INFO]
    allc = canvas.Canvas(os.path.join(out1, "GNV_Technical_Drawings_All_Parts.pdf"), pagesize=A3)
    allc.setTitle("GNV technical drawings"); allc.setAuthor("GENEVA_MECHANISM_V1")
    _index_sheet(allc, rows)
    files = []
    for k, (pid, key, name, qty, mat, src) in enumerate(rows):
        shp = A.shape_of(key)
        sheet = f"{k + 2} / {len(rows) + 1}"
        part_sheet(allc, shp, pid, name, sp.get(key, {}), sheet, qty, mat, src)
        fn = os.path.join(out1, f"{pid}_{name.replace(' ', '_').replace(',', '').replace('/', '-').replace('Ø', 'D').replace('·', '').replace('>=', 'min')}.pdf")
        c1 = canvas.Canvas(fn, pagesize=A3); c1.setTitle(f"{pid} {name}")
        part_sheet(c1, shp, pid, name, sp.get(key, {}), "1 / 1", qty, mat, src)
        c1.save(); files.append(fn)
        log(f"  drawing {pid} {key}")
    allc.save()
    return files


def _index_sheet(c, rows):
    sh = Sheet(c, "DRAWING INDEX & GENERAL NOTES", "GNV-000-IDX", "-", "-", "-", "-", f"1 / {len(rows) + 1}")
    sh.text(30, 270, "DRAWING INDEX - SIX-SLOT EXTERNAL GENEVA MECHANISM", 13, True)
    y = 255
    sh.text(30, y, f"{'Drawing No.':<12s} {'Title':<70s} {'Qty':<4} Material / Source", 7.5, True, mono=True)
    for pid, key, name, qty, mat, src in rows:
        y -= 6
        sh.text(30, y, f"{pid:<12s} {name[:70]:<70s} {qty:<4} {mat} / {src}", 7.5, mono=True)
    y -= 14
    notes = ["All dimensions in millimetres. Third-angle projection. Views generated by exact hidden-line removal from the B-rep model.",
             "Hidden edges are dashed; centre lines are chain lines.",
             f"Key geometry: wheel Ø{P.WHEEL_OD:.0f}, centre distance {P.CENTRE_DIST:.3f}, crank radius {P.CRANK_R:.3f}, pin Ø{P.PIN_D}, slot {P.SLOT_W}.",
             "Fits given are design values for a typical FDM printer; calibrate with GNV-015 and update params.py.",
             "Source of truth: 01_FREECAD_PROJECT/source/params.py -> build_all.py regenerates every file in this package."]
    sh.text(30, y, "GENERAL NOTES", 9, True)
    for i, n in enumerate(notes):
        sh.text(30, y - 6 * (i + 1), f"{i+1}. {n}", 8)
    c.showPage()


# ======================================================================= assembly drawings
def _compound(shapes):
    comp = TopoDS_Compound(); b = BRep_Builder(); b.MakeCompound(comp)
    for s in shapes:
        b.Add(comp, s)
    return comp


def section_faces(shape, y0=0.0):
    """Faces of a solid cut at plane y = y0 (keeping y >= y0) that lie on that plane."""
    keep = cut(shape, box(-1000, y0 - 1000.0, -1000, 2000, 1000, 2000))
    polys = []
    ex = TopExp_Explorer(keep, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Plane:
            pl = s.Plane(); n = pl.Axis().Direction(); o = pl.Location()
            if abs(abs(n.Y()) - 1) < 1e-9 and abs(o.Y() - y0) < 1e-6:
                from OCP.TopAbs import TopAbs_WIRE, TopAbs_REVERSED
                from OCP.BRepTools import BRepTools_WireExplorer
                pts = []
                wx = TopExp_Explorer(f, TopAbs_WIRE)
                while wx.More():
                    w = TopoDS.Wire(wx.Current())
                    loop = []
                    we = BRepTools_WireExplorer(w, f)
                    while we.More():
                        e = we.Current()
                        c = BRepAdaptor_Curve(e)
                        d = GCPnts_QuasiUniformDeflection(c, 0.02, c.FirstParameter(), c.LastParameter())
                        seg = [(d.Value(i).X(), d.Value(i).Z()) for i in range(1, d.NbPoints() + 1)]
                        if e.Orientation() == TopAbs_REVERSED:
                            seg.reverse()
                        loop += seg
                        we.Next()
                    pts.append(loop)
                    wx.Next()
                polys.append(pts)
        ex.Next()
    return keep, polys


def build_assembly_drawings(images, log=print):
    out = os.path.join(ROOT, "09_ASSEMBLY_DRAWINGS")
    os.makedirs(out, exist_ok=True)
    fn = os.path.join(out, "GNV-000_Assembly_Drawing.pdf")
    c = canvas.Canvas(fn, pagesize=A3); c.setTitle("GNV-000 Assembly drawing")
    ins = A.instances(A.HOME_THETA)
    comp = _compound([i.shape() for i in ins])
    ballo = {}
    for i in ins:
        if i.part_id and i.part_id not in ballo:
            ballo[i.part_id] = i
    # ---------------- sheet 1: orthographic assembly with overall dimensions
    sh = Sheet(c, "GENEVA MECHANISM - GENERAL ASSEMBLY", "GNV-000 (sheet 1)", "see BOM", "1", "-", "1:2", "1 / 4",
               notes=["Home pose shown: driver at mid-dwell (θ = 180°), wheel locked.",
                      "Shaft heights measured from underside of base plate (datum A).",
                      f"Centre distance {P.CENTRE_DIST:.3f}, wheel Ø{P.WHEEL_OD:.0f}, pin circle R{P.CRANK_R:.3f}.",
                      f"Height dims (right of front view): wheel mid-plane {P.Z_WHEEL_BOT + P.WHEEL_T / 2:.1f}, bridge top {P.Z_BRIDGE_TOP:.0f}, overall incl. feet."],
               source="Assembly")
    s = 0.5
    geo = {v: hlr(comp, v) for v in ("front", "top", "right")}
    bn = {v: _bounds(g[0]) for v, g in geo.items()}
    sh.add_view("front", geo["front"][0], [], 120, 110, s, "FRONT VIEW", center=((bn["front"][0] + bn["front"][1]) / 2, (bn["front"][2] + bn["front"][3]) / 2))
    sh.add_view("top", geo["top"][0], [], 120, 225, s, "TOP VIEW", center=((bn["front"][0] + bn["front"][1]) / 2, 0))
    sh.add_view("right", geo["right"][0], [], 290, 110, s, "RIGHT SIDE VIEW", center=(0, (bn["front"][2] + bn["front"][3]) / 2))
    sh.dim("h", "front", (-100, 0), (100, 0), -1, "200", "base")
    sh.dim("h", "front", (P.X_DRIVER, 0), (P.X_WHEEL, 0), -2, f"{P.CENTRE_DIST:.3f}", "±0.05")
    zt = bn["front"][3]
    sh.dim("v", "front", (100, -P.FOOT_H), (100, zt), 1, _fmt(zt + P.FOOT_H))
    sh.dim("v", "front", (100, 0), (100, P.Z_WHEEL_BOT + P.WHEEL_T / 2), 2, _fmt(P.Z_WHEEL_BOT + P.WHEEL_T / 2))
    sh.dim("v", "front", (98, 0), (98, P.Z_BRIDGE_TOP), 3, _fmt(P.Z_BRIDGE_TOP))
    sh.dim("v", "right", (-60, 0), (-60, 6), -1, "6")
    sh.dim("h", "right", (-60, 0), (60, 0), -1, "120")
    sh.axis("front", (P.X_DRIVER, -8), (P.X_DRIVER, zt + 2)); sh.axis("front", (P.X_WHEEL, -8), (P.X_WHEEL, 86))
    sh.centre("top", (P.X_DRIVER, 0), 35); sh.centre("top", (P.X_WHEEL, 0), 50)
    # balloons on front view
    blist = ["GNV-011", "GNV-012", "GNV-010", "GNV-007", "GNV-008", "GNV-005", "GNV-006", "GNV-009", "GNV-013", "GNV-P02"]
    _balloons(sh, "front", [ballo[b] for b in blist if b in ballo], (20, 270))
    c.showPage()
    # ---------------- sheet 2: section A-A through both shaft axes
    sh = Sheet(c, "SECTION A-A THROUGH SHAFT AXES", "GNV-000 (sheet 2)", "see BOM", "1", "-", "1:1", "2 / 4",
               notes=["Section plane XZ through both shaft axes (y = 0), viewed from front.",
                      "Upper bearings are the LOCATING bearings (shoulder + spacer + collar).",
                      "Lower bearings FLOAT: 0.5 mm axial gap above inner race.",
                      "Hatched = cut material. Fasteners and dowel shown uncut."],
               source="Assembly")
    vis_all, hid_all, hatch = [], [], []
    cut_shapes = []
    for i in ins:
        if i.key.startswith(("m3", "m4")) or i.key in ("rubber_foot",):
            continue
        shp = i.shape()
        b = bbox(shp)
        if b[1] > 0.0 or b[4] < 0.0:
            cut_shapes.append(shp); continue
        keep, polys = section_faces(shp, 0.0)
        cut_shapes.append(keep)
        col = i.color()
        for pl in polys:
            hatch.append((pl, col))
    g = hlr(_compound(cut_shapes), "front", hidden=False)
    sh.add_view("front", g[0], [], 160, 155, 1.0, "SECTION A-A  (scale 1:1)", center=(-10, 60))
    for pl, col in hatch:
        _hatch(sh, "front", pl, col)
    for lbl, z in (("lower bearing (floating)", P.Z_LBRG_BOT + 4), ("upper bearing (locating)", P.Z_UBRG_BOT + 4)):
        sh.leader("front", (P.X_WHEEL + 10.1, z), 0, 52, lbl)
    sh.leader("front", (P.X_WHEEL + 4, P.Z_SPACER_TOP - 1.5), 20, 42, "inner-race spacer + collar")
    sh.leader("front", (P.X_DRIVER - 5, P.Z_UBRG_BOT), 200, 30, "shaft shoulder Ø10 -> Ø7.95")
    sh.leader("front", (P.X_DRIVER + P.CRANK_R * -1, P.Z_DISC_BOT + 8), 180, 20, "driving pin Ø4")
    sh.dim("v", "front", (P.X_WHEEL + 50, P.Z_WHEEL_BOT), (P.X_WHEEL + 50, P.Z_WHEEL_TOP), 1, "5", "wheel")
    sh.dim("v", "front", (P.X_WHEEL + 50, P.Z_DISC_TOP), (P.X_WHEEL + 50, P.Z_WHEEL_BOT), 2, "1", "gap")
    c.showPage()
    # ---------------- sheet 3: exploded view with balloons + BOM
    sh = Sheet(c, "EXPLODED ASSEMBLY & PARTS LIST", "GNV-000 (sheet 3)", "see BOM", "1", "-", "NTS", "3 / 4", source="Assembly")
    c.drawImage(images["exploded_labeled"], 22 * mm, 55 * mm, width=220 * mm, height=230 * mm, preserveAspectRatio=True, anchor="c")
    _bom_table(sh, 250, 282)
    c.showPage()
    # ---------------- sheet 4: shaded assembled iso + motion positions
    sh = Sheet(c, "ASSEMBLED ISOMETRIC & KEY POSITIONS", "GNV-000 (sheet 4)", "see BOM", "1", "-", "NTS", "4 / 4", source="Assembly")
    c.drawImage(images["assembly_labeled"], 22 * mm, 120 * mm, width=225 * mm, height=165 * mm, preserveAspectRatio=True, anchor="c")
    c.drawImage(images["motion_sequence"], 250 * mm, 120 * mm, width=158 * mm, height=165 * mm, preserveAspectRatio=True, anchor="c")
    c.drawImage(images["mechanism_iso"], 22 * mm, 55 * mm, width=225 * mm, height=62 * mm, preserveAspectRatio=True, anchor="c")
    c.showPage()
    c.save()
    log("  assembly drawing written")
    return fn


def _hatch(sh, view, wires, col):
    c = sh.c
    p = c.beginPath()
    for w in wires:
        if not w:
            continue
        x, y = sh.P(view, *w[0]); p.moveTo(x * mm, y * mm)
        for q in w[1:]:
            x, y = sh.P(view, *q); p.lineTo(x * mm, y * mm)
    c.saveState()
    c.setFillColorRGB(*(0.55 + 0.45 * np.array(col)))
    c.drawPath(p, stroke=0, fill=1, fillMode=0)
    c.clipPath(p, stroke=0, fill=0, fillMode=0)
    c.setStrokeColorRGB(0.15, 0.15, 0.15); c.setLineWidth(0.12)
    for k in range(-60, 60):
        x0 = k * 2.0
        c.line((x0) * mm, 0, (x0 + 300) * mm, 300 * mm)
    c.restoreState()


def _balloons(sh, view, insts, start):
    c = sh.c
    bx = sh.views[view]["box"]
    n = len(insts)
    for k, i in enumerate(insts):
        b = bbox(i.shape())
        p = project_point(((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2), view)
        x, y = sh.P(view, *p)
        side = -1 if k % 2 == 0 else 1
        tx = bx[0] - 14 if side < 0 else bx[1] + 14
        ty = bx[2] + (bx[3] - bx[2]) * (k // 2 + 0.5) / ((n + 1) // 2)
        c.setLineWidth(0.18); c.line(x * mm, y * mm, tx * mm, ty * mm)
        c.circle(x * mm, y * mm, 0.6 * mm, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1); c.circle(tx * mm, ty * mm, 5 * mm, stroke=1, fill=1); c.setFillColorRGB(0, 0, 0)
        c.setFont("DVB", 6.5); c.drawCentredString(tx * mm, (ty - 1.2) * mm, i.part_id.replace("GNV-", ""))


def _bom_table(sh, x, ytop):
    rows = bom_rows()
    sh.text(x, ytop, "PARTS LIST", 9, True)
    y = ytop - 6
    sh.text(x, y, f"{'ITEM':<4} {'PART No.':<8} {'DESCRIPTION':<44} {'QTY':>3} SOURCE", 5.6, True, mono=True)
    for r in rows:
        y -= 3.9
        sh.text(x, y, f"{r['item']:<4} {r['pid']:<8} {r['desc'][:44]:<44} {r['qty']:>3} {r['src']}", 5.6, mono=True)


def bom_rows():
    out = []
    k = 1
    for pid, key, name, fn, qty, mat, src, pr in PT.PART_INFO:
        out.append(dict(item=k, pid=pid, desc=name, qty=qty, src=src, mat=mat, key=key)); k += 1
    for pid, key, name, fn, qty, mat, src in PT.PURCHASED_INFO:
        out.append(dict(item=k, pid=pid, desc=name, qty=qty, src=src, mat=mat, key=key)); k += 1
    for pid, desc, qty, mat in FASTENERS:
        out.append(dict(item=k, pid=pid, desc=desc, qty=qty, src="Purchased", mat=mat, key=None)); k += 1
    return out


FASTENERS = [
    ("GNV-F01", "Socket head cap screw ISO 4762 M3x20", 16, "Steel 8.8 / A2"),
    ("GNV-F02", "Socket head cap screw ISO 4762 M3x16", 4, "Steel 8.8 / A2"),
    ("GNV-F03", "Socket head cap screw ISO 4762 M3x10", 2, "Steel 8.8 / A2"),
    ("GNV-F04", "Socket head cap screw ISO 4762 M3x8", 6, "Steel 8.8 / A2"),
    ("GNV-F05", "Socket head cap screw ISO 4762 M4x20", 4, "Steel 8.8 / A2"),
    ("GNV-F06", "Hex nut ISO 4032 M3", 28, "Steel 8 / A2"),
    ("GNV-F07", "Hex nut ISO 4032 M4", 4, "Steel 8 / A2"),
    ("GNV-F08", "Set screw ISO 4029 M3x6 cup point", 6, "Steel 45H"),
    ("GNV-F09", "Rubber bumper foot Ø15 x 6, self-adhesive", 4, "Rubber"),
]
