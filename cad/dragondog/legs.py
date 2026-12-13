"""DragonDog 3-DOF leg + abduction body station (stage 2).

All parts are modelled for the FRONT-LEFT (FL) corner in body coordinates at the
kinematic zero pose (theta1 = theta2 = theta3 = 0: thigh and shank straight down).
Other corners are mirror images (build.py). Joint groups:

  BODY    station, cap, 608 pair (static; housed in the station end wall)
  BRACKET shoulder bracket, hip cheek, hip-pitch servo, abduction hub hardware   (rotates theta1 about X)
  THIGH   thigh, knee servo, hip/knee bolts, sleeves                              (rotates theta2 about Y)
  SHANK   shank, foot, shank pin                                                 (rotates theta3 about knee)
  CRANK   knee horn + servo crank + pin                                          (rotates theta3 about knee servo)
  LINK    parallelogram coupler                                                  (translates)
"""
import math
import cadquery as cq
from params import *  # noqa: F401,F403
from parts import m3_joint, split_box, ycyl, box, yhex, zcyl, mg996r_dummy, bearing_608, hip_bolt, hip_nut, sleeve, coupler, \
    spacer, bracket_hub_J, plan_solid, CAP_SCREWS, TRAY_SCREWS, station_solid, hex_pocket, nut_slot, mg_boot, rod_path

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
def abd_station(rear=False):
    """Station (FL orientation, x > 0): holds the two abduction servos standing, output +X. Stage 5: rounded body
    section (plan narrows to W_STN beside the pods, rounded nose) and the 608 pair of each abduction joint housed in
    the thick end wall + a short external boss (no separate cartridge). rear=True: earlier narrowing, tail-mount
    holes and the four Bowden-sheath holes in the end wall; the tail drive cassette sits in the central well."""
    x0, x1 = X_SV_BOT - STN_END_WALL, BODY_LEN / 2
    s = station_solid(x0, x1, 0, STN_H, rear)
    c = POCKET_CLR
    ear_x0 = X_SV_BOT + SV_EAR_Z
    xb0, xb1 = X_J0 + Y_B1, X_J0 + Y_CART_END
    for sy in (1, -1):
        y = sy * Y_A
        flare = cq.Workplane("YZ", origin=(x1 - 0.5, y, Z_A)).circle(BOSS_R0).workplane(offset=3.5).circle(BOSS_R) \
            .loft()
        boss = xcyl(2 * BOSS_R, x1 + 2.9, xb1, y=y, z=Z_A).faces(">X").edges().chamfer(1.0)
        s = s.union(flare).union(boss)
    s = s.union(station_text(rear))           # stage 9: raised MAS / MAX lettering (before the cuts: no hole is filled)
    for sy in (1, -1):
        y = sy * Y_A
        cuts = [
            box(X_SV_BOT - c, X_SV_BOT + SV_H_CASE + 0.5, y - SV_W / 2 - c, y + SV_W / 2 + c,
                Z_A - SV_SPLINE_OFF - c, STN_H + 1),                                       # case
            abd_slot(y),                                                                    # ear + ear-bar slot
            xcyl(HORN_D + 1.6, X_SV_BOT + SV_H_CASE, X_J0 + Y_HORN + 0.5, y=y, z=Z_A),     # horn cavity
            box(X_SV_BOT + SV_H_CASE, xb0, y - HORN_D / 2 - 0.3, y + HORN_D / 2 + 0.3, Z_A, STN_H + 1),  # drop-in slot
            xcyl(CPL_D + 3.0, X_J0 + Y_HORN, xb0 + 0.01, y=y, z=Z_A),                     # coupler bore (608 passes)
            xcyl(FIT_BRG_BORE, xb0, xb0 + BRG_B, y=y, z=Z_A),                               # inner 608 seat
            xcyl(BRG_OUTER_LAND, xb0 + BRG_B - 0.01, X_J0 + Y_B2 + 0.01, y=y, z=Z_A),     # shoulder
            xcyl(FIT_BRG_BORE, X_J0 + Y_B2, xb1 + 0.01, y=y, z=Z_A),                       # outer 608 seat
        ]
        for cu in cuts:
            s = s.cut(cu)
    # central cable well (also lightening; tail drive cassette in the rear one) up to the housing wall, a narrower
    # recess to the thin centre of the end wall, leg-lead port low in the end wall (under the tail), port to tray
    s = s.cut(box(X_SV_BOT, X_HSG0, -Y_A + SV_W / 2 + 3, Y_A - SV_W / 2 - 3, 3, STN_H + 1))
    s = s.cut(box(X_HSG0 - 0.01, X_EW_IN, -14.0, 14.0, 3, STN_H + 1))
    s = s.cut(box(X_EW_IN - 1, x1 + 1, -9, 9, 4, 18))
    s = s.cut(box(x0 - 1, X_SV_BOT + 0.01, -9, 9, 3, 30))
    # stage 7 wiring: abduction-servo lead boot (points DOWN, leads the drop-in insertion) sits in a floor recess; the
    # ribbon bends inboard in a 5 x 3 floor groove under the 3 mm divider into the central well. Tie slots in the floor
    # of the leg-lead port (3 slots: left bundle between the centre and the left slot, right bundle likewise).
    s = s.cut(abd_lead_recess())
    for yy in (-7.5, 0.0, 7.5):
        s = s.cut(box(X_EW_IN + 1.7, X_EW_IN + 3.3, yy - 1.6, yy + 1.6, -1.0, 4.01))
    # stage 6: M3 screws + nuts (no inserts). Cap screws: blind hole from the top + nut slot (rear pair slides in from
    # the tray-side face, front pair from the central recess). Tray screws: through the rear end wall, hex pocket on
    # the servo side (nut fitted before the servo, then held by the servo bottom).
    for xx, yy in CAP_SCREWS:
        s = s.cut(zcyl(M3_CLR, CAP_NUT_Z - 4.0, STN_H + 0.01, x=xx, y=yy))
        if xx < X_SV_BOT:
            s = s.cut(nut_slot("z", (xx, yy, CAP_NUT_Z), "-x", x0 - 0.01))
        else:
            s = s.cut(nut_slot("z", (xx, yy, CAP_NUT_Z), "-y" if yy > 0 else "+y", (14.0 - 0.01) * (1 if yy > 0 else -1)))
    for yy, zz in TRAY_SCREWS:
        s = s.cut(xcyl(M3_CLR, x0 - 0.01, X_SV_BOT + 0.01, y=yy, z=zz))
        s = s.cut(hex_pocket("x", (yy, zz), X_SV_BOT - TRAY_NUT_DEPTH, X_SV_BOT + 0.01))   # M3 x 8 from the tray
    if rear:
        for yy, zz in TAIL_MOUNT_SCREWS:
            s = s.cut(xcyl(M3_CLR, X_EW_IN - 1, x1 + 0.01, y=yy, z=zz))
        for yy, zz in tail_sheath_holes():
            s = s.cut(xcyl(3.2, X_EW_IN - 1, x1 + 0.01, y=yy, z=zz))         # stage 8: 2.6 -> 3.2 (3 mm OD liner)
    # stage 8: the station prints as 3 pieces (end plate + left half + right half, each < 3 h); joint boss + screws
    s = s.union(box(*ST_HH_BOSS))
    for t in station_joints()[0]:
        s = s.cut(t)
    return s


# stage 8: station split. Each half keeps its servo pocket AND its two 608 seats in ONE print, so the abduction axis
# alignment is as good as with the one-piece station; the end plate carries the tray screws and the rear cap screws.
XP_ST = 77.0                                    # end plate | halves split plane (x, FL frame; plate x 68.5..77)
ST_PH_SCREWS = ((47.5, 46.0), (47.5, 22.0), (41.0, 5.0))   # plate -> half: (|y|, z) of the 3 M3 x 12 per half
ST_HH_BOSS = (129.0, X_EW_IN + 0.01, -6.0, 6.0, 22.0, 32.0)  # half <-> half boss on the end-wall inner face


def station_joints():
    """(cut tools, hardware) of the station joints (FL frame, same for the rear station):
    - plate -> each half: 3 x M3 x 12 along +x, heads flush in the plate's tray-side face, nuts in slots that open
      into the servo well (outer wall) or up into the well floor; the servo, fitted later, closes the slots;
    - half <-> half: 1 x M3 x 10 along -y through the boss on the end-wall inner face, nut slid in from the boss's inner
    (-x) face."""
    x0 = X_SV_BOT - STN_END_WALL
    seat = x0 + 3.0                                 # head seat 3 mm into the plate (flush head)
    nut_c = XP_ST + 3.5                             # nut x 79.3 .. 81.7, 2.3 mm of half behind the seam
    tools, hw = [], []
    for sy in (1, -1):
        for yy, zz in ST_PH_SCREWS:
            if zz < 10:
                od, reach = "+z", Z_A - SV_SPLINE_OFF + 0.5                         # up into the well floor
            else:
                od, reach = ("-y", 43.0) if sy > 0 else ("+y", -43.0)               # into the servo well
            t, h = m3_joint("x", 1, (seat, sy * yy, zz), 12.0, nut_c - seat, od, reach, cb_out=3.5)
            tools += t
            hw.append(h)
    bx0, bx1, by0, by1, bz0, bz1 = ST_HH_BOSS
    t, h = m3_joint("y", -1, (132.0, 3.5, (bz0 + bz1) / 2), 10.0, 8.2, "-x", bx0 - 0.01, cb_out=3.0)
    return tools + t, cq.Compound.makeCompound(hw + [h])


def split_hardware():
    """Stage 8: body-frame M3 screws + nuts of the split joints (station x 2, tray, cover) for the assembly checks."""
    import parts as _P
    hw = station_joints()[1]
    return {"F_station_joint_screws": hw, "R_station_joint_screws": hw.mirror("YZ"),
            "tray_joint_screws": _P.tray_joints()[1], "cover_joint_screws": _P.cover_joints()[1]}


def station_pieces(rear=False):
    """{piece: solid} of the split station (FL frame): end plate, left half (y > 0), right half (y < 0)."""
    s = abd_station(rear)
    return {"plate": split_box(s, x1=XP_ST), "half_L": split_box(s, x0=XP_ST, y0=0.0),
            "half_R": split_box(s, x0=XP_ST, y1=0.0)}


def abd_lead_recess():
    """Both abduction servos (FL orientation): boot clearance + 2 mm bend space below the nozzle + floor groove to the
    central well (|y| < Y_A - SV_W / 2 - 3)."""
    out = None
    for sy in (1, -1):
        env = J2B(mg_boot("x", SV_SPLINE_OFF, 1, "y", Y_SV_BOTTOM + MG_BOOT_ZC, "z", HIP_Z, clr=0.4))
        bb = env.BoundingBox()
        r = cq.Workplane().add(env).union(box(bb.xmin, bb.xmax, bb.ymin, bb.ymax, ABD_GROOVE_Z[0], bb.zmax))
        yw = Y_A - SV_W / 2 - 3.0
        g = box(bb.xmin + 0.2, bb.xmin + 0.2 + ABD_GROOVE_L, yw - 3.0, Y_A + 1.0, *ABD_GROOVE_Z)  # +y, mirrored
        r = r.union(g)
        r = r if sy > 0 else r.mirror("XZ")
        out = r if out is None else out.union(r)
    return out


ABD_GROOVE_Z = (1.6, 5.6)                       # stage 7: abduction lead groove (floor 1.6 mm thick under it);
#                                                 stage 9: 3.4 -> 4.0 high
ABD_GROOVE_L = 10.0                             # stage 9: groove width along x 5.0 -> 10.0 (10 x 4 wire passage)


# --------------------------------------------------------------- stage 9: MASMAX lettering on the station flanks
# Asked: "MAS" on the LEFT station flank, "MAX" on the RIGHT one, front and rear; then (stage 9 rev.) each SIDE view
# must read "MAS MAX": front station MAS left / MAX right, rear station MAX left / MAS right (the rear words swap).
# Viewed from the left the front is on the viewer's left, viewed from the right the rear is. One row per flank,
# reading correctly from outside, in the UPPER flank band z 50..56.5 above the shoulder pods:
# - visible from the side (the pods cover the flank below z ~37 at HOME; at the rear the pod reaches inboard over the
#   narrowed flank, |x| 86..163 world);
# - free over the whole theta1 range: a sweep map of the rear pod about the abduction axis keeps >= 7.5 mm there;
# - the flank curves inward there (|y| 52.34 -> 51.44 front, 47.26 -> 46.32 rear over the letter height), so each
#   letter is tilted to the mean slope (~8 deg) and keeps an even ~1 mm relief.
# x: front flat full-width flank 77..100 (plate seam at 77, narrowing from 100); rear narrowed flank |x| 89..112.
TXT_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"   # DejaVu Sans Bold (free font)
TXT_CAP = 6.5                                   # PROV: cap height (mm); stroke ~1.2 mm = 3 perimeters at 0.4
TXT_GAP = 0.6                                   # PROV: gap between letters (MAX 21.8 mm long)
TXT_RAISE = 1.0                                 # PROV: letters stand 1.0 mm proud of the flank
TXT_ROOT = 2.0                                  # glyph root sunk into the wall (union, no floating edge)
TXT_Z0 = 50.0                                   # baseline (bottom of the letters)
TXT_XC = {False: 88.8, True: 100.5}             # word centre |x| (front 77.9..99.7, rear 89.6..111.4)
TXT_YF = {False: (52.34, 51.44), True: (47.26, 46.32)}   # flank |y| at z0 and z0 + cap (measured on the station)


def _glyph(ch, sy, yf):
    """One raised letter in WORLD orientation for the flank y = sy * yf (sy = +1 left, -1 right), at x = 0, bottom
    at z = 0, upright. Read from outside: left flank -> reading direction -x, right flank -> +x."""
    fs = TXT_CAP / 0.729                        # DejaVu Sans Bold cap height = 0.729 em
    pl = cq.Plane(origin=(0, 0, 0), xDir=(-sy, 0, 0), normal=(0, sy, 0))
    try:
        g = cq.Workplane(pl).text(ch, fs, TXT_ROOT + TXT_RAISE, fontPath=TXT_FONT, kind="bold", combine=False).val()
    except Exception:
        g = cq.Workplane(pl).text(ch, fs, TXT_ROOT + TXT_RAISE, font="DejaVu Sans", kind="bold", combine=False).val()
    bb = g.BoundingBox()
    return g.translate(cq.Vector(-(bb.xmin + bb.xmax) / 2, sy * (yf - TXT_ROOT), -bb.zmin))


def station_text(rear=False):
    """Raised lettering of one station in its MODELLING frame (FL orientation). The rear station is placed by the
    YZ mirror (corner(s, -1, 1)), so its letters are built in world orientation at x = -xc and mirrored here: they
    then read correctly on the robot (mirroring would otherwise reverse the letters)."""
    xc, (y0, y1) = TXT_XC[rear], TXT_YF[rear]
    tilt = math.degrees(math.atan2(y0 - y1, TXT_CAP))
    xw = -xc if rear else xc
    gl = []
    words = ((1, "MAX"), (-1, "MAS")) if rear else ((1, "MAS"), (-1, "MAX"))   # side view reads MAS MAX both sides
    for sy, word in words:
        gs = [_glyph(ch, sy, y0).rotate(cq.Vector(0, sy * y0, 0), cq.Vector(1, sy * y0, 0), sy * tilt) for ch in word]
        ws = [g.BoundingBox().xlen for g in gs]
        tot = sum(ws) + TXT_GAP * (len(ws) - 1)
        u = -tot / 2
        for g, w in zip(gs, ws):
            uc = u + w / 2                       # along the reading direction (world x = xw - sy * uc)
            gl.append(g.translate(cq.Vector(xw - sy * uc, 0, TXT_Z0)))
            u += w + TXT_GAP
    c = cq.Compound.makeCompound(gl)
    if rear:
        c = c.mirror("YZ")
    return cq.Workplane().add(c)


# stage 6: the standing abduction MG996R is held by its 4 ear holes: 2 ear bars (one per ear tab) bolted to the ears
# with M3 x 8 + nuts on the bench; servo + bars drop into the station slot together; the station cap presses the
# upper bars, the lower bars sit on the slot floor (the ear tabs are clamped between bar and screw head)
CAR_T = 5.0                                     # ear-bar thickness (under the ears, -x side)
CAR_X0 = X_SV_BOT + SV_EAR_Z - CAR_T            # ear-bar -x face
CAR_SLOT_X0 = CAR_X0 - 0.8                      # slot -x face (clears the M3 x 8 tips)
CAR_SLOT_X1 = X_SV_BOT + SV_EAR_Z + SV_EAR_T + M3_HEAD_H + 0.6   # slot +x end: ears + screw heads
CAR_HW = 10.5                                   # ear-bar half-width (y, about the servo); ears are +/-10
CAR_SLOT_HW = CAR_HW + 0.2
CAR_H = 6.3                                     # ear-bar height (z); hole 3.15 from either edge
CAR_CH = 2.0                                    # ear-bar corner chamfer
SLOT_FLOOR = 2.9                                # slot floor z (corners chamfered 1.2 mm: >= 2.2 mm wall)
CAP_NUT_Z = 55.0                                # cap-screw nut slot height
TRAY_NUT_DEPTH = 3.5                            # tray-screw nut pocket depth (nut seated 1.1 below the servo face)
SV_ZC = Z_A - SV_SPLINE_OFF + SV_L / 2          # standing abduction servo: case centre z


def abd_ear_holes(y):
    """(y, z) of the 4 MG996R ear holes of the standing abduction servo centred at y."""
    return [(y + dy, SV_ZC + dz) for dz in (-SV_HOLE_L / 2, SV_HOLE_L / 2) for dy in (-SV_HOLE_W / 2, SV_HOLE_W / 2)]


def abd_slot(y):
    """Station slot for the servo ears + ear bars + screw heads (YZ profile with chamfered bottom corners)."""
    hw, ch = CAR_SLOT_HW, 1.2
    pts = [(y - hw, STN_H + 1), (y - hw, SLOT_FLOOR + ch), (y - hw + ch, SLOT_FLOOR), (y + hw - ch, SLOT_FLOOR),
           (y + hw, SLOT_FLOOR + ch), (y + hw, STN_H + 1)]
    return cq.Workplane("YZ", origin=(CAR_SLOT_X0, 0, 0)).polyline(pts).close().extrude(CAR_SLOT_X1 - CAR_SLOT_X0)


def abd_ear_bar(upper=False, y=Y_A):
    """One ear bar: 2 x M3 clearance holes at the ear-hole pitch (10 mm), hex nut pockets on its -x face. The same
    part is used under the lower and the upper ear tab (8 per robot); modelled in place (FL, servo at y)."""
    zh = SV_ZC + (SV_HOLE_L / 2 if upper else -SV_HOLE_L / 2)
    b = box(CAR_X0, CAR_X0 + CAR_T, y - CAR_HW, y + CAR_HW, zh - CAR_H / 2, zh + CAR_H / 2)
    b = b.edges("|X").chamfer(CAR_CH)
    for dy in (-SV_HOLE_W / 2, SV_HOLE_W / 2):
        b = b.cut(xcyl(M3_CLR, CAR_X0 - 0.01, CAR_X0 + CAR_T + 0.01, y=y + dy, z=zh))
        b = b.cut(hex_pocket("x", (y + dy, zh), CAR_X0 - 0.01, CAR_X0 + M3_TRAP_T))
    return b


def abd_ear_screws(y=Y_A):
    """4 x M3 x 8 socket screws + nuts of one standing abduction servo (reference geometry)."""
    xe = X_SV_BOT + SV_EAR_Z + SV_EAR_T
    w = None
    for yy, zz in abd_ear_holes(y):
        sc = xcyl(M3_HEAD_D, xe, xe + M3_HEAD_H, y=yy, z=zz).union(xcyl(3.0, xe - 8.0, xe, y=yy, z=zz))
        nut = hex_pocket("x", (yy, zz), CAR_X0 + 0.15, CAR_X0 + 0.15 + M3_NUT_H, af=M3_NUT_AF).cut(
            xcyl(3.0, CAR_X0, CAR_X0 + 3, y=yy, z=zz))
        w = sc.union(nut) if w is None else w.union(sc).union(nut)
    return w


BOSS_R = 15.25          # external 608 boss radius (bore 22.1 -> 4.2 mm wall)
BOSS_R0 = 16.75         # flare radius where the boss leaves the end face


TAIL_MOUNT_SCREWS = ((8.0, TAIL_Z - 11.0), (-8.0, TAIL_Z - 11.0), (8.0, TAIL_Z + 11.0), (-8.0, TAIL_Z + 11.0))


def tail_sheath_holes():
    r = TAIL_RC * TAIL_D0
    return ((0.0, TAIL_Z + r), (r, TAIL_Z), (0.0, TAIL_Z - r), (-r, TAIL_Z))


def abd_cap(rear=False):
    x0, x1 = X_SV_BOT - STN_END_WALL, BODY_LEN / 2
    c = station_solid(x0, x1, STN_H, STN_H + CAP_T, rear)
    for sy in (1, -1):
        y = sy * Y_A
        c = c.union(box(X_SV_BOT + 2, CAR_X0 - 0.6, y - SV_W / 2 + 2, y + SV_W / 2 - 2,
                        Z_A + SV_L - SV_SPLINE_OFF + 0.2, STN_H))                             # presser (case end)
        c = c.union(box(CAR_X0 + 0.3, CAR_X0 + CAR_T - 0.3, y - CAR_HW + 2.0, y + CAR_HW - 2.0,
                        SV_ZC + SV_HOLE_L / 2 + CAR_H / 2 + 0.15, STN_H))                      # rib on the upper ear bar
    for xx, yy in CAP_SCREWS:
        c = c.cut(zcyl(M3_CLR, STN_H, STN_H + CAP_T + 0.01, x=xx, y=yy))
    c = c.cut(box(X_SV_BOT + 10, X_EW_IN - 0.5, -8, 8, STN_H - 0.01, STN_H + CAP_T + 0.01))  # cable window (stage 7:
    # extended over the end recess so the yaw-servo lead slot of the neck plate lands on it)
    return c


# --------------------------------------------------------------- BRACKET (stage 4: Go2-style side pod)
# Every leg is modelled in its LEG FRAME = body frame for the front legs, body frame shifted by +2 X_H for the rear
# legs, so the hip-pitch axis is always at (X_H, *, Z_A). The hip-pitch servo lies flat, case towards +X (forward on
# every leg), output +Y; the thigh swings backward freely because the pod reaches only 23 mm behind the hip axis.
PZ = SV_W / 2 + POCKET_CLR + HOLDER_WALL                                   # pod half-height about Z_A
EX = (SV_EAR_LEN - SV_L) / 2
CASE_X = (X_H - SV_SPLINE_OFF, X_H + SV_L - SV_SPLINE_OFF)
PX0 = CASE_X[0] - EX - POCKET_CLR - HOLDER_WALL                              # pod rear end
PX1F = CASE_X[1] + EX + POCKET_CLR + 8.5                                     # pod front end (front wall + bridge)
EAR_PLATE_T = 5.0
YW0 = YS0 - 2.5                                                              # stage 5: closed inner wall
PY1 = YS0 + SV_EAR_Z                                                         # pod outer face = ear seat (servo from outside)
YB1 = 73.5                                                                   # rear beam outer face (< knee servo)
BR_X = (CASE_X[1] + EX + POCKET_CLR + 0.5, PX1F)                             # cheek bridge, in front of the ears
POD_R = 10.0            # stage 5b: corner radius of the pod side profile (X-Z); PZ = 12.55 -> nearly a stadium
POD_R_OUT = 3.0         # outer (ear-seat) face edge radius: keeps the flat seat under the servo ears
POD_R_IN = 5.0          # inner face edge radius: >= 1.8 mm wall left at the servo pocket corners


def pod_prism(y0, y1):
    """Rounded side profile of the shoulder pod (X-Z rounded rectangle, R = POD_R) extruded from y0 to y1."""
    return box(PX0, PX1F, y0, y1, Z_A - PZ, Z_A + PZ).edges("|Y").fillet(POD_R)


def _soft(w, sel, r):
    """Fillet the selected edges (a face selector such as '>Y' means that face's edges); keep the part if OCC fails."""
    try:
        return (w.faces(sel).edges() if sel[0] in "<>" else w.edges(sel)).fillet(r)
    except Exception:
        return w
X_HUB_R = 2 * X_H - X_HUB1                                                   # rear hub outer face, leg frame
HUB_PLATE_T = 6.0


def rear_frame(s):
    """FL-corner body-frame shape -> rear-leg frame (mirror about x = 0, shift by +2 X_H)."""
    s = s.val() if isinstance(s, cq.Workplane) else s
    return s.mirror("YZ").translate(cq.Vector(2 * X_H, 0, 0))


def shoulder_bracket(rear=False):
    """Stage 5 shoulder pod: a CLOSED box around the flat hip-pitch servo (inner wall, top, bottom, end walls, outer
    ear plate; the servo goes in from outside, ears screwed onto the ear plate) + hub plate on the inner wall (front:
    beside the servo front; rear: behind the pod via an inboard beam under the knee servo) + bridge in front of the
    servo carrying the outer hip cheek. Rotates about the abduction axis."""
    c = POCKET_CLR
    if not rear:
        hub = J2B(bracket_hub_J())
        xp0, xp1 = X_HUB1, X_HUB1 + HUB_PLATE_T
        plate = box(xp0, xp1, Y_A - 17.0, YW0 + 4.0, Z_A - PZ, Z_A + PZ)
    else:
        hub = rear_frame(J2B(bracket_hub_J()))
        xp0, xp1 = X_HUB_R - HUB_PLATE_T, X_HUB_R
        plate = box(xp0, xp1, Y_A - 17.0, YB1, Z_A - PZ, Z_A + PZ)
    plate = _soft(plate, "|Y", 2.5).union(xcyl(34.0, xp0, xp1, y=Y_A, z=Z_A))
    pod = pod_prism(YW0, PY1)                                                        # stage 5b: rounded side profile
    pod = _soft(pod, ">Y", POD_R_OUT)                                                # outer face (ear seat) edges
    pod = _soft(pod, "<Y", POD_R_IN)                                                 # inner face edges
    if rear:
        pod = pod.union(_soft(box(xp0 + 0.5, PX0 + 6.0, YW0, YB1, Z_A - PZ, Z_A + PZ), "|Y", 5.0))
    bridge = box(BR_X[0], BR_X[1], PY1 - 2.0, Y_P0, Z_A - PZ, Z_A + PZ).intersect(pod_prism(PY1 - 2.1, Y_P0 + 0.1))
    w = cq.Workplane().add(hub).union(plate).union(pod).union(bridge)
    w = w.cut(box(CASE_X[0] - c, CASE_X[1] + c, YS0 - 0.01, YS0 + SV_H_CASE + 1,
                  Z_A - SV_W / 2 - c, Z_A + SV_W / 2 + c))                              # case window (from outside)
    w = w.cut(box(CASE_X[0] - EX - c, CASE_X[1] + EX + c, PY1, PY1 + SV_EAR_T + 6.0,
                  Z_A - SV_W / 2 - c, Z_A + SV_W / 2 + c))                              # ears + screw heads
    w = w.cut(ycyl(HORN_D + 2.0, PY1 + 0.5, Y_T0, x=X_H, z=Z_A))                         # horn clearance
    w = w.cut(xcyl(12.5, xp0 - 0.01, xp1 + 0.01, y=Y_A, z=Z_A))                          # abduction bolt access
    xc = (CASE_X[0] + CASE_X[1]) / 2
    for dx, dz in ear_hole_offsets(across="z"):          # stage 6: 4 x M3 x 12 through the 4 ear holes + nut slots
        w = w.cut(ycyl(M3_CLR, POD_NUT_Y - 3.5, PY1 + 0.01, x=xc + dx, z=Z_A + dz))         # (top / bottom face)
        w = w.cut(nut_slot("y", (xc + dx, POD_NUT_Y, Z_A + dz), "+z" if dz > 0 else "-z",
                           Z_A + (PZ + 1.0) * (1 if dz > 0 else -1)))
    for zz in CHEEK_SCREW_Z:                             # cheek screws: M3 x 16 + nut slot from the bridge top/bottom
        w = w.cut(ycyl(M3_CLR, CHEEK_NUT_Y - 3.0, Y_P0 + 0.01, x=CHEEK_SCREW_X, z=zz))
        w = w.cut(nut_slot("y", (CHEEK_SCREW_X, CHEEK_NUT_Y, zz), "+z" if zz > Z_A else "-z",
                           Z_A + (PZ + 1.0) * (1 if zz > Z_A else -1)))
    # stage 7 wiring: tie lugs under the pod / hub, hip-lead channel + drop notch (refilled by the hip lead key),
    # relief for the knee-servo lead boot sweeping past the pod rear corner (theta2 30..130)
    w = w.union(tie_lugs(rear))
    w = w.cut(hip_lead_channel()).cut(knee_boot_sweep()).cut(tie_slots(rear))
    v = w.val()
    if not v.isValid():
        v = v.fix()
    return cq.Workplane().add(v)


# --------------------------------------------------------------- stage 7: servo-lead provisions on the pod
# The hip servo goes in from OUTSIDE (-y); its lead boot (rear end face, low on the case) leads the insertion, so it
# sweeps a channel through the pod rear wall from the outer face to the inner wall. That channel crosses the two rear
# ear-screw nut slots, so after the servo is in, the HIP LEAD KEY (printed) is slid into the channel above the boot:
# it restores the rear wall and the nut-slot walls, holds the boot with 0.3 mm play (strain relief, no crushing) and is
# itself locked by the rear ear-screw nuts and the servo ear. The ribbon turns down in the drop notch right behind the
# nozzle and leaves the pod at its rear-bottom corner, into the corridor under the pod (y 58..74: inboard of the knee
# servo and thigh, outboard of the body).
HIP_CH_Z = MG_BOOT_W / 2 + 0.4                                   # channel half-height about Z_A (boot +0.4)
HIP_CH_Y0 = YS0 + MG_BOOT_ZC - MG_BOOT_H / 2 - 0.4               # channel floor (inner end) y
KEY_Y0 = YS0 + MG_BOOT_ZC + MG_BOOT_H / 2 + 0.3                  # key inner face: 0.3 above the boot
DROP_X = (PX0 - 2.0, CASE_X[0] - MG_BOOT_P - 0.2)                # ribbon drop notch x (2 mm into the rear beam)
DROP_Y = (HIP_CH_Y0, HIP_CH_Y0 + 10.2)                           # stage 9: 8.2 -> 10.2 (notch 4.65 x 10.2 >= 10 x 4)
LUG = 8.0                                                        # tie lug size (along x across the bundle)


def hip_lead_channel():
    ch = box(PX0 - 0.01, CASE_X[0] + 0.01, HIP_CH_Y0, PY1 + 0.01, Z_A - HIP_CH_Z, Z_A + HIP_CH_Z)
    drop = box(DROP_X[0], DROP_X[1], DROP_Y[0], DROP_Y[1], Z_A - PZ - 1.0, Z_A + HIP_CH_Z - 0.01)
    return ch.union(drop)


def knee_boot_sweep(step=5.0, a1=135.0):
    """Clearance envelope (+0.5) of the knee-servo lead boot swept about the hip axis over theta2 0..a1 (leg frame).
    The knee chain is mirrored about x = X_H; rotating its boot by +theta2 about +Y matches pose_leg."""
    env = mg_boot("z", ZS + SV_SPLINE_OFF, 1, "y", YK0 + MG_BOOT_ZC, "x", X_H, clr=0.5).val()
    acc = None
    n = int(round(a1 / step))
    for i in range(n + 1):
        e = env.rotate(cq.Vector(X_H, 0, Z_A), cq.Vector(X_H, 1, Z_A), i * step)
        acc = e if acc is None else acc.fuse(e)
    return cq.Workplane().add(acc.clean())


def lug_points(rear=False):
    """Tie-lug centres (leg frame). Both legs: L1 under the pod at the hip axis (knee loop end + hip lead). Front legs:
    L2 under the pod front, L3 under the abduction hub = loop anchor next to the abduction axis (the loop goes to the
    leg-lead port in the front end wall). Rear legs: L4 under the inboard end of the pod (the loop goes forward to the
    side port of the tray: the rear well is full with the tail drive cassette)."""
    if rear:
        return {"L1": (X_H, 65.0, Z_A - PZ), "L4": (164.0, 62.0, Z_A - PZ)}
    return {"L1": (X_H, 65.0, Z_A - PZ), "L2": (150.0, 65.0, Z_A - PZ), "L3": (X_HUB1 - 3.7, Y_A, None)}


def tie_lugs(rear=False):
    out = None
    for k, (x, y, zt) in lug_points(rear).items():
        if k == "L3":
            b = box(x - 2.6, x + 2.6, y - 4.0, y + 4.0, -0.8, Z_A - 17.0 + 0.8)         # hangs under the hub disc
        else:
            b = box(x - LUG / 2, x + LUG / 2, y - 4.0, y + 4.0, zt - 3.0, zt + 0.5)
        b = b.edges("|Y").fillet(1.0) if k != "L3" else b.edges("|X").fillet(1.0)
        out = b if out is None else out.union(b)
    return out


def tie_slots(rear=False):
    """3.2 x 1.6 slots for 2.5 mm cable ties, across the bundle direction."""
    out = None
    for k, (x, y, zt) in lug_points(rear).items():
        if k == "L3":
            s = box(x - 4.0, x + 4.0, y - 1.6, y + 1.6, 0.0, 1.6)
        else:
            s = box(x - 1.6, x + 1.6, y - 5.0, y + 5.0, zt - 2.3, zt - 0.7)
        out = s if out is None else out.union(s)
    return out


def hip_lead_key(rear=False):
    """HIP LEAD KEY (printed, 4 per robot, same part front/rear): fills the boot channel above the boot (leg frame,
    modelled in place). Cut by the same ear-screw holes / nut slots and the knee-boot sweep as the pod."""
    k = box(PX0 + 0.15, CASE_X[0] - 0.4, KEY_Y0, PY1, Z_A - HIP_CH_Z + 0.2, Z_A + HIP_CH_Z - 0.2)
    k = k.edges("|Y and <X").chamfer(0.6)
    xc = (CASE_X[0] + CASE_X[1]) / 2
    for dx, dz in ear_hole_offsets(across="z"):
        k = k.cut(ycyl(M3_CLR, POD_NUT_Y - 3.5, PY1 + 0.01, x=xc + dx, z=Z_A + dz))
        k = k.cut(nut_slot("y", (xc + dx, POD_NUT_Y, Z_A + dz), "+z" if dz > 0 else "-z",
                           Z_A + (PZ + 1.0) * (1 if dz > 0 else -1)))
    k = k.cut(knee_boot_sweep())
    del rear
    return k


# --------------------------------------------------------------- stage 7: lead routes fixed to the pod (BRACKET)
LEAD_D1, LEAD_D2 = 1.8, 2.6           # modelled diameter: 1 lead (ribbon 4.0 x 1.4), 2 leads (2 ribbons stacked)
Z_RUN = Z_A - PZ - 4.5                # bundle centre height under the pod (under the tie lugs)
Z_HUB_RUN = -2.3                      # under the abduction-hub lug L3


def hip_lead_tip():
    """Lead start (modelled rod starts 1.0 beyond the nozzle tip so the model keeps 0.1 clearance)."""
    return (CASE_X[0] - MG_BOOT_P - 1.0, YS0 + MG_BOOT_ZC, Z_A)


def knee_lead_tip():
    return (X_H, YK0 + MG_BOOT_ZC, ZS + SV_SPLINE_OFF + MG_BOOT_P + 1.0)


def pod_routes(rear=False):
    """Leg-frame polylines of the leads that are fixed to the pod: 'hip' (boot -> drop notch -> under the pod -> L1),
    'bundle' (hip + knee lead from L1 to the loop anchor: L3 under the hub (front) or L4 at the pod's inboard end
    (rear)). The knee lead joins at L1 through its own service loop (wiring.py)."""
    xd = (DROP_X[0] + DROP_X[1]) / 2 + 0.5
    h0 = hip_lead_tip()
    hip = [h0, (xd, h0[1], Z_A - 2.0), (xd, h0[1] + 0.5, Z_A - PZ + (4.0 if not rear else 0.0)),
           (X_H - 14.0, 64.5, Z_RUN), (X_H, 65.0, Z_RUN)]
    if not rear:
        bundle = [(X_H, 65.0, Z_RUN), (150.0, 65.0, Z_RUN), (X_HUB1 - 3.7, 60.0, Z_RUN - 0.5),
                  (X_HUB1 - 3.7, 45.0, -0.5), (X_HUB1 - 3.7, 38.0, Z_HUB_RUN), (X_HUB1 - 3.7, Y_A, Z_HUB_RUN)]
    else:
        bundle = [(X_H, 65.0, Z_RUN), (150.0, 64.0, Z_RUN), (164.0, 62.0, Z_RUN)]
    return {"hip": hip, "bundle": bundle}


def pod_harness(rear=False):
    r = pod_routes(rear)
    return cq.Compound.makeCompound([rod_path(r["hip"], LEAD_D1), rod_path(r["bundle"], LEAD_D2)])


POD_NUT_Y = PY1 - 7.0                        # stage 6: ear-screw nut slots (M3 x 12 through ear 2.5 + 7 mm)
CHEEK_NUT_Y = Y_P0 - 7.0                     # stage 6: cheek-screw nut slots in the bridge
CHEEK_SCREW_X = (BR_X[0] + BR_X[1]) / 2
CHEEK_SCREW_Z = (Z_A + 4.5, Z_A - 4.5)       # stage 5b: inside the R10 nose of the rounded pod (insert wall >= 1.7)


def hip_cheek():
    """Bolt-on outer support of the hip-pitch joint: one 608 coaxial with the servo spline; arm forward to the bridge."""
    ch = ycyl(27.0, Y_P0, Y_P1, x=X_H, z=Z_A).union(box(X_H, BR_X[1], Y_P0, Y_P1, Z_A - PZ, Z_A + PZ))
    try:
        ch = ch.edges("|Y").fillet(1.5)
    except Exception:
        pass
    ch = ch.intersect(pod_prism(Y_P0 - 0.1, Y_P1 + 0.1).union(ycyl(27.2, Y_P0 - 0.1, Y_P1 + 0.1, x=X_H, z=Z_A)))
    ch = _soft(ch, ">Y", 1.5)
    ch = ch.cut(ycyl(BRG_OUTER_LAND, Y_P0 - 0.01, Y_BRG, x=X_H, z=Z_A))
    ch = ch.cut(ycyl(FIT_BRG_BORE, Y_BRG, Y_P1 + 0.01, x=X_H, z=Z_A))
    for zz in CHEEK_SCREW_Z:
        ch = ch.cut(ycyl(M3_CLR, Y_P0 - 0.01, Y_P1 + 0.01, x=CHEEK_SCREW_X, z=zz))
        ch = ch.cut(ycyl(6.0, Y_P1 - 3.0, Y_P1 + 0.01, x=CHEEK_SCREW_X, z=zz))
    return ch


# --------------------------------------------------------------- THIGH
THIGH_NUT_Y = Y_T1 - 2.5                     # stage 6: knee-servo ear-screw nut slots (clear of the knee-bolt head)


def thigh3():
    """Thigh = hip hub (bolted to hip horn) + knee-servo frame + knee boss. Knee servo drops in
    from the inner side, ears seated on the inner face, 4 x M3 x 12 through the ear holes into nuts."""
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
    for dx, dz in ear_hole_offsets(across="x"):    # stage 6: 4 x M3 x 12 through the ear holes, nuts slid in from the
        t = t.cut(ycyl(M3_CLR, Y_T0 - 0.01, Y_T1 + 0.01, x=X_H + dx, z=xc + dz))           # thigh side faces
        t = t.cut(nut_slot("y", (X_H + dx, THIGH_NUT_Y, xc + dz), "+x" if dx > 0 else "-x",
                           X_H + 16.0 * (1 if dx > 0 else -1)))
    # hip hub: horn-screw recess, captive bolt head (from horn side), M2 x4 to horn, sleeve socket
    # stage 8.1 fix: the bolt-head hex was closed behind the 7 mm horn-screw recess (the head could not get in); it
    # now runs out to the horn face (bolt fitted from the horn side before the horn; tension pulls the head onto the
    # pocket floor, the horn closes the opening)
    t = t.cut(yhex(M6_HEAD_AF + FIT_HEX, Y_T0 - 0.01, Y_T0 + CPL_RECESS + M6_HEAD_H, x=X_H, z=Z_A, rot=30))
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
    zc = ZS - (SV_L / 2 - SV_SPLINE_OFF)
    for dx, dz in ear_hole_offsets(across="x"):
        ears = ears.cut(ycyl(SV_HOLE_D, YK0 + SV_EAR_Z - 0.1, YK0 + SV_EAR_Z + SV_EAR_T + 0.1, x=X_H + dx, z=zc + dz))
    spline = ycyl(6.0, YK0 + SV_H_CASE, YK0 + SV_H_SPLINE, x=X_H, z=ZS)
    boot = mg_boot("z", ZS + SV_SPLINE_OFF, 1, "y", YK0 + MG_BOOT_ZC, "x", X_H)          # stage 7: lead boot (top)
    return case.union(ears).union(spline).union(boot)


def ear_hole_offsets(across):
    """(dx, dz) of the 4 MG996R ear holes from the case centre; across = axis of the 10 mm (case width) pitch."""
    a, b = SV_HOLE_W / 2, SV_HOLE_L / 2
    return [(da, db) if across == "x" else (db, da) for da in (-a, a) for db in (-b, b)]


def hip_servo_dummy():
    """Hip-pitch servo lying in the pod: long axis X (case towards +X), output +Y."""
    case = box(CASE_X[0], CASE_X[1], YS0, YS0 + SV_H_CASE, Z_A - SV_W / 2, Z_A + SV_W / 2)
    ears = box(CASE_X[0] - EX, CASE_X[1] + EX, YS0 + SV_EAR_Z, YS0 + SV_EAR_Z + SV_EAR_T, Z_A - SV_W / 2, Z_A + SV_W / 2)
    xc = (CASE_X[0] + CASE_X[1]) / 2
    for dx, dz in ear_hole_offsets(across="z"):
        ears = ears.cut(ycyl(SV_HOLE_D, PY1 - 0.1, PY1 + SV_EAR_T + 0.1, x=xc + dx, z=Z_A + dz))
    spline = ycyl(6.0, YS0 + SV_H_CASE, YS0 + SV_H_SPLINE, x=X_H, z=Z_A)
    horn = ycyl(HORN_D, Y_T0 - 2.0, Y_T0, x=X_H, z=Z_A)
    boot = mg_boot("x", CASE_X[0], -1, "y", YS0 + MG_BOOT_ZC, "z", Z_A)                # stage 7: lead boot (rear)
    return case.union(ears).union(spline).union(horn).union(boot)


def _screws(items):
    w = None
    for it in items:
        w = it if w is None else w.union(it)
    return w


def hip_ear_screws():
    """4 x M3 x 12 socket screws through the hip-servo ear holes + nuts in the pod slots (reference geometry)."""
    xc = (CASE_X[0] + CASE_X[1]) / 2
    ye = PY1 + SV_EAR_T
    out = []
    for dx, dz in ear_hole_offsets(across="z"):
        x, z = xc + dx, Z_A + dz
        out.append(ycyl(M3_HEAD_D, ye, ye + M3_HEAD_H, x=x, z=z).union(ycyl(3.0, ye - 12.0, ye, x=x, z=z)))
        out.append(yhex(M3_NUT_AF, POD_NUT_Y - M3_NUT_H / 2, POD_NUT_Y + M3_NUT_H / 2, x=x, z=z, rot=30)
                   .cut(ycyl(3.0, POD_NUT_Y - 2, POD_NUT_Y + 2, x=x, z=z)))
    return _screws(out)


def knee_ear_screws():
    """4 x M3 x 12 socket screws through the knee-servo ear holes (heads on the ear, inner side) + nuts slid into
    the thigh side slots (reference geometry)."""
    zc = ZS - (SV_L / 2 - SV_SPLINE_OFF)
    ye = YK0 + SV_EAR_Z
    out = []
    for dx, dz in ear_hole_offsets(across="x"):
        x, z = X_H + dx, zc + dz
        out.append(ycyl(M3_HEAD_D, ye - M3_HEAD_H, ye, x=x, z=z).union(ycyl(3.0, ye, ye + 12.0, x=x, z=z)))
        out.append(yhex(M3_NUT_AF, THIGH_NUT_Y - M3_NUT_H / 2, THIGH_NUT_Y + M3_NUT_H / 2, x=x, z=z)
                   .cut(ycyl(3.0, THIGH_NUT_Y - 2, THIGH_NUT_Y + 2, x=x, z=z)))
    return _screws(out)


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
CHAIN = ("THIGH", "SHANK", "CRANK", "LINK")


def leg_groups(rear=False):
    """Groups in the LEG FRAME. The knee chain (thigh, shank, crank, link) is the stage-2 chain mirrored about the
    plane x = X_H, so the knee points BACKWARD on every leg (stage 4)."""
    hip_hw = pitch_hardware(Z_A, Y_T0 + CPL_RECESS + M6_HEAD_H)
    knee_hw = pitch_hardware(ZK, Y_T0 + KNEE_HEAD_H, socket=True)
    knee_hw.pop("608")
    dx, dz = cdir(BETA)
    ps = (X_H + CRANK_R * dx, ZS + CRANK_R * dz)
    pk = (X_H + CRANK_R * dx, ZK + CRANK_R * dz)
    jt = (lambda s: rear_frame(J2B(s))) if rear else J2B
    fb = (lambda s: rear_frame(s)) if rear else (lambda s: s.val() if isinstance(s, cq.Workplane) else s)
    G = {
        "BODY": {"608a_in": jt(bearing_608(Y_B1)), "608a_out": jt(bearing_608(Y_B2)),
                 "abd_servo": jt(mg996r_dummy()), "abd_ear_bar_lo": fb(abd_ear_bar(False)),
                 "abd_ear_bar_up": fb(abd_ear_bar(True)), "abd_ear_screws": fb(abd_ear_screws())},
        "BRACKET": {"bracket": shoulder_bracket(rear), "hip_cheek": hip_cheek(),
                    "hip_servo": hip_servo_dummy(), "hip_ear_screws": hip_ear_screws(),
                    "abd_coupler": jt(coupler()), "abd_spacer": jt(spacer()),
                    "abd_sleeve": jt(sleeve()), "abd_bolt": jt(hip_bolt()), "abd_nut": jt(hip_nut()),
                    "608_hip": hip_hw.pop("608"), "hip_lead_key": hip_lead_key(rear), "harness_pod": pod_harness(rear)},
        "THIGH": {"thigh": thigh3(), "knee_servo": knee_servo_dummy(), "knee_ear_screws": knee_ear_screws(),
                  **{f"hip_{k}": v for k, v in hip_hw.items()}, **{f"knee_{k}": v for k, v in knee_hw.items()}},
        "SHANK": {"shank": shank(), "foot": foot_dummy(), "608_knee": knee_hw_bearing(), "pin_k": pin(*pk, Y_P0)},
        "CRANK": {"knee_horn": knee_horn(), "crank": servo_crank(), "pin_s": pin(*ps, Y_KHORN)},
        "LINK": {"link": link(), "bush_s": link_bushing(*ps), "bush_k": link_bushing(*pk)},
    }
    out = {}
    for g, d in G.items():
        out[g] = {}
        for k, v in d.items():
            v = v.val() if isinstance(v, cq.Workplane) else v
            if g in CHAIN:
                v = v.mirror("YZ", cq.Vector(X_H, 0, 0))
            out[g][k] = v
    return out


def knee_hw_bearing():
    return bearing_608_y(Y_BRG, ZK)


def pose_leg(groups, th1, th2, th3):
    """Return {group: {name: shape}} posed (leg frame, degrees). Same meaning on every leg:
    th1 + = foot away from the body, th2 + = thigh swings BACKWARD, th3 < 0 = knee flexed (knee points back)."""
    dx0, dz0 = cdir(BETA)
    dx1, dz1 = cdir(BETA + th3)
    pos_y = cq.Vector(0, 1, 0)                     # mirrored chain: rotation sense flips

    def rot(s, c, axis, ang):
        if abs(ang) < 1e-9:
            return s
        return s.rotate(c, c + axis, ang)

    res = {}
    for g, d in groups.items():
        res[g] = {}
        for k, s in d.items():
            if g == "SHANK":
                s = rot(s, cq.Vector(X_H, 0, ZK), pos_y, th3)
            elif g == "CRANK":
                s = rot(s, cq.Vector(X_H, 0, ZS), pos_y, th3)
            elif g == "LINK":
                s = s.translate(cq.Vector(-CRANK_R * (dx1 - dx0), 0, CRANK_R * (dz1 - dz0)))
            if g in CHAIN:
                s = rot(s, cq.Vector(X_H, 0, Z_A), pos_y, th2)
            if g != "BODY":
                s = rot(s, cq.Vector(0, Y_A, Z_A), cq.Vector(1, 0, 0), th1)
            res[g][k] = s
    return res
