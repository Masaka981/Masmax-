"""DragonDog stage 7: wiring plan (servo leads -> PCB -> battery) + charging port.

Every servo lead runs from its boot to the PCB header zone over fixed tie points; where a lead crosses a moving joint
it does so in a SERVICE LOOP between two tie points placed as close to that joint axis as the parts allow, so the
loop only has to absorb a small change of distance. This module gives:

  body_routes()         body-frame polylines of the static leads (front well, rear well, tray, head, tail, power)
  loop_ends(...)        the two ends of every service loop for any joint pose (for the length budget)
  loop_budget()         chord min/max over the joint limits -> loop length to fit (1.2 x max chord, >= +15 mm)
  loops_home()          the loops modelled at HOME (cubic sag with the budgeted length)
  battery(), dc_jack()  reference models (PROV sizes)
  lead_lengths()        boot -> PCB length of every lead (with its loop) vs the stock lead length

Frames: leg routes in the LEG FRAME of a left leg (legs.py), placed like every leg part (rear: shift -2 X_H, right:
mirror Y). Body routes for the left side, mirrored for the right side where the name ends in '_L'.
"""
import math

import cadquery as cq
import numpy as np

import kinematics as K
import legs as L
import params as P
from parts import rod_path, path_len, box, HARN_PORT

LOOP_FACTOR = 1.2           # loop length = 1.2 x the largest chord over the joint range (and >= chord + 15 mm)
LOOP_MIN_SLACK = 15.0
D1, D2, D4 = 1.8, 2.6, 3.6  # modelled diameters: 1 lead, 2 leads, 3..4 leads
HDR_Z = 19.0                # lead ends: 5 mm above the PCB, over the PCB clamp bars (header zone, PROV, M25)
PORT_Y = 3.75               # leg bundle in the front end-wall port (between the centre tie slot and the side slot)
PORT_Z = 5.5
PORT_OUT = (L.X_EW_IN + 7.0, PORT_Y, PORT_Z)      # loop end, 2 mm in front of the end face (front legs)
SIDE_OUT_Y = 56.0                                 # loop end, just outside the tray side port (rear legs)


# ------------------------------------------------------------------ point posing (same as legs.pose_leg / build.place)
def _rot(p, c, axis, ang):
    """Rotate point p about the axis through c (unit axis), right hand, degrees."""
    a = math.radians(ang)
    p, c, k = np.array(p, float), np.array(c, float), np.array(axis, float)
    v = p - c
    v = v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * np.dot(k, v) * (1 - math.cos(a))
    return c + v


def pose_pt(p, group, th1, th2):
    """Leg-frame point of a group (THIGH or BRACKET or BODY) at (theta1, theta2), as legs.pose_leg moves shapes."""
    q = np.array(p, float)
    if group == "THIGH":
        q = _rot(q, (P.X_H, 0, P.Z_A), (0, 1, 0), th2)
    if group != "BODY":
        q = _rot(q, (0, P.Y_A, P.Z_A), (1, 0, 0), th1)
    return q


def to_body(q, rear):
    q = np.array(q, float)
    if rear:
        q[0] -= 2 * P.X_H
    return q


# ------------------------------------------------------------------ static (body) routes, left side
def body_routes():
    """{name: (points, diameter)} in the body frame. '_L' routes are mirrored for the right side."""
    xp = L.X_EW_IN                                            # front end-wall inner face (port x 135..140)
    a0 = L.J2B(cq.Vertex.makeVertex(P.SV_SPLINE_OFF + P.MG_BOOT_P + 1.2, P.Y_SV_BOTTOM + P.MG_BOOT_ZC,
                                    P.HIP_Z)).toTuple()       # abduction lead start under the nozzle (77.5, 33, 2.6)
    xa, za = a0[0], a0[2]
    tray_in = P.TRAY_LEN2 / 2 - P.WALL                        # 65.5: tray end-wall inner face
    r = {}
    # front-left leg bundle (hip + knee): port -> recess -> well floor -> tray port -> over the PCB clamp
    r["front_leg_L"] = ([PORT_OUT, (xp + 1.0, PORT_Y, PORT_Z), (xp - 6.0, PORT_Y + 0.5, 5.0), (110.0, 6.0, 4.8),
                         (80.0, 6.0, 4.8), (72.0, 5.0, 6.0), (tray_in, 5.0, 7.5), (62.0, 5.0, HDR_Z),
                         (46.0, 5.0, HDR_Z)], D2)
    # front-left abduction lead: boot (down) -> floor recess -> groove under the divider -> well -> tray port
    r["front_abd_L"] = ([a0, (xa, a0[1] - 2.5, za), (xa, 21.0, za), (xa, 18.0, 4.3), (76.0, 8.0, 6.5),
                         (72.0, 7.0, 7.0), (tray_in, 7.0, 8.5), (62.0, 7.0, HDR_Z), (46.0, 7.0, HDR_Z)], D1)
    # rear-left abduction lead: groove -> rises in the cassette-plate notch, between tower A and the end wall
    r["rear_abd_L"] = ([(-a0[0], a0[1], a0[2]), (-xa, a0[1] - 2.5, za), (-xa, 20.5, za), (-76.6, 18.6, 4.0),
                        (-76.6, 17.0, 7.0), (-76.0, 11.0, 7.0), (-75.0, 7.0, 7.0), (-72.0, 7.0, 7.0),
                        (-tray_in, 7.0, 8.5), (-62.0, 7.0, HDR_Z), (-48.0, 7.0, HDR_Z)], D1)
    # rear-left leg bundle: tray side port -> over the PCB pillar -> rear header zone
    hx, hz = HARN_PORT[0], HARN_PORT[1]
    r["rear_leg_L"] = ([(hx, SIDE_OUT_Y, hz), (hx, 41.0, hz + 1.0), (hx, 37.0, HDR_Z), (-48.0, 28.0, HDR_Z)], D2)
    # head: yaw SG90 (static, lead at its far end, PROV) down the neck-plate slot and the extended cap window
    xy = 130.9
    r["head_yaw"] = ([(132.3, 0.0, P.YAW_SV_Z0 + 0.9), (xy, 0.0, P.YAW_SV_Z0 - 0.3), (xy, 0.0, 50.0),
                      (120.0, 0.0, 9.0), (100.0, 0.0, 5.0), (78.0, 0.0, 5.0), (72.0, 0.0, 6.0),
                      (tray_in, 0.0, 7.5), (62.0, 0.0, HDR_Z), (46.0, 0.0, HDR_Z)], D1)
    # head: pitch SG90 lead from the neck-plate cable pass (its yaw loop is above, inside the neck: loop_budget)
    r["head_pitch"] = ([(97.0, -2.0, P.NECK_Z0 + 1.5), (97.0, -2.0, 45.0), (88.0, -2.0, 6.0), (78.0, -2.0, 5.5),
                        (72.0, -2.0, 6.0), (tray_in, -2.0, 7.5), (62.0, -2.0, HDR_Z), (46.0, -2.0, HDR_Z)], D1)
    # tail MG90S: out of the tower lead windows (lead end PROV), both along the -y side of the cassette towers
    r["tail_UD"] = ([(-87.0, -12.25, 24.6), (-87.0, -17.4, 24.6), (-87.0, -18.5, 21.0), (-82.0, -18.5, 8.0),
                     (-76.6, -18.0, 7.0), (-76.0, -11.0, 7.0), (-75.0, -6.0, 7.0), (-72.0, -6.0, 7.0),
                     (-tray_in, -6.0, 8.5),
                     (-62.0, -6.0, HDR_Z), (-48.0, -6.0, HDR_Z)], D1)
    r["tail_LR"] = ([(-108.5, 12.25, 15.6), (-108.5, 17.4, 15.6), (-108.5, 18.6, 12.0), (-118.5, 18.6, 9.0),
                     (-121.5, 0.0, 8.0), (-118.5, -18.6, 8.0), (-100.0, -18.6, 8.0), (-82.0, -18.6, 8.0),
                     (-76.6, -18.0, 7.0), (-76.0, -12.5, 7.0), (-75.0, -4.0, 7.0), (-72.0, -4.0, 7.0),
                     (-tray_in, -4.0, 8.5),
                     (-62.0, -4.0, HDR_Z), (-48.0, -4.0, HDR_Z)], D1)
    # power: battery pack leads (rear face, PROV) down the shelf pass to the PCB power input (PROV)
    xb = P.BATT_X0
    r["batt_main"] = ([(xb - 2.2, 12.0, P.SHELF_Z + 6.0), (-1.0, 12.0, P.SHELF_Z + 4.0), (0.0, 12.0, 25.0),
                       (0.0, 12.0, HDR_Z)], D4)
    # charging: DC jack tabs -> BMS charge input at the battery's +y end (PROV)
    r["charge"] = ([(P.CHG_X, 28.0, P.CHG_Z), (P.CHG_X - 6.0, 30.0, P.CHG_Z + 6.0), (44.0, 31.0, 57.5),
                    (P.BATT_X0 + P.BATT_W - 6.0, 33.0, P.SHELF_Z + P.BATT_H + 2.0),
                    (P.BATT_X0 + P.BATT_W / 2, 33.0, P.SHELF_Z + P.BATT_H + 2.0)], D2)
    return r


def mirror_y(pts):
    return [(x, -y, z) for x, y, z in pts]


def body_harness():
    """{name: compound} of every static lead, both sides."""
    out = {}
    for k, (pts, d) in body_routes().items():
        if k.endswith("_L"):
            out["harness_" + k] = cq.Compound.makeCompound([rod_path(pts, d), rod_path(mirror_y(pts), d)])
        else:
            out["harness_" + k] = rod_path(pts, d)
    return out


# ------------------------------------------------------------------ service loops
def loop_ends(kind, th1=0.0, th2=0.0, yaw=0.0):
    """Body-frame ends (moving end first) of a left-side loop; kind in knee_F, knee_R, abd_F, abd_R, head_pitch."""
    if kind in ("knee_F", "knee_R"):
        rear = kind == "knee_R"
        a = pose_pt(L.knee_lead_tip(), "THIGH", th1, th2)
        b = pose_pt((P.X_H, 68.5, L.Z_RUN), "BRACKET", th1, th2)
        return to_body(a, rear), to_body(b, rear)
    if kind == "abd_F":
        a = pose_pt(L.pod_routes(False)["bundle"][-1], "BRACKET", th1, th2)
        return a, np.array(PORT_OUT)
    if kind == "abd_R":
        a = to_body(pose_pt(L.pod_routes(True)["bundle"][-1], "BRACKET", th1, th2), True)
        return a, np.array((HARN_PORT[0], SIDE_OUT_Y, HARN_PORT[1]))
    if kind == "head_pitch":                 # yoke cable hole (turns with yaw about x = NECK_X) -> neck-plate pass
        a = _rot((P.NECK_X - 18.0, 0.0, P.YOKE_Z0), (P.NECK_X, 0, 0), (0, 0, 1), yaw)
        return a, np.array((97.0, -2.0, P.NECK_Z0 + 3.0))
    raise KeyError(kind)


LOOP_RANGE = {"knee_F": ("theta2", "front knee lead: knee servo (THIGH) -> L1 under the pod, across the hip-pitch axis"),
              "knee_R": ("theta2", "rear knee lead: same"),
              "abd_F": ("theta1", "front hip + knee bundle: L3 under the abduction hub -> leg-lead port in the end wall"),
              "abd_R": ("theta1", "rear hip + knee bundle: L4 under the pod's inboard end -> tray side port"),
              "head_pitch": ("yaw", "head pitch lead: yoke cable hole -> neck-plate cable pass, across the yaw axis")}


def loop_budget(limits=None, head=(-45.0, 45.0), n=29):
    """{kind: dict(joint, lo, hi, cmin, cmax, home, length)} chords over the joint limits (others at HOME)."""
    limits = limits or {"theta1": K.LIMITS["theta1"], "theta2": K.LIMITS["theta2"]}
    out = {}
    for kind, (j, _) in LOOP_RANGE.items():
        lo, hi = head if j == "yaw" else limits[j]
        ch = []
        for i in range(n):
            a = lo + (hi - lo) * i / (n - 1)
            kw = {"theta1": dict(th1=a, th2=P.HOME[1]), "theta2": dict(th1=P.HOME[0], th2=a),
                  "yaw": dict(yaw=a)}[j]
            e0, e1 = loop_ends(kind, **kw)
            ch.append(float(np.linalg.norm(e0 - e1)))
        h0, h1 = loop_ends(kind, **(dict(yaw=0.0) if j == "yaw" else dict(th1=P.HOME[0], th2=P.HOME[1])))
        home = float(np.linalg.norm(h0 - h1))
        length = 5.0 * math.ceil(max(LOOP_FACTOR * max(ch), max(ch) + LOOP_MIN_SLACK) / 5.0)
        out[kind] = dict(joint=j, lo=lo, hi=hi, cmin=min(ch), cmax=max(ch), home=home, length=length)
    return out


def _bezier(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


SAG = {"knee_F": (1.0, 0.0, -0.3), "knee_R": (1.0, 0.0, -0.3),   # knee loop bows forward, clear of its servo
       "abd_F": (0.25, 0.0, -1.0),
       "abd_R": (0.0, 0.25, -1.0)}


def loop_points(kind, length, th1=None, th2=None):
    """Loop polyline at a pose (default HOME): cubic from the moving end to the fixed end, sagging along SAG[kind]
    until its length matches the budgeted loop length."""
    th1 = P.HOME[0] if th1 is None else th1
    th2 = P.HOME[1] if th2 is None else th2
    p0, p3 = loop_ends(kind, th1=th1, th2=th2)
    s = np.array(SAG[kind], float)
    s /= np.linalg.norm(s)
    lo, hi = 0.0, 4.0 * length
    for _ in range(40):
        a = (lo + hi) / 2
        pts = _bezier(p0, p0 + 0.6 * a * s, p3 + a * s, p3)
        if sum(np.linalg.norm(pts[1:] - pts[:-1], axis=1)) < length:
            lo = a
        else:
            hi = a
    return [tuple(map(float, q)) for q in pts]


def loops_home(budget=None):
    """{leg: compound} of the leg service loops at HOME (both loops of each leg), placed for the 4 legs."""
    budget = budget or loop_budget()
    out = {}
    for name, (sx, sy) in (("FL", (1, 1)), ("FR", (1, -1)), ("RL", (-1, 1)), ("RR", (-1, -1))):
        f = "F" if sx > 0 else "R"
        pts_k = loop_points("knee_" + f, budget["knee_" + f]["length"])
        pts_a = loop_points("abd_" + f, budget["abd_" + f]["length"])
        sol = [rod_path(pts_k, D1), rod_path(pts_a, D2)]
        c = cq.Compound.makeCompound(sol)
        out[name] = c.mirror("XZ") if sy < 0 else c
    return out


# ------------------------------------------------------------------ reference models
def battery():
    """2S1P 18650 Li-ion pack with BMS (PROV envelope), lying across the shelf, front half."""
    b = box(P.BATT_X0, P.BATT_X0 + P.BATT_W, -P.BATT_L / 2, P.BATT_L / 2, P.SHELF_Z + 0.01, P.SHELF_Z + P.BATT_H)
    return b.edges("|Y").fillet(3.0).val()


def hc05():
    return box(P.HC05_X0, P.HC05_X0 + P.HC05_W, P.HC05_Y0, P.HC05_Y0 + P.HC05_L, P.SHELF_Z + 1.5,
               P.SHELF_Z + 5.5).val()


def dc_jack():
    """DC-022B 5.5 x 2.1 panel jack (PROV): bezel outside, M8 x 0.75 thread through the 2.4 mm panel, hex nut inside,
    body + solder tabs inside (along -y from the left flank)."""
    x, z = P.CHG_X, P.CHG_Z
    v = cq.Vector(0, -1, 0)
    yo, yi = P.CHG_Y_OUT, P.CHG_Y_IN
    bez = cq.Solid.makeCylinder(5.5, 2.0, cq.Vector(x, yo + 2.0, z), v)
    thr = cq.Solid.makeCylinder(3.9, 2.0 + 6.0, cq.Vector(x, yo, z), v)
    nut = cq.Workplane("XZ", origin=(x, yi - 0.05, z)).polygon(6, 10.0 / math.cos(math.radians(30))).extrude(2.0).val()
    body = cq.Solid.makeCylinder(5.0, 14.0, cq.Vector(x, yi - 2.1, z), v)
    tabs = box(x - 3.5, x + 3.5, yi - 20.0, yi - 16.0, z - 0.4, z + 0.4).val()
    hole = cq.Solid.makeCylinder(1.05, 10.0, cq.Vector(x, yo + 2.1, z), v)       # 2.1 mm centre pin socket
    return bez.fuse(thr).fuse(nut).fuse(body).fuse(tabs).cut(hole).clean()


# ------------------------------------------------------------------ lengths
def lead_lengths(budget=None):
    """[(lead, length boot -> header incl. loops, stock length, extension needed)] (left side; right = same)."""
    budget = budget or loop_budget()
    br = {k: L.pod_routes(k == "R") for k in ("F", "R")}
    r = body_routes()
    rows = []
    for f in ("F", "R"):
        pr = br[f]
        hip_pod = path_len(pr["hip"]) + path_len(pr["bundle"])
        knee_pod = path_len(pr["bundle"])
        loop_a = budget["abd_" + f]["length"]
        body_leg = path_len(r["front_leg_L" if f == "F" else "rear_leg_L"][0])
        rows.append((f"{'front' if f == 'F' else 'rear'} hip pitch MG996R", hip_pod + loop_a + body_leg,
                     P.SV_LEAD_LEN))
        rows.append((f"{'front' if f == 'F' else 'rear'} knee MG996R",
                     budget["knee_" + f]["length"] + knee_pod + loop_a + body_leg, P.SV_LEAD_LEN))
        rows.append((f"{'front' if f == 'F' else 'rear'} abduction MG996R",
                     path_len(r["front_abd_L" if f == "F" else "rear_abd_L"][0]), P.SV_LEAD_LEN))
    yaw_in_neck = 12.0
    rows.append(("head yaw SG90", path_len(r["head_yaw"][0]) + yaw_in_neck, P.SG_LEAD_LEN))
    rows.append(("head pitch SG90 (incl. 70 mm inside yoke / neck, PROV)",
                 path_len(r["head_pitch"][0]) + budget["head_pitch"]["length"] + 70.0, P.SG_LEAD_LEN))
    rows.append(("tail UD MG90S", path_len(r["tail_UD"][0]), P.SG_LEAD_LEN))
    rows.append(("tail LR MG90S", path_len(r["tail_LR"][0]), P.SG_LEAD_LEN))
    return [(n, l_, s_, l_ + 30.0 > s_) for n, l_, s_ in rows]       # 30 mm reserve for the connector + strain


def body_extras():
    """Stage 7 body-frame components added to the assembly: reference battery, HC-05, DC jack + all static leads."""
    out = {"battery": battery(), "hc05": hc05(), "dc_jack": dc_jack()}
    out.update(body_harness())
    out.update(L.split_hardware())                       # stage 8: M3 joints of the split station / tray / cover
    return out
