"""DragonDog 3-DOF leg + abduction body station (stage 2).

All parts are modelled for the FRONT-LEFT (FL) corner in body coordinates at the
kinematic zero pose (theta1 = theta2 = theta3 = 0: thigh and shank straight down).
Other corners are mirror images (build.py). Joint groups:

  BODY    station, cap, cartridge (static)
  BRACKET shoulder bracket, hip cheek, hip-pitch servo, abduction hub hardware   (rotates theta1 about X)
  THIGH   thigh, knee servo, hip/knee bolts, sleeves                              (rotates theta2 about Y)
  SHANK   shank, foot, shank pin                                                 (rotates theta3 about knee)
  CRANK   knee horn + servo crank + pin                                          (rotates theta3 about knee servo)
  LINK    parallelogram coupler                                                  (translates)
"""
import math
import cadquery as cq
from params import *  # noqa: F401,F403
from parts import ycyl, box, yhex, zcyl, mg996r_dummy, bearing_608, hip_bolt, hip_nut, sleeve, coupler, \
    spacer, cartridge, bracket_hub_J

# --------------------------------------------------------------- J frame -> body (abduction)


def J2B(w):
    """Stage-1 joint frame (axis Yj at z=HIP_Z, servo lying) -> FL abduction (axis X, servo standing)."""
    s = w.val() if isinstance(w, cq.Workplane) else w
    s = s.rotate(cq.Vector(0, 0, HIP_Z), cq.Vector(0, 1, HIP_Z), 90)
    s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -90)
    return s.translate(cq.Vector(X_J0, Y_A, 0))


def xcyl(d, x0, x1, y=0.0, z=0.0):
    return cq.Workplane("YZ", origin=(x0, y, z)).circle(d / 2).extrude(x1 - x0)


ZK = Z_A - L2           # knee axis z at zero pose
ZS = Z_A - D_KS         # knee-servo axis z at zero pose


# --------------------------------------------------------------- BODY: abduction station
def abd_station():
    """Front station: holds FL + FR abduction servos standing, output +X."""
    x0, x1 = X_SV_BOT - STN_END_WALL, BODY_LEN / 2
    s = box(x0, x1, -Y_WALL_OUT, Y_WALL_OUT, 0, STN_H).edges("|Z").fillet(3)
    c = POCKET_CLR
    ear_x0 = X_SV_BOT + SV_EAR_Z
    for sy in (1, -1):
        y = sy * Y_A
        cuts = [
            box(X_SV_BOT - c, X_SV_BOT + SV_H_CASE + 0.5, y - SV_W / 2 - c, y + SV_W / 2 + c,
                Z_A - SV_SPLINE_OFF - c, STN_H + 1),                                       # case
            box(ear_x0 - 0.1, ear_x0 + SV_EAR_T + 0.1, y - SV_W / 2 - c, y + SV_W / 2 + c,
                Z_A - SV_SPLINE_OFF - (SV_EAR_LEN - SV_L) / 2 - c, STN_H + 1),             # ear slot
            xcyl(27.0, X_SV_BOT + SV_H_CASE, X_J0 + Y_WALL_IN, y=y, z=Z_A),                # horn cavity
            box(X_SV_BOT + SV_H_CASE, X_J0 + Y_WALL_IN, y - 13.5, y + 13.5, Z_A, STN_H + 1),
            xcyl(CPL_D + 1.5, X_J0 + Y_WALL_IN - 0.01, x1 + 0.01, y=y, z=Z_A),            # wall hole
            xcyl(SPIGOT_D + 0.2, x1 - SPIGOT_L, x1 + 0.01, y=y, z=Z_A),                   # counterbore
        ]
        for cu in cuts:
            s = s.cut(cu)
        for dy in (-1, 1):
            for dz in (-1, 1):
                s = s.cut(xcyl(INSERT_M3_HOLE, x1 - INSERT_M3_DEPTH, x1 + 0.01, y=y + dy * CART_SCREW,
                               z=Z_A + dz * CART_SCREW))
    # central cable well (also lightening), front cable port for the leg leads, port to tray
    s = s.cut(box(X_SV_BOT, X_J0 + Y_WALL_IN, -Y_A + SV_W / 2 + 3, Y_A - SV_W / 2 - 3, 3, STN_H + 1))
    s = s.cut(box(X_J0 + Y_WALL_IN - 1, x1 + 1, -9, 9, 38, 54))
    s = s.cut(box(x0 - 1, X_SV_BOT + 0.01, -9, 9, 3, 30))
    # inserts: cap (top) and tray (rear face)
    for yy in (-48, 48):
        for xx in (x0 + 3.5, x1 - 3.5):
            s = s.cut(zcyl(INSERT_M3_HOLE, STN_H - INSERT_M3_DEPTH, STN_H + 0.01, x=xx, y=yy))
        for zz in (10, 50):
            s = s.cut(cq.Workplane("YZ", origin=(x0 - 0.01, yy, zz)).circle(INSERT_M3_HOLE / 2)
                      .extrude(INSERT_M3_DEPTH))
    return s


def abd_cap():
    x0, x1 = X_SV_BOT - STN_END_WALL, BODY_LEN / 2
    c = box(x0, x1, -Y_WALL_OUT, Y_WALL_OUT, STN_H, STN_H + CAP_T).edges("|Z").fillet(3)
    for sy in (1, -1):
        y = sy * Y_A
        c = c.union(box(X_SV_BOT + 2, X_SV_BOT + SV_EAR_Z - 1.5, y - SV_W / 2 + 2, y + SV_W / 2 - 2,
                        Z_A + SV_L - SV_SPLINE_OFF, STN_H))                                   # presser
    for yy in (-48, 48):
        for xx in (x0 + 3.5, x1 - 3.5):
            c = c.cut(zcyl(M3_CLR, STN_H, STN_H + CAP_T + 0.01, x=xx, y=yy))
    c = c.cut(box(X_SV_BOT + 10, X_J0 + Y_WALL_IN - 2, -8, 8, STN_H - 0.01, STN_H + CAP_T + 0.01))  # cable window
    return c


# --------------------------------------------------------------- BRACKET
HX0 = X_HUB1
HX1 = X_H + SV_W / 2 + POCKET_CLR + HOLDER_WALL
HZ0 = Z_A - SV_SPLINE_OFF - (SV_EAR_LEN - SV_L) / 2 - POCKET_CLR - 2.0
HZ1 = Z_A + (SV_L - SV_SPLINE_OFF) + (SV_EAR_LEN - SV_L) / 2 + POCKET_CLR + 6.0
BRIDGE_Z0 = HZ1 - 6.0


def shoulder_bracket():
    """Rotates about the abduction axis. Holds the hip-pitch servo (standing, output +Y);
    a top bridge carries the bolt-on hip cheek (outer 608)."""
    b = J2B(bracket_hub_J())
    c = POCKET_CLR
    yi = YS0 - 3.0
    holder = box(HX0, HX1, yi, YS0 + SV_H_CASE, HZ0, HZ1)
    bridge = box(HX0 + 4, HX1, YS0 + SV_H_CASE - 1, Y_P1, BRIDGE_Z0, HZ1)
    w = cq.Workplane().add(b).union(holder).union(bridge)
    w = w.cut(box(X_H - SV_W / 2 - c, X_H + SV_W / 2 + c, yi - 1, YS0 + SV_H_CASE + 1,
                  Z_A - SV_SPLINE_OFF - c, Z_A + SV_L - SV_SPLINE_OFF + c))               # case, open both sides
    ez0 = Z_A - SV_SPLINE_OFF - (SV_EAR_LEN - SV_L) / 2 - c
    ez1 = Z_A + (SV_L - SV_SPLINE_OFF) + (SV_EAR_LEN - SV_L) / 2 + c
    w = w.cut(box(X_H - SV_W / 2 - c, X_H + SV_W / 2 + c, yi - 1, YS0 + SV_EAR_Z + SV_EAR_T + 0.1, ez0, ez1))  # ears in from -Y
    for xx in (HX0, X_H + SV_W / 2):                                                        # bolt access (abduction stack)
        w = w.cut(xcyl(12.5, xx, xx + HOLDER_WALL + 1.5, y=Y_A, z=Z_A))
    for xx in (X_H - 7.0, X_H + 7.0):                                                       # inner-cap inserts (top)
        w = w.cut(zcyl(INSERT_M3_HOLE, HZ1 - INSERT_M3_DEPTH, HZ1 + 0.01, x=xx, y=yi + 4.0))
    for xx in (X_H - 7.5, X_H + 7.5):                                                       # cheek screws
        w = w.cut(zcyl(M3_CLR, BRIDGE_Z0 - 0.01, HZ1 + 0.01, x=xx, y=(Y_P0 + Y_P1) / 2))
    return w


def bracket_cap():
    """Inner cover: pushes the hip-pitch servo outward against its ear ledges."""
    yi = YS0 - 3.0
    p = box(HX0 + 1, HX1, yi - 3.0, yi, HZ0 - 2.5, HZ1 + 3.0)
    p = p.union(box(X_H - 6, X_H + 6, yi, YS0, Z_A - 5, Z_A + 25))                          # presser
    p = p.union(box(HX0 + 1, HX1, yi - 3.0, yi + 8.0, HZ1, HZ1 + 3.0))                      # top tab
    p = p.union(box(X_H - 9, X_H + 9, yi - 3.0, yi + 4.0, HZ0 - 2.5, HZ0))                  # bottom hook
    for xx in (X_H - 7.0, X_H + 7.0):
        p = p.cut(zcyl(M3_CLR, HZ1 - 0.01, HZ1 + 3.01, x=xx, y=yi + 4.0))
    return p


def hip_cheek():
    """Bolt-on outer support of the hip-pitch joint: one 608, coaxial with the servo spline."""
    yc = (Y_P0 + Y_P1) / 2
    ch = ycyl(27.0, Y_P0, Y_P1, x=X_H, z=Z_A).union(box(X_H - 12.35, X_H + 12.35, Y_P0, Y_P1, Z_A, BRIDGE_Z0))
    ch = ch.cut(ycyl(BRG_OUTER_LAND, Y_P0 - 0.01, Y_BRG, x=X_H, z=Z_A))
    ch = ch.cut(ycyl(FIT_BRG_BORE, Y_BRG, Y_P1 + 0.01, x=X_H, z=Z_A))
    for xx in (X_H - 7.5, X_H + 7.5):
        ch = ch.cut(zcyl(INSERT_M3_HOLE, BRIDGE_Z0 - INSERT_M3_DEPTH, BRIDGE_Z0 + 0.01, x=xx, y=yc))
    return ch


# --------------------------------------------------------------- THIGH
def thigh3():
    """Thigh = hip hub (bolted to hip horn) + knee-servo frame + knee boss. Knee servo drops in
    from the inner side, ears seated on the inner face, 4 x M3 into inserts."""
    t = ycyl(34.0, Y_T0, Y_T1, x=X_H, z=Z_A)
    t = t.union(box(X_H - 15.0, X_H + 15.0, Y_T0, Y_T1, ZK + 5, Z_A - 12))
    t = t.union(ycyl(28.0, Y_T0, Y_T1, x=X_H, z=ZK))
    t = t.union(ycyl(BRG_INNER_LAND, Y_T1, Y_BRG, x=X_H, z=Z_A)).union(ycyl(BRG_INNER_LAND, Y_T1, Y_BRG, x=X_H, z=ZK))
    try:
        t = t.edges("|Y").fillet(2.0)
    except Exception:
        pass
    c = POCKET_CLR
    t = t.cut(box(X_H - SV_W / 2 - c, X_H + SV_W / 2 + c, Y_T0 - 0.01, Y_T1 + 0.01,
                  Z_A - D_KS - (SV_L - SV_SPLINE_OFF) - c, Z_A - D_KS + SV_SPLINE_OFF + c))   # knee servo window
    xc = Z_A - D_KS - (SV_L / 2 - SV_SPLINE_OFF)                                            # case centre z
    for dz in (-24.75, 24.75):
        for dx in (-5, 5):
            t = t.cut(ycyl(INSERT_M3_HOLE, Y_T0 - 0.01, Y_T0 + INSERT_M3_DEPTH, x=X_H + dx, z=xc + dz))
    # hip hub: horn-screw recess, captive bolt head (from horn side), M2 x4 to horn, sleeve socket
    t = t.cut(ycyl(HORN_SCREW_HEAD_D + 1.0, Y_T0 - 0.01, Y_T0 + CPL_RECESS, x=X_H, z=Z_A))
    t = t.cut(yhex(M6_HEAD_AF + FIT_HEX, Y_T0 + CPL_RECESS - 0.01, Y_T0 + CPL_RECESS + M6_HEAD_H, x=X_H, z=Z_A, rot=30))
    for zc in (Z_A, ZK):
        t = t.cut(ycyl(6.4, Y_T0, Y_BRG + 0.01, x=X_H, z=zc))
        t = t.cut(ycyl(FIT_SLEEVE, Y_BRG - SLEEVE_SOCKET, Y_BRG + 0.01, x=X_H, z=zc))
    for a in (45, 135, 225, 315):
        x = X_H + HORN_HOLE_R * math.cos(math.radians(a))
        z = Z_A + HORN_HOLE_R * math.sin(math.radians(a))
        t = t.cut(ycyl(M2_CLR, Y_T0 - 0.01, Y_T1 + 0.01, x=x, z=z))
        t = t.cut(ycyl(4.0, Y_T1 - 1.6, Y_T1 + 0.01, x=x, z=z))
    # knee bolt head pocket from the inner face (static, no key needed; hex prevents spin while tightening)
    t = t.cut(ycyl(KNEE_HEAD_D + 0.6, Y_T0 - 0.01, Y_T0 + KNEE_HEAD_H, x=X_H, z=ZK))
    # lightening slot between servo window and knee boss
    return t


def knee_servo_dummy():
    case = box(X_H - SV_W / 2, X_H + SV_W / 2, YK0, YK0 + SV_H_CASE,
               ZS - (SV_L - SV_SPLINE_OFF), ZS + SV_SPLINE_OFF)
    ex = (SV_EAR_LEN - SV_L) / 2
    ears = box(X_H - SV_W / 2, X_H + SV_W / 2, YK0 + SV_EAR_Z, YK0 + SV_EAR_Z + SV_EAR_T,
               ZS - (SV_L - SV_SPLINE_OFF) - ex, ZS + SV_SPLINE_OFF + ex)
    spline = ycyl(6.0, YK0 + SV_H_CASE, YK0 + SV_H_SPLINE, x=X_H, z=ZS)
    return case.union(ears).union(spline)


def hip_servo_dummy():
    """Hip-pitch servo, standing in the bracket, output +Y (spline end down)."""
    case = box(X_H - SV_W / 2, X_H + SV_W / 2, YS0, YS0 + SV_H_CASE, Z_A - SV_SPLINE_OFF, Z_A + SV_L - SV_SPLINE_OFF)
    ex = (SV_EAR_LEN - SV_L) / 2
    ears = box(X_H - SV_W / 2, X_H + SV_W / 2, YS0 + SV_EAR_Z, YS0 + SV_EAR_Z + SV_EAR_T,
               Z_A - SV_SPLINE_OFF - ex, Z_A + SV_L - SV_SPLINE_OFF + ex)
    spline = ycyl(6.0, YS0 + SV_H_CASE, YS0 + SV_H_SPLINE, x=X_H, z=Z_A)
    horn = ycyl(HORN_D, Y_T0 - 2.0, Y_T0, x=X_H, z=Z_A)
    return case.union(ears).union(spline).union(horn)


def pitch_hardware(zc, head_face, socket=False):
    """M6 bolt (head face given), 8 mm sleeve, 608, washer, nyloc, for hip (zc=Z_A) or knee (zc=ZK)."""
    hw = {}
    hw["608"] = bearing_608_y(Y_BRG, zc)
    hw["sleeve"] = ycyl(SLEEVE_OD, Y_BRG - SLEEVE_SOCKET + 0.1, Y_P1 - 0.1, x=X_H, z=zc).cut(
        ycyl(SLEEVE_ID, Y_BRG - SLEEVE_SOCKET, Y_P1, x=X_H, z=zc))
    hw["washer"] = ycyl(11.0, Y_P1, Y_P1 + WASHER_T, x=X_H, z=zc).cut(ycyl(6.4, Y_P1, Y_P1 + WASHER_T, x=X_H, z=zc))
    y0 = Y_P1 + WASHER_T
    hw["nyloc"] = yhex(10.0, y0, y0 + NYLOC6_H, x=X_H, z=zc, rot=30).cut(ycyl(6.0, y0, y0 + NYLOC6_H, x=X_H, z=zc))
    head = (ycyl(KNEE_HEAD_D, head_face - KNEE_HEAD_H, head_face, x=X_H, z=zc) if socket
            else yhex(M6_HEAD_AF, head_face - M6_HEAD_H, head_face, x=X_H, z=zc, rot=30))
    hw["bolt"] = head.union(ycyl(6.0, head_face, head_face + L2_BOLT, x=X_H, z=zc))
    return hw


def bearing_608_y(y0, zc):
    return ycyl(BRG_D, y0, y0 + BRG_B, x=X_H, z=zc).cut(ycyl(BRG_d, y0, y0 + BRG_B, x=X_H, z=zc))


# --------------------------------------------------------------- KNEE parallelogram
def cdir(psi):
    """Crank direction in the thigh-zero frame (x, z) for crank angle psi (deg, from thigh axis)."""
    r = math.radians(psi)
    return math.sin(r), -math.cos(r)


def servo_crank():
    """Knee crank on the knee-servo horn, modelled at psi = BETA (theta3 = 0)."""
    dx, dz = cdir(BETA)
    px, pz = X_H + CRANK_R * dx, ZS + CRANK_R * dz
    y0, y1 = Y_KHORN, Y_KHORN + CRANK_T
    hub = ycyl(HORN_D, y0, y1, x=X_H, z=ZS)
    L = CRANK_R
    arm = (cq.Workplane("XZ", origin=(0, y1, 0)).center(X_H + dx * L / 2, ZS + dz * L / 2)
           .rect(10.0, L).extrude(y1 - y0)
           .rotate((X_H + dx * L / 2, 0, ZS + dz * L / 2), (X_H + dx * L / 2, 1, ZS + dz * L / 2),
                   -math.degrees(math.atan2(dx, -dz))))
    boss = ycyl(10.0, y0, y1, x=px, z=pz)
    c = hub.union(arm).union(boss)
    c = c.cut(ycyl(7.0, y0, y1, x=X_H, z=ZS))
    for a in (45, 135, 225, 315):
        c = c.cut(ycyl(M2_CLR, y0, y1, x=X_H + HORN_HOLE_R * math.cos(math.radians(a)),
                       z=ZS + HORN_HOLE_R * math.sin(math.radians(a))))
    c = c.cut(ycyl(3.2, y0, y1, x=px, z=pz))
    c = c.cut(yhex(5.7, y0 - 0.01, y0 + 2.6, x=px, z=pz))                                   # captive M3 nut
    return c


def knee_horn():
    return ycyl(HORN_D, Y_KHORN - 2.0, Y_KHORN, x=X_H, z=ZS)


def shank():
    """Shank with 608 in its hub; elbow crank arm at BETA; foot boss for the rubber cap."""
    y0, y1 = Y_P0, Y_P1
    s = ycyl(30.0, y0, y1, x=X_H, z=ZK)
    pts = [(X_H - 8, ZK), (X_H + 8, ZK), (X_H + 5, ZK - L3), (X_H - 5, ZK - L3)]
    s = s.union(cq.Workplane("XZ", origin=(0, y1, 0)).polyline(pts).close().extrude(y1 - y0))
    s = s.union(ycyl(14.0, y0, y1, x=X_H, z=ZK - L3 + FOOT_D / 2 - 2))
    dx, dz = cdir(BETA)
    px, pz = X_H + CRANK_R * dx, ZK + CRANK_R * dz
    arm = cq.Workplane("XZ", origin=(0, y1, 0)).polyline(
        [(X_H - 7, ZK), (X_H + 7, ZK), (px + 5, pz), (px - 5, pz)]).close().extrude(y1 - y0)
    s = s.union(arm).union(ycyl(10.0, y0, y1, x=px, z=pz))
    s = s.cut(ycyl(BRG_OUTER_LAND, y0 - 0.01, Y_BRG, x=X_H, z=ZK))
    s = s.cut(ycyl(FIT_BRG_BORE, Y_BRG, y1 + 0.01, x=X_H, z=ZK))
    s = s.cut(ycyl(3.2, y0 - 0.01, y1 + 0.01, x=px, z=pz))
    s = s.cut(yhex(5.7, y0 - 0.01, y0 + 2.6, x=px, z=pz))
    return s


def foot_dummy():
    return cq.Workplane("XY").sphere(FOOT_D / 2).translate((X_H, (Y_P0 + Y_P1) / 2, ZK - L3))


def link():
    """Parallelogram coupler, modelled at theta3 = 0 (psi = BETA). Brass-tube bushings (4 mm OD)."""
    dx, dz = cdir(BETA)
    a = (X_H + CRANK_R * dx, ZS + CRANK_R * dz)
    b = (X_H + CRANK_R * dx, ZK + CRANK_R * dz)
    y0, y1 = Y_CPL0, Y_CPL0 + COUPLER_T
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    ang = math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
    bar = (cq.Workplane("XZ", origin=(0, y1, 0)).center(mx, mz).rect(8.0, L).extrude(y1 - y0)
           .rotate((mx, 0, mz), (mx, 1, mz), -ang))
    l = bar.union(ycyl(10.0, y0, y1, x=a[0], z=a[1])).union(ycyl(10.0, y0, y1, x=b[0], z=b[1]))
    for p in (a, b):
        l = l.cut(ycyl(4.1, y0 - 0.01, y1 + 0.01, x=p[0], z=p[1]))
    return l


def pin(x, z, y_start):
    """M3 pin: nut captive in crank/shank, bolt head outside the coupler."""
    return ycyl(3.0, y_start, Y_CPL0 + COUPLER_T + 0.6, x=x, z=z).union(
        ycyl(5.5, Y_CPL0 + COUPLER_T + 0.6, Y_CPL0 + COUPLER_T + 3.6, x=x, z=z))


def link_bushing(x, z):
    return ycyl(4.0, Y_CPL0 - 0.0, Y_CPL0 + COUPLER_T + 0.1, x=x, z=z).cut(
        ycyl(3.1, Y_CPL0, Y_CPL0 + COUPLER_T + 0.1, x=x, z=z))


# --------------------------------------------------------------- one leg, grouped, at zero pose
def leg_groups():
    hip_hw = pitch_hardware(Z_A, Y_T0 + CPL_RECESS + M6_HEAD_H)
    knee_hw = pitch_hardware(ZK, Y_T0 + KNEE_HEAD_H, socket=True)
    knee_hw.pop("608")
    dx, dz = cdir(BETA)
    ps = (X_H + CRANK_R * dx, ZS + CRANK_R * dz)
    pk = (X_H + CRANK_R * dx, ZK + CRANK_R * dz)
    G = {
        "BODY": {"cartridge": J2B(cartridge()), "608a_in": J2B(bearing_608(Y_B1)), "608a_out": J2B(bearing_608(Y_B2)),
                 "abd_servo": J2B(mg996r_dummy())},
        "BRACKET": {"bracket": shoulder_bracket(), "bracket_cap": bracket_cap(), "hip_cheek": hip_cheek(),
                    "hip_servo": hip_servo_dummy(), "abd_coupler": J2B(coupler()), "abd_spacer": J2B(spacer()),
                    "abd_sleeve": J2B(sleeve()), "abd_bolt": J2B(hip_bolt()), "abd_nut": J2B(hip_nut()),
                    "608_hip": hip_hw.pop("608")},
        "THIGH": {"thigh": thigh3(), "knee_servo": knee_servo_dummy(),
                  **{f"hip_{k}": v for k, v in hip_hw.items()}, **{f"knee_{k}": v for k, v in knee_hw.items()}},
        "SHANK": {"shank": shank(), "foot": foot_dummy(), "608_knee": knee_hw_bearing(), "pin_k": pin(*pk, Y_P0)},
        "CRANK": {"knee_horn": knee_horn(), "crank": servo_crank(), "pin_s": pin(*ps, Y_KHORN)},
        "LINK": {"link": link(), "bush_s": link_bushing(*ps), "bush_k": link_bushing(*pk)},
    }
    out = {}
    for g, d in G.items():
        out[g] = {k: (v.val() if isinstance(v, cq.Workplane) else v) for k, v in d.items()}
    return out


def knee_hw_bearing():
    return bearing_608_y(Y_BRG, ZK)


def pose_leg(groups, th1, th2, th3):
    """Return {group: {name: shape}} posed (FL convention, degrees)."""
    dx0, dz0 = cdir(BETA)
    dx1, dz1 = cdir(BETA + th3)
    neg_y = cq.Vector(0, -1, 0)

    def rot(s, c, axis, ang):
        if abs(ang) < 1e-9:
            return s
        return s.rotate(c, c + axis, ang)

    res = {}
    for g, d in groups.items():
        res[g] = {}
        for k, s in d.items():
            if g == "SHANK":
                s = rot(s, cq.Vector(X_H, 0, ZK), neg_y, th3)
            elif g == "CRANK":
                s = rot(s, cq.Vector(X_H, 0, ZS), neg_y, th3)
            elif g == "LINK":
                s = s.translate(cq.Vector(CRANK_R * (dx1 - dx0), 0, CRANK_R * (dz1 - dz0)))
            if g in ("THIGH", "SHANK", "CRANK", "LINK"):
                s = rot(s, cq.Vector(X_H, 0, Z_A), neg_y, th2)
            if g != "BODY":
                s = rot(s, cq.Vector(0, Y_A, Z_A), cq.Vector(1, 0, 0), th1)
            res[g][k] = s
    return res
