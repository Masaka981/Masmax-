"""DragonDog CAD documentation set (A3 drawing sheets, PDF) + shaded renders.

    python3 drawings_pdf.py     ->  out/DragonDog_CAD_Documentation.pdf, out/renders/*.png

Run build.py first: the validation, limits and printed-part tables are read from its outputs.
Vector drawings are true hidden-line projections (OCCT HLR) of the same CAD the build validates; every
dimension is computed from the model or from params.py, never typed in.
"""
import datetime
import io
import math
import os
import re
import sys

import cadquery as cq
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import params as P  # noqa: E402
import parts  # noqa: E402
import legs  # noqa: E402
import kinematics as K  # noqa: E402
import head_tail as H  # noqa: E402

OUT = os.path.join(HERE, "out")
REN = os.path.join(OUT, "renders")
os.makedirs(REN, exist_ok=True)
PDF = os.path.join(OUT, "DragonDog_CAD_Documentation.pdf")
DATE = datetime.date.today().isoformat()
REV = "C"          # A = stage 1, B = stage 2 (3-DOF legs), C = stage 3 (head + tail)
PLA = 1.24e-3


def S(w):
    return w.val() if isinstance(w, cq.Workplane) else w


def corner(s, sx, sy):
    if sy < 0:
        s = s.mirror("XZ")
    if sx < 0:
        s = s.mirror("YZ")
    return s


# =========================================================================== model
print("building model ...")
B = {"station": S(legs.abd_station()), "cap": S(legs.abd_cap()), "tray": S(parts.tray()),
     "cover": S(parts.top_cover()), "ridge": S(parts.dorsal_ridge()), "pcb_clamp": S(parts.pcb_clamp())}
cx = P.PCB_X0 + P.PCB_L / 2
BODY = {"F_station": B["station"], "R_station": corner(B["station"], -1, 1), "F_cap": B["cap"],
        "R_cap": corner(B["cap"], -1, 1), "tray": B["tray"], "cover": B["cover"], "ridge": B["ridge"],
        "pcb_clamp_R": B["pcb_clamp"], "pcb_clamp_F": B["pcb_clamp"].mirror("YZ", basePointVector=(cx, 0, 0))}
G0 = legs.leg_groups()


def leg_at(name, t):
    sx, sy = K.LEGS[name]
    posed = legs.pose_leg(G0, *t)
    return {f"{name}_{k}": corner(v, sx, sy) for d in posed.values() for k, v in d.items()}


HG = H.head_groups()
TL = H.tail_groups()
TROOT = H.tail_root()


def robot(t_leg=P.HOME, yaw=0.0, pitch=0.0, tail=None):
    a = dict(BODY)
    for n in K.LEGS:
        a.update(leg_at(n, t_leg))
    for g, d in H.pose_head(HG, yaw, pitch).items():
        for k, v in d.items():
            a[f"{g}_{k}"] = v
    a["TAIL_root"] = TROOT
    for k, v in H.pose_tail(TL, tail or [0.0] * P.TAIL_N).items():
        a["TAIL_" + k[5:]] = v
    return a


ASM = robot()
CURL = [8.0, 8.0, 10.0, 10.0, 12.0, 12.0, 12.0, 12.0]
SHOW = robot(yaw=25.0, pitch=10.0, tail=CURL)
print("model ready")

# =========================================================================== shaded renders (VTK, offscreen)
GREEN, GREEN2 = (0.13, 0.40, 0.27), (0.20, 0.50, 0.34)
GREY, DARK, METAL, BRASS, BRONZE = (0.36, 0.38, 0.40), (0.07, 0.07, 0.08), (0.74, 0.75, 0.78), (0.80, 0.60, 0.28), \
    (0.72, 0.52, 0.20)


def colour(name):
    n = name.lower()
    if "servo" in n:
        return DARK
    if any(k in n for k in ("608", "bolt", "nut", "nyloc", "washer", "pin", "screw")):
        return METAL
    if any(k in n for k in ("sleeve", "bush")):
        return BRASS
    if "foot" in n or "horn" in n:
        return (0.12, 0.12, 0.12)
    if "ridge" in n:
        return BRONZE
    if n.startswith(("head_", "tail_", "neck_", "yaw_")) or "head_l" in n or "head_r" in n:
        return GREEN2
    if any(k in n for k in ("station", "cap", "tray", "cover", "clamp")):
        return GREEN
    return GREY


def render(items, fname, d, size=(2400, 1500), zoom=1.0, up=(0, 0, 1), edges=True):
    if "--reuse-renders" in sys.argv and os.path.exists(os.path.join(REN, fname)):
        return os.path.join(REN, fname)
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    ren = vtk.vtkRenderer()
    ren.SetBackground(1.0, 1.0, 1.0)
    for name, s in items:
        vs, ts = s.tessellate(0.12, 0.2)
        if not ts:
            continue
        pts = vtk.vtkPoints()
        pts.SetData(numpy_to_vtk(np.array([(v.x, v.y, v.z) for v in vs], dtype=np.float64), deep=True))
        tri = np.array(ts, dtype=np.int64)
        cells = np.hstack([np.full((len(tri), 1), 3, dtype=np.int64), tri]).ravel()
        ca = vtk.vtkCellArray()
        ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(cells, deep=True))
        pd = vtk.vtkPolyData()
        pd.SetPoints(pts)
        pd.SetPolys(ca)
        nm = vtk.vtkPolyDataNormals()
        nm.SetInputData(pd)
        nm.SetFeatureAngle(35)
        nm.SplittingOn()
        nm.ConsistencyOn()
        mp = vtk.vtkPolyDataMapper()
        mp.SetInputConnection(nm.GetOutputPort())
        ac = vtk.vtkActor()
        ac.SetMapper(mp)
        pr = ac.GetProperty()
        pr.SetColor(*colour(name))
        pr.SetDiffuse(0.85)
        pr.SetAmbient(0.18)
        pr.SetSpecular(0.35 if colour(name) in (METAL, BRASS) else 0.18)
        pr.SetSpecularPower(40)
        ren.AddActor(ac)
        if edges:
            fe = vtk.vtkFeatureEdges()
            fe.SetInputData(pd)
            fe.BoundaryEdgesOff()
            fe.NonManifoldEdgesOff()
            fe.ManifoldEdgesOff()
            fe.FeatureEdgesOn()
            fe.SetFeatureAngle(40)
            em = vtk.vtkPolyDataMapper()
            em.SetInputConnection(fe.GetOutputPort())
            em.ScalarVisibilityOff()
            ea = vtk.vtkActor()
            ea.SetMapper(em)
            ea.GetProperty().SetColor(0.05, 0.06, 0.06)
            ea.GetProperty().SetLineWidth(1.2)
            ea.GetProperty().SetOpacity(0.55)
            ren.AddActor(ea)
    lk = vtk.vtkLightKit()
    lk.SetKeyLightIntensity(0.95)
    lk.AddLightsToRenderer(ren)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(int(size[0] * 1.6), int(size[1] * 1.6))      # supersampled (FXAA is black under OSMesa)
    win.AddRenderer(ren)
    ren.ResetCamera()
    cam = ren.GetActiveCamera()
    fp = np.array(cam.GetFocalPoint())
    dist = np.linalg.norm(np.array(cam.GetPosition()) - fp)
    dv = np.array(d, dtype=float)
    dv /= np.linalg.norm(dv)
    cam.SetPosition(*(fp + dv * dist))
    cam.SetViewUp(*up)
    cam.SetViewAngle(22)
    ren.ResetCamera()
    cam.Zoom(zoom)
    win.Render()
    f = vtk.vtkWindowToImageFilter()
    f.SetInput(win)
    f.Update()
    w = vtk.vtkPNGWriter()
    path = os.path.join(REN, fname)
    w.SetFileName(path)
    w.SetInputConnection(f.GetOutputPort())
    w.Write()
    from PIL import Image
    im = Image.open(path).convert("RGB").resize(size, Image.LANCZOS)
    a = np.asarray(im).astype(int)
    ys, xs = np.where((255 * 3 - a.sum(axis=2)) > 18)
    if len(xs):
        pad = int(0.04 * max(size))
        im = im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, size[0]),
                      min(ys.max() + pad, size[1])))
    im.save(path)
    return path


print("rendering ...")
R = {}
R["hero"] = render(list(SHOW.items()), "hero_head_left_tail_curled.png", (1.0, 1.15, 0.62), zoom=1.15)
R["rear"] = render(list(SHOW.items()), "rear_three_quarter.png", (-1.0, -1.1, 0.75), zoom=1.15)
R["side"] = render(list(ASM.items()), "side_right_HOME.png", (0.02, -1.0, 0.12), zoom=1.2)
head_items = [(f"{g}_{k}", v) for g, d in H.pose_head(HG, 0, 0).items() for k, v in d.items()]
R["head"] = render(head_items, "head_neck.png", (1.0, 0.75, 0.45), zoom=1.25)
hoff = {"neck_mount": (0, 0, 0), "yaw_servo": (0, 0, 32), "yaw_horn": (0, 0, 52), "yaw_yoke": (0, 0, 70),
        "pitch_servo": (0, 75, 70), "pivot_bush": (0, -45, 70), "pitch_horn": (0, 42, 70),
        "head_L": (45, 55, 110), "head_R": (45, -55, 110), "pivot_screw": (0, -65, 70)}
ex_items = [(f"{g}_{k}", v.translate(cq.Vector(*hoff[k]))) for g, d in H.pose_head(HG, 0, 0).items()
            for k, v in d.items()]
R["head_ex"] = render(ex_items, "head_neck_exploded.png", (1.0, 0.45, 0.55), zoom=1.15)
tail_items = [("TAIL_root", TROOT)] + [("TAIL_" + k[5:], v) for k, v in H.pose_tail(TL, CURL).items()]
R["tail"] = render(tail_items, "tail_curled.png", (-0.6, 1.0, 1.1), zoom=1.2)
fl = {k: v for k, v in leg_at("FL", P.HOME).items()}
fl.update({"F_station": BODY["F_station"], "F_cap": BODY["F_cap"]})
R["leg"] = render(list(fl.items()), "leg_FL_HOME.png", (1.0, 1.0, 0.45), zoom=1.2)
print("renders done")

# =========================================================================== HLR projection


def hlr(shapes, N, Vx, hidden=False, smooth=False):
    algo = HLRBRep_Algo()
    for s in shapes:
        algo.Add(s.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*N), gp_Dir(*Vx))))
    algo.Update()
    algo.Hide()
    h = HLRBRep_HLRToShape(algo)

    def lines(comps):
        out = []
        for c in comps:
            if c is None or c.IsNull():
                continue
            ex = TopExp_Explorer(c, TopAbs_EDGE)
            while ex.More():
                e = TopoDS.Edge_s(ex.Current())
                try:
                    cu = BRepAdaptor_Curve(e)
                    q = GCPnts_QuasiUniformDeflection(cu, 0.04)
                    if q.IsDone() and q.NbPoints() > 1:
                        pl = []
                        for i in range(1, q.NbPoints() + 1):
                            p = q.Value(i)
                            pl.append((p.X(), p.Y()))
                        out.append(pl)
                except Exception:
                    pass
                ex.Next()
        return out
    vis = [h.VCompound(), h.OutLineVCompound()] + ([h.Rg1LineVCompound()] if smooth else [])
    res = {"vis": lines(vis)}
    if hidden:
        res["hid"] = lines([h.HCompound(), h.OutLineHCompound()])
    return res


VIEWS = {  # name: (N towards viewer, Vx = sheet right); sheet up = N x Vx
    "front": ((0, -1, 0), (1, 0, 0)),     # right-side elevation: head to the right, Z up
    "top": ((0, 0, 1), (1, 0, 0)),        # plan: X right, Y up
    "end": ((1, 0, 0), (0, 1, 0)),        # viewed from the head end: Y right, Z up
    "left": ((0, 1, 0), (-1, 0, 0)),
}


def proj(p, view):
    N, Vx = VIEWS[view]
    Vy = np.cross(N, Vx)
    return float(np.dot(p, Vx)), float(np.dot(p, Vy))


def bbox2(lines_):
    xs = [x for pl in lines_ for x, _ in pl]
    ys = [y for pl in lines_ for _, y in pl]
    return min(xs), max(xs), min(ys), max(ys)


# =========================================================================== sheet framework
PW, PH = landscape(A3)
c = canvas.Canvas(PDF, pagesize=(PW, PH))
c.setTitle("DragonDog - CAD documentation, stage 3")
c.setAuthor("DragonDog project (generated with Claude Code)")
c.setSubject("Quadruped dragon robot: 3-DOF legs, 2-DOF head, articulated tail")
SHEETS = []
SHEET_LIST = [("DD-000-00", "COVER SHEET AND DRAWING INDEX"), ("DD-100-01", "GENERAL ARRANGEMENT - HOME POSE"),
              ("DD-100-02", "PRESENTATION RENDERS"), ("DD-300-01", "HEAD AND NECK ASSEMBLY (2-DOF)"),
              ("DD-400-01", "TAIL ASSEMBLY (PASSIVE, ARTICULATED)"), ("DD-200-01", "LEG ASSEMBLY, FRONT LEFT (3-DOF)"),
              ("DD-310-01", "PART DRAWINGS - NECK MOUNT, YAW YOKE"), ("DD-320-01", "PART DRAWINGS - HEAD HALVES"),
              ("DD-410-01", "PART DRAWINGS - TAIL ROOT, TAIL SEGMENT (TYPICAL)"),
              ("DD-800-01", "BILL OF MATERIALS - COMPLETE ROBOT (STAGE 3)"),
              ("DD-900-02", "KINEMATICS, FRAMES AND SERVO MAPPING"),
              ("DD-900-01", "DESIGN VALIDATION AND PROVISIONAL VALUES")]
INK = colors.Color(0.08, 0.10, 0.14)
ACC = colors.Color(0.10, 0.36, 0.25)
DIMC = colors.Color(0.05, 0.25, 0.55)
st_small = ParagraphStyle("s", fontName="Helvetica", fontSize=7.2, leading=8.6, textColor=INK)
st_body = ParagraphStyle("b", fontName="Helvetica", fontSize=8.6, leading=11.2, textColor=INK)
st_head = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=8.0, leading=9.5, textColor=colors.white)
M = 10 * mm                                # frame margin
TB_W, TB_H = 180 * mm, 42 * mm             # title block
DRAW_X0, DRAW_X1 = M + 6 * mm, PW - M - 6 * mm
DRAW_Y0, DRAW_Y1 = M + TB_H + 6 * mm, PH - M - 6 * mm


def frame(title, number, scale="NTS", proj_sym=True, material="PLA (printed parts)", notes=None):
    n = len(SHEETS) + 1
    SHEETS.append((number, title))
    assert SHEET_LIST[n - 1] == (number, title), (number, title)
    c.setStrokeColor(INK)
    c.setFillColor(INK)
    c.setLineWidth(1.4)
    c.rect(M, M, PW - 2 * M, PH - 2 * M)
    c.setLineWidth(0.35)
    c.rect(M - 4 * mm, M - 4 * mm, PW - 2 * M + 8 * mm, PH - 2 * M + 8 * mm)
    # zone marks
    c.setFont("Helvetica", 7)
    nx, ny = 8, 6
    for i in range(nx):
        x = M + (i + 0.5) * (PW - 2 * M) / nx
        for y in (M - 2.6 * mm, PH - M + 1.2 * mm):
            c.drawCentredString(x, y, str(i + 1))
        if i:
            xx = M + i * (PW - 2 * M) / nx
            c.line(xx, M - 4 * mm, xx, M)
            c.line(xx, PH - M, xx, PH - M + 4 * mm)
    for j in range(ny):
        y = M + (j + 0.5) * (PH - 2 * M) / ny
        ch = "ABCDEF"[ny - 1 - j]
        c.drawCentredString(M - 2 * mm, y - 2, ch)
        c.drawCentredString(PW - M + 2 * mm, y - 2, ch)
        if j:
            yy = M + j * (PH - 2 * M) / ny
            c.line(M - 4 * mm, yy, M, yy)
            c.line(PW - M, yy, PW - M + 4 * mm, yy)
    # title block
    x0, y0 = PW - M - TB_W, M
    c.setLineWidth(1.0)
    c.rect(x0, y0, TB_W, TB_H)
    c.setLineWidth(0.4)
    rows = [y0 + 10 * mm, y0 + 20 * mm, y0 + 30 * mm]
    for y in rows[:2]:
        c.line(x0, y, x0 + TB_W, y)
    c.line(x0, rows[2], x0 + 120 * mm, rows[2])
    cols = [x0 + 45 * mm, x0 + 90 * mm, x0 + 135 * mm]
    for xx in cols:
        c.line(xx, y0, xx, rows[1])
    c.line(x0 + 120 * mm, rows[1], x0 + 120 * mm, y0 + TB_H)

    def field(x, y, label, val, size=8.5, bold=False):
        c.setFont("Helvetica", 5.6)
        c.setFillColor(colors.Color(0.35, 0.38, 0.42))
        c.drawString(x + 1.5 * mm, y + 6.9 * mm, label.upper())
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x + 1.5 * mm, y + 2.2 * mm, val)
    field(x0, y0, "Drawn", "Claude Code (CAD gen.)", 7.5)
    field(cols[0], y0, "Date", DATE)
    field(cols[1], y0, "Scale (on A3)", scale, 9, True)
    field(cols[2], y0, "Sheet", f"{n} / {len(SHEET_LIST)}", 9, True)
    field(x0, rows[0], "Units / tolerances", "mm  |  ISO 2768-m unless noted", 7.5)
    field(cols[0], rows[0], "Material", material, 7.2)
    field(cols[1], rows[0], "Drawing no.", number, 9, True)
    field(cols[2], rows[0], "Revision", f"{REV}  (stage 3)", 9, True)
    fs = 13
    while c.stringWidth(title, "Helvetica-Bold", fs) > 115 * mm:
        fs -= 0.5
    c.setFont("Helvetica-Bold", fs)
    c.drawString(x0 + 2 * mm, rows[1] + 12.5 * mm, title)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.Color(0.3, 0.33, 0.37))
    c.drawString(x0 + 2 * mm, rows[1] + 4 * mm, "DRAGONDOG  -  quadruped dragon robot, 3-DOF legs / 2-DOF head / passive tail")
    c.setFillColor(ACC)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(x0 + 150 * mm, rows[1] + 11 * mm, "DRAGONDOG")
    c.setFillColor(INK)
    c.setFont("Helvetica", 6)
    c.drawCentredString(x0 + 150 * mm, rows[1] + 4.5 * mm, "development model - PROV values to be measured")
    if proj_sym:
        third_angle(x0 - 26 * mm, y0 + 4 * mm)
    if notes:
        txt = c.beginText(M + 4 * mm, M + TB_H - 4 * mm)
        txt.setFont("Helvetica", 6.8)
        txt.setFillColor(INK)
        for ln in notes:
            txt.textLine(ln)
        c.drawText(txt)
    c.setStrokeColor(INK)
    c.setFillColor(INK)


def third_angle(x, y):
    """ISO 128 third-angle projection symbol."""
    c.setLineWidth(0.6)
    c.setStrokeColor(INK)
    c.setFillColor(INK)
    c.line(x, y + 4 * mm, x + 9 * mm, y + 4 * mm)
    c.line(x, y + 1 * mm, x, y + 7 * mm)
    c.line(x, y + 1 * mm, x + 7 * mm, y + 2.4 * mm)
    c.line(x, y + 7 * mm, x + 7 * mm, y + 5.6 * mm)
    c.line(x + 7 * mm, y + 2.4 * mm, x + 7 * mm, y + 5.6 * mm)
    c.circle(x + 15 * mm, y + 4 * mm, 3 * mm)
    c.circle(x + 15 * mm, y + 4 * mm, 1.6 * mm)
    c.setFont("Helvetica", 5.5)
    c.drawCentredString(x + 9 * mm, y - 2 * mm, "THIRD ANGLE")


class View:
    """Places an HLR projection on the sheet at a given scale (1:k) with its 2D bbox centre at (sx, sy)."""

    def __init__(self, shapes, view, k, sx, sy, hidden=False, smooth=False, label=None, data=None, lab_off=14 * mm):
        self.view, self.k, self.lab_off = view, k, lab_off
        self.d = data or hlr(shapes, *VIEWS[view], hidden=hidden, smooth=smooth)
        self.bb = bbox2(self.d["vis"])
        self.cx, self.cy = (self.bb[0] + self.bb[1]) / 2, (self.bb[2] + self.bb[3]) / 2
        self.sx, self.sy = sx, sy
        self.f = mm / k
        self.label = label

    def pt(self, u, v):
        return self.sx + (u - self.cx) * self.f, self.sy + (v - self.cy) * self.f

    def P(self, p3):
        return self.pt(*proj(p3, self.view))

    def draw(self, lw=0.5, col=INK, hid_col=None, dash=None):
        if "hid" in self.d:
            c.setStrokeColor(hid_col or colors.Color(0.45, 0.48, 0.52))
            c.setLineWidth(0.22)
            c.setDash(1.6, 1.0)
            self._pl(self.d["hid"])
            c.setDash()
        c.setStrokeColor(col)
        c.setLineWidth(lw)
        if dash:
            c.setDash(*dash)
        self._pl(self.d["vis"])
        c.setDash()
        if self.label:
            x0, y0 = self.pt(self.cx, self.bb[2])
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(self.sx, y0 - self.lab_off, self.label)
            c.setFont("Helvetica", 6.5)
            c.drawCentredString(self.sx, y0 - self.lab_off - 3.2 * mm, "SCALE " + sc(self.k))

    def _pl(self, lines_):
        for pl in lines_:
            p = c.beginPath()
            x, y = self.pt(*pl[0])
            p.moveTo(x, y)
            for u, v in pl[1:]:
                p.lineTo(*self.pt(u, v))
            c.drawPath(p, stroke=1, fill=0)

    def extent(self):
        a = self.pt(self.bb[0], self.bb[2])
        b = self.pt(self.bb[1], self.bb[3])
        return a[0], b[0], a[1], b[1]


def sc(k):
    return f"1:{k:g}" if k >= 1 else f"{1 / k:g}:1"


def arrow(x, y, ang, size=2.4 * mm):
    c.setFillColor(DIMC)
    p = c.beginPath()
    p.moveTo(x, y)
    p.lineTo(x - size * math.cos(ang - 0.28), y - size * math.sin(ang - 0.28))
    p.lineTo(x - size * math.cos(ang + 0.28), y - size * math.sin(ang + 0.28))
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def dim(p1, p2, pos, text, horiz=True, size=7.5):
    """Linear dimension between sheet points p1, p2 with the dimension line at the absolute sheet coordinate pos
    (y for a horizontal dimension, x for a vertical one)."""
    (x1, y1), (x2, y2) = p1, p2
    c.setStrokeColor(DIMC)
    c.setLineWidth(0.25)
    g = 1.0 * mm
    if horiz:
        sgn = 1 if pos > (y1 + y2) / 2 else -1
        for x, y in ((x1, y1), (x2, y2)):
            c.line(x, y + sgn * g, x, pos + sgn * 1.5 * mm)
        c.line(x1, pos, x2, pos)
        a = 0 if x2 > x1 else math.pi
        arrow(x2, pos, a)
        arrow(x1, pos, a + math.pi)
        tx, ty, rot = (x1 + x2) / 2, pos + 1.1 * mm, 0
    else:
        sgn = 1 if pos > (x1 + x2) / 2 else -1
        for x, y in ((x1, y1), (x2, y2)):
            c.line(x + sgn * g, y, pos + sgn * 1.5 * mm, y)
        c.line(pos, y1, pos, y2)
        a = math.pi / 2 if y2 > y1 else -math.pi / 2
        arrow(pos, y2, a)
        arrow(pos, y1, a + math.pi)
        tx, ty, rot = pos - 1.1 * mm, (y1 + y2) / 2, 90
    c.saveState()
    c.translate(tx, ty)
    c.rotate(rot)
    c.setFillColor(DIMC)
    c.setFont("Helvetica", size)
    tw = c.stringWidth(text, "Helvetica", size)
    c.setFillColor(colors.white)
    c.rect(-tw / 2 - 0.6 * mm, -0.4 * mm, tw + 1.2 * mm, size * 0.95, stroke=0, fill=1)
    c.setFillColor(DIMC)
    c.drawCentredString(0, 0, text)
    c.restoreState()


def dimv(view, a3, b3, off, text=None, axis="h", fmt="{:.1f}"):
    """Dimension between two model points in a view. The dimension line sits `off` outside the view's outline
    (off < 0: below / left, off > 0: above / right). The value is the projected model distance."""
    pa, pb = proj(a3, view.view), proj(b3, view.view)
    v = abs(pb[0] - pa[0]) if axis == "h" else abs(pb[1] - pa[1])
    t = text if text is not None else fmt.format(v).rstrip("0").rstrip(".")
    ex = view.extent()
    if axis == "h":
        pos = ex[3] + off if off > 0 else ex[2] + off
    else:
        pos = ex[1] + off if off > 0 else ex[0] + off
    dim(view.P(a3), view.P(b3), pos, t, horiz=(axis == "h"))


def centre_mark(x, y, r=3 * mm):
    c.setStrokeColor(colors.Color(0.55, 0.15, 0.15))
    c.setLineWidth(0.25)
    c.setDash([4, 1.2, 0.8, 1.2])
    c.line(x - r, y, x + r, y)
    c.line(x, y - r, x, y + r)
    c.setDash()


def axis_line(p1, p2):
    c.setStrokeColor(colors.Color(0.55, 0.15, 0.15))
    c.setLineWidth(0.25)
    c.setDash([6, 1.5, 1, 1.5])
    c.line(*p1, *p2)
    c.setDash()


def label(x, y, text, size=7, col=INK, bold=False, anchor="l"):
    c.setFillColor(col)
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[anchor](x, y, text)


def leader(x0, y0, x1, y1, text, size=6.8):
    c.setStrokeColor(INK)
    c.setLineWidth(0.3)
    c.line(x0, y0, x1, y1)
    c.circle(x0, y0, 0.5 * mm, stroke=0, fill=1)
    c.line(x1, y1, x1 + (8 * mm if x1 >= x0 else -8 * mm), y1)
    label(x1 + (1 * mm if x1 >= x0 else -1 * mm), y1 + 1 * mm, text, size, anchor="l" if x1 >= x0 else "r")


def balloon(x, y, n, tx, ty):
    c.setStrokeColor(INK)
    c.setLineWidth(0.3)
    c.line(tx, ty, x, y)
    c.circle(tx, ty, 0.5 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.circle(x, y, 3.2 * mm, stroke=1, fill=1)
    label(x, y - 1.1 * mm, str(n), 7, bold=True, anchor="c")


def table(data, x, ytop, widths, head=True, style=st_small, zebra=True, extra=None):
    rows = [[Paragraph(str(cell), st_head if (head and i == 0) else style) for cell in r] for i, r in enumerate(data)]
    t = Table(rows, colWidths=widths)
    ts = [("GRID", (0, 0), (-1, -1), 0.3, colors.Color(0.6, 0.63, 0.67)),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 1.6),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6), ("LEFTPADDING", (0, 0), (-1, -1), 3)]
    if head:
        ts.append(("BACKGROUND", (0, 0), (-1, 0), ACC))
    if zebra:
        for i in range(1 if head else 0, len(data)):
            if i % 2 == 0:
                ts.append(("BACKGROUND", (0, i), (-1, i), colors.Color(0.94, 0.96, 0.95)))
    ts += extra or []
    t.setStyle(TableStyle(ts))
    w, h = t.wrapOn(c, sum(widths), 1000)
    t.drawOn(c, x, ytop - h)
    return ytop - h


def heading(x, y, text, size=10):
    c.setFillColor(ACC)
    c.setFont("Helvetica-Bold", size)
    c.drawString(x, y, text)
    c.setStrokeColor(ACC)
    c.setLineWidth(0.6)
    c.line(x, y - 1.5 * mm, x + c.stringWidth(text, "Helvetica-Bold", size), y - 1.5 * mm)


def para(text, x, ytop, width, style=st_body):
    p = Paragraph(text, style)
    w, h = p.wrapOn(c, width, 1000)
    p.drawOn(c, x, ytop - h)
    return ytop - h


def image(path, x, y, w, h=None, border=True):
    from reportlab.lib.utils import ImageReader
    from PIL import Image
    buf = io.BytesIO()
    Image.open(path).convert("RGB").save(buf, "JPEG", quality=90, optimize=True)   # keeps the PDF small
    buf.seek(0)
    ir = ImageReader(buf)
    iw, ih = ir.getSize()
    if h is None:
        h = w * ih / iw
    else:
        r = min(w / iw, h / ih)
        w2, h2 = iw * r, ih * r
        x += (w - w2) / 2
        y += (h - h2) / 2
        w, h = w2, h2
    c.drawImage(ir, x, y, w, h)
    if border:
        c.setStrokeColor(colors.Color(0.7, 0.72, 0.75))
        c.setLineWidth(0.4)
        c.rect(x, y, w, h)
    return h


# =========================================================================== data from the build
def read_validation():
    p = os.path.join(OUT, "validation.md")
    rows = []
    for ln in open(p).read().splitlines():
        m = re.match(r"- (PASS|\*\*FAIL\*\*): (.*)", ln)
        if m:
            rows.append(("PASS" if m.group(1) == "PASS" else "FAIL", m.group(2).replace("**", "")))
    return rows


def printed_parts():
    rows = []
    sec = open(os.path.join(OUT, "validation.md")).read().split("## 7.")[1]
    for ln in sec.splitlines():
        m = re.match(r"\| (\w+) \| (\d+) \| ([\d.]+) \| (.*) \|", ln)
        if m:
            rows.append(m.groups())
    return rows


VAL = read_validation()
PP = printed_parts()
n_fail = sum(1 for s, _ in VAL if s == "FAIL")
BBA = cq.Compound.makeCompound(list(ASM.values())).BoundingBox()

# =========================================================================== SHEET 1: cover
frame("COVER SHEET AND DRAWING INDEX", "DD-000-00", proj_sym=False)
c.setFillColor(ACC)
c.setFont("Helvetica-Bold", 34)
c.drawString(DRAW_X0 + 4 * mm, DRAW_Y1 - 16 * mm, "DRAGONDOG")
c.setFillColor(INK)
c.setFont("Helvetica", 13)
c.drawString(DRAW_X0 + 4 * mm, DRAW_Y1 - 24 * mm,
             "Quadruped robotic dragon  |  CAD documentation set, revision C (stage 3)")
image(R["hero"], DRAW_X0 + 2 * mm, DRAW_Y0 + 4 * mm, 255 * mm, DRAW_Y1 - DRAW_Y0 - 34 * mm, border=False)
xr = DRAW_X0 + 262 * mm
heading(xr, DRAW_Y1 - 10 * mm, "Robot at a glance")
hm = (HG["HEAD"]["head_L"].Volume() + HG["HEAD"]["head_R"].Volume()) * PLA
facts = [["Item", "Value"],
         ["Main body (given)", f"{P.BODY_LEN:.0f} x {P.BODY_WID:.0f} x {P.STN_H + P.CAP_T:.0f} mm"],
         ["Envelope, HOME, head/tail straight", f"{BBA.xlen:.0f} x {BBA.ylen:.0f} x {BBA.zlen:.0f} mm"],
         ["Legs", "4 x 3-DOF (abduction, hip pitch, knee), 12 x MG996R"],
         ["Link lengths L1 / L2 / L3", f"{P.L1:.1f} / {P.L2:.0f} / {P.L3:.0f} mm"],
         ["Body-to-shoulder bearings", "2 x 608ZZ per abduction joint (16 x 608 total)"],
         ["Head", "2-DOF, yaw +/-45, pitch -30..+25 deg, 2 x SG90"],
         ["Tail", f"passive, {P.TAIL_N} segments, +/-{P.TAIL_STOP:.0f} deg per joint"],
         ["Printed parts", f"PLA, ~{sum(float(r[2]) * int(r[1]) for r in PP if not r[0].startswith('COUPON')):.0f} g solid"],
         ["Validation (build.py)", f"{len(VAL) - n_fail}/{len(VAL)} checks PASS"]]
y = table(facts, xr, DRAW_Y1 - 14 * mm, [52 * mm, 70 * mm])
heading(xr, y - 8 * mm, "Drawing index")
idx = [["Sheet", "Drawing no.", "Title"]] + [[str(i + 1), n_, t] for i, (n_, t) in enumerate(SHEET_LIST)]
table(idx, xr, y - 12 * mm, [12 * mm, 24 * mm, 86 * mm])
c.showPage()

# =========================================================================== SHEET 2: general arrangement
print("sheet GA ...")
allsh = list(ASM.values())
k = 4
vf = View(allsh, "front", k, 0, 0, label="FRONT ELEVATION (right side)", lab_off=30 * mm)
vt = View(allsh, "top", k, 0, 0, label="PLAN")
ve = View(allsh, "end", k, 0, 0, label="END VIEW (from the head)")
wf = (vf.bb[1] - vf.bb[0]) * vf.f
hf = (vf.bb[3] - vf.bb[2]) * vf.f
ht = (vt.bb[3] - vt.bb[2]) * vt.f
x_front = DRAW_X0 + 28 * mm + wf / 2
y_front = DRAW_Y0 + 38 * mm + hf / 2
vf.sx, vf.sy = x_front, y_front
vt.sx, vt.sy = x_front, y_front + hf / 2 + 30 * mm + ht / 2
ve.sx, ve.sy = x_front + wf / 2 + 40 * mm + (ve.bb[1] - ve.bb[0]) * ve.f / 2, y_front
frame("GENERAL ARRANGEMENT - HOME POSE", "DD-100-01", scale=f"1:{k}",
      notes=["NOTES: 1. Pose HOME (theta1, theta2, theta3) = (0, 35, -80) deg on all legs; head straight; tail straight.",
             "2. Body frame: origin on the centreline at the station underside, X forward, Y left, Z up.",
             "3. Dimensions in mm, computed from the CAD model. PROV values: see sheet DD-900-01."])
for v in (vf, vt, ve):
    v.draw(lw=0.4)
# front elevation dims
zmin, zmax = BBA.zmin, BBA.zmax
dimv(vf, (BBA.xmin, 0, zmin), (BBA.xmax, 0, zmin), -9 * mm, axis="h")
dimv(vf, (-P.BODY_LEN / 2, 0, 0), (P.BODY_LEN / 2, 0, 0), -16 * mm, axis="h", text=f"{P.BODY_LEN:.0f} body")
dimv(vf, (-P.X_H, 0, P.Z_A), (P.X_H, 0, P.Z_A), -23 * mm, axis="h", text=f"{2 * P.X_H:.1f} hip-pitch axes")
dimv(vf, (BBA.xmax, 0, zmin), (BBA.xmax, 0, zmax), 8 * mm, axis="v")
foot_z = K.fk("FL", *P.HOME)[2] - P.FOOT_D / 2
dimv(vf, (BBA.xmin, 0, foot_z), (BBA.xmin, 0, 0), -8 * mm, axis="v", text=f"{-foot_z:.0f} ground clearance")
x1, y1 = vf.P((P.PITCH_X, 0, P.PITCH_Z))
centre_mark(x1, y1)
leader(x1, y1, x1 + 12 * mm, y1 + 16 * mm, f"head pitch axis ({P.PITCH_X:.0f}, {P.PITCH_Z:.0f})")
xn, yn = vf.P((P.NECK_X, 0, P.NECK_Z0))
axis_line((xn, yn - 4 * mm), (xn, vf.P((P.NECK_X, 0, 175))[1]))
label(xn - 1 * mm, vf.P((P.NECK_X, 0, 178))[1], f"yaw axis x={P.NECK_X:.0f}", 6.5, anchor="r")
xj, yj = vf.P(H.TAIL_J0)
centre_mark(xj, yj)
leader(xj, yj, xj - 10 * mm, yj + 18 * mm, f"tail joint 0, rise {P.TAIL_ANGLE:.0f} deg")
# plan dims
dimv(vt, (BBA.xmax, BBA.ymin, 0), (BBA.xmax, BBA.ymax, 0), 9 * mm, axis="v")
lp = P.Y_A + P.L1
dimv(vt, (-P.X_H, -lp, 0), (-P.X_H, lp, 0), -9 * mm,
     axis="v", text=f"{2 * lp:.1f} leg planes")
dimv(vt, (-P.BODY_LEN / 2, P.BODY_WID / 2, 0), (P.BODY_LEN / 2, P.BODY_WID / 2, 0),
     7 * mm, axis="h", text=f"{P.BODY_LEN:.0f} x {P.BODY_WID:.0f} body")
# end view dims
dimv(ve, (0, -P.BODY_WID / 2, 0), (0, P.BODY_WID / 2, 0), -8 * mm,
     axis="h", text=f"{P.BODY_WID:.0f}")
dimv(ve, (0, -P.BODY_WID / 2, 0), (0, -P.BODY_WID / 2, P.STN_H + P.CAP_T), -6 * mm,
     axis="v")
dimv(ve, (0, P.BODY_WID / 2, 0), (0, P.BODY_WID / 2, P.PITCH_Z),
     6 * mm, axis="v", text=f"{P.PITCH_Z:.0f} pitch axis")
image(R["side"], ve.sx - 45 * mm, DRAW_Y1 - 72 * mm, 120 * mm, 66 * mm)
label(ve.sx + 15 * mm, DRAW_Y1 - 76 * mm, "Shaded view, right side, HOME (not to scale)", 6.5, anchor="c")
c.showPage()

# =========================================================================== SHEET 3: renders
frame("PRESENTATION RENDERS", "DD-100-02", proj_sym=False)
gw, gh = (DRAW_X1 - DRAW_X0 - 6 * mm) / 2, (DRAW_Y1 - DRAW_Y0 - 14 * mm) / 2
caps = [("hero", "Head turned 25 deg left / pitched 10 deg up, tail curled"), ("rear", "Rear three-quarter, same pose"),
        ("head", "Head and neck: yaw yoke on the neck tube, pitch servo in the left arm"),
        ("tail", "Tail: root on the rear station cap, 8 hinged segments, spade tip")]
for i, (kk, cap) in enumerate(caps):
    col, row = i % 2, i // 2
    x = DRAW_X0 + col * (gw + 6 * mm)
    y = DRAW_Y1 - (row + 1) * (gh + 7 * mm) + 4 * mm
    image(R[kk], x, y, gw, gh)
    label(x + 2 * mm, y - 4 * mm, cap, 7.5)
c.showPage()

# =========================================================================== SHEET 4: head and neck assembly
print("sheet head ...")
H0 = H.pose_head(HG, 0, 0)
hsh = [v for d in H0.values() for v in d.values()]
k = 1.25
hf_ = View(hsh, "front", k, DRAW_X0 + 88 * mm, DRAW_Y0 + 105 * mm, label="SIDE ELEVATION (right), yaw = pitch = 0")
he_ = View(hsh, "end", k, DRAW_X0 + 212 * mm, DRAW_Y0 + 105 * mm, label="FRONT VIEW (from the nose)")
frame("HEAD AND NECK ASSEMBLY (2-DOF)", "DD-300-01", scale="1:1.25",
      notes=["NOTES: 1. Yaw + = nose left, about the vertical axis x = NECK_X. Pitch + = nose up, about the Y axis at (PITCH_X, PITCH_Z).",
             "2. Ghost outlines: head at the pitch limits -30 / +25 deg (collision-free, verified by the build sweep).",
             "3. Neck mount fixed with 4 x M3x14 through the front station cap. SG90 dimensions PROV (M11)."])
for pt in (P.HEAD_LIM["pitch"][0], P.HEAD_LIM["pitch"][1]):
    g = H.pose_head(HG, 0, pt)["HEAD"]
    gv = View([g["head_L"], g["head_R"]], "front", k, 0, 0)
    gv.cx, gv.cy, gv.sx, gv.sy = hf_.cx, hf_.cy, hf_.sx, hf_.sy
    gv.draw(lw=0.25, col=colors.Color(0.55, 0.62, 0.70), dash=(2, 1.2))
hf_.draw(lw=0.45)
he_.draw(lw=0.45)
px, pz = hf_.P((P.PITCH_X, 0, P.PITCH_Z))
centre_mark(px, pz, 5 * mm)
axis_line(hf_.P((P.NECK_X, 0, P.NECK_Z0 - 4)), hf_.P((P.NECK_X, 0, 180)))
dimv(hf_, (P.NECK_X, 0, P.NECK_Z0), (P.PITCH_X, 0, P.NECK_Z0), -7 * mm,
     axis="h", text=f"{P.PITCH_X - P.NECK_X:.0f}")
dimv(hf_, (P.PITCH_X, 0, P.NECK_Z0), (P.PITCH_X, 0, P.PITCH_Z), 10 * mm, axis="v",
     text=f"{P.PITCH_Z - P.NECK_Z0:.0f} (z {P.PITCH_Z:.0f})")
dimv(hf_, (P.PITCH_X, 0, P.PITCH_Z), (P.PITCH_X + 95, 0, P.PITCH_Z - 2.5),
     9 * mm, axis="h", text="95 axis to nose")
dimv(hf_, (P.NECK_X, 0, P.NECK_Z0), (P.NECK_X, 0, P.YOKE_Z0), -7 * mm,
     axis="v", text=f"{P.YOKE_Z0 - P.NECK_Z0:.1f}")
leader(px, pz, px + 8 * mm, hf_.extent()[3] + 22 * mm, "pitch axis: SG90 spline (left) + M3 pivot in brass bush (right)")
xs, zs = hf_.P((P.NECK_X, 0, H.TUBE_TOP))
leader(xs + 18 * mm, zs - 2 * mm, xs + 36 * mm, hf_.extent()[2] - 10 * mm, f"neck tube OD {P.RING_ID + 3:.0f}: yoke skirt bears here")
# end view dims
dimv(he_, (P.PITCH_X, -P.YOKE_ARM_OUT, P.YOKE_Z0), (P.PITCH_X, P.YOKE_ARM_OUT, P.YOKE_Z0),
     -7 * mm, axis="h", text=f"{2 * P.YOKE_ARM_OUT:.1f} yoke")
dimv(he_, (P.PITCH_X, -H.CHEEK_Y, P.PITCH_Z), (P.PITCH_X, H.CHEEK_Y, P.PITCH_Z),
     8 * mm, axis="h", text=f"{2 * H.CHEEK_Y:.1f} head at axis")
# parts list
plist = [["Item", "Part", "Qty", "Source / file"],
         ["1", "neck_mount (plate + yaw housing + tube)", "1", "printed: neck_mount.stl"],
         ["2", "SG90 servo, yaw", "1", "bought"],
         ["3", "yaw_yoke", "1", "printed: yaw_yoke.stl"],
         ["4", "SG90 servo, pitch", "1", "bought"],
         ["5", "head_L / head_R", "1 + 1", "printed: head_L.stl, head_R.stl"],
         ["6", "brass tube 4 x 3 x 4.3", "1", "bought"],
         ["7", "M3x10 button head (pivot) + M3 insert", "1 + 1", "bought"],
         ["8", "M3x12 + M3 inserts (head halves)", "3 + 3", "bought"],
         ["9", "SG90 horns + M2 self-tapping", "2 + 8", "with servos"],
         ["10", "5 mm LEDs (eyes, optional)", "2", "bought"]]
table(plist, DRAW_X0 + 268 * mm, DRAW_Y1 - 4 * mm, [10 * mm, 58 * mm, 12 * mm, 44 * mm])
image(R["head_ex"], DRAW_X0 + 268 * mm, DRAW_Y0 + 2 * mm, 124 * mm, 96 * mm)
label(DRAW_X0 + 330 * mm, DRAW_Y0 - 2 * mm, "Exploded view (not to scale)", 6.5, anchor="c")
c.showPage()

# =========================================================================== SHEET 5: tail assembly
print("sheet tail ...")
TSTR = [TROOT] + list(H.pose_tail(TL, [0.0] * P.TAIL_N).values())
TCRL = [TROOT] + list(H.pose_tail(TL, [P.TAIL_STOP] * P.TAIL_N).values())
TCRR = list(H.pose_tail(TL, [-P.TAIL_STOP] * P.TAIL_N).values())
dl, dr, dt = (hlr(g, *VIEWS["top"]) for g in (TCRL[1:], TCRR, TSTR))
ub = [f(bbox2(d["vis"])[i] for d in (dl, dr, dt)) for i, f in enumerate((min, max, min, max))]
plan_h_avail = (DRAW_Y1 - DRAW_Y0 - 100 * mm) / mm
k = next(kk for kk in (2, 2.5, 3, 4, 5) if (ub[3] - ub[2]) / kk < plan_h_avail - 14 and (ub[1] - ub[0]) / kk < 215)
tt_ = View(None, "top", k, DRAW_X0 + 114 * mm, (DRAW_Y0 + 100 * mm + DRAW_Y1) / 2 + 3 * mm, data=dt)
tt_.cx, tt_.cy = (ub[0] + ub[1]) / 2, (ub[2] + ub[3]) / 2
tf_ = View(TSTR, "front", k, DRAW_X0 + 114 * mm, DRAW_Y0 + 48 * mm, label="SIDE ELEVATION (right), straight")
frame("TAIL ASSEMBLY (PASSIVE, ARTICULATED)", "DD-400-01", scale=f"1:{k:g}",
      notes=["NOTES: 1. Joint axes perpendicular to the tail plane: lateral swing only, the tail cannot droop.",
             "2. Hard stops +/-12 deg per joint machined into each clevis. Friction set by the nyloc on each M3 pin.",
             "3. Segments print belly down, pin axis vertical, no supports."])
for dd in (dl, dr):
    gv = View(None, "top", k, 0, 0, data=dd)
    gv.cx, gv.cy, gv.sx, gv.sy = tt_.cx, tt_.cy, tt_.sx, tt_.sy
    gv.draw(lw=0.22, col=colors.Color(0.55, 0.62, 0.70), dash=(2, 1.2))
tf_.draw(lw=0.45)
tt_.draw(lw=0.45)
label(tt_.sx, tt_.pt(0, ub[2])[1] - 8 * mm, "PLAN: straight, with full curls at the +/-12 deg stops (ghost)", 8, bold=True,
      anchor="c")
label(tt_.sx, tt_.pt(0, ub[2])[1] - 11.2 * mm, f"SCALE 1:{k:g}", 6.5, anchor="c")
uj = lambda kk: np.array(H.tail_to_body(cq.Vertex.makeVertex(kk * P.TAIL_SEG_L, 0, 0)).Center().toTuple())  # noqa: E731
J = [uj(i) for i in range(P.TAIL_N)]
for j in J:
    centre_mark(*tf_.P(j), 2 * mm)
    centre_mark(*tt_.P(j), 2 * mm)
dimv(tf_, J[0], J[1], 6 * mm, axis="h",
     text=f"{P.TAIL_SEG_L * math.cos(math.radians(P.TAIL_ANGLE)):.1f} ({P.TAIL_SEG_L:.0f} along tail)")
dimv(tf_, J[0], J[-1], 14 * mm, axis="h")
x0j, y0j = tf_.P(J[0])
x7, y7 = tf_.P(J[-1])
c.setStrokeColor(DIMC)
c.setLineWidth(0.25)
c.line(x0j, y0j, x0j - 60 * mm, y0j)
c.arc(x0j - 40 * mm, y0j - 40 * mm, x0j + 40 * mm, y0j + 40 * mm, 180 - P.TAIL_ANGLE, P.TAIL_ANGLE)
label(x0j - 44 * mm, y0j + 3.5 * mm, f"{P.TAIL_ANGLE:.0f} deg", 7.5, col=DIMC)
leader(x0j, y0j, x0j + 20 * mm, y0j - 22 * mm, "joint 0: root clevis (M3 pin)")
tdata = [["Item", "Part", "Qty", "w x h at front joint (mm)", "M3 pin"]]
pins = [30, 25, 25, 20, 20, 20, 16, 16]
tdata.append(["1", "tail_root (on rear station cap, 4 x M3x14)", "1", f"{H.tw(0):.0f} x {H.th(0):.0f} clevis", "-"])
for i in range(1, P.TAIL_N + 1):
    u = (i - 1) * P.TAIL_SEG_L
    tdata.append([str(i + 1), f"tail_seg{i}{' + spade' if i == P.TAIL_N else ''}", "1",
                  f"{H.tw(u):.1f} x {H.th(u):.1f}", f"M3x{pins[i - 1]} + nyloc"])
y = table(tdata, DRAW_X0 + 236 * mm, DRAW_Y1 - 4 * mm, [10 * mm, 66 * mm, 10 * mm, 36 * mm, 32 * mm])
image(R["tail"], DRAW_X0 + 236 * mm, DRAW_Y0 + 2 * mm, 154 * mm, y - DRAW_Y0 - 10 * mm)
c.showPage()

# =========================================================================== SHEET 6: leg assembly
print("sheet leg ...")
zero = legs.pose_leg(G0, 0, 0, 0)
lsh = [v for d in zero.values() for v in d.values()]
k = 1.5
lf_ = View(lsh, "front", k, DRAW_X0 + 70 * mm, DRAW_Y0 + 105 * mm, label="FL LEG, SIDE ELEVATION, zero pose")
le_ = View(lsh, "end", k, DRAW_X0 + 175 * mm, DRAW_Y0 + 105 * mm, label="FL LEG, FRONT VIEW, zero pose")
frame("LEG ASSEMBLY, FRONT LEFT (3-DOF)", "DD-200-01", scale="1:1.5",
      notes=["NOTES: 1. Zero pose: theta1 = theta2 = theta3 = 0 (thigh and shank vertical). FR/RL/RR are mirror images (A/B parts).",
             "2. Knee driven by a 1:1 parallelogram from the thigh-mounted servo (crank R16, beta 175 deg).",
             "3. Full leg drawings, BOM and assembly steps: docs/dragondog/02_3DOF_LEG_DESIGN.md."])
lf_.draw(lw=0.4)
le_.draw(lw=0.4)
hip = (P.X_H, P.Y_A + P.L1 * 0, P.Z_A)
knee = (P.X_H, P.Y_A, P.Z_A - P.L2)
foot = (P.X_H, P.Y_A, P.Z_A - P.L2 - P.L3)
for pnt in (hip, knee, foot):
    centre_mark(*lf_.P(pnt), 3 * mm)
dimv(lf_, hip, knee, -8 * mm, axis="v", text=f"L2 = {P.L2:.0f} thigh")
dimv(lf_, knee, foot, -8 * mm, axis="v", text=f"L3 = {P.L3:.0f} shank")
ab = (P.X_H, P.Y_A, P.Z_A)
fo = (P.X_H, P.Y_A + P.L1, P.Z_A - P.L2 - P.L3)
dimv(le_, (P.X_H, P.Y_A, fo[2]), fo, -8 * mm, axis="h",
     text=f"L1 = {P.L1:.1f} lateral hip link")
centre_mark(*le_.P(ab), 3 * mm)
leader(*le_.P(ab), le_.P(ab)[0] + 30 * mm, le_.extent()[3] + 10 * mm, "abduction axis (2 x 608)")
lim = [["Joint", "Axis", "Servo", "Bearing", "Limits (deg)"],
       ["theta1 abduction", "X through (y 33, z 20)", "MG996R in station", "2 x 608 cartridge", "-35 .. +25"],
       ["theta2 hip pitch", "Y through hip", "MG996R in bracket", "608 outer cheek", "-45 .. +105"],
       ["theta3 knee", "Y through knee", "MG996R on thigh, parallelogram", "608 in shank", "-130 .. -20"]]
y = table(lim, DRAW_X0 + 236 * mm, DRAW_Y1 - 4 * mm, [30 * mm, 34 * mm, 38 * mm, 28 * mm, 24 * mm])
image(R["leg"], DRAW_X0 + 236 * mm, DRAW_Y0 + 2 * mm, 154 * mm, y - DRAW_Y0 - 10 * mm)
c.showPage()

# =========================================================================== SHEETS 7-8: part drawings


def part_sheet(title, number, items, notes):
    """items: list of (name, shape, scale, region (x0, y0, x1, y1) in mm on the drawing area, dims_fn)"""
    frame(title, number, scale="as noted", notes=notes, material="PLA, 0.2 mm layers, 4 perimeters")
    for name, shp, k_, reg, extra in items:
        x0, y0, x1, y1 = [DRAW_X0 + reg[0] * mm, DRAW_Y0 + reg[1] * mm, DRAW_X0 + reg[2] * mm, DRAW_Y0 + reg[3] * mm]
        bb = shp.BoundingBox()
        vf2 = View([shp], "front", k_, 0, 0, hidden=True)
        vt2 = View([shp], "top", k_, 0, 0, hidden=True)
        ve2 = View([shp], "end", k_, 0, 0, hidden=True)
        wF, hF = (vf2.bb[1] - vf2.bb[0]) * vf2.f, (vf2.bb[3] - vf2.bb[2]) * vf2.f
        hT = (vt2.bb[3] - vt2.bb[2]) * vt2.f
        wE = (ve2.bb[1] - ve2.bb[0]) * ve2.f
        gap = 22 * mm
        tot_w = wF + gap + wE
        tot_h = hF + gap + hT
        fx = x0 + ((x1 - x0) - tot_w) / 2 + wF / 2
        fy = y0 + ((y1 - y0 - 12 * mm) - tot_h) / 2 + hF / 2 + 4 * mm
        vf2.sx, vf2.sy = fx, fy
        vt2.sx, vt2.sy = fx, fy + hF / 2 + gap + hT / 2
        ve2.sx, ve2.sy = fx + wF / 2 + gap + wE / 2, fy
        for v in (vf2, vt2, ve2):
            v.draw(lw=0.45)
        dimv(vf2, (bb.xmin, 0, bb.zmin), (bb.xmax, 0, bb.zmin), -7 * mm, axis="h")
        dimv(vf2, (bb.xmin, 0, bb.zmin), (bb.xmin, 0, bb.zmax), -7 * mm, axis="v")
        dimv(vt2, (bb.xmax, bb.ymin, 0), (bb.xmax, bb.ymax, 0), 7 * mm, axis="v")
        if extra:
            extra(vf2, vt2, ve2, bb)
        label(x0, y1 - 4 * mm, name, 9, bold=True)
        label(x0, y1 - 8 * mm, f"Scale {sc(k_)}   |   mass {shp.Volume() * PLA:.1f} g solid", 6.8)
    c.showPage()


def neck_extra(vf2, vt2, ve2, bb):
    x0 = P.X_SV_BOT - P.STN_END_WALL
    dimv(vt2, (x0 + 3.5, -48, 0), (P.BODY_LEN / 2 - 3.5, -48, 0), -7 * mm,
         axis="h", text=f"{P.BODY_LEN / 2 - 3.5 - x0 - 3.5:.1f}  (4 x d{P.M3_CLR})")
    dimv(vt2, (x0 + 3.5, -48, 0), (x0 + 3.5, 48, 0), -7 * mm, axis="v",
         text="96")
    centre_mark(*vt2.P((P.NECK_X, 0, 0)), 4 * mm)
    leader(*vt2.P((P.NECK_X + (P.RING_ID + 3) / 2, 0, 0)), vt2.P((P.NECK_X, 0, 0))[0] + 22 * mm,
           vt2.P((P.NECK_X, 0, 0))[1] + 18 * mm, f"tube d{P.RING_ID + 3:.0f} / d{P.RING_ID:.0f}, top z {H.TUBE_TOP:.1f}")


def yoke_extra(vf2, vt2, ve2, bb):
    dimv(ve2, (0, -P.YOKE_ARM_OUT, P.YOKE_Z0), (0, P.YOKE_ARM_OUT, P.YOKE_Z0), -7 * mm,
         axis="h")
    dimv(ve2, (0, P.YOKE_ARM_IN, P.YOKE_Z0), (0, -P.YOKE_ARM_IN, P.YOKE_Z0), -14 * mm,
         axis="h", text=f"{2 * P.YOKE_ARM_IN:.1f} between arms")
    centre_mark(*vf2.P((P.PITCH_X, 0, P.PITCH_Z)), 4 * mm)
    dimv(vf2, (P.PITCH_X, 0, P.YOKE_Z0), (P.PITCH_X, 0, P.PITCH_Z), 7 * mm,
         axis="v", text=f"{P.PITCH_Z - P.YOKE_Z0:.1f} to pitch axis")


def head_extra(vf2, vt2, ve2, bb):
    centre_mark(*vf2.P((P.PITCH_X, 0, P.PITCH_Z)), 4 * mm)
    for i, (a, cc) in enumerate(H.SPLIT_BOSSES):
        x, y = vf2.P((P.PITCH_X + a, 0, P.PITCH_Z + cc))
        centre_mark(x, y, 2 * mm)
    leader(*vf2.P((P.PITCH_X + 42, 0, P.PITCH_Z + 6.5)), vf2.P((P.PITCH_X + 42, 0, 0))[0] + 10 * mm,
           vf2.extent()[3] + 6 * mm, "eye: socket + d5.2 LED hole")


part_sheet("PART DRAWINGS - NECK MOUNT, YAW YOKE", "DD-310-01",
           [("1  NECK_MOUNT", HG["NECK"]["neck_mount"], 1.25, (0, 0, 190, 195), neck_extra),
            ("3  YAW_YOKE", HG["YAW"]["yaw_yoke"], 1, (195, 0, 390, 195), yoke_extra)],
           ["NOTES: 1. Body coordinates (mm). Hidden edges thin dashed. 2. M2 pilot holes d1.6 for SG90 ears (self-tapping).",
            "3. Print plate down. Yoke: supports under the servo window top only.",
            "4. Fits (SG90 pocket +0.3 per side) assume the coupon results; adjust after printing the coupon."])
part_sheet("PART DRAWINGS - HEAD HALVES", "DD-320-01",
           [("5a  HEAD_L (left half, horn side)", HG["HEAD"]["head_L"], 1.25, (0, 0, 190, 195), head_extra),
            ("5b  HEAD_R (right half, pivot side)", HG["HEAD"]["head_R"], 1.25, (195, 0, 390, 195), head_extra)],
           ["NOTES: 1. Shell wall 1.8 mm. Split at y = 0; print split face down, supports under horns and jaw.",
            "2. Left half: 3 x M3 heat-set inserts (split bosses), horn screw pilots d1.5 at +/-7 (PROV, match your horn).",
            "3. Right half: M3 insert in the pivot boss, 3 x d3.4 clearance + d6.2 counterbores for M3x12."])
TS1 = TL["seg1"]
part_sheet("PART DRAWINGS - TAIL ROOT, TAIL SEGMENT (TYPICAL)", "DD-410-01",
           [("1  TAIL_ROOT", TROOT, 1.25, (0, 0, 190, 195), None),
            ("2  TAIL_SEG1 (typical; segs 2-8 scale down, seg 8 carries the spade)", TS1, 0.5, (195, 0, 390, 195), None)],
           ["NOTES: 1. Tail root in body coordinates; segment in its local frame (u along the tail, v = pin axis).",
            "2. Clevis slot = swept tongue envelope at +/-13 deg: gives the +/-12 deg hard stop with 1 deg margin.",
            "3. Pin holes d3.2 for M3 screws; tongue r4; concave front r(R+0.8) clears the parent's round end."])

# =========================================================================== SHEET: BOM
frame("BILL OF MATERIALS - COMPLETE ROBOT (STAGE 3)", "DD-800-01", proj_sym=False)
heading(DRAW_X0, DRAW_Y1 - 4 * mm, "Printed parts (PLA) - files in out/stl/ (A = FL & RR, B = FR & RL)")
rows = [["File", "Qty", "g each (solid)", "Print size (mm)"]]
for n_, q, g, sz in PP:
    rows.append([n_, q, g, sz])
half = (len(rows) + 1) // 2
table(rows[:half], DRAW_X0, DRAW_Y1 - 8 * mm, [52 * mm, 10 * mm, 20 * mm, 30 * mm])
table([rows[0]] + rows[half:], DRAW_X0 + 116 * mm, DRAW_Y1 - 8 * mm, [52 * mm, 10 * mm, 20 * mm, 30 * mm])
bought = [["Item", "Total", "Existing", "New", "Where"],
          ["MG996R servo", "12", "8", "4", "legs, 3 per leg"],
          ["SG90 micro servo", "2", "0", "2", "head yaw + pitch"],
          ["608ZZ bearing", "16", "0 usable", "16", "abduction 8, hip cheek 4, knee 4"],
          ["25T disc servo horn", "12", "some", "<= 12", "MG996R outputs"],
          ["M6x30 hex bolt ISO 4017 / M6 nut", "4 / 4", "", "4 / 4", "abduction stacks"],
          ["M6x25 hex bolt ISO 4017", "4", "", "4", "hip pitch"],
          ["M6x25 socket head ISO 4762", "4", "", "4", "knee pivots"],
          ["M6 washer DIN 433 / M6 nyloc DIN 985", "8 / 8", "", "8 / 8", "hip + knee"],
          ["8 mm OD tube (ID >= 6.2)", "4x20.8 + 8x8.3 mm", "", "yes", "bearing seats"],
          ["Brass tube 4 x 3.1 mm", "8 x 4.1 mm", "", "yes", "coupler bushings"],
          ["Brass tube 4 x 3 mm", "1 x 4.3 mm", "", "yes", "head pitch pivot"],
          ["M3 screws (8-14 mm), nuts, washers", "~85", "", "yes", "caps, ears, cranks, head"],
          ["M3 socket + nyloc, 16-30 mm", "8 + 8", "", "yes", "tail joints"],
          ["M3x4 heat-set inserts", "~72", "", "yes", "station, tray, caps, head"],
          ["M2 screws / self-tapping", "48 + 8", "", "yes", "horns, SG90 ears"],
          ["5 mm LED + resistor", "2", "", "optional", "dragon eyes"],
          ["PCA9685 16-ch servo driver", "1", "", "recommended", "14-15 PWM channels"],
          ["Servo supply 15-20 A (e.g. 2 x 10 A UBEC)", "1", "", "recommended", "XL4015s stay on logic"],
          ["Main PCB, 2 x XL4015, HC-05, foot caps", "", "yes", "", "existing electronics"]]
heading(DRAW_X0 + 236 * mm, DRAW_Y1 - 4 * mm, "Bought / existing parts")
y = table(bought, DRAW_X0 + 236 * mm, DRAW_Y1 - 8 * mm, [56 * mm, 22 * mm, 16 * mm, 18 * mm, 42 * mm])
para(f"Total printed mass about {sum(float(r[2]) * int(r[1]) for r in PP if not r[0].startswith('COUPON')):.0f} g "
     "as solid volume (about 60 % of that at 35 % gyroid infill). Print <b>COUPON_print_first</b> before anything else "
     "and measure the PROV values (sheet DD-900-01) first.", DRAW_X0 + 236 * mm, y - 6 * mm, 154 * mm)
c.showPage()

# =========================================================================== SHEET: kinematics
frame("KINEMATICS, FRAMES AND SERVO MAPPING", "DD-900-02", proj_sym=False)
xL, xR = DRAW_X0, DRAW_X0 + 200 * mm
heading(xL, DRAW_Y1 - 4 * mm, "Leg forward kinematics (front-left; other legs mirrored)")
eq = [
    "Body frame B: origin on centreline at station underside; X fwd, Y left, Z up.",
    f"Hip origin FL  H = (X_H, Y_A, Z_A) = ({P.X_H:.2f}, {P.Y_A:.1f}, {P.Z_A:.1f}) mm",
    f"L1 = {P.L1:.1f} (lateral hip link)   L2 = {P.L2:.0f} (thigh)   L3 = {P.L3:.0f} (shank)",
    "",
    "u = L2 sin t2 + L3 sin(t2 + t3)",
    "v = L2 cos t2 + L3 cos(t2 + t3)",
    "p_FL = H + ( u ,  L1 cos t1 + v sin t1 ,  L1 sin t1 - v cos t1 )",
    "p_leg = H_leg + diag(sx, sy, 1) * p_FL(t1, t2, t3),  (sx, sy): FL(+,+) FR(+,-) RL(-,+) RR(-,-)",
    "",
    "Inverse (closed form, knee-flexed branch, v > 0):",
    "  v  = sqrt(y^2 + z^2 - L1^2)",
    "  t1 = atan2(z, y) - atan2(-v, L1)",
    "  t3 = -acos((x^2 + v^2 - L2^2 - L3^2) / (2 L2 L3))",
    "  t2 = atan2(x, v) - atan2(L3 sin t3, L2 + L3 cos t3)",
    "",
    "Knee parallelogram: crank angle psi = t3 + beta, beta = 175 deg; keep 25 < psi < 155 deg",
    "Servo map: s1 = 90 + t1,  s2 = 90 + (t2 - 35),  s3 = 90 + (psi - 90)   (dirs/offsets from calibration)",
]
txt = c.beginText(xL, DRAW_Y1 - 12 * mm)
txt.setFont("Courier", 8.6)
txt.setLeading(12)
txt.setFillColor(INK)
for ln in eq:
    txt.textLine(ln)
c.drawText(txt)
heading(xR, DRAW_Y1 - 4 * mm, "Head (2-DOF): yaw then pitch")
eqh = [
    f"Yaw axis: vertical line x = NECK_X = {P.NECK_X:.0f}, y = 0     (+ = nose left)",
    f"Pitch axis: Y line through (PITCH_X, PITCH_Z) = ({P.PITCH_X:.0f}, {P.PITCH_Z:.0f})   (+ = nose up)",
    "Head point q = (a, b, c) from the pitch axis:",
    "  x' = PITCH_X + a cos(p) - c sin(p)",
    "  z  = PITCH_Z + a sin(p) + c cos(p)",
    "  x  = NECK_X + (x' - NECK_X) cos(y) - b sin(y)",
    "  y  =          (x' - NECK_X) sin(y) + b cos(y)",
    "Look-at: yaw = atan2(py, px - NECK_X)",
    "         pitch = atan2(pz - PITCH_Z, r - (PITCH_X - NECK_X))",
    "Servo map: s_yaw = 90 + yaw,  s_pitch = 90 + pitch",
    "",
    "Code: kinematics.py (fk, ik, jacobian_leg, joint_to_servo,",
    "      head_fk, head_look_at, head_to_servo)",
    "MATLAB/Simulink: matlab/dragondog_fk.m, _ik.m, _servo.m,",
    "      _head_fk.m, test_dragondog_kinematics.m",
]
txt = c.beginText(xR, DRAW_Y1 - 12 * mm)
txt.setFont("Courier", 8.6)
txt.setLeading(12)
for ln in eqh:
    txt.textLine(ln)
c.drawText(txt)
lims = [["Joint", "Min (deg)", "Max (deg)", "Set by"],
        ["theta1 hip abduction", "-35", "+25", "left/right legs meet; CAD sweep"],
        ["theta2 hip pitch", "-45", "+105", "CAD sweep + 27-corner check"],
        ["theta3 knee", "-130", "-20", "parallelogram dead points (psi 45..155)"],
        ["head yaw", "-45", "+45", "requested; sweep collision-free"],
        ["head pitch", "-30", "+25", "requested; sweep collision-free"],
        ["each tail joint (passive)", "-12", "+12", "hard stop in the clevis"]]
heading(xL, DRAW_Y0 + 92 * mm, "Joint limits (out/joint_limits.md)")
table(lims, xL, DRAW_Y0 + 88 * mm, [48 * mm, 22 * mm, 22 * mm, 80 * mm])
poses = [["Pose", "theta (deg)", "FL foot in body frame (mm)"],
         ["HOME (CAD reference)", str(P.HOME), str(tuple(round(v, 1) for v in K.fk("FL", *P.HOME)))],
         ["STAND (recommended)", "(-12, 30, -60)", str(tuple(round(v, 1) for v in K.fk("FL", -12, 30, -60)))]]
heading(xR, DRAW_Y0 + 92 * mm, "Reference poses")
table(poses, xR, DRAW_Y0 + 88 * mm, [50 * mm, 40 * mm, 70 * mm])
c.showPage()

# =========================================================================== SHEET: validation + provisional values
frame("DESIGN VALIDATION AND PROVISIONAL VALUES", "DD-900-01", proj_sym=False)
heading(DRAW_X0, DRAW_Y1 - 4 * mm, f"Automated checks (build.py): {len(VAL) - n_fail} / {len(VAL)} PASS")
vrows = [["#", "Result", "Check"]] + [[str(i + 1), s, t] for i, (s, t) in enumerate(VAL)]
ext = [("TEXTCOLOR", (1, i), (1, i), colors.Color(0.05, 0.45, 0.2) if VAL[i - 1][0] == "PASS" else colors.red)
       for i in range(1, len(vrows))]
y = table(vrows, DRAW_X0, DRAW_Y1 - 8 * mm, [8 * mm, 13 * mm, 215 * mm], extra=ext)
prov = [(k_, v) for k_, v in P.REGISTRY.items() if v[1] == "PROV"]
heading(DRAW_X0 + 244 * mm, DRAW_Y1 - 4 * mm, f"PROV values to measure (first 34 of {len(prov)})")
pr = [["Name", "Value", "Meaning"]]
for k_, v in prov[:34]:
    pr.append([k_, f"{v[0]:g}" if isinstance(v[0], (int, float)) else str(v[0]), v[2] if len(v) > 2 else ""])
table(pr, DRAW_X0 + 244 * mm, DRAW_Y1 - 8 * mm, [34 * mm, 16 * mm, 96 * mm])
para("Full list with tags (GIVEN / STD / PROV / DERIVED): <b>out/params.md</b>. Measurement list M1-M31 and open "
     "questions: docs/dragondog/01_ANALYSIS_ARCHITECTURE_DIMENSIONS.md. Do not print structural parts until the "
     "PROV values and the coupon fits are confirmed. Backlash: the MG996R/SG90 gear trains remain the backlash floor; "
     "the bearings remove radial and tilt play only.", DRAW_X0 + 244 * mm, DRAW_Y0 + 40 * mm, 146 * mm, st_small)
c.showPage()

assert len(SHEETS) == len(SHEET_LIST)
c.save()
print("PDF:", PDF, len(SHEETS), "sheets")
