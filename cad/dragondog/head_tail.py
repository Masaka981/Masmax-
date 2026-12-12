"""DragonDog stage 3: 2-DOF dragon head (yaw + pitch, 2 x SG90). (The stage-3 passive tail was replaced in stage 4 by
the actuated continuum tail in tail.py.)

Body frame as everywhere else: X forward, Y left, Z up, origin on the centreline at the station underside.

HEAD / NECK joint groups
  NECK  (static, on the front station cap) neck mount, yaw SG90
  YAW   (rotates about the vertical line x = NECK_X, y = 0)          yaw yoke, pitch SG90, yaw horn, pivot hardware
  HEAD  (rotates about the Y line through (PITCH_X, PITCH_Z), then with YAW) head halves, pitch horn
  yaw   + = nose to the left (+Y), right-hand about +Z
  pitch + = nose up

"""
import math
import cadquery as cq
from params import *  # noqa: F401,F403
from parts import box, zcyl, ycyl, plan_solid, CAP_SCREWS, station_solid, hex_pocket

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
    plate = S(station_solid(x0, x1, NECK_Z0, NECK_Z0 + 3.0))                               # rounded body top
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
    for xx, yy in CAP_SCREWS:                                                              # cap screws M3 x 14
        m = m.cut(S(zcyl(M3_CLR, NECK_Z0 - 0.01, NECK_Z0 + 3.01, x=xx, y=yy)))
    m = m.cut(S(box(YAW_CASE_X[0] - 9.0, YAW_CASE_X[0] + 1.0, -4.0, 4.0, NECK_Z0 - 0.01, YAW_SV_Z0 + 2)))  # yaw cable (stage 9: 7 -> 10 x 8)
    m = m.cut(S(box(X_SV_BOT + 12, X_SV_BOT + 34, -6.0, 6.0, NECK_Z0 - 0.01, NECK_Z0 + 3.01)))   # head cable pass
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
    """Right side: brass bushing 4/3 x 4.3 in the arm, M3 x 16 button screw into the M3 nut in the head boss."""
    bush = ycyl(4.0, -YOKE_ARM_OUT, -YOKE_ARM_IN, x=PITCH_X, z=PITCH_Z).cut(
        ycyl(3.0, -YOKE_ARM_OUT - 1, -YOKE_ARM_IN + 1, x=PITCH_X, z=PITCH_Z))
    screw = U(ycyl(2.9, -YOKE_ARM_OUT, -YOKE_ARM_OUT + 16.0, x=PITCH_X, z=PITCH_Z),         # M3 x 16 -> nut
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
    ho = S(h)
    inner = loft([(2.0, 25.0 - HEAD_WALL, 15.0 - HEAD_WALL, 1.0)] +
                 [(a, hw - HEAD_WALL, hh - HEAD_WALL, cc) for a, hw, hh, cc in SKULL[1:3]] +
                 [(78.0,) + tuple(v - (HEAD_WALL if i < 2 else 0.0)
                                  for i, v in enumerate(interp(SKULL, 78.0)[1:]))])
    h = scut(h, inner, 'head')
    h = scut(h, S(ycyl(30.0 - 2 * HEAD_WALL, -CHEEK_Y + 3.0, CHEEK_Y - 3.0)), 'head')
    h = scut(h, loft([(a, hw - 1.6, hh - 1.6, cc) for a, hw, hh, cc in (interp(JAW, 36), interp(JAW, 68))]), 'head')
    # cheeks: left horn disc (screws into the horn), right pivot boss (M3 nut at its inner end)
    h = sfuse(h, S(ycyl(20.0, CHEEK_Y - 6.0, CHEEK_Y)), 'head')
    h = sfuse(h, S(ycyl(10.0, -(YOKE_ARM_IN - 0.5), -CHEEK_Y + 6.0)), 'head')
    h = scut(h, S(ycyl(6.5, CHEEK_Y - 7.0, CHEEK_Y + 0.01)), 'head')                                  # horn screw head + driver
    for s in (-1, 1):
        h = scut(h, S(ycyl(1.5, CHEEK_Y - 5.0, CHEEK_Y + 0.01, z=s * 7.0)), 'head')    # horn screws (PROV)
    h = scut(h, S(ycyl(M3_CLR, -(YOKE_ARM_IN - 0.5) - 0.01, -CHEEK_Y + 6.01)), 'head')         # stage 6: pivot screw
    h = scut(h, S(hex_pocket("y", (0.0, 0.0), -CHEEK_Y + 6.0 - M3_TRAP_T, -CHEEK_Y + 6.01)), 'head')  # + nut
    # split bosses (stage 6: Ø9): left half M3 nut pocket at the inner end, right half M3 x 10 screw from outside
    for a, c in SPLIT_BOSSES:
        h = sfuse(h, S(ycyl(9.0, -6.5, 6.5, x=a, z=c)).intersect(ho), 'head')
    # eyes: socket + 5 mm LED; nostrils
    for side in (1, -1):
        h = scut(h, sphere(4.6, (42, side * 20.5, 6.5)), 'head')
        h = scut(h, S(ycyl(5.2, 8.0, 26.0, x=42, z=6.5) if side > 0 else ycyl(5.2, -26.0, -8.0, x=42, z=6.5)), 'head')
        h = scut(h, S(xcyl(3.0, 87.0, 100.0, y=side * 3.6, z=0.5)), 'head')
    # cable from the eye LEDs: through the left cheek above the horn
    # stage 9: d4 hole -> 10 x 4 slot, raised to z 10.2 so it stays outside the 20 mm horn disc (r > 10 everywhere)
    h = scut(h, S(box(-9.0, 1.0, CHEEK_Y - 8.0, CHEEK_Y + 0.01, 10.2, 14.2)), 'head')
    return cl(h)


def head_halves():
    """Left/right halves split at y = 0 (each prints split face down, no supports except under the horns)."""
    h = head_solid()
    L = h.intersect(S(box(-80, 150, 0.0, 80, -80, 80)))
    R = h.intersect(S(box(-80, 150, -80, 0.0, -80, 80)))
    for a, c in SPLIT_BOSSES:
        L = L.cut(S(ycyl(M3_CLR, -0.01, 6.6, x=a, z=c)))
        L = L.cut(S(hex_pocket("y", (a, c), 6.5 - M3_TRAP_T, 6.6)))                          # nut from inside
        R = R.cut(S(ycyl(M3_CLR, -3.5, 0.01, x=a, z=c)))
        R = R.cut(S(ycyl(6.2, -60.0, -3.5, x=a, z=c)))                                       # head of the M3 x 10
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
