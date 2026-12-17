"""DragonDog gait generator and static gait check (pure Python, no CAD). Reference for the programming manual
(out/DragonDog_Kinematics_Gaits_Manual.pdf), the MATLAB port (matlab/dragondog_gait_feet.m), the C++ port
(firmware/DragonDog/DragonDogKinematics.h) and the animation (animate.py).

Stateless: every foot target is a function of time only, so firmware can evaluate it at any tick.

Body frame B: X forward, Y left, Z up (kinematics.py). Leg order FL, FR, RL, RR.

Gaits
- CREEP (statically stable wave gait, the default at 2.98 kg): one leg in the air at a time, order
  RL -> FL -> (4-foot shift) -> RR -> FR -> (4-foot shift). Swing fraction s = 1/6 of the cycle per leg, so the duty
  factor is beta = 5/6. The body sways sideways (amplitude SWAY) towards the side whose legs stay down, during the
  two 4-foot phases, so the centre of mass stays inside the support triangle.
- TROT (diagonal pairs FL+RR / FR+RL): dynamic. At 2.98 kg it needs >= 102 % of MG996R stall at 6 V
  (out/mass_budget.md): kept for comparison and for a lighter / stronger build only.

Foot path relative to the body (per leg, body velocity twist (vx, vy, wz) constant over the cycle):
  stance (progress w 0 -> 1): p = N + d (1/2 - w)                     (straight line, foot fixed on the ground)
  swing  (progress u 0 -> 1): p = N - d/2 + d c(u) + z_hat h (1 - cos 2 pi u)/2,  c(u) = u - sin(2 pi u)/(2 pi)
  d = (vx - wz N_y, vy + wz N_x) * beta T        (stance travel of the foot relative to the body; small-angle turn)
The cycloid c(u) starts and ends with zero velocity, so the foot lifts and lands gently.

WALK stance (stage 9 gait study, this file): foot 20 mm outboard of the abduction axis and 155 mm below the hip axis,
under the hip-pitch axis: N = (+-132, +-53, -135) in the body frame, joint angles about (-26.2, 34.1, -65.7) deg.
With the real support-load share (two diagonal feet carry ~W/2 each while a leg swings) the STAND pose
(-15, 40, -80) peaks at 75-88 % of MG996R stall at 6 V in the creep; the WALK stance peaks at 48-57 %.
"""
import math

import kinematics as K

LEGS = ("FL", "FR", "RL", "RR")

# ---- stances ---------------------------------------------------------------------------------------------------
WALK_Y_OUT = 20.0                 # PROV: foot centre outboard of the abduction axis (mm); track 106 mm ~ body 105
WALK_DEPTH = 155.0                # PROV: foot centre below the hip / abduction axes (mm): body-frame z = -135
STAND_T = (-15.0, 40.0, -80.0)    # standing pose of stage 9 (mass_budget.md), feet wider
LOW_LOAD_T = (-14.7, 32.5, -62.7)
HOME_T = (0.0, 40.0, -80.0)       # CAD reference pose (not a standing pose at 2.98 kg)

# ---- gait parameters (PROV: tune on the robot) ------------------------------------------------------------------
CREEP = dict(T=3.0,               # s, full cycle
             s=1.0 / 6.0,         # swing fraction per leg  -> duty factor beta = 5/6
             lift={"RL": 0.0, "FL": 1.0 / 6.0, "RR": 3.0 / 6.0, "FR": 4.0 / 6.0},   # lift-off phase per leg
             h=20.0,              # mm, step height
             sway=24.0)           # mm, lateral body shift amplitude
TROT = dict(T=0.6, s=0.4, lift={"FL": 0.0, "RR": 0.0, "FR": 0.5, "RL": 0.5}, h=25.0, sway=0.0)

COM = (0.0, 0.0)                  # PROV: centre of mass (x, y) in the body frame; measure on the robot
MASS = 2.983                      # kg, out/mass_budget.md
G0 = 9.81
STALL = (0.94, 1.08)              # N m, MG996R at 4.8 V / 6 V
SPEED = (353.0, 428.0)            # deg/s, MG996R no load at 4.8 V / 6 V (0.17 / 0.14 s per 60 deg)
EPS = 1e-9                        # phase tolerance (no two legs in the air at a shared boundary)


def sstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def cyc(u):
    """Cycloid progress 0 -> 1 with zero end velocities."""
    return u - math.sin(2 * math.pi * u) / (2 * math.pi)


def walk_feet():
    """WALK stance: body-frame foot centres."""
    out = {}
    for lg, (sx, sy) in K.LEGS.items():
        hx, hy, hz = K.hip_origin(lg)
        out[lg] = (hx, sy * (K.Y_A + WALK_Y_OUT), hz - WALK_DEPTH)
    return out


def nominal(t=None):
    """Nominal (mid-stance) feet: the WALK stance, or the FK of joint angles t."""
    if t is None:
        return walk_feet()
    return {lg: K.fk(lg, *t) for lg in LEGS}


WALK_T = K.ik("FL", *walk_feet()["FL"])


def sway(phi, g=CREEP):
    """Lateral body offset (mm, + = left) at gait phase phi (0..1). Left legs swing in [0, 2/6): body right (-);
    right legs swing in [3/6, 5/6): body left (+). Transitions in the 4-foot phases [2/6, 3/6) and [5/6, 1)."""
    A = g["sway"]
    if A == 0:
        return 0.0
    phi %= 1.0
    if phi < 2 / 6:
        return -A
    if phi < 3 / 6:
        return -A + 2 * A * sstep((phi - 2 / 6) * 6)
    if phi < 5 / 6:
        return A
    return A - 2 * A * sstep((phi - 5 / 6) * 6)


def leg_state(lg, phi, g=CREEP):
    """(in_swing, progress) of leg lg at gait phase phi."""
    psi = (phi - g["lift"][lg]) % 1.0
    if psi > 1.0 - EPS:
        psi = 0.0
    if psi < g["s"] - EPS:
        return True, psi / g["s"]
    return False, max(0.0, psi - g["s"]) / (1 - g["s"])


def feet(t, v=(30.0, 0.0, 0.0), g=CREEP, N=None, with_sway=True):
    """Body-frame foot targets {leg: (x, y, z)} at time t for body twist v = (vx mm/s, vy mm/s, wz deg/s).
    The body sway is applied as a lateral shift of every foot by -sway (the body moves, the feet stay)."""
    N = N or nominal()
    T, s = g["T"], g["s"]
    beta = 1 - s
    phi = (t / T) % 1.0
    ys = sway(phi, g) if with_sway else 0.0
    vx, vy, wz = v[0], v[1], math.radians(v[2])
    out = {}
    for lg in LEGS:
        nx, ny, nz = N[lg]
        dx, dy = (vx - wz * ny) * beta * T, (vy + wz * nx) * beta * T
        sw, u = leg_state(lg, phi, g)
        if sw:
            c = cyc(u)
            x, y = nx - dx / 2 + dx * c, ny - dy / 2 + dy * c
            z = nz + g["h"] * (1 - math.cos(2 * math.pi * u)) / 2
        else:
            x, y, z = nx + dx * (0.5 - u), ny + dy * (0.5 - u), nz
        out[lg] = (x, y - ys, z)
    return out


def swing_set(t, g=CREEP):
    phi = (t / g["T"]) % 1.0
    return {lg for lg in LEGS if leg_state(lg, phi, g)[0]}


def support_margin(fp, swing, com=COM):
    """Static stability margin (mm): distance from the CoM projection to the nearest edge of the support polygon of
    the stance feet (positive inside). fp: body-frame feet, swing: set of legs in the air."""
    order = ["FL", "FR", "RR", "RL"]                     # convex order around the body
    pts = [fp[lg][:2] for lg in order if lg not in swing]
    if len(pts) < 3:
        return -float("inf")
    cx, cy = com
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1 if area > 0 else -1
    m = float("inf")
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        m = min(m, sgn * ((x2 - x1) * (cy - y1) - (y2 - y1) * (cx - x1)) / L)
    return m


def _solve3(A, b):
    """3x3 linear solve (Cramer)."""
    def det(M):
        return (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
                + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
    D = det(A)
    out = []
    for j in range(3):
        M = [row[:] for row in A]
        for i in range(3):
            M[i][j] = b[i]
        out.append(det(M) / D)
    return out


def foot_forces(fp, swing, com=COM, W=MASS * G0):
    """Static vertical foot forces (N). 3 feet: unique. 4 feet: minimum-norm solution f = A^T (A A^T)^-1 b."""
    st = [lg for lg in LEGS if lg not in swing]
    rows = [[1.0] * len(st), [fp[lg][0] for lg in st], [fp[lg][1] for lg in st]]
    b = [W, W * com[0], W * com[1]]
    if len(st) == 3:
        f = _solve3(rows, b)
    else:
        AAt = [[sum(rows[i][k] * rows[j][k] for k in range(len(st))) for j in range(3)] for i in range(3)]
        lam = _solve3(AAt, b)
        f = [sum(rows[i][k] * lam[i] for i in range(3)) for k in range(len(st))]
    return dict(zip(st, f))


def jacobian_body(lg, q):
    """Analytic body-frame Jacobian dp/dtheta (mm/rad) of leg lg at joint angles q (deg)."""
    sx, sy = K.LEGS[lg]
    t1, t2, t3 = (math.radians(a) for a in q)
    s1, c1 = math.sin(t1), math.cos(t1)
    u = K.L2 * math.sin(t2) + K.L3 * math.sin(t2 + t3)
    v = K.L2 * math.cos(t2) + K.L3 * math.cos(t2 + t3)
    s23, c23 = math.sin(t2 + t3), math.cos(t2 + t3)
    Jq = [[0.0, v, K.L3 * c23],
          [-K.L1 * s1 + v * c1, -u * s1, -K.L3 * s23 * s1],
          [K.L1 * c1 + v * s1, u * c1, K.L3 * s23 * c1]]
    m = (-1.0, float(sy), 1.0)
    return [[m[i] * Jq[i][j] for j in range(3)] for i in range(3)]


def joint_torque(lg, q, fz):
    """Static joint torques (N m) for a vertical foot load fz (N): tau = J^T (0, 0, -fz) / 1000."""
    J = jacobian_body(lg, q)
    return [-J[2][j] * fz / 1000.0 for j in range(3)]


def analyse(v=(30.0, 0.0, 0.0), g=CREEP, n=600, com=COM, N=None):
    """One cycle: min stability margin, joint ranges, max joint speeds, peak static torques, peak foot force."""
    N = N or nominal()
    T = g["T"]
    res = dict(min_margin=float("inf"), qmin=[1e9] * 3, qmax=[-1e9] * 3, wmax=[0.0] * 3, tau=[0.0] * 3, fmax=0.0,
               reach=True, limits=True, series=[])
    prev = None
    for i in range(n + 1):
        t = T * i / n
        fp = feet(t, v, g, N)
        sw = swing_set(t, g)
        m = support_margin(fp, sw, com) if len(sw) <= 1 else float("nan")
        if len(sw) <= 1:
            res["min_margin"] = min(res["min_margin"], m)
        try:
            q = {lg: K.ik(lg, *fp[lg]) for lg in LEGS}
        except ValueError:
            res["reach"] = False
            return res
        res["limits"] &= all(K.within_limits(q[lg]) for lg in LEGS)
        f = foot_forces(fp, sw, com) if len(sw) <= 1 else {}
        for lg in LEGS:
            for j in range(3):
                res["qmin"][j], res["qmax"][j] = min(res["qmin"][j], q[lg][j]), max(res["qmax"][j], q[lg][j])
            if lg in f:
                res["fmax"] = max(res["fmax"], f[lg])
                tq = joint_torque(lg, q[lg], f[lg])
                res["tau"] = [max(a, abs(b)) for a, b in zip(res["tau"], tq)]
        if prev is not None:
            for lg in LEGS:
                for j in range(3):
                    res["wmax"][j] = max(res["wmax"][j], abs(q[lg][j] - prev[lg][j]) / (T / n))
        prev = q
        res["series"].append((t, m, sorted(sw)))
    return res


CASES = (("forward 30 mm/s", (30.0, 0.0, 0.0)), ("backward 30 mm/s", (-30.0, 0.0, 0.0)),
         ("sideways left 10 mm/s", (0.0, 10.0, 0.0)), ("sideways right 10 mm/s", (0.0, -10.0, 0.0)),
         ("turn left 5 deg/s", (0.0, 0.0, 5.0)), ("walk + turn 20 mm/s, 4 deg/s", (20.0, 0.0, 4.0)),
         ("step in place", (0.0, 0.0, 0.0)))


def report(g=CREEP, N=None, name="creep", out=print):
    rows = []
    for cname, v in CASES:
        r = analyse(v, g, N=N)
        rows.append((cname, v, r))
        if not r["reach"]:
            out(f"{name} {cname:28s} OUT OF REACH")
            continue
        pct = [100 * a / STALL[1] for a in r["tau"]]
        out(f"{name} {cname:28s} margin {r['min_margin']:5.1f} mm  limits {'ok' if r['limits'] else 'NO'}  "
            f"q {[round(a, 1) for a in r['qmin']]}..{[round(a, 1) for a in r['qmax']]}  "
            f"w {[round(a) for a in r['wmax']]} deg/s  tau {[round(a, 2) for a in r['tau']]} N m "
            f"= {[round(a) for a in pct]} % (6 V)  fmax {r['fmax']:.1f} N")
    return rows


def standing_torques(N=None, com=COM):
    N = N or nominal()
    f = foot_forces(N, set(), com)
    return {lg: joint_torque(lg, K.ik(lg, *N[lg]), f[lg]) for lg in LEGS}, f


def export_reference(path):
    """CSV reference for the MATLAB and C++ ports: case, t, vx, vy, wz, then per leg x y z th1 th2 th3, then the
    support margin (NaN with 4 feet down is replaced by the 4-foot margin)."""
    import csv
    rows = []
    for ci, (_, v) in enumerate(CASES):
        for i in range(0, 61):
            t = CREEP["T"] * i / 20.0 * 0.333 + 0.0137 * ci       # irregular times across ~1 cycle
            fp = feet(t, v)
            q = {lg: K.ik(lg, *fp[lg]) for lg in LEGS}
            row = [ci, t, *v]
            for lg in LEGS:
                row += [*fp[lg], *q[lg]]
            row.append(support_margin(fp, swing_set(t)))
            rows.append(row)
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([[f"{x:.10g}" for x in r] for r in rows])
    return len(rows)


if __name__ == "__main__":
    import os
    import sys
    if "--export-ref" in sys.argv:
        here = os.path.dirname(os.path.abspath(__file__))
        n = export_reference(os.path.join(here, "matlab", "ref_gait.csv"))
        print("matlab/ref_gait.csv rows:", n)
        sys.exit(0)
    print(f"WALK stance feet {walk_feet()['FL']}  joint angles {tuple(round(a, 2) for a in WALK_T)}")
    tq, f = standing_torques()
    print(f"standing (4 feet, W/4 = {f['FL']:.2f} N): FL torques {[round(a, 3) for a in tq['FL']]} N m")
    print("--- WALK stance")
    report()
    print("--- STAND stance (for comparison)")
    report(N=nominal(STAND_T), name="STAND")
    for dx in (-15, 15):
        r = analyse((30, 0, 0), com=(dx, 0))
        print(f"  CoM x {dx:+d} mm: forward margin {r['min_margin']:.1f}, tau {[round(a, 2) for a in r['tau']]}")
    r = analyse((90.0, 0, 0), TROT)
    print("trot 90 mm/s: reach", r["reach"], "limits", r["limits"], "w max", [round(a) for a in r["wmax"]])
