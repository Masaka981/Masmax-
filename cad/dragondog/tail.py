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
from parts import box, zcyl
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


def _cable_holes(j, extend=0.0, d=1.8):
    """4 slanted holes from r_cable(j-1) at joint j-1 to r_cable(j) at joint j (up, left, down, right)."""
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
        s = s.cut(cq.Solid.makeCylinder(0.42 * d, 4.0, cq.Vector(u1 - 6.0, 0, 0), cq.Vector(1, 0, 0)))
    return cl(s)


# ------------------------------------------------------------------ tail mount (static, on the rear end wall)
MOUNT_FLANGE = (12.5, 30.0, 62.0)                         # half-width, z0, z1 of the end-wall flange
TAIL_MOUNT_SCREWS = ((8.0, 35.0), (-8.0, 35.0), (8.0, 57.0), (-8.0, 57.0))   # (y, z) body frame, M3 from the well


def tail_mount():
    """Flange on the rear end wall (4 x M3 from inside the station well into inserts) + root cone ending in the
    socket and wedge face of joint 0; Bowden-sheath stops for the 4 cables; TPU-core anchor (M2 cross pin)."""
    L = TAIL_BASE_L
    rk = r_knob(0) + CLR_SOCK
    R0 = d_joint(0) / 2
    rho = R0 + 1.0
    ud = -rho * math.tan(W)
    pts = [(-L + 4.0, 0.0), (-L + 4.0, R0 + 1.5), (ud - 2.0, R0 + 1.0), (ud, rho)] + \
        _arc(0.0, rk, 90 + math.degrees(W), 180)
    body = _revolve(pts)
    fl = S(box(-L, -L + 4.0 + 0.01, -MOUNT_FLANGE[0], MOUNT_FLANGE[0],
               MOUNT_FLANGE[1] - TAIL_Z, MOUNT_FLANGE[2] - TAIL_Z).edges("|X").fillet(3.0))
    m = body.fuse(fl)
    for a in (0, 90, 180, 270):                                           # cable + sheath stop
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        y, z = -sa * r_cable(0), ca * r_cable(0)
        m = m.cut(cq.Solid.makeCylinder(0.9, L + 2, cq.Vector(-L - 1, y, z), cq.Vector(1, 0, 0)))
        m = m.cut(cq.Solid.makeCylinder(1.3, 6.0, cq.Vector(-L - 0.01, y, z), cq.Vector(1, 0, 0)))
    m = m.cut(cq.Solid.makeCylinder((TAIL_CORE_D0 + 0.6) / 2, L + 2, cq.Vector(-L + 3.0, 0, 0), cq.Vector(1, 0, 0)))
    m = m.cut(cq.Solid.makeCylinder(1.1, 40, cq.Vector(-L + 8.0, -20, 0), cq.Vector(0, 1, 0)))       # core pin
    for y, z in TAIL_MOUNT_SCREWS:                                        # local: -w = robot left -> y_local = -y
        m = m.cut(cq.Solid.makeCylinder(INSERT_M3_HOLE / 2, INSERT_M3_DEPTH, cq.Vector(-L - 0.01, -y, z - TAIL_Z),
                                        cq.Vector(1, 0, 0)))
    return cl(m)


# ------------------------------------------------------------------ drive cassette (static, in the rear well)
WELL = (-(X_J0 + Y_WALL_IN), -X_SV_BOT, Y_A - SV_W / 2 - 3)   # x_min, x_max, half-width of the rear central well
DRUM_T = 8.0
SERVO_A = (-101.0, 5.0)        # UD servo: (spline x, case-bottom z); spline at +y
SERVO_B = (-122.5, 14.0)       # LR servo: raised so its drum runs above drum A; spline at -y
SPL_Y = -SG_C_X                # 5.35: spline offset from the case centre (case centred on y = 0)


def _place(s, x, z0, flip):
    """SG90 local frame (spline +Z at origin, case towards -X) -> standing in the well, long axis along Y."""
    s = S(s).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90 if not flip else -90)
    return s.translate(cq.Vector(x, SPL_Y if not flip else -SPL_Y, z0 + SG_H_SPL))


def drum(x, y, z0):
    """Cable drum on the horn: two grooves (one per cable of the pair), cable anchor holes."""
    d = zcyl(2 * TAIL_DRUM_R, z0, z0 + DRUM_T, x=x, y=y)
    for zg in (z0 + 2.0, z0 + 6.0):
        d = d.cut(zcyl(2 * TAIL_DRUM_R + 2, zg - 0.6, zg + 0.6, x=x, y=y).cut(
            zcyl(2 * TAIL_DRUM_R - 1.6, zg - 0.7, zg + 0.7, x=x, y=y)))
    d = d.cut(zcyl(7.4, z0 - 0.01, z0 + 1.6, x=x, y=y)).cut(zcyl(2.2, z0, z0 + DRUM_T + 0.01, x=x, y=y))
    return S(d)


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
    # (the PTFE sheaths end in the stops in tail_mount; on the drum side they are clipped to the frame wall)
    out["tail_cassette"] = S(frame)
    out["tail_servo_UD"] = _place(sg90(), xa, za, False)
    out["tail_servo_LR"] = _place(sg90(), xb, zb, True)
    out["tail_horn_UD"] = _place(sg90_horn(), xa, za, False)
    out["tail_horn_LR"] = _place(sg90_horn(), xb, zb, True)
    out["tail_drum_UD"] = drum(xa, SPL_Y, za + SG_H_SPL + SG_HORN_T)
    out["tail_drum_LR"] = drum(xb, -SPL_Y, zb + SG_H_SPL + SG_HORN_T)
    return out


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
