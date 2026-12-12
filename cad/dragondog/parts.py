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


# ----------------------------------------------------------------- M3 nut traps (stage 6: nuts replace inserts)
def _hexw(plane, origin, af, length, rot):
    d = af / math.cos(math.radians(30))
    return cq.Workplane(plane, origin=origin).transformed(rotate=(0, 0, rot)).polygon(6, d).extrude(length)


def hex_pocket(axis, c, t0, t1, af=None, rot=0.0):
    """Hex nut pocket (across flats af, default M3_TRAP_AF) along axis 'x'/'y'/'z' from t0 to t1 (t1 > t0),
    centred at c = (the two other coordinates, in order (y,z) / (x,z) / (x,y))."""
    af = M3_TRAP_AF if af is None else af
    a, b = c
    if axis == "x":
        return _hexw("YZ", (t0, a, b), af, t1 - t0, rot)
    if axis == "y":
        return _hexw("XZ", (a, t1, b), af, t1 - t0, rot)
    return _hexw("XY", (a, b, t0), af, t1 - t0, rot)


def nut_slot(axis, centre, open_dir, reach, af=None, t=None):
    """Rectangular M3 nut slot: nut axis along 'axis' (x/y/z) at centre (x, y, z), slot thickness t along the nut
    axis, width af, running from the nut centre (plus half a hex) out along open_dir (e.g. '+z', '-x') to the
    coordinate 'reach' on that axis, so the nut slides in from that face."""
    af = M3_TRAP_AF if af is None else af
    t = M3_TRAP_T if t is None else t
    idx = {"x": 0, "y": 1, "z": 2}
    lo = [centre[i] - af / 2 for i in range(3)]
    hi = [centre[i] + af / 2 for i in range(3)]
    ia = idx[axis]
    lo[ia], hi[ia] = centre[ia] - t / 2, centre[ia] + t / 2
    io, sg = idx[open_dir[1]], open_dir[0]
    rc = af / 2 / math.cos(math.radians(30))          # closed end clears the hex corner
    if sg == "+":
        lo[io], hi[io] = centre[io] - rc, reach
    else:
        lo[io], hi[io] = reach, centre[io] + rc
    return box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])


# ----------------------------------------------------------------- stage 8: split parts, joined with M3 screws + nuts
# Rule (asked): no printed part longer than 3 h on the printer (Anycubic Kobra 3 Max, PLA, README settings; the time
# of every part is estimated with PrusaSlicer by print_times.py + slicer/kobra3max_pla.ini). Large parts are cut into
# pieces that join with M3 socket screws + nuts.
CB_D = M3_HEAD_D + 0.7                        # 6.2: counterbore for an M3 socket head
_AX = {"x": 0, "y": 1, "z": 2}


def _cyl_ax(axis, d, p, a0, a1):
    """Cylinder along axis from coordinate a0 to a1 through point p (the other two coordinates of p are used)."""
    lo, hi = min(a0, a1), max(a0, a1)
    o = list(p)
    o[_AX[axis]] = lo
    v = [0.0, 0.0, 0.0]
    v[_AX[axis]] = 1.0
    return cq.Solid.makeCylinder(d / 2, hi - lo, cq.Vector(*o), cq.Vector(*v))


def m3_joint(axis, sgn, seat, length, nut_at, open_dir, reach, cb_out=3.0):
    """One M3 socket screw + nut across a split. axis 'x'/'y'/'z'; the screw points sgn (+1/-1) from its head seat
    'seat' (x, y, z); 'length' = screw length; the nut is centred 'nut_at' mm from the seat along the screw and slides
    in through a slot open towards open_dir ('+z', '-y', ...) up to the coordinate 'reach'. The counterbore runs
    cb_out mm back from the seat (to the outer face). Returns (cut tools, hardware solid)."""
    i = _AX[axis]
    a = seat[i]
    tools = [_cyl_ax(axis, M3_CLR, seat, a, a + sgn * (length + 1.0)),
             _cyl_ax(axis, CB_D, seat, a - sgn * cb_out, a)]
    c = list(seat)
    c[i] = a + sgn * nut_at
    slot = nut_slot(axis, tuple(c), open_dir, reach).val()
    tools.append(slot)
    head = _cyl_ax(axis, M3_HEAD_D, seat, a - sgn * M3_HEAD_H, a)
    shank = _cyl_ax(axis, 3.0, seat, a, a + sgn * length)
    other = [k for k in "xyz" if k != axis]
    nuts = [hex_pocket(axis, (c[_AX[other[0]]], c[_AX[other[1]]]), c[i] - M3_NUT_H / 2, c[i] + M3_NUT_H / 2,
                       af=M3_NUT_AF, rot=r).val() for r in (0.0, 30.0)]
    nut = min(nuts, key=lambda n_: n_.cut(slot).Volume())     # flats on the slot walls (as it slides in)
    nut = nut.cut(_cyl_ax(axis, 3.0, c, c[i] - 2, c[i] + 2))
    return tools, head.fuse(shank).fuse(nut)


def split_box(solid, x0=-1e3, x1=1e3, y0=-1e3, y1=1e3, z0=-1e3, z1=1e3):
    """The part of solid inside the box (one piece of a split part)."""
    s = solid.val() if isinstance(solid, cq.Workplane) else solid
    return s.intersect(box(x0, x1, y0, y1, z0, z1).val()).clean()


# ----------------------------------------------------------------- reference (non-printed) models
def rod_path(pts, d):
    """Stage 7: a lead / bundle as a chain of cylinders (diameter d) with spheres at the corners (body or leg frame)."""
    sol = []
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = cq.Vector(*a), cq.Vector(*b)
        v = b - a
        if v.Length > 1e-6:
            sol.append(cq.Solid.makeCylinder(d / 2, v.Length, a, v.normalized()))
    for p_ in pts:
        sol.append(cq.Solid.makeSphere(d / 2, cq.Vector(*p_), angleDegrees1=-90, angleDegrees2=90))
    return cq.Compound.makeCompound(sol)


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))


def mg_boot(p_axis, p0, p_sign, h_axis, h0, w_axis, w0, clr=None):
    """Stage 7: MG996R lead boot (owner's photos): on the spline end face, low on the case. p = protrusion axis (face at
    p0, outward sign p_sign), h = axis from the case bottom (h0 = boot centre), w = across the case (w0 = centre).
    clr=None: the boot itself (flange 1.5 + tapered nozzle); clr=c: its clearance envelope grown by c."""
    def bx(pa, pb, hh, ww):
        lo, hi = [0.0] * 3, [0.0] * 3
        idx = {"x": 0, "y": 1, "z": 2}
        for ax, a, b in ((p_axis, min(pa, pb), max(pa, pb)), (h_axis, h0 - hh / 2, h0 + hh / 2),
                         (w_axis, w0 - ww / 2, w0 + ww / 2)):
            lo[idx[ax]], hi[idx[ax]] = a, b
        return box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if clr is not None:
        return bx(p0 - p_sign * 0.5, p0 + p_sign * (MG_BOOT_P + clr), MG_BOOT_H + 2 * clr, MG_BOOT_W + 2 * clr)
    fl = bx(p0 - p_sign * 0.3, p0 + p_sign * 1.5, MG_BOOT_H, MG_BOOT_W)
    nz = bx(p0 + p_sign * 1.49, p0 + p_sign * MG_BOOT_P, MG_BOOT_H - 1.2, MG_BOOT_W - 1.6)
    return fl.union(nz)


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
    xc = (xs[0] + xs[1]) / 2
    for dx in (-SV_HOLE_L / 2, SV_HOLE_L / 2):                 # stage 6: the 4 ear holes (user drawings)
        for dz in (-SV_HOLE_W / 2, SV_HOLE_W / 2):
            ears = ears.cut(ycyl(SV_HOLE_D, Y_SV_BOTTOM + SV_EAR_Z - 0.1, Y_SV_BOTTOM + SV_EAR_Z + SV_EAR_T + 0.1,
                                 x=xc + dx, z=HIP_Z + dz))
    del x0
    boot = mg_boot("x", xs[1], 1, "y", Y_SV_BOTTOM + MG_BOOT_ZC, "z", HIP_Z)          # stage 7: lead boot
    return case.union(ears).union(spline).union(horn).union(screw).union(boot)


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
    # stage 8.1 fix: the nut pocket was closed behind the 7 mm horn-screw recess (the nut could not get in). The hex
    # now runs out to the horn face: the nut drops in from the horn side before the coupler goes on the horn; bolt
    # tension pulls it onto the pocket floor (bearing side), the horn closes the opening. Also clears the horn screw.
    c = c.cut(yhex(M6_NUT_AF + FIT_HEX, Y_HORN - 0.01, Y_NUT0 + M6_NUT_H, z=HIP_Z, rot=30))  # nut, open to horn face
    c = c.cut(ycyl(6.4, Y_HORN, Y_B1, z=HIP_Z))                          # bolt
    c = c.cut(ycyl(FIT_SLEEVE, Y_B1 - SLEEVE_SOCKET, Y_B1, z=HIP_Z))      # sleeve socket
    for a in (45, 135, 225, 315):                                        # 4 x M2 into horn
        x = HORN_HOLE_R * math.cos(math.radians(a))
        z = HIP_Z + HORN_HOLE_R * math.sin(math.radians(a))
        c = c.cut(ycyl(M2_CLR, Y_HORN, Y_CPL_END, x=x, z=z))
        c = c.cut(ycyl(4.0, Y_CPL_END - 1.6, Y_CPL_END, x=x, z=z))       # head counterbore
    return c


def spacer():
    L = SHOULDER - PRELOAD
    y0 = Y_B1 + BRG_B + PRELOAD / 2
    return ycyl(BRG_INNER_LAND, y0, y0 + L, z=HIP_Z).cut(ycyl(SLEEVE_OD + 0.3, y0, y0 + L, z=HIP_Z))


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


# ----------------------------------------------------------------- stage 5: rounded (barrel) body envelope
X_ST = BODY_LEN / 2 - STN_LEN              # station inner end |x| (tray end)
ZC_ST = 32.0                               # section centre height in the stations
# stage 6 (M3 nuts instead of inserts): end-wall cap screws moved beside the central recess so their nut slots open
# into it; tray screws moved to y = +/-30 so their hex pockets sit on the servo-side face of the station rear wall
CAP_SCREWS = ((X_ST + 3.0, 38.0), (X_ST + 3.0, -38.0),
              (132.2, 16.5), (132.2, -16.5))                           # station cap screws, FL orientation (x > 0)
TRAY_SCREWS = ((30.0, 14.0), (-30.0, 14.0), (30.0, 52.0), (-30.0, 52.0))  # tray end wall -> station rear face (y, z)
# dorsal line: outer top of the back = STN_H + dome_h(x) over the tray (withers highest)
DOME = ((-TRAY_LEN2 / 2, 6.0), (-40.0, 10.0), (0.0, 11.5), (40.0, 13.0), (TRAY_LEN2 / 2, 6.0))
DOME_T = 3.0
RUMP = ((-BODY_LEN / 2, 2.0), (-132.0, 4.0), (-115.0, 6.5), (-93.0, 5.0), (-X_ST, 3.0))   # rump above the rear cap


def _pw(tab, x):
    for (x0, h0), (x1, h1) in zip(tab, tab[1:]):
        if x0 <= x <= x1:
            return h0 + (h1 - h0) * (x - x0) / (x1 - x0)
    return tab[0][1] if x < tab[0][0] else tab[-1][1]


def dome_h(x):
    return _pw(DOME, x)


def _sm(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def narrow_x(rear):
    """|x| range over which the station narrows from 52.5 to W_STN (room for the leg pods)."""
    return (80.0, 88.0) if rear else (100.0, 108.0)


def env_sec(x):
    """Body section at world x: (half-width, centre z, lower half-height, upper half-height, n_lower, n_upper).
    Each half is a superellipse |y/w|^n + |dz/h|^n = 1: n = 2 ellipse (round), large n = box with rounded corners.
    Tray: round barrel (n ~3) in the middle, blending to the stations' n = 8 / 6 at its ends. Stations: corners
    rounded as far as the standing abduction servos allow (n 8-10 low, 5-6 high)."""
    ax = abs(x)
    rear = x < 0
    if ax >= X_ST - 1e-9:
        xn0, xn1 = narrow_x(rear)
        f = _sm((ax - xn0) / (xn1 - xn0))
        w = Y_WALL_OUT - (Y_WALL_OUT - W_STN) * f
        ztop = STN_H + CAP_T + (_pw(RUMP, x) if rear else 3.0)
        n_lo = 8.0 + 2.0 * f
        n_up = 6.0 - (1.0 * _sm((ax - X_ST) / 15.0) if rear else 0.0)
        zc = ZC_ST
    else:
        t = _sm((X_ST - ax) / 35.0)
        w = Y_WALL_OUT
        ztop = STN_H + dome_h(x)
        zc = ZC_ST + 2.0 * t
        n_lo = 8.0 - 5.0 * t
        n_up = 6.0 - 3.4 * t
    return w, zc, zc, ztop - zc, n_lo, n_up


def _sec_wire(x, dw=0.0, dh=0.0, dt=None, xe=None, npts=56):
    """Closed spline of the body section evaluated at xe (default x), placed at x."""
    w, zc, hl, hu, nl, nu = env_sec(x if xe is None else xe)
    w, hl, hu = w - dw, hl - dh, hu - (dh if dt is None else dt)
    pts = []
    for i in range(npts):                       # polar parametrisation: even spacing round the corners
        t = 2 * math.pi * (i + 0.5) / npts
        c, s_ = math.cos(t), math.sin(t)
        n = nu if s_ >= 0 else nl
        h = hu if s_ >= 0 else hl
        r = (abs(c / w) ** n + abs(s_ / h) ** n) ** (-1.0 / n)
        pts.append(cq.Vector(x, r * c, zc + r * s_))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])


_ENV = {}
_BRK = (80.0, 84.0, 88.0, 100.0, 104.0, 108.0, 115.0, 132.0)


def envelope(x0, x1, dw=0.0, dh=0.0, dt=None, mirror=False):
    """Loft of body sections between x0 < x1, shrunk by dw (sides) / dh (bottom) / dt (top; = dh if None).
    mirror=True: sections of the rear body (evaluated at -x) placed at +x (rear station modelled FL-oriented)."""
    key = (round(x0, 3), round(x1, 3), dw, dh, dt, mirror)
    if key not in _ENV:
        cand = set(_BRK) | {X_ST + 10, X_ST + 20, X_ST - 10, X_ST - 20, X_ST - 35}
        cand |= {-v for v in cand}
        brk = sorted({x0, x1} | {v for v in cand if x0 < v < x1})
        station = min(abs(x0), abs(x1)) >= X_ST - 1e-6
        xs = []
        for a, b in zip(brk, brk[1:]):
            step = 14.0
            if station:                         # ruled loft: dense where the plan narrows, no overshoot
                mid = (a + b) / 2
                step = 2.0 if any(lo - 1 <= abs(mid) <= hi + 1 for lo, hi in (narrow_x(True), narrow_x(False))) \
                    else 6.0
            n = max(1, int(math.ceil((b - a) / step)))
            xs += [a + (b - a) * i / n for i in range(n)]
        xs.append(brk[-1])
        wires = [_sec_wire(x, dw, dh, dt, xe=(-x if mirror else x)) for x in xs]
        _ENV[key] = cq.Solid.makeLoft(wires, station)
    return _ENV[key]


def station_solid(x0, x1, z0, z1, rear=False):
    """Station-zone body piece (FL orientation, x > 0): plan (narrowing, rounded nose) cut by the rounded section."""
    lo = z0 - 1.0 if z0 <= 0.01 else z0                    # never coincide with the tangent bottom / top
    hi = z1 + 1.0 if z1 >= STN_H + CAP_T + 2.9 else z1
    pl = plan_solid(x0, x1, lo, hi, rear, grow=0.6).val()    # sides come from the envelope (no tangency)
    E = envelope(-x1, -x0).mirror("YZ") if rear else envelope(x0, x1)
    return cq.Workplane().add(pl.intersect(E))


# ----------------------------------------------------------------- printed: body
def tray():
    """Electronics spine between the two stations (body X). Stage 5: round barrel section (dog chest / belly),
    3 mm wall, PCB centred on raised ledges, shelf rails for the buck converters + HC-05 shelf."""
    L2 = TRAY_LEN2 / 2
    H = STN_H
    E0 = envelope(-L2, L2)
    t = E0.intersect(box(-L2, L2, -60, 60, -1, H).val())
    t = t.cut(envelope(-L2 + WALL, L2 - WALL, WALL, WALL).intersect(box(-L2, L2, -60, 60, -1, H + 1).val()))
    t = cq.Workplane().add(t)
    zg = WALL + PCB_UNDER + PCB_LIFT
    adds = []
    x_p0, y_p0 = PCB_X0, PCB_Y0
    for ye in (y_p0, y_p0 + PCB_W - 3):                                  # PCB edge ledges
        adds.append(box(x_p0, x_p0 + PCB_L, ye, ye + 3, 0.5, zg))
    for xc in PCB_PILLAR_X:
        for yc in PCB_PILLAR_Y:                                          # stage 6: longer inboard for the nut slot
            sy = 1 if yc > 0 else -1
            adds.append(box(xc - 3.5, xc + 3.5, min(yc - sy * 4.5, yc + sy * 3.5), max(yc - sy * 4.5, yc + sy * 3.5),
                            0.5, zg + PCB_T))
    zr = SHELF_Z - SHELF_T
    for sy in (-1, 1):                                                   # shelf rails along both walls
        adds.append(box(-L2 + 2, L2 - 2, sy * 44.0 if sy > 0 else -60.0, 60.0 if sy > 0 else -44.0, zr - 6.0, zr))
    add = cq.Compound.makeCompound([a_.val() for a_ in adds]).fuse().intersect(E0)
    t = t.val().fuse(add)
    tools = []
    for xc in PCB_PILLAR_X:                                  # stage 6: M3 x 10 + nut in a side slot (no inserts)
        for yc in PCB_PILLAR_Y:
            sy = 1 if yc > 0 else -1
            tools.append(zcyl(M3_CLR, PCB_NUT_Z - 3.0, zg + PCB_T + 1, x=xc, y=yc))
            tools.append(nut_slot("z", (xc, yc, PCB_NUT_Z), "+y" if sy > 0 else "-y", yc + sy * 5.0))
    for xs_, ys_ in SHELF_SCREWS:                           # shelf: M3 x 10 + nut slid in from the rail inner face
        sy = 1 if ys_ > 0 else -1
        tools.append(zcyl(M3_CLR, zr - 6.0 - 0.01, zr + 0.01, x=xs_, y=ys_))
        tools.append(nut_slot("z", (xs_, ys_, zr - 3.0), "-y" if sy > 0 else "+y", sy * (44.0 - 0.5)))
    for sx in (-1, 1):                                       # end-wall screw holes + cable openings
        xw = sx * (L2 - WALL / 2)
        for y, z in TRAY_SCREWS:
            tools.append(cq.Workplane("YZ", origin=(xw - WALL, y, z)).circle(M3_CLR / 2).extrude(2 * WALL))
        tools.append(box(xw - WALL, xw + WALL, -15, 15, WALL + 1, 22))
    # stage 7: charging port, LEFT flank: 8 mm hole for a DC-022B 5.5 x 2.1 panel jack (M8 x 0.75 nut inside), flat
    # spot faces both sides (2.4 mm panel), between the battery bay and the front leg, above the shelf
    tools.append(charge_port_tool())
    tools.append(rear_harness_ports())
    for i in range(7):                                       # floor vents
        x = -L2 + 18 + i * (TRAY_LEN2 - 36) / 6
        tools.append(box(x - 2, x + 2, -22, 22, -1, WALL + 3))
    t = t.cut(cq.Compound.makeCompound([x_.val() for x_ in tools])).fix()
    # stage 8: the tray prints as 3 pieces (cut at x = +-TRAY_SEAM, each < 3 h on the 0.2 mm PLA profile); 4 M3 boss
    # joints per seam (2 low beside the PCB, 2 in the flanks under the shelf rails)
    bos = [box(*b).val() for b in tray_bosses()]
    t = t.fuse(cq.Compound.makeCompound(bos).fuse().intersect(E0)).clean()
    t = t.cut(cq.Compound.makeCompound(tray_joints()[0]).fuse()).clean()
    return cq.Workplane().add(t)


TRAY_SEAM = 30.0                 # stage 8: tray split planes x = +-30 (rear | middle | front piece)
TRAY_JOINT_YZ = ((39.5, 12.5, (36.0, 43.0, 0.0, 16.0)), (46.5, 20.0, (42.5, 52.0, 15.0, 24.5)))   # (|y|, z, boss y/z)


def tray_bosses():
    """Boss blocks (x0, x1, y0, y1, z0, z1) of the tray joints: 8 mm each side of the seam."""
    out = []
    for xs in (-TRAY_SEAM, TRAY_SEAM):
        for sy in (1, -1):
            for _, _, (y0, y1, z0, z1) in TRAY_JOINT_YZ:
                ya, yb = sorted((sy * y0, sy * y1))
                out.append((xs - 12.0, xs + 12.0, ya, yb, z0, z1))     # head in a 4 mm counterbore
    return out


def tray_joints():
    """(cut tools, hardware) of the tray seams: M3 x 12 along x, head on the middle piece's boss face, nut in the end
    piece (low joints: slot open upward, beside the PCB; flank joints: slot open inward, under the shelf rail)."""
    tools, hw = [], []
    for xs in (-TRAY_SEAM, TRAY_SEAM):
        sg = 1 if xs > 0 else -1
        for sy in (1, -1):
            for yy, zz, (y0, y1, z0, z1) in TRAY_JOINT_YZ:
                if zz < 15:
                    od, reach = "+z", z1 + 0.01
                else:
                    od, reach = ("-y", y0 - 0.01) if sy > 0 else ("+y", -y0 + 0.01)
                t, h = m3_joint("x", sg, (xs - sg * 8.0, sy * yy, zz), 12.0, 10.25, od, reach, cb_out=4.01)
                tools += t
                hw.append(h)
    return tools, cq.Compound.makeCompound(hw)


def tray_pieces():
    t = tray()
    return {"rear": split_box(t, x1=-TRAY_SEAM), "mid": split_box(t, x0=-TRAY_SEAM, x1=TRAY_SEAM),
            "front": split_box(t, x0=TRAY_SEAM)}


def charge_port_tool():
    """Stage 7: 8 mm through hole + outer and inner flat spot faces (one fused tool; y-axis, left flank)."""
    v = cq.Vector(0, -1, 0)
    hole = cq.Solid.makeCylinder(CHG_HOLE_D / 2, 15.0, cq.Vector(CHG_X, 60.0, CHG_Z), v)
    so = cq.Solid.makeCylinder(CHG_SPOT_D / 2, 60.0 - CHG_Y_OUT, cq.Vector(CHG_X, 60.0, CHG_Z), v)
    si = cq.Solid.makeCylinder(CHG_SPOT_D / 2, 6.0, cq.Vector(CHG_X, CHG_Y_IN, CHG_Z), v)
    return cq.Workplane().add(hole.fuse(so).fuse(si).clean())


HARN_PORT = (-60.0, 10.0, 10.0, 6.0)     # stage 7: rear-leg harness side ports of the tray: x, z, length (x), height


def rear_harness_ports():
    """Stage 7: one 10 x 6 slot in each tray flank near the rear end, low (belly curve): the rear legs' leads come in
    here from under the rear pods (the rear well is full with the tail drive cassette)."""
    x, z, L, h = HARN_PORT
    out = None
    for sy in (-1, 1):
        v = cq.Vector(0, sy, 0)
        t = cq.Solid.makeCylinder(h / 2, 22.0, cq.Vector(x - L / 2 + h / 2, sy * 36.0, z), v).fuse(
            cq.Solid.makeCylinder(h / 2, 22.0, cq.Vector(x + L / 2 - h / 2, sy * 36.0, z), v)).fuse(
            box(x - L / 2 + h / 2, x + L / 2 - h / 2, *sorted((sy * 36.0, sy * 58.0)), z - h / 2, z + h / 2).val())
        out = t if out is None else out.fuse(t)
    return cq.Workplane().add(out.clean())


PCB_NUT_Z = 8.0                    # PCB pillar nut-slot height

SHELF_X = (-62.0, 62.0)
SHELF_SCREWS = ((-56.0, 46.5), (-56.0, -46.5), (56.0, 46.5), (56.0, -46.5))


def elec_shelf():
    """Drop-in shelf above the PCB: both XL4015 bucks lying side by side (vents in the cover above them) and the HC-05
    cradle; 4 x M3 into the tray rails. Print flat."""
    z0 = SHELF_Z - SHELF_T
    sh = envelope(SHELF_X[0], SHELF_X[1], WALL + 0.4, WALL + 0.4).intersect(
        box(SHELF_X[0], SHELF_X[1], -60, 60, z0, SHELF_Z).val())
    sh = cq.Workplane().add(sh)
    for xs_, ys_ in SHELF_SCREWS:
        sh = sh.cut(zcyl(M3_CLR, z0 - 1, SHELF_Z + 1, x=xs_, y=ys_))
    for x0, y0 in BUCK_XY:                                    # 4 standoffs per buck (PROV hole pattern); stage 6:
        for px in (x0 + 3.0, x0 + BUCK_L - 3.0):              # M3 x 10 from the board into a nut pocket under the
            for py in (y0 + 3.0, y0 + BUCK_W - 3.0):          # shelf (no self-tapping)
                sh = sh.union(zcyl(7.5, SHELF_Z - 0.01, SHELF_Z + 5.0, x=px, y=py))
                sh = sh.cut(zcyl(M3_CLR, z0 - 1.0, SHELF_Z + 5.01, x=px, y=py))
                sh = sh.cut(hex_pocket("z", (px, py), z0 - 0.01, z0 + M3_TRAP_T))
        for i in range(4):                                    # cooling slots under the buck
            xx = x0 + 10 + i * 10
            sh = sh.cut(box(xx, xx + 4, y0 + 7, y0 + BUCK_W - 7, z0 - 1, SHELF_Z + 1))
    xh, yh = HC05_X0, HC05_Y0                                 # HC-05 clip cradle; stage 7: turned across the body
    cr = box(xh - 2, xh + HC05_W + 2, yh - 2, yh + HC05_L + 2, SHELF_Z - 0.01, SHELF_Z + 6)
    cr = cr.cut(box(xh, xh + HC05_W, yh, yh + HC05_L, SHELF_Z + 1.5, SHELF_Z + 7))
    cr = cr.cut(box(xh + 3, xh + HC05_W - 3, yh + HC05_L - 1, yh + HC05_L + 3, SHELF_Z + 1.5, SHELF_Z + 7))  # pin end
    sh = sh.union(cr)
    # stage 7: battery bay (2S Li-ion pack + BMS, PROV size): 2 end stops + 2 strap slots (20 mm hook-and-loop strap
    # around the pack, under the shelf); the cradle wall of the HC-05 is the front stop, the strap holds it at the rear
    # (open rear edge = battery / BMS leads drop straight into the cable pass to the PCB)
    xb0, xb1 = BATT_X0, BATT_X0 + BATT_W
    for sy in (-1, 1):
        y0 = sy * (BATT_L / 2 + 0.6)
        sh = sh.union(box(xb0 + 4, xb1 - 4, min(y0, y0 + sy * 2.4), max(y0, y0 + sy * 2.4), SHELF_Z - 0.01, SHELF_Z + 8))
        ys = sy * (BATT_L / 2 + 4.6)
        sh = sh.cut(box(xb0 + 8, xb1 - 8, min(ys, ys + sy * 3.0), max(ys, ys + sy * 3.0), z0 - 1, SHELF_Z + 1))
    for xx, y0, y1 in ((-4.0, -18, 18), (xh + 2, HC05_Y0 + HC05_L + 3, HC05_Y0 + HC05_L + 11)):   # cable passes to the PCB
        sh = sh.cut(box(xx, xx + 8 if xx < 0 else xx + HC05_W - 4, y0, y1, z0 - 1, SHELF_Z + 1))
    return sh


def top_cover():
    """Rounded back cover: the upper part of the barrel section over the tray (3 mm), with a lip that drops
    into the tray walls, vents over the bucks and slots for the dorsal ridge."""
    L2 = TRAY_LEN2 / 2
    keep = box(-L2, L2, -60, 60, STN_H, STN_H + 40).val()
    c = envelope(-L2, L2).intersect(keep).cut(envelope(-L2, L2, DOME_T, DOME_T))
    inner = envelope(-L2 + WALL + 0.3, L2 - WALL - 0.3, WALL + 2.8, WALL + 2.8)
    lip = (envelope(-L2 + WALL + 0.3, L2 - WALL - 0.3, WALL + 0.3, WALL + 0.3).cut(inner)
           .intersect(box(-L2, L2, -60, 60, STN_H - 3, STN_H + 0.01).val()))
    # stage 8 fix: the lip ring sat 0.3 mm inside the dome shell and did not touch it (it was a loose ring in the
    # print file); a 2 mm band from inside the shell to the lip's inner face now joins them
    band = (envelope(-L2 + WALL + 0.3, L2 - WALL - 0.3, DOME_T - 0.5, DOME_T - 0.5).cut(inner)
            .intersect(box(-L2, L2, -60, 60, STN_H, STN_H + 2.0).val()))
    lip = lip.fuse(band)
    c = cq.Workplane().add(c.fuse(lip).clean())
    for i in range(8):                                        # vents over the bucks
        x = BUCK_XY[0][0] + 3 + i * 6
        for y0, y1 in ((6.0, 27.0), (-27.0, -6.0)):
            c = c.cut(box(x, x + 3.5, y0, y1, STN_H - 1, STN_H + 30))
    for x in RIDGE_TAB_X:                                     # slots for the separate dorsal ridge
        c = c.cut(box(x - 6, x + 6, -2.1, 2.1, STN_H - 1, STN_H + 30))
    # stage 8: 2 halves (cut at x = 0, each printed standing on the seam face: no dome support); 2 M3 boss joints
    bos = [box(*b).val().intersect(envelope(-L2, L2)) for b in cover_bosses()]
    c = c.val().fuse(cq.Compound.makeCompound(bos).fuse()).clean()
    c = cq.Workplane().add(c.cut(cq.Compound.makeCompound(cover_joints()[0]).fuse()).clean())
    return c


COVER_JOINT = (22.0, STN_H + 1.5, (17.0, 27.0, STN_H - 4.0, STN_H + 9.0))   # |y|, screw z, boss y0/y1/z0/z1


def cover_bosses():
    yy, zz, (y0, y1, z0, z1) = COVER_JOINT
    return [(-8.0, 8.0, *sorted((sy * y0, sy * y1)), z0, z1) for sy in (1, -1)]


def cover_joints():
    """M3 x 12 along +x across the cover seam (head in the rear half's boss face, nut slot open downward)."""
    yy, zz, (y0, y1, z0, z1) = COVER_JOINT
    tools, hw = [], []
    for sy in (1, -1):
        t, h = m3_joint("x", 1, (-8.0, sy * yy, zz), 12.0, 10.25, "-z", z0 - 0.01, cb_out=0.5)
        tools += t
        hw.append(h)
    return tools, cq.Compound.makeCompound(hw)


def cover_halves():
    c = top_cover()
    return {"rear": split_box(c, x1=0.0), "front": split_box(c, x0=0.0)}


def dorsal_ridge():
    """Dragon dorsal spikes riding on the cover crest (separate part, keeps the cover support-free).
    Tabs push into the cover slots; print lying on its side."""
    L2 = TRAY_LEN2 / 2
    xs = [-L2 + 8 + i * (TRAY_LEN2 - 16) / 24 for i in range(25)]
    top = [(x, STN_H + dome_h(x) + 0.8) for x in xs]
    spine = [(x, z + 3.0) for x, z in top] + [(x, z) for x, z in reversed(top)]
    r = cq.Workplane("XZ", origin=(0, 2, 0)).polyline(spine).close().extrude(4)
    for x in RIDGE_TAB_X:
        zt = STN_H + dome_h(x)
        r = r.union(box(x - 5.9, x + 5.9, -2, 2, zt - DOME_T, zt + 0.5))
        h = 14.0 + 3.0 * (x + 50) / 100
        spike = (cq.Workplane("XZ", origin=(0, 2, 0))
                 .polyline([(x - 10, zt + 2.5), (x + 8, zt + 2.5), (x - 6, zt + 2.5 + h)])
                 .close().extrude(4))
        r = r.union(spike)
    return r


def rump_fairing():
    """Rump over the rear station cap (world frame, x < 0): the top of the barrel section above the cap, 2.5 mm
    shell, closed at the tail end; clamped by the 4 rear cap screws."""
    x0, x1 = -(BODY_LEN / 2), -X_ST
    z0 = STN_H + CAP_T
    keep = box(x0, x1, -60, 60, z0, z0 + 30).val()
    E = envelope(x0, x1)
    solid = E.intersect(keep)
    sh = solid.cut(envelope(x0 + 2.5, x1 + 0.01, 2.5, 2.5))
    foot = plan_solid(-x1, -x0, z0 - 1, z0 + 30, rear=True).val().mirror("YZ")
    sh = sh.intersect(foot)
    solid = solid.intersect(foot)
    for xs, ys in CAP_SCREWS:
        boss = zcyl(8.0, z0, z0 + 20, x=-xs, y=ys).val().intersect(solid)
        sh = sh.fuse(boss).cut(zcyl(M3_CLR, z0 - 1, z0 + 21, x=-xs, y=ys).val())
    return sh.clean()


def plan_solid(x0, x1, z0, z1, rear=False, grow=0.0):
    """Station plan (FL orientation, x > 0): full width 52.5 at the tray, narrowing to W_STN beside the leg pods,
    rounded nose. rear=True narrows earlier (the rear pods reach further inboard)."""
    xn0, xn1 = narrow_x(rear)
    W, Wf = W_STN + grow, Y_WALL_OUT + grow
    pts = [(x0, -Wf), (xn0, -Wf), (xn1, -W), (x1, -W), (x1, W), (xn1, W), (xn0, Wf), (x0, Wf)]
    s = cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts).close().extrude(z1 - z0)
    return s.edges("|Z").edges(">X").fillet(12.0)


def pcb_clamp():
    """Clamp bar pressing one short edge of the PCB (print 2)."""
    xc = PCB_PILLAR_X[0]
    zg = WALL + PCB_UNDER + PCB_LIFT + PCB_T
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
    for i, af in enumerate((5.6, 5.8, 6.0)):                              # stage 6: M3 nut traps (pocket + slot)
        x = 110 + i * 13
        c = c.cut(zcyl(M3_CLR, -1, T + 1, x=x, y=40))
        c = c.cut(hex_pocket("z", (x, 40), T - M3_TRAP_T, T + 1, af=af))
        c = c.cut(nut_slot("z", (x, 54, 4.5), "+y", 70.1, af=af))
        c = c.cut(zcyl(M3_CLR, -1, T + 1, x=x, y=54))
        feats.append(f"M3 nut trap AF {af:.1f} (pocket y=40, side slot y=54) @ x={x}")
    # nut-slot thickness gauge (M3_TRAP_T: the slot must take an M3 nut, 2.4 mm, without play)
    for i, w in enumerate((2.6, 2.7, 2.8, 2.9)):
        x = 12 + i * 12
        c = c.cut(box(x, x + w, 56, 70.1, 2, T + 1))
        feats.append(f"nut-slot gauge {w:.1f} @ x={x}")
    # spigot/counterbore pair is checked with the cartridge itself
    # index notches along the front edge: count = feature index
    return c, feats
