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
          "BP": (0.20, 0.20, 0.22), "PP": (0.95, 0.55, 0.10), "MD": (0.76, 0.62, 0.42), "MC": (0.6, 0.6, 0.6)}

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
    def color(self): return COLORS.get(self.pn[:2], (0.5, 0.5, 0.5))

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

# ============================================================================ frame
def frame():
    out = []
    zc = P.SIDE_TOP - P.TUBE / 2
    xs = (P.YRAIL_X, P.BED_X - P.YRAIL_X)
    for i, x in enumerate(xs):
        side = -1 if i == 0 else 1
        out.append(Inst("FR-01", TO_Y, (x, P.FRAME_Y0, zc), SA_FRAME, (0, 0, 0)))
        out.append(Inst("FB-01", TO_Y, (x, P.FRAME_Y0, P.SIDE_TOP), SA_FRAME, (0, 0, 120)))
        out.append(Inst("BP-01", TO_Y, (x, P.YRAIL_Y0, P.YRAIL_BASE), SA_FRAME, (0, 0, 260)))
        if i == 0:
            out.append(Inst("FB-04", M([[0, 0, -1], [1, 0, 0], [0, -1, 0]]), (P.SIDE_OUT, P.RACK_Y0, zc), SA_FRAME, (-120, 0, 0)))
            for k in range(P.RACK["n_seg"]):
                out.append(Inst("BP-09", I3, (P.RACK_BACK_X, P.RACK_Y0 + k * P.RACK["seg_len"], zc - P.RACK["H"] / 2), SA_FRAME, (-240, 0, 0)))
            out.append(Inst("AL-03", M([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]), (-126.2, P.RACK_Y0 + P.RACK_L, zc + 16), SA_FRAME, (-240, 0, 160)))
        else:
            xo = P.BED_X - P.SIDE_OUT
            out.append(Inst("FB-04", M([[0, 0, 1], [1, 0, 0], [0, 1, 0]]), (xo, P.RACK_Y0, zc), SA_FRAME, (120, 0, 0)))
            for k in range(P.RACK["n_seg"]):
                out.append(Inst("BP-09", Rz(180), (P.BED_X - P.RACK_BACK_X, P.RACK_Y0 + (k + 1) * P.RACK["seg_len"], zc - P.RACK["H"] / 2), SA_FRAME, (240, 0, 0)))
            out.append(Inst("AL-03", M([[0, -1, 0], [1, 0, 0], [0, 0, 1]]), (P.BED_X + 126.2, P.RACK_Y0, zc + 16), SA_FRAME, (240, 0, 160)))
    for y in P.CROSS_Y:
        out.append(Inst("FR-02", I3, (P.SIDE_IN, y, zc), SA_FRAME))
    for x in P.STRINGER_X:
        out.append(Inst("FR-03", TO_Y, (x, P.STRINGER_Y0, P.SIDE_TOP + P.TUBE / 2), SA_FRAME, (0, 0, 90)))
    for (x, y) in P.LEGS:
        out.append(Inst("FR-04", TO_Z, (x, y, P.FOOT_Z), SA_FRAME, (0, 0, -150)))
        out.append(Inst("SM-13", I3, (x - 40, y - 40, P.FOOT_Z - P.SM_T), SA_FRAME, (0, 0, -260)))
        out.append(Inst("BP-18", I3, (x, y, P.FOOT_Z - P.SM_T), SA_FRAME, (0, 0, -330)))
    for x in (P.LEG_ROWS_X[0], P.LEG_ROWS_X[2]):
        for a, b in zip(P.STATIONS_Y, P.STATIONS_Y[1:]):
            out.append(Inst("FR-05", TO_Y, (x, a + P.TUBE / 2, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
    ly = sorted(y for (x, y) in P.LEGS if x == P.LEG_ROWS_X[1])
    for a, b in zip(ly, ly[1:]):
        out.append(Inst("FR-06", TO_Y, (P.X_MID, a + P.TUBE / 2, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
    for y in (P.STATIONS_Y[0], P.STATIONS_Y[-1]):
        out.append(Inst("FR-07", I3, (P.YRAIL_X + P.TUBE / 2, y, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
        out.append(Inst("FR-07", I3, (P.X_MID + P.TUBE / 2, y, P.STRETCHER_Z), SA_FRAME, (0, 0, -100)))
    import importlib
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
    # Y drag-chain tray (outboard right, below rack level, clear of the Y motor) + limit-switch brackets
    xt0 = P.BED_X - P.PINION_X + P.NEMA32["sq"] / 2 + 8
    yt0 = (P.FRAME_Y0 + P.FRAME_Y1) / 2 - (P.TRAVEL_Y / 2 + 200) / 2
    out.append(Inst("AL-04", TO_Y, (xt0, yt0, P.YCHAIN_TRAY_Z), SA_FRAME, (200, 0, 0)))
    out.append(Inst("AL-04", Rz(-90), (xt0 + 2 * P.AL_LEG, yt0 + P.TRAVEL_Y / 2 + 200, P.YCHAIN_TRAY_Z), SA_FRAME, (260, 0, 0)))
    # Y limit posts (PP-04) with bumper (PP-08) and sensor (BP-19) on the rail seat bars, front and rear, facing the foot-tube ends
    pp4 = REG.part("PP-04"); zs = P.SIDE_TOP + P.FB_T + pp4.ZS; dxs = P.YLIM_POST["sensor_dx"]; bl = P.YLIM_POST["bump"]; D = P.YLIM_POST["D"]
    for x in xs:
        fy = P.YLIM_FRONT_FACE - bl; ry = P.YLIM_REAR_FACE + bl
        out.append(Inst("PP-04", I3, (x, fy - D, P.SIDE_TOP + P.FB_T), SA_FRAME, (0, -150, 0)))
        out.append(Inst("PP-08", Rx(-90), (x - dxs, fy, zs), SA_FRAME, (0, -80, 0)))
        out.append(Inst("BP-19", Rx(-90), (x + dxs, fy - 48, zs), SA_FRAME, (0, -220, 0)))
        out.append(Inst("PP-04", Rz(180), (x, ry + D, P.SIDE_TOP + P.FB_T), SA_FRAME, (0, 150, 0)))
        out.append(Inst("PP-08", Rx(90), (x + dxs, ry, zs), SA_FRAME, (0, 80, 0)))
        out.append(Inst("BP-19", Rx(90), (x - dxs, ry + 48, zs), SA_FRAME, (0, 220, 0)))
    return out

# ============================================================================ Y gantry
def gantry(ty):
    out = []
    ybf = ty + P.BEAM_FRONT_FROM_TOOL
    foot_y0 = ybf - P.FOOT_FRONT_AHEAD
    foot_c = foot_y0 + P.FOOT_L / 2
    zmid = (P.BEAM_LO_C + P.BEAM_HI_C) / 2
    up = (0, 0, 1)
    E = lambda v: (np.array(v) + np.array([0, 0, 500]))
    for zc in (P.BEAM_LO_C, P.BEAM_HI_C):
        out.append(Inst("FR-10", I3, (P.BEAM_X0, ybf + P.TUBE / 2, zc), SA_GANTRY, E((0, 0, 0))))
        out.append(Inst("FB-02", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (P.BEAM_X0, ybf, zc), SA_GANTRY, E((0, -120, 0))))
        out.append(Inst("BP-02", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (P.XRAIL_X0, ybf - P.FB_T, zc), SA_GANTRY, E((0, -240, 0))))
    out.append(Inst("SM-14", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (P.BEAM_X0, ybf + P.SM_T, P.BEAM_LO_C + P.TUBE / 2), SA_GANTRY, E((0, -60, 0))))
    out.append(Inst("SM-12", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (P.SIDE_IN + P.SM_T, ybf + P.TUBE + P.SM_T, P.BEAM_LO_BOT), SA_GANTRY, E((0, 150, 0))))
    out.append(Inst("SM-07", M([[0, 0, 1], [1, 0, 0], [0, 1, 0]]), (P.BEAM_X0 + P.BEAM_L, ybf - 75, P.BEAM_LO_BOT), SA_GANTRY, E((150, 0, 0))))
    out.append(Inst("SM-08", M([[0, 0, -1], [-1, 0, 0], [0, 1, 0]]), (P.BEAM_X0, ybf + P.TUBE + P.SM_T, P.BEAM_LO_BOT), SA_GANTRY, E((-150, 0, 0))))
    # X drive: screw, BK/BF on the front web, motor + coupler at +X end
    ax_y, ax_z = ybf - P.BK12["h"], zmid
    out.append(Inst("BP-10", Ry(90), (P.X_SCREW_X0, ax_y, ax_z), SA_GANTRY, E((0, -330, 0))))
    out.append(Inst("BP-13", M([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]), (P.XBK_X0, ybf, ax_z), SA_GANTRY, E((0, -260, 0)), tag="X"))
    out.append(Inst("BP-14", M([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]), (P.XBF_XC - P.BF12["L"] / 2, ybf, ax_z), SA_GANTRY, E((0, -260, 0)), tag="X"))
    xm = P.BEAM_X0 + P.BEAM_L + P.SM_T + P.X_MOTOR_STANDOFF
    out.append(Inst("BP-15", Ry(90), (P.BEAM_X0 + P.BEAM_L + 5, ax_y, ax_z), SA_GANTRY, E((200, 0, 0)), tag="X"))
    out.append(Inst("BP-06", Ry(-90), (xm, ax_y, ax_z), SA_GANTRY, E((300, 0, 0)), tag="X"))
    out.append(Inst("PP-02", Ry(90), (xm + P.NEMA32["L"], ax_y, ax_z), SA_GANTRY, E((420, 0, 0)), tag="X"))
    # X drag-chain tray on top of the upper beam tube
    out.append(Inst("AL-05", M([[-1, 0, 0], [0, -1, 0], [0, 0, 1]]), (P.X_MID - 20 + P.TRAVEL_X / 2 + 100, ybf + P.TUBE, P.BEAM_TOP), SA_GANTRY, E((0, 0, 150))))
    for i, rx in enumerate((P.YRAIL_X, P.BED_X - P.YRAIL_X)):
        right = i == 1
        R180 = Rz(180) if right else I3
        sx = -1 if right else 1          # mirror sign for X offsets
        def wx(xl): return (P.BED_X - xl) if right else xl   # mirror a left-side world X to the right side
        # foot, stub, carriage plate, blocks
        out.append(Inst("FR-11", TO_Y, (rx, foot_y0, P.YCAR_TOP + P.TUBE / 2), SA_GANTRY, E((0, 0, -120))))
        out.append(Inst("FR-12", TO_Z, (rx, ybf + P.TUBE / 2, P.FOOT_TUBE_TOP), SA_GANTRY, E((0, 0, -60))))
        if not right:
            out.append(Inst("SM-01", I3, (-180.0, foot_y0, P.YBLK_TOP), SA_GANTRY, E((0, 0, -200))))
        else:
            out.append(Inst("SM-01", Rz(180), (P.BED_X + 180.0, foot_y0 + P.FOOT_L, P.YBLK_TOP), SA_GANTRY, E((0, 0, -200))))
        for by in (foot_c - P.BLOCK_PITCH_Y / 2, foot_c + P.BLOCK_PITCH_Y / 2):
            out.append(Inst("BP-03", TO_Y, (rx, by, P.YRAIL_BASE), SA_GANTRY, E((0, 0, -300)), tag="Y"))
        # gusset box
        xo = rx - P.TUBE / 2 - P.SM_T if not right else rx + P.TUBE / 2 + P.SM_T     # outer plate outer face
        xi = rx + P.TUBE / 2 + P.SM_T if not right else rx - P.TUBE / 2 - P.SM_T     # inner plate outer face
        A = M([[0, 0, 1], [0, -1, 0], [1, 0, 0]]); B = M([[0, 0, -1], [0, 1, 0], [1, 0, 0]])
        y_front, y_rear = ybf + P.TUBE, ybf + P.TUBE + P.GUSSET_D
        if not right:
            out.append(Inst("SM-04", A, (xo, y_rear, P.YCAR_TOP), SA_GANTRY, E((-150, 0, 0))))
            out.append(Inst("SM-04", B, (xi, y_front, P.YCAR_TOP), SA_GANTRY, E((150, 0, 0))))
        else:
            out.append(Inst("SM-04", B, (xo, y_front, P.YCAR_TOP), SA_GANTRY, E((150, 0, 0))))
            out.append(Inst("SM-04", A, (xi, y_rear, P.YCAR_TOP), SA_GANTRY, E((-150, 0, 0))))
        # Y drive: motor bracket, gussets, motor, pinion, guard, cover
        # Y drive (3:1 HTD5M reduction): upper plate SM-02 (bearing 1), lower plate SM-16 (bearing 2 + motor), pinion shaft MC-01
        Rs = Rz(180) if right else I3
        def W_(x, dy, z): return (P.BED_X - x if right else x, foot_c - dy if right else foot_c + dy, z)
        out.append(Inst("SM-02", Rs, W_(-183.0, P.Y_SHELF_Y0, P.Y_SHELF_Z), SA_GANTRY, E((-150 * sx, 0, -150))))
        out.append(Inst("SM-16", Rs, W_(-183.0, P.Y_SHELF_Y0, P.Y_LOWER_Z), SA_GANTRY, E((-150 * sx, 0, -420))))
        for y0 in (-52.0, 55.0):
            out.append(Inst("SM-03", Rs @ M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), W_(-180.0, y0 if not right else y0, 745.0), SA_GANTRY, E((-200 * sx, 0, -150))))
        px = P.PINION_X
        for (sx_, sy_) in P.Y_SPACERS:
            out.append(Inst("HW-10", I3, W_(-183.0 + sx_, P.Y_SHELF_Y0 + sy_, P.Y_LOWER_Z + P.SM_T), SA_GANTRY, E((-150 * sx, 0, -300))))
        out.append(Inst("BP-23", Rs @ Rz(90), W_(px, 0.0, P.Y_SHELF_Z), SA_GANTRY, E((-300 * sx, 0, -200)), tag="Y"))
        out.append(Inst("BP-23", Rs @ Rz(90 - P.Y_BRG2_ANG), W_(px, 0.0, P.Y_LOWER_Z), SA_GANTRY, E((-300 * sx, 0, -520)), tag="Y"))
        out.append(Inst("MC-01", I3, W_(px, 0.0, P.Y_LOWER_Z - P.FL15["H"] - 4.0), SA_GANTRY, E((-380 * sx, 0, -330))))
        out.append(Inst("BP-21", I3, W_(px, 0.0, P.Y_PUL_Z0), SA_GANTRY, E((-300 * sx, 0, -330))))
        out.append(Inst("BP-22", Rs, W_(px, 0.0, P.Y_PUL_Z0 + 3.0), SA_GANTRY, E((-300 * sx, 0, -380))))
        out.append(Inst("BP-20", I3, W_(px, P.Y_BELT_C, P.Y_PUL_Z0), SA_GANTRY, E((-300 * sx, 0, -330))))
        out.append(Inst("BP-06", I3, W_(px, P.Y_BELT_C, P.Y_LOWER_Z), SA_GANTRY, E((-300 * sx, 0, -620)), tag="Y"))
        out.append(Inst("PP-02", Rx(180), W_(px, P.Y_BELT_C, P.Y_LOWER_Z - P.NEMA32["L"]), SA_GANTRY, E((-300 * sx, 0, -760)), tag="Y"))
        out.append(Inst("BP-08", I3, W_(px, 0.0, 748.0), SA_GANTRY, E((-260 * sx, 0, -80))))
        out.append(Inst("PP-07", R180, W_(px, 0.0, 745.0), SA_GANTRY, E((-260 * sx, 0, 60))))
    # X limit targets on the beam top (sensors ride on the X carriage plate)
    out.append(Inst("SM-15", I3, (P.BEAM_X0, ybf + 7.0, P.BEAM_TOP), SA_GANTRY, E((0, 0, 200))))
    out.append(Inst("SM-15", Rz(180), (P.BEAM_X0 + P.BEAM_L, ybf + P.TUBE, P.BEAM_TOP), SA_GANTRY, E((0, 0, 200))))
    # chain end adapters (X chain fixed end on beam top, Y chain moving end on right foot)
    out.append(Inst("PP-06", I3, (P.X_MID - 70, ybf + 20, P.BEAM_TOP), SA_GANTRY, E((0, 0, 200))))
    out.append(Inst("PP-06", Rz(90), (P.BED_X - P.PINION_X + 60, foot_c - 200, P.YCHAIN_TRAY_Z + 150.0), SA_GANTRY, E((150, 0, -200))))
    out.append(Inst("PP-06", Rz(90), (P.BED_X - P.PINION_X + 60, (P.FRAME_Y0 + P.FRAME_Y1) / 2, P.YCHAIN_TRAY_Z - 40.0), SA_GANTRY, E((150, 0, -260))))
    return out

# ============================================================================ X carriage
def xcarriage(tx, ty):
    out = []
    ybf = ty + P.BEAM_FRONT_FROM_TOOL
    cb = ybf - P.FB_T - P.BLK35["H"]          # carriage back face
    cf = cb - P.SM_T                          # carriage front face
    E = lambda v: (np.array(v) + np.array([0, -450, 500]))
    out.append(Inst("SM-05", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (tx - (P.X_CARRIAGE_W + 2) / 2, cb, P.XCAR_Z0), SA_XCAR, E((0, 0, 0))))
    for bx in (tx - P.BLOCK_PITCH_X / 2, tx + P.BLOCK_PITCH_X / 2):
        for bz in (P.BEAM_LO_C, P.BEAM_HI_C):
            out.append(Inst("BP-03", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (bx, ybf - P.FB_T, bz), SA_XCAR, E((0, 120, 0)), tag="X"))
    for sx in (-1, 1):
        x = tx + sx * P.ZCOL_PITCH / 2
        out.append(Inst("FR-13", TO_Z, (x, cf - P.TUBE / 2, P.ZCOL_Z0), SA_XCAR, E((0, -120, 0))))
        out.append(Inst("FB-03", M([[0, -1, 0], [0, 0, -1], [1, 0, 0]]), (x, cf - P.TUBE, P.ZCOL_Z0), SA_XCAR, E((0, -220, 0))))
        out.append(Inst("BP-04", M([[0, -1, 0], [0, 0, -1], [1, 0, 0]]), (x, cf - P.TUBE - P.FB_T, P.ZRAIL_Z0), SA_XCAR, E((0, -320, 0))))
    out.append(Inst("SM-06", M([[0, 0, 1], [1, 0, 0], [0, 1, 0]]), (tx + 25, cb, (P.BEAM_LO_C + P.BEAM_HI_C) / 2 - 30), SA_XCAR, E((0, 120, -250))))
    out.append(Inst("BP-12", Ry(90), (tx + 25, ybf - P.BK12["h"], (P.BEAM_LO_C + P.BEAM_HI_C) / 2), SA_XCAR, E((-150, 120, -250)), tag="X"))
    # Z bearing seat bars + BK/BF (fixed to carriage)
    zbf_c = P.ZBF_Z1 - P.BF12["L"] / 2; zbk_c = P.ZBK_Z0 + P.BK12["L"] / 2
    out.append(Inst("PP-06", Rz(180), (tx - 120, cb + 20, P.XCAR_Z1), SA_XCAR, E((0, 0, 150))))
    # limit sensors through SM-05: X sensors point back (+Y) at the SM-15 targets, Z sensors point forward (-Y) at the Z-plate back face
    for sx in (-1, 1):
        out.append(Inst("BP-19", Rx(-90), (tx + sx * P.XLIM_SENSOR_DX, cb + 4 + 3 - 60 + 60, P.XLIM_SENSOR_Z), SA_XCAR, E((0, 150, 0))))
    for z in P.ZLIM_SENSOR_Z:
        out.append(Inst("BP-19", Rx(90), (tx + P.ZLIM_SENSOR_DX, cf - (P.TUBE + P.FB_T + P.BLK20["H"]) + 4, z), SA_XCAR, E((0, -150, 0))))
    for zc in (zbf_c, zbk_c):
        out.append(Inst("FB-05", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (tx - 35, cf, zc), SA_XCAR, E((0, -100, 0))))
    return out

# ============================================================================ Z assembly
def zassy(tx, ty, tz):
    out = []
    ybf = ty + P.BEAM_FRONT_FROM_TOOL
    cf = ybf - P.FB_T - P.BLK35["H"] - P.SM_T
    zb = tz + P.SPINDLE_BOT_FROM_TIP + P.CLAMP_UP
    ax_y = cf - P.ZSCREW_Y_FROM_CF
    nut_c = zb + P.ZPLATE_L - P.ZNUT_BELOW_TOP
    E = lambda v: (np.array(v) + np.array([0, -900, 300]))
    out.append(Inst("SM-09", M([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), (tx - P.ZPLATE_W / 2, cf - P.TUBE - P.FB_T - P.BLK20["H"], zb), SA_Z, E((0, 0, 0))))
    for sx in (-1, 1):
        for bz in P.ZBLOCK_POS:
            out.append(Inst("BP-05", M([[0, -1, 0], [0, 0, -1], [1, 0, 0]]), (tx + sx * P.ZCOL_PITCH / 2, cf - P.TUBE - P.FB_T, zb + bz), SA_Z, E((0, 120, 0))))
    out.append(Inst("BP-17", I3, (tx, cf - P.TUBE - P.FB_T - P.BLK20["H"] - P.SM_T, zb), SA_Z, E((0, -150, 0))))
    out.append(Inst("BP-16", I3, (tx, ty, tz + P.SPINDLE_BOT_FROM_TIP), SA_Z, E((0, -150, 250))))
    out.append(Inst("PP-01", Rz(-90), (tx, ty, tz + P.SPINDLE_BOT_FROM_TIP), SA_Z, E((0, -150, -150))))
    out.append(Inst("SM-11", I3, (tx - 25, cf - P.TUBE - P.FB_T - P.BLK20["H"], nut_c + 8), SA_Z, E((0, 150, 150))))
    out.append(Inst("BP-12", Rx(180), (tx, ax_y, nut_c + 11), SA_Z, E((0, 150, 230)), tag="Z"))
    out.append(Inst("BP-11", I3, (tx, ax_y, P.Z_SCREW_Z0), SA_Z, E((0, 250, 0))))
    out.append(Inst("BP-14", I3, (tx, cf - P.FB_T, P.ZBF_Z1 - P.BF12["L"]), SA_Z, E((0, 330, -60)), tag="Z"))
    out.append(Inst("BP-13", I3, (tx, cf - P.FB_T, P.ZBK_Z0), SA_Z, E((0, 330, 60)), tag="Z"))
    out.append(Inst("SM-10", I3, (tx - 45, cf - 75, P.ZMOTOR_SHELF_Z), SA_Z, E((0, 0, 250))))
    out.append(Inst("BP-15", I3, (tx, ax_y, P.ZBK_Z0 + P.BK12["L"] + 2), SA_Z, E((0, 0, 160)), tag="Z"))
    out.append(Inst("BP-07", Rx(180), (tx, ax_y, P.ZMOTOR_SHELF_Z + P.SM_T), SA_Z, E((0, 0, 380))))
    out.append(Inst("PP-03", I3, (tx, ax_y, P.ZMOTOR_SHELF_Z + P.SM_T + P.NEMA23["L"]), SA_Z, E((0, 0, 500))))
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
    return frame() + bed() + gantry(ty) + xcarriage(tx, ty) + zassy(tx, ty, tz)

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
    skip = {frozenset(("BP-08", "BP-09")), frozenset(("BP-10", "BP-12")), frozenset(("BP-11", "BP-12")),
            frozenset(("BP-10", "BP-13")), frozenset(("BP-10", "BP-14")), frozenset(("BP-11", "BP-13")), frozenset(("BP-11", "BP-14")),
            frozenset(("BP-01", "BP-03")), frozenset(("BP-02", "BP-03")), frozenset(("BP-04", "BP-05")),
            frozenset(("BP-10", "BP-15")), frozenset(("BP-11", "BP-15")), frozenset(("BP-06", "BP-15")), frozenset(("BP-07", "BP-15")),
            frozenset(("BP-06", "BP-08")), frozenset(("BP-16", "BP-17")), frozenset(("BP-16", "PP-01")),
            frozenset(("BP-10", "SM-06")),
            frozenset(("MC-01", "BP-23")), frozenset(("MC-01", "BP-21")), frozenset(("MC-01", "BP-08")), frozenset(("BP-20", "BP-22")), frozenset(("BP-21", "BP-22")), frozenset(("BP-06", "BP-20")),
            # welded frame nodes: diagonals are modelled on centre lines, ends are mitred/coped to fit at build
            frozenset(("FR-01", "FR-08")), frozenset(("FR-02", "FR-09")), frozenset(("FR-04", "FR-08")), frozenset(("FR-04", "FR-09")),
            frozenset(("FR-05", "FR-08")), frozenset(("FR-07", "FR-09")), frozenset(("FR-08", "FR-09")),
            # tool at Z-min cuts 3 mm into the spoilboard by design
            frozenset(("MD-02", "BP-16")), frozenset(("BP-11", "SM-11")), frozenset(("BP-11", "SM-10")), frozenset(("BP-10", "SM-07")), frozenset(("BP-06", "SM-02"))}
    positions = positions or [(0, 0, P.Z_TIP_MIN), (P.TRAVEL_X, 0, P.Z_TIP_MIN), (0, P.TRAVEL_Y, P.Z_TIP_MAX),
                              (P.TRAVEL_X, P.TRAVEL_Y, P.Z_TIP_MAX), (P.X_MID, P.TRAVEL_Y / 2, P.Z_TIP_MIN)]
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
