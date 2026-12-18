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
import tail as T  # noqa: E402
import partnumbers as PN  # noqa: E402
import exploded as EXP  # noqa: E402
import release as REL  # noqa: E402
import wiring as W  # noqa: E402

OUT = os.path.join(HERE, "out")
REN = os.path.join(OUT, "renders")
os.makedirs(REN, exist_ok=True)
PDF = os.path.join(OUT, "DragonDog_CAD_Documentation.pdf")
DATE = datetime.date.today().isoformat()
REV = "K"          # K = stage 9 (MASMAX lettering, 10 x 4 wire passages, mass budget); J = stage 8 (split parts < 3 h print, shoulder review); A..D = stages 1-4, E = stage 5, F = stage 5 release, G = stage 6 (MG996R 4-hole mounts, M3 nuts, tail cables), H = stage 7 (wiring, battery, charging port)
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
B = {"station_F": S(legs.abd_station(False)), "station_R": S(legs.abd_station(True)),
     "cap_F": S(legs.abd_cap(False)), "cap_R": S(legs.abd_cap(True)), "tray": S(parts.tray()),
     "cover": S(parts.top_cover()), "ridge": S(parts.dorsal_ridge()), "pcb_clamp": S(parts.pcb_clamp()),
     "rump": S(parts.rump_fairing()), "shelf": S(parts.elec_shelf())}
cx = P.PCB_X0 + P.PCB_L / 2
BODY = {"F_station": B["station_F"], "R_station": corner(B["station_R"], -1, 1), "F_cap": B["cap_F"],
        "R_cap": corner(B["cap_R"], -1, 1), "tray": B["tray"], "cover": B["cover"], "ridge": B["ridge"],
        "rump": B["rump"], "shelf": B["shelf"],
        "pcb_clamp_R": B["pcb_clamp"], "pcb_clamp_F": B["pcb_clamp"].mirror("YZ", basePointVector=(cx, 0, 0))}
BODY.update(W.body_extras())                                   # stage 7: battery, HC-05, DC jack, static leads
G0 = {1: legs.leg_groups(False), -1: legs.leg_groups(True)}
BUDGET = W.loop_budget()
LOOPS = W.loops_home(BUDGET)


def place(s, sx, sy):
    if sx < 0:
        s = s.translate(cq.Vector(-2 * P.X_H, 0, 0))
    if sy < 0:
        s = s.mirror("XZ")
    return s


def leg_at(name, t):
    sx, sy = K.LEGS[name]
    posed = legs.pose_leg(G0[sx], *t)
    return {f"{name}_{k}": place(v, sx, sy) for d in posed.values() for k, v in d.items()}


HG = H.head_groups()
TL = T.tail_groups()
DRIVE = T.drive_parts()
FULL = K.tail_cable_full()


def tail_pose(frac, psi):
    th, ps = K.tail_joint_angles(frac * FULL * math.cos(math.radians(psi)), frac * FULL * math.sin(math.radians(psi)))
    return T.pose_tail(TL, th, ps)


def robot(t_leg=P.HOME, yaw=0.0, pitch=0.0, tail=(0.0, 0.0)):
    a = dict(BODY)
    for n in K.LEGS:
        a.update(leg_at(n, t_leg))
        if tuple(t_leg) == tuple(P.HOME):
            a[f"{n}_harness_loops"] = LOOPS[n]
    for g, d in H.pose_head(HG, yaw, pitch).items():
        for k, v in d.items():
            a[f"{g}_{k}"] = v
    for k, v in tail_pose(*tail).items():
        a["TAIL_" + k[5:]] = v
    for k, v in DRIVE.items():
        a["TDRV_" + k[5:]] = v
    return a


ASM = robot()
CURL = (0.75, 20.0)                 # 75 % of full cable travel, bend direction 20 deg towards the left of "up"
SHOW = robot(yaw=25.0, pitch=10.0, tail=CURL)
LIMS = {}
for ln in open(os.path.join(OUT, "joint_limits.md")).read().splitlines():
    m = re.match(r"\| ([\w ()/,-]+?) \| (-?[\d.]+%?) \|(?: ?(-?[\d.]*%?) ?\|)?\s*$", ln)
    if m:
        LIMS[m.group(1).strip()] = (m.group(2), m.group(3) or "")
print("model ready")

# =========================================================================== shaded renders (VTK, offscreen)
METAL, BRASS = REL.METAL, REL.BRASS     # colour scheme shared with the release (carrot body, grey legs)


def colour(name):
    if name.startswith("lettering_"):
        return (0.08, 0.08, 0.10)
    return REL.colour_of(name)


# stage 9: the raised MASMAX letters are the station's own material (same colour, 1 mm relief): in the renders they
# are drawn DARK (a thin copy 0.06 mm proud of the letter faces) so they read on the page. Only where a station is shown
# in its assembled place.
_LET = {}
for _k, _rear in (("F_station", False), ("R_station", True)):
    _t = S(legs.station_text(_rear))
    if _rear:
        _t = _t.mirror("YZ")
    _LET[_k] = [_s.translate(cq.Vector(0, 0.06 if _s.Center().y > 0 else -0.06, 0)) for _s in _t.Solids()]


def with_lettering(items):
    out_ = list(items)
    for name, s in items:
        for k_, sols in _LET.items():
            if name.endswith(k_) and S(s).isSame(S(BODY[k_])):      # same shape, same place (not exploded)
                out_ += [(f"lettering_{k_}_{i}", v) for i, v in enumerate(sols)]
    return out_


def render(items, fname, d, size=(2400, 1500), zoom=1.0, up=(0, 0, 1), edges=True, alpha=None, tess=0.12):
    if "--reuse-renders" in sys.argv and os.path.exists(os.path.join(REN, fname)):
        return os.path.join(REN, fname)
    n0 = len(items)
    items = with_lettering(items)
    if len(items) > n0:
        print(f"  {fname}: +{len(items) - n0} lettering overlays", flush=True)
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    ren = vtk.vtkRenderer()
    ren.SetBackground(1.0, 1.0, 1.0)
    for name, s in items:
        vs, ts = s.tessellate(tess, 0.2)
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
        op = (alpha or {}).get(name, 1.0) if not callable(alpha) else alpha(name)
        if op < 1.0:
            pr.SetOpacity(op)
        ren.AddActor(ac)
        if edges and op >= 1.0:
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
    if alpha:
        win.SetAlphaBitPlanes(1)
        win.SetMultiSamples(0)
        ren.SetUseDepthPeeling(1)
        ren.SetMaximumNumberOfPeels(40)
        ren.SetOcclusionRatio(0.05)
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
tail_items = [("TAIL_" + k[5:], v) for k, v in tail_pose(*CURL).items()]
tail_items += [("R_station", BODY["R_station"])] + [("TDRV_" + k[5:], v) for k, v in DRIVE.items()]
tail_items += [(n_, v) for n_, v in leg_at("RL", P.HOME).items()]
R["tail"] = render(tail_items, "tail_curled.png", (-0.75, 1.0, 0.8), zoom=1.2)
R["tail_l"] = render([("TAIL_" + k[5:], v) for k, v in tail_pose(0.6, 90.0).items()] +
                     [("R_station", BODY["R_station"]), ("R_cap", BODY["R_cap"]), ("rump", BODY["rump"])],
                     "tail_left_curl.png", (-0.2, 0.25, 1.0), zoom=1.2)
fl = {k: v for k, v in leg_at("FL", P.HOME).items()}
fl.update({"F_station": BODY["F_station"], "F_cap": BODY["F_cap"]})
R["leg"] = render(list(fl.items()), "leg_FL_HOME.png", (0.55, 1.0, 0.45), zoom=1.2)
R["top"] = render(list(SHOW.items()), "top_view_posed.png", (0.0, 0.0, 1.0), zoom=1.1, up=(0, 1, 0))
# ---- stage 6: MG996R 4-hole mounts
FLB = legs.pose_leg(G0[1], 0, 0, 0)
SECB = cq.Solid.makeBox(85, 40, 80, cq.Vector(70, P.Y_A - 40, -5))          # section through the servo centre plane
abd_items = [("F_station", BODY["F_station"].intersect(SECB))] + \
    [(f"FL_{k}", FLB["BODY"][k].intersect(SECB)) for k in
     ("abd_servo", "abd_ear_bar_lo", "abd_ear_bar_up", "abd_ear_screws", "608a_in", "608a_out")] + \
    [("F_cap", BODY["F_cap"].intersect(SECB))]
R["m_abd"] = render(abd_items, "mount_abduction.png", (-0.25, 1.0, 0.3), zoom=1.3)
R["m_hip"] = render([(f"FL_{k}", FLB["BRACKET"][k]) for k in ("bracket", "hip_servo", "hip_ear_screws")],
                    "mount_hip.png", (0.35, 1.0, 0.6), zoom=1.3)
R["m_knee"] = render([(f"FL_{k}", FLB["THIGH"][k]) for k in ("thigh", "knee_servo", "knee_ear_screws")],
                     "mount_knee.png", (0.4, -1.0, 0.35), zoom=1.3)
# ---- stage 6: tail cable routing
CAB0 = T.cables()
cab_items = [("R_station", BODY["R_station"])] + [("TDRV_" + k[5:], v) for k, v in DRIVE.items()] + \
    [("TDRV_" + k[5:], v) for k, v in CAB0.items()] + [("TAIL_" + k[5:], v) for k, v in tail_pose(0.0, 0.0).items()]
TRANS = (lambda n: 0.22 if (n.startswith("TAIL_") or n == "R_station") else 1.0)
R["cab_top"] = render(cab_items, "tail_cables_plan.png", (0.0, 0.0, 1.0), zoom=1.25, up=(0, 1, 0), alpha=TRANS)
R["cab_iso"] = render(cab_items, "tail_cables_iso.png", (0.55, 0.9, 0.85), zoom=1.3, alpha=TRANS)
th_c, ps_c = K.tail_joint_angles(1.0 * FULL, 0.0)
CABC = T.cables(th_c, ps_c)
curl_items = [("TAIL_" + k[5:], v) for k, v in T.pose_tail(TL, th_c, ps_c).items()] + \
    [("TDRV_" + k[5:], v) for k, v in CABC.items()] + [("R_station", BODY["R_station"])] + \
    [("TDRV_" + k[5:], v) for k, v in DRIVE.items()]
R["cab_curl"] = render(curl_items, "tail_cables_curled_up.png", (0.05, 1.0, 0.2), zoom=1.15,
                       alpha=(lambda n: 0.25 if (n.startswith("TAIL_") or n == "R_station") else 1.0))
# ---- stage 7: wiring
HIDE_W = ("cover", "ridge", "rump", "F_cap", "R_cap", "NECK_", "YAW_", "HEAD_", "TAIL_", "shelf", "battery", "hc05")
TR_W = (lambda n: 0.18 if n in ("F_station", "R_station", "tray") else 1.0)
w_items = [(k, v) for k, v in ASM.items() if not k.startswith(HIDE_W)]
R["w_iso"] = render(w_items, "wiring_iso.png", (0.55, 1.0, 0.75), zoom=1.15, alpha=TR_W)
R["w_plan"] = render(w_items, "wiring_plan.png", (0.0, 0.0, 1.0), zoom=1.1, up=(0, 1, 0), alpha=TR_W)
FLH = {k: v for k, v in leg_at("FL", P.HOME).items()}
pod_items = [(k, v) for k, v in FLH.items() if any(t_ in k for t_ in ("bracket", "hip_servo", "hip_lead_key",
             "harness", "thigh", "knee_servo", "hip_ear", "knee_ear", "hip_cheek"))]
pod_items += [("FL_harness_loops", LOOPS["FL"]), ("F_station", BODY["F_station"])]
R["w_pod"] = render(pod_items, "wiring_pod_under.png", (-0.35, 0.75, -0.8), zoom=1.35,
                    alpha=(lambda n: 0.25 if n == "F_station" else 1.0))
KEYX = {"FL_hip_lead_key": cq.Vector(0, 30, 0)}
key_items = [(f"FL_{k}", FLB["BRACKET"][k].translate(KEYX.get(f"FL_{k}", cq.Vector(0, 0, 0))))
             for k in ("bracket", "hip_servo", "hip_lead_key", "harness_pod")]
R["w_key"] = render(key_items, "wiring_hip_lead_key.png", (-0.8, 0.9, 0.35), zoom=1.45)
bat_items = [(k, BODY[k]) for k in ("tray", "shelf", "battery", "hc05", "dc_jack", "harness_charge", "harness_batt_main",
                                    "pcb_clamp_F", "pcb_clamp_R")]
R["w_batt"] = render(bat_items, "wiring_battery_charge.png", (0.25, 1.0, 0.55), zoom=1.3,
                     alpha=(lambda n: 0.3 if n == "tray" else 1.0))
SECA = cq.Solid.makeBox(14, 60, 30, cq.Vector(70.5, 0, -2))      # section x 70.5..84.5 through the abduction boot
abd_w = [("F_station", BODY["F_station"].intersect(SECA)), ("FL_abd_servo", FLB["BODY"]["abd_servo"].intersect(SECA)),
         ("harness_front_abd_L", BODY["harness_front_abd_L"])]
R["w_abd"] = render(abd_w, "wiring_abduction_boot.png", (-1.0, 0.35, 0.25), zoom=1.4)
print("renders done")
if os.environ.get("DD_RENDERS_ONLY"):          # quick check of the shaded renders only
    sys.exit(0)

# =========================================================================== HLR projection


def hlr(shapes, N, Vx, hidden=False, smooth=False):
    """Hidden-line projection. Stage 8: the exact solver can fail numerically ("knots too close") on an axis view;
    then the view direction is turned by about 0.05 deg (invisible on the sheet) and it is run again."""
    err = None
    for dn in ((0.0, 0.0), (0.001, 0.0007), (-0.0015, 0.001)):
        Nn = (N[0] + dn[0] * (1 - abs(N[0])), N[1] + dn[1] * (1 - abs(N[1])),
              N[2] + (dn[0] + dn[1]) * (1 - abs(N[2])))
        try:
            return _hlr(shapes, Nn, Vx, hidden, smooth)
        except Exception as e_:
            err = e_
            print("hlr retry", N, str(e_)[:50])
    raise err


def _hlr(shapes, N, Vx, hidden=False, smooth=False):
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
c.setTitle("DragonDog - CAD documentation, stage 6")
c.setAuthor("DragonDog project (generated with Claude Code)")
c.setSubject("Quadruped dragon robot: rounded barrel body, short housed hip joints, side shoulders, knees back, 2-DOF head, continuum tail")
SHEETS = []
SHEET_LIST = [("DD-000-00", "COVER SHEET AND DRAWING INDEX"), ("DD-100-01", "GENERAL ARRANGEMENT - HOME POSE"),
              ("DD-100-02", "PRESENTATION RENDERS"),
              ("DD-100-03", "EXPLODED VIEW - COMPLETE ROBOT, SUB-ASSEMBLIES"),
              ("DD-150-01", "EXPLODED VIEW - BODY / CHASSIS, PART NUMBERS"),
              ("DD-300-01", "HEAD AND NECK ASSEMBLY (2-DOF)"),
              ("DD-350-01", "EXPLODED VIEW - HEAD AND NECK, PART NUMBERS"),
              ("DD-400-01", "TAIL ASSEMBLY (2-AXIS CABLE-DRIVEN CONTINUUM)"),
              ("DD-450-01", "EXPLODED VIEW - TAIL AND TAIL DRIVE, PART NUMBERS"),
              ("DD-460-01", "TAIL CABLE ROUTING AND DRUM WINDING"),
              ("DD-200-01", "LEG ASSEMBLY, FRONT LEFT (3-DOF, KNEE BACK)"),
              ("DD-250-01", "EXPLODED VIEW - LEG (FRONT LEFT), PART NUMBERS"),
              ("DD-260-01", "MG996R 4-HOLE MOUNTS, M3 NUT TRAPS"),
              ("DD-170-01", "WIRING: SERVO LEADS, BATTERY, CHARGING PORT"),
              ("DD-215-01", "SHOULDER (ABDUCTION) JOINT REVIEW"),
              ("DD-110-11", "PART DRAWINGS - STATION SPLIT (END PLATE, HALF)"),
              ("DD-120-11", "PART DRAWINGS - TRAY PIECE, COVER HALF (SPLIT PARTS)"),
              ("DD-210-01", "PART DRAWINGS - SHOULDER PODS (FRONT / REAR)"),
              ("DD-310-01", "PART DRAWINGS - NECK MOUNT, YAW YOKE"), ("DD-320-01", "PART DRAWINGS - HEAD HALVES"),
              ("DD-410-01", "PART DRAWINGS - TAIL MOUNT, TAIL SEGMENT (TYPICAL)"),
              ("DD-800-01", "BILL OF MATERIALS - COMPLETE ROBOT (STAGE 9)"),
              ("DD-900-02", "KINEMATICS, FRAMES AND SERVO MAPPING"),
              ("DD-900-03", "MASS BUDGET AND SERVO LOAD CHECK"),
              ("DD-900-01", "DESIGN VALIDATION AND PROVISIONAL VALUES")]
INK = colors.Color(0.08, 0.10, 0.14)
ACC = colors.Color(0.78, 0.37, 0.05)          # burnt carrot accent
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
    field(cols[2], rows[0], "Revision", f"{REV}  (stage 9)", 9, True)
    fs = 13
    while c.stringWidth(title, "Helvetica-Bold", fs) > 115 * mm:
        fs -= 0.5
    c.setFont("Helvetica-Bold", fs)
    c.drawString(x0 + 2 * mm, rows[1] + 12.5 * mm, title)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.Color(0.3, 0.33, 0.37))
    c.drawString(x0 + 2 * mm, rows[1] + 4 * mm, "DRAGONDOG  -  quadruped dragon robot, side shoulders / knees back / 2-DOF head / continuum tail")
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
                ts.append(("BACKGROUND", (0, i), (-1, i), colors.Color(0.995, 0.95, 0.90)))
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
        m = re.match(r"\| (\w+) \| (\d+) \| ([\d.]+) \| ([\d x]+) \|", ln)
        if m and m.group(1) in PN.PRINTED:
            rows.append(m.groups())
    return rows


VAL = read_validation()
PP = printed_parts()
n_fail = sum(1 for s, _ in VAL if s == "FAIL")
BBA = cq.Compound.makeCompound(list(ASM.values())).BoundingBox()

# =========================================================================== exploded-view sheets (balloons + part numbers)
def _unit(v):
    v = np.array(v, dtype=float)
    return tuple(v / np.linalg.norm(v))


ISO = {"fr": (_unit((1, -1, 0.75)), _unit((1, 1, 0))),       # from front-right, above
       "fl": (_unit((1, 1, 0.7)), _unit((-1, 1, 0))),        # from front-left, above
       "rl": (_unit((-1, 1, 0.8)), _unit((-1, -1, 0)))}      # from rear-left, above
for _k, _v in ISO.items():
    VIEWS["iso_" + _k] = _v
NICE_K = (0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)


def _spread(ys, top, bot, sp):
    """Balloon y positions near the anchor ys (sorted high -> low), at least sp apart, inside [bot, top]."""
    out = []
    for y in ys:
        y = min(y, top) if not out else min(y, out[-1] - sp)
        out.append(y)
    if out and out[-1] < bot:
        d = bot - out[-1]
        out = [y + d for y in out]
        for i in range(len(out) - 2, -1, -1):
            if out[i] < out[i + 1] + sp:
                out[i] = out[i + 1] + sp
    return out


def exploded_sheet(title, number, items, iso, entries, notes, render_name, render_dir, table_title="PARTS LIST",
                   render_items=None):
    """items: {key: shape}. entries: list of (label, part no., description, [keys]) -> one balloon each,
    anchored at the centroid of the first key's shape; qty = number of keys."""
    shapes = list(items.values())
    xl, xr_ = DRAW_X0 + 30 * mm, DRAW_X0 + 234 * mm                # drawing box inside the balloon ring
    yb, yt = DRAW_Y0 + 24 * mm, DRAW_Y1 - 20 * mm
    v1 = View(shapes, "iso_" + iso, 1, 0, 0)
    wm, hm = (v1.bb[1] - v1.bb[0]), (v1.bb[3] - v1.bb[2])
    k_ = next((kk for kk in NICE_K if wm / kk <= (xr_ - xl) / mm and hm / kk <= (yt - yb) / mm), NICE_K[-1])
    v = View(shapes, "iso_" + iso, k_, (xl + xr_) / 2, (yb + yt) / 2, data=v1.d)
    frame(title, number, scale=f"{sc(k_)} (isometric)", notes=notes, proj_sym=False)
    v.draw(lw=0.4)
    label((xl + xr_) / 2, yb - 8 * mm, f"EXPLODED ISOMETRIC VIEW   SCALE {sc(k_)}", 8, bold=True, anchor="c")
    # balloons
    anchors = []
    for i, (lab, pn, desc, keys) in enumerate(entries):
        cm = cq.Shape.centerOfMass(items[keys[0]]) if hasattr(items[keys[0]], "wrapped") else items[keys[0]].Center()
        ax, ay = v.P((cm.x, cm.y, cm.z))
        anchors.append((i, ax, ay))
    # balloons on a rectangle around the drawing, ordered by angle from its centre (short, non-crossing leaders)
    ex0, ex1, ey0, ey1 = v.extent()
    mg = 11 * mm
    rx0, rx1 = max(ex0 - mg, DRAW_X0 + 8 * mm), min(ex1 + mg, DRAW_X0 + 256 * mm)
    ry0, ry1 = max(ey0 - mg, DRAW_Y0 + 6 * mm), min(ey1 + mg, DRAW_Y1 - 4 * mm)
    ccx, ccy = (ex0 + ex1) / 2, (ey0 + ey1) / 2
    W2, H2 = rx1 - rx0, ry1 - ry0
    per = 2 * (W2 + H2)

    def to_t(x, y):            # ray from the centre through (x, y) -> perimeter parameter t (0..per), from top-left
        dx, dy = x - ccx, y - ccy
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            dy = 1.0
        sx_ = (W2 / 2) / abs(dx) if dx else 1e9
        sy_ = (H2 / 2) / abs(dy) if dy else 1e9
        k2 = min(sx_, sy_)
        px, py = (rx0 + rx1) / 2 + dx * k2, (ry0 + ry1) / 2 + dy * k2
        if sy_ <= sx_:                        # top or bottom edge
            return px - rx0 if dy > 0 else W2 + H2 + (rx1 - px)
        return W2 + (ry1 - py) if dx > 0 else 2 * W2 + H2 + (py - ry0)

    def from_t(t):
        t %= per
        if t < W2:
            return rx0 + t, ry1, "t"
        if t < W2 + H2:
            return rx1, ry1 - (t - W2), "r"
        if t < 2 * W2 + H2:
            return rx1 - (t - W2 - H2), ry0, "b"
        return rx0, ry0 + (t - 2 * W2 - H2), "l"

    ts = sorted(((to_t(ax, ay), i, ax, ay) for i, ax, ay in anchors))
    sp = min(13 * mm, per / max(len(ts), 1))
    tt = [t for t, *_ in ts]
    for _ in range(200):                      # relax: keep neighbours at least sp apart along the perimeter
        moved = False
        for j in range(len(tt)):
            nxt = tt[(j + 1) % len(tt)] + (per if j == len(tt) - 1 else 0)
            gap = nxt - tt[j]
            if len(tt) > 1 and gap < sp:
                d = (sp - gap) / 2
                tt[j] -= d
                tt[(j + 1) % len(tt)] += d
                moved = True
        if not moved:
            break
    for (t0, i, ax, ay), t in zip(ts, tt):
        bx, by, edge = from_t(t)
        balloon(bx, by, entries[i][0], ax, ay)
        pn = entries[i][1]
        if edge == "l":
            label(bx - 4.4 * mm, by - 1.0 * mm, pn, 6.2, bold=True, anchor="r")
        elif edge == "r":
            label(bx + 4.4 * mm, by - 1.0 * mm, pn, 6.2, bold=True, anchor="l")
        elif edge == "t":
            label(bx, by + 4.4 * mm, pn, 6.2, bold=True, anchor="c")
        else:
            label(bx, by - 6.8 * mm, pn, 6.2, bold=True, anchor="c")
    # parts list
    tx = DRAW_X0 + 268 * mm
    heading(tx, DRAW_Y1 - 4 * mm, table_title)
    rows = [["Item", "Part no.", "Description", "Qty"]] + [[e[0], e[1], e[2], str(len(e[3]))] for e in entries]
    y_ = table(rows, tx, DRAW_Y1 - 8 * mm, [9 * mm, 21 * mm, 80 * mm, 10 * mm], style=st_small)
    # shaded exploded render under the table
    rp = render(render_items or list(items.items()), render_name, render_dir, size=(1600, 1200), zoom=1.1)
    hh = y_ - 6 * mm - DRAW_Y0
    if hh > 40 * mm:
        image(rp, tx, DRAW_Y0 + 2 * mm, 120 * mm, hh - 2 * mm)
    c.showPage()


def entries_for(items, leg=None, prefer=None):
    """Group the components of an exploded set by part number -> balloon entries, printed parts first."""
    groups = {}
    for k in items:
        pn = PN.pn_of(k, leg)
        if pn:
            groups.setdefault(pn, []).append(k)
    order = sorted(groups, key=lambda p: (p.startswith("DD-B"), p))
    return [(str(i + 1), pn, PN.describe(pn), groups[pn]) for i, pn in enumerate(order)]


# =========================================================================== SHEET 1: cover
frame("COVER SHEET AND DRAWING INDEX", "DD-000-00", proj_sym=False)
c.setFillColor(ACC)
c.setFont("Helvetica-Bold", 34)
c.drawString(DRAW_X0 + 4 * mm, DRAW_Y1 - 16 * mm, "DRAGONDOG")
c.setFillColor(INK)
c.setFont("Helvetica", 13)
c.drawString(DRAW_X0 + 4 * mm, DRAW_Y1 - 24 * mm,
             f"Quadruped robotic dragon  |  CAD documentation set, revision {REV} (stage 9: MAS MAX lettering, 10 x 4 wire passages, mass budget)")
image(R["hero"], DRAW_X0 + 2 * mm, DRAW_Y0 + 4 * mm, 255 * mm, DRAW_Y1 - DRAW_Y0 - 34 * mm, border=False)
xr = DRAW_X0 + 262 * mm
heading(xr, DRAW_Y1 - 10 * mm, "Robot at a glance")
hm = (HG["HEAD"]["head_L"].Volume() + HG["HEAD"]["head_R"].Volume()) * PLA
facts = [["Item", "Value"],
         ["Main body (given)", f"{P.BODY_LEN:.0f} x {P.BODY_WID:.0f} x {P.STN_H + P.CAP_T:.0f} mm"],
         ["Envelope, HOME, head/tail straight", f"{BBA.xlen:.0f} x {BBA.ylen:.0f} x {BBA.zlen:.0f} mm"],
         ["Legs", "4 x 3-DOF, 12 x MG996R; side shoulders, all knees back"],
         ["Hip axes / leg planes", f"x = +/-{P.X_H:.0f} (inside body) / y = +/-{P.Y_A + P.L1:.0f} mm"],
         ["Link lengths L1 / L2 / L3", f"{P.L1:.1f} / {P.L2:.0f} / {P.L3:.0f} mm"],
         ["Body-to-shoulder bearings", "2 x 608ZZ per abduction joint (16 x 608 total)"],
         ["Head", "2-DOF, yaw +/-45, pitch -30..+25 deg, 2 x SG90"],
         ["Tail", f"{P.TAIL_N}-segment cable continuum, up/down + left/right, 2 servos"],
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
      notes=[f"NOTES: 1. Pose HOME (theta1, theta2, theta3) = {P.HOME} deg on all legs (knees back); head and tail straight.",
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
xj, yj = vf.P(T.J0_BODY)
centre_mark(xj, yj)
leader(xj, yj, xj - 10 * mm, yj + 22 * mm, f"tail joint 0 (z {P.TAIL_Z:.0f})")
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
caps = [("hero", "Head 25 deg left / 10 deg up; tail curled up-left by its cables (75 % travel)"),
        ("rear", "Rear three-quarter, same pose: side shoulder pods, knees back"),
        ("side", "Right side, HOME: hip axes inside the body length, all four knees point backward"),
        ("top", "Plan, same pose as the hero view: rounded barrel body, short housed abduction joints, rump")]
for i, (kk, cap) in enumerate(caps):
    col, row = i % 2, i // 2
    x = DRAW_X0 + col * (gw + 6 * mm)
    y = DRAW_Y1 - (row + 1) * (gh + 7 * mm) + 4 * mm
    image(R[kk], x, y, gw, gh)
    label(x + 2 * mm, y - 4 * mm, cap, 7.5)
c.showPage()

# =========================================================================== exploded: complete robot + body
print("sheet exploded robot ...")
_M = dict(body=BODY, G0=G0, HG=HG, TL=TL, DRIVE=DRIVE)
RX = REL.robot_exploded(_M)
_sub = {"DD-100-00": ("Body / chassis assembly (sheet DD-150-01)",
                      [k for k in RX if not k[:3] in ("FL_", "FR_", "RL_", "RR_") and not k.startswith(("HEAD_", "TAIL_"))]),
        "DD-200-01": ("Leg assembly, front left (sheet DD-250-01)", [k for k in RX if k.startswith("FL_")]),
        "DD-200-02": ("Leg assembly, front right (mirror of DD-200-01)", [k for k in RX if k.startswith("FR_")]),
        "DD-200-03": ("Leg assembly, rear left (pod DD-210-03)", [k for k in RX if k.startswith("RL_")]),
        "DD-200-04": ("Leg assembly, rear right (pod DD-210-04)", [k for k in RX if k.startswith("RR_")]),
        "DD-300-00": ("Head and neck assembly (sheet DD-350-01)", [k for k in RX if k.startswith("HEAD_")]),
        "DD-400-00": ("Tail and tail drive assembly (sheet DD-450-01)", [k for k in RX if k.startswith("TAIL_")])}
RXC = {}
for pn_, (d_, ks) in _sub.items():
    RXC[pn_] = cq.Compound.makeCompound([RX[k] for k in ks])
exploded_sheet("EXPLODED VIEW - COMPLETE ROBOT, SUB-ASSEMBLIES", "DD-100-03", RXC, "fr",
               [(str(i + 1), pn_, d_, [pn_]) for i, (pn_, (d_, ks)) in enumerate(_sub.items())],
               ["NOTES: 1. Sub-assemblies pulled apart from HOME; legs show their joint groups separated. Balloon = assembly number.",
                "2. Part numbers: DD-1xx body, DD-2xx legs, DD-3xx head, DD-4xx tail, DD-Bnn bought. Full list: sheet DD-800-01 and out/BOM.csv.",
                "3. 3D files: out/assembly/DragonDog_EXPLODED.step / .glb (coloured, components named by part number)."],
               "exploded_robot.png", (1.0, -1.1, 0.75), table_title="SUB-ASSEMBLIES", render_items=list(RX.items()))
print("sheet exploded body ...")
BX = EXP.body(BODY)
exploded_sheet("EXPLODED VIEW - BODY / CHASSIS, PART NUMBERS", "DD-150-01", BX, "fr", entries_for(BX),
               ["NOTES: 1. Assembly order: stations (with servos and 608 pairs, see DD-250-01) -> tray (4 x M3) -> PCB + clamps "
                "-> shelf with bucks/HC-05 (4 x M3) -> top cover -> ridge -> caps -> rump.",
                "2. Front and rear stations differ (rear: tail-drive well). Each abduction servo is bolted to 2 ear bars "
                "DD-113-01 (sheet DD-260-01); the caps clamp the bars. All joints: M3 screws into M3 nuts.",
                "3. Files: out/step|stl|3mf/<part no>_<name>.*"],
               "exploded_body.png", (1.0, -1.1, 0.8))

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
         ["7", "M3x16 button head (pivot) + M3 nut in the boss", "1 + 1", "bought"],
         ["8", "M3x10 + M3 nuts (head halves)", "3 + 3", "bought"],
         ["9", "SG90 horns + M2 self-tapping", "2 + 8", "with servos"],
         ["10", "5 mm LEDs (eyes, optional)", "2", "bought"]]
table(plist, DRAW_X0 + 268 * mm, DRAW_Y1 - 4 * mm, [10 * mm, 58 * mm, 12 * mm, 44 * mm])
image(R["head_ex"], DRAW_X0 + 268 * mm, DRAW_Y0 + 2 * mm, 124 * mm, 96 * mm)
label(DRAW_X0 + 330 * mm, DRAW_Y0 - 2 * mm, "Exploded view (not to scale)", 6.5, anchor="c")
c.showPage()

# =========================================================================== exploded: head
print("sheet exploded head ...")
HX = EXP.head(HG)
exploded_sheet("EXPLODED VIEW - HEAD AND NECK, PART NUMBERS", "DD-350-01", HX, "fl", entries_for(HX),
               ["NOTES: 1. Order: yaw SG90 into the neck mount -> horn -> yaw yoke -> pitch SG90 -> head halves "
                "(left on the pitch horn, right on the pivot bush + screw).",
                "2. Neck mount bolts to the front station cap (4 x M3x14)."],
               "exploded_head.png", (1.0, 0.8, 0.6))

# =========================================================================== SHEET 5: tail assembly
print("sheet tail ...")
REAR_END = [BODY["R_station"], BODY["R_cap"], BODY["rump"]]
TSTR = list(tail_pose(0.0, 0.0).values())


def tlim(name):
    v = LIMS.get(name, ("100%", ""))[0]
    return float(v.strip("%")) / 100.0


GH_SIDE = [list(tail_pose(tlim("up"), 0.0).values()), list(tail_pose(tlim("down"), 180.0).values())]
GH_PLAN = [list(tail_pose(tlim("left"), 90.0).values()), list(tail_pose(tlim("right"), 270.0).values())]
ds = [hlr(g, *VIEWS["front"]) for g in GH_SIDE] + [hlr(TSTR + REAR_END, *VIEWS["front"])]
dp = [hlr(g, *VIEWS["top"]) for g in GH_PLAN] + [hlr(TSTR + REAR_END, *VIEWS["top"])]
ubs = [f(bbox2(d["vis"])[i] for d in ds) for i, f in enumerate((min, max, min, max))]
ubp = [f(bbox2(d["vis"])[i] for d in dp) for i, f in enumerate((min, max, min, max))]
avail_w, avail_h = 220.0, (DRAW_Y1 - DRAW_Y0) / mm - 34
k = next(kk for kk in (2, 2.5, 3, 4, 5, 6) if max(ubs[1] - ubs[0], ubp[1] - ubp[0]) / kk < avail_w
         and ((ubs[3] - ubs[2]) + (ubp[3] - ubp[2])) / kk < avail_h)
hs, hp = (ubs[3] - ubs[2]) / k * mm, (ubp[3] - ubp[2]) / k * mm
gapv = ((DRAW_Y1 - DRAW_Y0) - hs - hp) / 3
xc = DRAW_X0 + 118 * mm
ts_ = View(None, "front", k, xc, DRAW_Y0 + gapv + hs / 2, data=ds[-1])
ts_.cx, ts_.cy = (ubs[0] + ubs[1]) / 2, (ubs[2] + ubs[3]) / 2
tp_ = View(None, "top", k, xc, DRAW_Y0 + 2 * gapv + hs + hp / 2, data=dp[-1])
tp_.cx, tp_.cy = (ubp[0] + ubp[1]) / 2, (ubp[2] + ubp[3]) / 2
frame("TAIL ASSEMBLY (2-AXIS CABLE-DRIVEN CONTINUUM)", "DD-400-01", scale=f"1:{k:g}",
      notes=[f"NOTES: 1. {P.TAIL_N} segments scaled by {P.TAIL_Q} each (log-spiral taper); ball joints with conical wedge "
             f"faces: hard stop at {P.TAIL_STOP:.0f} deg in any direction.",
             "2. 4 Dyneema cables (up/left/down/right) from 2 drums in the rear station through PTFE liners (routing: sheet "
             "DD-460-01); tapered TPU core (tip-first curl, restores straight).",
             "3. Ghosts: the curl limits found by the build sweep (out/joint_limits.md); firmware must clamp to them."])
for dd, view_ in ((ds[0], ts_), (ds[1], ts_), (dp[0], tp_), (dp[1], tp_)):
    gv = View(None, view_.view, k, 0, 0, data=dd)
    gv.cx, gv.cy, gv.sx, gv.sy = view_.cx, view_.cy, view_.sx, view_.sy
    gv.draw(lw=0.22, col=colors.Color(0.55, 0.62, 0.70), dash=(2, 1.2))
ts_.draw(lw=0.45)
tp_.draw(lw=0.45)
label(xc, ts_.pt(0, ubs[2])[1] - 7 * mm, f"SIDE ELEVATION (right): straight; ghosts up {tlim('up'):.0%} / down "
      f"{tlim('down'):.0%} of full cable travel", 8, bold=True, anchor="c")
label(xc, tp_.pt(0, ubp[2])[1] - 7 * mm, f"PLAN: straight; ghosts left {tlim('left'):.0%} / right {tlim('right'):.0%}",
      8, bold=True, anchor="c")
J = [np.array(T.tail_to_body(cq.Vertex.makeVertex(T.s_joint(i), 0, 0)).Center().toTuple()) for i in range(P.TAIL_N + 1)]
for j in J[:-1]:
    centre_mark(*ts_.P(j), 1.8 * mm)
    centre_mark(*tp_.P(j), 1.8 * mm)
dimv(ts_, (-P.BODY_LEN / 2, 0, P.TAIL_Z), J[0], 8 * mm, axis="h", text=f"{P.TAIL_BASE_L:.0f}")
dimv(ts_, J[0], J[-1], 8 * mm, axis="h", text=f"{T.s_joint(P.TAIL_N):.1f} joint 0 - joint {P.TAIL_N}")
dimv(ts_, (J[0][0], 0, 0), (J[0][0], 0, P.TAIL_Z), -8 * mm, axis="v", text=f"{P.TAIL_Z:.0f}")
tdata = [["Seg", "L (mm)", "D prox. (mm)", "knob r", "cable r", "g (solid)"]]
tdata.append(["mount", f"{P.TAIL_BASE_L:.0f}", f"{T.d_joint(0):.1f}", "socket", f"{T.r_cable(0):.2f}",
              f"{TL['mount'].Volume() * PLA:.1f}"])
for j in range(1, P.TAIL_N + 1):
    tdata.append([str(j) + (" spade" if j == P.TAIL_N else ""), f"{T.seg_len(j):.1f}", f"{T.d_joint(j - 1):.1f}",
                  f"{T.r_knob(j - 1):.2f}", f"{T.r_cable(j - 1):.2f}", f"{TL[f'seg{j}'].Volume() * PLA:.1f}"])
y = table(tdata, DRAW_X0 + 246 * mm, DRAW_Y1 - 4 * mm, [20 * mm, 18 * mm, 24 * mm, 18 * mm, 18 * mm, 18 * mm])
drv = [["Drive", "Value"],
       ["Servos", "2 x SG90-size (MG90S recommended) in the rear well"],
       ["Drum radius", f"{P.TAIL_DRUM_R:.0f} mm, 2 grooves (antagonistic pair)"],
       ["Full curl", f"{FULL:.1f} mm cable = {math.degrees(FULL / P.TAIL_DRUM_R):.0f} deg servo"],
       ["Model", "w_k = q^(-3k) to the stops (tail_joint_angles)"]]
y = table(drv, DRAW_X0 + 246 * mm, y - 4 * mm, [26 * mm, 90 * mm])
image(R["tail"], DRAW_X0 + 246 * mm, DRAW_Y0 + 2 * mm, 144 * mm, y - DRAW_Y0 - 8 * mm)
c.showPage()

# =========================================================================== exploded: tail
print("sheet exploded tail ...")
TX = EXP.tail(TL, DRIVE)
exploded_sheet("EXPLODED VIEW - TAIL AND TAIL DRIVE, PART NUMBERS", "DD-450-01", TX, "rl", entries_for(TX),
               ["NOTES: 1. Segments DD-420-01..10 thread onto the tapered TPU core (DD-B21); 4 cables (DD-B19) run from "
                "the drums through PTFE liners (DD-B20) to knots in segment 10 (sheet DD-460-01).",
                "2. Drive cassette sits in the rear-station well: MG90S servos, horns, 12 mm drums (one per axis)."],
               "exploded_tail.png", (-1.0, 1.0, 0.8))


# =========================================================================== stage 6: tail cable routing
print("sheet tail cables ...")
frame("TAIL CABLE ROUTING AND DRUM WINDING", "DD-460-01", scale="1.5:1 (drive)",
      notes=["NOTES: 1. Body coordinates (mm), tail straight, both drums at their zero (servo centre) position. Cable 1.5 mm "
             "cord (DD-B19), PTFE liners 3 x 2 (DD-B20).",
             "2. Drum A (up/down) is the high drum next to the body centre, drum B (left/right) the low drum next to the end wall; "
             "the up/down cables pass over drum B.",
             "3. Cable routes, clearances and cable travel are checked by build.py at the curl limit in 8 directions (validation sheet)."])
RT = T.cable_routes()
CC = {"up": colors.Color(0.10, 0.35, 0.90), "down": colors.Color(0.05, 0.60, 0.25),
      "left": colors.Color(0.85, 0.15, 0.10), "right": colors.Color(0.65, 0.10, 0.75)}
k3 = 1 / 1.5
S3 = mm / k3
X_REF = -140.0
pox, poy = DRAW_X0 + 18 * mm, DRAW_Y1 - 62 * mm       # plan: body (x, y) -> sheet
sox, soy = pox, DRAW_Y1 - 168 * mm                     # side elevation: body (x, z) -> sheet


def PL(x, y):
    return pox + (x - X_REF) * S3, poy + y * S3


def SE(x, z):
    return sox + (x - X_REF) * S3, soy + (z - 30.0) * S3


def poly_(pts, col, w=1.0, dash=None):
    c.setStrokeColor(col)
    c.setLineWidth(w)
    c.setDash(*(dash or ()))
    pth = c.beginPath()
    pth.moveTo(*pts[0])
    for p_ in pts[1:]:
        pth.lineTo(*p_)
    c.drawPath(pth, stroke=1, fill=0)
    c.setDash()


x0w, x1w, hww = T.WELL
GREY = colors.Color(0.55, 0.58, 0.62)
# plan: end wall, recess, well, drums, eyelet, liners
poly_([PL(-140, -22), PL(-140, 22)], INK, 0.8)
poly_([PL(-135, -22), PL(-135, -14), PL(x0w, -14), PL(x0w, -hww), PL(x1w, -hww)], INK, 0.6)
poly_([PL(-135, 22), PL(-135, 14), PL(x0w, 14), PL(x0w, hww), PL(x1w, hww)], INK, 0.6)
label(*PL(-139.5, 23), "end wall", 6.2)
for dn, (xs_, zb_), flip in (("A", T.SERVO_A, False), ("B", T.SERVO_B, True)):
    cy_ = -T.SPL_Y if flip else T.SPL_Y
    xc_, yc_ = PL(xs_, cy_)
    c.setStrokeColor(INK)
    c.setLineWidth(0.6)
    c.circle(xc_, yc_, P.TAIL_DRUM_R * S3)
    c.setDash(1.5, 1.2)
    c.circle(xc_, yc_, (P.TAIL_DRUM_R - 0.8) * S3)
    c.setDash()
    centre_mark(xc_, yc_, 6 * mm)
    label(xc_ + 2 * mm, yc_ - 6 * mm, f"drum {dn} ({'UD' if dn == 'A' else 'LR'})", 6.5, bold=True)
ex0, ey0, ez0 = T.EYELET
c.setFillColor(colors.Color(0.9, 0.9, 0.9))
c.rect(*PL(ex0 - T.EYE_L, ey0 - 1.25), T.EYE_L * S3, 2.5 * S3, stroke=1, fill=1)
leader(*PL(ex0 - T.EYE_L / 2, ey0 + 1.3), PL(ex0, 24)[0], PL(ex0, 24)[1], "PTFE eyelet (down cable)")
for kname, r_ in RT.items():
    hy, hz = r_["hole"]
    c.setFillColor(colors.Color(0.95, 0.95, 0.95))
    c.rect(*PL(T.LINER_X[0], hy - 1.25), (T.LINER_X[1] - T.LINER_X[0]) * S3, 2.5 * S3, stroke=1, fill=1)
for kname, r_ in RT.items():
    col = CC[kname]
    (cx_, cy_), side = r_["centre"], r_["side"]
    a0, a1 = r_["anchor_deg"], r_["tangent_deg"]
    n_ = 40
    arc = [PL(cx_ + T.R_CAB * math.cos(math.radians(a0 + (a1 - a0) * i / n_)),
              cy_ + T.R_CAB * math.sin(math.radians(a0 + (a1 - a0) * i / n_))) for i in range(n_ + 1)]
    poly_(arc, col, 1.4)
    am = a0 + (a1 - a0) * 0.55
    ax0, ay0 = PL(cx_ + T.R_CAB * math.cos(math.radians(am)), cy_ + T.R_CAB * math.sin(math.radians(am)))
    tang = math.degrees(math.atan2(math.cos(math.radians(am)), -math.sin(math.radians(am)))) + (0 if side > 0 else 180)
    ang_, sz_ = math.radians(tang), 2.6 * mm
    c.setFillColor(col)
    p_a = c.beginPath()
    p_a.moveTo(ax0, ay0)
    p_a.lineTo(ax0 - sz_ * math.cos(ang_ - 0.35), ay0 - sz_ * math.sin(ang_ - 0.35))
    p_a.lineTo(ax0 - sz_ * math.cos(ang_ + 0.35), ay0 - sz_ * math.sin(ang_ + 0.35))
    p_a.close()
    c.drawPath(p_a, stroke=0, fill=1)
    pa_ = PL(cx_ + T.ANCHOR_R * math.cos(math.radians(a0)), cy_ + T.ANCHOR_R * math.sin(math.radians(a0)))
    poly_([pa_, arc[0]], col, 1.0)
    c.setFillColor(col)
    c.circle(*pa_, 1.1 * mm, stroke=0, fill=1)
    run = [PL(p_[0], p_[1]) for p_ in r_["pts"]] + [PL(T.LINER_X[1], r_["hole"][0])]
    poly_(run, col, 1.1)
    if kname != "down":
        label(run[-1][0] - 1 * mm, run[-1][1] + 1.2 * mm, "up / down" if kname == "up" else kname, 6.6, col=col,
              bold=True, anchor="r")
label(pox, poy + 46 * mm, "PLAN OF THE TAIL DRIVE (1.5:1), cap and rump removed; tail to the left", 9, bold=True)
label(pox, poy + 41.5 * mm, "dot = anchor (knot on the drum top), arrow = wrap sense from the anchor to the tangent point", 6.6)
# side elevation (x, z)
poly_([SE(-140, 30), SE(-140, 64)], INK, 0.8)
poly_([SE(-140, 61), SE(x1w, 61)], GREY, 0.5, dash=(2, 1.5))
label(*SE(-134, 61.8), "cap underside z 61", 6.2, col=GREY)
for dn, (xs_, zb_) in (("A", T.SERVO_A), ("B", T.SERVO_B)):
    z0d = zb_ + P.SG_H_SPL + P.SG_HORN_T
    x_a, z_a = SE(xs_ - P.TAIL_DRUM_R, z0d)
    c.setStrokeColor(INK)
    c.setLineWidth(0.6)
    c.setFillColor(colors.Color(0.98, 0.88, 0.75))
    c.rect(x_a, z_a, 2 * P.TAIL_DRUM_R * S3, T.DRUM_T * S3, stroke=1, fill=1)
    for gz in T.GROOVE_DZ:
        poly_([SE(xs_ - P.TAIL_DRUM_R, z0d + gz), SE(xs_ + P.TAIL_DRUM_R, z0d + gz)], GREY, 0.4, dash=(1.2, 1))
    c.setFillColor(colors.Color(0.85, 0.85, 0.88))
    xsv, zsv = SE(xs_ - P.SG_W / 2, max(zb_, 30.0))
    c.rect(xsv, zsv, P.SG_W * S3, (z0d - P.SG_HORN_T - (P.SG_H_SPL - P.SG_H) - max(zb_, 30.0)) * S3, stroke=1, fill=1)
    label(x_a + 1 * mm, z_a + T.DRUM_T * S3 + 1.5 * mm, f"drum {dn} z {z0d:.1f}-{z0d + T.DRUM_T:.1f}", 6.3)
for kname, r_ in RT.items():
    col = CC[kname]
    run = [SE(p_[0], p_[2]) for p_ in r_["pts"]] + [SE(T.LINER_X[1], r_["hole"][1])]
    poly_(run, col, 1.1)
    if kname != "right":
        label(run[-1][0] - 1 * mm, run[-1][1] + 1.2 * mm,
              (f"left / right z {r_['hole'][1]:.1f}" if kname == "left" else f"{kname} z {r_['hole'][1]:.1f}"),
              6.4, col=col, bold=True, anchor="r")
label(sox, soy - 12 * mm, "SIDE ELEVATION OF THE CABLE RUNS (1.5:1, from the left); servos below z 30 not drawn", 9, bold=True)
# right column: renders, table, winding steps
xr0 = DRAW_X0 + 158 * mm
wR = DRAW_X1 - xr0
image(R["cab_iso"], xr0, DRAW_Y1 - 74 * mm, wR * 0.5 - 2 * mm, 70 * mm)
image(R["cab_curl"], xr0 + wR * 0.5 + 2 * mm, DRAW_Y1 - 74 * mm, wR * 0.5 - 2 * mm, 70 * mm)
label(xr0, DRAW_Y1 - 78 * mm, "Drive with the station shown transparent: cables blue, liners/eyelet white", 6.6)
label(xr0 + wR * 0.5 + 2 * mm, DRAW_Y1 - 78 * mm, "Full up-curl: cables run through all 10 segments to the knots", 6.6)
ct = [["Cable", "Drum / groove", "Wrap (seen from above)", "Anchor", "Path", "Hole r in tail"]]
for kname, r_ in RT.items():
    path_ = ("tangent -> PTFE eyelet -> " if kname == "down" else "tangent -> ") + \
        f"liner at end wall (y {r_['hole'][0]:.1f}, z {r_['hole'][1]:.1f}) -> mount -> seg 1..10 -> knot"
    ct.append([kname, f"{'A (UD)' if r_['drum'] == 'UD' else 'B (LR)'} / {'upper' if r_['groove'] else 'lower'}",
               f"{'CCW' if r_['side'] > 0 else 'CW'} {T.WRAP:.0f} deg", f"{r_['anchor_deg'] % 360:.0f} deg",
               path_, f"{T.r_cable(0):.2f} -> {T.r_cable(P.TAIL_N):.2f}"])
y_ = table(ct, xr0, DRAW_Y1 - 84 * mm, [14 * mm, 24 * mm, 30 * mm, 14 * mm, 120 * mm, 24 * mm])
steps = [
    "<b>Winding (per drum, tail straight, servo at its centre position, horn and drum fitted):</b>",
    "1. Cut 2 cables of 500 mm. Tie a figure-8 stopper knot in one end, thread it from the drum top down the anchor hole "
    "and out of the radial hole into its groove; pull the knot into the seat on the drum top.",
    f"2. Lay the cable {T.WRAP:.0f} deg round the groove in the sense of the table (CCW = anticlockwise seen from above) "
    "up to the tangent point, then lead it straight towards the end wall (the down cable first through the PTFE eyelet).",
    "3. Push it into the PTFE liner in the end-wall hole at the same clock position as the tail hole (up = top, left = "
    "robot left), through the tail mount and the holes of segments 1 to 10 in turn.",
    "4. Pull it out of the knot exit of segment 10 with the tail held straight, tension it lightly (~2 N), tie a figure-8, "
    "add a drop of CA glue and pull the knot into its seat. Trim.",
    "5. Do the antagonist (other groove) the same way. Turning drum A anticlockwise (from above) takes in UP and pays out "
    "DOWN: tail curls up; turning drum B anticlockwise takes in RIGHT and pays out LEFT: tail curls right. Check the "
    "sense on the bench and set the servo signs in the firmware (kinematics.tail_servo_to_cable).",
    f"6. Zero-pose wrap {T.WRAP:.0f} deg: at full curl (about {math.degrees(FULL / T.R_CAB):.0f} deg of drum) at least "
    f"{T.WRAP - math.degrees(FULL / T.R_CAB):.0f} deg stays on the drum and no cable winds more than "
    f"{T.WRAP + math.degrees(FULL / T.R_CAB):.0f} deg, so the 2.2 mm groove never overlaps itself."]
yy = y_ - 4 * mm
for st_ in steps:
    yy = para(st_, xr0, yy, wR) - 1.2 * mm
if yy - DRAW_Y0 > 40 * mm:
    image(R["cab_top"], xr0, DRAW_Y0 + 2 * mm, wR, yy - DRAW_Y0 - 8 * mm)
    label(xr0, DRAW_Y0 - 2 * mm, "Plan: whole straight tail transparent; the 4 cables run through every segment", 6.6)
c.showPage()

# =========================================================================== SHEET 6: leg assembly
print("sheet leg ...")
zero = legs.pose_leg(G0[1], 0, 0, 0)
lsh = [v for d in zero.values() for v in d.values()]
k = 1.5
lf_ = View(lsh, "front", k, DRAW_X0 + 70 * mm, DRAW_Y0 + 105 * mm, label="FL LEG, SIDE ELEVATION, zero pose")
le_ = View(lsh, "end", k, DRAW_X0 + 175 * mm, DRAW_Y0 + 105 * mm, label="FL LEG, FRONT VIEW, zero pose")
frame("LEG ASSEMBLY, FRONT LEFT (3-DOF, KNEE BACK)", "DD-200-01", scale="1:1.5",
      notes=["NOTES: 1. Zero pose: theta1 = theta2 = theta3 = 0. RL = FL shifted (same chain, rear pod); FR/RR mirror images (L/R parts).",
             "2. Hip servo lies flat in the side pod, case forward; knee by 1:1 parallelogram (crank R16, beta 175 deg), knee bends back.",
             "3. Stage-4 design: docs/dragondog/04_STAGE4_SIDE_SHOULDERS_TAIL.md; leg internals: 02_3DOF_LEG_DESIGN.md."])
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
def lim_s(n_):
    a_, b_ = LIMS.get(n_, ("?", "?"))
    return f"{a_} .. {b_}"


lim = [["Joint", "Axis", "Servo", "Bearing", "Limits (deg)"],
       ["theta1 abduction", f"X through (y {P.Y_A:.0f}, z {P.Z_A:.0f})", "MG996R in station", "2 x 608 in station end wall",
        lim_s("theta1")],
       ["theta2 hip pitch (+ back)", f"Y through x {P.X_H:.0f}", "MG996R flat in side pod", "608 outer cheek",
        lim_s("theta2")],
       ["theta3 knee (- = flexed)", "Y through knee", "MG996R on thigh, parallelogram", "608 in shank", lim_s("theta3")]]
y = table(lim, DRAW_X0 + 236 * mm, DRAW_Y1 - 4 * mm, [30 * mm, 34 * mm, 38 * mm, 28 * mm, 24 * mm])
image(R["leg"], DRAW_X0 + 236 * mm, DRAW_Y0 + 2 * mm, 154 * mm, y - DRAW_Y0 - 10 * mm)
c.showPage()

# =========================================================================== exploded: leg
print("sheet exploded leg ...")
LX = EXP.leg(G0[1])
exploded_sheet("EXPLODED VIEW - LEG (FRONT LEFT), PART NUMBERS", "DD-250-01", LX, "fl", entries_for(LX, "FL"),
               ["NOTES: 1. Zero pose, leg frame. Right legs use the -02 mirror parts; rear legs pod DD-210-03/04,",
                "    all other parts identical. The 608 pair (abduction) presses into station DD-110-01/02.",
                "2. Order: abduction servo on its 2 ear bars (4 x M3x8) + coupler + 608s -> hub/pod (M6x30) -> hip servo into",
                "    the pod (4 x M3x12) -> thigh on the hip horn -> hip cheek (2 x M3x14) -> knee servo (4 x M3x12), crank, link, shank.",
                "3. M6 nut into coupler DD-211-01 and M6x25 head into the thigh hip hub from the HORN face, before the horn is",
                "    screwed on (hex pockets open to the horn face; bolt tension pulls them onto the pocket floor)."],
               "exploded_leg.png", (1.0, 1.0, 0.6))


# =========================================================================== stage 6: MG996R mounting + nut traps
print("sheet MG996R mounting ...")
frame("MG996R 4-HOLE MOUNTS, M3 NUT TRAPS", "DD-260-01", scale="2:1 (servo)",
      notes=["NOTES: 1. Servo dimensions from the two supplied MG996R drawings (case 40-40.8 x 20, ears 52.8-53.4, holes 47.8-48.2 x "
             "9.9-10.2, d4.4, ear 2.5 thick, ear underside 26.5-26.7 above the case bottom).",
             "2. All 12 MG996R are now fixed through all 4 ear holes with M3 screws + M3 nuts (stage 5 used 2 inserts / a slot).",
             "   Printed holes d3.4: with the d4.4 ear holes the screws float +/-0.5 mm, enough for the 47.8-48.2 pitch spread.",
             "3. Nut traps: hex pockets AF 5.8 and side slots 5.8 x 2.7 (PROV) - print the coupon DD-900-10 and adjust M3_TRAP_AF / M3_TRAP_T."])
# --- dimensioned servo (2:1), drawn from the parameters
k2 = 0.5
ox, oy = DRAW_X0 + 14 * mm, DRAW_Y1 - 70 * mm          # plan view origin (case bottom-left corner)


def rect_(x, y, w, h, lw=0.6):
    c.setStrokeColor(INK)
    c.setLineWidth(lw)
    c.rect(x, y, w, h)


S2 = mm / k2
ex_ = (P.SV_EAR_LEN - P.SV_L) / 2
WP, HP = P.SV_EAR_LEN * S2, P.SV_W * S2
# plan (looking at the ears): length along x, width along y
px0 = ox + ex_ * S2
rect_(px0, oy, P.SV_L * S2, HP)
rect_(ox, oy, WP, HP, 0.35)
xs_c = px0 + P.SV_L / 2 * S2
for dx in (-P.SV_HOLE_L / 2, P.SV_HOLE_L / 2):
    for dy in (-P.SV_HOLE_W / 2, P.SV_HOLE_W / 2):
        c.setStrokeColor(INK)
        c.setLineWidth(0.5)
        c.circle(xs_c + dx * S2, oy + (P.SV_W / 2 + dy) * S2, P.SV_HOLE_D / 2 * S2)
        centre_mark(xs_c + dx * S2, oy + (P.SV_W / 2 + dy) * S2, 3.2 * mm)
spx = px0 + (P.SV_L - P.SV_SPLINE_OFF) * S2
c.setStrokeColor(INK)
c.circle(spx, oy + HP / 2, 3.0 * S2)
centre_mark(spx, oy + HP / 2, 8 * mm)
dim((ox, oy + HP), (ox + WP, oy + HP), oy + HP + 14 * mm, f"{P.SV_EAR_LEN:.1f} over ears (53.4 / 52.8)")
dim((px0, oy + HP), (px0 + P.SV_L * S2, oy + HP), oy + HP + 7 * mm, f"{P.SV_L:.1f} case (40 / 40.8)")
dim((xs_c - P.SV_HOLE_L / 2 * S2, oy), (xs_c + P.SV_HOLE_L / 2 * S2, oy), oy - 8 * mm,
    f"{P.SV_HOLE_L:.0f} hole pitch (47.8 / 48.2)")
dim((spx, oy), (px0 + P.SV_L * S2, oy), oy - 15 * mm, f"{P.SV_SPLINE_OFF:.0f} spline")
hx = xs_c + P.SV_HOLE_L / 2 * S2
dim((hx, oy + (P.SV_W / 2 - P.SV_HOLE_W / 2) * S2), (hx, oy + (P.SV_W / 2 + P.SV_HOLE_W / 2) * S2), ox + WP + 8 * mm,
    f"{P.SV_HOLE_W:.0f} (9.9/10.2)", horiz=False)
dim((ox + WP, oy), (ox + WP, oy + HP), ox + WP + 17 * mm, f"{P.SV_W:.0f}", horiz=False)
leader(xs_c - P.SV_HOLE_L / 2 * S2, oy + (P.SV_W / 2 + P.SV_HOLE_W / 2) * S2 + P.SV_HOLE_D * mm,
       ox + 6 * mm, oy + HP + 20 * mm, f"4 x d{P.SV_HOLE_D} (M3 screw + nut)")
label(ox, oy + HP + 24 * mm, "MG996R - PLAN ON THE EARS (2:1)", 9, bold=True)
# side elevation under it
HS = P.SV_H_SPLINE * S2
sy0 = oy - 26 * mm - HS
rect_(px0, sy0, P.SV_L * S2, P.SV_H_CASE * S2)
rect_(ox, sy0 + P.SV_EAR_Z * S2, WP, P.SV_EAR_T * S2, 0.5)
c.rect(spx - 3.0 * S2, sy0 + P.SV_H_CASE * S2, 6.0 * S2, (P.SV_H_SPLINE - P.SV_H_CASE) * S2)
ax_ = ox + WP
dim((ax_, sy0), (ax_, sy0 + P.SV_EAR_Z * S2), ax_ + 8 * mm, f"{P.SV_EAR_Z:.1f} (26.5/26.7)", horiz=False)
dim((ax_, sy0), (ax_, sy0 + P.SV_H_CASE * S2), ax_ + 17 * mm, f"{P.SV_H_CASE:.1f} case", horiz=False)
dim((px0, sy0), (px0, sy0 + HS), px0 - 8 * mm, f"{P.SV_H_SPLINE:.1f} to spline top", horiz=False)
dim((ox, sy0 + P.SV_EAR_Z * S2), (ox, sy0 + (P.SV_EAR_Z + P.SV_EAR_T) * S2), ox - 4 * mm, f"{P.SV_EAR_T}",
    horiz=False)
label(ox, sy0 - 8 * mm, "MG996R - SIDE ELEVATION (2:1), 25T spline", 9, bold=True)
label(ox, sy0 - 13 * mm, "Drawing 2: 38.4 case + 3.5 spline = 41.9 to the spline top; the model keeps 42.9 (datasheet,", 6.8)
label(ox, sy0 - 17 * mm, "PROV) - measure your servos and set SV_H_SPLINE / SV_H_CASE in params.py.", 6.8)
# --- the three mounts (renders) + fastener schedule
xr0 = DRAW_X0 + 150 * mm
gw_ = (DRAW_X1 - xr0 - 8 * mm) / 3
for i, (kk, cap1, cap2) in enumerate((
        ("m_abd", "1  Abduction (station, section)", "2 ear bars DD-113-01, 4 x M3x8, nuts in the bars"),
        ("m_hip", "2  Hip pitch (shoulder pod)", "4 x M3x12 from outside, nuts slid in from top/bottom"),
        ("m_knee", "3  Knee (thigh)", "4 x M3x12 from the ear side, nuts slid in from the thigh sides"))):
    x_ = xr0 + i * (gw_ + 4 * mm)
    image(R[kk], x_, DRAW_Y1 - 92 * mm, gw_, 84 * mm)
    label(x_, DRAW_Y1 - 97 * mm, cap1, 8, bold=True)
    label(x_, DRAW_Y1 - 101 * mm, cap2, 6.6)
fs = [["Joint", "Screw (DD-B16)", "Nut (DD-B17) / trap", "Where the nut goes", "Qty / robot"],
      ["Abduction MG996R", "M3x8 socket", "hex pocket in the ear bar (-x face)", "bar on the bench, then servo + bars drop into the station slot; cap clamps", "16 + 16"],
      ["Hip-pitch MG996R", "M3x12 socket", "slot 5.8 x 2.7, 7 mm under the ear seat", "from the pod top (upper holes) / bottom (lower holes)", "16 + 16"],
      ["Knee MG996R", "M3x12 socket", "slot 5.8 x 2.7, 2.5 mm under the outer face", "from the thigh side faces", "16 + 16"],
      ["Hip cheek", "M3x14 socket", "slot in the pod bridge", "from the bridge top / bottom", "8 + 8"],
      ["Station cap", "M3x14 (front, rear inner) / M3x16 (rear outer)", "slots at z 55", "inner pair from the tray-side face, outer pair from the recess", "8 + 8"],
      ["Tray -> station", "M3x8", "hex pocket 3.5 deep", "servo side of the rear wall (before the servo)", "8 + 8"],
      ["PCB clamps / shelf / bucks", "M3x10 / M3x8 / M3x10", "side slots / rail slots / pockets", "pillars, tray rails, under the shelf", "4 + 4 + 8"],
      ["Head halves / pivot", "M3x10 / M3x16 button", "hex pockets", "inner end of the bosses", "3 + 1"],
      ["Tail mount", "M3x10", "slots in the 6 mm flange", "from the flange side edges", "4"],
["Total", "96 M3 screws", "96 M3 nuts", "no heat-set inserts", ""]]
y_ = table(fs, xr0, DRAW_Y1 - 106 * mm, [30 * mm, 30 * mm, 46 * mm, 106 * mm, 20 * mm])
para("<b>Still not M3:</b> M6 at the 12 pivot bolts (abduction, hip, knee: structural, through the 608s); M2 for the "
     "servo-horn screws (the stock MG996R / SG90 horns have M2-size holes) and for the SG90 / MG90S ear screws (their ears "
     "take M2 only). An aluminium 25T horn with M3 holes can replace the stock horn later; the coupler and thigh hub holes "
     "would then grow to d3.4. No heat-set inserts are left in the design.", xr0, y_ - 4 * mm, DRAW_X1 - xr0)
c.showPage()

# =========================================================================== stage 7: wiring
print("sheet wiring ...")
frame("WIRING: SERVO LEADS, BATTERY, CHARGING PORT", "DD-170-01", scale="NTS",
      notes=["NOTES: 1. Leads (yellow) are modelled as 1.8 mm (1 lead) / 2.6 mm (2 leads) rods on their real paths; ribbon 4.0 x 1.4 "
             "(PROV). Service loops are drawn at HOME.",
             "2. MG996R boot (spline end face, low on the case) from the supplied photos: 4.6 high, 6.2 long; WIDTH 7.0 NOT VISIBLE - "
             "measure (MG_BOOT_W). SG90 / MG90S lead end PROV.",
             "3. Every lead crosses a joint only in a service loop between two tie points (2.5 mm ties, DD-B28); "
             "loop = max(1.2 x longest chord, chord + 15).",
             f"4. Charging port: d{P.CHG_HOLE_D:.0f} hole, left flank x {P.CHG_X:.0f} / z {P.CHG_Z:.0f}, DC-022B (DD-B26); "
             "charge with the main switch OFF (8.4 V CC/CV, DD-B27)."])
xA = DRAW_X0
gw = 128 * mm
image(R["w_iso"], xA, DRAW_Y1 - 84 * mm, gw, 80 * mm)
label(xA, DRAW_Y1 - 88 * mm, "A  All leads at HOME (body shells translucent, cover / head / tail hidden)", 7.6, bold=True)
image(R["w_plan"], xA, DRAW_Y1 - 168 * mm, gw, 74 * mm)
label(xA, DRAW_Y1 - 172 * mm, "B  Plan: front well -> tray port; rear legs -> tray side ports; tail + rear abduction "
      "beside tower A", 7.6, bold=True)
xB = xA + gw + 6 * mm
gw2 = 84 * mm
image(R["w_pod"], xB, DRAW_Y1 - 62 * mm, gw2, 58 * mm)
label(xB, DRAW_Y1 - 66 * mm, "C  Pod from below: drop notch, L1 / L2 / L3 tie lugs, knee loop", 7.2, bold=True)
image(R["w_key"], xB, DRAW_Y1 - 126 * mm, gw2, 56 * mm)
label(xB, DRAW_Y1 - 130 * mm, "D  Hip lead key DD-213-01 (pulled out 30 mm)", 7.2, bold=True)
image(R["w_abd"], xB, DRAW_Y1 - 186 * mm, gw2 / 2 - 2 * mm, 50 * mm)
image(R["w_batt"], xB + gw2 / 2, DRAW_Y1 - 186 * mm, gw2 / 2, 50 * mm)
label(xB, DRAW_Y1 - 190 * mm, "E  Abduction boot recess + groove    F  Battery bay, HC-05, DC jack", 7.2, bold=True)
xC = xB + gw2 + 6 * mm
wC = DRAW_X1 - xC
seq = [["Servo", "Boot / lead exit", "So the servo still goes in"],
       ["Abduction MG996R", "boot points DOWN (spline end)", "floor recess under the boot; ribbon in a 5 x 3.4 groove under the "
        "divider to the well"],
       ["Hip MG996R", "boot at the REAR end, low", "boot channel through the pod rear wall, open to the outer face; then "
        "the hip lead key refills it"],
       ["Knee MG996R", "boot at the TOP end", "hangs inboard of the thigh, no conflict; pod corner relieved for the boot "
        "swing theta2 30..130"],
       ["SG90 yaw", "far end, low (PROV)", "lead threaded down the neck-plate slot before the servo is lowered"],
       ["MG90S tail x 2", "far end, low (PROV)", "lead windows 4.4 x 6.6 in BOTH tower end walls; thread, then lower"]]
y_ = table(seq, xC, DRAW_Y1 - 4 * mm, [20 * mm, 28 * mm, wC - 48 * mm])
lb = [["Loop (joint)", "chord", "loop"]]
for k_, b_ in BUDGET.items():
    lb.append([W.LOOP_RANGE[k_][1].split(":")[0] + f" ({b_['joint']} {b_['lo']:.0f}..{b_['hi']:.0f})",
               f"{b_['cmin']:.0f}..{b_['cmax']:.0f}", f"{b_['length']:.0f}"])
y_ = table(lb, xC, y_ - 4 * mm, [wC - 30 * mm, 16 * mm, 14 * mm])
ll = [["Lead", "route", "stock", "ext."]]
for n_, l_, s_, e_ in W.lead_lengths(BUDGET):
    ll.append([n_.replace(" (incl. 70 mm inside yoke / neck, PROV)", "*"), f"{l_:.0f}", f"{s_:.0f}", "150" if e_ else "-"])
y_ = table(ll, xC, y_ - 4 * mm, [wC - 36 * mm, 12 * mm, 12 * mm, 12 * mm])
para("<b>Power:</b> 2S Li-ion 18650 pack with BMS (DD-B25, PROV size, lies across the shelf, strap DD-B30) -> main switch "
     "(DD-B31, recommended) -> PCB power input (PROV, M25). The DC jack feeds the BMS charge input, so the pack is charged "
     "in place without opening the cover. A 2S LiPo instead of Li-ion needs a balance charger: then the jack is not used. "
     "* pitch lead includes about 70 mm inside the yoke / neck (PROV).", xC, y_ - 4 * mm, wC)
c.showPage()

# =========================================================================== SHEETS 7-8: part drawings


def part_sheet(title, number, items, notes, extra_images=()):
    """items: list of (name, shape, scale, region (x0, y0, x1, y1) in mm on the drawing area, dims_fn).
    extra_images: (png, caption) shown in the top-right corner of the drawing area (stage 9)."""
    frame(title, number, scale="as noted", notes=notes, material="PLA, 0.2 mm layers, 4 perimeters")
    ytop = DRAW_Y1 - 2 * mm
    for png, cap_, wi in extra_images:
        if not os.path.exists(png):
            continue
        from PIL import Image as _Im
        iw_, ih_ = _Im.open(png).size
        hi = wi * ih_ / iw_
        xi = DRAW_X1 - wi - 2 * mm
        image(png, xi, ytop - hi, wi, hi)
        ytop = para(cap_, xi, ytop - hi - 1.5 * mm, wi, st_small) - 4 * mm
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


def pod_extra(vf2, vt2, ve2, bb):
    centre_mark(*vf2.P((P.X_H, 0, P.Z_A)), 4 * mm)
    leader(*vf2.P((P.X_H, 0, P.Z_A)), vf2.P((P.X_H, 0, P.Z_A))[0] - 14 * mm, vf2.extent()[3] + 8 * mm,
           f"hip-pitch axis x {P.X_H:.0f}, z {P.Z_A:.0f}")
    dimv(vt2, (legs.PX0, P.YS0, 0), (legs.PX0, legs.PY1, 0), -7 * mm, axis="v",
         text=f"{legs.PY1 - P.YS0:.1f} (y {P.YS0:.0f}..{legs.PY1:.1f})")


def neck_extra(vf2, vt2, ve2, bb):
    (xa, ya), _, (xb, yb), _ = parts.CAP_SCREWS
    dimv(vt2, (xa, -ya, 0), (xb, -ya, 0), -7 * mm,
         axis="h", text=f"{xb - xa:.1f}  (4 x d{P.M3_CLR})")
    dimv(vt2, (xa, -ya, 0), (xa, ya, 0), -7 * mm, axis="v",
         text=f"{2 * ya:.0f}")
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


# stage 8: shoulder joint review sheet (stills of the close-up video + the review checks)
frame("SHOULDER (ABDUCTION) JOINT REVIEW", "DD-215-01", proj_sym=False)
VID = os.path.join(OUT, "video")
shots = [("shoulder_preview_008.0.png", "Transparent station + pod: the stack on one axis"),
         ("shoulder_preview_017.0.png", "Exploded along the abduction axis"),
         ("shoulder_preview_033.0.png", "theta1 sweep (here -26 deg): pod, hub, sleeve, inner races, coupler turn"),
         ("shoulder_preview_050.0.png", "Section at hip height: hub -> sleeve -> 2 x 608 -> station end wall")]
for i, (fn, cap_) in enumerate(shots):
    xi = DRAW_X0 + (i % 2) * 122 * mm
    yi = DRAW_Y1 - 8 * mm - (i // 2 + 1) * 74 * mm
    if os.path.exists(os.path.join(VID, fn)):
        image(os.path.join(VID, fn), xi, yi, 118 * mm, 66.4 * mm)
    label(xi, yi - 3.5 * mm, f"{i + 1}. {cap_}", 6.8)
heading(DRAW_X0 + 248 * mm, DRAW_Y1 - 4 * mm, "Review result (shoulder_review.py)")
rv = os.path.join(OUT, "shoulder_review.md")
rrows = [["Result", "Check"]]
if os.path.exists(rv):
    for ln in open(rv).read().splitlines():
        m_ = re.match(r"- (PASS|\*\*FAIL\*\*): (.*)", ln)
        if m_:
            rrows.append(["PASS" if m_.group(1) == "PASS" else "FAIL", m_.group(2)])
y = table(rrows, DRAW_X0 + 248 * mm, DRAW_Y1 - 8 * mm, [12 * mm, 130 * mm])
para("<b>Stack (from the body outward):</b> MG996R standing in the station (case located by the pocket + ear bars) -> "
     "25T horn -> coupler (4 x M2 into the horn; M6 nut in a hex pocket open to the horn face, fitted first) -> M6 x 30 bolt, head hex-locked in the pod hub -> "
     "8 mm steel sleeve through both 608 inner races, spacer between the inner races -> 608 inner + outer in the "
     "station end wall against a 4 mm shoulder -> hub (0.8 mm gap) -> pod. "
     "<b>Load path:</b> the bolt clamps hub + sleeve + inner races + spacer + coupler into one rotating stack; radial "
     "loads and moments go through the 2 x 608 (11 mm apart) into the end wall; thrust both ways on the shoulder; "
     "the servo spline carries torque only. "
     "<b>Assembly order:</b> servo in loosely -> stack -> tighten the M6 (low torque, PLA spacer) -> then the 4 ear "
     "screws, so the servo centres itself on the bearing axis. "
     "<b>Residual risks:</b> gear backlash of the MG996R stays (never zero); servo loads at the computed robot mass: "
     "sheet DD-900-03 (stand + slow creep walk OK at 6 V in the STAND / LOW-LOAD pose, no trot). Video: out/video/DragonDog_shoulder_joint_closeup.mp4.",
     DRAW_X0 + 248 * mm, y - 4 * mm, 142 * mm, st_small)
c.showPage()

# stage 8: split part sheets
sb_ = parts.split_box
part_sheet("PART DRAWINGS - STATION SPLIT (END PLATE, HALF)", "DD-110-11",
           [("1  DD-110-11  STATION FRONT END PLATE (rear: DD-110-21)", sb_(B["station_F"], x1=legs.XP_ST), 1.25,
             (0, 0, 150, 195), None),
            ("2  DD-110-12  STATION FRONT LEFT HALF (right -13; rear -22 / -23)",
             sb_(B["station_F"], x0=legs.XP_ST, y0=0.0), 1.25, (155, 0, 390, 195), None)],
           [f"NOTES: 1. Split at x = {legs.XP_ST:.0f} (plate | halves) and y = 0. Each half holds its servo pocket, "
            "ear-bar slots and BOTH 608 seats (axis as accurate as one piece).",
            "2. Plate -> half: 3 x M3 x 12 along x, heads in d6.2 counterbores (tray face), nuts in slots into the "
            "servo well / floor: fit nuts before the servo.",
            "3. Half <-> half: 1 x M3 x 10 through the boss on the end-wall inside; the 4 cap screws also tie the halves.",
            "4. Print plate on its tray face (1 h 20), halves bottom down (2 h 46 - 2 h 48, Kobra 3 Max profile).",
            "5. Stage 9: raised lettering on the half flanks, front MAS left / MAX right, rear MAX left / MAS right "
            "(each side reads MAS MAX),",
            f"    one row above the pods, z 50 - 56.5, cap {legs.TXT_CAP} mm, {legs.TXT_RAISE} mm proud (PROV); "
            "lead groove under the divider 10 x 4."],
           extra_images=[(os.path.join(REN, "lettering_left_MAS_MAX.png"), "Stage 9 raised lettering, left side: reads "
                          "MAS MAX (front MAS, rear MAX; the right side also reads MAS MAX). Drawn dark here; printed "
                          "in the station filament.", 112 * mm),
                         (os.path.join(REN, "lettering_rear_MAS_closeup.png"), "Rear station, right flank: MAS "
                          f"(cap {legs.TXT_CAP} mm, {legs.TXT_RAISE} mm relief).", 62 * mm)])
part_sheet("PART DRAWINGS - TRAY PIECE, COVER HALF (SPLIT PARTS)", "DD-120-11",
           [("1  DD-120-12  TRAY MIDDLE PIECE (rear -11, front -13)", sb_(B["tray"], x0=-parts.TRAY_SEAM,
                                                                         x1=parts.TRAY_SEAM), 1.5, (0, 0, 190, 195), None),
            ("2  DD-121-11  TOP COVER REAR HALF (front: -12)", sb_(B["cover"], x1=0.0), 1.5, (195, 0, 390, 195), None)],
           [f"NOTES: 1. Tray cut at x = +/-{parts.TRAY_SEAM:.0f}: 4 x M3 x 12 per seam along x, heads in the middle "
            "piece's bosses (d6.2 x 4 counterbore), nuts in the end pieces.",
            "   Low bosses beside the PCB: nut slot open up. Flank bosses under the shelf rails: nut slot open inward.",
            "2. Cover cut at x = 0: 2 x M3 x 12 through bosses under the dome (nut slot open down); the ridge tab at "
            "x = 0 also bridges the seam. Lip ring now joined to the dome.",
            "3. Print tray pieces bottom down (2 h 22 - 2 h 30); cover halves standing on the seam face, no dome "
            "support (1 h 15 - 1 h 25)."])
part_sheet("PART DRAWINGS - SHOULDER PODS (FRONT / REAR)", "DD-210-01",
           [("1  DD-210-01  SHOULDER POD FL (FR = mirror, DD-210-02)", G0[1]["BRACKET"]["bracket"], 1.5, (0, 0, 190, 195), pod_extra),
            ("2  DD-210-03  SHOULDER POD RL (RR = mirror, DD-210-04), leg frame", G0[-1]["BRACKET"]["bracket"], 1.5, (195, 0, 390, 195),
             pod_extra)],
           ["NOTES: 1. Leg-frame coordinates (rear pod shown shifted by +2 X_H). Hip MG996R lies flat, case forward, ears on "
            "the ear plate: 4 x M3x12 through the 4 ear holes, nuts in slots from the pod top/bottom.",
            "2. Hub plate bolts to the abduction hub (M6 head through the d12.5 access hole). Rear: beam runs inboard of the "
            "knee servo. 3. Print ear plate down; supports in the case window."])
part_sheet("PART DRAWINGS - NECK MOUNT, YAW YOKE", "DD-310-01",
           [("1  DD-310-01  NECK MOUNT", HG["NECK"]["neck_mount"], 1.25, (0, 0, 190, 195), neck_extra),
            ("2  DD-310-02  YAW YOKE", HG["YAW"]["yaw_yoke"], 1, (195, 0, 390, 195), yoke_extra)],
           ["NOTES: 1. Body coordinates (mm). Hidden edges thin dashed. 2. M2 pilot holes d1.6 for SG90 ears (self-tapping).",
            "3. Print plate down. Yoke: supports under the servo window top only.",
            "4. Fits (SG90 pocket +0.3 per side) assume the coupon results; adjust after printing the coupon."])
part_sheet("PART DRAWINGS - HEAD HALVES", "DD-320-01",
           [("1  DD-320-01  HEAD HALF LEFT (horn side)", HG["HEAD"]["head_L"], 1.25, (0, 0, 190, 195), head_extra),
            ("2  DD-320-02  HEAD HALF RIGHT (pivot side)", HG["HEAD"]["head_R"], 1.25, (195, 0, 390, 195), head_extra)],
           ["NOTES: 1. Shell wall 1.8 mm. Split at y = 0; print split face down, supports under horns and jaw.",
            "2. Left half: 3 x M3 nut pockets at the inner end of the d9 split bosses; horn screw pilots d1.5 at +/-7 (PROV).",
            "3. Right half: M3 nut pocket in the pivot boss, 3 x d3.4 clearance + d6.2 counterbores for M3x10."])
part_sheet("PART DRAWINGS - TAIL MOUNT, TAIL SEGMENT (TYPICAL)", "DD-410-01",
           [("1  DD-410-01  TAIL MOUNT (local tail frame, u along the tail)", TL["mount"], 1, (0, 0, 190, 195), None),
            ("2  DD-420-01  TAIL SEGMENT 1 (typical; DD-420-02..10 scale by 0.92^k, -10 carries the spade)", TL["seg1"], 0.5,
             (195, 0, 390, 195), None)],
           ["NOTES: 1. Local tail frame: u along the tail, v up. Knob r = 0.30 D, socket r + 0.25; wedge faces are cones "
            f"with their apex on the joint centre, half-angle {P.TAIL_STOP / 2:.0f} deg.",
            "2. 4 cable holes at r = 0.36 D, slanted to follow the taper: d3.0 in segments 1-6, then d2.6 / 2.3 / 2.2 / 2.2 in 7-10 (skin >= 0.8 mm in 1-8, 0.6-0.7 in 9-10); core bore tapered (TPU core + 0.6). "
            "Mount: 6 mm flange, 4 x M3x10 from the well side into nuts slid in from the flange edges; cable holes d2.2, liner stops d3.2.",
            "3. Print segments knob up with supports under the fin, 3 walls, 50 % infill."])

# =========================================================================== SHEET: BOM
frame("BILL OF MATERIALS - COMPLETE ROBOT (STAGE 9)", "DD-800-01", proj_sym=False)
heading(DRAW_X0, DRAW_Y1 - 4 * mm, "Printed parts (PLA) - files out/step|stl|3mf/<part no>_<name>.*")
rows = [["Part no.", "Name", "Qty", "g each", "Print size (mm)"]]
for n_, q, g, sz in PP:
    rows.append([PN.PRINTED[n_][0], n_.replace("_x2", "").replace("_x4", ""), q, g, sz])
half = (len(rows) + 1) // 2
W_ = [20 * mm, 41 * mm, 8 * mm, 14 * mm, 230 / 2 * mm - 83 * mm]
table(rows[:half], DRAW_X0, DRAW_Y1 - 8 * mm, W_)
table([rows[0]] + rows[half:], DRAW_X0 + 117 * mm, DRAW_Y1 - 8 * mm, W_)
bought = [["Part no.", "Item", "Qty", "Where"]] + [[pn_, d_, str(q_), w_] for pn_, (d_, q_, w_) in PN.BOUGHT.items()]
heading(DRAW_X0 + 236 * mm, DRAW_Y1 - 4 * mm, "Bought / existing parts")
y = table(bought, DRAW_X0 + 236 * mm, DRAW_Y1 - 8 * mm, [14 * mm, 62 * mm, 30 * mm, 48 * mm])
y = para("Existing stock: 8 of the 12 MG996R, main PCB, 2 x XL4015, HC-05, foot caps. Everything else is new. "
         "Assembly numbers: DD-100-00 body, DD-200-01..04 legs FL/FR/RL/RR, DD-300-00 head, DD-400-00 tail (sheet DD-100-03).",
         DRAW_X0 + 236 * mm, y - 4 * mm, 154 * mm)
para(f"Total printed mass about {sum(float(r[2]) * int(r[1]) for r in PP if not r[0].startswith('COUPON')):.0f} g "
     "as solid volume (about 60 % of that at 35 % gyroid infill). Print <b>COUPON_print_first</b> before anything else "
     "and measure the PROV values (sheet DD-900-01) first.", DRAW_X0 + 236 * mm, y - 4 * mm, 154 * mm)
c.showPage()

# =========================================================================== SHEET: kinematics
frame("KINEMATICS, FRAMES AND SERVO MAPPING", "DD-900-02", proj_sym=False)
xL, xR = DRAW_X0, DRAW_X0 + 200 * mm
heading(xL, DRAW_Y1 - 4 * mm, "Leg kinematics (all knees back; rear = front shifted, right = mirrored)")
eq = [
    "Body frame B: origin on centreline at station underside; X fwd, Y left, Z up.",
    f"Hip origins  H_leg = (sx X_H, sy Y_A, Z_A),  X_H = {P.X_H:.1f}, Y_A = {P.Y_A:.1f}, Z_A = {P.Z_A:.1f}",
    f"L1 = {P.L1:.1f} (lateral hip link)   L2 = {P.L2:.0f} (thigh)   L3 = {P.L3:.0f} (shank)",
    "t2 + = thigh swings BACKWARD; t3 < 0 = knee flexed, knee points back",
    "u = L2 sin t2 + L3 sin(t2 + t3)          (backward)",
    "v = L2 cos t2 + L3 cos(t2 + t3)",
    "q = ( u ,  L1 cos t1 + v sin t1 ,  L1 sin t1 - v cos t1 )",
    "p_leg = H_leg + diag(-1, sy, 1) * q,  (sx, sy): FL(+,+) FR(+,-) RL(-,+) RR(-,-)",
    "Inverse: (u, y, z) = (-(px - Hx), sy (py - Hy), pz - Hz), then",
    "  v  = sqrt(y^2 + z^2 - L1^2),   t1 = atan2(z, y) - atan2(-v, L1)",
    "  t3 = -acos((u^2 + v^2 - L2^2 - L3^2) / (2 L2 L3))",
    "  t2 = atan2(u, v) - atan2(L3 sin t3, L2 + L3 cos t3)",
    "Knee parallelogram: psi = t3 + beta, beta = 175 deg; 25 < psi < 155 deg",
    "Servo map: s1 = 90 + t1,  s2 = 90 + (t2 - 40),  s3 = 90 + (psi - 90)",
    "",
    "Tail (continuum, 2 cable pairs on 2 drums, drum r = %.0f mm):" % P.TAIL_DRUM_R,
    "  d_up = R (s_UD - 90) pi/180,  d_left = R (s_LR - 90) pi/180",
    "  d = |(d_up, d_left)|,  psi = atan2(d_left, d_up)  (0 up, 90 left)",
    "  theta_k = min(stop, s q^(-3k)),  sum_k r_k theta_k = d,  r_k = 0.36 D0 q^k",
    "  joints bend in plane psi; tail_fk chains L_k = L0 q^k from joint 0",
]
txt = c.beginText(xL, DRAW_Y1 - 12 * mm)
txt.setFont("Courier", 7.9)
txt.setLeading(10.6)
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
    "      head_fk, head_look_at, head_to_servo, tail_joint_angles,",
    "      tail_fk, tail_servo_to_cable)",
    "MATLAB/Simulink: matlab/dragondog_fk.m, _ik.m, _servo.m,",
    "      _head_fk.m, _tail.m, test_dragondog_kinematics.m",
]
txt = c.beginText(xR, DRAW_Y1 - 12 * mm)
txt.setFont("Courier", 8.6)
txt.setLeading(12)
for ln in eqh:
    txt.textLine(ln)
c.drawText(txt)
lims = [["Joint / tail direction", "Min", "Max", "Set by"]]
for k_, (a_, b_) in LIMS.items():
    if k_.startswith("theta") or k_.startswith("head"):
        lims.append([k_, a_, b_, "CAD sweep (build.py)"])
    elif k_.startswith("each tail"):
        lims.append([k_, a_, b_, "wedge faces close"])
    else:
        lims.append([f"tail curl {k_}", "0", a_, "fraction of full cable travel"])
heading(xL, DRAW_Y0 + 104 * mm, "Joint limits (out/joint_limits.md)")
table(lims, xL, DRAW_Y0 + 100 * mm, [56 * mm, 18 * mm, 18 * mm, 62 * mm])
poses = [["Pose", "theta (deg)", "FL foot in body frame (mm)"],
         ["HOME (CAD reference)", str(P.HOME), str(tuple(round(v, 1) for v in K.fk("FL", *P.HOME)))],
         ["STAND (recommended: foot under the abduction side)", "(-15, 40, -80)",
          str(tuple(round(v, 1) for v in K.fk("FL", -15, 40, -80)))]]
_lo = re.search(r"theta = \((-?[0-9.]+), (-?[0-9.]+), (-?[0-9.]+)\)", open(os.path.join(OUT, "mass_budget.md")).read()) \
    if os.path.exists(os.path.join(OUT, "mass_budget.md")) else None
if _lo:
    _t = tuple(float(g_) for g_ in _lo.groups())
    poses.append(["LOW-LOAD (stage 9, mass_budget.py: least servo load)", str(_t),
                  str(tuple(round(v, 1) for v in K.fk("FL", *_t)))])
heading(xR, DRAW_Y0 + 92 * mm, "Reference poses")
table(poses, xR, DRAW_Y0 + 88 * mm, [50 * mm, 40 * mm, 70 * mm])
c.showPage()

# =========================================================================== SHEET: mass budget (stage 9)
def md_tables(path):
    """Markdown tables of a report: list of (heading, rows)."""
    out_, head_, cur = [], "", None
    for ln in open(path).read().splitlines():
        if ln.startswith("#"):
            head_ = ln.lstrip("# ").strip()
        if ln.startswith("|"):
            cells = [c_.strip().replace("**", "") for c_ in ln.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            if cur is None:
                cur = (head_, [])
                out_.append(cur)
            cur[1].append(cells)
        else:
            cur = None
    return out_


frame("MASS BUDGET AND SERVO LOAD CHECK", "DD-900-03", proj_sym=False)
MB = os.path.join(OUT, "mass_budget.md")
if os.path.exists(MB):
    tabs = md_tables(MB)
    txt_ = open(MB).read()
    mass_rows = tabs[0][1]
    heading(DRAW_X0, DRAW_Y1 - 4 * mm, "1. Robot mass (mass_budget.py: slicer weights + catalogue masses, PROV)")
    yl_ = table(mass_rows, DRAW_X0, DRAW_Y1 - 8 * mm, [118 * mm, 22 * mm])
    if len(tabs) > 3:                     # stage 9 gait study: creep with the real support-load share (gait.py)
        heading(DRAW_X0, yl_ - 5 * mm, "3b. Creep gait, real load share (gait.py): WALK vs STAND stance")
        r3 = [[c_.replace("WALK: ", "W ").replace("STAND: ", "S ").replace("peak torque, % stall 6 V", "% stall 6V")
               .replace("peak joint speed deg/s", "deg/s").replace("margin mm", "margin") for c_ in r_]
              for r_ in tabs[3][1]]
        yl_ = table(r3, DRAW_X0, yl_ - 9 * mm, [44 * mm, 15 * mm, 19 * mm, 15 * mm, 15 * mm, 19 * mm])
    xR_ = DRAW_X0 + 150 * mm
    heading(xR_, DRAW_Y1 - 4 * mm, "2. Leg servo torque per joint (MG996R stall 0.94 N m at 4.8 V, 1.08 at 6 V)")
    y_ = table(tabs[1][1], xR_, DRAW_Y1 - 8 * mm, [34 * mm, 58 * mm, 48 * mm, 30 * mm, 30 * mm])
    heading(xR_, y_ - 5 * mm, "Walking box of build.py, worst joint torque")
    y_ = table(tabs[2][1], xR_, y_ - 9 * mm, [34 * mm, 58 * mm, 48 * mm, 60 * mm])
    for key_ in ("Low-load stance", "**Verdict.**", "**Creep load share.**"):
        i_ = txt_.find(key_)
        if i_ >= 0:
            t_ = txt_[i_:txt_.find("\n", i_)]
            t_ = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t_)
            y_ = para(t_, xR_, y_ - 4 * mm, 238 * mm, st_small)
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
