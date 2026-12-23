"""DragonDog animation (MP4): exploded parts -> assembled robot, then locomotion and head / tail maneuvers.

    python animate.py                    # full video -> out/video/DragonDog_assembly_and_maneuvers.mp4
    python animate.py --preview 12 50    # PNG stills at t = 12 s and 50 s (out/video/preview_*.png)
    python animate.py --workers 3        # parallel render processes (default 3)

How it works
- Every part is tessellated ONCE (cached in out/video/mesh_cache.pkl; delete it after a CAD change).
- Each frame, the real posing code (legs.pose_leg, release.place, head_tail.pose_head, tail.pose_tail) is run on
  lightweight 4x4-matrix proxies instead of B-rep shapes, so the motion is exactly the CAD kinematics.
- Leg joint angles come from kinematics.ik() for the foot targets of the gait / body motion and are clamped to
  kinematics.LIMITS (the clamping is reported). Tail bends come from kinematics.tail_joint_angles() within
  kinematics.TAIL_LIMITS; the drums turn by cable / drum radius and the 4 cables are redrawn every frame.
- Locomotion is kinematic (no dynamics, no slipping model): stance feet stay fixed on the ground, swing feet follow
  the cycloid of gait.py to a foothold under the hip at mid-stance. Gait (stage 9): the statically stable CREEP of
  gait.py (one leg at a time, RL-FL-RR-FR, duty 5/6, 3 s cycle, lateral body sway 24 mm) in the WALK stance. The
  trot of the stage 6 video is not used: at 2.98 kg it needs >= 102 % of MG996R stall (out/mass_budget.md).
"""
import math
import os
import pickle
import subprocess
import sys
import time

import numpy as np

import gait as G
import kinematics as K
import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
VOUT = os.path.join(HERE, "out", "video")
CACHE = os.path.join(VOUT, "mesh_cache.pkl")
MP4 = os.path.join(VOUT, "DragonDog_assembly_and_maneuvers.mp4")
FPS = 30
RW, RH = 1920, 1080            # render size
OW, OH = 1280, 720             # output size (downscaled = anti-aliased; FXAA is black under OSMesa)


# =========================================================================== 4x4 matrix proxy for the pose code
def _vec(v):
    return np.array([v.x, v.y, v.z], float) if hasattr(v, "x") else np.array(v, float)


def rot_mat(c, axis, deg):
    a = _vec(axis)
    a = a / np.linalg.norm(a)
    th = math.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    r = np.eye(3) + math.sin(th) * k + (1 - math.cos(th)) * (k @ k)
    m = np.eye(4)
    m[:3, :3] = r
    c = _vec(c)
    m[:3, 3] = c - r @ c
    return m


def trans_mat(v):
    m = np.eye(4)
    m[:3, 3] = _vec(v)
    return m


class PX:
    """Stands in for a cadquery Shape: records rotate / translate / mirror as a 4x4 matrix on mesh `mid`."""
    __slots__ = ("mid", "M")

    def __init__(self, mid, M=None):
        self.mid = mid
        self.M = np.eye(4) if M is None else M

    def rotate(self, a, b, ang):
        return PX(self.mid, rot_mat(a, _vec(b) - _vec(a), ang) @ self.M)

    def translate(self, v):
        return PX(self.mid, trans_mat(v) @ self.M)

    def mirror(self, plane="XY", basePointVector=(0, 0, 0)):
        n = {"XY": 2, "XZ": 1, "YZ": 0}[plane]
        m = np.eye(4)
        m[n, n] = -1.0
        m[n, 3] = 2.0 * _vec(basePointVector)[n]
        return PX(self.mid, m @ self.M)

    def val(self):
        return self


# =========================================================================== model -> meshes (cached)
def build_cache():
    import cadquery as cq
    import release as RL
    import tail as T
    t0 = time.time()
    print("building CAD model ...", flush=True)
    m = RL.build_model()
    print(f"model {time.time() - t0:.0f} s; tessellating ...", flush=True)
    meshes, ids = [], {}

    def px(s):
        s = s.val() if isinstance(s, cq.Workplane) else s
        if id(s) not in ids:
            vs, ts = s.tessellate(0.15, 0.3)
            meshes.append((np.array([(v.x, v.y, v.z) for v in vs], np.float32), np.array(ts, np.int32)))
            ids[id(s)] = len(meshes) - 1
        return PX(ids[id(s)])

    import legs
    body = {k: px(v) for k, v in m["body"].items()}
    for k_, rear in (("F_station", False), ("R_station", True)):     # stage 9: MAS MAX lettering, drawn dark
        t_ = legs.station_text(rear).val()
        if rear:
            t_ = t_.mirror("YZ")
        sols = [so.translate(cq.Vector(0, 0.06 if so.Center().y > 0 else -0.06, 0)) for so in t_.Solids()]
        body[k_ + "_lettering"] = px(cq.Compound.makeCompound(sols))
    data = {
        "body": body,
        "G0": {sx: {g: {k: px(v) for k, v in d.items()} for g, d in G.items()} for sx, G in m["G0"].items()},
        "HG": {g: {k: px(v) for k, v in d.items()} for g, d in m["HG"].items()},
        "TL": {k: px(v) for k, v in m["TL"].items()},
        "DRIVE": {k: px(v) for k, v in m["DRIVE"].items()},
        "routes": T.cable_routes(),
    }
    data["meshes"] = meshes
    os.makedirs(VOUT, exist_ok=True)
    with open(CACHE, "wb") as f:
        pickle.dump(data, f)
    print(f"cache: {len(meshes)} meshes, {sum(len(t) for _, t in meshes)} triangles, {time.time() - t0:.0f} s")


def add_mainboard(data):
    """Populated main board rev 1 (pcb_3d.py, merged per colour) on the tray ledges + red eye LEDs in the head."""
    import cadquery as cq
    import head_tail as HT
    import parts as PA
    import pcb_3d as P3
    print("adding main board + eye LEDs to the mesh cache ...", flush=True)
    P3.ITEMS.clear()
    items = P3.build()
    zb = PA.WALL + P.PCB_UNDER + P.PCB_LIFT                          # PCB underside on the tray ledges
    mv = cq.Vector(P.PCB_X0, P.PCB_Y0, zb)                           # board (u, v) -> body (x, y)
    by_col = {}
    for name, so, col in items:
        by_col.setdefault(col, []).append(so)

    def addmesh(shape, tol=0.08):
        shape = shape.val() if isinstance(shape, cq.Workplane) else shape
        vs, ts = shape.tessellate(tol, 0.3)
        data["meshes"].append((np.array([(v.x, v.y, v.z) for v in vs], np.float32), np.array(ts, np.int32)))
        return PX(len(data["meshes"]) - 1)

    cols = {}
    for col, sols in by_col.items():
        data["body"][f"mainboard_{col}"] = addmesh(cq.Compound.makeCompound(sols).translate(mv))
        cols[f"mainboard_{col}"] = P3.COL[col]
    head = data["HG"]["HEAD"]
    eyes = [it for it in P3.eye_parts() if it[0] != "head"]
    for side, tag in ((1, "L"), (-1, "R")):
        sols = [so for (n, so, c) in eyes if c == "red" and (so.Center().y > 0) == (side > 0)]
        head[f"eye_led_{tag}"] = addmesh(HT.to_head_pose(cq.Compound.makeCompound(sols)), 0.03)
    leads = [so for (n, so, c) in eyes if c != "red"]
    head["eye_cable"] = addmesh(HT.to_head_pose(cq.Compound.makeCompound(leads)), 0.05)
    data["mainboard_v1"] = cols
    print(f"  board: {len(by_col)} colour groups from {len(items)} solids; PCB underside at z {zb:.1f} mm", flush=True)


MB_COL = {}


def load_cache():
    if not os.path.exists(CACHE):
        build_cache()
    with open(CACHE, "rb") as f:
        data = pickle.load(f)
    if "mainboard_v1" not in data:
        add_mainboard(data)
        with open(CACHE, "wb") as f:
            pickle.dump(data, f)
    MB_COL.update(data["mainboard_v1"])
    MB_COL["HEAD_eye_cable"] = (0.15, 0.15, 0.15)
    return data


# =========================================================================== helpers
def sstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    return sstep((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)


def window(t, t0, t1, r=0.6):
    """0 -> 1 -> 0 with smooth edges of length r."""
    return ramp(t, t0, t0 + r) * (1 - ramp(t, t1 - r, t1))


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


FULL = K.tail_cable_full()
DIRS = ["up", "up-left", "left", "down-left", "down", "down-right", "right", "up-right"]


def tail_lim(psi):
    """Allowed curl fraction for bend direction psi (deg, 0 up, 90 left), interpolated between the 8 swept ones."""
    p = (psi % 360.0) / 45.0
    i = int(p) % 8
    f = p - int(p)
    return (1 - f) * K.TAIL_LIMITS[DIRS[i]] + f * K.TAIL_LIMITS[DIRS[(i + 1) % 8]]


def tail_cmd(frac, psi):
    """Curl fraction (clipped to the CAD-swept limit) in direction psi -> (d_up, d_left) cable displacements."""
    frac = min(frac, tail_lim(psi))
    d = frac * FULL
    return d * math.cos(math.radians(psi)), d * math.sin(math.radians(psi))


# =========================================================================== script (timeline)
TG, BETA, STEP_H = G.CREEP["T"], 1.0 - G.CREEP["s"], G.CREEP["h"]      # creep: 3 s cycle, duty 5/6, 20 mm step
PHASE = {lg: (BETA - G.CREEP["lift"][lg]) % 1.0 for lg in G.LEGS}          # leg lifts at gait phase lift[lg]

# assembly stages: (caption, predicate on actor key)
LEG_GROUP = {}


def _is_leg(k, groups):
    return k[:3] in ("FL_", "FR_", "RL_", "RR_") and LEG_GROUP.get(k[3:]) in groups


STAGES = [
    ("Belly tray DD-120 (3 pieces, M3)", lambda k: k.startswith("tray")),
    ("Main board rev 1 (105 x 70, single layer, THT, T40 tracks) on the tray ledges, clamp bars DD-125-01 (M3)",
     lambda k: k.startswith("mainboard") or k in ("pcb_clamp_R", "pcb_clamp_F")),
    ("Abduction stations DD-110 (end plate + 2 halves, M3; 608 seats; raised MAS MAX lettering)",
     lambda k: k.startswith(("F_station", "R_station"))),
    ("Abduction MG996R on 2 ear bars DD-113-01 (4 x M3 + nuts), 608 pair",
     lambda k: _is_leg(k, ("BODY",))),
    ("Electronics shelf DD-124-01 (2 x XL4015), HC-05, battery 2S 18650, 8 mm charging jack",
     lambda k: k in ("shelf", "battery", "hc05", "dc_jack")),
    ("Front station cap DD-111-01 clamps the ear bars", lambda k: k == "F_cap"),
    ("Shoulder pods DD-210 + hip-pitch MG996R (4 ear screws, nuts in slots), couplers, M6 bolts",
     lambda k: _is_leg(k, ("BRACKET",))),
    ("Thighs DD-220 + knee MG996R (4 ear screws), hip pivots M6 + 608",
     lambda k: _is_leg(k, ("THIGH",))),
    ("Shanks DD-230, knee cranks DD-221 + links DD-222 (parallelogram), feet",
     lambda k: _is_leg(k, ("SHANK", "CRANK", "LINK"))),
    ("Neck mount DD-310-01 + yaw SG90", lambda k: k.startswith("NECK_")),
    ("Yaw yoke DD-310-02 + pitch SG90", lambda k: k.startswith("YAW_")),
    ("Head halves DD-320-01 / -02 (3 x M3 + nuts), pivot screw, red 5 mm LED eyes D1 / D2 (cable to J6)",
     lambda k: k.startswith("HEAD_")),
    ("Tail drive cassette DD-430-01: 2 x MG90S, cable drums, PTFE eyelet + liners",
     lambda k: k.startswith("TDRV_")),
    ("Tail mount DD-410-01 + 10 segments DD-420-01..10", lambda k: k.startswith("TAIL_")),
    (None, None),   # cable threading (special stage)
    ("Servo leads with service loops to the PCB (stage 7)", lambda k: k.startswith("harness")),
    ("Rear cap DD-111-02, top cover DD-121 (2 halves, M3), dorsal ridge DD-122-01, rump fairing DD-123-01",
     lambda k: k.startswith("cover") or k in ("R_cap", "ridge", "rump")),
]
ST_T0, ST_DT, ST_DUR = 3.0, 2.0, 2.2
THREAD_DUR = 5.0


def stage_times():
    out, t = [], ST_T0
    for cap, _ in STAGES:
        d = THREAD_DUR if cap is None else ST_DUR
        out.append((t, d))
        t += (THREAD_DUR + 0.4) if cap is None else ST_DT
    return out, t + 0.4


ST_TIMES, T_ASM_END = stage_times()          # T_ASM_END ~ 35 s
T_ORBIT_END = T_ASM_END + 6.0
# locomotion
T_LOCO = T_ORBIT_END
GAITS = []                                    # (t_start, t_end)


def _gait(t0, ncyc):
    GAITS.append((t0, t0 + ncyc * TG))           # ends at phase 0: all four feet down
    return t0 + ncyc * TG


T_RISEA0, T_RISEA1 = T_LOCO + 1.0, T_LOCO + 2.5  # first rise: foot z -98.7 -> -117 (both tracks reachable there)
Z_MID = -117.0
SWAY_RST = 20.0                               # sway of the step-in cycle (wide + narrow feet both inside the limits)
T_RST0 = T_RISEA1 + 1.4                       # one creep cycle in place: feet step in to WALK x, y
T_RST1 = _gait(T_RST0, 1)
T_RISE0, T_RISE1 = T_RST1 + 1.3, T_RST1 + 3.3  # then HOME -> WALK height (+36 mm), feet planted (IK)
T_WALK0 = T_RISE1 + 1.4
T_WALK1 = _gait(T_WALK0, 6)                    # creep forward
T_TURN0 = T_WALK1 + 1.4
T_TURN1 = _gait(T_TURN0, 4)                    # turn in place
T_SIDE0 = T_TURN1 + 1.4
T_SIDE1 = _gait(T_SIDE0, 4)                    # side steps
T_BODY0 = T_SIDE1 + 0.8
T_BODY1 = T_BODY0 + 12.0                      # pitch, roll, height, yaw with feet planted
T_HEAD0 = T_BODY1 + 0.5
T_HEAD1 = T_HEAD0 + 11.0
T_TAIL0 = T_HEAD1 + 0.5
T_TAIL1 = T_TAIL0 + 11.0
T_CUT0 = T_TAIL1 + 0.5
T_CUT1 = T_CUT0 + 13.0
T_FIN0 = T_CUT1 + 0.5
T_FIN1 = _gait(T_FIN0 + 1.4, 4)
T_END = T_FIN1 + 1.5


def body_cmd(t):
    """Body twist (vx, vy mm/s, wz deg/s in the body frame) and planted-feet pose offsets (dz mm, roll, pitch, yaw deg)."""
    # creep speeds checked in gait.py (reach, joint limits, stability margin): 30 mm/s, 5 deg/s, 10 mm/s, 20 + 4
    vx = 30.0 * (ramp(t, T_WALK0 + 0.3, T_WALK0 + 2.5) - ramp(t, T_WALK1 - 3.5, T_WALK1 - 0.8))
    vx += 20.0 * (ramp(t, T_FIN0 + 1.7, T_FIN0 + 3.9) - ramp(t, T_FIN1 - 3.5, T_FIN1 - 0.8))
    wz = 5.0 * (ramp(t, T_TURN0 + 0.3, T_TURN0 + 2.5) - ramp(t, T_TURN1 - 3.5, T_TURN1 - 0.8))
    wz += 4.0 * (ramp(t, T_FIN0 + 1.7, T_FIN0 + 3.9) - ramp(t, T_FIN1 - 3.5, T_FIN1 - 0.8))
    m = (T_SIDE0 + T_SIDE1) / 2
    vy = 10.0 * (ramp(t, T_SIDE0 + 0.3, T_SIDE0 + 2.0) - ramp(t, m - 1.7, m - 0.2))
    vy -= 10.0 * (ramp(t, m + 0.2, m + 1.7) - ramp(t, T_SIDE1 - 2.5, T_SIDE1 - 0.8))
    # planted feet: pitch 0-3 s, roll 3-6, height 6-9, yaw 9-12
    tb = t - T_BODY0
    w = lambda a, b: window(tb, a, b, 0.5)
    pitch = 8.0 * math.sin(2 * math.pi * (tb - 0.0) / 3.0) * w(0, 3)
    roll = 7.0 * math.sin(2 * math.pi * (tb - 3.0) / 3.0) * w(3, 6)
    dz = -16.0 * window(tb, 6.0, 9.0, 1.2)
    yaw = 10.0 * math.sin(2 * math.pi * (tb - 9.0) / 3.0) * w(9, 12)
    return vx, vy, wz, dz, roll, pitch, yaw


def head_cmd(t):
    th = t - T_HEAD0
    yaw = pitch = 0.0
    if 0 <= th <= 11.0:
        yaw = 45.0 * math.sin(2 * math.pi * th / 3.0) * window(th, 0, 3.2, 0.5)
        pitch = (25.0 if math.sin(2 * math.pi * (th - 3.0) / 3.0) > 0 else 30.0) * \
            math.sin(2 * math.pi * (th - 3.0) / 3.0) * window(th, 3.0, 6.2, 0.5)
        a = 2 * math.pi * (th - 6.5) / 2.25
        e = window(th, 6.5, 11.0, 0.6)
        yaw += 38.0 * math.cos(a) * e
        pitch += 20.0 * math.sin(a) * e
    # gentle look into the turn / while walking
    yaw += 20.0 * window(t, T_TURN0 + 0.5, T_TURN1 - 1.0, 1.0)  # look into the turn
    yaw += 25.0 * math.sin(2 * math.pi * (t - T_FIN0) / 4.0) * window(t, T_FIN0 + 1.0, T_FIN1, 1.0)
    return max(-45, min(45, yaw)), max(-30, min(25, pitch))


def tail_state(t):
    """(frac, psi) of the tail curl."""
    for a, b, w0 in ((T_TAIL0, T_TAIL1, 0), (T_CUT0, T_CUT1, 1)):
        tt = t - a
        if 0 <= tt <= b - a:
            if w0 == 0:   # whole robot: up, down, left, right, then a full circle
                seq = [(0.0, 1.5, 0), (1.5, 3.0, 180), (3.0, 4.5, 90), (4.5, 6.0, 270)]
                for s0, s1, psi in seq:
                    if s0 <= tt < s1:
                        return window(tt, s0, s1, 0.6), psi
                if tt >= 6.0:
                    return 1.0 * window(tt, 6.0, b - a, 0.8), (tt - 6.5) / 4.0 * 360.0
                return 0.0, 0.0
            seq = [(0.0, 3.0, 0), (3.0, 6.0, 180), (6.0, 8.5, 90), (8.5, 11.0, 270)]
            for s0, s1, psi in seq:
                if s0 <= tt < s1:
                    return window(tt, s0, s1, 0.9), psi
            return 0.0, 0.0
    # tail sway while walking
    sw = window(t, T_WALK0 + 0.5, T_WALK1, 1.0) + window(t, T_FIN0 + 1.4, T_FIN1, 1.0)
    s = math.sin(2 * math.pi * (t - T_WALK0) / (2 * TG))
    up = 0.3 * window(t, T_TURN0, T_SIDE1, 1.0)
    if sw > 1e-4:
        return 0.3 * abs(s) * sw + 0.0, 90.0 if s > 0 else 270.0
    return up, 0.0


def eye_level(t):
    """Eye LED PWM 0..1 as in the firmware updateEyes(): off during assembly, power-on blink, idle 60, walking 230."""
    if t < T_ASM_END + 0.6:
        return 0.0
    tp = t - T_ASM_END - 0.6
    if tp < 1.2:                                                   # power-on: two blinks
        return 1.0 if (tp % 0.6) < 0.3 else 0.0
    walk = max([window(t, a - 0.3, b + 0.3, 0.4) for a, b in GAITS] + [0.0])
    return (60 + (230 - 60) * walk) / 255.0


def captions(t):
    if t < ST_T0:
        return "DragonDog - assembly", "Exploded parts (stage 9, rev K) + main board rev 1: 12 x MG996R, 2 x SG90, 2 x MG90S, 16 x 608, 2 red LED eyes"
    for si, ((cap, _), (a, d)) in enumerate(zip(STAGES, ST_TIMES)):
        nxt = ST_TIMES[si + 1][0] if si + 1 < len(ST_TIMES) else T_ASM_END
        if a <= t < nxt:
            if cap is None:
                return "DragonDog - assembly", ("Threading the 4 tail cables (drawn 2x thick): drum knot, 200 deg in the groove, "
                                                "PTFE liner, 10 segments, tip knot")
            return "DragonDog - assembly", cap
    if t < T_ORBIT_END:
        if t > T_ASM_END + 0.6:
            return "DragonDog - power on", "Eyes blink twice, then idle glow (PWM 60/255 on D5 / D6); bright (230) while walking"
        return "DragonDog - assembled", "HOME pose (0, 40, -80) deg; body 280 x 105 mm; all joints M3 screws + nuts"
    if t < T_RISEA0:
        return "Locomotion", "Standing at HOME (0, 40, -80): CAD reference pose, not a walking pose at 2.98 kg"
    if t < T_RST0 - 1.2:
        return "Locomotion - stand up", "Body rises 18 mm, feet planted (IK)"
    if t < T_RISE0:
        return "Locomotion - stance", "One creep cycle in place: each foot steps in 66 mm to the WALK track (106 mm)"
    if t < T_WALK0:
        return "Locomotion - stand up", ("Body rises another 18 mm, feet planted: WALK stance (-26, 34, -66), "
                                         "creep peaks 48-57 % of MG996R stall at 6 V")
    if t < T_WALK1:
        return "Locomotion - creep walk", ("Statically stable creep RL-FL-RR-FR, one leg up, 3 s cycle, 30 mm/s; "
                                           "body sways 24 mm (stability margin >= 25 mm)")
    if t < T_TURN1:
        return "Locomotion - turning", "Creep turn in place, 5 deg/s (stability margin >= 16 mm)"
    if t < T_SIDE1:
        return "Locomotion - side steps", "Creep sideways left, then right, 10 mm/s: abduction joints theta1"
    if t < T_BODY1:
        tb = t - T_BODY0
        sub = ["Body pitch +/-8 deg", "Body roll +/-7 deg", "Body height -16 mm (crouch)", "Body yaw +/-10 deg"]
        return "Body pose, feet planted", sub[min(3, int(tb // 3))]
    if t < T_HEAD1:
        return "Head (2 x SG90)", "Yaw +/-45 deg, pitch -30 / +25 deg, then look-around circle"
    if t < T_TAIL1:
        return "Tail (2 cables pairs, 2 x MG90S)", "Curl up, down, left, right, then sweep round (limited per direction)"
    if t < T_CUT1:
        return "Tail drive - cutaway", "Cover removed, tail translucent: each drum takes in one cable, pays out its partner"
    return "DragonDog", "Creep walk 20 mm/s + 4 deg/s with head and tail - stage 9 (rev K) CAD"


# =========================================================================== exploded offsets
def explode_offset(key):
    import exploded as EX
    BODY_OFF = {"tray": (0, 0, -40), "pcb_clamp_R": (0, 0, 75), "pcb_clamp_F": (0, 0, 75), "mainboard": (0, 0, 45), "shelf": (0, 0, 95),
                "cover": (0, 0, 190), "ridge": (0, 0, 260), "F_station": (110, 0, 20), "R_station": (-110, 0, 20),
                "F_cap": (110, 0, 120), "R_cap": (-110, 0, 120), "rump": (-150, 0, 170)}
    if key in BODY_OFF:
        return np.array(BODY_OFF[key], float)
    for base in ("F_station", "R_station", "tray", "cover", "mainboard"):                 # lettering, split-joint screws
        if key.startswith(base + "_"):
            return np.array(BODY_OFF[base], float)
    if key in ("battery", "hc05", "dc_jack"):
        return np.array((0, 0, 70), float)
    if key.startswith("harness"):
        return np.array((0, 0, 120), float)
    if key[:3] in ("FL_", "FR_", "RL_", "RR_"):
        sx, sy = K.LEGS[key[:2]]
        k = key[3:]
        g = LEG_GROUP[k]
        po = np.array(EX.LEG_PART_OFF.get(k, (0, 0, 0)), float) * 0.8
        po = po * np.array([sx, sy, 1.0])
        if g == "BODY":
            return np.array([sx * 70.0, sy * 40.0, 110.0]) + po
        goff = {"BRACKET": 40, "THIGH": 95, "SHANK": 150, "CRANK": 125, "LINK": 175}[g]
        return np.array([sx * 40.0, sy * (60.0 + goff), -30.0]) + po
    if key.split("_", 1)[0] in ("NECK", "YAW", "HEAD"):
        k = key.split("_", 1)[1]
        return np.array([120.0, 0, 110.0]) + np.array(EX.HEAD_OFF.get(k, (0, 0, 0)), float) * 0.9
    if key.startswith("TAIL_"):
        k = key[5:]
        i = int(k[3:]) if k.startswith("seg") else 0
        return np.array([-130.0 - 18.0 * i, 0, 0])
    if key.startswith("TDRV_"):
        k = "tail_" + key[5:]
        return np.array([-60.0, 0, 170.0]) + np.array(EX.DRIVE_OFF.get(k, (0, 0, 0)), float) * 0.9
    return np.zeros(3)


# =========================================================================== state generation (deterministic)
class Sim:
    def __init__(self, data):
        import release as RL
        self.d = data
        self.RL = RL
        for g, dd in data["G0"][1].items():
            for k in dd:
                LEG_GROUP[k] = g
        self.n = int(round(T_END * FPS)) + 1
        self.times = np.arange(self.n) / FPS
        # nominal feet (body frame) and ground height
        self.N_home = {lg: np.array(K.fk(lg, *P.HOME)) for lg in K.LEGS}
        self.N_stand = {lg: np.array(v) for lg, v in G.nominal().items()}          # WALK stance (gait.py)
        self.N = self.N_home
        self.keys0 = list(self.parts(P.HOME, {lg: P.HOME for lg in K.LEGS}, (0, 0), (0.0, 0.0), 0, 0).keys())
        # body origin height: lowest foot mesh point at HOME
        zmin = 1e9
        mats = self.parts(P.HOME, {lg: P.HOME for lg in K.LEGS}, (0, 0), (0.0, 0.0), 0, 0)
        for k, px in mats.items():
            if k.endswith("_foot"):
                v = data["meshes"][px.mid][0]
                z = (px.M[:3, :3] @ v.T.astype(float) + px.M[:3, 3:4])[2]
                zmin = min(zmin, z.min())
        self.h0 = -zmin
        self.foot_z = self.h0 + self.N_home["FL"][2]                   # foot-centre height above the ground
        self.h_stand = self.foot_z - self.N_stand["FL"][2]
        self._body_poses()
        self.clamped = 0
        self.max_err = 0.0

    # ---- part matrices for a pose
    def parts(self, _home, ang, head, tail_d, rho_ud, rho_lr):
        import legs
        import head_tail as H
        import tail as T
        d, RL = self.d, self.RL
        out = dict(d["body"])
        for lg, (sx, sy) in K.LEGS.items():
            for g, dd in legs.pose_leg(d["G0"][sx], *ang[lg]).items():
                for k, v in dd.items():
                    out[f"{lg}_{k}"] = RL.place(v, sx, sy)
        for g, dd in H.pose_head(d["HG"], *head).items():
            for k, v in dd.items():
                out[f"{g}_{k}"] = v
        th, psi = K.tail_joint_angles(*tail_d)
        for k, v in T.pose_tail(d["TL"], th, psi).items():
            out["TAIL_" + k[5:]] = v
        cu = d["routes"]["up"]["centre"]
        cl = d["routes"]["left"]["centre"]
        for k, v in d["DRIVE"].items():
            if k in ("tail_drum_UD", "tail_horn_UD"):
                v = v.rotate((cu[0], cu[1], 0), (cu[0], cu[1], 1), rho_ud)
            if k in ("tail_drum_LR", "tail_horn_LR"):
                v = v.rotate((cl[0], cl[1], 0), (cl[0], cl[1], 1), rho_lr)
            out["TDRV_" + k[5:]] = v
        return out

    # ---- body trajectory
    def _body_poses(self):
        n = self.n
        self.pose = np.zeros((n, 6))     # x, y, z, roll, pitch, yaw (deg)
        x = y = yaw = 0.0
        dt = 1.0 / FPS
        for i, t in enumerate(self.times):
            vx, vy, wz, dz, roll, pitch, yt = body_cmd(t)
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            x += (c * vx - s * vy) * dt
            y += (s * vx + c * vy) * dt
            yaw += wz * dt
            h_mid = self.foot_z - Z_MID
            h = self.h0 + (h_mid - self.h0) * ramp(t, T_RISEA0, T_RISEA1) + (self.h_stand - h_mid) * ramp(t, T_RISE0, T_RISE1)
            self.pose[i] = (x, y, h + dz, roll, pitch, yaw + yt)

    def sway(self, t):
        """Lateral body shift of the creep (gait.sway), faded in before / out after each gait."""
        for g0, g1 in GAITS:
            if g0 - 1.3 <= t <= g1 + 1.3:
                ph = min(max((t - g0) / TG, 0.0), (g1 - g0) / TG) % 1.0 if t < g1 else 0.999999
                env = ramp(t, g0 - 1.2, g0 - 0.05) * (1 - ramp(t, g1 + 0.05, g1 + 1.2))
                return env * G.sway(ph) * (SWAY_RST / G.CREEP["sway"] if g0 == T_RST0 else 1.0)
        return 0.0

    def W(self, i, with_sway=True):
        i = min(max(i, 0), self.n - 1)
        x, y, z, roll, pitch, yaw = self.pose[i][:6]
        m = np.eye(4)
        m[:3, :3] = rz(math.radians(yaw)) @ ry(math.radians(-pitch)) @ rx(math.radians(roll))
        m[:3, 3] = (x, y, z)
        if with_sway:
            m[:3, 3] += m[:3, :3] @ np.array([0.0, self.sway(self.times[i]), 0.0])
        return m

    def nominal(self, t):
        if t < T_RST0:
            return self.N_home
        if t < T_RISE0:          # WALK x, y at the intermediate height (the body rises afterwards)
            return {lg: np.array([v[0], v[1], Z_MID]) for lg, v in self.N_stand.items()}
        return self.N_stand

    def neutral_world(self, lg, t):
        i = int(round(t * FPS))
        w = self.W(i, with_sway=False)
        N = self.nominal(t)
        p = w[:3, :3] @ N[lg] + w[:3, 3]
        p[2] = self.foot_z
        return p

    # ---- per-frame states (sequential: feet remember where they are)
    def states(self):
        feet = {lg: self.neutral_world(lg, 0.0) for lg in K.LEGS}
        swing = {lg: None for lg in K.LEGS}
        ang = {lg: P.HOME for lg in K.LEGS}
        for i, t in enumerate(self.times):
            g = next(((a, b) for a, b in GAITS if a <= t < b), None)
            for lg in K.LEGS:
                if g is not None:
                    ph = ((t - g[0]) / TG + PHASE[lg]) % 1.0
                    if ph >= BETA:
                        if swing[lg] is None:
                            t_lo = t - (ph - BETA) * TG
                            t_td = t_lo + (1 - BETA) * TG
                            swing[lg] = (t_lo, t_td, feet[lg].copy(), self.neutral_world(lg, t_td + BETA * TG / 2))
                        t_lo, t_td, S, E = swing[lg]
                        s = min(1.0, (t - t_lo) / (t_td - t_lo))
                        p = S + (E - S) * G.cyc(s)                      # gait.py swing: cycloid + cosine lift
                        p[2] = S[2] + (E[2] - S[2]) * G.cyc(s) + STEP_H * (1 - math.cos(2 * math.pi * s)) / 2
                        cur = p
                    else:
                        if swing[lg] is not None:
                            feet[lg] = swing[lg][3]
                            swing[lg] = None
                        cur = feet[lg]
                else:
                    if swing[lg] is not None:
                        feet[lg] = swing[lg][3]
                        swing[lg] = None
                    cur = feet[lg]
                w = self.W(i)
                pb = w[:3, :3].T @ (cur - w[:3, 3])
                try:
                    a = K.ik(lg, *pb)
                except ValueError:
                    a = ang[lg]
                    self.clamped += 1
                lim = [K.LIMITS[j] for j in ("theta1", "theta2", "theta3")]
                ac = tuple(min(hi, max(lo, v)) for v, (lo, hi) in zip(a, lim))
                if any(abs(u - v) > 1e-6 for u, v in zip(a, ac)):
                    self.clamped += 1
                    fb = np.array(K.fk(lg, *ac))
                    self.max_err = max(self.max_err, float(np.linalg.norm(fb - pb)))
                ang[lg] = ac
            frac, psi = tail_state(t)
            du, dl = tail_cmd(frac, psi)
            yield i, t, dict(ang), head_cmd(t), (du, dl), self.W(i)


# =========================================================================== cables (polyline per frame)
def cable_points(routes, k, tail_d, rho, frac=1.0):
    import tail as T
    r = routes[k]
    th, psi = K.tail_joint_angles(*tail_d)
    (cx, cy), zg, side = r["centre"], r["z_groove"], r["side"]
    anc = r["anchor_deg"] + rho
    wrap = side * (r["tangent_deg"] - anc)
    pts = []
    a = math.radians(anc)
    pts.append((cx + T.ANCHOR_R * math.cos(a), cy + T.ANCHOR_R * math.sin(a), r["top"] + 0.6))
    pts.append((cx + T.ANCHOR_R * math.cos(a), cy + T.ANCHOR_R * math.sin(a), zg))
    for j in range(0, 41):
        b = math.radians(anc + side * wrap * j / 40)
        pts.append((cx + T.R_CAB * math.cos(b), cy + T.R_CAB * math.sin(b), zg))
    path, _ = T.cable_path(k, th, psi)
    pts += [(p.x, p.y, p.z) for p in path[1:]]
    pts = np.array(pts)
    if frac < 1.0:
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        L = cum[-1] * max(frac, 1e-3)
        j = int(np.searchsorted(cum, L))
        j = max(1, min(j, len(pts) - 1))
        f = (L - cum[j - 1]) / max(seg[j - 1], 1e-9)
        pts = np.vstack([pts[:j], pts[j - 1] + (pts[j] - pts[j - 1]) * f])
    return pts


def drum_rot(tail_d, routes):
    import tail as T
    du, dl = tail_d
    # positive take-in of a cable with wrap sense `side` turns the drum by -side * take-in / R
    r_ud = -routes["up"]["side"] * math.degrees(du / T.R_CAB)
    r_lr = -routes["left"]["side"] * math.degrees(dl / T.R_CAB)
    return r_ud, r_lr


# =========================================================================== camera
def lerp(a, b, f):
    return np.array(a, float) + (np.array(b, float) - np.array(a, float)) * f


def camera(t, body_xyz, yaw_deg, yaw_at=lambda t: 0.0):
    """(focal point, azimuth deg, elevation deg, distance) - azimuth measured in the world frame."""
    bx = np.array(body_xyz, float)
    if t < T_ASM_END:
        f = t / T_ASM_END
        az = 215.0 + 70.0 * f
        el = 28.0 - 6.0 * f
        dist = 1750.0 - 550.0 * sstep(f)
        fp = np.array([-20.0, 0, 110.0]) * (1 - f) + np.array([-20.0, 0, 30.0]) * f
        th = [a for (c, _), (a, d) in zip(STAGES, ST_TIMES) if c is None][0]
        w = window(t, th - 0.3, th + THREAD_DUR + 0.3, 0.8)
        fp = lerp(fp, (-215.0, 0, 45.0), w)
        az = az * (1 - w) + 115.0 * w
        el = el * (1 - w) + 50.0 * w
        dist = dist * (1 - w) + 680.0 * w
        bs = ST_TIMES[1][0]                                    # main board stage: close-up on the tray
        w = window(t, bs - 0.7, bs + ST_DUR + 0.9, 0.8)
        fp = lerp(fp, (0.0, 0, 18.0), w)
        az = az * (1 - w) + 250.0 * w
        el = el * (1 - w) + 66.0 * w
        dist = dist * (1 - w) + 620.0 * w
        return fp + bx, az, el, dist
    if t < T_ORBIT_END:
        f = (t - T_ASM_END) / (T_ORBIT_END - T_ASM_END)
        fp, az, el, dist = np.array([-20.0, 0, 40.0]) + bx, 285.0 + 75.0 * sstep(f), 22.0, 1150.0
        w = window(t, T_ASM_END + 0.1, T_ORBIT_END - 1.0, 0.9)     # power on: close-up of the eyes
        return lerp(fp, bx + np.array([185.0, 0, 120.0]), w), az * (1 - w) + 385.0 * w, el * (1 - w) + 6.0 * w, \
            dist * (1 - w) + 520.0 * w
    fp = bx + np.array([0, 0, -20.0])
    y0 = yaw_at(T_TURN0)
    if t < T_TURN1 - 0.5:                       # walk + turn: world-fixed view from the front-left
        return fp, 65.0 + y0, 22.0 + 8.0 * window(t, T_TURN0 - 0.5, T_TURN1, 1.5), 1050.0
    if t < T_BODY0 - 0.5:                       # side steps: more frontal
        w = ramp(t, T_TURN1 - 0.5, T_TURN1 + 1.5)
        return fp, (65.0 + y0) * (1 - w) + (yaw_deg + 25.0) * w, 22.0, 1050.0
    if t < T_HEAD0 - 0.5:                       # body poses: 3/4 front-left
        w = ramp(t, T_BODY0 - 0.5, T_BODY0 + 1.0)
        return fp, (yaw_deg + 25.0) * (1 - w) + (yaw_deg + 55.0) * w, 18.0, 1050.0 * (1 - w) + 900.0 * w
    R = rz(math.radians(yaw_deg))
    if t < T_TAIL0 - 0.5:                       # head close-up
        w = ramp(t, T_HEAD0 - 0.5, T_HEAD0 + 1.0)
        hp = bx + R @ np.array([170.0, 0, 70.0])
        return lerp(fp, hp, w), yaw_deg + 55.0 - 20.0 * w, 18.0 - 6.0 * w, 900 * (1 - w) + 600 * w
    if t < T_CUT0 - 0.4:                        # tail, whole robot from the rear-left quarter
        w = ramp(t, T_TAIL0 - 0.5, T_TAIL0 + 1.0)
        hp = bx + R @ np.array([170.0, 0, 70.0])
        tp = bx + R @ np.array([-170.0, 0, 40.0])
        return lerp(hp, tp, w), (yaw_deg + 35.0) * (1 - w) + (yaw_deg + 115.0) * w, 12 + 10 * w, 600 * (1 - w) + 1000 * w
    if t < T_FIN0:                              # cutaway close-up on the drums
        w = ramp(t, T_CUT0 - 0.4, T_CUT0 + 1.2)
        tp = bx + R @ np.array([-170.0, 0, 40.0])
        cp = bx + R @ np.array([-200.0, 0, 50.0])
        az = (yaw_deg + 115.0) * (1 - w) + (yaw_deg + 115.0 + 20 * math.sin((t - T_CUT0) / 3.0)) * w
        return lerp(tp, cp, w), az, 22.0 * (1 - w) + 50.0 * w, 1000 * (1 - w) + 540 * w
    w = ramp(t, T_FIN0, T_FIN0 + 1.8)
    cp = bx + R @ np.array([-200.0, 0, 50.0])
    return lerp(cp, fp, w), (yaw_deg + 115.0) * (1 - w) + (yaw_deg + 60.0) * w, 50.0 * (1 - w) + 20.0 * w, \
        540 * (1 - w) + 1100 * w


# =========================================================================== renderer
CUT_HIDE = ("R_cap", "rump", "cover", "ridge")


class Renderer:
    def __init__(self, data):
        import vtk
        import release as RL
        from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
        self.vtk = vtk
        self.d = data
        self.RL = RL
        self.ren = vtk.vtkRenderer()
        self.ren.GradientBackgroundOn()
        self.ren.SetBackground(0.80, 0.84, 0.88)
        self.ren.SetBackground2(0.98, 0.98, 0.99)
        self.win = vtk.vtkRenderWindow()
        self.win.SetOffScreenRendering(1)
        self.win.SetSize(RW, RH)
        self.win.SetAlphaBitPlanes(1)
        self.win.SetMultiSamples(0)
        self.win.AddRenderer(self.ren)
        self.ren.SetMaximumNumberOfPeels(12)
        self.ren.SetOcclusionRatio(0.1)
        lk = vtk.vtkLightKit()
        lk.SetKeyLightIntensity(0.95)
        lk.AddLightsToRenderer(self.ren)
        # meshes -> shared polydata
        self.pd, self.ed = [], []
        for v, tri in data["meshes"]:
            pts = vtk.vtkPoints()
            pts.SetData(numpy_to_vtk(v.astype(np.float64), deep=True))
            cells = np.hstack([np.full((len(tri), 1), 3, np.int64), tri.astype(np.int64)]).ravel()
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
            nm.Update()
            self.pd.append(nm.GetOutput())
            fe = vtk.vtkFeatureEdges()
            fe.SetInputData(pd)
            fe.BoundaryEdgesOff()
            fe.NonManifoldEdgesOff()
            fe.ManifoldEdgesOff()
            fe.FeatureEdgesOn()
            fe.SetFeatureAngle(40)
            fe.Update()
            self.ed.append(fe.GetOutput())
        self.actors = {}
        # ground: plane + 100 mm grid
        self.ground = []
        pl = vtk.vtkPlaneSource()
        pl.SetOrigin(-4000, -4000, 0)
        pl.SetPoint1(4000, -4000, 0)
        pl.SetPoint2(-4000, 4000, 0)
        gm = vtk.vtkPolyDataMapper()
        gm.SetInputConnection(pl.GetOutputPort())
        ga = vtk.vtkActor()
        ga.SetMapper(gm)
        ga.GetProperty().SetColor(0.86, 0.87, 0.85)
        ga.GetProperty().SetAmbient(0.35)
        ga.GetProperty().SetDiffuse(0.7)
        ga.GetProperty().SetSpecular(0.0)
        self.ren.AddActor(ga)
        lines = vtk.vtkAppendPolyData()
        for i in range(-40, 41):
            for a, b in (((i * 100, -4000, 0.3), (i * 100, 4000, 0.3)), ((-4000, i * 100, 0.3), (4000, i * 100, 0.3))):
                ls = vtk.vtkLineSource()
                ls.SetPoint1(*a)
                ls.SetPoint2(*b)
                lines.AddInputConnection(ls.GetOutputPort())
        lm = vtk.vtkPolyDataMapper()
        lm.SetInputConnection(lines.GetOutputPort())
        la = vtk.vtkActor()
        la.SetMapper(lm)
        la.GetProperty().SetColor(0.62, 0.64, 0.66)
        la.GetProperty().SetLineWidth(1.5)
        self.ren.AddActor(la)
        self.ground = [ga, la]
        # cables
        self.cab = {}
        for k in ("up", "down", "left", "right"):
            pd = vtk.vtkPolyData()
            tube = vtk.vtkTubeFilter()
            tube.SetInputData(pd)
            tube.SetRadius(0.8)
            tube.SetNumberOfSides(10)
            tube.CappingOn()
            mp = vtk.vtkPolyDataMapper()
            mp.SetInputConnection(tube.GetOutputPort())
            ac = vtk.vtkActor()
            ac.SetMapper(mp)
            ac.GetProperty().SetColor(*RL.CABLE)
            ac.GetProperty().SetSpecular(0.3)
            self.ren.AddActor(ac)
            self.cab[k] = (pd, tube, ac)
        # captions
        self.title = vtk.vtkTextActor()
        tp = self.title.GetTextProperty()
        tp.SetFontSize(int(RH * 0.040))
        tp.SetBold(1)
        tp.SetColor(0.12, 0.14, 0.18)
        self.title.SetDisplayPosition(int(RW * 0.025), int(RH * 0.925))
        self.sub = vtk.vtkTextActor()
        sp = self.sub.GetTextProperty()
        sp.SetFontSize(int(RH * 0.026))
        sp.SetColor(0.15, 0.17, 0.2)
        self.sub.SetDisplayPosition(int(RW * 0.025), int(RH * 0.03))
        self.tag = vtk.vtkTextActor()
        gp = self.tag.GetTextProperty()
        gp.SetFontSize(int(RH * 0.022))
        gp.SetColor(0.85, 0.42, 0.05)
        gp.SetBold(1)
        gp.SetJustificationToRight()
        self.tag.SetDisplayPosition(int(RW * 0.975), int(RH * 0.945))
        self.tag.SetInput("DRAGONDOG  stage 9 / rev K  +  main board rev 1")
        self.info = vtk.vtkTextActor()
        ip = self.info.GetTextProperty()
        ip.SetFontSize(int(RH * 0.022))
        ip.SetColor(0.2, 0.22, 0.26)
        ip.SetFontFamilyToCourier()
        ip.SetJustificationToRight()
        ip.SetVerticalJustificationToTop()
        self.info.SetDisplayPosition(int(RW * 0.975), int(RH * 0.90))
        for a in (self.title, self.sub, self.tag, self.info):
            self.ren.AddViewProp(a)
        self.w2i = vtk.vtkWindowToImageFilter()
        self.w2i.SetInput(self.win)
        self.w2i.SetInputBufferTypeToRGB()
        self.w2i.ReadFrontBufferOff()

    def actor(self, key, mid):
        if key in self.actors:
            return self.actors[key]
        vtk, RL = self.vtk, self.RL
        mp = vtk.vtkPolyDataMapper()
        mp.SetInputData(self.pd[mid])
        ac = vtk.vtkActor()
        ac.SetMapper(mp)
        col = MB_COL.get(key) or ((0.55, 0.04, 0.03) if "eye_led" in key else RL.colour_of(key))
        pr = ac.GetProperty()
        pr.SetColor(*col)
        pr.SetDiffuse(0.85)
        pr.SetAmbient(0.18)
        pr.SetSpecular(0.35 if col in (RL.METAL, RL.BRASS) else 0.18)
        pr.SetSpecularPower(40)
        em = vtk.vtkPolyDataMapper()
        em.SetInputData(self.ed[mid])
        em.ScalarVisibilityOff()
        ea = vtk.vtkActor()
        ea.SetMapper(em)
        ea.GetProperty().SetColor(0.05, 0.06, 0.06)
        ea.GetProperty().SetLineWidth(1.3)
        ea.GetProperty().SetOpacity(0.5)
        self.ren.AddActor(ac)
        self.ren.AddActor(ea)
        m = vtk.vtkMatrix4x4()
        ac.SetUserMatrix(m)
        ea.SetUserMatrix(m)
        self.actors[key] = (ac, ea, m)
        return self.actors[key]

    def frame(self, st):
        vtk = self.vtk
        t = st["t"]
        Wb = st["W"]
        trans = st["translucent"]
        for key, (px, off, vis) in st["parts"].items():
            ac, ea, m = self.actor(key, px.mid)
            M = Wb @ px.M
            if off is not None:
                M = trans_mat(off) @ M
            for r in range(4):
                for c in range(4):
                    m.SetElement(r, c, M[r, c])
            m.Modified()
            ac.SetVisibility(int(vis > 0.02))
            if "eye_led" in key:                                   # LED glow = firmware PWM level
                e = st["eye"]
                pr = ac.GetProperty()
                pr.SetColor(0.55 + 0.45 * e, 0.04 + 0.30 * e * e, 0.03 + 0.25 * e * e)
                pr.SetAmbientColor(1.0, 0.15, 0.08)
                pr.SetAmbient(0.18 + 0.82 * e)
                pr.SetDiffuse(0.85 - 0.35 * e)
            op = 0.28 if (trans and (key.startswith("TAIL_"))) else 1.0
            op = min(op, float(vis))
            ac.GetProperty().SetOpacity(op)
            ea.SetVisibility(int(vis > 0.02 and op >= 1.0))
        self.ren.SetUseDepthPeeling(1 if (trans or st.get("peel")) else 0)     # peel: translucent effects (fire sim)
        for k, (pd, tube, ac) in self.cab.items():
            pts = st["cables"].get(k)
            if pts is None or len(pts) < 2:
                ac.SetVisibility(0)
                continue
            pw = (Wb[:3, :3] @ pts.T).T + Wb[:3, 3]
            vp = vtk.vtkPoints()
            for p in pw:
                vp.InsertNextPoint(*p)
            ln = vtk.vtkCellArray()
            ln.InsertNextCell(len(pw))
            for i in range(len(pw)):
                ln.InsertCellPoint(i)
            pd.SetPoints(vp)
            pd.SetLines(ln)
            pd.Modified()
            ac.SetVisibility(1)
        for a in self.ground:
            a.SetVisibility(st["ground"])
        fp, az, el, dist = st["cam"]
        cam = self.ren.GetActiveCamera()
        a, e = math.radians(az), math.radians(el)
        pos = np.array(fp) + dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        cam.SetFocalPoint(*fp)
        cam.SetPosition(*pos)
        cam.SetViewUp(0, 0, 1)
        cam.SetViewAngle(30)
        self.ren.ResetCameraClippingRange()
        self.title.SetInput(st["cap"][0])
        self.sub.SetInput(st["cap"][1])
        self.info.SetInput(st["info"])
        self.win.Render()
        self.w2i.Modified()
        self.w2i.Update()
        from vtk.util.numpy_support import vtk_to_numpy
        img = self.w2i.GetOutput()
        arr = vtk_to_numpy(img.GetPointData().GetScalars()).reshape(RH, RW, -1)[::-1, :, :3]
        return np.ascontiguousarray(arr)


# =========================================================================== frame states
def frame_states(data, frames=None):
    sim = Sim(data)
    routes = data["routes"]
    thread = [(a, d) for (c, _), (a, d) in zip(STAGES, ST_TIMES) if c is None][0]
    stage_of = {}
    keys = sim.keys0
    for key in keys:
        for si, (cap, pred) in enumerate(STAGES):
            if pred is not None and pred(key):
                stage_of[key] = si
                break
    # stagger inside each stage
    order = {}
    for si in range(len(STAGES)):
        ks = [k for k in keys if stage_of.get(k) == si]
        for j, k in enumerate(ks):
            order[k] = (j, len(ks))
    offs = {k: explode_offset(k) for k in keys}
    want = None if frames is None else set(frames)
    for i, t, ang, head, tail_d, W in sim.states():
        if want is not None and i not in want:
            continue
        rho = drum_rot(tail_d, routes)
        mats = sim.parts(None, ang, head, tail_d, *rho)
        asm = t < T_ASM_END
        parts = {}
        for k, px in mats.items():
            off, vis = None, 1
            if asm:
                si = stage_of.get(k, 0)
                a, d = ST_TIMES[si]
                j, n = order.get(k, (0, 1))
                delay = min(0.06, 0.9 / max(n, 1)) * j if n > 1 else 0.0
                f = sstep((t - a - delay) / max(d - delay - 0.3, 0.4))
                off = offs[k] * (1.0 - f)
                if si > 1:                                         # board close-up: later parts fade out
                    vis = 1.0 - window(t, ST_TIMES[1][0] - 0.5, ST_TIMES[1][0] + ST_DUR + 0.7, 0.6)
            vis = 0 if (T_CUT0 - 0.6 <= t < T_FIN0 - 0.2 and k in CUT_HIDE) else (vis if asm else 1)
            parts[k] = (px, off, vis)
        cab = {}
        if t >= thread[0]:
            for ci, k in enumerate(("up", "down", "left", "right")):
                f = 1.0 if t >= thread[0] + thread[1] else sstep((t - thread[0] - ci * 0.9) / 1.8)
                if f > 0:
                    cab[k] = cable_points(routes, k, tail_d, rho[0] if k in ("up", "down") else rho[1], f)
        translucent = (thread[0] - 0.2 <= t < thread[0] + thread[1] + 0.3) or (T_CUT0 - 0.6 <= t < T_FIN0 - 0.2) or \
            any(0.0 < v[2] < 1.0 for v in parts.values())
        fp, az, el, dist = camera(t, W[:3, 3], sim.pose[i][5], lambda tt: sim.pose[min(int(round(tt * FPS)), sim.n - 1)][5])
        th1 = "  ".join(f"{lg} {a[0]:+3.0f}/{a[1]:+3.0f}/{a[2]:+4.0f}" for lg, a in ang.items())
        info = (f"t {t:5.1f} s   head yaw {head[0]:+3.0f} pitch {head[1]:+3.0f} deg\n"
                f"tail cables up {tail_d[0]:+5.1f} left {tail_d[1]:+5.1f} mm, drums {rho[0]:+4.0f}/{rho[1]:+4.0f} deg\n"
                f"legs th1/th2/th3: {th1}")
        if asm:
            info = f"t {t:5.1f} s"
        yield i, {"t": t, "W": W, "parts": parts, "cables": cab, "translucent": translucent,
                  "ground": 0 if asm or t < T_ASM_END else 1, "cam": (fp, az, el, dist), "cap": captions(t), "eye": eye_level(t),
                  "info": info}, sim


# =========================================================================== main
def render_range(i0, i1, path):
    data = load_cache()
    R = Renderer(data)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-", "-vf", f"scale={OW}:{OH}:flags=lanczos",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", path],
                          stdin=subprocess.PIPE)
    t0 = time.time()
    sim = None
    for i, st, sim in frame_states(data, range(i0, i1)):
        ff.stdin.write(R.frame(st).tobytes())
        if (i - i0) % 60 == 0:
            print(f"[{i0}-{i1}] frame {i} ({(time.time() - t0) / max(i - i0 + 1, 1):.2f} s/frame)", flush=True)
    ff.stdin.close()
    ff.wait()
    if sim is not None:
        print(f"[{i0}-{i1}] done; IK clamp events {sim.clamped}, max foot error from clamping {sim.max_err:.1f} mm")


def main():
    os.makedirs(VOUT, exist_ok=True)
    if "--cache" in sys.argv:
        build_cache()
        return
    if "--preview" in sys.argv:
        ts = [float(a) for a in sys.argv[sys.argv.index("--preview") + 1:]]
        data = load_cache()
        R = Renderer(data)
        idx = {int(round(t * FPS)): t for t in ts}
        import subprocess as sp
        for i, st, sim in frame_states(data, idx.keys()):
            img = R.frame(st)
            p = os.path.join(VOUT, f"preview_{st['t']:06.2f}.png")
            sp.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{RW}x{RH}",
                    "-i", "-", "-vf", f"scale={OW}:{OH}:flags=lanczos", p], input=img.tobytes())
            print("wrote", p)
        print(f"IK clamp events {sim.clamped}, max foot error {sim.max_err:.1f} mm; video length {T_END:.1f} s")
        return
    if "--range" in sys.argv:
        a = sys.argv.index("--range")
        render_range(int(sys.argv[a + 1]), int(sys.argv[a + 2]), sys.argv[a + 3])
        return
    load_cache()
    nw = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
    n = int(round(T_END * FPS)) + 1
    cuts = [round(n * j / nw) for j in range(nw + 1)]
    procs, parts = [], []
    for j in range(nw):
        p = os.path.join(VOUT, f"_part{j}.mp4")
        parts.append(p)
        procs.append(subprocess.Popen([sys.executable, __file__, "--range", str(cuts[j]), str(cuts[j + 1]), p]))
    rc = [p.wait() for p in procs]
    if any(rc):
        sys.exit(f"render failed: {rc}")
    lst = os.path.join(VOUT, "_parts.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", MP4], check=True)
    for p in parts + [lst]:
        os.remove(p)
    print("video:", MP4, f"{T_END:.1f} s")


if __name__ == "__main__":
    main()
