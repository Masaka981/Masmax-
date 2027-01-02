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


def tyre_tread():
    """All-terrain tyre rubber with a bump-mapped block tread and circumferential grooves on the crown
    (object space of the joined wheel: axle along Y, radius in the X-Z plane)."""
    if "tyre_tread" in C._mats:
        return C._mats["tyre_tread"]
    m = bpy.data.materials.new("tyre_tread"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; p = n["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.025, 0.025, 0.025, 1); p.inputs["Roughness"].default_value = 0.85
    tc = n.new("ShaderNodeTexCoord"); sx = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sx.inputs[0])
    def op(kind, a, b=None, v=None):
        k = n.new("ShaderNodeMath"); k.operation = kind
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                k.inputs[i].default_value = x
            else:
                l.new(x, k.inputs[i])
        return k.outputs[0]
    ang = op("ARCTAN2", sx.outputs["Z"], sx.outputs["X"])
    rad = op("SQRT", op("ADD", op("MULTIPLY", sx.outputs["X"], sx.outputs["X"]), op("MULTIPLY", sx.outputs["Z"], sx.outputs["Z"])))
    crown = op("GREATER_THAN", rad, WHEEL_R - 0.03)
    ay = op("ABSOLUTE", sx.outputs["Y"])
    shift = op("MULTIPLY", op("GREATER_THAN", ay, 0.035), 0.5)                 # shoulder blocks offset half a pitch
    blocks = op("GREATER_THAN", op("SINE", op("ADD", op("MULTIPLY", ang, 38.0), op("MULTIPLY", shift, 3.14159))), -0.35)
    grooves = op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", ay, 0.035)), 0.006)
    h = op("MULTIPLY", op("MULTIPLY", blocks, op("SUBTRACT", 1.0, grooves)), crown)
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.9; bump.inputs["Distance"].default_value = 0.006
    l.new(h, bump.inputs["Height"]); l.new(bump.outputs["Normal"], p.inputs["Normal"])
    m.diffuse_color = (0.025, 0.025, 0.025, 1)
    C._mats["tyre_tread"] = m
    return m


def face_plane(name, size, loc, m, facing, parent):
    """Textured plate facing +X (facing=1) or -X (facing=-1), readable from that side."""
    rot = (math.pi / 2, 0, math.pi / 2) if facing > 0 else (math.pi / 2, 0, -math.pi / 2)
    pl = C.plane(name, size, loc, m, rot=rot)
    pl.parent = parent
    pl.location = loc
    return pl


def cab_details(name, M, parent):
    """Registration plate, fog lamps, repeaters and trim that make the cab read as a road vehicle."""
    objs = []
    objs.append(C.box(name + "_plateback", (0.008, 0.42, 0.095), (1.452, 0, 0.485), M["black_plastic"], bevel=0.003))
    for s_ in (-1, 1):
        objs.append(C.cyl(f"{name}_fogbezel{s_}", 0.040, 0.016, (1.450, s_ * 0.44, 0.485), M["black_plastic"], rot=(0, math.pi / 2, 0), verts=28))
        objs.append(C.cyl(f"{name}_foglens{s_}", 0.031, 0.010, (1.457, s_ * 0.44, 0.485), M["lamp"], rot=(0, math.pi / 2, 0), verts=28))
        objs.append(C.box(f"{name}_repeater{s_}", (0.06, 0.006, 0.022), (1.00, s_ * (BODY_W / 2 + 0.003), 0.80), M["amber"], bevel=0.004))
        objs.append(C.box(f"{name}_sill{s_}", (0.80, 0.012, 0.03), (0.60, s_ * (BODY_W / 2 + 0.004), 0.47), M["black_plastic"]))
        objs.append(C.box(f"{name}_wsnozzle{s_}", (0.02, 0.02, 0.012), (0.80, s_ * 0.18, 1.115), M["black_plastic"]))
    objs.append(C.box(name + "_chromebar", (0.012, 1.10, 0.014), (1.236, 0, 0.695), M["chrome"]))
    objs.append(C.box(name + "_towhook", (0.05, 0.06, 0.03), (1.43, 0.30, 0.37), M["machine_dark"]))
    j = C.join(objs, name + "_mesh"); j.parent = parent
    face_plane(name + "_plate", (0.40, 0.085), (1.4575, 0, 0.485), C.mat_image("plate_front_mat", "plate_front.png", rough=0.35), 1, parent)
    return j


def box_details(name, M, parent, W=1.30):
    """Box-body road equipment: lock bars, marker lamps, conspicuity tape, full rear clusters, mud flaps
    and the rear registration plate."""
    objs = []
    XR = -1.43
    red_t = C.mat("tape_red", (0.75, 0.02, 0.02), rough=0.3)
    white_t = C.mat("tape_white", (0.90, 0.90, 0.88), rough=0.25)
    for s_ in (-1, 1):
        y = s_ * (W / 2 + 0.003)
        for k in range(9):                                   # red/white reflective tape along the lower side
            x0 = -0.02 - k * 0.155
            objs.append(C.box(f"{name}_tape{s_}{k}", (0.15, 0.004, 0.035), (x0 - 0.075, y, 0.83), red_t if k % 2 == 0 else white_t))
        for x in (-0.15, -0.72, -1.30):
            objs.append(C.box(f"{name}_marker{s_}{x}", (0.05, 0.010, 0.025), (x, s_ * (W / 2 + 0.005), 0.92), M["amber"], bevel=0.004))
        objs.append(C.box(f"{name}_roofmk{s_}", (0.05, 0.05, 0.025), (0.20, s_ * 0.58, 2.115), M["amber"], bevel=0.005))
        objs.append(C.box(f"{name}_roofmr{s_}", (0.05, 0.05, 0.025), (-1.38, s_ * 0.58, 2.115), M["red_lens"], bevel=0.005))
        # lock bars on the rear doors
        for yy in (s_ * 0.24, s_ * 0.52):
            objs.append(C.cyl(f"{name}_lockbar{yy}", 0.011, 1.32, (XR - 0.02, yy, 1.42), M["chrome"], verts=12))
            for zz in (0.77, 2.07):
                objs.append(C.box(f"{name}_lockcam{yy}{zz}", (0.03, 0.05, 0.035), (XR - 0.018, yy, zz), M["steel"]))
            objs.append(C.box(f"{name}_lockhandle{yy}", (0.03, 0.025, 0.16), (XR - 0.04, yy - s_ * 0.03, 1.15), M["steel"], rot=(0.5 * s_, 0, 0)))
        # full rear cluster: stop/tail, indicator, reverse
        for k, (mm, dy) in enumerate(((M["red_lens"], 0.0), (M["amber"], 0.11), (M["lamp"], 0.20))):
            objs.append(C.box(f"{name}_cluster{s_}{k}", (0.02, 0.09, 0.09), (XR - 0.004, s_ * (0.55 - dy), 0.62), mm, bevel=0.005))
        for k in range(8):
            objs.append(C.box(f"{name}_rtape{s_}{k}", (0.004, 0.07, 0.035), (XR - 0.006, s_ * (0.10 + 0.07 * k + 0.035), 0.80),
                              red_t if k % 2 == 0 else white_t))
        # mud flap behind each rear wheel
        objs.append(C.box(f"{name}_flap{s_}", (0.012, 0.22, 0.30), (AXLE_R - 0.36, s_ * TRACK_Y, 0.25), M["rubber"], bevel=0.004))
        objs.append(C.box(f"{name}_flapbar{s_}", (0.02, 0.02, 0.30), (AXLE_R - 0.36, s_ * TRACK_Y, 0.53), M["steel_dark"]))
    j = C.join(objs, name + "_mesh"); j.parent = parent
    face_plane(name + "_plate", (0.36, 0.076), (XR - 0.010, 0, 1.00), C.mat_image("plate_rear_mat", "plate_rear.png", rough=0.35), -1, parent)
    return j


def wheel(name, M, parent, loc, side):
    root = C.empty(name, loc, parent=parent, size=0.3)
    rot = (math.pi / 2, 0, 0)
    objs = []
    # tyre: bevelled cylinder (all-terrain look via bump material)
    t = C.cyl(name + "_tyre", WHEEL_R, WHEEL_W, (0, 0, 0), tyre_tread(), rot=rot, verts=64)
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


BRACKETS_X = (0.70, 0.30, -0.30, -0.70)          # symmetric, so both turntable orientations match
BRACKET_L, BRACKET_OUT, BRACKET_Z0, BRACKET_Z1 = 0.10, 0.06, 0.37, 0.42
RAIL_OUT = 0.33 + 0.025                           # rail outer face (frame space, |y|)


def bracket_seam(x, side, off=0.006):
    """Weld joint of one outrigger bracket: the corner line between the bracket top and the rail outer
    face, (start, end) in frame space; 'off' sets the torch contact point into the open side of the corner."""
    y = side * (RAIL_OUT + off)
    z = BRACKET_Z1 + off
    return (x - BRACKET_L / 2 + 0.008, y, z), (x + BRACKET_L / 2 - 0.008, y, z)


def chassis_frame(name, M, parent, painted=True):
    m = M["chassis_black"] if painted else M["raw_steel"]
    objs = []
    for y in (-0.33, 0.33):
        objs.append(C.box(f"{name}_rail{y}", (2.55, 0.05, 0.10), (-0.12, y, 0.40), m))
    for x in (1.10, 0.62, 0.05, -0.55, -0.92, -1.36):
        objs.append(C.box(f"{name}_cross{x}", (0.06, 0.66, 0.08), (x, 0, 0.40), m))
    # outrigger brackets on the rail outer faces (body mounts): their top edge meets the rail web in the
    # fillet joint the robot cell welds (BRACKET_SEAM gives that joint line in frame space)
    for y in (-0.33, 0.33):
        for x in BRACKETS_X:
            objs.append(C.box(f"{name}_brk{x}{y}", (BRACKET_L, BRACKET_OUT, BRACKET_Z1 - BRACKET_Z0),
                              (x, y + math.copysign(0.025 + BRACKET_OUT / 2, y), (BRACKET_Z0 + BRACKET_Z1) / 2), m))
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


def thin_glass(name="thin_glass_clear", tint=(0.80, 0.88, 0.86)):
    """Single-sheet window glass: transparent with a Fresnel reflection (no refraction offset)."""
    if name in C._mats:
        return C._mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tr = n.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (*tint, 1)
    gl = n.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.02
    fr = n.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.52
    mx = n.new("ShaderNodeMixShader")
    l.new(fr.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(gl.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    m.diffuse_color = (*tint, 0.2)
    C._mats[name] = m
    return m


def cab_shell(name, M, paint, open_cab=False):
    """Cab body (single solid with tumblehome) + glass + details. Built at vehicle origin.
    open_cab: hollow shell with real window openings, clear glass and no placeholder interior
    (the detailed interior comes from cab_interior)."""
    prof = [(1.20, 0.45), (1.225, 0.70), (1.22, 0.96), (1.17, 1.02), (0.76, 1.07), (0.56, 1.80), (0.50, 1.83),
            (0.05, 1.83), (0.02, 1.78), (0.02, 0.45)]
    body = C.poly_extrude(name + "_body", prof, BODY_W, paint, taper_top=(1.10, ROOF_W, 1.83))
    bv = body.modifiers.new("bev", "BEVEL"); bv.width = 0.035; bv.segments = 3; bv.limit_method = "ANGLE"
    # wheel-arch cut (front)
    cut = C.cyl(name + "_archcut", 0.34, 1.6, (AXLE_F, 0, WHEEL_R), None, rot=(math.pi / 2, 0, 0), verts=40)
    bo = body.modifiers.new("arch", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    body.modifiers.move(1, 0)
    cutters = []
    if open_cab:
        so = body.modifiers.new("shell", "SOLIDIFY"); so.thickness = 0.03; so.offset = -1.0; so.use_even_offset = True
        ws_rot = (0, math.atan2(-0.964, -0.264), 0)
        cutters.append(C.box(name + "_wscut", (0.66, 0.96, 0.30), (0.672, 0, 1.44), None, rot=ws_rot))
        tilt_ = math.atan2((BODY_W - ROOF_W) / 2, 0.73)
        for s_ in (-1, 1):
            cutters.append(C.box(f"{name}_swcut{s_}", (0.46, 0.48, 0.30),
                                 (0.36, s_ * (BODY_W / 2 - (BODY_W - ROOF_W) / 2 * (0.35 / 0.73)), 1.45), None,
                                 rot=(-s_ * (math.pi / 2 - tilt_), 0, 0)))
        for k, ct in enumerate(cutters):
            bo2 = body.modifiers.new(f"win{k}", "BOOLEAN"); bo2.object = ct; bo2.operation = "DIFFERENCE"; bo2.solver = "EXACT"
            ct.hide_render = True
    gmat = thin_glass() if open_cab else M["glass_dark"]
    parts = [body]
    # bonnet bulge
    bul = C.poly_extrude(name + "_bulge", [(1.16, 1.02), (1.16, 1.045), (0.80, 1.10), (0.78, 1.07)], 0.42, paint)
    parts.append(bul)
    # black upper fascia panel + hex intake (V2/V3)
    parts.append(C.box(name + "_fascia", (0.03, 1.16, 0.26), (1.228, 0, 0.83), M["black_plastic"], bevel=0.01))
    hexo = C.cyl(name + "_hex", 0.13, 0.04, (1.24, 0, 0.86), M["black_plastic"], rot=(0, math.pi / 2, 0), verts=6)
    hexo.scale = (1.0, 1.4, 1.0)
    parts.append(hexo)
    # headlamps + amber indicators
    for s in (-1, 1):
        parts.append(C.box(f"{name}_hl_{s}", (0.03, 0.22, 0.12), (1.24, s * 0.37, 0.83), M["lamp"], bevel=0.008))
        parts.append(C.box(f"{name}_hlr_{s}", (0.025, 0.18, 0.08), (1.248, s * 0.37, 0.83), M["chrome"]))
        parts.append(C.box(f"{name}_ind_{s}", (0.03, 0.06, 0.10), (1.24, s * 0.54, 0.83), M["amber"]))
    # windscreen glass (slanted)
    ws = C.plane(name + "_windscreen", (0.74, 1.04), (0.672, 0, 1.44), gmat, rot=(0, math.atan2(-0.964, -0.264), 0))
    parts.append(ws)
    if not open_cab:
        seal = C.plane(name + "_wsseal", (0.80, 1.10), (0.668, 0, 1.44), M["black_plastic"], rot=(0, math.atan2(-0.964, -0.264), 0))
        parts.append(seal)
    # side windows + door seams + handles + mirrors
    tilt = math.atan2((BODY_W - ROOF_W) / 2, 0.73)
    for s in (-1, 1):
        g = C.plane(f"{name}_sidewin_{s}", (0.50, 0.52), (0.36, s * (BODY_W / 2 - (BODY_W - ROOF_W) / 2 * (0.35 / 0.73) + 0.007), 1.45),
                    gmat, rot=(s * (math.pi / 2 - tilt), 0, 0))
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
    # interior: dashboard, seats, steering wheel (placeholder; open cabs get cab_interior instead)
    if not open_cab:
        parts.append(C.box(name + "_dash", (0.25, 1.05, 0.12), (0.62, 0, 1.08), M["black_plastic"]))
        for y in (-0.27, 0.27):
            parts.append(C.box(f"{name}_seat{y}", (0.45, 0.42, 0.12), (0.22, y, 0.78), C.mat("seat_fabric", (0.08, 0.08, 0.09), rough=0.9), bevel=0.03))
            parts.append(C.box(f"{name}_seatb{y}", (0.10, 0.42, 0.62), (0.05, y, 1.12), C.mat("seat_fabric", (0.08, 0.08, 0.09), rough=0.9), bevel=0.03))
        sw = C.cyl(name + "_steer", 0.17, 0.03, (0.50, 0.27, 1.18), M["black_plastic"], rot=(0, math.radians(-60), 0), verts=24)
        parts.append(sw)
    obj = C.join(parts, name)
    bpy.data.objects.remove(cut, do_unlink=True)
    for ct in cutters:
        bpy.data.objects.remove(ct, do_unlink=True)
    return obj


DRIVER_Y = -0.30          # right-hand drive (Tanzania drives on the left)
SEAT_TOP = 0.755
CAB_FLOOR = 0.492
WHEEL_C, WHEEL_TILT = (0.47, DRIVER_Y, 1.09), math.radians(28)   # steering-wheel centre (cab space), tilt from vertical


def cab_interior(name, M, parent):
    """Detailed cab interior for close-ups (cab space, built at the vehicle origin and parented to the cab).
    Returns screens and parts the QC sequence animates."""
    trim = C.mat("trim_charcoal", (0.045, 0.045, 0.05), rough=0.65)
    trim_lt = C.mat("trim_grey", (0.30, 0.30, 0.31), rough=0.7)
    fabric = C.mat_noise("seat_fabric_kp", (0.05, 0.05, 0.055), (0.09, 0.09, 0.10), scale=90, rough=(0.85, 0.95), bump=0.15)
    accent = M["orange_stripe"]
    out = {}
    o = []
    tr = []          # trim panels (ghosted with the body in the X-ray shot)
    tr.append(C.box(name + "_floormat", (0.92, 1.12, 0.012), (0.48, 0, CAB_FLOOR - 0.006), M["rubber"]))
    tr.append(C.box(name + "_firewall", (0.02, 1.12, 0.40), (0.98, 0, 0.69), trim))
    # dashboard: lower body clear of the knees, soft top pad, glovebox seam, vents
    o.append(C.box(name + "_dash", (0.32, 1.14, 0.13), (0.79, 0, 0.945), trim, bevel=0.02))
    o.append(C.box(name + "_dashpad", (0.17, 1.14, 0.045), (0.705, 0, 1.025), trim_lt, rot=(0, math.radians(-8), 0), bevel=0.015))
    o.append(C.box(name + "_glovebox", (0.004, 0.36, 0.10), (0.628, 0.30, 0.93), C.mat("seam", (0.01, 0.01, 0.01), rough=0.8)))
    for y in (-0.49, -0.10, 0.10, 0.49):
        o.append(C.box(f"{name}_vent{y}", (0.012, 0.12, 0.05), (0.630, y, 0.985), M["black_plastic"]))
        o.append(C.box(f"{name}_ventrim{y}", (0.008, 0.13, 0.06), (0.633, y, 0.985), M["chrome"]))
        for k in range(3):
            o.append(C.box(f"{name}_slat{y}{k}", (0.016, 0.11, 0.004), (0.625, y, 0.97 + k * 0.015), M["machine_dark"]))
    # instrument binnacle (driver side)
    o.append(C.box(name + "_binnacle", (0.11, 0.36, 0.07), (0.67, DRIVER_Y, 1.075), trim, bevel=0.015))
    # centre console with rotary drive selector, storage tray and buttons
    o.append(C.box(name + "_console", (0.42, 0.20, 0.16), (0.42, 0, CAB_FLOOR + 0.08), trim, bevel=0.02))
    o.append(C.box(name + "_consoletop", (0.36, 0.18, 0.01), (0.44, 0, CAB_FLOOR + 0.165), trim_lt))
    o.append(C.cyl(name + "_selector", 0.032, 0.035, (0.52, 0, CAB_FLOOR + 0.185), M["chrome"], verts=32))
    o.append(C.cyl(name + "_selring", 0.045, 0.008, (0.52, 0, CAB_FLOOR + 0.171), M["black_plastic"], verts=32))
    for k, y in enumerate((-0.05, 0.0, 0.05)):
        o.append(C.box(f"{name}_btn{k}", (0.03, 0.03, 0.008), (0.40, y, CAB_FLOOR + 0.173), M["black_plastic"], bevel=0.003))
    # pedals (EV: accelerator + brake), driver side
    o.append(C.box(name + "_brake", (0.025, 0.09, 0.09), (0.90, DRIVER_Y + 0.06, 0.60), M["rubber"], rot=(0, math.radians(-30), 0)))
    o.append(C.box(name + "_accel", (0.020, 0.05, 0.15), (0.92, DRIVER_Y - 0.08, 0.60), M["rubber"], rot=(0, math.radians(-30), 0)))
    # seats with bolsters, headrests and the KP orange accent stripe
    for y in (DRIVER_Y, -DRIVER_Y):
        o.append(C.box(f"{name}_seatped{y}", (0.34, 0.34, SEAT_TOP - CAB_FLOOR - 0.10), (0.28, y, (SEAT_TOP - 0.10 + CAB_FLOOR) / 2), M["machine_dark"]))
        o.append(C.box(f"{name}_cush{y}", (0.46, 0.46, 0.10), (0.28, y, SEAT_TOP - 0.05), fabric, bevel=0.035))
        for b in (-0.205, 0.205):
            o.append(C.box(f"{name}_bols{y}{b}", (0.40, 0.06, 0.05), (0.28, y + b, SEAT_TOP + 0.01), fabric, bevel=0.02))
        tilt = -0.17
        o.append(C.box(f"{name}_back{y}", (0.11, 0.48, 0.60), (0.17, y, SEAT_TOP + 0.31), fabric, rot=(0, tilt, 0), bevel=0.035))
        o.append(C.box(f"{name}_stripe{y}", (0.006, 0.06, 0.48), (0.229, y, SEAT_TOP + 0.33), accent, rot=(0, tilt, 0)))
        for b in (-0.08, 0.08):
            o.append(C.cyl(f"{name}_hrpost{y}{b}", 0.006, 0.08, (0.115, y + b, SEAT_TOP + 0.64), M["chrome"], rot=(0, tilt, 0), verts=8))
        o.append(C.box(f"{name}_headrest{y}", (0.08, 0.26, 0.17), (0.105, y, SEAT_TOP + 0.74), fabric, rot=(0, tilt, 0), bevel=0.03))
        # seat belt: B-pillar anchor -> across -> inboard buckle
        sgn = 1 if y > 0 else -1
        a, b_, c = (0.07, y + sgn * 0.27, 1.42), (0.16, y + sgn * 0.20, 1.10), (0.30, y - sgn * 0.21, SEAT_TOP + 0.02)
        o.append(C.tube_between(f"{name}_belt1{y}", a, (a[0] + 0.01, a[1], 0.80), 0.008, M["machine_dark"], verts=8))
        o.append(C.box(f"{name}_buckle{y}", (0.05, 0.03, 0.07), c, M["black_plastic"], bevel=0.005))
        o.append(C.box(f"{name}_beltanchor{y}", (0.03, 0.02, 0.05), a, M["chrome"]))
    # door trims, armrests, handles, speakers
    for s in (-1, 1):
        yy = s * 0.588
        tr.append(C.box(f"{name}_doortrim{s}", (0.62, 0.02, 0.44), (0.40, yy, 0.80), trim, bevel=0.01))
        tr.append(C.box(f"{name}_doortrimtop{s}", (0.62, 0.035, 0.05), (0.40, yy - s * 0.01, 1.04), trim_lt, bevel=0.01))
        tr.append(C.box(f"{name}_armrest{s}", (0.30, 0.06, 0.04), (0.33, yy - s * 0.035, 0.90), trim_lt, bevel=0.01))
        tr.append(C.box(f"{name}_ihandle{s}", (0.09, 0.012, 0.025), (0.56, yy - s * 0.015, 0.97), M["chrome"]))
        tr.append(C.cyl(f"{name}_speaker{s}", 0.055, 0.008, (0.55, yy - s * 0.012, 0.66), M["machine_dark"], rot=(math.pi / 2, 0, 0), verts=24))
    # headliner, dome light, rear-wall trim, mirror, sun visors
    tr.append(C.box(name + "_headliner", (0.52, 0.94, 0.012), (0.30, 0, 1.795), C.mat("headliner", (0.55, 0.55, 0.53), rough=0.9)))
    tr.append(C.box(name + "_rearwall", (0.012, 1.10, 1.20), (0.058, 0, 1.08), trim_lt))
    o.append(C.box(name + "_mirror", (0.02, 0.22, 0.06), (0.585, 0, 1.64), M["black_plastic"], bevel=0.01))
    o.append(C.box(name + "_mirrorglass", (0.003, 0.20, 0.045), (0.574, 0, 1.64), M["chrome"]))
    o.append(C.tube_between(name + "_mirrorstalk", (0.59, 0, 1.67), (0.56, 0, 1.75), 0.008, M["black_plastic"]))
    for y in (-0.27, 0.27):
        o.append(C.box(f"{name}_visor{y}", (0.15, 0.38, 0.014), (0.53, y, 1.745), trim_lt, rot=(0, math.radians(30), 0), bevel=0.005))
    j = C.join(o, name + "_mesh")
    j.parent = parent
    jt = C.join(tr, name + "_trim")
    jt.parent = parent
    out["trim"] = jt
    dome = C.box(name + "_dome", (0.10, 0.06, 0.008), (0.30, 0, 1.786), C.mat("dome_led", (1, 0.95, 0.85), emit=(1.0, 0.92, 0.80), emit_str=6), parent=parent)
    # steering wheel: rim (torus), 3 spokes, hub with badge, column into the dash
    sw = C.empty(name + "_steer", WHEEL_C, rot=(0, -(math.pi / 2 - WHEEL_TILT), 0), parent=parent, size=0.1)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.175, minor_radius=0.016, major_segments=64, minor_segments=12)
    rim = bpy.context.active_object; rim.name = name + "_rim"
    for c in list(rim.users_collection):
        c.objects.unlink(rim)
    C.link(rim); rim.data.materials.append(C.mat("steering_leather", (0.03, 0.03, 0.03), rough=0.55))
    for pz in rim.data.polygons:
        pz.use_smooth = True
    spin = C.empty(name + "_steerspin", (0, 0, 0), parent=sw, size=0.08)   # turns about the column axis (local Z)
    rim.parent = spin
    C.cyl(name + "_hub", 0.055, 0.04, (0, 0, 0.01), M["black_plastic"], parent=spin, verts=32)
    for k, a in enumerate((90, 210, 330)):
        a = math.radians(a)
        sp = C.box(f"{name}_spoke{k}", (0.13, 0.035, 0.014), (0.11 * math.cos(a), 0.11 * math.sin(a), 0.0), M["black_plastic"], rot=(0, 0, a), parent=spin)
    C.cyl(name + "_badge", 0.025, 0.006, (0, 0, 0.032), C.mat("kp_orange_badge", (0.95, 0.42, 0.04), rough=0.3, metal=0.5), parent=spin, verts=24)
    col = C.tube_between(name + "_column", (0.68, DRIVER_Y, 0.99), WHEEL_C, 0.028, M["black_plastic"])
    col.parent = parent
    # screens (image planes, emissive): instrument cluster + centre touchscreen (3 states)
    cl = C.plane(name + "_cluster", (0.27, 0.095), (0.623, DRIVER_Y, 1.065),
                 C.mat_image("cluster_screen", "cluster.png", rough=0.2, emit=1.6), rot=(math.radians(90 - 12), 0, -math.pi / 2), parent=parent)
    out["cluster"] = cl
    C.box(name + "_tsbezel", (0.02, 0.33, 0.21), (0.668, 0.0, 1.14), M["black_plastic"], rot=(0, math.radians(14), 0), parent=parent, bevel=0.008)
    scr = []
    for k in range(3):
        sc_ = C.plane(f"{name}_touch{k}", (0.305, 0.187), (0.655, 0.0, 1.143),
                      C.mat_image(f"touch_screen{k}", f"syscheck_{k}.png", rough=0.2, emit=1.4), rot=(math.radians(90 - 14), 0, -math.pi / 2), parent=parent)
        scr.append(sc_)
    out["touch"] = scr
    out["steer"] = sw
    out["spin"] = spin
    out["dome"] = dome
    out["mesh"] = j
    return out


def xray_extras(name, M, parent):
    """Extra drivetrain detail that only matters when the body is seen through (X-ray shot):
    motor inverter, 12 V battery, LV wiring harness, brake lines, charge port, cargo-floor rails."""
    o = []
    inv = C.mat("inverter_alu", (0.70, 0.71, 0.72), metal=1.0, rough=0.3)
    o.append(C.box(name + "_inverter", (0.30, 0.34, 0.12), (AXLE_R + 0.42, 0.0, 0.47), inv, bevel=0.01))
    for k in range(6):
        o.append(C.box(f"{name}_fin{k}", (0.30, 0.008, 0.03), (AXLE_R + 0.42, -0.14 + k * 0.056, 0.545), inv))
    o.append(C.box(name + "_lv12", (0.22, 0.16, 0.18), (0.92, -0.38, 0.62), M["battery_black"], bevel=0.01))
    o.append(C.box(name + "_lv12term", (0.03, 0.03, 0.02), (0.98, -0.42, 0.72), M["safety_red"]))
    o.append(C.box(name + "_obc", (0.28, 0.22, 0.10), (-0.70, 0.30, 0.47), inv, bevel=0.01))
    o.append(C.cyl(name + "_chgport", 0.05, 0.03, (-0.55, 0.615, 0.85), M["black_plastic"], rot=(math.pi / 2, 0, 0)))
    # HV cable inverter -> motor; LV harness along the left rail to the dash; brake lines
    o.append(C.tube_between(name + "_hvinv", (AXLE_R + 0.42, 0.10, 0.42), (AXLE_R + 0.10, 0.10, WHEEL_R + 0.06), 0.013, M["orange_hv"], verts=8))
    o.append(C.tube_between(name + "_hvobc", (-0.70, 0.30, 0.42), (-0.60, 0.05, 0.40), 0.011, M["orange_hv"], verts=8))
    harness = C.mat("lv_harness", (0.02, 0.02, 0.02), rough=0.6)
    pts = [(-1.20, 0.36, 0.47), (-0.40, 0.36, 0.47), (0.40, 0.36, 0.47), (0.80, 0.30, 0.62), (0.80, 0.10, 0.92)]
    for k in range(len(pts) - 1):
        o.append(C.tube_between(f"{name}_lvh{k}", pts[k], pts[k + 1], 0.011, harness, verts=8))
    tape = C.mat("harness_tape_blue", (0.05, 0.20, 0.60), rough=0.5)
    for k in range(len(pts) - 1):
        o.append(C.tube_between(f"{name}_lvt{k}", pts[k], pts[k + 1], 0.0055, tape, verts=6))
    for s in (-1, 1):
        o.append(C.tube_between(f"{name}_bl{s}", (0.95, -0.38, 0.70), (AXLE_F, s * (TRACK_Y - 0.10), WHEEL_R + 0.10), 0.004, M["copper"], verts=6))
        o.append(C.tube_between(f"{name}_blr{s}", (0.95, -0.36, 0.48), (AXLE_R, s * (TRACK_Y - 0.10), WHEEL_R + 0.08), 0.004, M["copper"], verts=6))
    for y in (-0.45, 0.0, 0.45):
        o.append(C.box(f"{name}_cargorail{y}", (1.36, 0.04, 0.012), (-0.715, y, 0.726), M["steel"]))
    j = C.join(o, name + "_xray")
    j.parent = parent
    return j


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
    m = M["raw_steel"]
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


def build_vehicle(name, stage="boxvan", paint="sand", loc=(0, 0, 0), rot_z=0.0, M=None, lights_on=False, open_cab=False):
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
        cb = cab_shell(name + "_cab", M, pm, open_cab=open_cab)
        cb.parent = cab_e
        if open_cab:
            out["interior"] = cab_interior(name + "_int", M, cab_e)
            out["xray"] = xray_extras(name + "_xx", M, root)
        bp = front_bumper(name + "_bumper", M, pm)
        bp.parent = cab_e
        cab_details(name + "_cabx", M, cab_e)
        # bumper emblem (Ø 7 cm 3D badge), front facing +X
        from .factory import logo_disc
        lg = logo_disc(M, name + "_badge", (1.262, 0, 0.86), 0.055, facing=1, axis="X")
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
        box_details(name + "_boxx", M, bx_e)
        out["box"] = bx_e
    return out
