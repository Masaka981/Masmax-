"""Realistic worker bodies: the CC0 MakeHuman base mesh (African male/female shapes), fitted to the
film's joint rig by scripts/make_humans.py and skinned to an armature that follows the joint empties.

The joint empties stay the animation interface (poses, walk cycles, arm IK); each person gets an
armature whose bones copy those empties, so all existing animation drives the new bodies unchanged.
"""
import os, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from . import common as C

_ASSET = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "blender", "assets")
RIG = json.load(open(os.path.join(_ASSET, "human_rig.json")))
SKIN, TOP, SLEEVE, LEGS, HAND, BOOT, HAIR, SCLERA, IRIS, VEST, STRIPE, LIPS = range(12)
FINGERS = ["thumb", "index", "middle", "ring", "pinky"]
MAIN_BONES = ["pelvis", "chest", "neck", "head", "shL", "elL", "handL", "shR", "elR", "handR",
              "hipL", "kneeL", "ankleL", "hipR", "kneeR", "ankleR"]
_TPL = {}


def shoulder_y(gender="male"):
    return RIG["sh_y_female"] if gender == "female" and "sh_y_female" in RIG else RIG["sh_y"]


def joint_layout(gender="male"):
    """Joint positions in the person's root frame (h = 1), for people.person()."""
    R = dict(RIG); R["sh_y"] = shoulder_y(gender)
    pz = R["pelvis_z"]
    heads = {"pelvis": (0, 0, pz), "chest": (0, 0, pz), "neck": (0, 0, pz + R["neck_dz"]),
             "head": (0, 0, pz + R["neck_dz"] + R["head_dz"])}
    for side, s in (("L", 1), ("R", -1)):
        shz = pz + R["sh_dz"]
        heads["sh" + side] = (0, s * R["sh_y"], shz)
        heads["el" + side] = (0, s * R["sh_y"], shz - R["L_up"])
        heads["hand" + side] = (0, s * R["sh_y"], shz - R["L_up"] - R["L_fore"])
        hz = pz + R["hip_dz"]
        heads["hip" + side] = (0, s * R["hip_y"], hz)
        heads["knee" + side] = (0, s * R["hip_y"], hz - R["L_thigh"])
        heads["ankle" + side] = (0, s * R["hip_y"], hz - R["L_thigh"] - R["L_shin"])
    return heads


def _bone_dir(b):
    if b.startswith(("sh", "el", "hand", "hip", "knee")):
        return Vector((0, 0, -1))
    if b.startswith("ankle"):
        return Vector((1, 0, -0.35)).normalized()
    return Vector((0, 0, 1))


def template(gender):
    """Shared body mesh + armature data (rest pose of the film rig) for one body type."""
    if gender in _TPL:
        return _TPL[gender]
    d = np.load(os.path.join(_ASSET, f"human_{gender}.npz"))
    verts, loops, counts = d["verts"], d["loops"], d["counts"]
    faces, k = [], 0
    for c in counts:
        faces.append(loops[k:k + c].tolist()); k += c
    me = bpy.data.meshes.new(f"HUMAN_{gender}")
    me.from_pydata(verts.tolist(), [], faces)
    me.polygons.foreach_set("material_index", d["mat"].astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    for i in range(12):
        me.materials.append(None)
    me.update()
    groups = [str(g) for g in d["groups"]]
    W = d["weights"]
    holder = bpy.data.objects.new(f"HUMAN_{gender}_weights", me)
    for gi, g in enumerate(groups):
        vg = holder.vertex_groups.new(name=g)
        idx = np.nonzero(W[:, gi] > 0.002)[0]
        q = np.round(W[idx, gi], 3)
        for w in np.unique(q):
            vg.add(idx[q == w].tolist(), float(w), "REPLACE")
    heads = joint_layout(gender)
    fingers = json.loads(str(d["fingers"]))
    ad = bpy.data.armatures.new(f"HUMAN_{gender}_rig")
    tmp = bpy.data.objects.new("_tmp_rig", ad)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.object.mode_set(mode="EDIT")
    for b in MAIN_BONES:
        eb = ad.edit_bones.new(b)
        h = Vector(heads[b])
        eb.head = h
        eb.tail = h + _bone_dir(b) * 0.12
        eb.align_roll(Vector((1, 0, 0)) if abs(_bone_dir(b).x) < 0.5 else Vector((0, 0, 1)))
    for b, fd in fingers.items():
        eb = ad.edit_bones.new(b)
        eb.head = Vector(fd["head"]); eb.tail = Vector(fd["tail"])
        eb.align_roll(Vector(fd["z"]))
    for b, fd in fingers.items():
        ad.edit_bones[b].parent = ad.edit_bones[fd["parent"]]
    bpy.ops.object.mode_set(mode="OBJECT")
    rest = {b: ad.bones[b].matrix_local.copy() for b in MAIN_BONES}
    bpy.context.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    dims = json.loads(str(d["dims"]))
    _TPL[gender] = dict(mesh=me, arm=ad, rest=rest, heads=heads, fingers=list(fingers), dims=dims, holder=holder)
    return _TPL[gender]


def dome(name, radii, loc, m, parent, thickness=0.006):
    """Upper half of an ellipsoid (hard-hat shell, cap crown)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    for v in bm.verts:
        v.co = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.parent = parent
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    if thickness:
        sol = ob.modifiers.new("shell", "SOLIDIFY"); sol.thickness = thickness
    C.link(ob)
    return ob


def body_mats(M):
    if "_hair" not in M:
        M["_hair"] = C.mat_noise("hair_short", (0.006, 0.005, 0.004), (0.018, 0.013, 0.010), scale=900, rough=(0.75, 0.95), bump=0.4)
        M["_sclera"] = C.mat("eye_sclera", (0.78, 0.74, 0.68), rough=0.15, coat=0.6)
        M["_iris"] = C.mat("eye_iris", (0.035, 0.018, 0.01), rough=0.1, coat=0.8)
        M["cloth_welder"] = C.mat_noise("cloth_welder", (0.05, 0.10, 0.06), (0.07, 0.13, 0.08), scale=40, rough=(0.8, 0.95), bump=0.05)
    return M


def lip_mat(skin):
    c = C.SKIN_TONES[skin % len(C.SKIN_TONES)]
    return C.mat(f"lips_{skin}", (c[0] * 0.55, c[1] * 0.42, c[2] * 0.42), rough=0.35)


def attach_body(name, J, root, gender, slots):
    """Armature that copies the joint empties + the skinned body mesh. slots: 12 materials."""
    T = template(gender)
    arm = bpy.data.objects.new(name + "_rig", T["arm"])
    arm.parent = root
    C.link(arm)
    if arm.pose is None:
        bpy.context.view_layer.update()
    for b in MAIN_BONES:
        rest = T["rest"][b]
        off = bpy.data.objects.new(f"{name}_off_{b}", None)
        off.empty_display_size = 0.02
        off.parent = J[b]
        off.matrix_parent_inverse = Matrix.Identity(4)
        # bone rest = joint rest (no rotation) @ offset; the joint sits on the bone head
        off.matrix_basis = rest.to_3x3().to_4x4()
        off.hide_render = True; off.hide_viewport = True
        C.link(off)
        c = arm.pose.bones[b].constraints.new("COPY_TRANSFORMS")
        c.target = off
    ob = bpy.data.objects.new(name + "_body", T["mesh"])
    ob.parent = arm
    C.link(ob)
    md = ob.modifiers.new("skin", "ARMATURE"); md.object = arm; md.use_deform_preserve_volume = True
    for i, m in enumerate(slots):
        ob.material_slots[i].link = "OBJECT"
        ob.material_slots[i].material = m
    J["rig"] = arm
    J["body"] = ob
    J["dims"] = T["dims"]
    return ob


def set_grip(J, side, curl=55.0, frame=None):
    """Close the fingers (degrees per joint): a hand holding a handle, a part or a tablet.
    With 'frame' the grip is keyed, so a hand can open on a tyre and close on a wrench."""
    pb = J["rig"].pose.bones
    for fn in FINGERS:
        for m in range(1, 4):
            b = pb[f"{fn}{m}{side}"]
            b.rotation_mode = "XYZ"
            k = 0.5 if fn == "thumb" else 1.0
            b.rotation_euler = (math.radians(curl * k * (0.75 if m == 1 else 1.0)), 0, 0)
            if frame is not None:
                b.keyframe_insert("rotation_euler", frame=frame)


TOP_COLORS = {"cloth_navy": (0.03, 0.05, 0.12), "cloth_lightblue": (0.45, 0.58, 0.70), "cloth_white": (0.80, 0.80, 0.80),
              "cloth_black": (0.02, 0.02, 0.022), "leather_brown": (0.18, 0.10, 0.05),
              "cloth_welder": (0.06, 0.115, 0.07)}


def vest_mat(top_m, gender):
    """Hi-viz vest over the shirt: vest edges and the two reflective stripes are cut by the rest-pose height
    (generated coordinates follow the undeformed body), so they stay straight and crisp while the body moves."""
    name = f"vest_over_{top_m.name}_{gender}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    dm = template(gender)["dims"]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; L = nt.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    zm = n.new("ShaderNodeMapRange"); zm.inputs["From Min"].default_value = 0; zm.inputs["From Max"].default_value = 1
    zm.inputs["To Min"].default_value = dm["zmin"]; zm.inputs["To Max"].default_value = dm["zmax"]
    zm.clamp = False
    L.new(sep.outputs["Z"], zm.inputs["Value"])
    z = zm.outputs["Result"]

    def band(lo, hi):
        a = n.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = lo; L.new(z, a.inputs[0])
        b = n.new("ShaderNodeMath"); b.operation = "LESS_THAN"; b.inputs[1].default_value = hi; L.new(z, b.inputs[0])
        c = n.new("ShaderNodeMath"); c.operation = "MULTIPLY"; L.new(a.outputs[0], c.inputs[0]); L.new(b.outputs[0], c.inputs[1])
        return c.outputs[0]

    def bsdf(col, rough, metal=0.0):
        p = n.new("ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        return p.outputs[0]
    top = bsdf(TOP_COLORS.get(top_m.name, (0.3, 0.3, 0.3)), 0.9)
    viz = bsdf((0.85, 0.95, 0.04), 0.7)
    tape = bsdf((0.75, 0.76, 0.78), 0.35, 0.6)
    m1 = n.new("ShaderNodeMixShader"); L.new(band(*dm["vest_z"]), m1.inputs[0]); L.new(top, m1.inputs[1]); L.new(viz, m1.inputs[2])
    st = n.new("ShaderNodeMath"); st.operation = "MAXIMUM"
    L.new(band(dm["stripes"][0] - 0.022, dm["stripes"][0] + 0.022), st.inputs[0])
    L.new(band(dm["stripes"][1] - 0.022, dm["stripes"][1] + 0.022), st.inputs[1])
    m2 = n.new("ShaderNodeMixShader"); L.new(st.outputs[0], m2.inputs[0]); L.new(m1.outputs[0], m2.inputs[1]); L.new(tape, m2.inputs[2])
    L.new(m2.outputs[0], out.inputs["Surface"])
    return m


def neck_split(skin_m, top_m, gender):
    """Smooth neckline: the body mesh's skin/cloth faces meet in a jagged polygon line at the neck. Both
    materials here decide skin vs cloth per shading point by a smooth crew-neck contour in rest-pose
    (generated) coordinates, so the line is clean whichever face a point is on. Returns (skin, top)."""
    key = f"neck_{skin_m.name}_{top_m.name}_{gender}"
    if key + "_skin" in bpy.data.materials:
        return bpy.data.materials[key + "_skin"], bpy.data.materials[key + "_top"]
    dm = template(gender)["dims"]
    ymax = dm["ymax"]
    out_mats = []
    for part in ("skin", "top"):
        m = (skin_m if part == "skin" else top_m).copy()
        m.name = f"{key}_{part}"
        nt = m.node_tree; n = nt.nodes; L = nt.links
        mo = next(x for x in n if x.type == "OUTPUT_MATERIAL")
        orig = mo.inputs["Surface"].links[0].from_socket
        tc = n.new("ShaderNodeTexCoord")
        sep = n.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])

        def remap(sock, lo, hi):
            r = n.new("ShaderNodeMapRange"); r.clamp = False
            r.inputs["From Min"].default_value = 0; r.inputs["From Max"].default_value = 1
            r.inputs["To Min"].default_value = lo; r.inputs["To Max"].default_value = hi
            L.new(sock, r.inputs["Value"]); return r.outputs["Result"]

        def math_(op, a, b=None):
            q = n.new("ShaderNodeMath"); q.operation = op
            for i, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    q.inputs[i].default_value = v
                else:
                    L.new(v, q.inputs[i])
            return q.outputs[0]

        def smooth(sock, lo, hi):
            r = n.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
            r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi
            L.new(sock, r.inputs["Value"]); return r.outputs["Result"]
        x = remap(sep.outputs["X"], dm["xmin"], dm["xmax"])
        y = remap(sep.outputs["Y"], -ymax, ymax)
        z = remap(sep.outputs["Z"], dm["zmin"], dm["zmax"])
        cx, rx = dm["neck_ring"][0], dm["neck_ring"][1]
        front = smooth(x, cx, cx + rx)                          # 0 at the back half, 1 at the throat
        centre = math_("SUBTRACT", 1.0, smooth(math_("ABSOLUTE", y), 0.0, 0.075))
        dip = math_("MULTIPLY", math_("MULTIPLY", front, centre), 0.028)
        zline = math_("SUBTRACT", dm["neck_z"] - 0.011, dip)  # crew neck just below the existing line
        d = math_("SUBTRACT", z, zline)                         # > 0 above the neckline (skin)
        skin_w = smooth(d, -0.005, 0.005)
        if part == "skin":                                      # only the neck area; the face, ears stay skin
            cloth_w = math_("MULTIPLY", math_("SUBTRACT", 1.0, skin_w), smooth(z, dm["neck_z"] - 0.14, dm["neck_z"] - 0.12))
            other = n.new("ShaderNodeBsdfPrincipled")
            other.inputs["Base Color"].default_value = (*TOP_COLORS.get(top_m.name, (0.3, 0.3, 0.3)), 1)
            other.inputs["Roughness"].default_value = 0.9
            mix = n.new("ShaderNodeMixShader"); L.new(cloth_w, mix.inputs[0])
            L.new(orig, mix.inputs[1]); L.new(other.outputs[0], mix.inputs[2])
        else:
            sp = next(x for x in skin_m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
            other = n.new("ShaderNodeBsdfPrincipled")
            for k in ("Base Color", "Roughness", "Subsurface Weight", "Subsurface Radius", "Subsurface Scale", "Coat Weight", "Coat Roughness"):
                other.inputs[k].default_value = sp.inputs[k].default_value
            mix = n.new("ShaderNodeMixShader"); L.new(skin_w, mix.inputs[0])
            L.new(orig, mix.inputs[1]); L.new(other.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], mo.inputs["Surface"])
        out_mats.append(m)
    return out_mats[0], out_mats[1]


CUFF_Z = {"male": 0.886, "female": 0.915}     # rest-pose height of the sleeve cuff (just above the wrist faces)


def cuff_split(sleeve_m, hand_m, gender):
    """Clean sleeve cuff: below a level line just above the wrist (rest-pose generated coordinates) the
    sleeve faces shade as the hand (skin or glove), so the cuff is a smooth ring instead of the jagged
    polygon boundary between the sleeve and hand regions."""
    key = f"cuff_{sleeve_m.name}_{hand_m.name}_{gender}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    dm = template(gender)["dims"]
    m = sleeve_m.copy(); m.name = key
    nt = m.node_tree; n = nt.nodes; L = nt.links
    mo = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    orig = mo.inputs["Surface"].links[0].from_socket
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    r = n.new("ShaderNodeMapRange"); r.clamp = False
    r.inputs["From Min"].default_value = 0; r.inputs["From Max"].default_value = 1
    r.inputs["To Min"].default_value = dm["zmin"]; r.inputs["To Max"].default_value = dm["zmax"]
    L.new(sep.outputs["Z"], r.inputs["Value"])
    sm = n.new("ShaderNodeMapRange"); sm.interpolation_type = "SMOOTHSTEP"
    sm.inputs["From Min"].default_value = CUFF_Z[gender] + 0.004
    sm.inputs["From Max"].default_value = CUFF_Z[gender] - 0.004
    L.new(r.outputs["Result"], sm.inputs["Value"])           # 1 below the cuff line (hand)
    hp = next(x for x in hand_m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    other = n.new("ShaderNodeBsdfPrincipled")
    for k in ("Base Color", "Roughness", "Metallic", "Subsurface Weight", "Subsurface Radius", "Subsurface Scale",
              "Coat Weight", "Coat Roughness"):
        try:
            other.inputs[k].default_value = hp.inputs[k].default_value
        except (KeyError, TypeError):
            pass
    if hp.inputs["Base Color"].links:                         # textured hand material: reuse its colour
        L.new(hp.inputs["Base Color"].links[0].from_socket, other.inputs["Base Color"])
    mix = n.new("ShaderNodeMixShader"); L.new(sm.outputs["Result"], mix.inputs[0])
    L.new(orig, mix.inputs[1]); L.new(other.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], mo.inputs["Surface"])
    return m
