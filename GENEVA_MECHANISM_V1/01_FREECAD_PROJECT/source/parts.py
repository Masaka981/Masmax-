"""
Part builders.  Each builder returns an exact OpenCascade solid in the part's
own local frame (the frame used for its STEP/STL/FCStd file and drawing).
Local frames are documented in PART_INFO and used by assembly.py.
"""
import math
import params as P
import geneva as G
from cadkit import (cyl, cone, box, cbox, poly_prism, revolve_profile, hex_prism,
                    rounded_rect, fuse, cut, move, rot_z, d_bore_tool)

C, R = P.CENTRE_DIST, P.CRANK_R


# ----------------------------------------------------------------- features
def radial_set_screw_tools(z_c, r_bore, r_out, open_up=True, z_top=None, z_bot=None, dir_deg=0.0):
    """Clearance hole for an M3 set screw plus a captive-nut slot, radial along
    dir_deg.  The nut slot opens to the top (open_up) or bottom face."""
    hole = cyl(P.M3_CLEAR / 2.0, r_out - r_bore + 4.0, r_bore - 2.0, 0, z_c, axis=(1, 0, 0))
    r0 = r_bore + 0.9
    rc = P.M3_NUT_AF / math.sqrt(3.0) + 0.2        # nut corner (vertex) clearance
    if open_up:
        slot = box(r0, -P.M3_NUT_AF / 2.0, z_c - rc, P.M3_NUT_T, P.M3_NUT_AF, (z_top - z_c) + rc + 1.0)
    else:
        slot = box(r0, -P.M3_NUT_AF / 2.0, z_bot - 1.0, P.M3_NUT_T, P.M3_NUT_AF, (z_c - z_bot) + rc + 1.0)
    return [move(hole, rz=dir_deg), move(slot, rz=dir_deg)]


def flat_cut(r, depth, z0, z1, dir_deg=0.0):
    k = box(r - depth, -r - 1.0, z0, depth + 1.0, 2 * r + 2.0, z1 - z0)
    return move(k, rz=dir_deg)


# ----------------------------------------------------------------- 001 wheel
def geneva_wheel():
    """Local frame: wheel axis = Z, wheel bottom face z = 0, slots at 30+60k deg,
    locking arcs centred on 60k deg.  Hub on top (z 5..13)."""
    body = cyl(P.WHEEL_R, P.WHEEL_T)
    hub = cyl(P.HUB_OD / 2.0, P.HUB_H, 0, 0, P.WHEEL_T)
    body = fuse(body, hub)
    tools = []
    for a in G.slot_angles():
        tools.append(move(poly_prism(G.slot_polygon_local(), -1, P.WHEEL_T + 2), rz=a))
        tools.append(move(cyl(G.SLOT_HALF, P.WHEEL_T + 2, G.R_SLOT_END_CENTRE, 0, -1), rz=a))
    for a in G.lock_arc_angles():
        tools.append(cyl(P.LOCK_ARC_R, P.WHEEL_T + 2,
                         C * math.cos(math.radians(a)), C * math.sin(math.radians(a)), -1))
    top = P.WHEEL_T + P.HUB_H
    bore_d = P.SHAFT_BODY_D + P.FIT_HUB_BORE
    tools.append(d_bore_tool(bore_d, bore_d / 2.0 - (P.SHAFT_BODY_D / 2.0 - P.SHAFT_FLAT) - P.FIT_HUB_BORE / 2.0,
                             -1, top + 2))
    tools += radial_set_screw_tools(P.WHEEL_T + P.HUB_H / 2.0, bore_d / 2.0, P.HUB_OD / 2.0,
                                    open_up=True, z_top=top)
    # bore entry chamfers
    tools.append(cone(bore_d / 2.0 + 0.6, bore_d / 2.0 - 0.01, 0.61, 0, 0, -0.01))
    return cut(body, *tools)


# ----------------------------------------------------------------- 002 driver disc
DISC_R = 35.0
CAM_SCREW_R = 14.5
CAM_SCREW_ANG = (140.0, 220.0)


def driver_disc():
    """Local frame: driver axis = Z, disc bottom face z = 0 (disc z 0..5),
    hub below (z -8..0), driving pin hole on +X at the crank radius."""
    body = fuse(cyl(DISC_R, P.DISC_T), cyl(P.HUB_OD / 2.0, P.HUB_H, 0, 0, -P.HUB_H))
    bore_d = P.SHAFT_BODY_D + P.FIT_HUB_BORE
    flat_depth = bore_d / 2.0 - (P.SHAFT_BODY_D / 2.0 - P.SHAFT_FLAT) - P.FIT_HUB_BORE / 2.0
    tools = [d_bore_tool(bore_d, flat_depth, -P.HUB_H - 1, P.HUB_H + P.DISC_T + 2, flat_dir_deg=180.0)]
    tools += radial_set_screw_tools(-P.HUB_H / 2.0, bore_d / 2.0, P.HUB_OD / 2.0, open_up=False,
                                    z_bot=-P.HUB_H, dir_deg=180.0)
    tools.append(cyl((P.PIN_D + P.FIT_PIN_HOLE) / 2.0, P.DISC_T + 2, R, 0, -1))
    tools.append(cone((P.PIN_D + P.FIT_PIN_HOLE) / 2.0 + 0.4, (P.PIN_D + P.FIT_PIN_HOLE) / 2.0 - 0.01, 0.41,
                      R, 0, P.DISC_T - 0.4))
    for a in CAM_SCREW_ANG:
        x, y = CAM_SCREW_R * math.cos(math.radians(a)), CAM_SCREW_R * math.sin(math.radians(a))
        tools.append(cyl(P.M3_CLEAR / 2.0, P.DISC_T + 2, x, y, -1))
        tools.append(hex_prism(P.M3_NUT_AF, P.M3_NUT_T, x, y, -0.01, rot_deg=a))
    # index notch on the rim marking the pin side (assembly aid)
    tools.append(cbox(DISC_R, 0, -1, 2.0, 1.5, P.DISC_T + 2))
    tools.append(move(cone(bore_d / 2.0 + 0.6, bore_d / 2.0 - 0.01, 0.61, 0, 0, P.DISC_T - 0.6), dz=0))
    return cut(body, *tools)


# ----------------------------------------------------------------- 003 pin
def driving_pin():
    """Ø4 x 14 hardened steel dowel (ISO 8734).  Local: axis Z, bottom z = 0."""
    r, L, c = P.PIN_D / 2.0, P.PIN_L, 0.4
    return revolve_profile([(0, 0), (r - c, 0), (r, c), (r, L - c), (r - c, L), (0, L)])


# ----------------------------------------------------------------- 004 locking cam
def locking_cam():
    """Local frame: driver axis = Z, cam bottom z = 0 (sits on disc top),
    relief opening centred on +X (pin side)."""
    body = cyl(P.LOCK_CAM_R, P.CAM_T)
    tools = [cyl(P.RELIEF_R, P.CAM_T + 2, C, 0, -1),
             cyl((P.SHAFT_BODY_D + 0.6) / 2.0, P.CAM_T + 2, 0, 0, -1)]
    for a in CAM_SCREW_ANG:
        x, y = CAM_SCREW_R * math.cos(math.radians(a)), CAM_SCREW_R * math.sin(math.radians(a))
        tools.append(cyl(P.M3_CLEAR / 2.0, P.CAM_T + 2, x, y, -1))
        tools.append(cyl(6.5 / 2.0, 3.01, x, y, P.CAM_T - 3.0))
    return cut(body, *tools)


# ----------------------------------------------------------------- 005/006 shafts
def _shaft(z_body0, z_body1, length, flats):
    rj = P.SHAFT_JOURNAL_D / 2.0
    rb = P.SHAFT_BODY_D / 2.0
    c, cb = 0.5, 0.3
    prof = [(0, 0), (rj - c, 0), (rj, c), (rj, z_body0), (rb - cb, z_body0), (rb, z_body0 + cb),
            (rb, z_body1 - cb), (rb - cb, z_body1), (rj, z_body1), (rj, length - c), (rj - c, length),
            (0, length)]
    s = revolve_profile(prof)
    tools = [flat_cut(r, d, z0, z1) for (r, d, z0, z1) in flats]
    return cut(s, *tools)


def input_shaft():
    """Local frame: axis Z, bottom end z = 0 (assembly z = 9).  All flats on +X."""
    z0 = P.SHAFT_BOTTOM
    L = P.IN_SHAFT_TOP - z0
    flats = [(P.SHAFT_BODY_D / 2.0, P.SHAFT_FLAT, 20.0 - z0, 36.0 - z0),
             (P.SHAFT_JOURNAL_D / 2.0, 0.5, P.Z_COUPLING_BOT - 0.5 - z0, L + 1)]   # flat only inside coupling
    return _shaft(P.Z_LBRG_TOP + P.FLOAT_GAP - z0, P.Z_UBRG_BOT - z0, L, flats)


def output_shaft():
    z0 = P.SHAFT_BOTTOM
    L = P.OUT_SHAFT_TOP - z0
    flats = [(P.SHAFT_BODY_D / 2.0, P.SHAFT_FLAT, 35.0 - z0, 50.0 - z0)]
    return _shaft(P.Z_LBRG_TOP + P.FLOAT_GAP - z0, P.Z_UBRG_BOT - z0, L, flats)


# ----------------------------------------------------------------- 007 housing / 008 retainer
def bearing_housing():
    """Local frame: axis Z, mounting face z = 0, locating spigot below (z -1.5..0),
    bearing pocket open at top (z 3..11)."""
    H, S = P.HOUSING_H, P.HOUSING_SQ
    body = fuse(rounded_rect(0, 0, 0, S, S, H, 3.0), cyl(P.SPIGOT_D / 2.0, P.SPIGOT_H, 0, 0, -P.SPIGOT_H))
    bore = P.BRG_OD + P.FIT_BRG_BORE
    tools = [cyl(bore / 2.0, P.BRG_W + 1, 0, 0, P.HOUSING_FLOOR),
             cone(bore / 2.0 + 0.5, bore / 2.0 - 0.01, 0.51, 0, 0, H - 0.5),
             cyl(P.HOUSING_LIP_D / 2.0, H + 4, 0, 0, -2)]
    b = P.HOUSING_BOLT_SQ / 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            tools.append(cyl(P.M3_CLEAR / 2.0, H + 4, sx * b, sy * b, -2))
    for a in (45.0, 225.0):   # bearing push-out holes under the outer race
        tools.append(cyl(1.5, P.HOUSING_FLOOR + 4, 9.0 * math.cos(math.radians(a)),
                         9.0 * math.sin(math.radians(a)), -2))
    return cut(body, *tools)


def bearing_retainer():
    """Local frame: axis Z, bottom face (clamps bearing outer race) z = 0."""
    S = P.HOUSING_SQ
    body = rounded_rect(0, 0, 0, S, S, P.RETAINER_T, 3.0)
    b = P.HOUSING_BOLT_SQ / 2.0
    tools = [cyl(P.RETAINER_ID / 2.0, P.RETAINER_T + 2, 0, 0, -1)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            tools.append(cyl(P.M3_CLEAR / 2.0, P.RETAINER_T + 2, sx * b, sy * b, -1))
    return cut(body, *tools)


# ----------------------------------------------------------------- 009 coupling
def motor_coupling():
    """Local frame: axis Z, bottom z = 0.  Lower bore 8 mm (input shaft), upper
    bore 6 mm D (motor).  Both flats and set screws on +X."""
    L = P.COUPLING_L
    body = cyl(P.COUPLING_OD / 2.0, L)
    lb = P.SHAFT_NOM_D + P.FIT_CLEAR_BORE
    ub = P.MOTOR_SHAFT_D + P.FIT_CLEAR_BORE
    z_web = P.COUPLING_LOWER_BORE
    lflat = lb / 2.0 - (P.SHAFT_JOURNAL_D / 2.0 - 0.5 + 0.1)
    uflat = ub / 2.0 - (P.MOTOR_SHAFT_D / 2.0 - P.MOTOR_SHAFT_FLAT + 0.1)
    tools = [d_bore_tool(lb, lflat, -1, z_web + 1),
             d_bore_tool(ub, uflat, z_web + P.COUPLING_WEB, L - z_web - P.COUPLING_WEB + 1),
             cone(lb / 2.0 + 0.5, lb / 2.0 - 0.01, 0.51, 0, 0, -0.01),
             cone(ub / 2.0 - 0.01, ub / 2.0 + 0.5, 0.51, 0, 0, L - 0.5)]
    tools += radial_set_screw_tools(z_web / 2.0, lb / 2.0, P.COUPLING_OD / 2.0, open_up=False, z_bot=0)
    zc = (z_web + P.COUPLING_WEB + L) / 2.0
    tools += radial_set_screw_tools(zc, ub / 2.0, P.COUPLING_OD / 2.0, open_up=True, z_top=L)
    return cut(body, *tools)


# ----------------------------------------------------------------- 010 motor bracket
BRK_CX = -P.MOTOR_SHAFT_OFFSET           # gearbox axis (local X) relative to shaft axis
BRK_PLATE = 60.0
BRK_WALL_T = 8.0
BRK_WALL_Y = 26.0                        # wall centre line |y|
BRK_H = P.Z_BRACKET_PLATE_BOT - P.Z_BRIDGE_TOP   # 49 wall height
BRK_SCREW_X = (BRK_CX - 26.0, BRK_CX + 26.0)
BRK_SCREW_Y = 25.5
BRK_TENON = (36.0, 3.0, 1.5)             # length (x), width (y), height


def motor_hole_xy():
    pts = []
    for k in range(P.MOTOR_HOLE_N):
        a = math.radians(30.0 + 60.0 * k)
        pts.append((BRK_CX + P.MOTOR_HOLE_PCD / 2.0 * math.cos(a), P.MOTOR_HOLE_PCD / 2.0 * math.sin(a)))
    return pts


def motor_bracket():
    """Local frame: origin on the input-shaft axis at the bridge top face
    (assembly z = 61).  Walls z 0..49, motor plate z 49..55."""
    T = P.BRACKET_PLATE_T
    plate = rounded_rect(BRK_CX, 0, BRK_H, BRK_PLATE, BRK_PLATE, T, 4.0)
    walls = [cbox(BRK_CX, s * BRK_WALL_Y, 0, BRK_PLATE, BRK_WALL_T, BRK_H + 0.5) for s in (-1, 1)]
    tenons = [cbox(BRK_CX, s * BRK_WALL_Y, -BRK_TENON[2], BRK_TENON[0], BRK_TENON[1], BRK_TENON[2] + 0.5)
              for s in (-1, 1)]
    body = fuse(plate, *walls, *tenons)
    tools = [cyl((P.MOTOR_BOSS_D + 1.0) / 2.0, T + 2, 0, 0, BRK_H - 1)]
    for x, y in motor_hole_xy():
        tools.append(cyl(P.M3_CLEAR / 2.0, T + 2, x, y, BRK_H - 1))
        tools.append(cyl(6.2 / 2.0, 3.2 + 1, x, y, BRK_H - 1))      # head counterbore from below
    for s in (-1, 1):
        for x in BRK_SCREW_X:
            y = s * BRK_SCREW_Y
            tools.append(cyl(P.M3_CLEAR / 2.0, 14.0 + 1, x, y, -1))
            tools.append(_nut_slot_y(x, y, s, 6.0))
    # access windows in the walls for the coupling set screws / hex key
    for s in (-1, 1):
        tools.append(cbox(0.0, s * BRK_WALL_Y, 20.0, 18.0, BRK_WALL_T + 2, 22.0))
    return cut(body, *tools)


def _nut_slot_y(x, y, s, z0):
    """Captive M3 nut slot entering from the outer face (sign s along Y)."""
    y_out = s * (BRK_WALL_Y + BRK_WALL_T / 2.0 + 1.0)
    y_in = y - s * (P.M3_NUT_AF / math.sqrt(3.0) + 0.2)
    y0, y1 = min(y_in, y_out), max(y_in, y_out)
    return box(x - P.M3_NUT_AF / 2.0, y0, z0, P.M3_NUT_AF, y1 - y0, P.M3_NUT_T)


# ----------------------------------------------------------------- 011 base plate
WALL_X = P.BRIDGE_L / 2.0 - P.BRIDGE_WALL_T / 2.0          # 93
WALL_SCREW_Y = 30.0
BRIDGE_TENON = (4.0, 40.0)                                   # x width, y length
FEET_XY = [(sx * 82.0, sy * 48.0) for sx in (-1, 1) for sy in (-1, 1)]


def _housing_seat_tools(x, z_top, plate_t, nut_from_bottom_z):
    t = [cyl(P.HOUSING_LIP_D / 2.0, plate_t + 2, x, 0, z_top - plate_t - 1),
         cyl(P.SPIGOT_CB_D / 2.0, P.SPIGOT_CB_H + 1, x, 0, z_top - P.SPIGOT_CB_H)]
    b = P.HOUSING_BOLT_SQ / 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            t.append(cyl(P.M3_CLEAR / 2.0, plate_t + 2, x + sx * b, sy * b, z_top - plate_t - 1))
            t.append(hex_prism(P.M3_NUT_AF, P.M3_NUT_T + 0.01, x + sx * b, sy * b, nut_from_bottom_z - 0.01))
    return t


def base_plate():
    """Local frame = assembly frame: plate z 0..6, centred on the midpoint of
    the two shaft axes, shafts on the X axis."""
    T = P.BASE_T
    body = rounded_rect(0, 0, 0, P.BASE_L, P.BASE_W, T, 8.0)
    tools = []
    for x in (P.X_DRIVER, P.X_WHEEL):
        tools += _housing_seat_tools(x, T, T, 0.0)
    for sx in (-1, 1):
        x = sx * WALL_X
        tools.append(cbox(x, 0, T - P.TENON_H - 0.2, BRIDGE_TENON[0] + P.MORTISE_EXTRA,
                          BRIDGE_TENON[1] + P.MORTISE_EXTRA, P.TENON_H + 1.2))
        for sy in (-1, 1):
            tools.append(cyl(P.M4_CLEAR / 2.0, T + 2, x, sy * WALL_SCREW_Y, -1))
    for x, y in FEET_XY:                       # 0.6 mm locating rings for rubber feet
        tools.append(cyl(P.FOOT_D / 2.0 + 0.3, 0.6, x, y, -0.01))
    return cut(body, *tools)


# ----------------------------------------------------------------- 012 upper bridge
def upper_bridge():
    """Local frame = assembly frame (plate z 55..61, walls down to z 6)."""
    zb, T = P.Z_BRIDGE_BOT, P.BRIDGE_T
    L, W, WT = P.BRIDGE_L, P.BRIDGE_W, P.BRIDGE_WALL_T
    plate = rounded_rect(0, 0, zb, L, W, T, 6.0)
    walls = [cbox(sx * WALL_X, 0, P.Z_BASE_TOP, WT, W, zb - P.Z_BASE_TOP + 0.5) for sx in (-1, 1)]
    ribs = [cbox(0, sy * (W / 2.0 - P.BRIDGE_RIB_W / 2.0), zb - P.BRIDGE_RIB_H, L - 2 * WT + 1.0,
                 P.BRIDGE_RIB_W, P.BRIDGE_RIB_H + 0.5) for sy in (-1, 1)]
    tenons = [cbox(sx * WALL_X, 0, P.Z_BASE_TOP - P.TENON_H, BRIDGE_TENON[0], BRIDGE_TENON[1], P.TENON_H + 0.5)
              for sx in (-1, 1)]
    body = fuse(plate, *walls, *ribs, *tenons)
    tools = []
    for x in (P.X_DRIVER, P.X_WHEEL):
        tools += _housing_seat_tools(x, zb + T, T, zb)
    for sx in (-1, 1):
        x = sx * WALL_X
        for sy in (-1, 1):
            y = sy * WALL_SCREW_Y
            tools.append(cyl(P.M4_CLEAR / 2.0, 17.0, x, y, P.Z_BASE_TOP - P.TENON_H - 1))
            # captive M4 nut slot, entering from the outer wall face
            x_out = sx * (L / 2.0 + 1.0)
            x_in = x - sx * (P.M4_NUT_AF / math.sqrt(3.0) + 0.2)
            x0, x1 = min(x_in, x_out), max(x_in, x_out)
            tools.append(box(x0, y - P.M4_NUT_AF / 2.0, P.Z_BASE_TOP + 8.0, x1 - x0, P.M4_NUT_AF, P.M4_NUT_T))
    # motor bracket: screws and tenon mortises
    for s in (-1, 1):
        for xb in BRK_SCREW_X:
            tools.append(cyl(P.M3_CLEAR / 2.0, T + 2, P.X_DRIVER + xb, s * BRK_SCREW_Y, zb - 1))
        tools.append(cbox(P.X_DRIVER + BRK_CX, s * BRK_WALL_Y, zb + T - BRK_TENON[2] - 0.2,
                          BRK_TENON[0] + P.MORTISE_EXTRA, BRK_TENON[1] + P.MORTISE_EXTRA, BRK_TENON[2] + 1.2))
    return cut(body, *tools)


# ----------------------------------------------------------------- 013 collar / 014 spacer
def shaft_collar():
    """Local: axis Z, bottom z = 0; set screw on +X."""
    b = P.SHAFT_NOM_D + P.FIT_CLEAR_BORE
    body = cyl(P.COLLAR_OD / 2.0, P.COLLAR_H)
    tools = [cyl(b / 2.0, P.COLLAR_H + 2, 0, 0, -1),
             cone(b / 2.0 + 0.4, b / 2.0 - 0.01, 0.41, 0, 0, -0.01),
             cone(b / 2.0 - 0.01, b / 2.0 + 0.4, 0.41, 0, 0, P.COLLAR_H - 0.4)]
    tools += radial_set_screw_tools(P.COLLAR_H / 2.0, b / 2.0, P.COLLAR_OD / 2.0, open_up=True, z_top=P.COLLAR_H)
    return cut(body, *tools)


def inner_race_spacer():
    b = P.SHAFT_NOM_D + P.FIT_CLEAR_BORE
    return cut(cyl(P.SPACER_OD / 2.0, P.SPACER_H), cyl(b / 2.0, P.SPACER_H + 2, 0, 0, -1))


# ----------------------------------------------------------------- 015 calibration coupon
CAL_BORES = [P.BRG_OD + d for d in (0.05, 0.10, 0.15, 0.20, 0.25)]
CAL_PEGS = [7.85, 7.90, 7.95, 8.00, 8.05]
CAL_PIN_HOLES = [3.85, 3.90, 3.95, 4.00, 4.05]
CAL_D6 = [6.0, 6.1, 6.2, 6.3, 6.4]
CAL_X = [-48.0, -24.0, 0.0, 24.0, 48.0]


def calibration_coupon():
    """Print-fit test piece.  Column k (1..5, marked with k dimples) carries:
    bearing bore BRG_OD+{.05..0.25}, journal peg {7.85..8.05}, dowel hole
    {3.85..4.05}, motor D-bore {6.0..6.4}."""
    body = rounded_rect(0, 0, 0, 130.0, 66.0, 6.0, 4.0)
    pegs = [cyl(d / 2.0, 12.0, x, -6.0, 5.9) for d, x in zip(CAL_PEGS, CAL_X)]
    body = fuse(body, *pegs)
    tools = []
    for k, x in enumerate(CAL_X):
        tools.append(cyl(CAL_BORES[k] / 2.0, 5.0, x, 18.0, 2.0))          # 4.0 deep pocket
        tools.append(cyl(7.0, 4.0, x, 18.0, -1.0))
        tools.append(cyl(CAL_PIN_HOLES[k] / 2.0, 8.0, x - 6.0, -22.0, -1.0))
        tools.append(d_bore_tool(CAL_D6[k], 0.5 + (CAL_D6[k] - 6.0) / 2.0, -1.0, 8.0, x=x + 6.0, y=-22.0))
        for j in range(k + 1):
            tools.append(cyl(0.8, 1.0, x - 8.0 + 4.0 * j, -30.0, 5.4))
    return cut(body, *tools)


# ================================================================ purchased / reference parts
def bearing_model():
    """20.2 x 8 x 8 radial ball bearing (2Z shields) - reference geometry."""
    w = P.BRG_W
    outer = cut(cyl(P.BRG_OD / 2.0, w), cyl(P.BRG_OR_ID / 2.0, w + 2, 0, 0, -1))
    inner = cut(cyl(P.BRG_IR_OD / 2.0, w), cyl(P.BRG_ID / 2.0, w + 2, 0, 0, -1))
    shield = cut(cyl(P.BRG_OR_ID / 2.0 + 0.01, w - 0.6, 0, 0, 0.3), cyl(P.BRG_IR_OD / 2.0 + 0.3, w, 0, 0, -0.1))
    return fuse(outer, inner, shield)


def motor_body():
    """12 V DC geared motor, JGB37-520 class (reference envelope, without shaft).
    Local: origin on the OUTPUT SHAFT axis at the gearbox mounting face, motor
    body extends +Z.  Gearbox axis offset 7 mm towards -X."""
    gx = BRK_CX
    gb = cyl(P.MOTOR_GBX_D / 2.0, P.MOTOR_GBX_L, gx, 0, 0)
    mot = cyl(P.MOTOR_BODY_D / 2.0, P.MOTOR_BODY_L, gx, 0, P.MOTOR_GBX_L)
    cap = cyl(P.MOTOR_BODY_D / 2.0 - 3, 3.0, gx, 0, P.MOTOR_GBX_L + P.MOTOR_BODY_L)
    terms = [cbox(gx + s * 8.0, 0, P.MOTOR_GBX_L + P.MOTOR_BODY_L + 3, 1.0, 3.0, 6.0) for s in (-1, 1)]
    boss = cyl(P.MOTOR_BOSS_D / 2.0, P.MOTOR_BOSS_H, 0, 0, -P.MOTOR_BOSS_H)
    body = fuse(gb, mot, cap, boss, *terms)
    holes = [cyl(1.5, 6.0, x, y, -0.01) for x, y in motor_hole_xy()]   # M3 tapped (major dia)
    return cut(body, *holes)


def motor_shaft():
    """6 mm D output shaft of the gear motor; flat on +X; local z 0 = mounting face."""
    return cut(cyl(P.MOTOR_SHAFT_D / 2.0, P.MOTOR_SHAFT_L - P.MOTOR_BOSS_H + 0.0, 0, 0, -P.MOTOR_SHAFT_L),
               flat_cut(P.MOTOR_SHAFT_D / 2.0, P.MOTOR_SHAFT_FLAT, -P.MOTOR_SHAFT_L - 1, -P.MOTOR_BOSS_H - 1))


def motor_model():
    return fuse(motor_body(), motor_shaft())


def socket_screw(d, L):
    hd, hh = (5.5, 3.0) if d == 3 else (7.0, 4.0)
    head = cut(cyl(hd / 2.0, hh, 0, 0, 0), hex_prism(2.5 if d == 3 else 3.0, 2.0, 0, 0, hh - 1.99))
    return fuse(head, cyl(d / 2.0, L, 0, 0, -L))       # local: head bearing face z = 0, shank -Z


def hex_nut(d):
    af, t = (5.5, 2.4) if d == 3 else (7.0, 3.2)
    return cut(hex_prism(af, t), cyl(d / 2.0 + 0.025, t + 2, 0, 0, -1))


def set_screw(L=6.0):
    """M3 x L cup-point set screw, local: axis +X, tip at x = 0."""
    return cut(cyl(1.5, L, 0, 0, 0, axis=(1, 0, 0)),
               move(cyl(0.75, 2.0, 0, 0, 0, axis=(1, 0, 0)), dx=L - 1.99))   # hex socket (simplified)


def rubber_foot():
    return revolve_profile([(0, 0), (P.FOOT_D / 2.0 - 1.0, 0), (P.FOOT_D / 2.0, 1.0),
                            (P.FOOT_D / 2.0, P.FOOT_H), (0, P.FOOT_H)])


# ================================================================ registry
# id, key, name, builder, qty, material, source, printable
PART_INFO = [
    ("GNV-001", "geneva_wheel", "Geneva wheel, 6-slot", geneva_wheel, 1, "PLA", "Printed", True),
    ("GNV-002", "driver_disc", "Driver disc (crank)", driver_disc, 1, "PLA", "Printed", True),
    ("GNV-003", "driving_pin", "Driving pin, dowel Ø4 x 14", driving_pin, 1, "Hardened steel ISO 8734", "Purchased", False),
    ("GNV-004", "locking_cam", "Locking cam", locking_cam, 1, "PLA", "Printed", True),
    ("GNV-005", "input_shaft", "Input shaft", input_shaft, 1, "PETG (or PLA)", "Printed", True),
    ("GNV-006", "output_shaft", "Output shaft", output_shaft, 1, "PETG (or PLA)", "Printed", True),
    ("GNV-007", "bearing_housing", "Bearing housing", bearing_housing, 4, "PLA", "Printed", True),
    ("GNV-008", "bearing_retainer", "Bearing retainer plate", bearing_retainer, 4, "PLA", "Printed", True),
    ("GNV-009", "motor_coupling", "Motor coupling 6D-8", motor_coupling, 1, "PETG (or PLA)", "Printed", True),
    ("GNV-010", "motor_bracket", "DC motor mounting bracket", motor_bracket, 1, "PLA", "Printed", True),
    ("GNV-011", "base_plate", "Base plate", base_plate, 1, "PLA", "Printed", True),
    ("GNV-012", "upper_bridge", "Upper support bridge", upper_bridge, 1, "PLA", "Printed", True),
    ("GNV-013", "shaft_collar", "Shaft retaining collar", shaft_collar, 2, "PLA", "Printed", True),
    ("GNV-014", "inner_race_spacer", "Inner-race spacer", inner_race_spacer, 2, "PLA", "Printed", True),
    ("GNV-015", "calibration_coupon", "Print-fit calibration test piece", calibration_coupon, 1, "PLA / PETG", "Printed", True),
]

PURCHASED_INFO = [
    ("GNV-P01", "bearing_20x8x8", "Radial ball bearing 20.2 x 8 x 8, 2Z", bearing_model, 4, "Steel", "Purchased"),
    ("GNV-P02", "dc_gear_motor", "12 V DC gear motor, 30 rpm, >=1 N·m, 6 mm D shaft (JGB37-520 class)", motor_model, 1, "-", "Purchased"),
]
