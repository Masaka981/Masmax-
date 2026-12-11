"""
Top-level parametric assembly.  Every part is placed from datums in params.py; the axis
positions (tool tip X, Y, Z) drive the moving groups, so the same code poses the machine
anywhere in its travel.  Mates are expressed as explicit placements:
  - each placement is a proper rotation (det = +1, checked) plus a translation
  - interface datums (rail base, block top, carriage faces, screw axes) are shared names in params.py

Run:  python3 assembly.py            -> STEP of the full assembly and of each sub-assembly in cad/step/
      python3 assembly.py --check    -> interference check at the four travel corners and both Z limits
"""
import math, os, sys
import numpy as np
import cadquery as cq
import params as P
import registry as REG
HERE = os.path.dirname(os.path.abspath(__file__))

SA_FRAME, SA_GANTRY, SA_XCAR, SA_Z, SA_BED = "SA-1 Frame", "SA-2 Y gantry", "SA-3 X carriage", "SA-4 Z assembly", "SA-5 Spoilboard & vacuum table"
COLORS = {"FR": (0.35, 0.38, 0.42), "FB": (0.55, 0.55, 0.58), "SM": (0.15, 0.35, 0.65), "AL": (0.78, 0.80, 0.83),
          "BP": (0.20, 0.20, 0.22), "PP": (0.95, 0.55, 0.10), "MD": (0.76, 0.62, 0.42), "MC": (0.6, 0.6, 0.6), "HW": (0.7, 0.7, 0.7),
          "AN": (0.45, 0.47, 0.50)}
ACP_PARTS = {"SM-01", "SM-04", "SM-05", "SM-09", "SM-12", "SM-14", "SM-19", "SM-20", "SM-21", "SM-24"}
ACP_COLOR = (0.82, 0.84, 0.86)     # Rev C: Alucobond silver-grey panels

I3 = np.eye(3)
def Rz(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def Rx(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
TO_Y = Rz(90)          # member built along +X -> along +Y
TO_Z = Ry(-90)         # member built along +X -> along +Z
def M(rows): return np.array(rows, float)

class Inst:
    def __init__(self, pn, R, t, sa, explode=(0, 0, 0), tag=""):
        R = np.asarray(R, float)
        R = np.where(np.abs(R) < 1e-12, 0.0, R)
        U, _, Vt = np.linalg.svd(R); R = U @ Vt          # exact orthonormal
        R = np.where(np.abs(R) < 1e-14, 0.0, R)
        assert abs(np.linalg.det(R) - 1) < 1e-9, f"{pn}: placement is not a proper rotation"
        self.pn, self.R, self.t, self.sa, self.ex, self.tag = pn, R, np.asarray(t, float), sa, np.asarray(explode, float), tag
    def matrix(self, offset=(0, 0, 0)):
        t = self.t + np.asarray(offset, float)
        return cq.Matrix([[*self.R[0], t[0]], [*self.R[1], t[1]], [*self.R[2], t[2]]])
    def trsf(self, offset=(0, 0, 0)):
        from OCP.gp import gp_Trsf
        t = self.t + np.asarray(offset, float); R = self.R
        tr = gp_Trsf()
        tr.SetValues(R[0, 0], R[0, 1], R[0, 2], t[0], R[1, 0], R[1, 1], R[1, 2], t[1], R[2, 0], R[2, 1], R[2, 2], t[2])
        return tr
    def location(self, offset=(0, 0, 0)):
        from OCP.TopLoc import TopLoc_Location
        return cq.Location(TopLoc_Location(self.trsf(offset)))
    def shape(self, offset=(0, 0, 0)):
        return REG.shape(self.pn).moved(self.location(offset))
    @property
    def color(self): return ACP_COLOR if self.pn in ACP_PARTS else COLORS.get(self.pn[:2], (0.5, 0.5, 0.5))

def along(p0, p1, length, up=(0, 0, 1)):
    """Rotation + start point that put a member built along +X (centred on its axis) between p0 and p1, centred."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    up = np.asarray(up, float)
    if abs(np.dot(up, d)) > 0.95: up = np.array([1.0, 0, 0])
    ey = np.cross(up, d); ey /= np.linalg.norm(ey); ez = np.cross(d, ey)
    R = np.column_stack([d, ey, ez])
    mid = (p0 + p1) / 2
    return R, mid - d * length / 2

def cols(a, b, c):
    """Rotation whose columns are the world images of local x, y, z."""
    return np.column_stack([np.asarray(a, float), np.asarray(b, float), np.asarray(c, float)])
R_YZ = cols((0, 1, 0), (0, 0, 1), (1, 0, 0))        # plate in the YZ plane, thickness +X
R_XZ = cols((1, 0, 0), (0, 0, 1), (0, -1, 0))       # plate in the XZ plane, thickness -Y
R_VERT = cols((0, 0, 1), (1, 0, 0), (0, 1, 0))      # bar/tube along +Z, width along X, thickness/height along +Y

def roller(p, normal, travel, sa, ex=(0, 0, 0), tag="RU", head=None, pad=False):
    """One roller unit (SM-18 clevis + 2x BP-24 6200-2RS + HW-12 axle). p = contact point on the running face,
    normal = from the face toward the unit, travel = direction of motion, head = world direction the (low) axle head
    should face (toward the nearest obstruction). pad = Rev C: the unit sits on a doubled-ACP wall (ACP2_T) and gets a steel
    backing pad FB-07 on the far face of that wall."""
    n = np.asarray(normal, float); t = np.asarray(travel, float); ax = np.cross(t, n)
    if head is not None and np.dot(ax, head) > 0: t = -t; ax = -ax
    R = cols(ax, t, n); p = np.asarray(p, float)
    e = np.asarray(ex, float) + 70 * n
    out = [Inst("SM-18", R, p, sa, e, tag)]
    for dx in (-P.BRG["B"] / 2 - 0.5, P.BRG["B"] / 2 + 0.5):
        out.append(Inst("BP-24", R @ Ry(90), p + R @ np.array([dx, 0, P.RU["ax"]]), sa, e + 25 * n, tag))
    out.append(Inst("HW-12", R @ Ry(90), p + R @ np.array([-P.RU["w"] / 2, 0, P.RU["ax"]]), sa, e + 45 * n, tag))
    if pad:
        out.append(Inst("FB-07", cols(t, np.cross(n, t), n), p + n * (P.RU["h"] + P.ACP2_T) - t * P.PAD["L"] / 2, sa, e + 40 * n, tag))
    return out

def angle(pn, heel, along, u, v, sa, ex=(0, 0, 0)):
    """Equal-leg angle built by lib.angle_x: length along 'along' from 'heel', legs along u and v (swapped if needed for det +1)."""
    a, u, v = (np.asarray(w, float) for w in (along, u, v))
    if np.linalg.det(cols(a, u, v)) < 0: u, v = v, u
    return Inst(pn, cols(a, u, v), heel, sa, ex)

# ============================================================================ frame
def frame():
    out = []
    zc = P.SIDE_TOP - P.TUBE / 2
    for right in (False, True):
        X = (lambda x: P.BED_X - x) if right else (lambda x: x)
        so = 1 if right else -1                                  # outward sign
        out.append(Inst("FR-01", TO_Y, (X(P.SIDE_X), P.FRAME_Y0, zc), SA_FRAME))
        out.append(Inst("FR-14", TO_Y, (X(P.YRAIL_X), P.FRAME_Y0, P.YRAIL_BOT + P.RT["h"] / 2), SA_FRAME, (0, 0, 160)))
        hz = P.HANGER["z0"] + P.HANGER["w"] / 2
        if not right:
            out.append(Inst("FB-04", M([[0, 0, 1], [1, 0, 0], [0, 1, 0]]), (P.SIDE_OUT, P.RACK_Y0, hz), SA_FRAME, (-120, 0, 0)))
            for k in range(P.RACK["n_seg"]):
                out.append(Inst("BP-09", I3, (P.RACK_BACK_X, P.RACK_Y0 + k * P.RACK["seg_len"], P.RACK_Z0), SA_FRAME, (-240, 0, 0)))
        else:
            out.append(Inst("FB-04", M([[0, 0, -1], [1, 0, 0], [0, -1, 0]]), (P.BED_X - P.SIDE_OUT, P.RACK_Y0, hz), SA_FRAME, (120, 0, 0)))
            for k in range(P.RACK["n_seg"]):
                out.append(Inst("BP-09", Rz(180), (P.BED_X - P.RACK_BACK_X, P.RACK_Y0 + (k + 1) * P.RACK["seg_len"], P.RACK_Z0), SA_FRAME, (240, 0, 0)))
    for y in P.CROSS_Y:
        out.append(Inst("FR-02", I3, (P.SIDE_IN, y, zc), SA_FRAME))
    for x in P.STRINGER_X:
        out.append(Inst("FR-03", TO_Y, (x, P.STRINGER_Y0, P.SIDE_TOP + P.TUBE / 2), SA_FRAME, (0, 0, 90)))
    for (x, y) in P.LEGS:
        out.append(Inst("FR-04", TO_Z, (x, y, P.FOOT_Z), SA_FRAME, (0, 0, -150)))
        out.append(Inst("SM-13", I3, (x - 40, y - 40, P.FOOT_Z - P.FOOT_T), SA_FRAME, (0, 0, -260)))
        out.append(Inst("BP-18", I3, (x, y, P.FOOT_Z - P.FOOT_T), SA_FRAME, (0, 0, -330)))
    for x in (P.LEG_ROWS_X[0], P.LEG_ROWS_X[2]):
        for a, b in zip(P.STATIONS_Y, P.STATIONS_Y[1:]):
            out.append(Inst("FR-05", TO_Y, (x, a + P.TUBE / 2, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
    ly = sorted(y for (x, y) in P.LEGS if x == P.LEG_ROWS_X[1])
    for a, b in zip(ly, ly[1:]):
        out.append(Inst("FR-06", TO_Y, (P.X_MID, a + P.TUBE / 2, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
    for y in (P.STATIONS_Y[0], P.STATIONS_Y[-1]):
        out.append(Inst("FR-07", I3, (P.LEG_ROWS_X[0] + P.TUBE / 2, y, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
        out.append(Inst("FR-07", I3, (P.X_MID + P.TUBE / 2, y, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
    L8 = REG.part("FR-08").DIAG_SIDE; L9 = REG.part("FR-09").DIAG_END
    s0, s1, sn1, sn = P.STATIONS_Y[0], P.STATIONS_Y[1], P.STATIONS_Y[-2], P.STATIONS_Y[-1]
    for x in (P.LEG_ROWS_X[0], P.LEG_ROWS_X[2]):
        for (ya, yb) in ((s0, s1), (sn, sn1)):
            R, t = along((x, ya, P.STRETCHER_Z), (x, yb, zc), L8, up=(1, 0, 0))
            out.append(Inst("FR-08", R, t, SA_FRAME, (math.copysign(150, x - P.X_MID), 0, 0)))
    for y in (s0, sn):
        for x in (P.LEG_ROWS_X[0], P.LEG_ROWS_X[2]):
            R, t = along((x, y, P.STRETCHER_Z), (P.X_MID, y, zc), L9, up=(0, 1, 0))
            out.append(Inst("FR-09", R, t, SA_FRAME, (0, math.copysign(150, y - 1500), 0)))
    # Y drag-chain tray (outboard right, below the Y motor + gearbox)
    xt0 = P.BED_X - P.PINION_X + P.NEMA34["sq"] / 2 + 8
    yt0 = (P.FRAME_Y0 + P.FRAME_Y1) / 2 - (P.TRAVEL_Y / 2 + 200) / 2
    out.append(Inst("AL-04", TO_Y, (xt0, yt0, P.YCHAIN_TRAY_Z), SA_FRAME, (200, 0, 0)))
    out.append(Inst("AL-04", Rz(-90), (xt0 + 2 * P.AL_LEG, yt0 + P.TRAVEL_Y / 2 + 200, P.YCHAIN_TRAY_Z), SA_FRAME, (260, 0, 0)))
    # Y limit posts (PP-04) on the rail tube top, bumper (PP-08) and sensor (BP-19) facing the side-box end plates
    pp4 = REG.part("PP-04"); zs = P.YRAIL_TOP + pp4.ZS; dxs = P.YLIM_POST["sensor_dx"]; bl = P.YLIM_POST["bump"]; D = P.YLIM_POST["D"]
    for x in (P.YRAIL_X, P.BED_X - P.YRAIL_X):
        fy = P.YLIM_FRONT_FACE - bl; ry = P.YLIM_REAR_FACE + bl
        out.append(Inst("PP-04", I3, (x, fy - D, P.YRAIL_TOP), SA_FRAME, (0, -150, 0)))
        out.append(Inst("PP-08", Rx(-90), (x - dxs, fy, zs), SA_FRAME, (0, -80, 0)))
        out.append(Inst("BP-19", Rx(-90), (x + dxs, fy - 48, zs), SA_FRAME, (0, -220, 0)))
        out.append(Inst("PP-04", Rz(180), (x, ry + D, P.YRAIL_TOP), SA_FRAME, (0, 150, 0)))
        out.append(Inst("PP-08", Rx(90), (x + dxs, ry, zs), SA_FRAME, (0, 80, 0)))
        out.append(Inst("BP-19", Rx(90), (x - dxs, ry + 48, zs), SA_FRAME, (0, 220, 0)))
    return out

# ============================================================================ Y gantry (sheet-metal side boxes + twin RHS beam)
def stiffener(p0, p1, x_face, inward, sa, ex):
    """AN-04 30x30x3 angle bolted on the side-plate inner face along its sloped edge p0 -> p1 (both (y, z)): heel on the edge
    line, one leg flat on the plate (pointing into the plate), the other standing out into the box (world X, 'inward')."""
    d = np.array([0, p1[0] - p0[0], p1[1] - p0[1]], float); L = np.linalg.norm(d); d /= L
    n_in = np.array([0, d[2], -d[1]]) if p1[0] > p0[0] else np.array([0, -d[2], d[1]])
    if n_in[1] * (p1[0] - p0[0]) < 0: n_in = -n_in            # in-plane leg points into the plate (toward the foot centre)
    h = np.array([x_face, p0[0], p0[1]]) + d * P.AN04_START
    return angle("AN-04", h, d, n_in, (inward, 0, 0), sa, ex)

def gantry(ty):
    out = []
    ybf = ty + P.BEAM_FRONT_FROM_TOOL
    fc = ybf + P.FOOT_C_FROM_BF
    E = lambda v: (np.array(v) + np.array([0, 0, 500]))
    for z0 in (P.BEAM_LO_Z0, P.BEAM_HI_Z0):
        out.append(Inst("FR-10", I3, (P.BEAM_X0, fc, z0 + P.RT["h"] / 2), SA_GANTRY, E((0, 0, 0))))
    H0 = P.GS_Z0
    for right in (False, True):
        X = (lambda x: P.BED_X - x) if right else (lambda x: x)
        so = 1 if right else -1
        Xp = lambda x0, x1: (P.BED_X - x1) if right else x0          # start x of a +X-thick plate spanning left x0..x1
        Rr = Rz(180) if right else I3
        ex = lambda d: E((so * d, 0, 0))
        out.append(Inst("SM-01", R_YZ, (Xp(P.GS_OUT_OUT, P.GS_OUT_IN), fc - P.GS_HALF, H0), SA_GANTRY, ex(220)))
        out.append(Inst("SM-04", Rr, (X(P.GS_OUT_IN), fc - P.GS_HALF * (-1 if right else 1), P.GS_TOP_Z), SA_GANTRY, E((0, 0, 160))))
        out.append(Inst("SM-08", R_YZ, (Xp(P.GS_IN_OUT, P.GS_IN_IN), fc - P.GS_HALF, P.GS_INNER_Z0), SA_GANTRY, ex(-120)))
        for yy in (fc - P.GS_HALF + P.ACP_T, fc + P.GS_HALF):
            out.append(Inst("SM-12", R_XZ, (Xp(P.GS_OUT_IN, P.GS_IN_OUT), yy, P.GS_END_Z0), SA_GANTRY, E((0, math.copysign(140, yy - fc), 80))))
        out.append(Inst("SM-14", R_YZ, (Xp(P.GS_WEB_X, P.GS_WEB_X + P.ACP_T), fc - P.GS_WEB_HALF, P.GS_TOP_Z + P.GS_T), SA_GANTRY, ex(-80)))
        out.append(Inst("SM-17", Rr, (X(P.GS_OUT_IN), fc - 180.0 * (-1 if right else 1), H0), SA_GANTRY, E((0, 0, -140))))
        out.append(stiffener((fc - P.GS_HALF, P.GS_KNEE_Z), (fc - P.GS_TOP_HALF, P.GS_PLATE_TOP), X(P.GS_OUT_IN), -so, SA_GANTRY, ex(120)))
        out.append(stiffener((fc + P.GS_HALF, P.GS_KNEE_Z), (fc + P.GS_TOP_HALF, P.GS_PLATE_TOP), X(P.GS_OUT_IN), -so, SA_GANTRY, ex(120)))
        # Rev C bolted joints: corner angles under the top plate, beam-end clips, steel backing plate outside SM-01
        y0 = fc - P.GS_HALF + P.ACP_T
        out.append(angle("AN-01", (X(P.GS_OUT_IN), y0, P.GS_TOP_Z), (0, 1, 0), (-so, 0, 0), (0, 0, -1), SA_GANTRY, E((0, 0, 100))))
        out.append(angle("AN-01", (X(P.GS_IN_OUT), y0, P.GS_TOP_Z), (0, 1, 0), (so, 0, 0), (0, 0, -1), SA_GANTRY, E((0, 0, 100))))
        for z0 in (P.BEAM_LO_Z0, P.BEAM_HI_Z0):
            for sy in (-1, 1):
                out.append(angle("AN-05", (X(P.GS_OUT_IN), fc + sy * P.RT["b"] / 2, z0), (0, 0, 1), (-so, 0, 0), (0, sy, 0), SA_GANTRY, ex(60)))
        for zb in (P.BEAM_LO_Z0, P.BEAM_HI_Z0):        # Rev C3: two backing bars 50x6 per side, one opposite each beam tube
            out.append(Inst("SM-23", R_YZ, (Xp(P.GS_OUT_OUT - P.SM23["t"], P.GS_OUT_OUT), fc - P.SM23["half"], zb), SA_GANTRY, ex(320)))
        # Y roller units: 4 on top (gravity), 2 inner, 2 outer (lateral), 2 anti-lift under the outboard overhang
        tY = (0, 1, 0)
        for dy in (-P.RU_STATION_Y, P.RU_STATION_Y):
            y = fc + dy
            for x in P.GS_TOP_RU_X:
                out += roller((X(x), y, P.YRAIL_TOP), (0, 0, 1), tY, SA_GANTRY, E((0, 0, 0)), pad=True)
            out += roller((X(P.RAIL_IN), y, P.GS_SIDE_RU_Z), (-so, 0, 0), tY, SA_GANTRY, E((0, 0, 0)))
            out += roller((X(P.RAIL_OUT), y, P.GS_SIDE_RU_Z), (so, 0, 0), tY, SA_GANTRY, E((0, 0, 0)), pad=True)
            out += roller((X(P.GS_ANTI_RU_X), y, P.YRAIL_BOT), (0, 0, -1), tY, SA_GANTRY, E((0, 0, -60)), head=(-so, 0, 0))
        # Y drive (Rev C2): motor BP-06 -> 4:1 planetary gearbox BP-25 bolted up under shelf SM-02 -> pinion BP-08 on the gearbox shaft
        def W_(x, dy, z): return (P.BED_X - x if right else x, fc - dy if right else fc + dy, z)
        px = P.PINION_X
        ed = lambda dz: E((so * 150, 0, dz))
        out.append(Inst("SM-02", Rr, W_(P.Y_SHELF_X[0], P.Y_PLATE_Y[0], P.Y_SHELF_Z), SA_GANTRY, ed(-150)))
        Rg = Rr @ R_XZ
        for yg in (P.Y_PLATE_Y[0] + P.SM_T_HEAVY, P.Y_PLATE_Y[1]):
            out.append(Inst("SM-03", Rg, W_(P.GS_OUT_OUT, yg, P.Y_SHELF_Z + P.Y_PLATE_T), SA_GANTRY, ed(-150)))
        out.append(Inst("BP-25", I3, W_(px, 0.0, P.Y_GBOX_Z0), SA_GANTRY, ed(-330), tag="Y"))
        out.append(Inst("BP-06", I3, W_(px, 0.0, P.Y_MOTOR_Z), SA_GANTRY, ed(-560), tag="Y"))
        out.append(Inst("PP-02", Rx(180), W_(px, 0.0, P.Y_MOTOR_Z - P.NEMA34["L"]), SA_GANTRY, ed(-700), tag="Y"))
        # pinion turns as the gantry rolls along the rack (rack inboard of the pinion on both sides)
        ang = math.degrees(ty / (P.PINION_PD / 2)) * (1 if right else -1)
        out.append(Inst("BP-08", Rz(ang), W_(px, 0.0, P.Y_PINION_Z0), SA_GANTRY, ed(-60)))
        out.append(Inst("PP-07", Rr, W_(px, 0.0, P.Y_SHELF_Z + P.Y_PLATE_T), SA_GANTRY, ed(60)))
        # X limit targets on the side plates
        out.append(Inst("SM-15", Rr, (X(P.GS_OUT_IN), fc - 20.0 * (-1 if right else 1), P.XLIM_TAB_Z), SA_GANTRY, E((-so * 120, 0, 120))))
    # X drive: screw on BK12 (right) / BF12 (left) on risers, motor in the U-bracket welded to the right side plate
    zt = P.BEAM_LO_Z0 + P.RT["h"]
    R_BK = M([[0, 0, 1], [-1, 0, 0], [0, -1, 0]])
    out.append(Inst("FB-06", I3, (P.XBF_X0, fc, zt), SA_GANTRY, E((0, 0, 60))))
    out.append(Inst("FB-06", I3, (P.XBK_X0 - 10.0, fc, zt), SA_GANTRY, E((0, 0, 60))))
    out.append(Inst("BP-14", R_BK, (P.XBF_XC - P.BF12["L"] / 2, fc, zt + P.XRISER["t"]), SA_GANTRY, E((0, 0, 160)), tag="X"))
    out.append(Inst("BP-13", R_BK, (P.XBK_X0, fc, zt + P.XRISER["t"]), SA_GANTRY, E((0, 0, 160)), tag="X"))
    out.append(Inst("BP-10", Ry(90), (P.X_SCREW_X0, fc, P.X_SCREW_Z), SA_GANTRY, E((0, -330, 0))))
    out.append(Inst("BP-15", Ry(90), (P.X_COUPLER_X0, fc, P.X_SCREW_Z), SA_GANTRY, E((200, 0, 0)), tag="X"))
    out.append(Inst("SM-07", R_YZ, (P.X_MOTOR_FACE - P.XMP["t"], fc - P.XMP["w"] / 2, P.XMP["z0"]), SA_GANTRY, E((300, 0, 0))))
    for sy in (-1, 1):                                   # Rev C3: 4 standoffs from the right backing bars SM-23 to the motor plate
        for zs in (P.XMP["z0"] + P.XMP["so_dz"], P.XMP["z1"] - P.XMP["so_dz"]):
            out.append(Inst("HW-19", Ry(90), (P.X_PLATE_OUT, fc + sy * P.XMP["so_dy"], zs), SA_GANTRY, E((240, 0, 0))))
    out.append(Inst("BP-06", Ry(-90), (P.X_MOTOR_FACE, fc, P.X_SCREW_Z), SA_GANTRY, E((420, 0, 0)), tag="X"))
    out.append(Inst("PP-02", Ry(90), (P.X_MOTOR_FACE + P.NEMA34["L"], fc, P.X_SCREW_Z), SA_GANTRY, E((540, 0, 0)), tag="X"))
    # X drag-chain tray (2 angles) on the side-plate tops; chain ends: fixed on the tray, moving on SM-20; Y chain moving end on the right plate
    out.append(Inst("AL-05", I3, (P.GS_OUT_OUT, fc - P.AL_LEG, P.GS_PLATE_TOP), SA_GANTRY, E((0, -60, 200))))
    out.append(Inst("AL-05", Rz(180), (P.BED_X - P.GS_OUT_OUT, fc + P.AL_LEG, P.GS_PLATE_TOP), SA_GANTRY, E((0, 60, 200))))
    out.append(Inst("PP-06", I3, (P.X_MID - 70, fc, P.GS_PLATE_TOP + P.AL_T), SA_GANTRY, E((0, 0, 300))))
    out.append(Inst("PP-06", Ry(90), (P.BED_X - P.GS_OUT_OUT, fc + 185.0, 768.0), SA_GANTRY, E((150, 0, -200))))
    out.append(Inst("PP-06", Rz(90), (P.BED_X - P.PINION_X + 60, (P.FRAME_Y0 + P.FRAME_Y1) / 2, P.YCHAIN_TRAY_Z - 40.0), SA_GANTRY, E((150, 0, -260))))
    return out

# ============================================================================ X carriage (Rev C: bolted box of doubled-ACP plates around the beam)
def xcarriage(tx, ty):
    out = []
    ybf = ty + P.BEAM_FRONT_FROM_TOOL
    fc = ybf + P.FOOT_C_FROM_BF
    E = lambda v: (np.array(v) + np.array([0, -450, 500]))
    x0 = tx - P.XC_HALF_W
    out.append(Inst("SM-05", R_XZ, (x0, ybf + P.XC_FRONT_Y[1], P.XC_BOT_Z[0]), SA_XCAR, E((0, -200, 0))))
    out.append(Inst("SM-19", R_XZ, (x0, ybf + P.XC_REAR_Y[1], P.XC_BOT_Z[0]), SA_XCAR, E((0, 200, 0))))
    out.append(Inst("SM-20", I3, (x0, ybf + P.XC_FRONT_Y[1], P.XC_TOP_Z[0]), SA_XCAR, E((0, 0, 200))))
    out.append(Inst("SM-20", Rx(180), (x0, ybf + P.XC_REAR_Y[0], P.XC_BOT_Z[1]), SA_XCAR, E((0, 0, -200))))
    xn = tx + P.X_NUT_DX - 2.0
    # Rev C3: nut adapter FB-08 (flat bar 60x8) | ACP nut plate SM-06 (12) | 2 angles AN-06 to SM-05 / SM-19
    out.append(Inst("FB-08", cols((0, 1, 0), (0, 0, 1), (1, 0, 0)), (xn, fc - 45.0, P.X_SCREW_Z), SA_XCAR, E((110, 0, 0))))
    xp = xn + 8.0
    out.append(Inst("SM-06", R_YZ, (xp, ybf + P.XC_FRONT_Y[1], P.BEAM_LO_Z0 + P.RT["h"] + 4.0), SA_XCAR, E((150, 0, 0))))
    z6 = P.BEAM_LO_Z0 + P.RT["h"] + 4.0
    out.append(angle("AN-06", (xp + P.XNP_T, ybf + P.XC_FRONT_Y[1], z6), (0, 0, 1), (1, 0, 0), (0, 1, 0), SA_XCAR, E((190, 0, 0))))
    out.append(angle("AN-06", (xp + P.XNP_T, ybf + P.XC_REAR_Y[0], z6), (0, 0, 1), (1, 0, 0), (0, -1, 0), SA_XCAR, E((190, 0, 0))))
    out.append(Inst("BP-12", Ry(90), (xn, fc, P.X_SCREW_Z), SA_XCAR, E((60, 0, 0)), tag="X"))
    tX = (1, 0, 0)
    for dx in (-P.XC_RU_DX, P.XC_RU_DX):
        x = tx + dx
        for yb in P.XC_RU_Y:
            out += roller((x, ybf + yb, P.BEAM_TOP), (0, 0, 1), tX, SA_XCAR, E((0, 0, 100)), pad=True)
            out += roller((x, ybf + yb, P.BEAM_LO_Z0), (0, 0, -1), tX, SA_XCAR, E((0, 0, -100)), pad=True)
        for z0 in (P.BEAM_LO_Z0, P.BEAM_HI_Z0):
            zc = z0 + P.RT["h"] / 2
            out += roller((x, ybf, zc), (0, -1, 0), tX, SA_XCAR, E((0, -100, 0)), pad=True)
            out += roller((x, ybf + P.RT["b"], zc), (0, 1, 0), tX, SA_XCAR, E((0, 100, 0)), pad=True)
    # Rev C: corner angles AN-02 inside the 4 box edges (replace the Rev B bent flanges)
    for (yh, sy) in ((ybf + P.XC_FRONT_Y[1], 1), (ybf + P.XC_REAR_Y[0], -1)):
        for (zh, sz) in ((P.XC_TOP_Z[0], -1), (P.XC_BOT_Z[1], 1)):
            out.append(angle("AN-02", (x0, yh, zh), (1, 0, 0), (0, sy, 0), (0, 0, sz), SA_XCAR, E((0, sy * 60, sz * 60))))
    for s in (-1, 1):
        out.append(Inst("BP-19", I3, (tx + s * P.XLIM_SENSOR_DX, fc, P.XLIM_SENSOR_FACE_Z - 60.0), SA_XCAR, E((0, 0, 320))))
    out.append(Inst("PP-06", I3, (tx, fc + 4, P.XC_TOP_Z[1] + P.PAD["t"]), SA_XCAR, E((0, 0, 380))))   # Rev C: sits on the 2 inner pads (+ 6 mm spacers)
    yc = ybf + P.XC_FRONT_Y[0]
    out.append(Inst("BP-19", Rx(90), (tx + P.ZLIM_SENSOR_DX, yc + 57.0, P.ZLIM_SENSOR_Z), SA_XCAR, E((0, -320, 0))))
    return out

# ============================================================================ Z axis (fixed RHS column + spine, moving roller box)
def zassy(tx, ty, tz):
    out = []
    ybf = ty + P.BEAM_FRONT_FROM_TOOL
    yc = ybf + P.XC_FRONT_Y[0]                 # X-carriage front plate, front face
    zb = tz + P.SPINDLE_BOT_FROM_TIP + P.CLAMP_UP
    ys = yc + P.Z_SCREW_YC
    Ef = lambda v: (np.array(v) + np.array([0, -650, 350]))      # fixed column group
    E = lambda v: (np.array(v) + np.array([0, -1050, 350]))      # moving box group
    # fixed: tube, spine, BK/BF, screw, coupler, motor shelf, motor
    out.append(Inst("FR-13", R_VERT, (tx, yc + (P.ZT_BACK + P.ZT_FRONT) / 2, P.ZT_Z0), SA_Z, Ef((0, 0, 0))))
    out.append(Inst("FB-03", R_VERT, (tx, yc + P.ZT_BACK, P.ZT_Z0), SA_Z, Ef((0, 150, 0))))
    out.append(Inst("BP-14", I3, (tx, yc + P.ZT_FRONT, P.ZBF_Z0), SA_Z, Ef((0, -120, -60)), tag="Z"))
    out.append(Inst("BP-13", I3, (tx, yc + P.ZT_FRONT, P.ZBK_Z0), SA_Z, Ef((0, -120, 60)), tag="Z"))
    out.append(Inst("BP-11", I3, (tx, ys, P.Z_SCREW_Z0), SA_Z, Ef((0, -240, 0))))
    out.append(Inst("BP-15", I3, (tx, ys, P.ZBK_Z1 + 5.0), SA_Z, Ef((0, -240, 140)), tag="Z"))
    out.append(Inst("SM-10", I3, (tx - 50.0, ys - 35.0, P.ZT_Z1), SA_Z, Ef((0, 0, 220))))
    out.append(Inst("BP-07", Rx(180), (tx, ys, P.ZT_Z1 + P.ZMOTOR_SHELF_T), SA_Z, Ef((0, 0, 360))))
    out.append(Inst("PP-03", I3, (tx, ys, P.ZT_Z1 + P.ZMOTOR_SHELF_T + P.NEMA23["L"]), SA_Z, Ef((0, 0, 480))))
    # moving box
    yf = yc + P.ZB_FRONT[1]
    out.append(Inst("SM-09", R_XZ, (tx - P.ZB_SIDE - P.ZB_T, yf, zb), SA_Z, E((0, -150, 0))))
    out.append(Inst("SM-21", R_YZ, (tx - P.ZB_SIDE - P.ZB_T, yf, zb), SA_Z, E((-150, 0, 0))))
    out.append(Inst("SM-21", cols((0, 1, 0), (0, 0, -1), (-1, 0, 0)), (tx + P.ZB_SIDE + P.ZB_T, yf, zb + P.ZB_H), SA_Z, E((150, 0, 0))))
    yr = yc + P.ZB_REAR[1]
    out.append(Inst("SM-24", R_XZ, (tx - P.ZB_SIDE, yr, zb), SA_Z, E((-60, 150, 0))))
    out.append(Inst("SM-24", Ry(180) @ R_XZ, (tx + P.ZB_SIDE, yr, zb + P.ZB_H), SA_Z, E((60, 150, 0))))
    for s in (-1, 1):
        out.append(angle("AN-03", (tx + s * P.ZB_SIDE, yf, zb), (0, 0, 1), (-s, 0, 0), (0, 1, 0), SA_Z, E((s * 80, -80, 0))))
        out.append(angle("AN-03", (tx + s * P.ZB_SIDE, yc + P.ZB_REAR[0], zb), (0, 0, 1), (-s, 0, 0), (0, -1, 0), SA_Z, E((s * 80, 80, 0))))
    for zs in P.ZB_RU_Z:
        for s in (-1, 1):
            out.append(Inst("FB-05", R_VERT, (tx + s * P.ZB_RU_X, yf, zb + zs - 35.0), SA_Z, E((0, -90, 0))))
    out.append(Inst("SM-11", I3, (tx - 30.0, yf, zb + P.ZB_NUT_Z), SA_Z, E((0, 60, 120))))
    out.append(Inst("BP-12", Rx(180), (tx, ys, zb + P.ZB_NUT_Z + P.SM_T_HEAVY), SA_Z, E((0, 60, 200)), tag="Z"))
    out.append(Inst("BP-17", I3, (tx, yc + P.ZB_FRONT[0], zb), SA_Z, E((0, -150, 0))))
    out.append(Inst("BP-16", I3, (tx, ty, tz + P.SPINDLE_BOT_FROM_TIP), SA_Z, E((0, -300, 0))))
    out.append(Inst("PP-01", Rz(-90), (tx, ty, tz + P.SPINDLE_BOT_FROM_TIP), SA_Z, E((0, -300, -200))))
    tZ = (0, 0, 1)
    ym = yc + (P.ZT_BACK + P.ZT_FRONT) / 2
    for zs in P.ZB_RU_Z:
        z = zb + zs
        for s in (-1, 1):
            out += roller((tx + s * P.ZB_RU_X, yc + P.ZT_FRONT, z), (0, -1, 0), tZ, SA_Z, E((0, 0, 0)))
            out += roller((tx + s * P.ZB_RU_X, yc + P.ZT_BACK, z), (0, 1, 0), tZ, SA_Z, E((0, 0, 0)), head=(-s, 0, 0), pad=True)
            out += roller((tx + s * P.RT["b"] / 2, ym, z), (s, 0, 0), tZ, SA_Z, E((0, 0, 0)), pad=True)
    return out

def bed():
    E = lambda v: np.array(v) + np.array([0, 0, 260])
    return [Inst("MD-01", I3, (0, 0, P.STRINGER_TOP), SA_BED, E((0, 0, 0))),
            Inst("MD-02", I3, (0, 0, P.STRINGER_TOP + P.MDF_T), SA_BED, E((0, 0, 80))),
            Inst("AL-01", M([[0, 1, 0], [1, 0, 0], [0, 0, -1]]), (-P.AL_T, P.AL_LEG - P.AL_T, P.BED_TOP), SA_BED, E((-120, 0, 0))),
            Inst("AL-01", Rz(180) @ M([[0, 1, 0], [1, 0, 0], [0, 0, -1]]), (P.BED_X + P.AL_T, P.BED_Y - P.AL_LEG + P.AL_T, P.BED_TOP), SA_BED, E((120, 0, 0))),
            Inst("AL-02", M([[-1, 0, 0], [0, 1, 0], [0, 0, -1]]), (P.BED_X + P.AL_T, -P.AL_T, P.BED_TOP), SA_BED, E((0, -120, 0))),
            Inst("AL-02", Rz(180) @ M([[-1, 0, 0], [0, 1, 0], [0, 0, -1]]), (-P.AL_T, P.BED_Y + P.AL_T, P.BED_TOP), SA_BED, E((0, 120, 0)))]

def build(tx=P.X_MID, ty=P.TRAVEL_Y / 2, tz=None):
    tz = P.Z_TIP_MIN + 60 if tz is None else tz
    insts = frame() + bed() + gantry(ty) + xcarriage(tx, ty) + zassy(tx, ty, tz)
    n_ru = sum(1 for i in insts if i.pn == "SM-18")
    assert n_ru == P.RU_N, f"roller unit count {n_ru} != params.RU_N {P.RU_N}"
    return insts

def compound(insts, explode=0.0, sa_offsets=None):
    shapes = []
    for it in insts:
        off = np.zeros(3)
        if sa_offsets: off += np.asarray(sa_offsets.get(it.sa, (0, 0, 0)), float)
        off += it.ex * explode
        shapes.append(it.shape(off))
    return cq.Compound.makeCompound(shapes)

def to_assembly(insts, name="CNC_router"):
    asm = cq.Assembly(name=name)
    for k, it in enumerate(insts):
        asm.add(REG.shape(it.pn), name=f"{it.pn}_{k:03d}", loc=it.location(), color=cq.Color(*it.color))
    return asm

def interference(positions=None, tol=5.0):
    """Report solid overlaps larger than tol mm^3 between any two parts (rack/pinion mesh and screw/nut excluded)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    skip = {frozenset(p) for p in (
        ("BP-08", "BP-09"), ("BP-10", "BP-12"), ("BP-11", "BP-12"), ("BP-10", "BP-13"), ("BP-10", "BP-14"), ("BP-11", "BP-13"), ("BP-11", "BP-14"),
        ("BP-10", "BP-15"), ("BP-11", "BP-15"), ("BP-06", "BP-15"), ("BP-07", "BP-15"), ("BP-16", "BP-17"), ("BP-16", "PP-01"),
        ("BP-25", "BP-08"), ("BP-06", "BP-25"),              # pinion on the gearbox shaft; motor shaft in the gearbox input
        ("BP-24", "HW-12"),                                  # axle through the bearing bore (line-to-line)
        # welded frame nodes: diagonals are modelled on centre lines, ends are mitred/coped to fit at build
        ("FR-01", "FR-08"), ("FR-02", "FR-09"), ("FR-04", "FR-08"), ("FR-04", "FR-09"), ("FR-05", "FR-08"), ("FR-07", "FR-09"), ("FR-08", "FR-09"),
        ("FR-02", "FR-08"),
        # tool at Z-min cuts 3 mm into the spoilboard by design
        ("MD-02", "BP-16"),
        # tool tip 3 mm below the bed top at the travel corner reaches the Al edge angle: keep through-cuts >= 3 mm inside the bed edge
        ("AL-02", "BP-16"), ("AL-01", "BP-16"))}
    ot = 15.0                                   # overtravel checked: just short of the Y bumpers (16 mm)
    positions = positions or [(0, 0, P.Z_TIP_MIN), (P.TRAVEL_X, 0, P.Z_TIP_MIN), (0, P.TRAVEL_Y, P.Z_TIP_MAX),
                              (P.TRAVEL_X, P.TRAVEL_Y, P.Z_TIP_MAX), (P.X_MID, P.TRAVEL_Y / 2, P.Z_TIP_MIN),
                              (-P.OVERTRAVEL, -ot, P.Z_TIP_MAX), (P.TRAVEL_X + P.OVERTRAVEL, P.TRAVEL_Y + ot, P.Z_TIP_MIN + 40),
                              (-P.OVERTRAVEL, P.TRAVEL_Y + ot, P.Z_TIP_MIN + 70), (P.TRAVEL_X + P.OVERTRAVEL, -ot, P.Z_TIP_MIN + 110)]
    report = []
    for pos in positions:
        insts = build(*pos)
        shp = [it.shape() for it in insts]
        bbs = [s.BoundingBox() for s in shp]
        n = 0
        for i in range(len(insts)):
            for j in range(i + 1, len(insts)):
                a, b = bbs[i], bbs[j]
                if a.xmin > b.xmax or b.xmin > a.xmax or a.ymin > b.ymax or b.ymin > a.ymax or a.zmin > b.zmax or b.zmin > a.zmax:
                    continue
                if frozenset((insts[i].pn, insts[j].pn)) in skip: continue
                c = BRepAlgoAPI_Common(shp[i].wrapped, shp[j].wrapped)
                g = GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(), g)
                if g.Mass() > tol:
                    report.append((pos, insts[i].pn, insts[j].pn, g.Mass())); n += 1
        print(f"position {pos}: {n} overlaps > {tol} mm³", flush=True)
    return report

if __name__ == "__main__":
    if "--check" in sys.argv:
        rep = interference()
        for r in rep: print(r)
        sys.exit(0)
    os.makedirs(os.path.join(HERE, "step"), exist_ok=True)
    insts = build()
    to_assembly(insts).export(os.path.join(HERE, "step", "CNC-00_full_assembly.step"))
    for sa, fn in ((SA_FRAME, "SA-1_frame"), (SA_GANTRY, "SA-2_y_gantry"), (SA_XCAR, "SA-3_x_carriage"), (SA_Z, "SA-4_z_assembly"), (SA_BED, "SA-5_spoilboard")):
        to_assembly([i for i in insts if i.sa == sa], fn).export(os.path.join(HERE, "step", f"{fn}.step"))
    print(len(insts), "instances written")
