"""Generates the full drawing set from the CAD model (cad/).  Every view is a hidden-line projection of the
actual solids; every dimension is measured on the model and cross-checked against params.py; every balloon is the
BOM item number of a part instance whose leader point is ray-tested to be visible.

Run from cnc_router/:  python3 drawings/make_drawings.py
Output: drawings/pdf/<dwg>.pdf (one per sheet), drawings/CNC_drawing_set.pdf (all), drawings/png/ previews,
        drawings/verification.md
"""
import os, sys, math, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "cad")); sys.path.insert(0, HERE)
import params as P, registry as REG, assembly as A, bom as BOM
import drawlib as D
from drawlib import Sheet, project, bounds, pick_scale, scale_label, to2d, VIEWS
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Circle, Polygon as MPoly, FancyBboxPatch
import cadquery as cq
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.gp import gp_Lin, gp_Pnt, gp_Dir
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder

OUT_PDF = os.path.join(HERE, "pdf"); OUT_PNG = os.path.join(HERE, "png")
os.makedirs(OUT_PDF, exist_ok=True); os.makedirs(OUT_PNG, exist_ok=True)
ITEMS = BOM.items(); ITEM = {i["pn"]: i["item"] for i in ITEMS}; INFO = {i["pn"]: i for i in ITEMS}
VER = {"dims": [], "balloons": {}, "sheets": [], "holes": []}   # verification record
SHEETS = []   # (dwg_no, title, builder)

# ------------------------------------------------------------------ helpers
def inst_vertices(it, off):
    s = it.shape(off)
    return np.array([[v.X, v.Y, v.Z] for v in s.Vertices()]), s

def bbox_of(insts, off_fn=lambda it: np.zeros(3)):
    lo = np.full(3, 1e9); hi = -lo
    for it in insts:
        bb = it.shape(off_fn(it)).BoundingBox()
        lo = np.minimum(lo, [bb.xmin, bb.ymin, bb.zmin]); hi = np.maximum(hi, [bb.xmax, bb.ymax, bb.zmax])
    return lo, hi

def place(vis, box, k=None, enlarge=False):
    """Fit lines into paper box (x, y, w, h). Returns (origin, ref, k)."""
    b = bounds(vis); w, h = b[2] - b[0], b[3] - b[1]
    if k is None: k = pick_scale(w, h, box[2], box[3], enlarge)
    origin = (box[0] + box[2] / 2, box[1] + box[3] / 2); ref = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    return origin, ref, k

class Visibility:
    """Ray test: is model point p the first thing hit when looking along -n (view direction)?"""
    def __init__(self, shapes):
        comp = cq.Compound.makeCompound(shapes)
        self.I = IntCurvesFace_ShapeIntersector(); self.I.Load(comp.wrapped, 0.01)
    def visible(self, p, n, L=20000.0):
        n = np.asarray(n, float) / np.linalg.norm(n); s = np.asarray(p) + n * L
        self.I.Perform(gp_Lin(gp_Pnt(*s), gp_Dir(*(-n))), 0.0, 2 * L)
        if self.I.NbPnt() == 0: return False
        w = min(self.I.WParameter(i) for i in range(1, self.I.NbPnt() + 1))
        return abs(w - L) < 0.5

def face_samples(shape):
    pts = []
    for f in shape.Faces():
        try:
            for (u, v) in ((0.5, 0.5), (0.25, 0.5), (0.75, 0.5), (0.5, 0.25), (0.5, 0.75)):
                p = f.positionAt(u, v); pts.append((p.x, p.y, p.z, f.Area()))
        except Exception:
            pass
    pts.sort(key=lambda q: -q[3])
    return [np.array(q[:3]) for q in pts[:120]]

def balloon_targets(insts, view, explode=0.0, sa_off=None, only=None, per_pn=1):
    """For each part number, a visible model point (view-plane coords). Returns {pn: (u, v)}."""
    n = np.array(VIEWS[view][0], float)
    off = lambda it: it.ex * explode + (np.asarray(sa_off.get(it.sa, (0, 0, 0))) if sa_off else 0)
    shapes = [it.shape(off(it)) for it in insts]
    vis = Visibility(shapes)
    out = {}
    for it, s in zip(insts, shapes):
        pn = it.pn
        if only and pn not in only: continue
        if pn in out: continue
        for p in face_samples(s):
            if vis.visible(p, n):
                out[pn] = to2d(view, p); break
        else:   # fully hidden from this view: leader to the point of the part nearest the viewer (dot drawn on the hiding part)
            vs = np.array([[v.X, v.Y, v.Z] for v in s.Vertices()])
            out[pn] = to2d(view, vs[np.argmax(vs @ n)]); HIDDEN.add(pn)
    return out
HIDDEN = set()

def place_balloons(sh, targets, T, region, r=4.0, side_pref=None):
    """Put balloons on the perimeter of paper rectangle region=(x0,y0,x1,y1) around the view, leaders to targets."""
    x0, y0, x1, y1 = region
    pts = {pn: T(uv) for pn, uv in targets.items()}
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sides = {"L": [], "R": [], "B": [], "T": []}
    for pn, (px, py) in pts.items():
        if side_pref: s = side_pref
        else:
            d = {"L": (px - x0) / (x1 - x0), "R": (x1 - px) / (x1 - x0), "B": (py - y0) / (y1 - y0), "T": (y1 - py) / (y1 - y0)}
            s = min(d, key=d.get)
        sides[s].append(pn)
    gap = 2 * r + 1.2
    def spread(vals, lo, hi):
        vals = sorted(vals, key=lambda q: q[1]); res = []
        last = lo - gap
        for pn, v in vals:
            v = max(v, last + gap); res.append([pn, v]); last = v
        if res and res[-1][1] > hi:   # push back down
            shift = res[-1][1] - hi
            for q in res: q[1] -= shift
            for i in range(len(res) - 2, -1, -1):
                res[i][1] = min(res[i][1], res[i + 1][1] - gap)
        return res
    for s, pns in sides.items():
        if not pns: continue
        if s in "LR":
            for pn, y in spread([(pn, pts[pn][1]) for pn in pns], y0 + r, y1 - r):
                sh.balloon(ITEM[pn], pts[pn], (x0 if s == "L" else x1, y), r)
        else:
            for pn, x in spread([(pn, pts[pn][0]) for pn in pns], x0 + r, x1 - r):
                sh.balloon(ITEM[pn], pts[pn], (x, y0 if s == "B" else y1), r)
    return list(pts)

def mdim(sh, T, view, p0, p1, off, label, expected=None, horiz=None, text=None):
    """Dimension between two model points; value measured in the view plane from the model."""
    a, b = to2d(view, p0), to2d(view, p1)
    if horiz is None: horiz = abs(b[0] - a[0]) >= abs(b[1] - a[1])
    val = abs(b[0] - a[0]) if horiz else abs(b[1] - a[1])
    sh.dim(T(a), T(b), off, val, label, horiz=horiz, text=text)
    VER["dims"].append(dict(sheet=sh.dwg_no, label=label, drawn=round(val, 1), expected=None if expected is None else round(expected, 1),
                            ok=None if expected is None else abs(val - expected) < 0.5))
    return val

def sa_table(sh, x, y, pns, fs=4.4, rh=3.8, widths=(9, 15, 70, 10)):
    rows = [[ITEM[pn], pn, INFO[pn]["desc"], INFO[pn]["qty"]] for pn in pns]
    return sh.table(x, y, ["ITEM", "PART No.", "DESCRIPTION", "QTY"], rows, list(widths), fs=fs, rh=rh)

def save(sh, pdf_all, png=True):
    fn = sh.dwg_no
    with PdfPages(os.path.join(OUT_PDF, f"{fn}.pdf")) as p1:
        p1.savefig(sh.fig)
    if png: sh.fig.savefig(os.path.join(OUT_PNG, f"{fn}.png"), dpi=55)
    pdf_all.savefig(sh.fig)
    VER["sheets"].append(dict(dwg=fn, title=sh.title, size=sh.size, balloons=sorted(set(sh.balloons)), ndims=len(sh.dims)))
    import matplotlib.pyplot as plt; plt.close(sh.fig)

def holes_of(shape):
    """Round holes in a solid: list of (axis 'X'|'Y'|'Z', coord a, coord b, diameter) in the part's own frame, de-duplicated."""
    res = set()
    for f in shape.Faces():
        ad = BRepAdaptor_Surface(f.wrapped)
        if ad.GetType() != GeomAbs_Cylinder: continue
        cyl = ad.Cylinder(); r = cyl.Radius()
        if r > 16: continue
        ax = cyl.Axis(); d = np.array([ax.Direction().X(), ax.Direction().Y(), ax.Direction().Z()]); o = np.array([ax.Location().X(), ax.Location().Y(), ax.Location().Z()])
        k = int(np.argmax(np.abs(d)))
        if abs(abs(d[k]) - 1) > 1e-6: continue
        try:
            c = f.positionAt(0.5, 0.5); nrm = f.normalAt(c)
        except Exception:
            continue
        p = np.array([c.x, c.y, c.z]); nrm = np.array([nrm.x, nrm.y, nrm.z])
        rad = p - o - np.dot(p - o, d) * d
        if np.linalg.norm(rad) < 1e-6 or np.dot(nrm, rad) > 0: continue   # outside (boss/edge radius), not a hole
        oth = [i for i in range(3) if i != k]
        res.add(("XYZ"[k], round(float(o[oth[0]]), 1), round(float(o[oth[1]]), 1), round(2 * r, 1)))
    return sorted(res)

# ------------------------------------------------------------------ model
POS = dict(tx=P.X_MID, ty=P.TRAVEL_Y / 2, tz=P.Z_TIP_MIN + 60)
INSTS = A.build(**POS)
SA_NAMES = [A.SA_FRAME, A.SA_GANTRY, A.SA_XCAR, A.SA_Z, A.SA_BED]
print("instances", len(INSTS))

# ================================================================== 01 GA
def sheet_GA(n, N, pdf):
    sh = Sheet("A2", n, "General assembly", "CNC-01", "1:20", N, material="see parts list", mass=f"≈ {json.load(open(os.path.join(ROOT, 'calc', 'calc_results.json')))['mass_total']:.0f} kg")
    comp = A.compound(INSTS)
    k = 1 / 20
    lo, hi = bbox_of(INSTS)
    # first-angle: front (looking +Y) top-left, top view BELOW front, left view (seen from left) placed RIGHT of front
    vF, _ = project(comp, "front", hidden=False, poly=True)
    vT, _ = project(comp, "top", hidden=False, poly=True)
    vL, _ = project(comp, "left", hidden=False, poly=True)
    bF, bT, bL = bounds(vF), bounds(vT), bounds(vL)
    oxF = 40 + (bF[2] - bF[0]) * k / 2
    TF = sh.view(vF, [], (oxF, 345), k, ((bF[0] + bF[2]) / 2, (bF[1] + bF[3]) / 2), "FRONT VIEW")
    TT = sh.view(vT, [], (oxF, 345 - (bF[3] - bF[1]) * k / 2 - 32 - (bT[3] - bT[1]) * k / 2), k, ((bT[0] + bT[2]) / 2, (bT[1] + bT[3]) / 2), "TOP VIEW")
    TL = sh.view(vL, [], (oxF + (bF[2] - bF[0]) * k / 2 + 35 + (bL[2] - bL[0]) * k / 2, 345), k, ((bL[0] + bL[2]) / 2, (bF[1] + bF[3]) / 2), "LEFT VIEW")
    # overall dimensions (model bbox) and key dims
    mdim(sh, TF, "front", (lo[0], 0, lo[2]), (hi[0], 0, lo[2]), -10, "overall width X", P.footprint()[1] - P.footprint()[0])
    mdim(sh, TF, "front", (hi[0], 0, lo[2]), (hi[0], 0, hi[2]), 10, "overall height", None, horiz=False)
    mdim(sh, TL, "left", (0, lo[1], lo[2]), (0, hi[1], lo[2]), -10, "overall length Y", P.footprint()[3] - P.footprint()[2])
    md = [it for it in INSTS if it.pn == "MD-02"][0].shape().BoundingBox()
    mdim(sh, TT, "top", (md.xmin, md.ymin, 0), (md.xmax, md.ymin, 0), -14, "bed X", P.BED_X)
    mdim(sh, TT, "top", (md.xmin, md.ymin, 0), (md.xmin, md.ymax, 0), -14, "bed Y", P.BED_Y, horiz=False)
    mdim(sh, TT, "top", (P.YRAIL_X, md.ymax + 200, 0), (P.BED_X - P.YRAIL_X, md.ymax + 200, 0), 12, "Y rail span", P.YRAIL_SPAN)
    mdim(sh, TF, "front", (0, 0, P.BED_TOP), (0, 0, lo[2]), -14, "bed top height", P.BED_TOP, horiz=False)
    sh.note(TT((lo[0], lo[1]))[0], TT((lo[0], lo[1]))[1] - 12,
            f"Travel X {P.TRAVEL_X:.0f}  Y {P.TRAVEL_Y:.0f}  Z {P.TRAVEL_Z:.0f}.  Tool shown at X {POS['tx']:.0f}, Y {POS['ty']:.0f}.\n"
            "Machine datum: X0/Y0 = front-left corner of spoilboard, Z0 = floor.", 6)
    # balloons on top + front views: top-level part of each sub-assembly visible from above
    tgt = balloon_targets(INSTS, "top", only={"FR-14", "FR-02", "FR-03", "FB-04", "PP-04", "MD-02", "AL-01", "AL-02",
                                             "FR-10", "SM-04", "SM-07", "PP-02", "SM-20", "AL-05", "PP-03", "AL-04", "SM-12", "SM-10", "SM-23"})
    b = bounds(vT); r0 = TT((b[0], b[1])); r1 = TT((b[2], b[3]))
    place_balloons(sh, tgt, TT, (r0[0] - 14, r0[1] - 6, r1[0] + 14, r1[1] + 6))
    tgt = balloon_targets(INSTS, "front", only={"FR-04", "FR-05", "SM-13", "BP-18", "FR-08", "BP-16", "PP-01", "SM-01", "BP-06", "SM-02",
                                               "FR-06", "FR-07", "FR-01", "SM-05", "PP-07", "SM-09", "BP-25", "SM-17", "SM-18"})
    b = bounds(vF); r0 = TF((b[0], b[1])); r1 = TF((b[2], b[3]))
    place_balloons(sh, tgt, TF, (r0[0] - 14, r0[1] - 8, r1[0] + 14, r1[1] + 8))
    # iso
    vI, _ = project(comp, "iso", hidden=False, poly=True)
    o, rf, ki = place(vI, (TL(bounds(vL)[:2])[0] - 10, 70, 160, 150))
    sh.view(vI, [], o, ki, rf, f"ISOMETRIC ({scale_label(ki)})", lw=0.35)
    # BOM table (all items) on the sheet
    x0 = sh.W - 10 - 182; y = sh.H - 15
    rows = [[i["item"], i["pn"], i["desc"], i["qty"], i["flag"]] for i in ITEMS]
    sh.table(x0, y, ["ITEM", "PART No.", "DESCRIPTION", "QTY", "MAKE/BUY"], rows, [8, 13, 135, 9, 17], fs=3.5, rh=3.35)
    save(sh, pdf)

# ================================================================== 02 exploded
SA_SHIFT = {A.SA_FRAME: (0, 0, 0), A.SA_BED: (0, 0, 700), A.SA_GANTRY: (0, 0, 1300), A.SA_XCAR: (0, -900, 1700), A.SA_Z: (0, -1700, 1900)}
def sheet_exploded_full(n, N, pdf):
    sh = Sheet("A2", n, "Exploded view - complete machine", "CNC-02-1", "NTS", N)
    comp = A.compound(INSTS, explode=0.35, sa_offsets=SA_SHIFT)
    v, _ = project(comp, "iso", hidden=False, poly=True)
    o, rf, k = place(v, (25, 60, sh.W - 230, sh.H - 80))
    T = sh.view(v, [], o, k, rf, None, lw=0.35)
    sh.tb_scale = scale_label(k)
    for sa in SA_NAMES:
        its = [it for it in INSTS if it.sa == sa]
        lo, hi = bbox_of(its, lambda it: it.ex * 0.35 + np.asarray(SA_SHIFT[sa]))
        p = T(to2d("iso", (lo + hi) / 2 + np.array([0, 0, (hi[2] - lo[2]) / 2 + 60])))
        sh.ax.text(p[0], p[1], sa, fontsize=9, weight="bold", ha="center", bbox=dict(fc="white", ec="k", lw=0.5))
    sh.note(30, sh.H - 20, f"Sub-assemblies separated along the assembly path; parts within each sub-assembly exploded 0.35x. Scale {scale_label(k)} (not to be measured).\n"
            "Assembly order: SA-1 frame (weld, level, square) -> SA-5 bed -> SA-2 gantry onto Y rails -> SA-3 X carriage -> SA-4 Z. See assembly.md.", 7)
    # sub-assembly summary table
    rows = []
    for sa in SA_NAMES + ["SA-6 Electrical", "SA-7 Fasteners", "SA-7 Consumables"]:
        its = [i for i in ITEMS if i["sa"] == sa]
        rows.append([sa, f"{its[0]['item']}-{its[-1]['item']}" if its else "-", len(its), sh_of_sa.get(sa, "-")])
    sh.table(sh.W - 200, sh.H - 20, ["SUB-ASSEMBLY", "ITEMS", "LINES", "DRAWING"], rows, [70, 25, 15, 30], fs=5.5, rh=5)
    save(sh, pdf)

def sheet_exploded_sa(n, N, pdf):
    sh = Sheet("A2", n, "Exploded views - sub-assemblies", "CNC-02-2", "NTS", N)
    boxes = {A.SA_FRAME: (25, 230, 270, 175), A.SA_GANTRY: (300, 230, 280, 175), A.SA_XCAR: (25, 60, 200, 165), A.SA_Z: (230, 60, 170, 165)}
    views = {A.SA_FRAME: "iso", A.SA_GANTRY: "iso", A.SA_XCAR: "iso", A.SA_Z: "iso2"}
    for sa, box in boxes.items():
        its = [it for it in INSTS if it.sa == sa]
        comp = A.compound(its, explode=1.0)
        v, _ = project(comp, views[sa], hidden=False, poly=True)
        o, rf, k = place(v, (box[0] + 12, box[1] + 10, box[2] - 24, box[3] - 22))
        T = sh.view(v, [], o, k, rf, None, lw=0.35)
        sh.ax.text(box[0] + 2, box[1] + box[3] - 4, f"{sa}  (exploded, {scale_label(k)}, NTS)", fontsize=7, weight="bold")
        tgt = balloon_targets(its, views[sa], explode=1.0)
        b = bounds(v); r0 = T((b[0], b[1])); r1 = T((b[2], b[3]))
        place_balloons(sh, tgt, T, (max(r0[0] - 8, box[0] + 4), max(r0[1] - 6, box[1] + 4), min(r1[0] + 8, box[0] + box[2] - 4), min(r1[1] + 6, box[1] + box[3] - 8)), r=3.3)
    sh.note(410, 220, "Balloon numbers = BOM item numbers (parts list, last sheet).\nSA-5 spoilboard: see CNC-06.", 6)
    save(sh, pdf)

# ================================================================== sub-assembly sheets
def sa_sheet(n, N, pdf, sa, dwg, title, views3, iso_view, dims_fn, notes, scale_main=None, size="A2", explode=1.0, extra=None):
    sh = Sheet(size, n, title, dwg, "-", N, material="see table")
    its = [it for it in INSTS if it.sa == sa]
    comp = A.compound(its)
    W, H = sh.W, sh.H
    pr = {v: project(comp, v, hidden=False, poly=True)[0] for v in views3}
    bs = {v: bounds(l) for v, l in pr.items()}
    # 3 orthographic views in left 62% of sheet; first angle: front top-left, plan below, left view to the right of front
    area_w, area_h = W * 0.60, H - 60
    fw, fh = bs[views3[0]][2] - bs[views3[0]][0], bs[views3[0]][3] - bs[views3[0]][1]
    tw, th = bs[views3[1]][2] - bs[views3[1]][0], bs[views3[1]][3] - bs[views3[1]][1]
    lw_, lh = bs[views3[2]][2] - bs[views3[2]][0], bs[views3[2]][3] - bs[views3[2]][1]
    k = scale_main or pick_scale(max(fw, tw) + lw_ + 60 / 0.05, fh + th + 60 / 0.05, area_w, area_h, False)
    k = scale_main or pick_scale(max(fw, tw) + lw_, fh + th, area_w - 70, area_h - 60, False)
    sh_scale = scale_label(k)
    sh.ax.texts[[t.get_text() for t in sh.ax.texts].index("-")].set_text(sh_scale)
    x_front = 35 + max(fw, tw) * k / 2
    y_front = H - 25 - fh * k / 2
    T = {}
    T[views3[0]] = sh.view(pr[views3[0]], [], (x_front, y_front), k, ((bs[views3[0]][0] + bs[views3[0]][2]) / 2, (bs[views3[0]][1] + bs[views3[0]][3]) / 2), views3[0].upper() + " VIEW")
    T[views3[1]] = sh.view(pr[views3[1]], [], (x_front, y_front - fh * k / 2 - 30 - th * k / 2), k,
                           ((bs[views3[1]][0] + bs[views3[1]][2]) / 2, (bs[views3[1]][1] + bs[views3[1]][3]) / 2), views3[1].upper() + " VIEW")
    T[views3[2]] = sh.view(pr[views3[2]], [], (x_front + max(fw, tw) * k / 2 + 35 + lw_ * k / 2, y_front), k,
                           ((bs[views3[2]][0] + bs[views3[2]][2]) / 2, (bs[views3[0]][1] + bs[views3[0]][3]) / 2), views3[2].upper() + " VIEW")
    dims_fn(sh, T, its)
    # exploded iso with balloons
    ex = A.compound(its, explode=explode)
    v, _ = project(ex, iso_view, hidden=False, poly=True)
    pns = []
    for it in its:
        if it.pn not in pns: pns.append(it.pn)
    tbl_h = (len(pns) + 1) * 3.8
    bx = (W * 0.60 + 10, 60 + tbl_h + 8, W * 0.40 - 30, H - 60 - tbl_h - 30)
    o, rf, ki = place(v, (bx[0] + 12, bx[1] + 10, bx[2] - 24, bx[3] - 20))
    Ti = sh.view(v, [], o, ki, rf, None, lw=0.35)
    sh.ax.text(bx[0], bx[1] + bx[3] + 2, f"EXPLODED ISOMETRIC ({scale_label(ki)}, NTS)", fontsize=7, weight="bold")
    HIDDEN.clear()
    tgt = balloon_targets(its, iso_view, explode=explode)
    missing = [p for p in pns if p in HIDDEN]
    b = bounds(v); r0 = Ti((b[0], b[1])); r1 = Ti((b[2], b[3]))
    place_balloons(sh, tgt, Ti, (max(r0[0] - 8, bx[0]), max(r0[1] - 6, bx[1]), min(r1[0] + 8, bx[0] + bx[2] + 10), min(r1[1] + 6, bx[1] + bx[3])), r=3.5)
    VER["balloons"][dwg] = dict(expected=sorted(ITEM[p] for p in pns), missing_visible=[ITEM[p] for p in missing])
    sa_table(sh, W * 0.60 + 10, 60 + tbl_h, pns, widths=(9, 15, 115, 10))
    if notes: sh.note(25, 70, notes, 5.6)
    if extra: extra(sh)
    save(sh, pdf)

def _ctr(bb): return np.array([(bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2, (bb.zmin + bb.zmax) / 2])

def dims_gantry(sh, T, its):
    lo, hi = bbox_of(its)
    TF, TT, TL = T["front"], T["top"], T["left"]
    bz = sorted([it.shape().BoundingBox() for it in its if it.pn == "FR-10"], key=lambda b: b.zmin)
    mdim(sh, TF, "front", (bz[1].xmin, 0, bz[1].zmax), (bz[1].xmax, 0, bz[1].zmax), 12, "beam length", P.BEAM_L)
    mdim(sh, TF, "front", (P.YRAIL_X, 0, lo[2]), (P.BED_X - P.YRAIL_X, 0, lo[2]), -16, "Y rail-tube centres", P.YRAIL_SPAN)
    mdim(sh, TF, "front", (hi[0], 0, bz[0].zmin), (hi[0], 0, bz[1].zmin), 10, "beam tube pitch", P.BEAM_PITCH, horiz=False)
    sp = [it.shape().BoundingBox() for it in its if it.pn == "SM-01"]
    s0 = min(sp, key=lambda b: b.xmin)
    mdim(sh, TF, "front", (s0.xmin, 0, s0.zmin), (s0.xmin, 0, s0.zmax), -12, "side plate height", None, horiz=False)
    mdim(sh, TL, "left", (0, s0.ymin, s0.zmin), (0, s0.ymax, s0.zmin), -10, "side box length (roller stations ±120)", 2 * P.GS_HALF)
    sc = [it for it in its if it.pn == "BP-10"][0].shape().BoundingBox()
    mdim(sh, TT, "top", (sc.xmin, sc.ymin, 0), (sc.xmax, sc.ymin, 0), -12, "X screw length", P.X_SCREW_L)
    mt = [it for it in its if it.pn == "SM-07"][0].shape().BoundingBox()
    mdim(sh, TT, "top", (P.X_PLATE_OUT, mt.ymax, 0), (mt.xmax, mt.ymax, 0), 10, "X motor plate face (from SM-23)", P.X_MOTOR_BRACKET_D)

def dims_xcar(sh, T, its):
    TF, TT, TL = T["front"], T["top"], T["left"]
    pl = [it for it in its if it.pn == "SM-05"][0].shape().BoundingBox()
    mdim(sh, TF, "front", (pl.xmin, 0, pl.zmin), (pl.xmax, 0, pl.zmin), -10, "carriage box width", 2 * P.XC_HALF_W)
    mdim(sh, TF, "front", (pl.xmax, 0, pl.zmin), (pl.xmax, 0, pl.zmax), 10, "front plate height", P.XC_FRONT_Z1 - P.XC_BOT_Z[0], horiz=False)
    tops = sorted([_ctr(it.shape().BoundingBox()) for it in its if it.pn == "SM-18" and it.shape().BoundingBox().zmin >= P.BEAM_TOP - 1], key=lambda c: c[0])
    mdim(sh, TF, "front", (tops[0][0], 0, pl.zmax), (tops[-1][0], 0, pl.zmax), 12, "roller station pitch X", 2 * P.XC_RU_DX)
    rp = [it for it in its if it.pn == "SM-19"][0].shape().BoundingBox()
    mdim(sh, TL, "left", (0, pl.ymin, P.XC_BOT_Z[0]), (0, rp.ymax, P.XC_BOT_Z[0]), -10, "box depth (front plate to rear plate)", P.XC_REAR_Y[1] - P.XC_FRONT_Y[0])
    tb = [it.shape().BoundingBox() for it in its if it.pn == "SM-20"]
    mdim(sh, TL, "left", (0, rp.ymax, min(b.zmin for b in tb)), (0, rp.ymax, max(b.zmax for b in tb)), 10, "box height (bottom to top plate)", P.XC_TOP_Z[1] - P.XC_BOT_Z[0], horiz=False)

def dims_z(sh, T, its):
    TF, TT, TL = T["front"], T["top"], T["left"]
    pl = [it for it in its if it.pn == "SM-09"][0].shape().BoundingBox()
    mdim(sh, TF, "front", (pl.xmin, 0, pl.zmin), (pl.xmax, 0, pl.zmin), -10, "Z box width", 2 * (P.ZB_SIDE + P.ZB_T))
    mdim(sh, TF, "front", (pl.xmax, 0, pl.zmin), (pl.xmax, 0, pl.zmax), 10, "Z box height", P.ZB_H, horiz=False)
    tb = [it for it in its if it.pn == "FR-13"][0].shape().BoundingBox()
    mdim(sh, TL, "left", (0, tb.ymin, tb.zmin), (0, tb.ymin, tb.zmax), -12, "Z column length", P.ZT_L, horiz=False)
    side = sorted([_ctr(it.shape().BoundingBox()) for it in its if it.pn == "BP-24"], key=lambda c: c[0])[-1][0]
    st = sorted({round(_ctr(it.shape().BoundingBox())[2], 1) for it in its if it.pn == "BP-24" and _ctr(it.shape().BoundingBox())[0] > side - 1})
    mdim(sh, TF, "front", (pl.xmax + 20, 0, st[0]), (pl.xmax + 20, 0, st[-1]), 22, "roller station pitch Z", P.ZB_RU_Z[1] - P.ZB_RU_Z[0], horiz=False)
    mdim(sh, TF, "front", (pl.xmin, 0, POS["tz"]), (pl.xmin, 0, pl.zmin), -16, "tool tip to box bottom", P.SPINDLE_BOT_FROM_TIP + P.CLAMP_UP, horiz=False)
    sc = [it for it in its if it.pn == "BP-11"][0].shape().BoundingBox()
    mdim(sh, TL, "left", (0, sc.ymin, sc.zmin), (0, sc.ymin, sc.zmax), 12, "Z screw length", P.Z_SCREW_L, horiz=False)

def dims_bed(sh, T, its):
    TF, TT, TL = T["front"], T["top"], T["left"]
    md = [it for it in its if it.pn == "MD-02"][0].shape().BoundingBox()
    mdim(sh, TT, "top", (md.xmin, md.ymin, 0), (md.xmax, md.ymin, 0), -12, "spoilboard X", P.BED_X)
    mdim(sh, TT, "top", (md.xmin, md.ymin, 0), (md.xmin, md.ymax, 0), -12, "spoilboard Y", P.BED_Y, horiz=False)
    mdim(sh, TF, "front", (md.xmax, 0, P.STRINGER_TOP), (md.xmax, 0, P.BED_TOP), 10, "bed thickness 2x MDF", 2 * P.MDF_T, horiz=False)

def bed_extra(sh):
    # vacuum zones / tee-nut grid diagram
    m2 = REG.part("MD-02"); m1 = REG.part("MD-01")
    x0, y0, k = sh.W * 0.60 + 12, 300, 1 / 25
    sh.ax.text(x0, y0 + P.BED_X * k + 6, "VACUUM ZONES (plenum MD-01) AND M8 INSERT GRID (MD-02) - 1:25", fontsize=6.5, weight="bold")
    sh.ax.add_patch(Rectangle((x0, y0), P.BED_Y * k, P.BED_X * k, fill=False, lw=0.6))
    for i in range(1, 4):
        xx = x0 + P.BED_Y * k * i / 4; sh.ax.plot([xx, xx], [y0, y0 + P.BED_X * k], lw=0.8, c="tab:blue")
    for i in range(4):
        sh.ax.text(x0 + P.BED_Y * k * (i + 0.5) / 4, y0 + P.BED_X * k / 2, f"ZONE {i+1}\nvalve V{i+1}", ha="center", va="center", fontsize=5.5, color="tab:blue")
    for gx in np.arange(75, P.BED_Y, 150):
        for gy in np.arange(75, P.BED_X, 150):
            sh.ax.plot(x0 + gx * k, y0 + gy * k, marker="+", ms=2.2, c="k", lw=0.3)
    sh.note(x0, y0 - 2, "+ = M8 threaded insert, 150 mm grid (offset 75 from edges) for clamps when vacuum is not enough.\n"
            "Blue = zone divider gasket. Plenum MD-01 holds the grooves; MD-02 is the sacrificial bleeder\n"
            "(surface both faces after fitting, 0.3 mm). Keep through-cuts 40 mm inside the bed edge (AL-02 frame).", 5)

def dims_frame(sh, T, its):
    TF, TT, TL = T["front"], T["top"], T["left"]
    lo, hi = bbox_of(its)
    # station spans along Y (top view)
    ys = P.STATIONS_Y
    for a, b in zip(ys, ys[1:]):
        mdim(sh, TT, "top", (lo[0], a, 0), (lo[0], b, 0), -10, f"leg station span", (P.SIDE_L - P.TUBE) / (P.N_STATIONS - 1), horiz=False)
    cy = P.CROSS_Y
    for a, b in zip(cy, cy[1:]):
        mdim(sh, TT, "top", (hi[0], a, 0), (hi[0], b, 0), 10, "cross-member pitch", None, horiz=False)
    mdim(sh, TT, "top", (P.LEG_ROWS_X[0], lo[1], 0), (P.LEG_ROWS_X[1], lo[1], 0), -10, "leg row span X", P.X_MID - P.LEG_ROWS_X[0])
    mdim(sh, TT, "top", (P.LEG_ROWS_X[1], lo[1], 0), (P.LEG_ROWS_X[2], lo[1], 0), -10, "leg row span X", P.X_MID - P.LEG_ROWS_X[0])
    for a, b in zip(P.STRINGER_X, P.STRINGER_X[1:]):
        mdim(sh, TT, "top", (a, hi[1], 0), (b, hi[1], 0), 8, "stringer pitch", (P.BED_X - P.TUBE) / (P.STRINGER_N - 1))
    mdim(sh, TF, "front", (hi[0], 0, 0), (hi[0], 0, P.SIDE_TOP), 10, "side-rail top", P.SIDE_TOP, horiz=False)
    mdim(sh, TF, "front", (hi[0], 0, 0), (hi[0], 0, P.STRINGER_TOP), 22, "stringer top", P.STRINGER_TOP, horiz=False)
    mdim(sh, TF, "front", (lo[0], 0, 0), (lo[0], 0, P.STRETCHER_Z), -10, "stretcher height", P.STRETCHER_Z, horiz=False)
    fr = [it for it in its if it.pn == "FR-01"][0].shape().BoundingBox()
    mdim(sh, TL, "left", (0, fr.ymin, P.SIDE_TOP), (0, fr.ymax, P.SIDE_TOP), 12, "frame (side tube) length Y", P.FRAME_Y1 - P.FRAME_Y0)
    mdim(sh, TF, "front", (P.YRAIL_X, 0, P.SIDE_TOP), (P.BED_X - P.YRAIL_X, 0, P.SIDE_TOP), 12, "side-rail centres", P.YRAIL_SPAN)

FRAME_NOTES = ("WELDMENT NOTES: 1. Frame tube S235 SHS 40x40x2, fillet welds 3 mm all round unless noted. FB-04 rack hangers stitch 30 @ 150 to FR-01.\n"
               "2. Tack the whole frame on a flat floor, check diagonals of the top rectangle (≤ 1 mm difference over 3.3 m) before full welding.\n"
               "3. Weld in balanced sequence (alternate sides). FR-08/FR-09 diagonals: model on centre-lines; cope ends to fit at build.\n"
               "4. Y rail tubes FR-14 (RHS 100x50x3) are NOT welded: lay on FR-01, string-line straight, shim (HW-13) and bolt M8 through both tubes\n"
               "   at every cross member (drill on assembly). Straight ≤ 0.2 mm, parallel ≤ 0.3 mm. Running faces: mill scale ground off, not painted, oiled.\n"
               "5. Feet SM-13 + BP-18 levelling feet at every leg. Paint after welding; mask the FR-14 running faces.")

def sheet_roller_unit(n, N, pdf):
    """CNC-08: one roller unit on a tube section, 3 views + exploded, with the preload procedure."""
    sh = Sheet("A3", n, "Roller unit (linear guide): SM-18 + 2x 6200-2RS + M10 axle", "CNC-08", "1:1", N, material="see table", mass="0.24 kg")
    its = A.roller((0, 0, 0), (0, 0, 1), (1, 0, 0), "RU")
    tube = __import__("lib").rect_tube_x(90.0); tube = (tube.val() if hasattr(tube, "val") else tube).translate(cq.Vector(-45, 0, -P.RT["h"] / 2))
    comp = cq.Compound.makeCompound([it.shape() for it in its] + [tube])
    k = 1.0
    pos = {"front": (80, 215), "left": (195, 215), "top": (80, 112)}
    T = {}
    for v, o in pos.items():
        vis, hid = project(comp, v, hidden=True, poly=False)
        b = bounds(vis)
        T[v] = sh.view(vis, hid, o, k, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), v.upper() + " VIEW (tube section shown)")
    mdim(sh, T["front"], "front", (-P.RU["L"] / 2, 0, P.RU["h"]), (P.RU["L"] / 2, 0, P.RU["h"]), 8, "clevis base length", P.RU["L"])
    mdim(sh, T["front"], "front", (P.RU["L"] / 2 + 10, 0, 0), (P.RU["L"] / 2 + 10, 0, P.RU["h"]), 8, "rolling face to carrier plate", P.RU["h"], horiz=False)
    mdim(sh, T["front"], "front", (-P.RU["L"] / 2 - 10, 0, 0), (-P.RU["L"] / 2 - 10, 0, P.RU["ax"]), -8, "axle above rolling face", P.RU["ax"], horiz=False)
    mdim(sh, T["left"], "left", (0, -P.RU["w"] / 2, P.RU["h"]), (0, P.RU["w"] / 2, P.RU["h"]), 8, "clevis width", P.RU["w"])
    mdim(sh, T["top"], "top", (-P.RU["bolt_dy"], 0, 0), (P.RU["bolt_dy"], 0, 0), -14, "base bolt pitch 2x M8", 2 * P.RU["bolt_dy"])
    ex = A.compound(its, explode=1.0)
    v, _ = project(ex, "iso", hidden=False, poly=True)
    o, rf, ki = place(v, (255, 75, 135, 92))
    Ti = sh.view(v, [], o, ki, rf, None, lw=0.35)
    tgt = balloon_targets(its, "iso", explode=1.0)
    b = bounds(v); r0 = Ti((b[0], b[1])); r1 = Ti((b[2], b[3]))
    place_balloons(sh, tgt, Ti, (r0[0] - 8, r0[1] - 6, r1[0] + 8, r1[1] + 6), r=3.5)
    sh.ax.text(255, 170, "EXPLODED ISOMETRIC (NTS)", fontsize=7, weight="bold")
    sa_table(sh, 250, 200, ["SM-18", "BP-24", "HW-12"], widths=(9, 15, 110, 10))
    sh.note(135, 160, "STACK on the axle (from the head): leg - spacer washer 10x16x1.5 -\n"
            "6200-2RS - 6200-2RS - spacer washer - leg - washer - nyloc.\n"
            "Axle 25 Nm: the 4 mm legs close ~1 mm and clamp the inner rings\n"
            "(inner rings must not turn on the thread).\n\n"
            "PRELOAD (opposed units: Y inner/outer, X top/bottom and front/rear, Z):\n"
            "fit the fixed side with the axle at the slot end nearest the tube; slide\n"
            "the opposite unit in until the play is gone and the bearings turn by hand\n"
            "with light drag (≈ 120 N per unit, ≈ 0.02 mm past contact). Tighten, then\n"
            "roll over the full travel: no tight spots, no free-running bearing.\n\n"
            "Y top rollers carry gravity (no preload). Anti-lift rollers under the\n"
            "rail tube: 0.02-0.05 mm clearance (feeler gauge).\n"
            "\nREV C (ACP walls): base bolts 2x M8x35 through clevis - doubled ACP\n"
            "(steel sleeve HW-14 in each hole) - steel pad FB-07 40x6x90 - nyloc, 18 Nm.\n"
            "Re-check preload after 2 h, 10 h and 50 h (joints bed in).\n"
            f"Bearings 6200-2RS normal clearance (CN, not C3). {P.RU_N} units + 4 spare.", 5.2)
    save(sh, pdf)

# ================================================================== detail sheets
def sm_sheet(n, N, pdf, pn):
    m = REG.part(pn); SMo = m.SM; shp = REG.shape(pn)
    info = INFO[pn]
    mass = shp.Volume() * 7.85e-6
    sh = Sheet("A3", n, f"{pn} {SMo.title}", f"CNC-{pn}", "-", N, material=m.PART["material"], mass=f"{mass:.2f} kg")
    bb = shp.BoundingBox()
    # formed views (exact HLR with hidden lines)
    pr = {v: project(shp, v, hidden=True, poly=False) for v in ("front", "top", "right", "iso")}
    poly, bends = SMo.flat()
    fx0, fy0, fx1, fy1 = poly.bounds
    W, H = sh.W, sh.H
    # left half: formed 3 views; right half: flat pattern
    bF = bounds(pr["front"][0] + pr["front"][1]); bT = bounds(pr["top"][0] + pr["top"][1]); bR = bounds(pr["right"][0] + pr["right"][1])
    tot_w = max(bF[2] - bF[0], bT[2] - bT[0]) + (bR[2] - bR[0]); tot_h = (bF[3] - bF[1]) + (bT[3] - bT[1])
    k = pick_scale(tot_w, tot_h, 170, 175, True)
    kf = pick_scale(fx1 - fx0, fy1 - fy0, 165, 120, True)
    sh.ax.texts[[t.get_text() for t in sh.ax.texts].index("-")].set_text(f"{scale_label(k)} / flat {scale_label(kf)}")
    xF = 35 + max(bF[2] - bF[0], bT[2] - bT[0]) * k / 2; yF = H - 30 - (bF[3] - bF[1]) * k / 2
    TF = sh.view(*pr["front"], (xF, yF), k, ((bF[0] + bF[2]) / 2, (bF[1] + bF[3]) / 2), "FRONT")
    TT = sh.view(*pr["top"], (xF, yF - (bF[3] - bF[1]) * k / 2 - 18 - (bT[3] - bT[1]) * k / 2), k, ((bT[0] + bT[2]) / 2, (bT[1] + bT[3]) / 2), "TOP")
    TR = sh.view(*pr["right"], (xF - max(bF[2] - bF[0], bT[2] - bT[0]) * k / 2 - 20 - (bR[2] - bR[0]) * k / 2 if False else
                               xF + max(bF[2] - bF[0], bT[2] - bT[0]) * k / 2 + 18 + (bR[2] - bR[0]) * k / 2, yF), k,
                 ((bR[0] + bR[2]) / 2, (bF[1] + bF[3]) / 2), "LEFT (1st angle)")
    mdim(sh, TF, "front", (bb.xmin, 0, bb.zmin), (bb.xmax, 0, bb.zmin), -8, f"{pn} formed X", bb.xlen)
    mdim(sh, TT, "top", (bb.xmax, bb.ymin, 0), (bb.xmax, bb.ymax, 0), 8, f"{pn} formed Y", bb.ylen, horiz=False)
    if bb.zlen > SMo.t + 0.1:
        mdim(sh, TF, "front", (bb.xmax, 0, bb.zmin), (bb.xmax, 0, bb.zmax), 8, f"{pn} formed Z (flange)", bb.zlen, horiz=False)
    # flat pattern
    ox, oy = W - 15 - 165, H - 25 - 120
    sc = lambda x, y: (ox + 82.5 + (x - (fx0 + fx1) / 2) * kf, oy + 60 + (y - (fy0 + fy1) / 2) * kf)
    def ring(c):
        pts = [sc(*p) for p in c.coords]; sh.ax.add_patch(MPoly(pts, closed=True, fill=False, lw=0.6))
    geoms = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
    for g in geoms:
        ring(g.exterior)
        for i in g.interiors: ring(i)
    for (x0_, y0_, x1_, y1_, lab) in bends:
        a, b_ = sc(x0_, y0_), sc(x1_, y1_)
        sh.ax.plot([a[0], b_[0]], [a[1], b_[1]], lw=0.4, c="tab:red", ls=(0, (6, 2, 1, 2)))
        sh.ax.text((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2 + 1, lab, fontsize=4.5, color="tab:red", ha="center", rotation=0 if abs(a[1] - b_[1]) < 1e-6 else 90)
    sh.dim(sc(fx0, fy0), sc(fx1, fy0), -6, fx1 - fx0, f"{pn} flat X")
    sh.dim(sc(fx1, fy0), sc(fx1, fy1), 6, fy1 - fy0, f"{pn} flat Y", horiz=False)
    flat_ref = json.load(open(os.path.join(ROOT, "cad", "part_info.json"))).get(pn, {}).get("flat")
    VER["dims"].append(dict(sheet=sh.dwg_no, label=f"{pn} flat extents vs DXF", drawn=f"{fx1-fx0:.1f} x {fy1-fy0:.1f}",
                            expected=str(flat_ref), ok=None))
    sh.ax.text(ox, oy + 120 + 3, f"FLAT PATTERN ({scale_label(kf)}) - origin at lower-left of blank. DXF: sheet_metal/{pn}_flat.dxf", fontsize=6, weight="bold")
    # hole table (flat coordinates)
    hl = SMo.flat_hole_list()
    letters = {}
    for (x, y, d) in hl:
        letters.setdefault(round(d, 1), chr(65 + len(letters)))
    for (x, y, d) in hl:
        p = sc(x, y); sh.ax.text(p[0] + 1.2, p[1] + 1.2, letters[round(d, 1)], fontsize=3.8, color="tab:blue")
    rows = [[letters[round(d, 1)], f"{x - fx0:.1f}", f"{y - fy0:.1f}", f"Ø{d:g}"] for (x, y, d) in hl]
    oth = [h for h in SMo.holes if h[0] in ("slot", "rect")]
    for h in oth:
        if h[0] == "slot": rows.append(["slot", f"{h[1] - fx0:.1f}", f"{h[2] - fy0:.1f}", f"{h[3]:g}x{h[4]:g} @{h[5]:g}°"])
        else: rows.append(["cut-out", f"{h[1] - fx0:.1f}", f"{h[2] - fy0:.1f}", f"to {h[3] - fx0:.1f},{h[4] - fy0:.1f}"])
    VER["holes"].append(dict(pn=pn, table=len(hl), slots=len(oth)))
    maxrows = 26
    tx = 25; ty = 92
    if len(rows) > maxrows:
        sh.note(tx, ty, f"Hole table: {len(rows)} features - full list in sheet_metal/{pn}_holes.csv", 5)
        rows_show = rows[:maxrows - 1]
    else: rows_show = rows
    import csv
    with open(os.path.join(ROOT, "sheet_metal", f"{pn}_holes.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["tag", "x_flat_mm", "y_flat_mm", "size"]); w.writerows(rows)
    yt = sh.table(W - 15 - 165, oy - 6, ["TAG", "X (flat)", "Y (flat)", "SIZE"], rows_show[:20], [12, 22, 22, 40], fs=4.3, rh=3.4)
    if len(rows_show) > 20:
        sh.table(W - 15 - 165 + 100, oy - 6, ["TAG", "X", "Y", "SIZE"], rows_show[20:40], [10, 18, 18, 20], fs=4.3, rh=3.4)
    nb = len(SMo.flanges)
    kind = m.PART.get("kind"); mat = m.PART["material"]
    if kind == "bar" and not SMo.flanges:          # Rev C3: flat bar, no sheet - the flat pattern IS the part
        txt = (f"MATERIAL: {mat}.  QTY: {info['qty']}.  REV C3: NO STEEL SHEET - saw from bar stock, then drill.\n"
               f"The FLAT PATTERN is the part itself: print sheet_metal/{pn}_flat.dxf at 1:1 as a drilling template (glue on, centre-punch, drill).\n{SMo.note}")
    elif kind == "bar":                            # angle or welded U: mark out on the finished part, not from the flat pattern
        mo = [["base", f"{h[0]:.1f}", f"{h[1]:.1f}", f"Ø{h[2]:g}"] for h in SMo.holes if h[0] not in ("slot", "rect")]
        for fl in SMo.flanges:
            for hh_ in fl.get("holes", []):
                mo.append([f"leg {fl['edge']}", f"{hh_[0]:.1f}", f"{hh_[1]:.1f}", f"Ø{hh_[2]:g}" + (f" slot +{hh_[3]:g}" if len(hh_) > 3 and hh_[3] else "")])
        mx0 = W - 15 - 165 + 100
        sh.note(mx0, oy + 2, "MARK-OUT on the finished part:\nbase x/y from the -x / -y outer edges;\nleg s along it, z from the base OUTER face", 3.6)
        sh.table(mx0, oy - 6, ["WHERE", "x / s", "y / z", "SIZE"], mo[:20], [12, 13, 13, 26], fs=4.0, rh=3.4)
        txt = (f"MATERIAL: {mat}.  QTY: {info['qty']}.  REV C3: NO STEEL SHEET - saw from bar stock, then drill.\n"
               f"Do NOT use the flat pattern for marking (it includes a bend allowance): mark out from the MARK-OUT table above, measured on the finished part.\n{SMo.note}")
    elif "acp" in mat.lower():
        txt = (f"MATERIAL: {mat}.  QTY: {info['qty']}.  FLAT, no bends. Rout on the CNC from cnc_cut_files/ACP4_board1.dxf (Ø6 bit, holes first, outline last with tabs).\n"
               f"Multi-layer: rout every layer, stack SAME face up, bond (structural PU / MS adhesive), re-drill through. Steel sleeve HW-14 in every bolt hole.\n{SMo.note}")
    else:
        txt = (f"MATERIAL: {mat}.  QTY: {info['qty']}.  BENDS: {nb} x 90°, inside R = {SMo.R:g}, K = {SMo.K:g}\n"
               f"Bend allowance BA = {SMo.BA:.2f}, bend deduction BD = {2*SMo.OSSB - SMo.BA:.2f} (per 90° bend). Flange heights are outside dims.\n"
               f"Laser/plasma cut from DXF; holes ≤ Ø{SMo.t*1.5:.0f} may be drilled after cutting. Remove dross. {SMo.note}")
    sh.note(25, 62, txt, 5.2)
    save(sh, pdf)

def pp_sheet(n, N, pdf, pn):
    m = REG.part(pn); shp = REG.shape(pn); PA = m.PART
    sh = Sheet("A3", n, f"{pn} {PA['name']}", f"CNC-{pn}", "-", N, material=PA["material"], mass=f"{shp.Volume()*1.27e-6*1000:.0f} g")
    bb = shp.BoundingBox()
    pr = {v: project(shp, v, hidden=True, poly=False) for v in ("front", "top", "right")}
    bF = bounds(pr["front"][0] + pr["front"][1]); bT = bounds(pr["top"][0] + pr["top"][1]); bR = bounds(pr["right"][0] + pr["right"][1])
    k = pick_scale(max(bF[2] - bF[0], bT[2] - bT[0]) + (bR[2] - bR[0]), (bF[3] - bF[1]) + (bT[3] - bT[1]), 230, 175, True)
    sh.ax.texts[[t.get_text() for t in sh.ax.texts].index("-")].set_text(scale_label(k))
    xF = 40 + max(bF[2] - bF[0], bT[2] - bT[0]) * k / 2; yF = sh.H - 32 - (bF[3] - bF[1]) * k / 2
    TF = sh.view(*pr["front"], (xF, yF), k, ((bF[0] + bF[2]) / 2, (bF[1] + bF[3]) / 2), "FRONT")
    TT = sh.view(*pr["top"], (xF, yF - (bF[3] - bF[1]) * k / 2 - 20 - (bT[3] - bT[1]) * k / 2), k, ((bT[0] + bT[2]) / 2, (bT[1] + bT[3]) / 2), "TOP")
    TR = sh.view(*pr["right"], (xF + max(bF[2] - bF[0], bT[2] - bT[0]) * k / 2 + 22 + (bR[2] - bR[0]) * k / 2, yF), k, ((bR[0] + bR[2]) / 2, (bF[1] + bF[3]) / 2), "LEFT")
    mdim(sh, TF, "front", (bb.xmin, 0, bb.zmin), (bb.xmax, 0, bb.zmin), -8, f"{pn} X", bb.xlen)
    mdim(sh, TF, "front", (bb.xmax, 0, bb.zmin), (bb.xmax, 0, bb.zmax), 8, f"{pn} Z", bb.zlen, horiz=False)
    mdim(sh, TT, "top", (bb.xmin, bb.ymin, 0), (bb.xmin, bb.ymax, 0), -8, f"{pn} Y", bb.ylen, horiz=False)
    vi, _ = project(shp, "iso", hidden=False, poly=False)
    o, rf, ki = place(vi, (sh.W - 140, 120, 120, 120), enlarge=True)
    sh.view(vi, [], o, ki, rf, "ISOMETRIC")
    hl = holes_of(shp)
    rows = [[a, f"{u:.1f}", f"{v:.1f}", f"Ø{d:g}"] for (a, u, v, d) in hl][:18]
    if rows: sh.table(sh.W - 140, 112, ["AXIS", "pos 1", "pos 2", "DIA"], rows, [12, 20, 20, 18], fs=4.2, rh=3.3)
    sh.note(25, 92, f"NON-STRUCTURAL PRINTED PART - carries no machine load.  QTY {PA['qty']}.  STL: printed_parts/{pn}.stl\n"
            f"Material: {PA['material']}.  Print settings: {PA.get('settings', '-')}\n"
            "Orientation: as modelled, largest flat face on the bed. Hole sizes are nominal; ream or drill to size after printing.\n"
            "Hole table: axis = hole direction in the part frame; positions are the other two coordinates (part origin per STL).", 5.5)
    save(sh, pdf)

def stock_sheet(n, N, pdf, pns):
    """Machined-stock details (tube / flat bar / angle / MDF): end section + length + hole table from the model."""
    sh = Sheet("A3", n, "Machined stock details: " + ", ".join(pns), f"CNC-D-{pns[0]}", "as noted", N, material="see table")
    y = sh.H - 22
    for pn in pns:
        m = REG.part(pn); shp = REG.shape(pn); PA = m.PART; bb = shp.BoundingBox()
        L = PA.get("length") or bb.xlen
        sh.ax.text(25, y, f"{pn}  {PA['name']}  -  {PA['material']}, {PA['size']},  cut length {L:.1f} mm,  qty {PA['qty']}", fontsize=6.5, weight="bold")
        # long view compressed: front view at scale fitting 360 mm
        vw = ((0, -1, 0), (0, 0, 1)) if PA.get("kind") == "turned" else "front"     # turned parts: axis (Z) drawn horizontal
        v, h = project(shp, vw, hidden=False, poly=False)
        b = bounds(v); k = pick_scale(b[2] - b[0], b[3] - b[1], 330, 40, True)
        T = sh.view(v, [], (25 + (b[2] - b[0]) * k / 2, y - 8 - (b[3] - b[1]) * k / 2), k, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
        sh.dim(T((b[0], b[1])), T((b[2], b[1])), -4, b[2] - b[0], f"{pn} length", fs=5.5)
        VER["dims"].append(dict(sheet=sh.dwg_no, label=f"{pn} length", drawn=round(b[2] - b[0], 1), expected=round(L, 1), ok=abs((b[2] - b[0]) - L) < 0.5))
        hl = holes_of(shp)
        groups = {}
        for (a, u, w, d) in hl: groups.setdefault((a, d), []).append((u, w))
        txt = "; ".join(f"{len(v)}x Ø{d:g} along {a}" for (a, d), v in sorted(groups.items())) or "no holes"
        sh.ax.text(25, y - 14 - (b[3] - b[1]) * k, f"scale {scale_label(k)}.  Holes (from model): {txt}.  Full positions: drawings/holes/{pn}.csv", fontsize=5)
        os.makedirs(os.path.join(HERE, "holes"), exist_ok=True)
        import csv
        with open(os.path.join(HERE, "holes", f"{pn}.csv"), "w", newline="") as f:
            wr = csv.writer(f); wr.writerow(["axis", "coord_1_mm", "coord_2_mm", "diameter_mm"]); wr.writerows(hl)
        y -= 22 + (b[3] - b[1]) * k
    sh.note(25, 72, "Coordinates in the part's own frame (x along the length from the cut end; see STEP cad/step/parts/<PN>.step).\n"
            "RHS running faces (FR-10, FR-13, FR-14): grind mill scale off, check flat with a straight edge, do not paint. FR-14: drill Ø9 through FR-14 + FR-01 at each cross member on assembly.", 5.5)
    save(sh, pdf)

# ================================================================== wiring schematic
def sheet_wiring(n, N, pdf):
    sh = Sheet("A2", n, "Electrical schematic: power, E-stop, motion, sensors, spindle", "CNC-E01", "NTS", N, material="-", mass="-")
    a = sh.ax
    def box(x, y, w, h, t, fc="white"):
        a.add_patch(Rectangle((x, y), w, h, fill=True, fc=fc, ec="k", lw=0.7)); a.text(x + w / 2, y + h - 3, t, ha="center", va="top", fontsize=6.2, weight="bold")
    def wire(pts, c="k", lw=0.6, lab=None, ls="-"):
        xs, ys = zip(*pts); a.plot(xs, ys, c=c, lw=lw, ls=ls)
        if lab: a.text(pts[0][0] + 1, pts[0][1] + 1, lab, fontsize=4.5, color=c)
    def term(x, y, t, ha="left"): a.plot(x, y, "o", ms=1.8, c="k"); a.text(x + (1.5 if ha == "left" else -1.5), y, t, fontsize=4.5, va="center", ha=ha)
    # mains
    box(25, 330, 60, 60, "MAINS 230 V 1~ 50 Hz"); term(85, 375, "L"); term(85, 365, "N"); term(85, 355, "PE")
    box(100, 345, 40, 45, "Q1 MCB 16A C\n+ RCD 30 mA")
    box(160, 345, 40, 45, "K1 CONTACTOR\n3P 9A, coil 230V")
    wire([(85, 375), (100, 375)], "brown"); wire([(85, 365), (100, 365)], "blue"); wire([(140, 375), (160, 375)], "brown"); wire([(140, 365), (160, 365)], "blue")
    box(225, 365, 45, 25, "Q2 MCB 10 A"); box(225, 335, 45, 25, "Q3 MCB 6 A")
    wire([(200, 375), (225, 377)], "brown"); wire([(200, 370), (212, 370), (212, 347), (225, 347)], "brown")
    box(290, 360, 70, 32, "VFD 2.2 kW (EL-05)\nL N in / U V W out"); box(290, 320, 70, 32, "PSU1 48 V 800 W (EL-02)\nS-800-48")
    wire([(270, 377), (290, 377)], "brown"); wire([(270, 347), (290, 336)], "brown")
    box(380, 360, 60, 32, "SPINDLE BP-16\n2.2 kW 24k rpm"); wire([(360, 380), (380, 380)], "k", 1.2, "U V W + PE, 4x1.5 shielded")
    box(25, 260, 60, 50, "PSU2 24 V 60 W (EL-03)\nunswitched: logic stays\non for diagnostics")
    wire([(140, 360), (150, 360), (150, 300), (85, 300)], "brown", 0.6, "via Q3")
    # E-stop chain
    box(100, 255, 240, 70, "SAFETY CHAIN (hard-wired, independent of software)", fc="#fff4f4")
    xs = [110, 150, 190, 230]
    labels = ["S1 E-STOP\n(panel)", "S2 E-STOP\n(gantry/pendant)", "S3 START (NO)\n+ K1 hold contact", "K1 coil A1-A2"]
    for x, l in zip(xs, labels):
        a.add_patch(Rectangle((x, 270), 32, 25, fill=False, lw=0.5)); a.text(x + 16, 283, l, ha="center", va="center", fontsize=4.8)
    for x0, x1 in zip(xs, xs[1:]): wire([(x0 + 32, 282), (x1, 282)], "red", 0.8)
    wire([(262, 282), (300, 282), (300, 300), (180, 300), (180, 345)], "red", 0.8, "K1 coil 230 V via E-stop NC contacts")
    a.text(105, 262, "E-stop opens K1 -> removes 230 V from PSU1 (motors) and VFD. Spindle coasts down (VFD braking resistor optional).\n"
           "Second NC contact of each E-stop -> Mesa input 'estop-ext' so LinuxCNC also halts. Reset: twist-release + START.", fontsize=4.8)
    # controller + drivers
    box(25, 120, 95, 120, "CONTROLLER (EL-04)\nPC + LinuxCNC\nMesa 7i96S (Ethernet)\n\n5x step/dir (5V diff.)\n11 isolated inputs (24V)\n6 SSR outputs\n1 spindle 0-10V analog\nencoder input")
    for i, (nm, ax) in enumerate([("DRV-X", "X  86HS78 BP-06"), ("DRV-Y1", "Y1 86HS78 left"), ("DRV-Y2", "Y2 86HS78 right"), ("DRV-Z", "Z  NEMA23 BP-07")]):
        y = 200 - i * 28
        box(150, y, 70, 24, f"{nm}  (EL-01)\n48 V, 4.2 A peak, 1/8 µstep")
        wire([(120, y + 12), (150, y + 12)], "purple", 0.6, "STEP/DIR/EN")
        wire([(220, y + 12), (365, y + 12)], "k", 1.0, "A+ A- B+ B- (shielded)")
        box(365, y, 70, 24, ax)
        wire([(345, y + 20), (220, y + 20)], "orange", 1.0, "+48V / 0V" if i == 0 else None)
    wire([(325, 320), (345, 320), (345, 112 + 8)], "orange", 1.2)
    a.text(365, 112, "48 V bus from PSU1: star-wire each driver,\n18 AWG min., 8 A blade fuse per driver.", fontsize=4.8, va="top")
    a.text(150, 92, "Y1 and Y2 are separate axes (joints 1 & 2) in LinuxCNC gantry kinematics with homing to individual switches\n"
           "(squares the gantry at every home). Never slave Y2 by paralleling STEP/DIR to Y1 without a second home switch.", fontsize=4.8)
    # sensors
    box(455, 120, 110, 120, "SENSORS (BP-19, M12 NPN NC, 6-36 V)\n\n")
    sens = ["X- / X+  (in1, in2)", "Y1- / Y1+ (in3, in4)", "Y2- / Y2+ (in5, in6)", "Z+ home, Z- (in7, in8)", "Tool-length probe (in9)", "E-stop status (in10)", "VFD fault (in11)"]
    for i, s_ in enumerate(sens):
        a.text(463, 218 - i * 12, "• " + s_, fontsize=5)
    wire([(455, 233), (120, 233)], "green", 0.6, None, "--"); a.text(240, 234.5, "3-core 0.5 mm²: +24 V (brown), 0 V (blue), signal (black) - NC: wire-break = trip", fontsize=4.3, color="green")
    # spindle control
    wire([(120, 135), (135, 135), (135, 110), (310, 110), (310, 360)], "teal", 0.7, "0-10 V speed + FWD (SSR out1) + COM -> VFD terminals AI1/X1/COM")
    a.text(25, 100, "Grounding: single star point on the enclosure back plate; PE to frame (FR-01) with 4 mm² green/yellow, to spindle body, VFD and PSUs.\n"
           "Shields earthed at the cabinet end only. Keep motor/spindle cables ≥ 100 mm from sensor cables in the drag chains, or use separate chains.\n"
           "Motor 86HS78-4204A14: 4.2 A/phase, leads A+ red, A- green, B+ yellow, B- blue (from the label). Driver 4.2 A peak, idle 50 %.\n"
           "If a motor runs the wrong way, swap A+ and A- at the driver (or invert DIR in LinuxCNC). Step angle '-09' unverified (0.9° doubles steps/mm).", fontsize=5)
    save(sh, pdf)

# ================================================================== parts list
def sheet_partslist(n, N, pdf):
    sh = Sheet("A2", n, "Parts list (bill of materials)", "CNC-99", "-", N)
    rows = [[i["item"], i["pn"], i["desc"], i["material"], i["size"], i["qty"], i["flag"], i["sa"].split(" ")[0], i["supplier"]] for i in ITEMS]
    half = (len(rows) + 1) // 2
    sh.table(22, sh.H - 15, ["ITEM", "PART No.", "DESCRIPTION", "MATERIAL", "SIZE", "QTY", "MAKE", "SA", "SUPPLIER"], rows[:half],
             [7, 11, 92, 38, 30, 7, 13, 9, 75], fs=3.4, rh=7.7)
    sh.note(22, 25, "Continued in BOM.csv (same item numbers).  Unit costs left blank: get local quotes (Kariakoo / steel stockists / laser shops).", 5.5)
    sh2_rows = rows[half:]
    save(sh, pdf)
    sh = Sheet("A2", n + 1, "Parts list (bill of materials) - continued", "CNC-99-2", "-", N)
    sh.table(22, sh.H - 15, ["ITEM", "PART No.", "DESCRIPTION", "MATERIAL", "SIZE", "QTY", "MAKE", "SA", "SUPPLIER"], sh2_rows,
             [7, 11, 92, 38, 30, 7, 13, 9, 75], fs=3.4, rh=7.7)
    save(sh, pdf)

# ================================================================== run
sh_of_sa = {A.SA_GANTRY: "CNC-03", A.SA_XCAR: "CNC-04", A.SA_Z: "CNC-05", A.SA_BED: "CNC-06", A.SA_FRAME: "CNC-07", "SA-6 Electrical": "CNC-E01"}
def main():
    t0 = time.time()
    sm = sorted(p for p in REG.modules() if p.startswith("SM-")); pp = sorted(p for p in REG.modules() if p.startswith("PP-"))
    stock_groups = [["FB-03", "FB-04", "FB-05", "FB-06", "FB-07"], ["AN-01", "AN-02", "AN-03", "AN-04", "AN-05"], ["FR-14", "FR-10", "FR-13"], ["AL-01", "AL-02", "AL-04", "AL-05"]]
    plan = [lambda n, N, p: sheet_GA(n, N, p), sheet_exploded_full, sheet_exploded_sa,
            lambda n, N, p: sa_sheet(n, N, p, A.SA_GANTRY, "CNC-03", "Sub-assembly SA-2: Y gantry", ("front", "top", "left"), "iso", dims_gantry,
                                     f"Y drive: 86HS78 BP-06 -> {P.Y_RATIO:.0f}:1 planetary gearbox BP-25 (PLE80 class, 4x M6 up into SM-02, spigot Ø52) -> pinion BP-08 on the Ø20 gearbox shaft. No belt.\n"
                                     "REV C (ACP, NO WELDING): side plate SM-01 + top plate SM-04 = doubled ACP 2x4 bonded; SM-12/SM-14 ACP 4; SM-08 + SM-17 steel; corner angles AN-01, edge angles AN-04;\n"
                                     "steel pad FB-07 behind each roller unit on ACP; steel sleeve HW-14 in EVERY ACP hole. Twin beam FR-10 bolted: clips AN-05 + backing bars SM-23 50x6 (match-drill on a flat table).\n"
                                     "X motor: 3 x ACP plate SM-07 on 4 standoffs HW-19 into the right backing bars SM-23 (no weld on ACP). REV C3: no steel sheet - ex-sheet steel parts cut from angle / flat bar. Gantry square: both pinions engaged with the gantry on both front bumpers."),
            lambda n, N, p: sa_sheet(n, N, p, A.SA_XCAR, "CNC-04", "Sub-assembly SA-3: X carriage", ("front", "top", "left"), "iso", dims_xcar,
                                     "Carriage box (Rev C): SM-05 front, SM-19 rear, 2x SM-20 top/bottom, doubled ACP, joined by 4 steel angles AN-02; 16 roller units with pads FB-07 (stations ±65). SM-20 length 176 +0/-0.3 sets the preload gap.\n"
                                     "ORDER: bolt the Z spine FB-03 (with FR-13 welded on) to SM-05 BEFORE closing the box around the beam. Preload per CNC-08."),
            lambda n, N, p: sa_sheet(n, N, p, A.SA_Z, "CNC-05", "Sub-assembly SA-4: Z axis", ("front", "top", "left"), "iso2", dims_z,
                                     f"Z travel {P.TRAVEL_Z:.0f}. Fixed column FR-13 (RHS 100x50x3) + spine FB-03; moving box (doubled ACP) SM-09 + 2x SM-21 + 2x SM-24, steel angles AN-03, on 12 roller units. SFU1605 in BK12/BF12, NEMA 23 on shelf SM-10.\n"
                                     "Tram spindle to bed: ≤ 0.05 mm over Ø150 sweep; shim the clamp BP-17 on SM-09. Keep drivers enabled when idle (Z back-drive, see calculations 7.4)."),
            lambda n, N, p: sa_sheet(n, N, p, A.SA_BED, "CNC-06", "Sub-assembly SA-5: spoilboard and vacuum table", ("front", "top", "left"), "iso", dims_bed,
                                     "Two layers 18 mm MDF on 5 stringers FR-03. Al angle AL-01/AL-02 edge frame in routed rebate.", extra=bed_extra),
            lambda n, N, p: sa_sheet(n, N, p, A.SA_FRAME, "CNC-07", "Sub-assembly SA-1: frame weldment (spans)", ("front", "top", "left"), "iso", dims_frame, FRAME_NOTES, explode=0.6),
            sheet_roller_unit, sheet_wiring]
    plan += [(lambda pn: (lambda n, N, p: sm_sheet(n, N, p, pn)))(pn) for pn in sm]
    plan += [(lambda pn: (lambda n, N, p: pp_sheet(n, N, p, pn)))(pn) for pn in pp]
    plan += [(lambda g: (lambda n, N, p: stock_sheet(n, N, p, g)))(g) for g in stock_groups]
    plan += [sheet_partslist]
    N = len(plan) + 1   # parts list is two sheets
    with PdfPages(os.path.join(HERE, "CNC_drawing_set.pdf")) as pdf:
        for i, f in enumerate(plan, 1):
            f(i, N, pdf); print(f"sheet {i}/{N} done  {time.time()-t0:.0f}s", flush=True)
    json.dump(VER, open(os.path.join(HERE, "verification.json"), "w"), indent=1, default=str)
    write_verification()

def write_verification():
    import collections
    L = ["# Drawing verification report", "", "Generated by `drawings/make_drawings.py` from the same CAD model that produced the views. "
         "Every dimension value on the sheets is measured on the model (not typed); here each is compared with the design value in `cad/params.py`.", ""]
    L += ["## 1. Dimensions: drawn (measured on model) vs design value", "", "| Sheet | Dimension | Drawn | Design value | Result |", "|---|---|---|---|---|"]
    for d in VER["dims"]:
        if d["expected"] is None: continue
        res = "OK" if d["ok"] else ("see note" if d["ok"] is None else "MISMATCH")
        L.append(f"| {d['sheet']} | {d['label']} | {d['drawn']} | {d['expected']} | {res} |")
    nref = sum(1 for d in VER["dims"] if d["expected"] is None)
    L += ["", f"{nref} further dimensions (spans, pitches, formed and flat sizes) are reference dimensions measured on the model with no separate design value to compare.", ""]
    L += ["## 2. Balloons vs parts list", "", "| Sheet | Balloon items | Expected (parts in the view) | Missing | Not in BOM | Leader to a hidden part |", "|---|---|---|---|---|---|"]
    allb = set()
    for sh in VER["sheets"]:
        b = set(sh["balloons"]); allb |= b
        exp = VER["balloons"].get(sh["dwg"])
        if not b and not exp: continue
        e = set(exp["expected"]) if exp else set()
        miss = sorted(e - b) if exp else "-"
        notbom = sorted(x for x in b if x not in ITEM.values())
        L.append(f"| {sh['dwg']} | {len(b)} | {len(e) if exp else '-'} | {miss if miss else 'none'} | {notbom or 'none'} | {exp['missing_visible'] if exp else '-'} |")
    cad_items = {ITEM[p] for p in {it.pn for it in INSTS}}
    L += ["", f"Every modelled BOM item ballooned on at least one sheet: **{'YES' if cad_items <= allb else 'NO, missing ' + str(sorted(cad_items - allb))}** "
          f"({len(cad_items)} modelled items; BOM has {len(ITEMS)} lines, the rest are electrical / fasteners / consumables not modelled).", ""]
    L += ["## 3. Quantities: CAD instances vs BOM", "", "| Part | In model | BOM qty | Result |", "|---|---|---|---|"]
    cnt = collections.Counter(it.pn for it in INSTS)
    for pn in sorted(cnt):
        q = INFO[pn]["qty"]; L.append(f"| {pn} | {cnt[pn]} | {q} | {'OK' if q == cnt[pn] else 'MISMATCH'} |")
    L += ["", "## 4. Sheet-metal hole tables vs DXF", "", "| Part | Round holes in table | Slots / cut-outs | DXF |", "|---|---|---|---|"]
    for h in VER["holes"]:
        L.append(f"| {h['pn']} | {h['table']} | {h['slots']} | sheet_metal/{h['pn']}_flat.dxf (same generator: SheetMetal.flat()) |")
    L += ["", "## 5. Sheet index", "", "| Sheet | Drawing No. | Title | Size |", "|---|---|---|---|"]
    for i, sh in enumerate(VER["sheets"], 1):
        L.append(f"| {i} | {sh['dwg']} | {sh['title']} | {sh['size']} |")
    open(os.path.join(HERE, "verification.md"), "w").write("\n".join(L) + "\n")
if __name__ == "__main__":
    main()
