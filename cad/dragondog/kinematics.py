"""DragonDog kinematics (pure Python, no CAD dependency): 3-DOF legs, 2-DOF head, 2-axis continuum tail.

Body frame B: origin on the body centreline at the underside of the hip stations,
X forward, Y left, Z up (mm, degrees at the API, radians inside).

LEGS (stage 4: Go2-style side shoulders, ALL KNEES POINT BACKWARD). Leg signs: sx = +1 front / -1 rear,
sy = +1 left / -1 right. Joint angles mean the same thing on every leg:
  theta1 hip abduction  (+ = foot away from the body's sagittal plane)
  theta2 hip pitch      (+ = thigh swings BACKWARD, on every leg)
  theta3 knee           (0 = straight; negative = flexed, knee points backward, foot moves forward)
Zero pose: thigh and shank straight down, leg plane vertical.

Leg-plane kinematics (fk_leg, relative to the hip origin, "u" positive = backward):
  u = L2 sin t2 + L3 sin(t2+t3),  v = L2 cos t2 + L3 cos(t2+t3)
  q = ( u,  L1 cos t1 + v sin t1,  L1 sin t1 - v cos t1 )
Body frame: p_B = H_leg + diag(-1, sy, 1) * q,  H_leg = (sx X_H, sy Y_A, Z_A).
Front and rear legs are the same mechanism shifted along X (not mirrored), so the knees of all four legs point back.
"""
import math

try:
    import params as P
    L1, L2, L3 = P.L1, P.L2, P.L3
    X_H, Y_A, Z_A, BETA = P.X_H, P.Y_A, P.Z_A, P.BETA
except Exception:  # standalone use
    L1, L2, L3, X_H, Y_A, Z_A, BETA = 86.4, 75.0, 80.0, 132.0, 33.0, 20.0, 175.0

LEGS = {"FL": (1, 1), "FR": (1, -1), "RL": (-1, 1), "RR": (-1, -1)}

# Joint limits (deg). Set from the CAD collision sweep and the parallelogram (build.py writes the final ones
# into out/joint_limits.md); these defaults are the conservative design values.
LIMITS = {"theta1": (-40.0, 25.0), "theta2": (-35.0, 130.0), "theta3": (-130.0, -20.0)}  # from CAD sweep (out/joint_limits.md)
TAIL_LIMITS = {"up": 1.0, "up-left": 1.0, "left": 0.6, "down-left": 0.8, "down": 1.0, "down-right": 0.8, "right": 0.6,
               "up-right": 1.0}  # max fraction of full cable travel per bend direction (CAD sweep, out/joint_limits.md)


def hip_origin(leg):
    sx, sy = LEGS[leg]
    return (sx * X_H, sy * Y_A, Z_A)


def fk_leg(t1, t2, t3, l1=L1, l2=L2, l3=L3):
    """Leg-plane foot position q = (u backward, lateral outward, z) relative to the hip origin. Angles in degrees."""
    a1, a2, a3 = (math.radians(a) for a in (t1, t2, t3))
    x = l2 * math.sin(a2) + l3 * math.sin(a2 + a3)
    v = l2 * math.cos(a2) + l3 * math.cos(a2 + a3)
    y = l1 * math.cos(a1) + v * math.sin(a1)
    z = l1 * math.sin(a1) - v * math.cos(a1)
    return (x, y, z)


def fk(leg, t1, t2, t3):
    """Foot position in the body frame."""
    sx, sy = LEGS[leg]
    hx, hy, hz = hip_origin(leg)
    u, y, z = fk_leg(t1, t2, t3)
    return (hx - u, hy + sy * y, hz + z)


def ik_leg(x, y, z, l1=L1, l2=L2, l3=L3):
    """Inverse of fk_leg (knee-flexed branch theta3 <= 0, foot below the hip-pitch axis in the leg plane, v > 0).
    Returns degrees or raises ValueError."""
    d2 = y * y + z * z
    if d2 < l1 * l1:
        raise ValueError("target inside the abduction cylinder")
    v = math.sqrt(d2 - l1 * l1)
    t1 = math.atan2(z, y) - math.atan2(-v, l1)
    c3 = (x * x + v * v - l2 * l2 - l3 * l3) / (2 * l2 * l3)
    if c3 > 1 + 1e-9 or c3 < -1 - 1e-9:
        raise ValueError("target out of reach")
    t3 = -math.acos(max(-1.0, min(1.0, c3)))
    t2 = math.atan2(x, v) - math.atan2(l3 * math.sin(t3), l2 + l3 * math.cos(t3))
    t1 = (t1 + math.pi) % (2 * math.pi) - math.pi
    return tuple(math.degrees(a) for a in (t1, t2, t3))


def ik(leg, px, py, pz):
    """Body-frame foot target -> joint angles for that leg."""
    sx, sy = LEGS[leg]
    hx, hy, hz = hip_origin(leg)
    return ik_leg(-(px - hx), sy * (py - hy), pz - hz)


def within_limits(t, limits=LIMITS):
    return all(limits[k][0] - 1e-6 <= v <= limits[k][1] + 1e-6 for k, v in zip(("theta1", "theta2", "theta3"), t))


def knee_crank_angle(t3):
    """Parallelogram: knee-servo crank angle relative to the thigh = theta3 + BETA (deg).
    Must stay inside 25..155 deg (away from the 0/180 deg dead points)."""
    return t3 + BETA


def joint_to_servo(t, dirs=(1, 1, 1), offs=(0.0, 0.0, 0.0), t2_neutral=40.0):
    """Logical joint angles -> servo command angles (0..180, 90 = neutral). dirs/offs come from calibration.
    Servo 1: 90 at theta1 = 0. Servo 2: 90 at theta2 = t2_neutral. Servo 3: 90 when the crank is at 90 deg
    to the thigh (psi = 90), i.e. linear in theta3 because the knee servo rides on the thigh."""
    t1, t2, t3 = t
    s1 = 90 + dirs[0] * t1 + offs[0]
    s2 = 90 + dirs[1] * (t2 - t2_neutral) + offs[1]
    s3 = 90 + dirs[2] * (knee_crank_angle(t3) - 90.0) + offs[2]
    return (s1, s2, s3)


def jacobian_leg(t1, t2, t3, h=1e-4):
    """Numerical 3x3 Jacobian d(p)/d(theta) [mm/deg] of fk_leg."""
    base = fk_leg(t1, t2, t3)
    J = [[0.0] * 3 for _ in range(3)]
    for j in range(3):
        q = [t1, t2, t3]
        q[j] += h
        p = fk_leg(*q)
        for i in range(3):
            J[i][j] = (p[i] - base[i]) / h
    return J


# ------------------------------------------------------------------ head (2-DOF: yaw then pitch, 2 x SG90)
try:
    NECK_X, PITCH_X, PITCH_Z = P.NECK_X, P.PITCH_X, P.PITCH_Z
    HEAD_LIMITS = dict(P.HEAD_LIM)
except Exception:
    NECK_X, PITCH_X, PITCH_Z = 150.0, 164.0, 136.0
    HEAD_LIMITS = {"yaw": (-45.0, 45.0), "pitch": (-30.0, 25.0)}


def head_fk(yaw, pitch, a=0.0, b=0.0, c=0.0):
    """Body-frame position of a head-frame point (a forward, b left, c up from the pitch axis).
    yaw + = nose left (about +Z through x = NECK_X), pitch + = nose up (about the Y line through (PITCH_X, PITCH_Z)).
    p = Tz(NECK_X) Rz(yaw) Tz(-NECK_X) * [ (PITCH_X, 0, PITCH_Z) + Ry(-pitch) (a, b, c) ]"""
    py, pp = math.radians(yaw), math.radians(pitch)
    x = PITCH_X + a * math.cos(pp) - c * math.sin(pp)
    z = PITCH_Z + a * math.sin(pp) + c * math.cos(pp)
    y = b
    dx = x - NECK_X
    return (NECK_X + dx * math.cos(py) - y * math.sin(py), dx * math.sin(py) + y * math.cos(py), z)


def head_look_at(px, py, pz, a_eye=42.0, c_eye=6.5):
    """Yaw/pitch that point the head's a-axis at a body-frame target (ignores the small eye offset in c)."""
    yaw = math.degrees(math.atan2(py, px - NECK_X))
    r = math.hypot(px - NECK_X, py) - (PITCH_X - NECK_X)
    pitch = math.degrees(math.atan2(pz - PITCH_Z, r))
    return yaw, pitch


def head_to_servo(yaw, pitch, dirs=(1, 1), offs=(0.0, 0.0)):
    """SG90 commands (0..180, 90 = head straight ahead and level)."""
    return (90 + dirs[0] * yaw + offs[0], 90 + dirs[1] * pitch + offs[1])


# ------------------------------------------------------------------ tail (2-axis cable-driven continuum, 2 servos)
try:
    TAIL = dict(N=int(P.TAIL_N), Q=P.TAIL_Q, L0=P.TAIL_L0, D0=P.TAIL_D0, STOP=P.TAIL_STOP, RC=P.TAIL_RC,
                Z=P.TAIL_Z, BASE_L=P.TAIL_BASE_L, ANGLE=P.TAIL_ANGLE, DRUM_R=P.TAIL_DRUM_R, X0=P.BODY_LEN / 2)
except Exception:
    TAIL = dict(N=10, Q=0.92, L0=24.0, D0=26.0, STOP=16.0, RC=0.36, Z=46.0, BASE_L=16.0, ANGLE=0.0, DRUM_R=12.0,
                X0=140.0)


def tail_cable_full():
    """Cable displacement (mm) that brings every joint to its stop (full curl)."""
    T = TAIL
    return sum(T["RC"] * T["D0"] * T["Q"] ** k * math.radians(T["STOP"]) for k in range(T["N"]))


def tail_joint_angles(d_up, d_left):
    """Cable displacements (mm, + = up / left cable pulled in, its opposite paid out) -> joint bends.
    Model: joint k carries the cable moment T * r_k (r_k = RC D0 Q^k) against the TPU core stiffness
    k_k ~ d_k^4 ~ Q^(4k), so it bends in proportion to w_k = Q^(-3k) (tip-first curling, octopus-like) until it
    reaches its wedge stop STOP; the cable displacement is sum r_k theta_k. Bends of the two cable pairs add as a
    vector (the stops are cones), so all joints bend in the common direction psi.
    Returns (thetas_deg[N], psi_deg) with psi 0 = up, 90 = left, 180 = down, 270 = right."""
    T = TAIL
    N, Q = T["N"], T["Q"]
    r = [T["RC"] * T["D0"] * Q ** k for k in range(N)]
    w = [Q ** (-3 * k) for k in range(N)]
    stop = math.radians(T["STOP"])
    d = math.hypot(d_up, d_left)
    psi = math.degrees(math.atan2(d_left, d_up)) % 360.0
    if d < 1e-12:
        return [0.0] * N, 0.0
    if d >= sum(ri * stop for ri in r):
        return [T["STOP"]] * N, psi
    lo, hi = 0.0, stop / min(w)
    for _ in range(80):
        s = (lo + hi) / 2
        if sum(ri * min(stop, s * wi) for ri, wi in zip(r, w)) < d:
            lo = s
        else:
            hi = s
    return [math.degrees(min(stop, lo * wi)) for wi in w], psi


def _rot(axis, ang, v):
    """Rodrigues rotation of vector v about unit axis by ang (rad)."""
    ax, ay, az = axis
    c, s = math.cos(ang), math.sin(ang)
    dot = ax * v[0] + ay * v[1] + az * v[2]
    cr = (ay * v[2] - az * v[1], az * v[0] - ax * v[2], ax * v[1] - ay * v[0])
    return tuple(v[i] * c + cr[i] * s + axis[i] * dot * (1 - c) for i in range(3))


def tail_fk(thetas, psi):
    """Body-frame positions of joints 0..N (joint N = distal end of the last segment) for joint bends thetas (deg)
    in direction psi (deg). Tail root axis points backward, rising ANGLE deg; joint 0 is BASE_L behind the rear
    end wall at height Z."""
    T = TAIL
    a = math.radians(T["ANGLE"])
    d = (-math.cos(a), 0.0, math.sin(a))                 # tail axis
    n = (math.sin(a), 0.0, math.cos(a))                  # up, perpendicular to the axis
    left = (0.0, 1.0, 0.0)
    pp = math.radians(psi)
    b = tuple(math.cos(pp) * n[i] + math.sin(pp) * left[i] for i in range(3))
    axis = (d[1] * b[2] - d[2] * b[1], d[2] * b[0] - d[0] * b[2], d[0] * b[1] - d[1] * b[0])
    p = (-T["X0"] - T["BASE_L"], 0.0, T["Z"])
    out = [p]
    for k in range(T["N"]):
        d = _rot(axis, math.radians(thetas[k]), d)
        L = T["L0"] * T["Q"] ** k
        p = tuple(p[i] + L * d[i] for i in range(3))
        out.append(p)
    return out


def tail_servo_to_cable(s_ud, s_lr, dirs=(1, 1)):
    """Tail servo commands (deg, 90 = neutral/straight) -> cable displacements (mm) on the drum."""
    R = TAIL["DRUM_R"]
    return (dirs[0] * R * math.radians(s_ud - 90.0), dirs[1] * R * math.radians(s_lr - 90.0))


def tail_cable_to_servo(d_up, d_left, dirs=(1, 1)):
    R = TAIL["DRUM_R"]
    return (90.0 + dirs[0] * math.degrees(d_up / R), 90.0 + dirs[1] * math.degrees(d_left / R))


if __name__ == "__main__":
    import random
    random.seed(1)
    worst = 0.0
    for _ in range(20000):
        t = (random.uniform(*LIMITS["theta1"]), random.uniform(*LIMITS["theta2"]), random.uniform(*LIMITS["theta3"]))
        a2, a3 = math.radians(t[1]), math.radians(t[2])
        if L2 * math.cos(a2) + L3 * math.cos(a2 + a3) <= 1.0:
            continue  # foot above the hip-pitch axis: outside the walking workspace (IK branch assumes v > 0)
        for leg in LEGS:
            p = fk(leg, *t)
            q = ik(leg, *p)
            worst = max(worst, max(abs(a - b) for a, b in zip(t, q)))
    print(f"FK->IK round trip over all 4 legs: max angle error {worst:.2e} deg")
    assert worst < 1e-6
    tip = head_fk(0, 0, 95, 0, -2.5)
    print("head nose tip at yaw=pitch=0:", tuple(round(v, 1) for v in tip))
    y, p = head_look_at(*head_fk(20, -10, 300, 0, 0))
    print(f"head look-at round trip: yaw {y:.3f} (20), pitch {p:.3f} (-10)")
    print(f"tail: full-curl cable travel {tail_cable_full():.1f} mm; drum {TAIL['DRUM_R']} mm -> "
          f"{math.degrees(tail_cable_full() / TAIL['DRUM_R']):.0f} deg servo travel")
    for frac in (0.25, 0.5, 1.0):
        th, ps = tail_joint_angles(frac * tail_cable_full(), 0.0)
        tip = tail_fk(th, ps)[-1]
        print(f"  up-curl {frac:.0%}: joint bends {[round(t, 1) for t in th]}, tip {tuple(round(v, 1) for v in tip)}")
