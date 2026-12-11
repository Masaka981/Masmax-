"""KP MOTORS box van (hero vehicle), reconstructed from references V1-V6.

Vehicle space: origin on the ground, midway along the overall length; +X forward, +Y left, +Z up.
Key dimensions (cm, from V1 unless marked E=estimated): overall length 286, body width 124,
roof width 100, windscreen width 106, bonnet 44, ground clearance 34, wheel diameter ~55 (E),
wheelbase ~185 (E), track ~108 (E), box body ~160 x 130 x 140 (E), overall height ~210 (E).

build_vehicle(name, stage, paint) returns a dict of parent empties so parts can be animated:
  root, frame, cab, box, wheels[4], battery, motor
Stages (cumulative): 'frame' < 'rolling' < 'powertrain' < 'cab' < 'complete' < 'boxvan'
"""
import bpy, bmesh, math
from mathutils import Vector
from . import common as C

L_FRONT, L_REAR = 1.43, -1.43
AXLE_F, AXLE_R = 0.93, -0.92
WHEEL_R, WHEEL_W, TRACK_Y = 0.275, 0.165, 0.54
BODY_W, ROOF_W = 1.24, 1.00
STAGES = ["frame", "rolling", "powertrain", "cab", "complete", "boxvan"]


def _ge(stage, s):
    return STAGES.index(stage) >= STAGES.index(s)


def wheel(name, M, parent, loc, side):
    root = C.empty(name, loc, parent=parent, size=0.3)
    rot = (math.pi / 2, 0, 0)
    objs = []
    # tyre: bevelled cylinder (all-terrain look via bump material)
    t = C.cyl(name + "_tyre", WHEEL_R, WHEEL_W, (0, 0, 0), M["rubber"], rot=rot, verts=48)
    b = t.modifiers.new("bev", "BEVEL"); b.width = 0.045; b.segments = 4; b.limit_method = "ANGLE"
    for p in t.data.polygons:
        p.use_smooth = True
    objs.append(t)
    s = side
    # alloy rim face (silver), inset
    objs.append(C.cyl(name + "_rimbarrel", 0.17, WHEEL_W + 0.004, (0, 0, 0), M["machine_dark"], rot=rot, verts=40))
    objs.append(C.cyl(name + "_rimlip", 0.172, 0.02, (0, s * (WHEEL_W / 2 - 0.005), 0), M["alloy"], rot=rot, verts=40))
    objs.append(C.cyl(name + "_hub", 0.05, 0.03, (0, s * (WHEEL_W / 2 - 0.0), 0), M["chrome"], rot=rot, verts=24))
    for k in range(10):  # multi-spoke alloy (V6)
        a = k * 2 * math.pi / 10
        sp = C.box(f"{name}_sp{k}", (0.03, 0.025, 0.13), (0.10 * math.sin(a), s * (WHEEL_W / 2 - 0.012), 0.10 * math.cos(a)),
                   M["alloy"], rot=(0, a, 0))
        objs.append(sp)
    for o in objs:
        o.parent = None
    j = C.join(objs, name + "_mesh")
    j.parent = root
    j.location = (0, 0, 0)
    # brake disc behind (static, belongs to hub)
    C.cyl(name + "_disc", 0.12, 0.012, (0, -s * 0.03, 0), M["steel"], rot=rot, parent=root, verts=32)
    return root


def chassis_frame(name, M, parent, painted=True):
    m = M["chassis_black"] if painted else M["yellow_primer"]
    objs = []
    for y in (-0.33, 0.33):
        objs.append(C.box(f"{name}_rail{y}", (2.55, 0.05, 0.10), (-0.12, y, 0.40), m))
    for x in (1.10, 0.62, 0.05, -0.55, -0.92, -1.36):
        objs.append(C.box(f"{name}_cross{x}", (0.06, 0.66, 0.08), (x, 0, 0.40), m))
    # suspension towers / mounts
    for y in (-0.33, 0.33):
        objs.append(C.box(f"{name}_tower{y}", (0.12, 0.10, 0.30), (AXLE_F, y * 1.05, 0.55), m))
    return C.join(objs, name + "_frame")


def suspension(name, M, parent):
    objs = []
    for s in (-1, 1):
        y_in, y_out = s * 0.30, s * (TRACK_Y - 0.06)
        for dz, w in ((0.0, 0.05), (0.18, 0.04)):
            objs.append(C.tube_between(f"{name}_wb{s}{dz}", (AXLE_F + 0.12, y_in, 0.24 + dz), (AXLE_F, y_out, WHEEL_R - 0.02 + dz * 0.6), w / 2, M["chassis_black"]))
            objs.append(C.tube_between(f"{name}_wb2{s}{dz}", (AXLE_F - 0.12, y_in, 0.24 + dz), (AXLE_F, y_out, WHEEL_R - 0.02 + dz * 0.6), w / 2, M["chassis_black"]))
        objs.append(C.cyl(f"{name}_spring{s}", 0.045, 0.28, (AXLE_F, s * 0.40, 0.48), M["machine_dark"], verts=12))
        objs.append(C.cyl(f"{name}_damp{s}", 0.02, 0.36, (AXLE_F, s * 0.40, 0.48), M["steel"], verts=8))
        objs.append(C.cyl(f"{name}_knuckle{s}", 0.05, 0.12, (AXLE_F, s * (TRACK_Y - 0.08), WHEEL_R), M["steel"], rot=(math.pi / 2, 0, 0), verts=12))
        # rear: trailing arms + springs
        objs.append(C.tube_between(f"{name}_ta{s}", (AXLE_R + 0.45, s * 0.33, 0.36), (AXLE_R, s * (TRACK_Y - 0.08), WHEEL_R), 0.025, M["chassis_black"]))
        objs.append(C.cyl(f"{name}_rspring{s}", 0.05, 0.22, (AXLE_R, s * 0.36, 0.46), M["machine_dark"], verts=12))
    objs.append(C.tube_between(f"{name}_raxle", (AXLE_R, -0.45, WHEEL_R), (AXLE_R, 0.45, WHEEL_R), 0.035, M["chassis_black"]))
    objs.append(C.box(f"{name}_rack", (0.08, 0.70, 0.07), (AXLE_F - 0.10, 0, 0.30), M["steel"]))
    return C.join(objs, name + "_susp")


def powertrain(name, M, parent):
    bat = C.empty(name + "_battery", (-0.20, 0, 0.0), parent=parent, size=0.3)
    o = C.box(name + "_pack", (0.80, 0.56, 0.24), (0, 0, 0.30), M["battery_black"], bevel=0.01)
    o.parent = bat
    lab = C.box(name + "_label", (0.18, 0.005, 0.10), (0.15, -0.283, 0.33), M["paper"])
    lab.parent = bat
    mot = C.empty(name + "_motor", (AXLE_R + 0.05, 0, WHEEL_R), parent=parent, size=0.3)
    mo = C.cyl(name + "_motor_body", 0.11, 0.26, (0, 0.08, 0), C.mat("motor_silver", (0.6, 0.6, 0.62), metal=1, rough=0.4), rot=(math.pi / 2, 0, 0))
    mo.parent = mot
    gb = C.box(name + "_reducer", (0.22, 0.14, 0.22), (0, -0.12, 0), M["machine_dark"], bevel=0.01)
    gb.parent = mot
    # orange HV cables from pack to motor
    cables = []
    for k, y in enumerate((-0.05, 0.05)):
        cables.append(C.tube_between(f"{name}_hv{k}a", (-0.60, y, 0.36), (AXLE_R + 0.15, y, 0.36), 0.014, M["orange_hv"], verts=8))
        cables.append(C.tube_between(f"{name}_hv{k}b", (AXLE_R + 0.15, y, 0.36), (AXLE_R + 0.05, y, WHEEL_R + 0.05), 0.014, M["orange_hv"], verts=8))
    hv = C.join(cables, name + "_hv_cables")
    hv.parent = parent
    return bat, mot, hv


def cab_shell(name, M, paint):
    """Cab body (single solid with tumblehome) + glass + details. Built at vehicle origin."""
    prof = [(1.20, 0.45), (1.225, 0.70), (1.22, 0.96), (1.17, 1.02), (0.76, 1.07), (0.56, 1.80), (0.50, 1.83),
            (0.05, 1.83), (0.02, 1.78), (0.02, 0.45)]
    body = C.poly_extrude(name + "_body", prof, BODY_W, paint, taper_top=(1.10, ROOF_W, 1.83))
    bv = body.modifiers.new("bev", "BEVEL"); bv.width = 0.035; bv.segments = 3; bv.limit_method = "ANGLE"
    # wheel-arch cut (front)
    cut = C.cyl(name + "_archcut", 0.34, 1.6, (AXLE_F, 0, WHEEL_R), None, rot=(math.pi / 2, 0, 0), verts=40)
    bo = body.modifiers.new("arch", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    body.modifiers.move(1, 0)
    parts = [body]
    # bonnet bulge
    bul = C.poly_extrude(name + "_bulge", [(1.16, 1.02), (1.16, 1.045), (0.80, 1.10), (0.78, 1.07)], 0.42, paint)
    parts.append(bul)
    # black upper fascia panel + hex intake (V2/V3)
    parts.append(C.box(name + "_fascia", (0.03, 1.16, 0.26), (1.228, 0, 0.83), M["black_plastic"], bevel=0.01))
    hexo = C.cyl(name + "_hex", 0.13, 0.04, (1.24, 0, 0.86), M["black_plastic"], rot=(0, math.pi / 2, 0), verts=6)
    hexo.scale = (1.0, 1.4, 1.0)
    parts.append(hexo)
    parts.append(C.box(name + "_hexslot", (0.02, 0.22, 0.03), (1.262, 0, 0.86), C.mat("deep_black", (0.005, 0.005, 0.005), rough=0.6)))
    # headlamps + amber indicators
    for s in (-1, 1):
        parts.append(C.box(f"{name}_hl_{s}", (0.03, 0.22, 0.12), (1.24, s * 0.37, 0.83), M["lamp"], bevel=0.008))
        parts.append(C.box(f"{name}_hlr_{s}", (0.025, 0.18, 0.08), (1.248, s * 0.37, 0.83), M["chrome"]))
        parts.append(C.box(f"{name}_ind_{s}", (0.03, 0.06, 0.10), (1.24, s * 0.54, 0.83), M["amber"]))
    # windscreen glass (slanted)
    ws = C.plane(name + "_windscreen", (0.74, 1.04), (0.672, 0, 1.44), M["glass_dark"], rot=(0, math.atan2(-0.964, -0.264), 0))
    parts.append(ws)
    seal = C.plane(name + "_wsseal", (0.80, 1.10), (0.668, 0, 1.44), M["black_plastic"], rot=(0, math.atan2(-0.964, -0.264), 0))
    parts.append(seal)
    # side windows + door seams + handles + mirrors
    tilt = math.atan2((BODY_W - ROOF_W) / 2, 0.73)
    for s in (-1, 1):
        g = C.plane(f"{name}_sidewin_{s}", (0.50, 0.52), (0.36, s * (BODY_W / 2 - (BODY_W - ROOF_W) / 2 * (0.35 / 0.73) + 0.007), 1.45),
                    M["glass_dark"], rot=(s * (math.pi / 2 - tilt), 0, 0))
        g.rotation_euler = (-s * (math.pi / 2 - tilt), 0, 0)
        parts.append(g)
        y = s * (BODY_W / 2 + 0.002)
        for (a, b) in (((0.72, 0.50), (0.72, 1.10)), ((0.06, 0.50), (0.06, 1.10)), ((0.72, 0.50), (0.06, 0.50))):
            parts.append(C.tube_between(f"{name}_seam{s}{a}{b}", (a[0], y, a[1]), (b[0], y, b[1]), 0.004, C.mat("seam", (0.01, 0.01, 0.01), rough=0.8), square=True))
        parts.append(C.box(f"{name}_handle{s}", (0.12, 0.02, 0.03), (0.14, s * (BODY_W / 2 + 0.01), 1.02), M["black_plastic"]))
        parts.append(C.tube_between(f"{name}_mstalk{s}", (0.70, s * 0.56, 1.14), (0.66, s * 0.72, 1.22), 0.012, M["black_plastic"]))
        parts.append(C.box(f"{name}_mirror{s}", (0.05, 0.12, 0.18), (0.66, s * 0.76, 1.28), M["black_plastic"], bevel=0.015))
        parts.append(C.box(f"{name}_step{s}", (0.62, 0.12, 0.04), (0.38, s * (BODY_W / 2 + 0.02), 0.40), M["black_plastic"]))
        parts.append(C.box(f"{name}_archliner{s}", (0.04, 0.10, 0.04), (AXLE_F, s * 0.6, 0.62), M["black_plastic"]))
        # KP door badge (V6)
        t = C.text_obj(f"{name}_badge{s}", "KP", 0.06, (0.55, s * (BODY_W / 2 + 0.006), 0.58),
                       rot=(math.pi / 2, 0, 0 if s < 0 else math.pi), m=M["chrome"], extrude=0.003,
                       font_path="/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
    # wipers
    for y in (-0.22, 0.22):
        parts.append(C.box(f"{name}_wiper{y}", (0.02, 0.42, 0.012), (0.74, y, 1.13), M["black_plastic"], rot=(0, -1.29, 0.15 if y > 0 else -0.15)))
    # interior: dashboard, seats, steering wheel
    parts.append(C.box(name + "_dash", (0.25, 1.05, 0.12), (0.62, 0, 1.08), M["black_plastic"]))
    for y in (-0.27, 0.27):
        parts.append(C.box(f"{name}_seat{y}", (0.45, 0.42, 0.12), (0.22, y, 0.78), C.mat("seat_fabric", (0.08, 0.08, 0.09), rough=0.9), bevel=0.03))
        parts.append(C.box(f"{name}_seatb{y}", (0.10, 0.42, 0.62), (0.05, y, 1.12), C.mat("seat_fabric", (0.08, 0.08, 0.09), rough=0.9), bevel=0.03))
    sw = C.cyl(name + "_steer", 0.17, 0.03, (0.50, 0.27, 1.18), M["black_plastic"], rot=(0, math.radians(-60), 0), verts=24)
    parts.append(sw)
    obj = C.join(parts, name)
    bpy.data.objects.remove(cut, do_unlink=True)
    return obj


def front_bumper(name, M, paint):
    prof = [(1.18, 0.33), (1.38, 0.36), (1.45, 0.42), (1.45, 0.55), (1.36, 0.66), (1.18, 0.68)]
    b = C.poly_extrude(name, prof, 1.20, paint)
    bv = b.modifiers.new("bev", "BEVEL"); bv.width = 0.05; bv.segments = 2; bv.limit_method = "ANGLE"
    return b


def box_body(name, M, paint):
    parts = []
    W = 1.30
    parts.append(C.box(name + "_main", (1.43, W, 1.38), (-0.715, 0, 0.72 + 0.69), paint, bevel=0.015))
    parts.append(C.box(name + "_over", (0.30, W, 0.26), (0.30 - 0.15 + 0.0, 0, 1.97), paint, bevel=0.015))
    parts.append(C.box(name + "_floor", (1.43, 1.20, 0.08), (-0.715, 0, 0.68), M["chassis_black"]))
    for s in (-1, 1):
        parts.append(C.box(f"{name}_stripe{s}", (1.43, 0.004, 0.05), (-0.715, s * (W / 2 + 0.002), 0.76), M["orange_stripe"]))
        # vertical panel ribs
        for x in (-1.36, -0.55, -0.10):
            parts.append(C.box(f"{name}_rib{s}{x}", (0.03, 0.01, 1.30), (x, s * (W / 2 + 0.004), 1.42), paint))
    # louvred vents on the front face above the cab (V2/V3)
    for y in (-0.32, 0.32):
        parts.append(C.box(f"{name}_vent{y}", (0.02, 0.36, 0.15), (0.305, y, 1.98), M["black_plastic"]))
        for k in range(4):
            parts.append(C.box(f"{name}_louv{y}{k}", (0.03, 0.34, 0.012), (0.32, y, 1.93 + k * 0.033), M["black_plastic"], rot=(0, -0.5, 0)))
    # rear doors
    parts.append(C.box(name + "_rdoor_seam", (0.004, 0.01, 1.30), (-1.433, 0, 1.42), C.mat("seam", (0.01, 0.01, 0.01), rough=0.8)))
    for y in (-0.08, 0.08):
        parts.append(C.box(f"{name}_rhandle{y}", (0.02, 0.03, 0.30), (-1.435, y, 1.25), M["steel"]))
    for y in (-0.60, 0.60):
        for z in (0.95, 1.85):
            parts.append(C.box(f"{name}_hinge{y}{z}", (0.02, 0.06, 0.10), (-1.435, y, z), M["steel"]))
    # rear lamps + bar
    parts.append(C.box(name + "_rbar", (0.06, 1.18, 0.08), (-1.40, 0, 0.42), M["chassis_black"]))
    for y in (-0.48, 0.48):
        parts.append(C.box(f"{name}_tail{y}", (0.02, 0.16, 0.08), (-1.432, y, 0.55), M["red_lens"]))
    obj = C.join(parts, name)
    # emblem print on box sides (flat print of the official logo)
    for s in (-1, 1):
        pl = C.plane(f"{name}_logo{s}", (0.62, 0.62), (-0.95, s * (W / 2 + 0.006), 1.62),
                     C.mat_image("logo_print", "logo_emblem.png", rough=0.4, alpha_from_image=True),
                     rot=(math.pi / 2, 0, 0) if s < 0 else (math.pi / 2, 0, math.pi))
        pl.parent = obj
        pl.location = (-0.95, s * (W / 2 + 0.006), 1.62)
        t = C.text_obj(f"{name}_wordmark{s}", "KP MOTORS", 0.12, (-0.95, s * (W / 2 + 0.006), 1.15),
                       rot=(math.pi / 2, 0, 0) if s < 0 else (math.pi / 2, 0, math.pi), m=C.mat("wordmark_dark", (0.06, 0.06, 0.06), rough=0.5),
                       extrude=0.002, font_path="/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", parent=obj)
        t.location = (-0.95, s * (W / 2 + 0.006), 1.10)
    return obj


def cab_spaceframe(name, M):
    """Tubular cab cage as built in the jig (F4 background)."""
    objs = []
    r = 0.016
    m = M["yellow_primer"]
    pts = {}
    for s in (-1, 1):
        y_lo, y_hi = s * BODY_W / 2 * 0.97, s * ROOF_W / 2 * 0.97
        P = [(1.18, y_lo, 0.48), (1.18, y_lo, 0.98), (0.76, y_lo, 1.05), (0.56, y_hi, 1.78), (0.05, y_hi, 1.80), (0.03, y_lo, 0.48)]
        for i in range(len(P)):
            objs.append(C.tube_between(f"{name}_{s}_{i}", P[i], P[(i + 1) % len(P)], r, m, square=True))
        objs.append(C.tube_between(f"{name}_{s}_b", (0.72, y_lo, 0.48), (0.72, y_lo, 1.06), r, m, square=True))
        objs.append(C.tube_between(f"{name}_{s}_belt", (0.76, y_lo, 1.05), (0.03, y_lo, 1.10), r, m, square=True))
        pts[s] = P
    for i in range(6):
        objs.append(C.tube_between(f"{name}_x{i}", pts[-1][i], pts[1][i], r, m, square=True))
    return C.join(objs, name)


def build_vehicle(name, stage="boxvan", paint="sand", loc=(0, 0, 0), rot_z=0.0, M=None, lights_on=False):
    """Create the vehicle at a given build stage. Returns dict of parent empties."""
    pm = {"sand": M["sand_paint"], "primer": M["primer"], "green": M["green_paint"]}[paint]
    root = C.empty(name, loc, rot=(0, 0, rot_z), size=1.0)
    out = {"root": root}
    frame_e = C.empty(name + "_frame_root", parent=root)
    fr = chassis_frame(name, M, frame_e, painted=_ge(stage, "rolling"))
    fr.parent = frame_e
    out["frame"] = frame_e
    if stage == "frame":
        return out
    su = suspension(name, M, frame_e)
    su.parent = frame_e
    out["wheels"] = []
    for i, (x, s) in enumerate(((AXLE_F, 1), (AXLE_F, -1), (AXLE_R, 1), (AXLE_R, -1))):
        w = wheel(f"{name}_wheel{i}", M, root, (x, s * TRACK_Y, WHEEL_R), s)
        out["wheels"].append(w)
    if _ge(stage, "powertrain"):
        bat, mot, hv = powertrain(name, M, root)
        out["battery"], out["motor"] = bat, mot
    if _ge(stage, "cab"):
        cab_e = C.empty(name + "_cab_root", parent=root)
        cb = cab_shell(name + "_cab", M, pm)
        cb.parent = cab_e
        bp = front_bumper(name + "_bumper", M, pm)
        bp.parent = cab_e
        # bumper emblem (Ø 7 cm 3D badge), front facing +X
        from .factory import logo_disc
        lg = logo_disc(M, name + "_badge", (1.455, 0, 0.50), 0.035, facing=1, axis="X")
        lg.parent = cab_e
        for o in C.bpy.data.objects:
            if o.name == name + "_badge_bezel":
                o.parent = cab_e
        out["cab"] = cab_e
        if lights_on:
            for s in (-1, 1):
                lo = C.box(f"{name}_hlglow{s}", (0.005, 0.2, 0.1), (1.257, s * 0.37, 0.83), M["lamp_on"])
                lo.parent = cab_e
    if _ge(stage, "boxvan"):
        bx_e = C.empty(name + "_box_root", parent=root)
        bb = box_body(name + "_box", M, pm)
        bb.parent = bx_e
        out["box"] = bx_e
    return out
