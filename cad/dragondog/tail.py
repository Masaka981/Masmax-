"""DragonDog stage 4: actuated 2-axis continuum tail (octopus-arm / SpiRob inspired).

Structure
  * TAIL_N rigid printed segments whose length and diameter shrink by the constant ratio TAIL_Q from root to tip
    (a discrete logarithmic spiral when fully curled, as in SpiRob arms).
  * Joint k (k = 0 .. N-1) joins segment k (k = 0: the tail mount) to segment k+1. The child's convex spherical knob
    (radius TAIL_RK * D_k) sits in the parent's concave socket: a ball joint that can bend in ANY direction.
  * The faces around the knob are cones that open by TAIL_STOP in total (wedge gap). The faces meet at exactly
    TAIL_STOP of bend in any direction: a hard stop per joint, as in the SpiRob wedge gaps.
  * Four Dyneema cables at 90 deg (up, left, down, right) at radius TAIL_RC * D run from the drive drums through PTFE
    Bowden sheaths, through the rear end wall and every segment, and are knotted in the last segment.
  * A tapered TPU core (diameter TAIL_CORE_D0 * Q^k) runs through all segments. It holds the stack together, pulls
    the tail straight when the cables relax, and makes the tip softer than the root (EI ~ d^4), so the tail curls
    tip-first like an octopus arm.
  * Drive: 2 x SG90-size servos (MG90S recommended) in a cassette in the rear station's central well. Servo UD
    drives the up/down cable pair; servo LR drives the left/right pair. Each pair is wound in opposite directions
    on one drum (radius TAIL_DRUM_R), so one cable is pulled in as the other pays out.

Local tail frame: u along the tail (root -> tip), w lateral, v up. tail_to_body() maps it onto the robot:
u -> backward (and up by TAIL_ANGLE), robot-left = local -w, v -> up.
"""
import math
import cadquery as cq
from params import *  # noqa: F401,F403
from parts import box, zcyl, nut_slot
from head_tail import S, cl, U, sg90, sg90_horn, SG_C_X, SG_EAR_HOLE

C = 0.3
CLR_SOCK = 0.25                                           # knob-to-socket radial clearance
W = math.radians(TAIL_STOP / 2.0)                         # wedge half-angle (each face)


def seg_len(j):
    """Length of segment j (1..N), joint j-1 -> joint j."""
    return TAIL_L0 * TAIL_Q ** (j - 1)


def s_joint(k):
    """u of joint k (0..N); joint N = distal end of the last segment."""
    return sum(seg_len(j) for j in range(1, k + 1))


def d_joint(k):
    return TAIL_D0 * TAIL_Q ** k


def r_cable(k):
    return TAIL_RC * d_joint(k)


def r_knob(k):
    return TAIL_RK * d_joint(k)


TAIL_REACH = s_joint(TAIL_N) + 2.6 * d_joint(TAIL_N)       # joint 0 -> spade tip
J0_BODY = (-(BODY_LEN / 2) - TAIL_BASE_L, 0.0, TAIL_Z)     # joint 0 in the body frame


def tail_to_body(s):
    s = S(s).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -TAIL_ANGLE)
    s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 180)
    return s.translate(cq.Vector(*J0_BODY))


# ------------------------------------------------------------------ segment profile (revolved about the u axis)
def _arc(cu, r, a0, a1, n=10):
    return [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _outer_r(j, u):
    """Outer radius of segment j at u: linear taper + slight organic bulge."""
    u0, u1 = s_joint(j - 1), s_joint(j)
    t = (u - u0) / (u1 - u0)
    r = (d_joint(j - 1) + (d_joint(j) - d_joint(j - 1)) * t) / 2
    return r + 0.05 * d_joint(j - 1) * math.sin(math.pi * max(0.0, min(1.0, t)))


def _profile(j, knob=True, socket=True, tip=False):
    """Revolve profile (u, rho). Both wedge faces are cones with their apex ON the joint centre (u = u_k, rho = 0):
    u - u_k = +/- rho tan W. Bending the child by 2W about the joint centre lays its face exactly onto the parent's,
    so the stop acts over the whole face at TAIL_STOP in any direction."""
    u0, u1 = s_joint(j - 1), s_joint(j)
    rk0, rk1 = r_knob(j - 1), r_knob(j)
    tw = math.tan(W)
    a_w = math.degrees(W)
    pts = []
    if knob:
        pts += _arc(u0, rk0, 180, 90 - a_w)                               # knob up to the face cone
    else:
        pts += [(u0, 0.0), (u0 + rk0 * tw, rk0)]
    rho = pts[-1][1]
    while rho + 0.2 < _outer_r(j, u0 + (rho + 0.2) * tw):
        rho += 0.2
    up = u0 + rho * tw
    pts.append((up, _outer_r(j, up)))
    n = 12
    if tip:
        ud = u1
        pts += [(up + (ud - up) * i / n, _outer_r(j, up + (ud - up) * i / n)) for i in range(1, n + 1)]
        pts += [(u1 + 0.5 * d_joint(j), 0.42 * d_joint(j)), (u1 + 0.9 * d_joint(j), 0.0)]
        return pts
    rs = rk1 + CLR_SOCK
    rho = rs * math.cos(W)
    while rho + 0.2 < _outer_r(j, u1 - (rho + 0.2) * tw):
        rho += 0.2
    ud = u1 - rho * tw
    pts += [(up + (ud - up) * i / n, _outer_r(j, up + (ud - up) * i / n)) for i in range(1, n + 1)]
    if socket:
        pts += _arc(u1, rs, 90 + a_w, 180)
    else:
        pts += [(u1 - rs * math.sin(W), rs * math.cos(W)), (u1, 0.0)]
    return pts


def _revolve(pts):
    return S(cq.Workplane("XY").polyline(pts).close().revolve(360, (0, 0, 0), (1, 0, 0)))


CABLE_HOLE_MAX = 3.0     # stage 8 (asked): cable holes up to 3 mm for thicker cord
CABLE_HOLE_MIN = 2.2     # stage 8: 1.5 mm cord + 0.7 (was 1.8); wins over the skin rule in segments 9-10 (skin 0.6-0.7)
CABLE_WALL = 0.8         # min wall between a cable hole and the outer skin (2 perimeters at 0.4)


def cable_hole_d(j):
    """Cable-hole diameter in segment j: CABLE_HOLE_MAX where the outer wall stays >= CABLE_WALL, smaller towards the
    tip (the tail tapers to 11 mm, where a 3 mm hole would leave a 0.2 mm skin). Rounded down to 0.1 mm."""
    a, b = j - 1, j
    skin = min(_outer_r(j, s_joint(a) + 0.5) - r_cable(a), _outer_r(j, s_joint(b) - 0.5) - r_cable(b))
    d = math.floor(10 * 2 * (skin - CABLE_WALL)) / 10
    return max(CABLE_HOLE_MIN, min(CABLE_HOLE_MAX, d))


def _cable_holes(j, extend=0.0, d=None):
    """4 slanted holes from r_cable(j-1) at joint j-1 to r_cable(j) at joint j (up, left, down, right)."""
    d = cable_hole_d(j) if d is None else d
    u0, u1 = s_joint(j - 1) - extend, s_joint(j) + extend
    out = []
    for a in (0, 90, 180, 270):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        p0 = cq.Vector(u0, -sa * r_cable(j - 1), ca * r_cable(j - 1))
        p1 = cq.Vector(u1, -sa * r_cable(j), ca * r_cable(j))
        out.append(cq.Solid.makeCylinder(d / 2, (p1 - p0).Length, p0, p1 - p0))
    return out


def _core_bore(j, extend=1.0):
    d0 = TAIL_CORE_D0 * TAIL_Q ** (j - 1) + 0.6
    u0, u1 = s_joint(j - 1) - r_knob(j - 1) - extend, s_joint(j) + extend
    return cq.Solid.makeCone(d0 / 2, (d0 * TAIL_Q) / 2, u1 - u0, cq.Vector(u0, 0, 0), cq.Vector(1, 0, 0))


def _fin(j):
    """Dragon dorsal spine on top of segment j (thin, raked back; clears its neighbours at full up-curl)."""
    u0, u1 = s_joint(j - 1), s_joint(j)
    L = u1 - u0
    a, b = u0 + 0.22 * L, u0 + 0.70 * L
    za, zb = _outer_r(j, a) - 1.2, _outer_r(j, b) - 1.2
    h = 0.42 * d_joint(j - 1)
    t = max(1.6, 0.09 * d_joint(j - 1))
    return S(cq.Workplane("XZ", origin=(0, t / 2, 0)).polyline([(a, za), (b, zb), (b + 0.12 * L, zb + h)])
             .close().extrude(t))


def tail_segment(j):
    """Segment j (1..N) in the local frame."""
    last = j == TAIL_N
    s = _revolve(_profile(j, socket=not last, tip=last))
    s = s.fuse(_fin(j))
    for h in _cable_holes(j, extend=0.5):
        s = s.cut(h)
    s = s.cut(_core_bore(j))
    if last:                                                              # spade (dragon tail tip) + knot pocket
        u1 = s_joint(j)
        d = d_joint(j)
        sp = (cq.Workplane("XY", origin=(0, 0, -1.6))
              .polyline([(u1 - 2, -0.25 * d), (u1 + 0.4 * d, -1.25 * d), (u1 + 0.9 * d, -0.7 * d),
                         (u1 + 2.6 * d, 0.0), (u1 + 0.9 * d, 0.7 * d), (u1 + 0.4 * d, 1.25 * d),
                         (u1 - 2, 0.25 * d)]).close().extrude(3.2))
        s = s.fuse(S(sp))
        for a in (0, 90, 180, 270):                  # stage 6: cable exits + knot seats (replace the inner pocket)
            dv = cq.Vector(0, -math.sin(math.radians(a)), math.cos(math.radians(a)))
            ue = u1 - KNOT_DU
            ro = _outer_r(j, ue)
            p0 = cq.Vector(ue, 0, 0) + dv * (r_cable(j) - 0.6)
            s = s.cut(cq.Solid.makeCylinder(cable_hole_d(j) / 2, ro - r_cable(j) + 2.0, p0, dv))
            s = s.cut(cq.Solid.makeCylinder(2.0, 3.5, cq.Vector(ue, 0, 0) + dv * (ro - 1.6), dv))   # knot seat (stage 8: d4)
    return cl(s)


KNOT_DU = 2.0                                             # cable exit (knot) distance before the last joint


# ------------------------------------------------------------------ tail mount (static, on the rear end wall)
MOUNT_FLANGE = (12.5, 30.0, 62.0)                         # half-width, z0, z1 of the end-wall flange
MOUNT_FL_T = 6.0                                          # stage 6: flange 4 -> 6 mm (M3 nut slots)
TAIL_MOUNT_SCREWS = ((8.0, 35.0), (-8.0, 35.0), (8.0, 57.0), (-8.0, 57.0))   # (y, z) body frame, M3 from the well


def tail_mount():
    """Flange on the rear end wall (4 x M3 x 10 from inside the station well into nuts in the 6 mm flange) + root cone ending in the
    socket and wedge face of joint 0; Bowden-sheath stops for the 4 cables; TPU-core anchor (M2 cross pin)."""
    L = TAIL_BASE_L
    rk = r_knob(0) + CLR_SOCK
    R0 = d_joint(0) / 2
    rho = R0 + 1.0
    ud = -rho * math.tan(W)
    pts = [(-L + 4.0, 0.0), (-L + 4.0, R0 + 1.5), (ud - 2.0, R0 + 1.0), (ud, rho)] + \
        _arc(0.0, rk, 90 + math.degrees(W), 180)
    body = _revolve(pts)
    fl = S(box(-L, -L + MOUNT_FL_T + 0.01, -MOUNT_FLANGE[0], MOUNT_FLANGE[0],
               MOUNT_FLANGE[1] - TAIL_Z, MOUNT_FLANGE[2] - TAIL_Z).edges("|X").fillet(3.0))
    m = body.fuse(fl)
    for a in (0, 90, 180, 270):                                           # cable + sheath stop
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        y, z = -sa * r_cable(0), ca * r_cable(0)
        m = m.cut(cq.Solid.makeCylinder(EYE_ID / 2 + 0.1, L + 2, cq.Vector(-L - 1, y, z), cq.Vector(1, 0, 0)))  # 2.2
        m = m.cut(cq.Solid.makeCylinder(LINER_HOLE / 2, 6.2, cq.Vector(-L - 0.01, y, z), cq.Vector(1, 0, 0)))   # 3.2
    m = m.cut(cq.Solid.makeCylinder((TAIL_CORE_D0 + 0.6) / 2, L + 2, cq.Vector(-L + 3.0, 0, 0), cq.Vector(1, 0, 0)))
    m = m.cut(cq.Solid.makeCylinder(1.1, 40, cq.Vector(-L + 8.0, -20, 0), cq.Vector(0, 1, 0)))       # core pin
    for y, z in TAIL_MOUNT_SCREWS:                       # local: -w = robot left -> y_local = -y. Stage 6: M3 x 10
        yl, zl = -y, z - TAIL_Z                          # from the well + nut slid in from the flange side edge
        m = m.cut(cq.Solid.makeCylinder(M3_CLR / 2, MOUNT_FL_T + 0.02, cq.Vector(-L - 0.01, yl, zl), cq.Vector(1, 0, 0)))
        m = m.cut(nut_slot("x", (-L + MOUNT_FL_T / 2, yl, zl), "+y" if yl > 0 else "-y",
                           (MOUNT_FLANGE[0] + 1.0) * (1 if yl > 0 else -1)).val())
    return cl(m)


# ------------------------------------------------------------------ drive cassette (static, in the rear well)
WELL = (-X_HSG0, -X_SV_BOT, Y_A - SV_W / 2 - 3)   # x_min, x_max, half-width of the rear central well
DRUM_T = 8.0
SERVO_A = (-X_SV_BOT - 12.5, 23.0)  # UD servo: (spline x, case-bottom z); spline at +y. Stage 6: raised 5 -> 23 so
                                    # drum A runs ABOVE the LR servo + drum B (its cables used to cross servo B)
SERVO_B = (-X_SV_BOT - 34.0, 14.0)  # LR servo (near the end wall): spline at -y
SPL_Y = -SG_C_X                # 5.35: spline offset from the case centre (case centred on y = 0)


def _place(s, x, z0, flip):
    """SG90 local frame (spline +Z at origin, case towards -X) -> standing in the well, long axis along Y."""
    s = S(s).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90 if not flip else -90)
    return s.translate(cq.Vector(x, SPL_Y if not flip else -SPL_Y, z0 + SG_H_SPL))


GROOVE_DZ = (2.0, 6.0)                   # groove heights above the drum bottom (lower, upper)
CABLE_D = 1.5                            # stage 8 (given): 1.5 mm cord (was 0.8 mm Dyneema / PE braid)
GROOVE_W = CABLE_D + 0.7                 # stage 8: drum groove width 1.6 -> 2.2
GROOVE_FLOOR_R = TAIL_DRUM_R - 1.6       # stage 8: groove floor radius 11.2 -> 10.4 (groove 1.6 deep: cord fully sunk)
R_CAB = GROOVE_FLOOR_R + CABLE_D / 2     # cable centre radius on the drum (11.15; was 11.6)
ANCHOR_R = 7.8                           # anchor hole radius in the drum (stage 8: 8.5 -> 7.8, room for the knot seat)
ANCHOR_D = (CABLE_D + 0.5, CABLE_D + 0.7, 4.4)   # stage 8: radial hole, vertical hole, knot seat diameters
WRAP = 200.0                             # wrap at zero pose (deg): >= 99 deg left at full pay-out, <= 301 at full take-up


def drum(x, y, z0, anchors=()):
    """Cable drum on the horn: two grooves (one per cable of the pair). Stage 6: per cable an anchor = radial hole
    from the groove floor + vertical hole up to the top face (cable knotted on top). anchors: (deg, groove index)."""
    d = zcyl(2 * TAIL_DRUM_R, z0, z0 + DRUM_T, x=x, y=y)
    for dz in GROOVE_DZ:
        zg = z0 + dz
        d = d.cut(zcyl(2 * TAIL_DRUM_R + 2, zg - GROOVE_W / 2, zg + GROOVE_W / 2, x=x, y=y).cut(   # stage 8: 2.2 wide
            zcyl(2 * GROOVE_FLOOR_R, zg - GROOVE_W / 2 - 0.1, zg + GROOVE_W / 2 + 0.1, x=x, y=y)))  # cable leaves <= 5 deg
    d = d.cut(zcyl(7.4, z0 - 0.01, z0 + 1.6, x=x, y=y)).cut(zcyl(2.2, z0, z0 + DRUM_T + 0.01, x=x, y=y))
    d = S(d)
    for ang, gi in anchors:
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        zg = z0 + GROOVE_DZ[gi]
        d = d.cut(cq.Solid.makeCylinder(ANCHOR_D[0] / 2, R_CAB - ANCHOR_R + 0.5, cq.Vector(x + c * ANCHOR_R, y + sn * ANCHOR_R, zg),
                                        cq.Vector(c, sn, 0)))
        d = d.cut(cq.Solid.makeCylinder(ANCHOR_D[1] / 2, z0 + DRUM_T - zg + 1.0, cq.Vector(x + c * ANCHOR_R, y + sn * ANCHOR_R, zg - 1.0),
                                        cq.Vector(0, 0, 1)))
        d = d.cut(cq.Solid.makeCylinder(ANCHOR_D[2] / 2, 1.5, cq.Vector(x + c * ANCHOR_R, y + sn * ANCHOR_R, z0 + DRUM_T - 1.3),
                                        cq.Vector(0, 0, 1)))                                        # knot seat
    return d


TW_LEAD = (4.4, 6.6)     # stage 7: tower lead window width x height (below the 8 mm deep M2 ear-screw pilot hole)


def drive_parts():
    """{name: shape} in the body frame: cassette frame, 2 servos, 2 horns, 2 drums."""
    out = {}
    x0, x1, hw = WELL
    zf = 3.0
    xa, za = SERVO_A
    xb, zb = SERVO_B
    frame = box(x0 + 0.4, x1 - 0.4, -hw + 0.4, hw - 0.4, zf, zf + 2.0)
    for (x, z0) in ((xa, za), (xb, zb)):
        frame = frame.union(box(x - SG_W / 2 - 2.5, x + SG_W / 2 + 2.5, -SG_EAR_LEN / 2 - 1, SG_EAR_LEN / 2 + 1,
                                zf, z0 + SG_EAR_Z))
        frame = frame.cut(box(x - SG_W / 2 - C, x + SG_W / 2 + C, -SG_L / 2 - C, SG_L / 2 + C, z0, z0 + 40))
        for s_ in (-1, 1):
            frame = frame.cut(zcyl(1.6, z0 + SG_EAR_Z - 8, z0 + SG_EAR_Z + 0.01, x=x, y=s_ * SG_EAR_HOLE))
            # stage 7: lead window low in both tower end walls (the SG90/MG90S lead end is PROV): the lead is threaded
            # out through it before the servo is lowered, so the lead never blocks the drop-in
            frame = frame.cut(box(x - TW_LEAD[0] / 2, x + TW_LEAD[0] / 2, *sorted((s_ * (SG_L / 2 + C - 0.01),
                                  s_ * (SG_EAR_LEN / 2 + 1.01))), z0 - 0.01, z0 + TW_LEAD[1]))
    # stage 7: notches in the plate at the inner end of the well: the rear abduction leads come out of their floor
    # grooves (|y| 19..34) here and rise between tower A and the end wall
    for s_ in (-1, 1):
        frame = frame.cut(box(x1 - 4.0, x1 - 0.39, *sorted((s_ * 12.0, s_ * (hw - 0.39))), zf - 0.01, zf + 2.01))
    # stage 6: eyelet post for the DOWN cable (turns it from drum A's plane down past drum B), on tower A
    ex, ey, ez = EYELET
    post = box(ex - EYE_L, ex, ey - 2.6, min(hw - 0.4, ey + 2.6), zf, ez + 3.0).edges("|X").fillet(1.0)
    frame = frame.union(post)
    frame = frame.cut(cq.Solid.makeCylinder(LINER_HOLE / 2, EYE_L + 0.2, cq.Vector(ex - EYE_L - 0.1, ey, ez), cq.Vector(1, 0, 0)))
    out["tail_cassette"] = S(frame)
    out["tail_servo_UD"] = _place(sg90(), xa, za, False)
    out["tail_servo_LR"] = _place(sg90(), xb, zb, True)
    out["tail_horn_UD"] = _place(sg90_horn(), xa, za, False)
    out["tail_horn_LR"] = _place(sg90_horn(), xb, zb, True)
    R = cable_routes()
    anc = {k: [(r["anchor_deg"], r["groove"]) for r in R.values() if r["drum"] == k] for k in ("UD", "LR")}
    out["tail_drum_UD"] = drum(xa, SPL_Y, za + SG_H_SPL + SG_HORN_T, anc["UD"])
    out["tail_drum_LR"] = drum(xb, -SPL_Y, zb + SG_H_SPL + SG_HORN_T, anc["LR"])
    out["tail_eyelet"] = _tube(cq.Vector(ex - EYE_L, ey, ez), cq.Vector(1, 0, 0), EYE_L)
    for k, r in R.items():
        out[f"tail_liner_{k}"] = _tube(cq.Vector(LINER_X[0], r["hole"][0], r["hole"][1]), cq.Vector(-1, 0, 0),
                                       LINER_X[0] - LINER_X[1])
    return out


# ------------------------------------------------------------------ stage 6: cables (how each thread runs)
EYE_OD, EYE_ID, EYE_L = 3.0, 2.0, 5.0      # PTFE tube stub (same tube as the liners). Stage 8: 2.5 x 1 -> 3 x 2 (1.5 cord)
LINER_HOLE = EYE_OD + 0.2                  # stage 8: end-wall liner holes, mount sheath stops and eyelet bore: 3.2
EYELET = (-X_SV_BOT - 12.5 - 9.5, SPL_Y + R_CAB, SERVO_A[1] + SG_H_SPL + SG_HORN_T + GROOVE_DZ[0])  # exit face (x, y, z)
LINER_X = (-X_EW_IN + 0.5, -(BODY_LEN / 2) - 6.0)   # PTFE liner: end-wall inner face -> sheath stop in the tail mount


def _tube(p, d, L, od=EYE_OD, idd=EYE_ID):
    return cq.Solid.makeCylinder(od / 2, L, p, d).cut(cq.Solid.makeCylinder(idd / 2, L, p, d))


def _tangent(c, r, p, side):
    """Tangent point on circle (centre c, radius r, plan) of the line to point p; side +1 = larger-y point."""
    dx, dy = p[0] - c[0], p[1] - c[1]
    dd = math.hypot(dx, dy)
    phi, al = math.atan2(dy, dx), math.acos(r / dd)
    t = [phi + al, phi - al]
    pts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a), math.degrees(a)) for a in t]
    return max(pts, key=lambda q: q[1]) if side > 0 else min(pts, key=lambda q: q[1])


def cable_routes():
    """The 4 cables at zero pose (body frame). Each: drum centre, groove, wrap sense, tangent point, anchor angle, the
    straight runs to the end-wall hole and the hole (y, z). Drum A (UD, high, near the body centre), drum B (LR, low,
    near the end wall). +y-side cables wrap CCW (seen from above), -y-side cables CW, so turning a drum pays one cable
    of the pair out and takes the other in."""
    xa, za = SERVO_A
    xb, zb = SERVO_B
    ca, cb = (xa, SPL_Y), (xb, -SPL_Y)
    zda, zdb = za + SG_H_SPL + SG_HORN_T, zb + SG_H_SPL + SG_HORN_T
    rr = TAIL_RC * TAIL_D0
    holes = {"up": (0.0, TAIL_Z + rr), "left": (rr, TAIL_Z), "down": (0.0, TAIL_Z - rr), "right": (-rr, TAIL_Z)}
    spec = {  # cable: drum, centre, drum bottom z, groove, side, via points before the hole
        "up": ("UD", ca, zda, 1, -1, []),
        "down": ("UD", ca, zda, 0, +1, [(EYELET[0] - EYE_L, EYELET[1], EYELET[2])]),
        "left": ("LR", cb, zdb, 1, +1, []),
        "right": ("LR", cb, zdb, 0, -1, []),
    }
    out = {}
    for k, (dr, c, z0, gi, side, via) in spec.items():
        zg = z0 + GROOVE_DZ[gi]
        hy, hz = holes[k]
        first = via[0] if via else (LINER_X[0], hy, hz)
        tx, ty, tdeg = _tangent(c, R_CAB, first, side)
        anchor = tdeg - side * WRAP
        pts = [(tx, ty, zg)] + ([(EYELET[0], EYELET[1], EYELET[2])] if via else []) + via + [(LINER_X[0], hy, hz)]
        out[k] = {"drum": dr, "centre": c, "z_groove": zg, "groove": gi, "side": side, "tangent_deg": tdeg,
                  "anchor_deg": anchor, "top": z0 + DRUM_T, "pts": pts, "hole": (hy, hz),
                  "angle": {"up": 0, "left": 90, "down": 180, "right": 270}[k]}
    return out


def _rot(p, c, ax, deg):
    """Rotate point p about the axis through c with direction ax (right hand), like Shape.rotate."""
    a = math.radians(deg)
    v = p - c
    k = ax.normalized()
    return c + v * math.cos(a) + k.cross(v) * math.sin(a) + k * (k.dot(v) * (1 - math.cos(a)))


def _seg_pt(j, P, thetas, psi):
    """Local point P carried by segment j (joints 0..j-1 bent) -> body frame."""
    ax = joint_axis(psi)
    for k in reversed(range(j)):
        if abs(thetas[k]) > 1e-9:
            c = cq.Vector(s_joint(k), 0, 0)
            P = _rot(P, c, ax, thetas[k])
    return _l2b(P)


def _l2b(P):
    q = _rot(P, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -TAIL_ANGLE)
    q = _rot(q, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 180)
    return q + cq.Vector(*J0_BODY)


def _rod(a, b, d=CABLE_D):
    v = b - a
    return cq.Solid.makeCylinder(d / 2, v.Length, a, v) if v.Length > 1e-6 else None


def _ball(p, d=CABLE_D):
    return cq.Solid.makeSphere(d / 2, p, angleDegrees1=-90, angleDegrees2=90)


def cable_path(k, thetas=None, psi=0.0):
    """Body-frame polyline of cable k from its tangent point on the drum to the knot, for a tail pose."""
    thetas = thetas or [0.0] * TAIL_N
    r = cable_routes()[k]
    a = math.radians(r["angle"])
    dv = cq.Vector(0, -math.sin(a), math.cos(a))
    pts = [cq.Vector(*p) for p in r["pts"]]
    L = TAIL_BASE_L
    tw = math.tan(W)
    pts.append(_l2b(cq.Vector(-L + 6.0, 0, 0) + dv * r_cable(0)))           # sheath stop end (mount, static)
    pts.append(_l2b(cq.Vector(-r_cable(0) * tw, 0, 0) + dv * r_cable(0)))   # leaves the mount's wedge face
    for j in range(1, TAIL_N + 1):
        # the hole is straight from (s_j-1, r_j-1) to (s_j, r_j); the cable is inside it between the two wedge-face
        # cones u = s_j-1 + rho tan W (proximal) and u = s_j - rho tan W (distal); across each joint it runs free
        u0_, u1_, r0_, r1_ = s_joint(j - 1), s_joint(j), r_cable(j - 1), r_cable(j)
        du, dr = u1_ - u0_, r1_ - r0_
        t0 = r0_ * tw / (du - dr * tw)
        t1 = (du - r0_ * tw) / (du + dr * tw)
        if j == TAIL_N:
            t1 = (du - KNOT_DU) / du
        p0 = cq.Vector(u0_ + t0 * du, 0, 0) + dv * (r0_ + t0 * dr)
        p1 = cq.Vector(u0_ + t1 * du, 0, 0) + dv * (r0_ + t1 * dr)
        pts.append(_seg_pt(j, p0, thetas, psi))
        pts.append(_seg_pt(j, p1, thetas, psi))
    j = TAIL_N
    ue = s_joint(j) - KNOT_DU
    knot = _seg_pt(j, cq.Vector(ue, 0, 0) + dv * (_outer_r(j, ue) - 0.5), thetas, psi)
    pts.append(knot)
    return pts, knot


def cable_solids(k, thetas=None, psi=0.0):
    """Cable k as solids: anchor + wrap in the drum groove, straight runs, sheath/liner, through the tail, knot."""
    r = cable_routes()[k]
    (cx, cy), zg, side = r["centre"], r["z_groove"], r["side"]
    parts_ = []
    # anchor (vertical hole to the top face, knot on top) + radial leg + wrap arc in the groove
    an = math.radians(r["anchor_deg"])
    pa = cq.Vector(cx + ANCHOR_R * math.cos(an), cy + ANCHOR_R * math.sin(an), zg)
    pw = cq.Vector(cx + R_CAB * math.cos(an), cy + R_CAB * math.sin(an), zg)
    top = cq.Vector(pa.x, pa.y, r["top"] - 0.15)
    parts_ += [_rod(pa, top), _rod(pa, pw), _ball(pa), _ball(pw), cq.Solid.makeSphere(1.1, top)]
    a0 = r["anchor_deg"] if side > 0 else r["tangent_deg"]
    arc = _arc_solid(R_CAB, WRAP).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), a0).translate(cq.Vector(cx, cy, zg))
    parts_.append(arc)
    pts, knot = cable_path(k, thetas, psi)
    for p, q in zip(pts[:-1], pts[1:]):
        rod = _rod(p, q)
        if rod is not None:
            parts_.append(rod)
    for p in pts[1:-1]:
        parts_.append(_ball(p))
    parts_.append(cq.Solid.makeSphere(1.0, knot))                                  # figure-8 knot (CA-glued)
    return cq.Compound.makeCompound([p_ for p_ in parts_ if p_ is not None])


def _arc_solid(rc, deg):
    """Torus segment: cable circle (CABLE_D) swept about Z at radius rc from angle 0 to deg (CCW)."""
    prof = cq.Workplane("XZ").center(rc, 0).circle(CABLE_D / 2)
    return S(prof.revolve(deg, (-rc, 0, 0), (-rc, 1, 0)))


def cables(thetas=None, psi=0.0):
    """{name: compound} of the 4 tail cables (body frame) for a tail pose."""
    return {f"tail_cable_{k}": cable_solids(k, thetas, psi) for k in ("up", "left", "down", "right")}


# ------------------------------------------------------------------ groups and posing
def tail_groups():
    """{"seg1": ..., "segN": ...} in the LOCAL frame + "mount" (local)."""
    g = {"seg%d" % j: tail_segment(j) for j in range(1, TAIL_N + 1)}
    g["mount"] = tail_mount()
    return g


def joint_axis(psi):
    """Local rotation axis that bends the tail towards direction psi (0 = up, 90 = robot left)."""
    p = math.radians(psi)
    return cq.Vector(0, -math.cos(p), -math.sin(p))


def pose_tail(local, thetas, psi):
    """thetas[k] = bend of joint k (deg, >= 0) in the common bend direction psi (deg). Returns body-frame shapes."""
    ax = joint_axis(psi)
    out = {}
    for name, s in local.items():
        if name == "mount":
            out["tail_mount"] = tail_to_body(s)
            continue
        j = int(name[3:])
        for k in reversed(range(j)):                       # segment j hangs on joints 0 .. j-1
            if abs(thetas[k]) > 1e-9:
                c = cq.Vector(s_joint(k), 0, 0)
                s = s.rotate(c, c + ax, thetas[k])
        out["tail_" + name] = tail_to_body(s)
    return out
