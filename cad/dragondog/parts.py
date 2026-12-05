"""DragonDog parametric parts (CadQuery). All parts are built in BODY coordinates
for the front-left (FL) corner; other corners are produced by mirroring in
build.py. Print orientation is applied only at export time.
"""
import math
import cadquery as cq
from params import *  # noqa: F401,F403

AX = (0, 1, 0)  # hip axis direction (Y)


# ----------------------------------------------------------------- helpers
def ycyl(d, y0, y1, x=0.0, z=0.0):
    """Cylinder of diameter d along +Y from y0 to y1, axis at (x, z)."""
    return cq.Workplane("XZ", origin=(x, y1, z)).circle(d / 2).extrude(y1 - y0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def yhex(af, y0, y1, x=0.0, z=0.0, rot=0.0):
    """Hex prism (across flats af) along +Y."""
    d = af / math.cos(math.radians(30))
    return (cq.Workplane("XZ", origin=(x, y1, z)).transformed(rotate=(0, 0, rot))
            .polygon(6, d).extrude(y1 - y0))


def zcyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(d / 2).extrude(z1 - z0)


# ----------------------------------------------------------------- reference (non-printed) models
def mg996r_dummy():
    """Simplified MG996R: case, ears, spline, round horn. Left hip, spline +Y."""
    x0 = -SV_SPLINE_OFF               # spline end of case (towards body end, +X local)
    xs = [-(SV_L - SV_SPLINE_OFF), SV_SPLINE_OFF]
    z0, z1 = HIP_Z - SV_W / 2, HIP_Z + SV_W / 2
    case = box(xs[0], xs[1], Y_SV_BOTTOM, Y_SV_BOTTOM + SV_H_CASE, z0, z1)
    ear_x = (SV_EAR_LEN - SV_L) / 2
    ears = box(xs[0] - ear_x, xs[1] + ear_x, Y_SV_BOTTOM + SV_EAR_Z, Y_SV_BOTTOM + SV_EAR_Z + SV_EAR_T, z0, z1)
    spline = ycyl(6.0, Y_SV_BOTTOM + SV_H_CASE, Y_SPLINE_TOP, z=HIP_Z)
    horn = ycyl(HORN_D, Y_HORN - 2.0, Y_HORN, z=HIP_Z)
    screw = ycyl(HORN_SCREW_HEAD_D, Y_HORN, Y_HORN + HORN_SCREW_HEAD_H, z=HIP_Z)
    del x0
    return case.union(ears).union(spline).union(horn).union(screw)


def bearing_608(y0):
    outer = ycyl(BRG_D, y0, y0 + BRG_B, z=HIP_Z)
    return outer.cut(ycyl(BRG_d, y0, y0 + BRG_B, z=HIP_Z))


def hip_bolt():
    head = yhex(M6_HEAD_AF, Y_HEAD, Y_HEAD + M6_HEAD_H, z=HIP_Z, rot=30)
    shank = ycyl(6.0, Y_HEAD - HIP_BOLT_L, Y_HEAD, z=HIP_Z)
    return head.union(shank)


def hip_nut():
    return yhex(M6_NUT_AF, Y_NUT0, Y_NUT0 + M6_NUT_H, z=HIP_Z, rot=30).cut(ycyl(6.0, Y_NUT0, Y_NUT0 + M6_NUT_H, z=HIP_Z))


def sleeve():
    y0 = Y_B1 - SLEEVE_SOCKET + 0.1
    return ycyl(SLEEVE_OD, y0, y0 + SLEEVE_L, z=HIP_Z).cut(ycyl(SLEEVE_ID, y0, y0 + SLEEVE_L, z=HIP_Z))


# ----------------------------------------------------------------- printed: hip joint
def coupler():
    """Torque-only link: servo horn -> M6 nut -> clamped bearing stack."""
    c = ycyl(CPL_D, Y_HORN, Y_CPL_END, z=HIP_Z)
    c = c.union(ycyl(BRG_INNER_LAND, Y_CPL_END, Y_B1, z=HIP_Z))          # inner-race nose
    c = c.cut(ycyl(HORN_SCREW_HEAD_D + 1.0, Y_HORN, Y_NUT0, z=HIP_Z))   # horn screw head recess
    c = c.cut(yhex(M6_NUT_AF + FIT_HEX, Y_NUT0 - 0.01, Y_NUT0 + M6_NUT_H, z=HIP_Z, rot=30))  # captive nut
    c = c.cut(ycyl(6.4, Y_HORN, Y_B1, z=HIP_Z))                          # bolt
    c = c.cut(ycyl(FIT_SLEEVE, Y_B1 - SLEEVE_SOCKET, Y_B1, z=HIP_Z))      # sleeve socket
    for a in (45, 135, 225, 315):                                        # 4 x M2 into horn
        x = HORN_HOLE_R * math.cos(math.radians(a))
        z = HIP_Z + HORN_HOLE_R * math.sin(math.radians(a))
        c = c.cut(ycyl(M2_CLR, Y_HORN, Y_CPL_END, x=x, z=z))
        c = c.cut(ycyl(4.0, Y_CPL_END - 1.6, Y_CPL_END, x=x, z=z))       # head counterbore
    # neutral lock-pin hole (top, at neutral = thigh vertical)
    lock_y = Y_WALL_OUT + CART_FLANGE_T / 2
    c = c.cut(cq.Workplane("XY", origin=(0, lock_y, HIP_Z + CPL_D / 2 - 3.0)).circle(1.6).extrude(5))
    return c


def spacer():
    L = SHOULDER - PRELOAD
    y0 = Y_B1 + BRG_B + PRELOAD / 2
    return ycyl(BRG_INNER_LAND, y0, y0 + L, z=HIP_Z).cut(ycyl(SLEEVE_OD + 0.3, y0, y0 + L, z=HIP_Z))


def cartridge():
    """Two-608 bearing cartridge, flange-bolted to the hip station side wall."""
    y_sp = Y_WALL_OUT - SPIGOT_L
    y_fl = Y_WALL_OUT + CART_FLANGE_T
    f = (cq.Workplane("XZ", origin=(0, y_fl, HIP_Z)).rect(CART_FLANGE, CART_FLANGE)
         .extrude(CART_FLANGE_T).edges("|Y").fillet(4))
    c = f.union(ycyl(SPIGOT_D, y_sp, Y_WALL_OUT, z=HIP_Z)).union(ycyl(CART_OD, Y_WALL_OUT, Y_CART_END, z=HIP_Z))
    c = c.cut(ycyl(CPL_D + 1.5, y_sp, Y_B1, z=HIP_Z))                       # coupler clearance
    c = c.cut(ycyl(FIT_BRG_BORE, Y_B1, Y_B1 + BRG_B, z=HIP_Z))              # inner 608 seat
    c = c.cut(ycyl(BRG_OUTER_LAND, Y_B1 + BRG_B, Y_B2, z=HIP_Z))            # shoulder
    c = c.cut(ycyl(FIT_BRG_BORE, Y_B2, Y_CART_END, z=HIP_Z))                # outer 608 seat
    c = c.faces(">Y").edges("not %LINE").chamfer(0.4)                       # lead-in
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = c.cut(ycyl(M3_CLR, y_sp, y_fl, x=sx * CART_SCREW, z=HIP_Z + sz * CART_SCREW))
    lock_y = Y_WALL_OUT + CART_FLANGE_T / 2                                  # lock pin through flange
    c = c.cut(cq.Workplane("XY", origin=(0, lock_y, HIP_Z)).circle(1.6).extrude(CART_FLANGE / 2 + 1))
    return c


def bracket_hub_J():
    """Abduction output hub (J frame): becomes the root of the shoulder bracket."""
    T = Y_HUB1 - Y_HUB0
    t = ycyl(HUB_D, Y_HUB0, Y_HUB1, z=HIP_Z)
    t = t.union(ycyl(BRG_INNER_LAND, Y_CART_END, Y_HUB0, z=HIP_Z))
    t = t.cut(ycyl(6.4, Y_CART_END, Y_HUB1, z=HIP_Z))
    t = t.cut(ycyl(FIT_SLEEVE, Y_CART_END, Y_CART_END + SLEEVE_SOCKET, z=HIP_Z))
    t = t.cut(yhex(M6_HEAD_AF + FIT_HEX, Y_HEAD, Y_HUB1 + 0.01, z=HIP_Z, rot=30))
    del T
    return t


# ----------------------------------------------------------------- printed: body
def tray():
    """Electronics spine, between the two stations. Body X coordinates."""
    L2 = TRAY_LEN2 / 2
    H = STN_H
    t = box(-L2, L2, -Y_WALL_OUT, Y_WALL_OUT, 0, H).edges("|X and <Z").fillet(5.0)        # rounded belly
    t = t.cut(box(-L2 + WALL, L2 - WALL, -Y_WALL_OUT + WALL, Y_WALL_OUT - WALL, WALL, H + 1))
    for sx in (-1, 1):                                       # end-wall screw holes + cable openings
        xw = sx * (L2 - WALL / 2)
        for y in (-48, 48):
            for z in (10, 50):
                t = t.cut(cq.Workplane("YZ", origin=(xw - WALL, y, z)).circle(M3_CLR / 2).extrude(2 * WALL))
        t = t.cut(box(xw - WALL, xw + WALL, -15, 15, WALL, 22))
    for i in range(7):                                       # floor vents
        x = -L2 + 20 + i * (TRAY_LEN2 - 40) / 6
        t = t.cut(box(x - 2, x + 2, -30, 30, -1, WALL + 1))
    # PCB: drop-in on two edge ledges, held by two clamp bars (no PCB holes needed).
    x_p0 = PCB_X0
    y_p0 = PCB_Y0
    zg = WALL + PCB_UNDER
    for ye in (y_p0, y_p0 + PCB_W - 3):
        t = t.union(box(x_p0, x_p0 + PCB_L, ye, ye + 3, WALL, zg))
    for xc in PCB_PILLAR_X:
        for yc in PCB_PILLAR_Y:
            t = t.union(box(xc - 3.5, xc + 3.5, yc - 3.5, yc + 3.5, WALL, zg + PCB_T))
            t = t.cut(zcyl(INSERT_M3_HOLE, zg + PCB_T - INSERT_M3_DEPTH, zg + PCB_T + 1, x=xc, y=yc))
    # 2 x buck converters standing on edge along the +Y wall (vertical = better convection,
    # inductors face inward, vents above). Drop-in slotted posts.
    yb = BUCK_PLANE_Y
    for x0 in BUCK_X0:
        t = t.union(box(x0, x0 + BUCK_L, yb - 1.5, yb + PCB_T + 1.5, WALL, WALL + 3))
        t = t.cut(box(x0 - 0.5, x0 + BUCK_L + 0.5, yb - 0.2, yb + PCB_T + 0.2, WALL + 1, WALL + 4))
        for xp, sx0, sx1 in ((x0 - 1, x0 - 0.5, x0 + 2.01), (x0 + BUCK_L + 1, x0 + BUCK_L - 2.01, x0 + BUCK_L + 0.5)):
            t = t.union(box(xp - 3, xp + 3, yb - 3, Y_WALL_OUT - WALL, WALL, WALL + 1 + BUCK_W))
            t = t.cut(box(sx0, sx1, yb - 0.2, yb + PCB_T + 0.2, WALL + 1, WALL + 2 + BUCK_W))
    # HC-05 clip cradle at the front of the bay, away from the buck inductors
    xh, yh = HC05_X0, HC05_Y0
    cr = box(xh - 2, xh + HC05_W + 2, yh - 2, yh + HC05_L + 2, WALL, WALL + 8)
    cr = cr.cut(box(xh, xh + HC05_W, yh, yh + HC05_L, WALL + 2, WALL + 9))
    cr = cr.cut(box(xh + 3, xh + HC05_W - 3, yh + HC05_L - 1, yh + HC05_L + 3, WALL + 2, WALL + 9))  # pin/lead exit
    t = t.union(cr)
    # side cable channels (along each wall, above the floor)
    return t


# ----------------------------------------------------------------- stage 4: streamlined body envelope
CAP_SCREWS = ((X_SV_BOT - STN_END_WALL + 3.0, 48.0), (X_SV_BOT - STN_END_WALL + 3.0, -48.0),
              (BODY_LEN / 2 - 2.5, 13.0), (BODY_LEN / 2 - 2.5, -13.0))   # station cap screws, FL orientation (x > 0)
# dorsal line: outer top of the back = STN_H + DOME_H(x) (withers highest, rump lowest)
DOME = ((-TRAY_LEN2 / 2, 6.0), (-45.0, 10.0), (0.0, 11.5), (45.0, 13.0), (TRAY_LEN2 / 2, 6.0))
DOME_T = 3.0


def dome_h(x):
    for (x0, h0), (x1, h1) in zip(DOME, DOME[1:]):
        if x0 <= x <= x1:
            return h0 + (h1 - h0) * (x - x0) / (x1 - x0)
    return DOME[0][1] if x < DOME[0][0] else DOME[-1][1]


def _ell_wire(x, hw, hh, zc):
    if hw >= hh:
        return cq.Wire.makeEllipse(hw, hh, cq.Vector(x, 0, zc), cq.Vector(1, 0, 0), cq.Vector(0, 1, 0))
    return cq.Wire.makeEllipse(hh, hw, cq.Vector(x, 0, zc), cq.Vector(1, 0, 0), cq.Vector(0, 0, 1))


def dome_shell(secs, z0, t, x0, x1):
    """Shell between an elliptic-section loft [(x, half-width, height above z0)] and the same loft lowered by t,
    kept above z = z0 and between x0 and x1."""
    outer = cq.Solid.makeLoft([_ell_wire(x, hw, hh, z0) for x, hw, hh in secs], True)
    keep = cq.Solid.makeBox(x1 - x0, 200, 100, cq.Vector(x0, -100, z0))
    sh = outer.cut(outer.translate(cq.Vector(0, 0, -t))).intersect(keep)
    return sh, outer.intersect(keep)


def plan_solid(x0, x1, z0, z1, rear=False):
    """Station plan (FL orientation, x > 0): full width 52.5 at the tray, narrowing to W_STN beside the leg pods,
    rounded nose. rear=True narrows earlier (the rear pods reach further inboard)."""
    xn0, xn1 = (100.0, 108.0) if not rear else (88.9, 91.0)
    W, Wf = W_STN, Y_WALL_OUT
    pts = [(x0, -Wf), (xn0, -Wf), (xn1, -W), (x1, -W), (x1, W), (xn1, W), (xn0, Wf), (x0, Wf)]
    s = cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts).close().extrude(z1 - z0)
    return s.edges("|Z").edges(">X").fillet(12.0)


def top_cover():
    """Domed back cover (stage 4: streamlined dorsal line) with the stage-1 lip, buck ribs, vents and ridge slots."""
    L2 = TRAY_LEN2 / 2
    secs = [(x, Y_WALL_OUT, dome_h(x)) for x in (-L2, -45.0, 0.0, 45.0, L2)]
    c, _ = dome_shell(secs, STN_H, DOME_T, -L2, L2)
    c = cq.Workplane().add(c)
    lip = box(-L2 + WALL + 0.3, L2 - WALL - 0.3, -Y_WALL_OUT + WALL + 0.3, Y_WALL_OUT - WALL - 0.3, STN_H - 3,
              STN_H + 0.01)
    lip = lip.cut(box(-L2 + 2 * WALL, L2 - 2 * WALL, -Y_WALL_OUT + 2 * WALL, Y_WALL_OUT - 2 * WALL, STN_H - 4,
                      STN_H + 1))
    c = c.union(lip)
    for i in range(9):                                        # vents over the bucks
        x = -L2 + 15 + i * 13
        c = c.cut(box(x, x + 4, 14, 40, STN_H - 1, STN_H + 20))
    for x0 in BUCK_X0:                                        # hold-down ribs over the bucks
        c = c.union(box(x0 + 5, x0 + BUCK_L - 5, BUCK_PLANE_Y - 0.5, BUCK_PLANE_Y + PCB_T + 0.5,
                        WALL + 2 + BUCK_W + 0.5, STN_H + 1.0))
    for x in RIDGE_TAB_X:                                     # slots for the separate dorsal ridge
        c = c.cut(box(x - 6, x + 6, -2.1, 2.1, STN_H - 1, STN_H + 20))
    return c


def dorsal_ridge():
    """Dragon dorsal spikes riding on the dome crest (separate part, keeps the cover support-free).
    Tabs push into the cover slots; print lying on its side."""
    L2 = TRAY_LEN2 / 2
    xs = [-L2 + 8 + i * (TRAY_LEN2 - 16) / 24 for i in range(25)]
    top = [(x, STN_H + dome_h(x) + 0.4) for x in xs]
    spine = [(x, z + 3.0) for x, z in top] + [(x, z) for x, z in reversed(top)]
    r = cq.Workplane("XZ", origin=(0, 2, 0)).polyline(spine).close().extrude(4)
    for x in RIDGE_TAB_X:
        zt = STN_H + dome_h(x)
        r = r.union(box(x - 5.9, x + 5.9, -2, 2, zt - DOME_T, zt + 0.5))
        h = 14.0 + 3.0 * (x + 60) / 120
        spike = (cq.Workplane("XZ", origin=(0, 2, 0))
                 .polyline([(x - 11, zt + 2.5), (x + 9, zt + 2.5), (x - 7, zt + 2.5 + h)])
                 .close().extrude(4))
        r = r.union(spike)
    return r


def rump_fairing():
    """Streamlined rump over the rear station cap (world frame, x < 0); clamped by the 4 rear cap screws."""
    x0, x1 = -(BODY_LEN / 2), -(X_SV_BOT - STN_END_WALL)
    z0 = STN_H + CAP_T
    secs = [(x0 + 0.5, 26.0, 1.0), (x0 + 8.0, 42.0, 4.0), (-115.0, W_STN, 6.5), (-93.0, W_STN + 1.0, 5.0),
            (x1, Y_WALL_OUT, 3.0)]
    sh, solid = dome_shell(secs, z0, 2.5, x0, x1)
    foot = plan_solid(-x1, -x0, z0 - 1, z0 + 30, rear=True).val().mirror("YZ")
    sh = sh.intersect(foot)
    for xs, ys in CAP_SCREWS:
        boss = zcyl(8.0, z0, z0 + 20, x=-xs, y=ys).val().intersect(solid)
        sh = sh.fuse(boss).cut(zcyl(M3_CLR, z0 - 1, z0 + 21, x=-xs, y=ys).val())
    return sh.clean()


def pcb_clamp():
    """Clamp bar pressing one short edge of the PCB (print 2)."""
    xc = PCB_PILLAR_X[0]
    zg = WALL + PCB_UNDER + PCB_T
    y0, y1 = PCB_PILLAR_Y[0] - 3.5, PCB_PILLAR_Y[1] + 3.5
    b = box(xc - 3.5, PCB_X0 + 2.5, y0, y1, zg, zg + 3)
    for yc in PCB_PILLAR_Y:
        b = b.cut(zcyl(M3_CLR, zg, zg + 3, x=xc, y=yc))
    return b


# ----------------------------------------------------------------- tolerance coupon
def coupon():
    """Print this first. Each feature is labelled by its CAD size."""
    T = 9.0
    c = box(0, 150, 0, 70, 0, T)
    feats = []
    for i, d in enumerate((21.9, 22.0, 22.1, 22.2, 22.3)):                # 608 seats
        x = 15 + i * 30
        c = c.cut(zcyl(d, T - BRG_B, T + 1, x=x, y=17)).cut(zcyl(BRG_OUTER_LAND, -1, T, x=x, y=17))
        feats.append(f"608 bore {d:.1f} @ x={x}")
    for i, d in enumerate((8.0, 8.1, 8.2)):                               # 8 mm sleeve sockets
        x = 12 + i * 14
        c = c.cut(zcyl(d, 3, T + 1, x=x, y=45))
        feats.append(f"sleeve {d:.1f} @ x={x}")
    for i, af in enumerate((10.0, 10.2, 10.4)):                           # M6 hex head/nut pockets
        x = 60 + i * 16
        dd = af / math.cos(math.radians(30))
        c = c.cut(cq.Workplane("XY", origin=(x, 45, T - 5.3)).polygon(6, dd).extrude(6))
        c = c.cut(zcyl(6.4, -1, T, x=x, y=45))
        feats.append(f"M6 hex AF {af:.1f} @ x={x}")
    for i, d in enumerate((3.8, 4.0, 4.2)):                               # M3 heat-set inserts
        x = 112 + i * 12
        c = c.cut(zcyl(d, T - INSERT_M3_DEPTH, T + 1, x=x, y=45))
        feats.append(f"M3 insert {d:.1f} @ x={x}")
    # MG996R ear-slot gauge (slot widths for SV_EAR_T + clearance)
    for i, w in enumerate((2.6, 2.7, 2.8, 2.9)):
        x = 12 + i * 12
        c = c.cut(box(x, x + w, 56, 70.1, 2, T + 1))
        feats.append(f"ear slot {w:.1f} @ x={x}")
    # spigot/counterbore pair is checked with the cartridge itself
    # index notches along the front edge: count = feature index
    return c, feats
