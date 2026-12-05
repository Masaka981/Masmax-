"""DragonDog stage 3: 2-DOF dragon head (yaw + pitch, 2 x SG90) and passive articulated tail.

Body frame as everywhere else: X forward, Y left, Z up, origin on the centreline at the station underside.

HEAD / NECK joint groups
  NECK  (static, on the front station cap) neck mount, yaw SG90
  YAW   (rotates about the vertical line x = NECK_X, y = 0)          yaw yoke, pitch SG90, yaw horn, pivot hardware
  HEAD  (rotates about the Y line through (PITCH_X, PITCH_Z), then with YAW) head halves, pitch horn
  yaw   + = nose to the left (+Y), right-hand about +Z
  pitch + = nose up

TAIL (passive): a rigid root on the rear station cap carries TAIL_N segments, each hinged on an M3 pin whose
axis is perpendicular to the tail plane (the plane rises TAIL_ANGLE deg towards the rear). The joints swing
left/right only (+/- TAIL_STOP, hard stops machined into each clevis), so the tail cannot droop onto the rear
legs. Each pin has a nyloc: its tightness sets the joint friction, so the tail holds whatever curl it is given.
"""
import math
import cadquery as cq
from params import *  # noqa: F401,F403
from parts import box, zcyl, ycyl

C = 0.3       # general printed-pocket clearance


def S(w):
    return w.val() if isinstance(w, cq.Workplane) else w


def cl(s):
    """clean() can leave an invalid solid (OCCT ShapeUpgrade); keep the uncleaned shape in that case."""
    c = s.clean()
    return c if c.isValid() else s


def U(*shapes):
    out = S(shapes[0])
    for s in shapes[1:]:
        out = out.fuse(S(s))
    return cl(out)


SKIPPED = []


def sfuse(h, f, name=""):
    """Fuse a cosmetic feature; keep the original if the boolean misbehaves (logged in SKIPPED)."""
    r = h.fuse(S(f))
    if r.isValid() and r.Volume() >= h.Volume() - 1e-3:
        return r
    SKIPPED.append(name)
    return h


def scut(h, f, name=""):
    r = h.cut(S(f))
    if r.isValid() and 0.2 * h.Volume() < r.Volume() <= h.Volume() + 1e-3:
        return r
    SKIPPED.append(name)
    return h


def xcyl(d, x0, x1, y=0.0, z=0.0):
    return cq.Workplane("YZ", origin=(x0, y, z)).circle(d / 2).extrude(x1 - x0)


def sphere(r, c):
    return cq.Solid.makeSphere(r, cq.Vector(*c), angleDegrees1=-90, angleDegrees2=90)


def cone(r1, r2, h, p, d):
    return cq.Solid.makeCone(r1, r2, h, cq.Vector(*p), cq.Vector(*d))


def ell(a, hw, hh, cc, b0=0.0):
    """Ellipse in the plane x = a: half-width hw (along Y), half-height hh (along Z), centre z = cc."""
    if hw >= hh:
        return cq.Wire.makeEllipse(hw, hh, cq.Vector(a, b0, cc), cq.Vector(1, 0, 0), cq.Vector(0, 1, 0))
    return cq.Wire.makeEllipse(hh, hw, cq.Vector(a, b0, cc), cq.Vector(1, 0, 0), cq.Vector(0, 0, 1))


def loft(secs):
    return cq.Solid.makeLoft([ell(*s) for s in secs], True)


def interp(secs, a):
    """Linear interpolation in a section table [(a, hw, hh, cc), ...]."""
    for s0, s1 in zip(secs, secs[1:]):
        if s0[0] <= a <= s1[0]:
            t = (a - s0[0]) / (s1[0] - s0[0])
            return tuple(u + t * (v - u) for u, v in zip(s0, s1))
    return secs[0] if a < secs[0][0] else secs[-1]


# ======================================================================== SG90 dummy
def sg90():
    """Local frame: spline axis +Z, origin at the spline top; case body extends towards -X (long side)."""
    xb, xf = -(SG_L - SG_SPL_OFF), SG_SPL_OFF
    z0 = -SG_H_SPL
    xc = (xb + xf) / 2
    case = box(xb, xf, -SG_W / 2, SG_W / 2, z0, z0 + SG_H)
    ears = box(xc - SG_EAR_LEN / 2, xc + SG_EAR_LEN / 2, -SG_W / 2, SG_W / 2, z0 + SG_EAR_Z, z0 + SG_EAR_Z + SG_EAR_T)
    turret = zcyl(SG_W, z0 + SG_H - 0.01, -1.5)
    spline = zcyl(4.8, -1.6, 0.0)
    return U(case, ears, turret, spline)


def sg90_horn():
    """Horn plate in the same local frame: from the spline top up by SG_HORN_T (long arm along X)."""
    return U(zcyl(7.0, 0.0, SG_HORN_T), box(-10, 10, -2.5, 2.5, 0.0, SG_HORN_T))


SG_C_X = (SG_SPL_OFF - (SG_L - SG_SPL_OFF)) / 2           # case centre x in the local frame (-5.35)
SG_EAR_HOLE = SG_EAR_LEN / 2 - 2.3                         # ear screw hole from the case centre


def place_yaw(s):
    return S(s).translate(cq.Vector(NECK_X, 0, YAW_SPL_Z))


def place_pitch(s):
    """Spline axis -> -Y, case long side -> down (-Z), spline top at the left cheek."""
    s = S(s).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)
    s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -90)
    return s.translate(cq.Vector(PITCH_X, YOKE_ARM_IN - (SG_H_SPL - SG_H), PITCH_Z))


PITCH_SPL_Y = YOKE_ARM_IN - (SG_H_SPL - SG_H)               # 26.8: pitch spline top
CHEEK_Y = PITCH_SPL_Y - SG_HORN_T                          # 25.3: head cheek face = HEAD_HW
ARM_X0, ARM_X1 = PITCH_X - 13.5, PITCH_X + 13.5            # yoke arm x span
ARM_R = 13.5                                               # rounded arm top about the pitch axis
YAW_CASE_X = (NECK_X - (SG_L - SG_SPL_OFF), NECK_X + SG_SPL_OFF)
TUBE_TOP = YOKE_Z0 - 0.2


# ======================================================================== NECK (static)
def neck_mount():
    """One print: base plate on the front station cap (4 x M3 through the cap holes into the station inserts),
    yaw-servo housing and the lazy-susan tube the yaw yoke bears on."""
    x0, x1 = X_SV_BOT - STN_END_WALL, BODY_LEN / 2
    plate = box(x0, x1, -Y_WALL_OUT, Y_WALL_OUT, NECK_Z0, NECK_Z0 + 3.0).edges("|Z").fillet(3)
    ex0 = NECK_X + SG_C_X - SG_EAR_LEN / 2 - 3.0
    ex1 = NECK_X + SG_C_X + SG_EAR_LEN / 2 + 3.0
    hous = box(ex0, ex1, -9.0, 9.0, NECK_Z0, YAW_EAR_Z)
    fair = (cq.Workplane("XZ", origin=(0, 9.0, 0))
            .polyline([(x0 + 18, NECK_Z0 + 3), (ex0 + 1, NECK_Z0 + 3), (ex0 + 1, YAW_EAR_Z - 2)]).close()
            .extrude(18.0))                                                               # sloped rear fairing
    disc = zcyl(52.0, YAW_EAR_Z - 4.0, YAW_EAR_Z, x=NECK_X)
    tube = zcyl(RING_ID + 3.0, YAW_EAR_Z - 0.01, TUBE_TOP, x=NECK_X).cut(
        zcyl(RING_ID, YAW_EAR_Z - 1, TUBE_TOP + 1, x=NECK_X))
    m = U(plate, hous, fair, disc, tube)
    m = m.cut(S(box(YAW_CASE_X[0] - C, YAW_CASE_X[1] + C, -SG_W / 2 - C, SG_W / 2 + C,
                    YAW_SV_Z0 - 0.2, YAW_EAR_Z + 0.01)))                                   # servo pocket
    for s in (-1, 1):                                                                      # ear screws (M2 self-tap)
        m = m.cut(S(zcyl(1.6, YAW_EAR_Z - 8, YAW_EAR_Z + 0.01, x=NECK_X + SG_C_X + s * SG_EAR_HOLE)))
    for yy in (-48, 48):                                                                   # cap screws M3 x 10
        for xx in (x0 + 3.5, x1 - 3.5):
            m = m.cut(S(zcyl(M3_CLR, NECK_Z0 - 0.01, NECK_Z0 + 3.01, x=xx, y=yy)))
    m = m.cut(S(box(YAW_CASE_X[0] - 6.0, YAW_CASE_X[0] + 1.0, -4.0, 4.0, NECK_Z0 - 0.01, YAW_SV_Z0 + 2)))  # yaw cable
    m = m.cut(S(box(X_SV_BOT + 12, x0 + 38, -6.0, 6.0, NECK_Z0 - 0.01, NECK_Z0 + 3.01)))   # head cable pass
    return m


# ======================================================================== YAW YOKE
def yaw_yoke():
    """Turns with the yaw servo horn (2 x M2 self-tap into the horn + centre screw access hole); its skirt
    and underside run on the neck tube, which takes the head's tipping moment off the servo.
    Left arm: pitch SG90 (ears on the outer face). Right arm: brass bushing for the M3 pivot screw."""
    plate = U(zcyl(55.0, YOKE_Z0, YOKE_Z0 + 3.0, x=NECK_X),
              box(ARM_X0, ARM_X1, -YOKE_ARM_OUT, YOKE_ARM_OUT, YOKE_Z0, YOKE_Z0 + 3.0))
    skirt = zcyl(RING_ID + 8.0, YAW_EAR_Z + 6.8, YOKE_Z0 + 0.01, x=NECK_X).cut(
        zcyl(RING_ID + 4.0, YAW_EAR_Z, YOKE_Z0 + 1, x=NECK_X))
    y = U(plate, skirt)
    for s in (1, -1):
        y0, y1 = (YOKE_ARM_IN, YOKE_ARM_OUT) if s > 0 else (-YOKE_ARM_OUT, -YOKE_ARM_IN)
        arm = U(box(ARM_X0, ARM_X1, y0, y1, YOKE_Z0, PITCH_Z),
                ycyl(2 * ARM_R, y0, y1, x=PITCH_X, z=PITCH_Z))
        g0, g1 = (y1, y1 + 5.0) if s > 0 else (y0 - 5.0, y0)
        for gx in (ARM_X0, ARM_X1 - 3.0):                                                 # outside gussets
            gus = (cq.Workplane("YZ", origin=(gx, 0, 0))
                   .polyline([(g0 if s > 0 else g1, YOKE_Z0 + 3), (g1 if s > 0 else g0, YOKE_Z0 + 3),
                              (g0 if s > 0 else g1, YOKE_Z0 + 20)]).close().extrude(3.0))
            arm = arm.fuse(S(gus))
        y = y.fuse(arm)
    # left arm: pitch servo window + ear screws
    y = y.cut(S(box(PITCH_X - SG_W / 2 - C, PITCH_X + SG_W / 2 + C, YOKE_ARM_IN - 1, YOKE_ARM_OUT + 6,
                    PITCH_Z - (SG_L - SG_SPL_OFF) - C, PITCH_Z + SG_SPL_OFF + C)))
    for s in (-1, 1):
        y = y.cut(S(ycyl(1.6, YOKE_ARM_IN - 1, YOKE_ARM_OUT + 6, x=PITCH_X, z=PITCH_Z + SG_C_X + s * SG_EAR_HOLE)))
    # right arm: 4 mm OD brass bushing
    y = y.cut(S(ycyl(4.1, -YOKE_ARM_OUT - 6, -YOKE_ARM_IN + 1, x=PITCH_X, z=PITCH_Z)))
    # horn: centre access + 2 x M2 into the horn arms; cable hole for the pitch servo / eye LEDs
    y = y.cut(S(zcyl(6.0, YOKE_Z0 - 1, YOKE_Z0 + 4, x=NECK_X)))
    for s in (-1, 1):
        y = y.cut(S(zcyl(M2_CLR, YOKE_Z0 - 1, YOKE_Z0 + 4, x=NECK_X + s * 8.0)))
    y = y.cut(S(box(NECK_X - 22.0, NECK_X - 14.0, -5.0, 5.0, YOKE_Z0 - 1, YOKE_Z0 + 4)))
    return y


def pivot_hw():
    """Right side: brass bushing 4/3 x 4.3 in the arm, M3 x 10 button screw into the head-boss insert."""
    bush = ycyl(4.0, -YOKE_ARM_OUT, -YOKE_ARM_IN, x=PITCH_X, z=PITCH_Z).cut(
        ycyl(3.0, -YOKE_ARM_OUT - 1, -YOKE_ARM_IN + 1, x=PITCH_X, z=PITCH_Z))
    screw = U(ycyl(2.9, -YOKE_ARM_OUT, -YOKE_ARM_IN + 6.5, x=PITCH_X, z=PITCH_Z),
              ycyl(5.6, -YOKE_ARM_OUT - 1.6, -YOKE_ARM_OUT, x=PITCH_X, z=PITCH_Z))
    return {"pivot_bush": S(bush), "pivot_screw": screw}


# ======================================================================== HEAD
# head frame: a forward from the pitch axis, b = y, c up from the pitch axis. Built at the axis origin.
SKULL = [(0.0, 25.0, 15.0, 1.0), (30.0, 23.0, 16.0, 2.0), (55.0, 17.0, 12.0, -1.0), (85.0, 11.0, 8.0, -2.0),
         (95.0, 6.0, 4.5, -2.5)]
JAW = [(32.0, 18.0, 5.0, -18.0), (55.0, 14.0, 4.2, -18.5), (80.0, 9.0, 3.0, -17.5), (90.0, 5.0, 2.2, -17.0)]
SPLIT_BOSSES = [(12.0, 6.0), (55.0, 1.0), (38.0, -9.0)]


def _horn_solid(side):
    pts = [(14, 14.5, 11), (4, 17, 21), (-10, 19, 28), (-24, 20.5, 32), (-36, 21.5, 33)]
    rad = [4.6, 3.8, 2.9, 1.9, 0.7]
    ws = []
    for i, (p, r) in enumerate(zip(pts, rad)):
        q0 = pts[max(i - 1, 0)]
        q1 = pts[min(i + 1, len(pts) - 1)]
        t = cq.Vector(q1[0] - q0[0], (q1[1] - q0[1]) * side, q1[2] - q0[2]).normalized()
        ws.append(cq.Wire.makeCircle(r, cq.Vector(p[0], side * p[1], p[2]), t))
    return cq.Solid.makeLoft(ws, True)


def _fin(a0, a1, c0, tip, t=2.4, b=0.0):
    return (cq.Workplane("XZ", origin=(0, b + t / 2, 0))
            .polyline([(a0, c0), (a1, c0), tip]).close().extrude(t))


def head_outer():
    skull = loft(SKULL)
    rear = ycyl(30.0, -CHEEK_Y, CHEEK_Y)                       # r15 about the pitch axis: pitch clearance
    jaw = loft(JAW)
    hinge = box(30, 46, -16, 16, -20, -8).edges("|X").fillet(4)
    h = U(skull, rear, jaw, hinge)
    for side in (1, -1):
        h = sfuse(h, sphere(6.5, (35, side * 15.5, 12.5)), 'head')       # brow ridge
        h = sfuse(h, _horn_solid(side), 'head')
        h = sfuse(h, cone(3.0, 0.4, 14.0, (12, side * 20.5, -6), (-0.8, side * 0.25, -0.35)), 'head')  # cheek spike
        h = sfuse(h, cone(2.4, 0.4, 9.0, (24, side * 19.0, -10), (-0.7, side * 0.3, -0.4)), 'head')
    for a0, a1, ctop in ((-12, 2, 22), (2, 16, 27), (16, 30, 26), (30, 42, 22)):          # crest
        base = interp(SKULL, (a0 + a1) / 2)
        h = sfuse(h, S(_fin(a0, a1, base[3] + base[2] - 3.0, (a0 + 3, ctop))), 'head')
    for a, l in ((50, 3.5), (62, 4.0), (74, 4.5), (84, 6.0)):                              # upper teeth
        s = interp(SKULL, a)
        j = interp(JAW, a)
        hw = 0.6 * min(s[1], j[1])
        for side in (1, -1):
            h = sfuse(h, cone(1.5 if a < 84 else 2.0, 0.25, l, (a, side * hw, s[3] - s[2] + 1.5), (0.15, 0, -1)), 'head')
    for a in (56, 68, 80):                                                                 # lower teeth
        j = interp(JAW, a)
        for side in (1, -1):
            h = sfuse(h, cone(1.2, 0.2, 3.2, (a + 3.0, side * 0.45 * j[1], j[3] + j[2] - 1.3), (0.05, 0, 1)), 'head')
    return cl(h)


def head_solid():
    h = head_outer()
    inner = loft([(2.0, 25.0 - HEAD_WALL, 15.0 - HEAD_WALL, 1.0)] +
                 [(a, hw - HEAD_WALL, hh - HEAD_WALL, cc) for a, hw, hh, cc in SKULL[1:3]] +
                 [(78.0,) + tuple(v - (HEAD_WALL if i < 2 else 0.0)
                                  for i, v in enumerate(interp(SKULL, 78.0)[1:]))])
    h = scut(h, inner, 'head')
    h = scut(h, S(ycyl(30.0 - 2 * HEAD_WALL, -CHEEK_Y + 3.0, CHEEK_Y - 3.0)), 'head')
    h = scut(h, loft([(a, hw - 1.6, hh - 1.6, cc) for a, hw, hh, cc in (interp(JAW, 36), interp(JAW, 68))]), 'head')
    # cheeks: left horn disc (screws into the horn), right pivot boss (M3 insert)
    h = sfuse(h, S(ycyl(20.0, CHEEK_Y - 6.0, CHEEK_Y)), 'head')
    h = sfuse(h, S(ycyl(10.0, -(YOKE_ARM_IN - 0.5), -CHEEK_Y + 6.0)), 'head')
    h = scut(h, S(ycyl(6.5, CHEEK_Y - 7.0, CHEEK_Y + 0.01)), 'head')                                  # horn screw head + driver
    for s in (-1, 1):
        h = scut(h, S(ycyl(1.5, CHEEK_Y - 5.0, CHEEK_Y + 0.01, z=s * 7.0)), 'head')    # horn screws (PROV)
    h = scut(h, S(ycyl(INSERT_M3_HOLE, -(YOKE_ARM_IN - 0.5) - 0.01, -(YOKE_ARM_IN - 0.5) + 6.0)), 'head')
    # split bosses: left half heat-set insert, right half M3 x 12 screw from outside
    for a, c in SPLIT_BOSSES:
        h = sfuse(h, S(ycyl(7.5, -6.5, 6.5, x=a, z=c)), 'head')
    # eyes: socket + 5 mm LED; nostrils
    for side in (1, -1):
        h = scut(h, sphere(4.6, (42, side * 20.5, 6.5)), 'head')
        h = scut(h, S(ycyl(5.2, 8.0, 26.0, x=42, z=6.5) if side > 0 else ycyl(5.2, -26.0, -8.0, x=42, z=6.5)), 'head')
        h = scut(h, S(xcyl(3.0, 87.0, 100.0, y=side * 3.6, z=0.5)), 'head')
    # cable from the eye LEDs: through the left cheek above the horn
    h = scut(h, S(ycyl(4.0, CHEEK_Y - 8.0, CHEEK_Y + 0.01, x=-2.0, z=10.5)), 'head')
    return cl(h)


def head_halves():
    """Left/right halves split at y = 0 (each prints split face down, no supports except under the horns)."""
    h = head_solid()
    L = h.intersect(S(box(-80, 150, 0.0, 80, -80, 80)))
    R = h.intersect(S(box(-80, 150, -80, 0.0, -80, 80)))
    for a, c in SPLIT_BOSSES:
        L = L.cut(S(ycyl(INSERT_M3_HOLE, -0.01, INSERT_M3_DEPTH + 0.5, x=a, z=c)))
        R = R.cut(S(ycyl(M3_CLR, -3.5, 0.01, x=a, z=c)))
        R = R.cut(S(ycyl(6.2, -60.0, -3.5, x=a, z=c)))                                       # head of the M3 x 12
    return cl(L), cl(R)


def to_head_pose(s):
    """head frame (origin at the pitch axis) -> body frame at yaw = pitch = 0."""
    return S(s).translate(cq.Vector(PITCH_X, 0, PITCH_Z))


def head_groups():
    L, R = head_halves()
    pv = pivot_hw()
    return {
        "NECK": {"neck_mount": neck_mount(), "yaw_servo": place_yaw(sg90())},
        "YAW": {"yaw_yoke": yaw_yoke(), "pitch_servo": place_pitch(sg90()),
                "yaw_horn": place_yaw(sg90_horn()), "pivot_bush": pv["pivot_bush"]},
        "HEAD": {"head_L": to_head_pose(L), "head_R": to_head_pose(R),
                 "pitch_horn": place_pitch(sg90_horn()), "pivot_screw": pv["pivot_screw"]},
    }


def pose_head(groups, yaw, pitch):
    out = {g: dict(d) for g, d in groups.items()}
    ax = cq.Vector(PITCH_X, 0, PITCH_Z)
    for k, s in groups["HEAD"].items():
        out["HEAD"][k] = s.rotate(ax, ax + cq.Vector(0, 1, 0), -pitch)
    za = cq.Vector(NECK_X, 0, 0)
    for g in ("YAW", "HEAD"):
        for k, s in out[g].items():
            out[g][k] = s.rotate(za, za + cq.Vector(0, 0, 1), yaw)
    return out


# ======================================================================== TAIL
# local tail frame: u along the tail (X), w lateral (Y), v up from the tail plane (Z). Joint k at u = k * TAIL_SEG_L
# (joint 0 = root clevis). tail_to_body() maps it onto the robot.
TAIL_J0 = (-(BODY_LEN / 2) - 14.0, 0.0, 92.0)            # joint-0 position in the body frame
TAIL_LEN = TAIL_N * TAIL_SEG_L


def tw(u):
    return 30.0 - 12.0 * u / TAIL_LEN


def th(u):
    return 24.0 - 12.0 * u / TAIL_LEN


def tk(u):
    return max(5.0, 0.4 * th(u))


def tail_to_body(s):
    s = S(s).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -TAIL_ANGLE)
    s = s.mirror("YZ")
    return s.translate(cq.Vector(*TAIL_J0))


def _tail_body(u0, u1):
    secs = [(u, tw(u) / 2, th(u) / 2, 0.0) for u in (u0, (u0 + u1) / 2, u1)]
    return loft(secs)


def _tongue_cut(k, ang_lim, clr):
    """Space the child tongue + arm (child at joint k) sweeps through +/- ang_lim, in the local frame."""
    uj = k * TAIL_SEG_L
    R = tw(uj) / 2
    t = tk(uj)
    arm = U(zcyl(2 * (TAIL_RK + clr), -t / 2 - clr, t / 2 + clr, x=uj),
            box(uj, uj + R + 3.0, -(TAIL_RK + clr), TAIL_RK + clr, -t / 2 - clr, t / 2 + clr))
    out = arm
    a = -ang_lim
    while a <= ang_lim + 1e-9:
        out = out.fuse(arm.rotate(cq.Vector(uj, 0, 0), cq.Vector(uj, 0, 1), a))
        a += 2.0
    return cl(out)


def tail_segment(i):
    """Segment i (1..TAIL_N) in the local frame: tongue at joint i-1, clevis at joint i (spade on the last)."""
    uf, ur = (i - 1) * TAIL_SEG_L, i * TAIL_SEG_L
    Rf = tw(uf) / 2
    Rr = tw(ur) / 2
    last = i == TAIL_N
    hgt = th(uf) + 2
    if last:
        body = loft([(u, tw(u) / 2, th(u) / 2, 0.0) for u in (uf, (uf + ur) / 2, ur)] + [(ur + 8.0, 4.0, 3.0, 0.0)])
    else:
        plan = box(uf - 3.0, ur, -20, 20, -hgt, hgt).union(zcyl(2 * Rr, -hgt, hgt, x=ur))
        body = _tail_body(uf - 3.0, ur + Rr).intersect(S(plan))
    body = body.cut(S(zcyl(2 * (Rf + 0.8), -hgt, hgt, x=uf)))                       # concave front: clears parent
    t = tk(uf)
    tongue = U(zcyl(2 * TAIL_RK, -t / 2, t / 2, x=uf),
               box(uf, uf + Rf + 3.0, -TAIL_RK, TAIL_RK, -t / 2, t / 2))
    s = body.fuse(S(tongue))
    s = s.cut(S(box(uf - 20, ur + 40, -30, 30, -hgt - 5, -0.4 * th(ur))))           # flat belly: prints unsupported
    # dorsal fin between the joints (clear of the M3 screw heads)
    top = th((uf + ur) / 2) / 2
    fh = 11.0 - 6.0 * ur / TAIL_LEN
    a0 = uf + Rf + 0.8
    s = s.fuse(S(_fin(a0 + 1.0, ur - 4.5 if not last else ur + 2.0, top - 2.5, (a0 + 2.0, top + fh), t=2.4)))
    s = s.cut(S(zcyl(3.2, -hgt, hgt, x=uf)))                                       # M3 pin
    if not last:
        s = s.cut(_tongue_cut(i, TAIL_STOP + 1.0, 0.3))
        s = s.cut(S(zcyl(3.2, -hgt, hgt, x=ur)))
    if last:
        sp = (cq.Workplane("XY", origin=(0, 0, -2.0))
              .polyline([(ur - 2, -5), (ur + 10, -17), (ur + 15, -9), (ur + 36, 0), (ur + 15, 9), (ur + 10, 17),
                         (ur - 2, 5)]).close().extrude(4.0).edges("|Z").fillet(0.8))
        s = s.fuse(S(sp))
    return cl(s)


def tail_root():
    """Rigid root: plate on the rear station cap (4 x M3 through the cap holes) + pylon ending in clevis 0."""
    x0, x1 = -(BODY_LEN / 2), -(X_SV_BOT - STN_END_WALL)
    plate = S(box(x0, x1, -Y_WALL_OUT, Y_WALL_OUT, NECK_Z0, NECK_Z0 + 3.0).edges("|Z").fillet(3))
    R0 = tw(0) / 2
    hb = th(0) / 2 + 2.0
    loc = _tail_body(-50.0, R0).intersect(S(box(-50.0, 0.0, -20, 20, -20, 20).union(zcyl(2 * R0, -20, 20))))
    loc = loc.fuse(S(box(-50.0, -8.0, -tw(0) / 2 + 2, tw(0) / 2 - 2, -hb - 30, 0)))  # pylon down to the plate
    loc = loc.cut(_tongue_cut(0, TAIL_STOP + 1.0, 0.3)).cut(S(zcyl(3.2, -40, 40, x=0.0)))
    body = tail_to_body(loc).intersect(S(box(x0 - 60, x1, -40, 40, NECK_Z0 + 1.0, 200)))
    r = plate.fuse(body)
    fin = tail_to_body(_fin(-48, -8, th(0) / 2 - 2.5, (-42, th(0) / 2 + 12.0), t=2.4))
    r = r.fuse(fin)
    for yy in (-48, 48):
        for xx in (x0 + 3.5, x1 - 3.5):
            r = r.cut(S(zcyl(M3_CLR, NECK_Z0 - 0.01, NECK_Z0 + 3.01, x=xx, y=yy)))
    return cl(r)


def tail_pin(k):
    """M3 screw (shank only, for interference) at joint k, local frame."""
    uj = k * TAIL_SEG_L
    hgt = th(uj) / 2 + 1.0
    return S(zcyl(2.9, -hgt, hgt, x=uj))


def tail_groups():
    """{"root": shape, "seg1": ..., "pinK": ...} in the LOCAL frame (pose with pose_tail)."""
    g = {"seg%d" % i: tail_segment(i) for i in range(1, TAIL_N + 1)}
    for k in range(TAIL_N):
        g["pin%d" % k] = tail_pin(k)
    return g


def pose_tail(local, angles):
    """angles[k] = lateral swing of joint k (deg, + = towards +w in the local frame); returns body-frame shapes."""
    out = {}
    for name, s in local.items():
        idx = int(name[3:]) if name.startswith("seg") else int(name[3:]) + 1
        # segment i hangs on joints 0..i-1; pin k moves with segment k (its parent)
        for k in reversed(range(idx)):
            if name.startswith("pin") and k >= idx - 1:
                continue
            uj = k * TAIL_SEG_L
            s = s.rotate(cq.Vector(uj, 0, 0), cq.Vector(uj, 0, 1), angles[k])
        out["tail_" + name] = tail_to_body(s)
    return out
