"""DragonDog 3-DOF leg kinematics (pure Python, no CAD dependency).

Body frame B: origin on the body centreline at the underside of the hip stations,
X forward, Y left, Z up (mm, degrees at the API, radians inside).

Each leg is a mirror image of the front-left (FL) leg. Leg signs: sx = +1 front / -1 rear,
sy = +1 left / -1 right. Joint angles mean the same thing on every leg:
  theta1 hip abduction  (+ = foot away from the body's sagittal plane)
  theta2 hip pitch      (+ = thigh swings away from the body centre: forward on front legs, backward on rear)
  theta3 knee           (0 = straight; negative = flexed, foot moves back towards the body centre)
Zero pose: thigh and shank straight down, leg plane vertical.

FL forward kinematics (relative to the hip origin H = (X_H, Y_A, Z_A)):
  p_leg = [ L2 sin t2 + L3 sin(t2+t3),  L1,  -(L2 cos t2 + L3 cos(t2+t3)) ]
  p     = Rx(t1) * p_leg
Other legs: p_B = H_B + diag(sx, sy, 1) * p_FL(t1, t2, t3).
"""
import math

try:
    import params as P
    L1, L2, L3 = P.L1, P.L2, P.L3
    X_H, Y_A, Z_A, BETA = P.X_H, P.Y_A, P.Z_A, P.BETA
except Exception:  # standalone use
    L1, L2, L3, X_H, Y_A, Z_A, BETA = 56.4, 75.0, 80.0, 183.25, 33.0, 20.0, 175.0

LEGS = {"FL": (1, 1), "FR": (1, -1), "RL": (-1, 1), "RR": (-1, -1)}

# Joint limits (deg). Set from the CAD collision sweep and the parallelogram (build.py writes the final ones
# into out/joint_limits.md); these defaults are the conservative design values.
LIMITS = {"theta1": (-35.0, 25.0), "theta2": (-45.0, 105.0), "theta3": (-130.0, -20.0)}  # from CAD sweep


def hip_origin(leg):
    sx, sy = LEGS[leg]
    return (sx * X_H, sy * Y_A, Z_A)


def fk_leg(t1, t2, t3, l1=L1, l2=L2, l3=L3):
    """FL-frame foot position relative to the hip origin. Angles in degrees."""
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
    x, y, z = fk_leg(t1, t2, t3)
    return (hx + sx * x, hy + sy * y, hz + z)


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
    return ik_leg(sx * (px - hx), sy * (py - hy), pz - hz)


def within_limits(t, limits=LIMITS):
    return all(limits[k][0] - 1e-6 <= v <= limits[k][1] + 1e-6 for k, v in zip(("theta1", "theta2", "theta3"), t))


def knee_crank_angle(t3):
    """Parallelogram: knee-servo crank angle relative to the thigh = theta3 + BETA (deg).
    Must stay inside 25..155 deg (away from the 0/180 deg dead points)."""
    return t3 + BETA


def joint_to_servo(t, dirs=(1, 1, 1), offs=(0.0, 0.0, 0.0), t2_neutral=35.0):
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
