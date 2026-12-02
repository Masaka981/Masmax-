"""
Geneva kinematics and exact 2-D profile definitions.

Conventions (plan view, looking down -Z):
  * Driver axis O_d at (X_DRIVER, 0), wheel axis O_w at (X_WHEEL, 0).
  * Driver turns counter-clockwise.  theta = driver angle of the pin measured
    from the +X axis (pin pointing at O_w when theta = 0).
  * Wheel angle psi = 0 is the locked (dwell) orientation: slots at
    30 + 60k deg, concave locking arcs centred on 60k deg (one faces O_d at 180).
  * Engagement for -60 <= theta <= +60 ; the wheel turns clockwise by 60 deg
    per driver revolution.
"""
import math
import numpy as np
import params as P

C, R, n = P.CENTRE_DIST, P.CRANK_R, P.N_SLOTS
LAM = R / C
ENGAGE_HALF = 90.0 - 180.0 / n          # 60 deg


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def pin_xy(theta_deg):
    t = math.radians(theta_deg)
    return (P.X_DRIVER + R * math.cos(t), R * math.sin(t))


def wheel_angle(theta_deg):
    """Absolute wheel angle (deg) for driver angle theta measured from start
    of motion theta=-180 (mid dwell). Returns cumulative angle (negative = CW)."""
    turns = math.floor((theta_deg + 180.0) / 360.0)
    t = wrap180(theta_deg)
    base = -60.0 * turns
    if t < -ENGAGE_HALF:
        return base
    if t > ENGAGE_HALF:
        return base - 60.0
    tr = math.radians(t)
    # angle of pin as seen from O_w, minus the slot angle at entry (210 deg)
    px, py = R * math.cos(tr) - C, R * math.sin(tr)
    ang = math.degrees(math.atan2(py, px)) % 360.0
    return base + (ang - 210.0)


def kinematics(theta_deg):
    """Return (beta, omega_ratio, alpha_ratio) in the engaged zone, using the
    classical closed forms; beta = output rotation from slot-centre line."""
    t = math.radians(theta_deg)
    den = 1 - 2 * LAM * math.cos(t) + LAM ** 2
    beta = math.degrees(math.atan2(LAM * math.sin(t), 1 - LAM * math.cos(t)))
    w = LAM * (math.cos(t) - LAM) / den
    a = LAM * math.sin(t) * (LAM ** 2 - 1) / den ** 2
    return beta, w, a


# ------------------------------------------------------------- slot geometry
SLOT_HALF = P.SLOT_W / 2.0
R_SLOT_END_CENTRE = (C - R) - (P.SLOT_BOTTOM_CLEAR - (P.SLOT_W - P.PIN_D) / 2.0)
R_SLOT_END = R_SLOT_END_CENTRE - SLOT_HALF
R_MOUTH_WALL = math.sqrt(P.WHEEL_R ** 2 - SLOT_HALF ** 2)


def slot_polygon_local():
    """Slot outline in a frame with +X along the slot centre line (wheel centre
    at origin). Closed polygon of the straight part incl. mouth chamfer; the
    rounded end is a circle of radius SLOT_HALF at R_SLOT_END_CENTRE."""
    ch = P.SLOT_MOUTH_CHAMFER
    xo = P.WHEEL_R + 5.0
    return [(R_SLOT_END_CENTRE, -SLOT_HALF),
            (R_MOUTH_WALL - ch, -SLOT_HALF),
            (R_MOUTH_WALL, -SLOT_HALF - ch),
            (xo, -SLOT_HALF - ch),
            (xo, SLOT_HALF + ch),
            (R_MOUTH_WALL, SLOT_HALF + ch),
            (R_MOUTH_WALL - ch, SLOT_HALF),
            (R_SLOT_END_CENTRE, SLOT_HALF)]


def slot_angles():
    return [180.0 / n + k * 360.0 / n for k in range(n)]


def lock_arc_angles():
    return [k * 360.0 / n for k in range(n)]


def horn_geometry():
    """Intersection of a slot wall with the adjacent locking arc: returns
    (tip radius from O_w, minimum horn width) for documentation."""
    # slot at +30 deg, wall nearer the 0-deg bisector is offset -SLOT_HALF
    a = math.radians(180.0 / n)
    d = np.array([math.cos(a), math.sin(a)])
    nrm = np.array([math.sin(a), -math.cos(a)])
    best = None
    for s in np.linspace(R_SLOT_END_CENTRE, P.WHEEL_R, 20001):
        p = s * d + SLOT_HALF * nrm
        if math.hypot(p[0] - C, p[1]) <= P.LOCK_ARC_R:
            best = (s, p)
            break
    if best is None:
        return None
    s, p = best
    return {"tip_point": (float(p[0]), float(p[1])), "tip_radius": float(np.hypot(*p)),
            "distance_along_slot": float(s)}


# ------------------------------------------------------------- shapely models
def shapely_models(res=256):
    from shapely.geometry import Point, Polygon
    from shapely import affinity
    from shapely.ops import unary_union
    wheel = Point(0, 0).buffer(P.WHEEL_R, res)
    cuts = []
    for a in slot_angles():
        poly = unary_union([Polygon(slot_polygon_local()),
                            Point(R_SLOT_END_CENTRE, 0).buffer(SLOT_HALF, res)])
        cuts.append(affinity.rotate(poly, a, origin=(0, 0)))
    for a in lock_arc_angles():
        cuts.append(Point(C * math.cos(math.radians(a)), C * math.sin(math.radians(a)))
                    .buffer(P.LOCK_ARC_R, res))
    wheel = wheel.difference(unary_union(cuts))
    cam = Point(0, 0).buffer(P.LOCK_CAM_R, res).difference(Point(C, 0).buffer(P.RELIEF_R, res))
    pin = Point(R, 0).buffer(P.PIN_D / 2.0, res)
    shaft = Point(0, 0).buffer(P.SHAFT_BODY_D / 2.0, res)
    return wheel, cam, pin, shaft


def place(models, theta, psi):
    from shapely import affinity
    wheel, cam, pin, shaft = models
    w = affinity.translate(affinity.rotate(wheel, psi, origin=(0, 0)), P.X_WHEEL, 0)
    c = affinity.translate(affinity.rotate(cam, theta, origin=(0, 0)), P.X_DRIVER, 0)
    p = affinity.translate(affinity.rotate(pin, theta, origin=(0, 0)), P.X_DRIVER, 0)
    s = affinity.translate(shaft, P.X_DRIVER, 0)
    return w, c, p, s
