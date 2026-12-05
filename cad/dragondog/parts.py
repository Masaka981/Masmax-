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


def thigh():
    """Hip hub + 75 mm thigh to the knee pivot. Knee-servo mount is added once
    the knee linkage is measured (M12-M18); this version carries the hub,
    beam and knee pivot only."""
    R1, R2, L = HUB_D / 2, KNEE_BOSS_D / 2, THIGH_LEN
    nz = (R1 - R2) / L
    nx = math.sqrt(1 - nz * nz)
    pts = [(nx * R1, nz * R1), (nx * R2, -L + nz * R2), (-nx * R2, -L + nz * R2), (-nx * R1, nz * R1)]
    T = Y_HUB1 - Y_HUB0
    sk = (cq.Workplane("XZ", origin=(0, Y_HUB1, HIP_Z)).polyline(pts).close().extrude(T))
    t = sk.union(ycyl(HUB_D, Y_HUB0, Y_HUB1, z=HIP_Z)).union(ycyl(KNEE_BOSS_D, Y_HUB0, Y_HUB1, z=HIP_Z - L))
    # lightening window in the beam
    win_pts = [(0.45 * nx * R1, -R1 - 4), (0.45 * nx * R2 + 2, -L + R2 + 6),
               (-0.45 * nx * R2 - 2, -L + R2 + 6), (-0.45 * nx * R1, -R1 - 4)]
    t = t.cut(cq.Workplane("XZ", origin=(0, Y_HUB1, HIP_Z)).polyline(win_pts).close().extrude(T))
    t = t.union(ycyl(BRG_INNER_LAND, Y_CART_END, Y_HUB0, z=HIP_Z))           # outer inner-race nose
    t = t.cut(ycyl(6.4, Y_CART_END, Y_HUB1, z=HIP_Z))
    t = t.cut(ycyl(FIT_SLEEVE, Y_CART_END, Y_CART_END + SLEEVE_SOCKET, z=HIP_Z))
    t = t.cut(yhex(M6_HEAD_AF + FIT_HEX, Y_HEAD, Y_HUB1 + 0.01, z=HIP_Z, rot=30))  # keyed bolt head
    t = t.cut(ycyl(KNEE_PIN_HOLE, Y_HUB0, Y_HUB1, z=HIP_Z - L))
    return t


# ----------------------------------------------------------------- printed: body
def hip_station():
    """Front hip station (both sides) in STATION-LOCAL x (axis at x=0)."""
    xf, xb = ST_X_FRONT, -ST_X_BACK
    s = box(xb, xf, -Y_WALL_OUT, Y_WALL_OUT, 0, STATION_H)
    s = s.edges("|Z").fillet(3)
    ear_x = (SV_EAR_LEN - SV_L) / 2
    for side in (1, -1):
        def m(w):
            return w if side == 1 else w.mirror("XZ")
        c = POCKET_CLR
        z0 = HIP_Z - SV_W / 2 - c
        pocket = box(-(SV_L - SV_SPLINE_OFF) - c, SV_SPLINE_OFF + c, Y_SV_BOTTOM, Y_SV_BOTTOM + SV_H_CASE + 0.5,
                     z0, STATION_H + 1)
        ys = Y_SV_BOTTOM + SV_EAR_Z
        ear = box(-(SV_L - SV_SPLINE_OFF) - ear_x - c, SV_SPLINE_OFF + ear_x + c, ys - 0.1, ys + SV_EAR_T + 0.1,
                  z0, STATION_H + 1)
        horn_cav = ycyl(27.0, Y_SV_BOTTOM + SV_H_CASE, Y_WALL_IN, z=HIP_Z).union(
            box(-13.5, 13.5, Y_SV_BOTTOM + SV_H_CASE, Y_WALL_IN, HIP_Z, STATION_H + 1))
        wall_hole = ycyl(CPL_D + 1.5, Y_WALL_IN - 0.01, Y_WALL_OUT, z=HIP_Z)
        counterbore = ycyl(SPIGOT_D + 2 * 0.1, Y_WALL_OUT - SPIGOT_L, Y_WALL_OUT + 0.01, z=HIP_Z)
        cable = box(-ST_X_BACK - 1, 5, 4, Y_WALL_IN - 6, 3, z0 + 0.01)                 # under-servo channel
        port = box(-36, -26, Y_SV_BOTTOM + 15, Y_WALL_OUT + 1, 3, z0 + 0.01)          # knee lead port
        void = box(-34, -17, Y_SV_BOTTOM + SV_H_CASE + 1.5, Y_WALL_IN - 1.5, 4, STATION_H + 1)  # lightening
        for cut in (pocket, ear, horn_cav, wall_hole, counterbore, cable, port, void):
            s = s.cut(m(cut))
        for sx in (-1, 1):
            for sz in (-1, 1):
                s = s.cut(m(ycyl(INSERT_M3_HOLE, Y_WALL_OUT - INSERT_M3_DEPTH, Y_WALL_OUT,
                                 x=sx * CART_SCREW, z=HIP_Z + sz * CART_SCREW)))
        for x in (xb + 3.5, xf - 3.5):                                                   # cap inserts
            s = s.cut(m(zcyl(INSERT_M3_HOLE, STATION_H - INSERT_M3_DEPTH, STATION_H, x=x, y=45)))
        for z in (10, 30):                                                               # tray inserts
            s = s.cut(m(cq.Workplane("YZ", origin=(xb, 42, z)).circle(INSERT_M3_HOLE / 2).extrude(INSERT_M3_DEPTH)))
    s = s.cut(box(xb - 1, -30, -15, 15, 3, HIP_Z - SV_W / 2 - POCKET_CLR + 0.01))       # cable to tray
    return s


def station_cap():
    xf, xb = ST_X_FRONT, -ST_X_BACK
    c = box(xb, xf, -Y_WALL_OUT, Y_WALL_OUT, STATION_H, STATION_H + CAP_T).edges("|Z").fillet(3)
    for side in (1, -1):
        presser = box(-(SV_L - SV_SPLINE_OFF) + 3, SV_SPLINE_OFF - 3, Y_SV_BOTTOM + 3, Y_SV_BOTTOM + SV_EAR_Z - 1,
                      HIP_Z + SV_W / 2, STATION_H)
        c = c.union(presser if side == 1 else presser.mirror("XZ"))
        for x in (xb + 3.5, xf - 3.5):
            c = c.cut(zcyl(M3_CLR, STATION_H, STATION_H + CAP_T, x=x, y=side * 45))
    # windows over the horn/coupler so the lock-pin and coupler screws stay visible
    for side in (1, -1):
        c = c.cut(box(-8, 8, side * 40 - 5, side * 40 + 5, STATION_H, STATION_H + CAP_T))
    return c


def tray():
    """Electronics spine, between the two stations. Body X coordinates."""
    L2 = TRAY_LEN / 2
    H = STATION_H
    t = box(-L2, L2, -Y_WALL_OUT, Y_WALL_OUT, 0, H)
    t = t.cut(box(-L2 + WALL, L2 - WALL, -Y_WALL_OUT + WALL, Y_WALL_OUT - WALL, WALL, H + 1))
    for sx in (-1, 1):                                       # end-wall screw holes + cable openings
        xw = sx * (L2 - WALL / 2)
        for y in (-42, 42):
            for z in (10, 30):
                t = t.cut(cq.Workplane("YZ", origin=(xw - WALL, y, z)).circle(M3_CLR / 2).extrude(2 * WALL))
        t = t.cut(box(xw - WALL, xw + WALL, -15, 15, WALL, 22))
    for i in range(7):                                       # floor vents
        x = -L2 + 20 + i * (TRAY_LEN - 40) / 6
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


def top_cover():
    """Vented electronics cover with a low dorsal ridge."""
    L2 = TRAY_LEN / 2
    c = box(-L2, L2, -Y_WALL_OUT, Y_WALL_OUT, STATION_H, STATION_H + 3)
    lip = box(-L2 + WALL + 0.3, L2 - WALL - 0.3, -Y_WALL_OUT + WALL + 0.3, Y_WALL_OUT - WALL - 0.3, STATION_H - 3,
              STATION_H)
    lip = lip.cut(box(-L2 + 2 * WALL, L2 - 2 * WALL, -Y_WALL_OUT + 2 * WALL, Y_WALL_OUT - 2 * WALL, STATION_H - 4,
                      STATION_H + 1))
    c = c.union(lip)
    for i in range(9):                                        # vents over the bucks
        x = -L2 + 15 + i * 13
        c = c.cut(box(x, x + 4, 12, 42, STATION_H - 1, STATION_H + 4))
    for x0 in BUCK_X0:                                        # hold-down ribs over the bucks
        c = c.union(box(x0 + 5, x0 + BUCK_L - 5, BUCK_PLANE_Y - 0.5, BUCK_PLANE_Y + PCB_T + 0.5,
                        WALL + 2 + BUCK_W + 0.5, STATION_H))
    for x in RIDGE_TAB_X:                                     # slots for the separate dorsal ridge
        c = c.cut(box(x - 6, x + 6, -2.1, 2.1, STATION_H - 1, STATION_H + 4))
    return c


def dorsal_ridge():
    """Dragon dorsal spikes, separate part (keeps the cover support-free).
    Tabs push into the cover slots; print lying on its side."""
    L2 = TRAY_LEN / 2
    r = box(-L2 + 8, L2 - 8, -2, 2, STATION_H + 3, STATION_H + 6)
    for x in RIDGE_TAB_X:
        r = r.union(box(x - 5.9, x + 5.9, -2, 2, STATION_H, STATION_H + 3))
        spike = (cq.Workplane("XZ", origin=(0, 2, 0))
                 .polyline([(x - 11, STATION_H + 6), (x + 9, STATION_H + 6), (x - 7, STATION_H + 20)])
                 .close().extrude(4))
        r = r.union(spike)
    return r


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
