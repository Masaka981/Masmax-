"""Shared helpers: procedural materials, primitive builders, collections, animation utilities."""
import bpy, bmesh, math, os
from mathutils import Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(ROOT, "blender", "textures")

# ---------------------------------------------------------------- collections

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


_active = [None]


def set_coll(c):
    _active[0] = c


def link(ob, c=None):
    c = c or _active[0] or bpy.context.scene.collection
    for uc in list(ob.users_collection):
        uc.objects.unlink(ob)
    c.objects.link(ob)
    return ob

# ---------------------------------------------------------------- materials

_mats = {}


def _nodes(m):
    m.use_nodes = True
    nt = m.node_tree
    return nt, nt.nodes, nt.links, nt.nodes["Principled BSDF"]


def mat(name, color=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, emit=None, emit_str=0.0, alpha=1.0,
        transmission=0.0, coat=0.0, ior=1.45):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    nt, n, l, p = _nodes(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["IOR"].default_value = ior
    if transmission:
        p.inputs["Transmission Weight"].default_value = transmission
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.05
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = emit_str
    if alpha < 1:
        p.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*color, 1)
    _mats[name] = m
    return m


def _noise_mix(m, c1, c2, scale=5.0, detail=6.0, bump=0.0, rough_var=None, vor=False):
    nt, n, l, p = _nodes(m)
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1); ramp.color_ramp.elements[1].color = (*c2, 1)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.65
    l.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], p.inputs["Base Color"])
    if rough_var:
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rough_var
        l.new(nz.outputs["Fac"], mr.inputs["Value"]); l.new(mr.outputs["Result"], p.inputs["Roughness"])
    if bump:
        b = n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump
        nz2 = n.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = scale * 20
        l.new(tc.outputs["Object"], nz2.inputs["Vector"])
        l.new(nz2.outputs["Fac"], b.inputs["Height"]); l.new(b.outputs["Normal"], p.inputs["Normal"])
    return nt, n, l, p, tc


def mat_concrete_floor():
    """Power-floated concrete with saw-cut joint grid every 1.5 m (as in F1/F3)."""
    if "floor_concrete" in _mats:
        return _mats["floor_concrete"]
    m = bpy.data.materials.new("floor_concrete")
    nt, n, l, p, tc = _noise_mix(m, (0.30, 0.30, 0.29), (0.45, 0.45, 0.43), scale=0.6, rough_var=(0.25, 0.6), bump=0.05)
    # joint grid: brick texture with thin mortar, mapped in world space
    br = n.new("ShaderNodeTexBrick")
    br.offset = 0.0; br.squash = 1.0
    br.inputs["Scale"].default_value = 1 / 1.5 / 2  # brick size = 1/scale; brick width/height inputs
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 0.5
    br.inputs["Mortar Size"].default_value = 0.006
    br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (1, 1, 1, 1)
    br.inputs["Mortar"].default_value = (0, 0, 0, 1)
    geo = n.new("ShaderNodeNewGeometry")
    l.new(geo.outputs["Position"], br.inputs["Vector"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.75
    old = p.inputs["Base Color"].links[0].from_socket
    l.new(old, mix.inputs["A"]); l.new(br.outputs["Color"], mix.inputs["B"])
    l.new(mix.outputs["Result"], p.inputs["Base Color"])
    # large scale wear/dirt
    nz3 = n.new("ShaderNodeTexNoise"); nz3.inputs["Scale"].default_value = 0.08
    l.new(geo.outputs["Position"], nz3.inputs["Vector"])
    mix2 = n.new("ShaderNodeMix"); mix2.data_type = "RGBA"; mix2.blend_type = "MULTIPLY"
    mix2.inputs["Factor"].default_value = 0.5
    l.new(mix.outputs["Result"], mix2.inputs["A"]); l.new(nz3.outputs["Color"], mix2.inputs["B"])
    l.new(mix2.outputs["Result"], p.inputs["Base Color"])
    _mats["floor_concrete"] = m
    return m


def mat_ground():
    """Savanna ground seen from the air: dry golden grass and green grass in broad soft drifts, sparse
    laterite patches, fine tonal breakup, and haze with distance."""
    if "ground_mix" in _mats:
        return _mats["ground_mix"]
    m = bpy.data.materials.new("ground_mix")
    nt, n, l, p = _nodes(m)
    geo = n.new("ShaderNodeNewGeometry")
    def noise(scale, detail=6, rough=0.55, distort=0.0):
        t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail
        t.inputs["Roughness"].default_value = rough; t.inputs["Distortion"].default_value = distort
        l.new(geo.outputs["Position"], t.inputs["Vector"])
        return t.outputs["Fac"]
    def ramp(fac, c1, c2, p1=0.35, p2=0.65):
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
        r.color_ramp.elements[0].position = p1; r.color_ramp.elements[1].position = p2
        l.new(fac, r.inputs["Fac"])
        return r.outputs["Color"]
    def mixc(fac, a, b):
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"
        l.new(fac, mx.inputs["Factor"]); l.new(a, mx.inputs["A"]); l.new(b, mx.inputs["B"])
        return mx.outputs["Result"]
    fine = noise(0.35, 8, 0.6)
    dry = ramp(fine, (0.30, 0.27, 0.12), (0.40, 0.35, 0.17))
    green = ramp(fine, (0.08, 0.15, 0.035), (0.17, 0.25, 0.07))
    soil = ramp(fine, (0.34, 0.16, 0.07), (0.46, 0.25, 0.12))
    drift = n.new("ShaderNodeMapRange"); drift.inputs["From Min"].default_value = 0.38; drift.inputs["From Max"].default_value = 0.62
    l.new(noise(0.006, 10, 0.6, 0.6), drift.inputs["Value"])
    veg = mixc(drift.outputs["Result"], dry, green)
    patch = n.new("ShaderNodeMapRange"); patch.inputs["From Min"].default_value = 0.64; patch.inputs["From Max"].default_value = 0.72
    l.new(noise(0.02, 8, 0.65, 0.4), patch.inputs["Value"])
    col = mixc(patch.outputs["Result"], veg, soil)
    # medium-scale brightness breakup (bush clumps, shadows of shrubs)
    br = n.new("ShaderNodeMapRange"); br.inputs["To Min"].default_value = 0.72; br.inputs["To Max"].default_value = 1.12
    l.new(noise(0.09, 6, 0.7), br.inputs["Value"])
    mul = n.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    l.new(col, mul.inputs["A"])
    cc = n.new("ShaderNodeCombineColor"); l.new(br.outputs["Result"], cc.inputs[0]); l.new(br.outputs["Result"], cc.inputs[1]); l.new(br.outputs["Result"], cc.inputs[2])
    l.new(cc.outputs[0], mul.inputs["B"])
    camd = n.new("ShaderNodeCameraData")
    far = n.new("ShaderNodeMapRange"); far.inputs["From Min"].default_value = 600; far.inputs["From Max"].default_value = 9000
    far.inputs["To Max"].default_value = 0.85
    l.new(camd.outputs["View Distance"], far.inputs["Value"])
    haze = n.new("ShaderNodeMix"); haze.data_type = "RGBA"
    haze.inputs["B"].default_value = (0.62, 0.60, 0.58, 1)
    l.new(far.outputs["Result"], haze.inputs["Factor"]); l.new(mul.outputs["Result"], haze.inputs["A"])
    l.new(haze.outputs["Result"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.92
    b = n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.3
    l.new(fine, b.inputs["Height"]); l.new(b.outputs["Normal"], p.inputs["Normal"])
    _mats["ground_mix"] = m
    return m


def mat_noise(name, c1, c2, scale=5, rough=(0.4, 0.7), bump=0.1, metal=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    nt, n, l, p, tc = _noise_mix(m, c1, c2, scale=scale, rough_var=rough, bump=bump)
    p.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*c1, 1)
    _mats[name] = m
    return m


def mat_image(name, fname, rough=0.4, metal=0.0, emit=0.0, alpha_from_image=False, chrome_logo=False):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    nt, n, l, p = _nodes(m)
    img = bpy.data.images.load(os.path.join(TEX, fname), check_existing=True)
    t = n.new("ShaderNodeTexImage"); t.image = img; t.extension = "CLIP"
    l.new(t.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        l.new(t.outputs["Color"], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = emit
    if alpha_from_image:
        l.new(t.outputs["Alpha"], p.inputs["Alpha"])
    if chrome_logo:
        # bright pixels of the emblem photo -> polished chrome; dark -> black enamel
        sep = n.new("ShaderNodeRGBToBW"); l.new(t.outputs["Color"], sep.inputs["Color"])
        mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.08; mr.inputs["From Max"].default_value = 0.4
        l.new(sep.outputs["Val"], mr.inputs["Value"]); l.new(mr.outputs["Result"], p.inputs["Metallic"])
        p.inputs["Roughness"].default_value = 0.08
        p.inputs["Coat Weight"].default_value = 1.0
        l.new(t.outputs["Alpha"], p.inputs["Alpha"])
    _mats[name] = m
    return m


def mat_wire_fence(name="fence_mesh", color=(0.95, 0.75, 0.05)):
    """Welded-mesh safety fence panel: procedural square grid as alpha cut-out."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    nt, n, l, p = _nodes(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = 0.5
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick"); br.offset = 0; br.squash = 1
    br.inputs["Scale"].default_value = 8; br.inputs["Mortar Size"].default_value = 0.035
    br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.5
    br.inputs["Color1"].default_value = (0, 0, 0, 1); br.inputs["Color2"].default_value = (0, 0, 0, 1)
    br.inputs["Mortar"].default_value = (1, 1, 1, 1)
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    l.new(br.outputs["Fac"], p.inputs["Alpha"])
    _mats[name] = m
    return m


def mat_spark():
    return mat("spark", (1, 0.6, 0.2), emit=(1.0, 0.55, 0.15), emit_str=60)


def M():
    """Library of standard materials used everywhere (call once)."""
    return dict(
        white_wall=mat_noise("white_wall", (0.78, 0.78, 0.76), (0.86, 0.86, 0.84), scale=3, rough=(0.75, 0.9), bump=0.15),
        dado=mat("dado_grey_green", (0.36, 0.42, 0.38), rough=0.6),
        window_frame=mat("window_frame_white", (0.85, 0.85, 0.85), rough=0.35),
        glass=mat("glass_green", (0.75, 0.9, 0.8), rough=0.02, transmission=1.0, ior=1.5),
        glass_dark=mat("glass_tinted", (0.05, 0.07, 0.08), rough=0.03, metal=0.0, coat=1.0),
        steel=mat("steel", (0.55, 0.56, 0.58), metal=1.0, rough=0.35),
        steel_dark=mat("steel_dark_painted", (0.10, 0.11, 0.12), rough=0.5),
        galv=mat_noise("galvanised", (0.55, 0.57, 0.58), (0.70, 0.72, 0.73), scale=8, rough=(0.25, 0.45), bump=0.0, metal=1.0),
        roof_sheet=mat("roof_sheet_grey", (0.45, 0.47, 0.48), metal=0.8, rough=0.45),
        chrome=mat("chrome", (0.9, 0.9, 0.9), metal=1.0, rough=0.05),
        copper=mat("copper", (0.80, 0.42, 0.24), metal=1.0, rough=0.3),
        alloy=mat("alloy_wheel", (0.62, 0.63, 0.65), metal=1.0, rough=0.22),
        rubber=mat("rubber", (0.025, 0.025, 0.025), rough=0.85),
        black_plastic=mat("black_plastic", (0.02, 0.02, 0.022), rough=0.45),
        sand_paint=mat("kp_sand_paint", (0.55, 0.50, 0.38), rough=0.25, coat=0.6),
        primer=mat("primer_grey", (0.42, 0.42, 0.40), rough=0.7),
        green_paint=mat("kp_green_paint", (0.12, 0.45, 0.08), rough=0.25, coat=0.6),
        yellow_primer=mat_noise("yellow_primer", (0.62, 0.50, 0.18), (0.55, 0.42, 0.15), scale=6, rough=(0.5, 0.75), bump=0.05),
        # unpainted structural steel (frames, cab cages, tube stock): neutral silver-grey mill finish, no primer tint
        raw_steel=mat_noise("raw_steel", (0.47, 0.48, 0.50), (0.34, 0.35, 0.37), scale=11, rough=(0.30, 0.52), bump=0.025, metal=0.92),
        chassis_black=mat("chassis_black", (0.03, 0.03, 0.03), rough=0.4, coat=0.3),
        orange_hv=mat("orange_hv_cable", (0.9, 0.3, 0.02), rough=0.4),
        orange_stripe=mat("orange_stripe", (0.95, 0.42, 0.04), rough=0.4),
        amber=mat("amber_lens", (1.0, 0.45, 0.0), rough=0.05, emit=(1, 0.4, 0), emit_str=0.5),
        lamp=mat("headlamp_lens", (0.95, 0.95, 0.95), rough=0.02, metal=0.6),
        lamp_on=mat("headlamp_on", (1, 1, 1), emit=(1.0, 0.95, 0.85), emit_str=25),
        red_lens=mat("red_lens", (0.6, 0.0, 0.0), rough=0.05, emit=(1, 0, 0), emit_str=0.3),
        machine_grey=mat("machine_grey_white", (0.72, 0.73, 0.72), rough=0.35),
        machine_blue=mat("machine_blue", (0.05, 0.18, 0.40), rough=0.35),
        machine_dark=mat("machine_dark", (0.12, 0.13, 0.14), rough=0.4),
        safety_yellow=mat("safety_yellow", (0.95, 0.70, 0.02), rough=0.4),
        safety_red=mat("safety_red", (0.70, 0.04, 0.03), rough=0.4),
        floor_line=mat("floor_line_yellow", (0.95, 0.72, 0.05), rough=0.5),
        floor_line_white=mat("floor_line_white", (0.85, 0.85, 0.85), rough=0.5),
        wood=mat_noise("wood_pallet", (0.45, 0.32, 0.18), (0.55, 0.40, 0.24), scale=12, rough=(0.6, 0.8)),
        orange_box=mat("toolbox_orange", (0.95, 0.35, 0.03), rough=0.4),
        red_machine=mat("press_red", (0.55, 0.04, 0.03), rough=0.45),
        battery_black=mat("battery_case", (0.04, 0.045, 0.05), rough=0.35),
        screen=mat("hmi_screen", (0.1, 0.3, 0.5), emit=(0.2, 0.55, 0.9), emit_str=3.0),
        screen_green=mat("screen_green", (0.1, 0.5, 0.2), emit=(0.2, 0.9, 0.35), emit_str=4.0),
        led=mat("led_panel", (1, 1, 1), emit=(1.0, 0.97, 0.92), emit_str=20),
        grp_blue=mat("grp_light_blue", (0.30, 0.65, 0.78), rough=0.3),
        laterite=mat_noise("laterite", (0.42, 0.18, 0.08), (0.55, 0.30, 0.15), scale=0.15, rough=(0.8, 0.95), bump=0.2),
        asphalt=mat_noise("asphalt", (0.06, 0.06, 0.06), (0.12, 0.12, 0.11), scale=3, rough=(0.7, 0.9), bump=0.1),
        grass=mat_noise("grass", (0.10, 0.22, 0.04), (0.22, 0.32, 0.08), scale=0.3, rough=(0.8, 0.95), bump=0.2),
        leaves=mat_noise("leaves", (0.04, 0.16, 0.03), (0.12, 0.30, 0.05), scale=4, rough=(0.5, 0.8), bump=0.4),
        bark=mat_noise("bark", (0.16, 0.12, 0.08), (0.25, 0.20, 0.14), scale=10, rough=(0.8, 0.95), bump=0.3),
        cloth_navy=mat_noise("cloth_navy", (0.03, 0.05, 0.12), (0.05, 0.08, 0.16), scale=40, rough=(0.8, 0.95), bump=0.05),
        cloth_lblue=mat_noise("cloth_lightblue", (0.45, 0.58, 0.70), (0.52, 0.64, 0.76), scale=40, rough=(0.8, 0.95), bump=0.05),
        cloth_white=mat_noise("cloth_white", (0.80, 0.80, 0.80), (0.88, 0.88, 0.88), scale=40, rough=(0.8, 0.95), bump=0.05),
        cloth_black=mat_noise("cloth_black", (0.02, 0.02, 0.022), (0.04, 0.04, 0.045), scale=40, rough=(0.8, 0.95), bump=0.05),
        cloth_leather=mat_noise("leather_brown", (0.18, 0.10, 0.05), (0.25, 0.15, 0.08), scale=20, rough=(0.6, 0.8), bump=0.1),
        hiviz=mat("hiviz_yellow", (0.85, 0.95, 0.05), rough=0.6),
        reflect=mat("reflective_tape", (0.8, 0.8, 0.8), metal=0.6, rough=0.3),
        helmet_white=mat("helmet_white", (0.85, 0.85, 0.83), rough=0.25),
        helmet_yellow=mat("helmet_yellow", (0.95, 0.70, 0.02), rough=0.25),
        helmet_blue=mat("helmet_blue", (0.05, 0.25, 0.65), rough=0.25),
        boot=mat("boot_black", (0.03, 0.025, 0.02), rough=0.5),
        glove=mat("glove_grey", (0.35, 0.35, 0.33), rough=0.8),
        fence=mat_wire_fence(),
        weld_curtain=mat("weld_curtain", (0.6, 0.15, 0.02), rough=0.3, transmission=0.6, alpha=0.85),
        paper=mat("paper", (0.9, 0.9, 0.88), rough=0.8),
        spark=mat_spark(),
    )


SKIN_TONES = [(0.16, 0.08, 0.045), (0.22, 0.12, 0.07), (0.12, 0.06, 0.035), (0.19, 0.10, 0.06), (0.26, 0.15, 0.09)]


def skin_mat(i):
    name = f"skin_{i}"
    if name in _mats:
        return _mats[name]
    c = SKIN_TONES[i % len(SKIN_TONES)]
    m = mat(name, c, rough=0.45)
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Subsurface Weight"].default_value = 0.15
    p.inputs["Subsurface Radius"].default_value = (0.9, 0.4, 0.25)
    p.inputs["Subsurface Scale"].default_value = 0.01
    p.inputs["Coat Weight"].default_value = 0.15
    p.inputs["Coat Roughness"].default_value = 0.35
    return m

# ---------------------------------------------------------------- mesh builders


def _finish(ob, m=None, bevel=0.0, smooth=False, segs=2):
    if m is not None:
        ob.data.materials.append(m)
    if bevel:
        b = ob.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = segs; b.limit_method = "ANGLE"
        b.harden_normals = False
    if smooth:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    link(ob)
    return ob


def box(name, size, loc=(0, 0, 0), m=None, rot=(0, 0, 0), bevel=0.0, parent=None, origin="center"):
    """size = (x, y, z); origin 'center' or 'bottom' (z origin at bottom face)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    oz = sz / 2 if origin == "bottom" else 0
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz + oz))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    return _finish(ob, m, bevel)


def cyl(name, r, depth, loc=(0, 0, 0), m=None, rot=(0, 0, 0), verts=24, bevel=0.0, parent=None, smooth=True, r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    _finish(ob, m, bevel, smooth=False)
    if smooth:
        for poly in ob.data.polygons:  # smooth the sides, keep the caps flat
            poly.use_smooth = abs(poly.normal.z) < 0.5
    return ob


def sphere(name, r, loc=(0, 0, 0), m=None, scale=(1, 1, 1), parent=None, segs=24, rings=12):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.scale = scale
    if parent:
        ob.parent = parent
    _finish(ob, m, smooth=True)
    return ob


def _autosmooth(ob, angle=35):
    try:
        mod = ob.modifiers.new("smooth", "SMOOTH_BY_ANGLE")
    except Exception:
        return
    # Geometry-nodes based modifier may not exist in bpy module; ignore failures.


def tube_between(name, a, b, r, m=None, parent=None, verts=12, square=False):
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    if square:
        ob = box(name, (r * 2, r * 2, L), m=m, parent=parent)
    else:
        ob = cyl(name, r, L, m=m, parent=parent, verts=verts)
    ob.location = (a + b) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return ob


def poly_extrude(name, profile, width, m=None, loc=(0, 0, 0), parent=None, axis="Y", taper_top=None, bevel=0.0):
    """Extrude a 2D profile [(x,z),...] (counter-clockwise) symmetrically along Y by width.
    taper_top: (z_threshold, width_at_top) narrows vertices above z_threshold (cab tumblehome)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = len(profile)
    vs = []
    for side in (-1, 1):
        row = []
        for (x, z) in profile:
            w = width / 2
            if taper_top and z > taper_top[0]:
                zt0, wt, zt1 = taper_top
                t = min(1.0, (z - zt0) / max(1e-6, zt1 - zt0))
                w = (width / 2) * (1 - t) + (wt / 2) * t
            row.append(bm.verts.new((x, side * w, z)))
        vs.append(row)
    bm.faces.new(list(reversed(vs[0])))
    bm.faces.new(vs[1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vs[0][i], vs[0][j], vs[1][j], vs[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    if parent:
        ob.parent = parent
    return _finish(ob, m, bevel)


def plane(name, size, loc=(0, 0, 0), m=None, rot=(0, 0, 0), parent=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    sx, sy = size
    vs = [bm.verts.new((x * sx / 2, y * sy / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    return _finish(ob, m)


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, size=0.2):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = size
    if len(loc) == 2:
        loc = (loc[0], loc[1], 0.0)
    ob.location = loc; ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    link(ob)
    return ob


def text_obj(name, body, size, loc, rot=(math.pi / 2, 0, 0), m=None, extrude=0.01, font_path=None, align="CENTER", parent=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = "CENTER"
    if font_path:
        cu.font = bpy.data.fonts.load(font_path, check_existing=True)
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc; ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    if m:
        cu.materials.append(m)
    link(ob)
    return ob


def join(objs, name):
    """Join mesh objects (applying modifiers first) into one object to keep the scene light."""
    objs = [o for o in objs if o and o.type == "MESH"]
    if not objs:
        return None
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in objs:
        eo = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(eo)
        me.transform(o.matrix_world)
        # remap material indices
        idx_map = {}
        for i, s in enumerate(o.material_slots):
            if s.material not in mats:
                mats.append(s.material)
            idx_map[i] = mats.index(s.material)
        for p in me.polygons:
            p.material_index = idx_map.get(p.material_index, 0)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    c = objs[0].users_collection[0] if objs[0].users_collection else None
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    link(ob, c)
    return ob

# ---------------------------------------------------------------- animation helpers


def key(ob, path, frame, value, index=-1, interp=None):
    if value is not None:
        if index >= 0:
            getattr(ob, path)[index] = value
        else:
            setattr(ob, path, value)
    ob.keyframe_insert(data_path=path, frame=frame, index=index)
    if interp:
        set_interp(ob, interp)


def set_interp(ob, interp="BEZIER"):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        for k in fc.keyframe_points:
            k.interpolation = interp


def _fcurves(action):
    # Blender 4.4+/5.x layered actions
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def fcurves(ob):
    ad = ob.animation_data
    return _fcurves(ad.action) if ad and ad.action else []


def cyclic(ob):
    for fc in fcurves(ob):
        fc.modifiers.new("CYCLES")


def noise_mod(ob, path, index, strength, scale):
    for fc in fcurves(ob):
        if fc.data_path == path and fc.array_index == index:
            mo = fc.modifiers.new("NOISE"); mo.strength = strength; mo.scale = scale
            return mo


def hooked_cable(name, anchors, radius, m=None, order=3, res=6, bevel_res=3):
    """Flexible cable / hose: a NURBS curve through 'anchors' [(parent object or None, point)], where a
    point with a parent is given in that object's local space and follows it (hook modifier), and a
    point without one is fixed in world space. Used for torch cables, paint and air hoses."""
    bpy.context.view_layer.update()
    pts = []
    for par, p in anchors:
        pts.append((par.matrix_world @ Vector(p)) if par is not None else Vector(p))
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.resolution_u = res
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, q in enumerate(pts):
        sp.points[i].co = (q.x, q.y, q.z, 1.0)
    sp.order_u = min(order, len(pts))
    sp.use_endpoint_u = True
    ob = bpy.data.objects.new(name, cu)
    link(ob)
    if m is not None:
        cu.materials.append(m)
    for i, ((par, p), q) in enumerate(zip(anchors, pts)):
        if par is None:
            continue
        e = empty(f"{name}_hook{i}", tuple(p), parent=par, size=0.02)
        bpy.context.view_layer.update()
        hm = ob.modifiers.new(f"hook{i}", "HOOK")
        hm.object = e
        hm.vertex_indices_set([i])
        hm.matrix_inverse = e.matrix_world.inverted()
        hm.strength = 1.0
    return ob
