"""DragonDog fire-fighting CONCEPT simulation (MP4).

    python firefight.py                 # -> out/video/DragonDog_firefighting_concept.mp4 (4 render workers)
    python firefight.py --preview 30 60 # PNG stills at these VIDEO times (s)
    python firefight.py --plan          # top-view plan of the path and the fires (PNG) + numbers, no rendering

CONCEPT ONLY. The fire-fighting payload below is NOT part of the CAD model or the BOM. It is drawn in the video
and labelled as a concept:
  - 2 saddle water tanks, 125 ml each (250 ml), either side of the dorsal ridge on the top cover   (PROV)
  - 6 V mini diaphragm pump 0.4 L/min on the front station cap, silicone tube 4 mm OD up the neck (PROV)
  - 2 mm nozzle in the dragon's mouth: jet 0.4 L/min / 3.14 mm^2 = 2.1 m/s                       (PROV)
  - IR flame sensor (760-1100 nm) in the head; the eyes blink as a fire alert (not in the firmware) (PROV)
  - mass +0.35 kg -> about 3.33 kg (+12 %). The creep gait was checked at 2.98 kg only, so the servo
    torque must be re-checked with the payload (out/mass_budget.md)                                (PROV)
The fires are demo-scale (gel fuel in steel pans). The robot sprays from >= 0.45 m: its PLA / PETG body
softens at about 60-80 C. This is a demonstration concept, not a real fire-fighting machine.

What is real in the simulation
  - Walking, turning and the body poses come from animate.Sim: creep gait (gait.py), leg IK (kinematics.ik),
    joint limits, and the CAD posing code. Speeds stay within the checked ones: 30 mm/s, 20 mm/s + 4 deg/s.
  - The head aims with its 2 SG90 joints (yaw / pitch within their limits). The aim is solved for a
    ballistic water jet (g = 9.81 m/s^2) from the posed nozzle to the pan.
  - A fire only loses intensity while the computed jet actually lands inside its pan.
Walking parts are shown as a 4x time-lapse (marked in the video).
"""
import math
import os
import pickle
import subprocess
import sys
import time

import numpy as np

import __main__
import animate as A
import head_tail as HT
import kinematics as K

__main__.PX = A.PX                         # the mesh cache was pickled from animate run as __main__

HERE = os.path.dirname(os.path.abspath(__file__))
VOUT = os.path.join(HERE, "out", "video")
MP4 = os.path.join(VOUT, "DragonDog_firefighting_concept.mp4")
SCR = os.path.join(VOUT, "_fire_plan.pkl")
FPS = A.FPS
RW, RH, OW, OH = A.RW, A.RH, A.OW, A.OH

# ------------------------------------------------------------------ concept payload (PROV, not in CAD / BOM)
V_JET = 2.1                    # m/s: 0.4 L/min through a 2 mm nozzle
FLOW = 0.4 / 60.0 * 1000.0     # ml/s (6.7)
TANK_ML = 250.0
G_ACC = 9.81
NOZ_REST = np.array([262.0, 0.0, 127.0])          # nozzle tip, body frame at head yaw = pitch = 0 (mm)
NOZ_DIR = np.array([1.0, 0.0, 0.0])
TANK_R, TANK_X0, TANK_X1, TANK_Y, TANK_Z = 18.0, -60.0, 60.0, 24.0, 78.0 + 18.0   # on 4 mm rails above the cover
PUMP_BOX = (88.0, 118.0, -12.0, 12.0, 64.0, 84.0)  # on the front station cap
FUEL_Z = 30.0                                      # top of the burning gel in the pan (mm)
YAW_LIM, PITCH_LIM = (-45.0, 45.0), (-30.0, 25.0)

# ------------------------------------------------------------------ mission plan (sim time, s)
T_WALK1 = (5.0, 7)            # creep forward 30 mm/s, 7 cycles
T_SPRAY1 = (27.6, 35.0)
T_ARC2 = (36.6, 6)            # 20 mm/s + 4 deg/s left
T_SPRAY2 = (56.2, 64.5)
T_ARC3 = (66.2, 7)            # 20 mm/s + 4 deg/s right
T_SPRAY3 = (88.8, 98.0)
T_FIN = (99.0, 107.5)
T_END = 108.5
FIRES = [  # bearing from the robot heading at its stop (deg), range nozzle -> pan centre (mm), pan radius, T to put out
    dict(bearing=-25.0, rng=500.0, R=90.0, T_ext=4.0, H=230.0, size=1.0),
    dict(bearing=18.0, rng=470.0, R=90.0, T_ext=4.5, H=240.0, size=1.0),
    dict(bearing=-12.0, rng=540.0, R=115.0, T_ext=6.5, H=330.0, size=1.35),
]
SPRAYS = [T_SPRAY1, T_SPRAY2, T_SPRAY3]


def gaits():
    out, t = [], None
    for t0, n in (T_WALK1, T_ARC2, T_ARC3):
        out.append((t0, t0 + n * A.TG))
    return out


GAITS = gaits()


def win(t, a, b, r=0.6):
    return A.window(t, a, b, r)


def body_cmd(t):
    """(vx, vy, wz, dz, roll, pitch, yaw_off) as in animate.body_cmd; speeds within the checked creep speeds."""
    (a1, b1), (a2, b2), (a3, b3) = GAITS
    ramp = A.ramp
    vx = 30.0 * (ramp(t, a1 + 0.3, a1 + 2.5) - ramp(t, b1 - 3.5, b1 - 0.8))
    vx += 20.0 * (ramp(t, a2 + 0.3, a2 + 2.5) - ramp(t, b2 - 3.5, b2 - 0.8))
    vx += 20.0 * (ramp(t, a3 + 0.3, a3 + 2.5) - ramp(t, b3 - 3.5, b3 - 0.8))
    wz = 4.0 * (ramp(t, a2 + 0.3, a2 + 2.5) - ramp(t, b2 - 3.5, b2 - 0.8))
    wz -= 4.0 * (ramp(t, a3 + 0.3, a3 + 2.5) - ramp(t, b3 - 3.5, b3 - 0.8))
    dz = sum(-8.0 * win(t, s0 - 0.6, s1 + 0.4, 0.8) for s0, s1 in SPRAYS)       # brace: body 8 mm lower
    tf = t - T_FIN[0]
    roll = 6.0 * math.sin(2 * math.pi * tf / 1.2) * win(tf, 0.5, 3.0, 0.4)       # "shake off" (roll <= 7 deg)
    dz += -12.0 * win(tf, 3.5, 6.0, 0.8)                                         # bow
    pitch = -6.0 * win(tf, 3.5, 6.0, 0.8)
    return vx, 0.0, wz, dz, roll, pitch, 0.0


class FireSim(A.Sim):
    def _body_poses(self):
        n = self.n
        self.pose = np.zeros((n, 6))
        x = y = yaw = 0.0
        dt = 1.0 / FPS
        for i, t in enumerate(self.times):
            vx, vy, wz, dz, roll, pitch, yt = body_cmd(t)
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            x += (c * vx - s * vy) * dt
            y += (s * vx + c * vy) * dt
            yaw += wz * dt
            self.pose[i] = (x, y, self.h_stand + dz, roll, pitch, yaw + yt)

    def nominal(self, t):
        return self.N_stand


# ------------------------------------------------------------------ head pose / nozzle
def head_mat(yaw, pitch):
    """body-frame rest -> body-frame posed, as head_tail.pose_head: pitch about the pitch axis, then neck yaw."""
    mp = A.rot_mat((HT.PITCH_X, 0, HT.PITCH_Z), (0, 1, 0), -pitch)
    my = A.rot_mat((HT.NECK_X, 0, 0), (0, 0, 1), yaw)
    return my @ mp


def yaw_mat(yaw):
    return A.rot_mat((HT.NECK_X, 0, 0), (0, 0, 1), yaw)


def nozzle_world(W, yaw, pitch):
    M = W @ head_mat(yaw, pitch)
    p = M[:3, :3] @ NOZ_REST + M[:3, 3]
    d = M[:3, :3] @ NOZ_DIR
    return p, d / np.linalg.norm(d)


def landing(p, d, v_ms, z_plane):
    """Ballistic landing point (mm) of a jet from p (mm) along d at v (m/s) on the plane z = z_plane (mm)."""
    v = v_ms * 1000.0
    g = G_ACC * 1000.0
    vz = v * d[2]
    h = p[2] - z_plane
    disc = vz * vz + 2 * g * h
    if disc < 0:
        return None, None
    tl = (vz + math.sqrt(disc)) / g
    return p + v * d * tl + np.array([0, 0, -0.5 * g * tl * tl]), tl


def solve_aim(W, F, yaw0=0.0, pitch0=0.0):
    """Head (yaw, pitch) so that the ballistic jet lands on F (world, mm). Clamped to the joint limits."""
    yaw, pitch = yaw0, pitch0
    v = V_JET * 1000.0
    g = G_ACC * 1000.0
    for _ in range(6):
        p, d = nozzle_world(W, yaw, pitch)
        # yaw: horizontal direction to the target in the body frame
        tb = W[:3, :3].T @ (F - W[:3, 3])
        pb = W[:3, :3].T @ (p - W[:3, 3])
        db = W[:3, :3].T @ d
        err = math.degrees(math.atan2(tb[1] - pb[1], tb[0] - pb[0]) - math.atan2(db[1], db[0]))
        yaw = min(YAW_LIM[1], max(YAW_LIM[0], yaw + err))
        # pitch: low ballistic arc for horizontal distance D and height difference h
        D = math.hypot(F[0] - p[0], F[1] - p[1])
        h = F[2] - p[2]
        disc = v ** 4 - g * (g * D * D + 2 * h * v * v)
        alpha = math.atan2(v * v - math.sqrt(max(disc, 0.0)), g * D)
        elev = math.atan2(d[2], math.hypot(d[0], d[1]))
        pitch = min(PITCH_LIM[1], max(PITCH_LIM[0], pitch + math.degrees(alpha - elev)))
    return yaw, pitch


# ------------------------------------------------------------------ plan: states for every sim frame
def plan():
    data = A.load_cache()
    A.GAITS[:] = GAITS
    A.T_END = T_END
    sim = FireSim(data)
    n = sim.n
    W_ns = [sim.W(i) for i in range(n)]
    # fires: placed from the stop poses (bearing / range from the neutral nozzle)
    fires = []
    for k, (f, (s0, s1)) in enumerate(zip(FIRES, SPRAYS)):
        i = int(round(s0 * FPS))
        W = W_ns[i]
        p, d = nozzle_world(W, 0.0, 0.0)
        hd = math.atan2(W[1, 0], W[0, 0]) + math.radians(f["bearing"])
        c = p[:2] + f["rng"] * np.array([math.cos(hd), math.sin(hd)])
        fires.append(dict(f, c=np.array([c[0], c[1], FUEL_Z])))

    def next_fire(t):
        for k, (s0, s1) in enumerate(SPRAYS):
            if t < s1:
                return k
        return None

    def look(t, i):
        """head (yaw, pitch) that looks at / aims at the next fire."""
        k = next_fire(t)
        if k is None:
            return 0.0, 0.0
        return solve_aim(W_ns[i], fires[k]["c"])

    def head_cmd(t):
        i = min(int(round(t * FPS)), n - 1)
        yaw = pitch = 0.0
        # intro: scan for fires (flame sensor), then look at fire 1
        yaw += 38.0 * math.sin(2 * math.pi * (t - 0.6) / 3.2) * win(t, 0.6, 3.8, 0.5)
        k = next_fire(t)
        if k is not None:
            s0, s1 = SPRAYS[k]
            ay, ap = look(t, i)
            w_aim = win(t, s0 - 1.2, s1 + 0.2, 1.0)
            w_look = 0.0 if k == 0 and t < 3.8 else 1.0
            fan_y = (6.0 * math.sin(2 * math.pi * (t - s0) / 1.6) if k == 1 else
                     3.0 * math.sin(2 * math.pi * (t - s0) / 2.4) if k == 2 else 0.0)
            fan_p = 1.6 * math.sin(2 * math.pi * (t - s0) / 1.9) if k == 2 else 0.0
            lyaw = max(-30.0, min(30.0, 0.7 * ay))                         # while walking: look, nose level
            yaw += (lyaw * w_look) * (1 - w_aim) + (ay + fan_y) * w_aim
            pitch += (ap + fan_p) * w_aim
        tf = t - T_FIN[0]
        pitch += -18.0 * win(tf, 3.5, 6.0, 0.8) + 14.0 * math.sin(2 * math.pi * tf / 1.4) * win(tf, 6.2, 8.5, 0.4)
        return max(YAW_LIM[0], min(YAW_LIM[1], yaw)), max(PITCH_LIM[0], min(PITCH_LIM[1], pitch))

    def tail_state(t):
        if any(a - 0.3 <= t <= b + 0.3 for a, b in GAITS):
            s = math.sin(2 * math.pi * t / (2 * A.TG))
            sw = max(win(t, a, b, 1.0) for a, b in GAITS)
            return 0.3 * abs(s) * sw, 90.0 if s > 0 else 270.0
        tf = t - T_FIN[0]
        if 6.0 <= tf <= 9.0:                                               # wag
            s = math.sin(2 * math.pi * tf / 1.0)
            return 0.55 * abs(s) * win(tf, 6.0, 9.0, 0.4), 90.0 if s > 0 else 270.0
        up = sum(0.35 * win(t, s0 - 0.5, s1 + 0.5, 0.8) for s0, s1 in SPRAYS)   # tail up while spraying
        return up, 0.0

    A.head_cmd = head_cmd
    A.tail_state = tail_state
    routes = data["routes"]
    S = []
    for i, t, ang, head, tail_d, W in sim.states():
        p, d = nozzle_world(W, *head)
        S.append(dict(t=t, ang=ang, head=head, tail_d=tail_d, W=W, p=p, d=d))
    # pump, water, fire intensities (sequential)
    dt = 1.0 / FPS
    I = [1.0] * len(fires)
    vol = [0.0] * len(fires)
    tank = TANK_ML
    out_t = [None] * len(fires)
    for st in S:
        t = st["t"]
        q = 0.0
        for k, (s0, s1) in enumerate(SPRAYS):
            q = max(q, A.ramp(t, s0, s0 + 0.35) * (1 - A.ramp(t, s1 - 0.35, s1)))
        if tank <= 0:
            q = 0.0
        st["q"] = q
        tank = max(0.0, tank - FLOW * q * dt)
        st["tank"] = tank
        hit = [0.0] * len(fires)
        if q > 0.5:
            L, _ = landing(st["p"], st["d"], V_JET * q, FUEL_Z)
            st["land"] = L
            for k, f in enumerate(fires):
                if L is not None and math.hypot(L[0] - f["c"][0], L[1] - f["c"][1]) < f["R"] - 5.0:
                    hit[k] = q
                    vol[k] += FLOW * q * dt
                    if I[k] > 0:
                        I[k] = max(0.0, I[k] - dt / f["T_ext"])
                        if I[k] == 0.0:
                            out_t[k] = t
        else:
            st["land"] = None
        st["I"] = list(I)
        st["hit"] = hit
        st["vol"] = list(vol)
    for k in range(len(fires)):
        fires[k]["out_t"] = out_t[k]
    # video time -> sim time (4x time-lapse inside the walking parts)
    vt = []
    ts = 0.0
    while ts < T_END - 1e-6:
        vt.append(ts)
        sp = 1.0 + 3.0 * max(win(ts, a + 0.8, b - 0.8, 2.2) for a, b in GAITS)
        ts += sp / FPS
    # camera targets per video frame, smoothed (critically damped) in video time
    cams = []
    prev = None
    for j, ts in enumerate(vt):
        i = min(int(round(ts * FPS)), n - 1)
        tgt = cam_target(ts, S[i], fires)
        if prev is None:
            cur = list(tgt)
            vel = [0.0] * 4
        else:
            cur, vel = prev
            tgt = list(tgt)
            tgt[1] = cur[1] + ((tgt[1] - cur[1] + 180.0) % 360.0 - 180.0)          # unwrap azimuth
            w0 = 2.4
            new_c, new_v = [], []
            for a_, v_, g_ in zip(cur, vel, tgt):
                g_ = np.asarray(g_, float)
                a_ = np.asarray(a_, float)
                v_ = np.asarray(v_, float)
                acc = w0 * w0 * (g_ - a_) - 2 * w0 * v_
                v_ = v_ + acc / FPS
                new_v.append(v_)
                new_c.append(a_ + v_ / FPS)
            cur, vel = new_c, new_v
        prev = (cur, vel)
        cams.append((np.asarray(cur[0], float).copy(), float(cur[1]), float(cur[2]), float(cur[3])))
    res = dict(S=S, fires=fires, vt=vt, cams=cams, nsim=n,
               route_keys=list(routes.keys()), clamped=sim.clamped, max_err=sim.max_err)
    return res


def cam_target(ts, st, fires):
    W = st["W"]
    bx = W[:3, 3]
    hd = math.degrees(math.atan2(W[1, 0], W[0, 0]))
    kk = None
    for k, (s0, s1) in enumerate(SPRAYS):
        if ts < s1 + 0.8:
            kk = k
            break
    if ts < 3.8:                                               # intro: whole scene
        c = np.mean([f["c"] for f in fires], axis=0)
        fp = 0.5 * (bx + c)
        return [np.array([fp[0], fp[1], 90.0]), hd + 205.0, 30.0, 2300.0]
    if kk is None:                                             # finale: orbit
        tf = ts - T_FIN[0]
        return [bx + np.array([40.0, 0, 30.0]), hd + 40.0 + 9.0 * tf, 14.0, 980.0]
    s0, s1 = SPRAYS[kk]
    F = fires[kk]["c"]
    if ts < s0 - 1.4:                                          # approach: behind-left, fire in view
        fp = 0.55 * bx + 0.45 * F
        return [np.array([fp[0], fp[1], 80.0]), hd + 150.0, 20.0, 1500.0]
    mid = 0.5 * (bx + F)                                       # spraying: side view, robot + jet + pan
    br = math.degrees(math.atan2(F[1] - bx[1], F[0] - bx[0]))
    side = {0: -100.0, 1: 60.0, 2: 115.0}[kk]
    return [np.array([mid[0], mid[1], 120.0]), br + side, 14.0, 1500.0]


# ------------------------------------------------------------------ effects (deterministic per frame)
def _rng(k, n, seed):
    r = np.random.default_rng(seed)
    return r.random((n, k))


FL_RAND = {}


def flame_particles(f, k, I, tv, scale=1.0):
    if I <= 0.01:
        return np.zeros((0, 3)), np.zeros(0), np.zeros((0, 4))
    n = int(260 * f["size"])
    if k not in FL_RAND:
        FL_RAND[k] = _rng(6, n, 100 + k)
    R = FL_RAND[k]
    sp = 1.1 + 0.9 * R[:, 0]
    age = (tv * sp + R[:, 1]) % 1.0
    ang = 2 * math.pi * R[:, 2]
    rr = f["R"] * 0.78 * np.sqrt(R[:, 3]) * (1 - 0.75 * age) * (0.45 + 0.55 * I)
    wob = 18.0 * np.sin(7.0 * tv + 6.3 * R[:, 4]) * age
    x = f["c"][0] + rr * np.cos(ang) + wob
    y = f["c"][1] + rr * np.sin(ang) + 0.6 * wob
    flick = 0.85 + 0.15 * math.sin(11.0 * tv + k) * math.sin(5.3 * tv)
    z = FUEL_Z + f["H"] * I * flick * age ** 0.85 * (0.75 + 0.5 * R[:, 5])
    size = (30.0 - 16.0 * age) * f["size"] * (0.45 + 0.55 * I) * scale
    c_y, c_o, c_r = np.array([1.0, 0.92, 0.45]), np.array([1.0, 0.48, 0.06]), np.array([0.78, 0.12, 0.03])
    a2 = age[:, None]
    col = np.where(a2 < 0.45, c_y + (c_o - c_y) * (a2 / 0.45), c_o + (c_r - c_o) * ((a2 - 0.45) / 0.55))
    alpha = 0.92 * (1 - age) ** 0.7 * min(1.0, 1.6 * I)
    return np.c_[x, y, z], size, np.c_[col, alpha]


def plume_particles(f, k, ts, tv, S_at, kind):
    """steam (white, while water hits a burning fire) or smoke (grey, from the fire and after it is out)."""
    life = 2.6 if kind == "steam" else 4.0
    rate = 40.0 if kind == "steam" else 18.0
    pts, sz, col = [], [], []
    j0 = int(math.floor((ts - life) * rate))
    j1 = int(math.floor(ts * rate))
    for j in range(j0, j1 + 1):
        te = j / rate
        if te < 0 or te > ts:
            continue
        stt = S_at(te)
        rnd = math.modf(math.sin(j * 12.9898 + k * 78.233 + (0 if kind == "steam" else 3.7)) * 43758.5453)[0] % 1.0
        rnd2 = math.modf(math.sin(j * 4.1414 + k * 9.17) * 24634.6345)[0] % 1.0
        if kind == "steam":
            w = stt["hit"][k] * (1.0 if stt["I"][k] > 0 else 0.0) + 0.0
            if stt["I"][k] <= 0 and f.get("out_t") is not None and te - f["out_t"] < 2.0:
                w = 0.8 * (1 - (te - f["out_t"]) / 2.0)                  # hiss after it goes out
        else:
            w = 0.55 * stt["I"][k]
            if f.get("out_t") is not None and te > f["out_t"]:
                w = 0.6 * max(0.0, 1 - (te - f["out_t"]) / 6.0)          # smoulder
        if rnd > w:
            continue
        a = ts - te
        u = a / life
        ang = 2 * math.pi * rnd2
        r0 = f["R"] * 0.5 * rnd
        drift = np.array([35.0, 20.0]) * a
        x = f["c"][0] + r0 * math.cos(ang) + drift[0] + 25.0 * math.sin(1.3 * a + j)
        y = f["c"][1] + r0 * math.sin(ang) + drift[1]
        z = FUEL_Z + (60.0 if kind == "smoke" else 20.0) * f["size"] + (230.0 if kind == "steam" else 170.0) * a
        pts.append((x, y, z))
        sz.append((25.0 + 75.0 * u) * f["size"] * (1.0 if kind == "steam" else 1.15))
        if kind == "steam":
            col.append((0.97, 0.97, 0.99, 0.55 * (1 - u) ** 1.2))
        else:
            col.append((0.30, 0.29, 0.29, 0.28 * (1 - u) ** 1.4))
    return np.array(pts).reshape(-1, 3), np.array(sz), np.array(col).reshape(-1, 4)


def water_particles(ts, S_at, fires):
    """jet droplets emitted on a 1/400 s grid during the last 0.7 s, ballistic; + short splashes."""
    rate = 900.0
    g = G_ACC * 1000.0
    pts, sz, col = [], [], []
    j0, j1 = int(math.floor((ts - 0.7) * rate)), int(math.floor(ts * rate))
    for j in range(j0, j1 + 1):
        te = j / rate
        if te < 0 or te > ts:
            continue
        stt = S_at(te)
        q = stt["q"]
        if q < 0.08:
            continue
        r1 = math.modf(math.sin(j * 12.9898) * 43758.5453)[0] % 1.0
        r2 = math.modf(math.sin(j * 78.233) * 12543.123)[0] % 1.0
        r3 = math.modf(math.sin(j * 3.1337) * 31415.927)[0] % 1.0
        d = stt["d"]
        # 1.2 deg spread, +/-3 % speed
        e1 = np.cross(d, [0, 0, 1.0])
        e1 /= np.linalg.norm(e1) + 1e-9
        e2 = np.cross(e1, d)
        sp = math.radians(1.2) * math.sqrt(r1)
        dd = d + sp * (math.cos(2 * math.pi * r2) * e1 + math.sin(2 * math.pi * r2) * e2)
        dd /= np.linalg.norm(dd)
        v = V_JET * 1000.0 * q * (0.97 + 0.06 * r3) * dd
        a = ts - te
        p0 = stt["p"]
        pos = p0 + v * a + np.array([0, 0, -0.5 * g * a * a])
        # landing plane: fuel top inside a pan, else ground
        zf = 0.0
        for f in fires:
            if math.hypot(pos[0] - f["c"][0], pos[1] - f["c"][1]) < f["R"]:
                zf = FUEL_Z
        if pos[2] > zf:
            pts.append(pos)
            sz.append(5.0 + 1.5 * r3)
            col.append((0.40, 0.66, 1.0, 0.85))
            continue
        # landed: time of landing and a short splash (2 droplets, 0.18 s)
        vz = v[2]
        h = p0[2] - zf
        tl = (vz + math.sqrt(max(vz * vz + 2 * g * h, 0.0))) / g
        b = a - tl
        if b < 0.18:
            L = p0 + v * tl + np.array([0, 0, -0.5 * g * tl * tl])
            for s in (0, 1):
                ang = 2 * math.pi * (r1 + 0.5 * s)
                vs = np.array([350.0 * math.cos(ang), 350.0 * math.sin(ang), 700.0 * (0.6 + 0.4 * r2)])
                ps = L + vs * b + np.array([0, 0, -0.5 * g * b * b])
                if ps[2] > zf - 1:
                    pts.append(ps)
                    sz.append(3.0)
                    col.append((0.75, 0.86, 1.0, 0.8 * (1 - b / 0.18)))
    return np.array(pts).reshape(-1, 3), np.array(sz), np.array(col).reshape(-1, 4)


# ------------------------------------------------------------------ renderer
class FireRenderer(A.Renderer):
    def __init__(self, data, fires):
        super().__init__(data)
        vtk = self.vtk
        self.fires = fires
        self.tag.SetInput("DRAGONDOG  fire-fighting CONCEPT simulation")
        self.note = vtk.vtkTextActor()
        npp = self.note.GetTextProperty()
        npp.SetFontSize(int(RH * 0.021))
        npp.SetColor(0.75, 0.08, 0.05)
        npp.SetBold(1)
        self.note.SetDisplayPosition(int(RW * 0.025), int(RH * 0.075))
        self.note.SetInput("CONCEPT: water tanks, pump, tube and mouth nozzle are NOT in the CAD / BOM (PROV).  "
                           "Demo-scale fires (gel fuel in steel pans), stand-off >= 0.45 m.")
        self.ren.AddViewProp(self.note)
        self.ren.SetBackground(0.62, 0.64, 0.68)
        self.ren.SetBackground2(0.90, 0.88, 0.86)
        # glyph systems
        self.sys = {}
        for name, amb, dif, spec in (("flame", 1.0, 0.0, 0.0), ("water", 0.35, 0.65, 0.6), ("steam", 0.75, 0.3, 0.0),
                                     ("smoke", 0.5, 0.5, 0.0)):
            pd = vtk.vtkPolyData()
            src = vtk.vtkSphereSource()
            src.SetRadius(0.5)
            src.SetThetaResolution(10 if name != "water" else 8)
            src.SetPhiResolution(8 if name != "water" else 6)
            m = vtk.vtkGlyph3DMapper()
            m.SetInputData(pd)
            m.SetSourceConnection(src.GetOutputPort())
            m.SetScaleArray("size")
            m.SetScaleModeToScaleByMagnitude()
            m.SetScalarModeToUsePointFieldData()
            m.SelectColorArray("rgba")
            m.SetColorModeToDirectScalars()
            m.ScalarVisibilityOn()
            a = vtk.vtkActor()
            a.SetMapper(m)
            pr = a.GetProperty()
            pr.SetAmbient(amb)
            pr.SetDiffuse(dif)
            pr.SetSpecular(spec)
            pr.SetSpecularPower(30)
            self.ren.AddActor(a)
            self.sys[name] = (pd, a)
        # pans, fuel beds, wet patches, fire lights
        self.fx = []
        for k, f in enumerate(fires):
            c = f["c"]
            pan = self._cyl(f["R"] + 6.0, 0.0, 26.0, c, (0.33, 0.34, 0.36), spec=0.5)
            rim = self._cyl(f["R"] + 8.0, 24.0, 27.0, c, (0.45, 0.46, 0.48), spec=0.6)
            fuel = self._cyl(f["R"], 26.0, FUEL_Z, c, (0.9, 0.35, 0.05))
            wet = self._cyl(1.0, 0.1, 0.6, c, (0.45, 0.47, 0.50))
            lt = vtk.vtkLight()
            lt.SetPositional(True)
            lt.SetConeAngle(180)
            lt.SetColor(1.0, 0.55, 0.2)
            lt.SetPosition(c[0], c[1], 160.0)
            lt.SetFocalPoint(c[0], c[1], 0.0)
            lt.SetAttenuationValues(1.0, 0.0, 1.5e-6)
            self.ren.AddLight(lt)
            self.fx.append(dict(pan=pan, rim=rim, fuel=fuel, wet=wet, light=lt))
        # concept payload (body frame / head frame actors, matrices set per frame)
        self.pay = []
        for sy in (1, -1):
            tk = self._hcyl(TANK_R, TANK_X0, TANK_X1, (0, sy * TANK_Y, TANK_Z), (0.80, 0.90, 0.98), op=0.42)
            wt = self._hcyl(TANK_R - 2.0, TANK_X0 + 2, TANK_X1 - 2, (0, sy * TANK_Y, TANK_Z), (0.20, 0.45, 0.95), op=0.85)
            caps = [self._hcyl(TANK_R + 0.6, xx - 3, xx + 3, (0, sy * TANK_Y, TANK_Z), (0.12, 0.12, 0.13))
                    for xx in (TANK_X0 + 22, TANK_X1 - 22)]
            self.pay.append(("body", tk, None))
            self.pay.append(("water", wt, sy))
            self.pay += [("body", c_, None) for c_ in caps]
        x0, x1, y0, y1, z0, z1 = PUMP_BOX
        self.pay.append(("body", self._box(x0, x1, y0, y1, z0, z1, (0.10, 0.10, 0.11)), None))
        self.pay.append(("body", self._hcyl(3.0, x1, x1 + 8, (0, 0, z1 - 6), (0.85, 0.68, 0.25)), None))
        self.pay.append(("head", self._hcyl(2.6, NOZ_REST[0] - 14, NOZ_REST[0], (0, 0, NOZ_REST[2]), (0.85, 0.68, 0.25)),
                         None))
        self.pay.append(("head", self._box(226, 236, -6, 6, 150.5, 157, (0.08, 0.08, 0.09)), None))   # flame sensor
        # tube: tanks -> pump -> neck -> head -> nozzle (polyline, recomputed per frame)
        self.tube_pd = vtk.vtkPolyData()
        tf = vtk.vtkTubeFilter()
        tf.SetInputData(self.tube_pd)
        tf.SetRadius(2.0)
        tf.SetNumberOfSides(10)
        tm = vtk.vtkPolyDataMapper()
        tm.SetInputConnection(tf.GetOutputPort())
        self.tube = vtk.vtkActor()
        self.tube.SetMapper(tm)
        self.tube.GetProperty().SetColor(0.88, 0.92, 0.96)
        self.tube.GetProperty().SetOpacity(0.9)
        self.ren.AddActor(self.tube)

    # --- simple solids
    def _actor(self, src, col, op=1.0, spec=0.2):
        vtk = self.vtk
        m = vtk.vtkPolyDataMapper()
        m.SetInputConnection(src.GetOutputPort())
        a = vtk.vtkActor()
        a.SetMapper(m)
        pr = a.GetProperty()
        pr.SetColor(*col)
        pr.SetOpacity(op)
        pr.SetSpecular(spec)
        pr.SetSpecularPower(30)
        self.ren.AddActor(a)
        return a

    def _cyl(self, r, z0, z1, c, col, spec=0.2):
        vtk = self.vtk
        s = vtk.vtkCylinderSource()
        s.SetRadius(1.0)
        s.SetHeight(1.0)
        s.SetResolution(48)
        a = self._actor(s, col, spec=spec)
        a.SetOrientation(90, 0, 0)                  # cylinder axis y -> z
        a.SetScale(r, 1.0, 1.0)
        a.SetScale(r, z1 - z0, r)
        a.SetPosition(c[0], c[1], 0.5 * (z0 + z1))
        a._geo = (r, z0, z1, c)
        return a

    def _hcyl(self, r, x0, x1, c, col, op=1.0):
        """cylinder along x (body frame), local geometry baked in a transform filter."""
        vtk = self.vtk
        s = vtk.vtkCylinderSource()
        s.SetRadius(r)
        s.SetHeight(x1 - x0)
        s.SetResolution(36)
        tr = vtk.vtkTransform()
        tr.Translate(0.5 * (x0 + x1), c[1], c[2])
        tr.RotateZ(-90)
        tf = vtk.vtkTransformPolyDataFilter()
        tf.SetInputConnection(s.GetOutputPort())
        tf.SetTransform(tr)
        a = self._actor(tf, col, op)
        a._um = vtk.vtkMatrix4x4()
        a.SetUserMatrix(a._um)
        return a

    def _box(self, x0, x1, y0, y1, z0, z1, col):
        vtk = self.vtk
        s = vtk.vtkCubeSource()
        s.SetBounds(x0, x1, y0, y1, z0, z1)
        a = self._actor(s, col)
        a._um = vtk.vtkMatrix4x4()
        a.SetUserMatrix(a._um)
        return a

    def _glyphs(self, name, pts, size, rgba):
        vtk = self.vtk
        from vtk.util.numpy_support import numpy_to_vtk
        pd, a = self.sys[name]
        if len(pts) == 0:
            a.SetVisibility(0)
            return
        a.SetVisibility(1)
        vp = vtk.vtkPoints()
        vp.SetData(numpy_to_vtk(np.ascontiguousarray(pts, dtype=np.float64), deep=True))
        pd.SetPoints(vp)
        s = numpy_to_vtk(np.ascontiguousarray(size, dtype=np.float64), deep=True)
        s.SetName("size")
        c = numpy_to_vtk(np.ascontiguousarray(np.clip(rgba * 255, 0, 255), dtype=np.uint8), deep=True)
        c.SetName("rgba")
        pdd = pd.GetPointData()
        pdd.RemoveArray("size")
        pdd.RemoveArray("rgba")
        pdd.AddArray(s)
        pdd.AddArray(c)
        pd.Modified()

    @staticmethod
    def _setm(um, M):
        for r in range(4):
            for c in range(4):
                um.SetElement(r, c, M[r, c])
        um.Modified()

    def effects(self, ts, tv, st, S_at):
        fires = self.fires
        P, Z, C = [], [], []
        for k, f in enumerate(fires):
            I = st["I"][k]
            p_, s_, c_ = flame_particles(f, k, I, tv)
            P.append(p_), Z.append(s_), C.append(c_)
            fx = self.fx[k]
            flick = 0.8 + 0.2 * math.sin(13.0 * tv + 2 * k) * math.sin(4.1 * tv + k)
            fx["light"].SetIntensity(1.3 * I * flick)
            fx["light"].SetSwitch(1 if I > 0.01 else 0)
            hot = I
            fx["fuel"].GetProperty().SetColor(0.12 + 0.78 * hot, 0.08 + 0.27 * hot * hot, 0.06 + 0.02 * hot)
            fx["fuel"].GetProperty().SetAmbient(0.15 + 0.7 * hot)
            v = st["vol"][k]
            r = min(f["R"] + 120.0, f["R"] + 8.0 + 5.5 * math.sqrt(v)) if v > 0.5 else 1.0
            r0, z0, z1, c = fx["wet"]._geo
            fx["wet"].SetScale(r, z1 - z0, r)
            fx["wet"].SetVisibility(1 if v > 0.5 else 0)
        self._glyphs("flame", np.vstack(P), np.concatenate(Z), np.vstack(C))
        P, Z, C = [], [], []
        for k, f in enumerate(fires):
            p_, s_, c_ = plume_particles(f, k, ts, tv, S_at, "steam")
            P.append(p_), Z.append(s_), C.append(c_)
        self._glyphs("steam", np.vstack(P), np.concatenate(Z), np.vstack(C))
        P, Z, C = [], [], []
        for k, f in enumerate(fires):
            p_, s_, c_ = plume_particles(f, k, ts, tv, S_at, "smoke")
            P.append(p_), Z.append(s_), C.append(c_)
        self._glyphs("smoke", np.vstack(P), np.concatenate(Z), np.vstack(C))
        p_, s_, c_ = water_particles(ts, S_at, fires)
        self._glyphs("water", p_, s_, c_)
        # payload matrices
        W = st["W"]
        Mh = W @ head_mat(*st["head"])
        lvl = st["tank"] / TANK_ML
        for kind, a, sy in self.pay:
            if kind == "body":
                self._setm(a._um, W)
            elif kind == "head":
                self._setm(a._um, Mh)
            else:                                   # water inside the tank: shrinks towards the bottom
                sc = max(lvl, 0.02)
                M = np.eye(4)
                M[2, 2] = sc
                M[1, 1] = 0.5 + 0.5 * sc
                M[2, 3] = (TANK_Z - (TANK_R - 2.0)) * (1 - sc)
                M[1, 3] = sy * TANK_Y * (1 - (0.5 + 0.5 * sc))
                self._setm(a._um, W @ M)
        # tube polyline
        My = W @ yaw_mat(st["head"][0])
        pts_body = [(TANK_X1 - 5, TANK_Y, TANK_Z - 8), (78, 14, 84), (PUMP_BOX[0], 6, 74)]
        pts_body2 = [(PUMP_BOX[1] + 8, 0, PUMP_BOX[5] - 6), (128, 0, 92)]
        pts_yaw = [(140, 26, 112), (150, 28, 130)]
        pts_head = [(175, 24, 150), (205, 4, 152), (240, 0, 140), (NOZ_REST[0] - 14, 0, NOZ_REST[2])]
        pw = [W[:3, :3] @ np.array(p) + W[:3, 3] for p in pts_body]
        pw += [W[:3, :3] @ np.array(p) + W[:3, 3] for p in pts_body2]
        pw += [My[:3, :3] @ np.array(p) + My[:3, 3] for p in pts_yaw]
        pw += [Mh[:3, :3] @ np.array(p) + Mh[:3, 3] for p in pts_head]
        vtk = self.vtk
        vp = vtk.vtkPoints()
        for p in pw:
            vp.InsertNextPoint(*p)
        ln = vtk.vtkCellArray()
        ln.InsertNextCell(len(pw))
        for i in range(len(pw)):
            ln.InsertCellPoint(i)
        self.tube_pd.SetPoints(vp)
        self.tube_pd.SetLines(ln)
        self.tube_pd.Modified()


# ------------------------------------------------------------------ frame states
def captions(ts):
    (a1, b1), (a2, b2), (a3, b3) = GAITS
    if ts < 3.8:
        return ("DragonDog - fire response (concept)",
                "IR flame sensor in the head scans and finds 3 demo fires; the eyes switch to alert (fast blink)")
    if ts < T_SPRAY1[0] - 1.2:
        return ("Approach fire 1 - creep walk 30 mm/s  (time-lapse 4x)",
                "Statically stable creep RL-FL-RR-FR; stops with the mouth nozzle 0.50 m from the pan")
    if ts < T_SPRAY1[1] + 0.8:
        return ("Fire 1 - water jet from the mouth",
                "6 V pump 0.4 L/min, 2 mm nozzle -> 2.1 m/s; head yaw / pitch solve the ballistic aim; body braced 8 mm lower")
    if ts < T_SPRAY2[0] - 1.2:
        return ("To fire 2 - creep walk 20 mm/s + turn 4 deg/s  (time-lapse 4x)", "Head keeps looking at the next fire")
    if ts < T_SPRAY2[1] + 0.8:
        return ("Fire 2 - fan spray", "Body still; only the head (2 x SG90) sweeps the jet +/- 6 deg across the pan")
    if ts < T_SPRAY3[0] - 1.2:
        return ("To fire 3 - creep walk 20 mm/s + turn 4 deg/s right  (time-lapse 4x)", "")
    if ts < T_SPRAY3[1] + 0.8:
        return ("Fire 3 - larger pan", "Yaw and pitch sweep cover the 230 mm pan; steam while the water hits the fire")
    return ("All fires out", "Shake, bow, tail wag; eyes back to idle glow")


def eye(ts):
    if ts < 1.0:
        return 60 / 255.0
    if ts < 4.6:                                    # alert: fast blink (concept mode, not in the firmware)
        return 1.0 if (ts % 0.4) < 0.2 else 0.15
    if ts < T_FIN[0] + 1.0:
        return 230 / 255.0
    return 60 / 255.0


def make_state(P, j, data, routes):
    S = P["S"]
    ts = P["vt"][j]
    tv = j / FPS
    i = min(int(round(ts * FPS)), P["nsim"] - 1)
    st = S[i]
    sim_keys = None
    rho = A.drum_rot(st["tail_d"], routes)
    return ts, tv, st, rho


def run_frames(j0, j1, path=None, png=False):
    P = pickle.load(open(SCR, "rb"))
    data = A.load_cache()
    A.GAITS[:] = GAITS
    A.T_END = T_END
    sim = FireSim(data)
    routes = data["routes"]
    R = FireRenderer(data, P["fires"])
    S = P["S"]
    nsim = P["nsim"]

    def S_at(te):
        return S[min(max(int(round(te * FPS)), 0), nsim - 1)]

    ff = None
    if not png:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-", "-vf", f"scale={OW}:{OH}:flags=lanczos",
                               "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", path],
                              stdin=subprocess.PIPE)
    t0 = time.time()
    frames = range(j0, j1) if not png else j0
    for c, j in enumerate(frames):
        ts, tv, st, rho = make_state(P, j, data, routes)
        mats = sim.parts(None, st["ang"], st["head"], st["tail_d"], *rho)
        parts = {k: (px, None, 1) for k, px in mats.items()}
        cab = {k: A.cable_points(routes, k, st["tail_d"], rho[0] if k in ("up", "down") else rho[1], 1.0)
               for k in ("up", "down", "left", "right")}
        R.effects(ts, tv, st, S_at)
        cam = P["cams"][j]
        speed = 4 if (j + 1 < len(P["vt"]) and P["vt"][j + 1] - ts > 2.5 / FPS) else 1
        I = st["I"]
        info = (f"sim t {ts:6.1f} s   {'>> 4x time-lapse' if speed > 1 else 'real time'}\n"
                f"pump {'ON ' if st['q'] > 0.5 else 'off'}  jet {V_JET * st['q']:.1f} m/s   tank {st['tank']:5.0f} / {TANK_ML:.0f} ml\n"
                f"fires  1: {100 * I[0]:3.0f} %   2: {100 * I[1]:3.0f} %   3: {100 * I[2]:3.0f} %\n"
                f"head yaw {st['head'][0]:+4.0f}  pitch {st['head'][1]:+4.0f} deg")
        fst = {"t": ts, "W": st["W"], "parts": parts, "cables": cab, "translucent": False, "peel": True,
               "ground": 1, "cam": cam, "cap": captions(ts), "info": info, "eye": eye(ts)}
        img = R.frame(fst)
        if png:
            p = os.path.join(VOUT, f"fire_preview_{tv:06.2f}.png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{RW}x{RH}", "-i", "-", "-vf", f"scale={OW}:{OH}:flags=lanczos", p],
                           input=img.tobytes())
            print("wrote", p, flush=True)
        else:
            ff.stdin.write(img.tobytes())
            if c % 60 == 0:
                print(f"[{j0}-{j1}] frame {j} ({(time.time() - t0) / (c + 1):.2f} s/frame)", flush=True)
    if ff:
        ff.stdin.close()
        ff.wait()


def write_plan():
    P = plan()
    with open(SCR, "wb") as f:
        pickle.dump(P, f)
    S, fires = P["S"], P["fires"]
    print(f"sim {T_END:.0f} s, video {len(P['vt']) / FPS:.1f} s ({len(P['vt'])} frames); "
          f"IK clamp events {P['clamped']}, max foot error {P['max_err']:.1f} mm")
    for k, f in enumerate(fires):
        print(f"fire {k + 1}: centre ({f['c'][0]:.0f}, {f['c'][1]:.0f}) mm, out at t = {f['out_t']}, "
              f"water on it {S[-1]['vol'][k]:.0f} ml")
    print(f"tank left {S[-1]['tank']:.0f} ml")
    hy = [s["head"] for s in S]
    print("head yaw range", min(h[0] for h in hy), max(h[0] for h in hy), "pitch", min(h[1] for h in hy), max(h[1] for h in hy))
    # closest approach of the body centre / snout to each fire before and after its spray
    for k, f in enumerate(fires):
        dmin = min(math.hypot(s["W"][0, 3] - f["c"][0], s["W"][1, 3] - f["c"][1]) for s in S)
        nmin = min(math.hypot(s["p"][0] - f["c"][0], s["p"][1] - f["c"][1]) for s in S)
        print(f"fire {k + 1}: min distance body centre {dmin:.0f} mm, nozzle {nmin:.0f} mm")
    return P


def main():
    os.makedirs(VOUT, exist_ok=True)
    if "--plan" in sys.argv or not os.path.exists(SCR) or "--replan" in sys.argv:
        P = write_plan()
        if "--plan" in sys.argv:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(8, 8))
            xy = np.array([s["W"][:2, 3] for s in P["S"]])
            ax.plot(xy[:, 0], xy[:, 1], "k-", lw=1)
            nz = np.array([s["p"][:2] for s in P["S"]])
            ax.plot(nz[:, 0], nz[:, 1], "b-", lw=0.6)
            for s in P["S"][::20]:
                if s.get("land") is not None:
                    ax.plot(s["land"][0], s["land"][1], "c.", ms=2)
            for f in P["fires"]:
                ax.add_patch(plt.Circle(f["c"][:2], f["R"], color="orange", alpha=0.6))
            ax.set_aspect("equal")
            ax.grid(alpha=0.3)
            fig.savefig(os.path.join(VOUT, "_fire_plan.png"), dpi=110)
            return
    if "--preview" in sys.argv:
        ts = [float(a) for a in sys.argv[sys.argv.index("--preview") + 1:]]
        run_frames([int(round(t * FPS)) for t in ts], None, png=True)
        return
    if "--range" in sys.argv:
        a = sys.argv.index("--range")
        run_frames(int(sys.argv[a + 1]), int(sys.argv[a + 2]), sys.argv[a + 3])
        return
    P = pickle.load(open(SCR, "rb"))
    n = len(P["vt"])
    nw = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    cuts = [round(n * j / nw) for j in range(nw + 1)]
    procs, parts = [], []
    for j in range(nw):
        p = os.path.join(VOUT, f"_fpart{j}.mp4")
        parts.append(p)
        procs.append(subprocess.Popen([sys.executable, __file__, "--range", str(cuts[j]), str(cuts[j + 1]), p]))
    rc = [p.wait() for p in procs]
    if any(rc):
        sys.exit(f"render failed: {rc}")
    lst = os.path.join(VOUT, "_fparts.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", MP4], check=True)
    for p in parts + [lst]:
        os.remove(p)
    print("video:", MP4, f"{n / FPS:.1f} s")


if __name__ == "__main__":
    main()
