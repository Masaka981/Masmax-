"""Procedural factory workforce: Black African engineers and technicians with zone-correct PPE.

Each person is a hierarchy of joint empties with simple organic meshes (designed to be seen at
medium and wide distances). Poses are joint rotations; animations are keyframed loops.
"""
import bpy, math, random
from mathutils import Vector, Quaternion, Euler
from . import common as C
from . import human_body as HB

OUTFITS = {
    # torso, legs, arms(sleeve), extra
    "coverall": ("cloth_navy", "cloth_navy", "cloth_navy"),
    "shopcoat": ("cloth_lblue", "cloth_black", "cloth_lblue"),
    "whitecoat": ("cloth_white", "cloth_black", "cloth_white"),
    "office": ("cloth_lblue", "cloth_black", "cloth_lblue"),
    "tshirt": ("cloth_black", "cloth_black", None),
    "welder": ("cloth_welder", "cloth_navy", "cloth_welder"),
    "painter": ("cloth_white", "cloth_white", "cloth_white"),
}


FEMALE_IDS = set()      # filled by the film builder (a few engineers / office staff are women)


def person(name, loc, rot_z=0.0, outfit="coverall", skin=0, helmet="white", vest=False, glasses=False,
           height=1.0, M=None, seed=0, gender=None):
    rnd = random.Random(seed)
    if gender is None:
        gender = "female" if seed in FEMALE_IDS else "male"
    h = height * rnd.uniform(0.95, 1.04) * (0.965 if gender == "female" else 1.0)
    HB.body_mats(M)
    top_m, leg_m, arm_m = (M[k] if k else None for k in OUTFITS[outfit])
    sk = C.skin_mat(skin)
    J = {}
    lay = HB.joint_layout(gender)
    root = C.empty(name, loc, rot=(0, 0, rot_z), size=0.3)
    root.scale = (h, h, h)
    J["root"] = root
    J["sh_y"] = HB.shoulder_y(gender)

    def rel(a, b):
        return tuple(x - y for x, y in zip(lay[a], lay[b]))
    pelvis = C.empty(name + "_pelvis", lay["pelvis"], parent=root); J["pelvis"] = pelvis
    chest = C.empty(name + "_chest", (0, 0, 0.0), parent=pelvis); J["chest"] = chest
    neck = C.empty(name + "_neck", rel("neck", "chest"), parent=chest); J["neck"] = neck
    head = C.empty(name + "_head", rel("head", "neck"), parent=neck); J["head"] = head
    for side in ("L", "R"):
        J["sh" + side] = C.empty(f"{name}_sh{side}", rel("sh" + side, "chest"), parent=chest)
        J["el" + side] = C.empty(f"{name}_el{side}", rel("el" + side, "sh" + side), parent=J["sh" + side])
        J["hand" + side] = C.empty(f"{name}_hand{side}", rel("hand" + side, "el" + side), parent=J["el" + side])
        J["hip" + side] = C.empty(f"{name}_hip{side}", rel("hip" + side, "pelvis"), parent=pelvis)
        J["knee" + side] = C.empty(f"{name}_knee{side}", rel("knee" + side, "hip" + side), parent=J["hip" + side])
        J["ankle" + side] = C.empty(f"{name}_ankle{side}", rel("ankle" + side, "knee" + side), parent=J["knee" + side])
    # skinned body, clothing by material region
    hand_m = M["glove"] if outfit in ("coverall", "welder", "painter") else sk
    sleeve = HB.cuff_split(arm_m, hand_m, gender) if arm_m else sk
    vm = HB.vest_mat(top_m, gender) if vest else top_m
    sk_n, top_n = HB.neck_split(sk, top_m, gender)
    style = "black" if rnd.random() < 0.3 else "tan"
    slots = [sk_n, top_n, sleeve, leg_m, hand_m, _boot_mats(style)[0], M["_hair"], M["_sclera"], M["_iris"],
             vm, vm, HB.lip_mat(skin)]
    HB.attach_body(name, J, root, gender, slots)
    for side in ("L", "R"):
        HB.set_grip(J, side, 18)
    dm = J["dims"]
    ez, top = dm["eye_z"], dm["head_top"]
    wr = dm["waist_ring"]
    if outfit not in ("coverall", "painter", "shopcoat", "whitecoat"):
        belt = C.cyl(name + "_belt", 1.0, 0.04, (0.5 * (wr[0] + wr[1]) - 0.004, 0, dm["waist_z"] - lay["pelvis"][2]),
                     M["cloth_black"], verts=40, parent=pelvis)
        belt.scale = (0.5 * (wr[1] - wr[0]) - 0.004, wr[2] + 0.004, 1)
    # (no separate collar ring: it cut through the trapezius; the neckline is shaded by HB.neck_split)
    if outfit in ("shopcoat", "whitecoat"):  # coat skirt below the waist, skinned to the hips and thighs
        coat_skirt(name, J, gender, lay, top_m)
    if helmet in ("white", "yellow", "blue"):
        hm = M["helmet_" + helmet]
        cz = ez + 0.035
        HB.dome(name + "_helmet", (0.138, 0.114, top - cz + 0.024), (-0.006, 0, cz), hm, head)
        b = C.cyl(name + "_brim", 0.126, 0.008, (0.016, 0, cz + 0.004), hm, verts=32, parent=head)
        b.scale = (1.12, 0.93, 1)
        C.cyl(name + "_hband", 0.118, 0.018, (-0.004, 0, cz - 0.004), M["black_plastic"], verts=24, parent=head).scale = (1.12, 0.95, 1)
    elif helmet == "welding":
        C.box(name + "_weldmask", (0.05, 0.22, 0.27), (dm["head_front"] + 0.04, 0, ez - 0.02), M["black_plastic"], parent=head, bevel=0.025)
        C.box(name + "_weldlens", (0.01, 0.10, 0.045), (dm["head_front"] + 0.066, 0, ez + 0.005),
              C.mat("weld_lens", (0.1, 0.25, 0.1), rough=0.05), parent=head)
        HB.dome(name + "_weldcap", (0.122, 0.10, top - ez + 0.01), (-0.01, 0, ez + 0.01), M["black_plastic"], head)
    elif helmet == "hood":
        # paint-suit hood framing the face, half-mask respirator with twin organic-vapour cartridges and
        # sealed goggles: the painter's face stays readable while fully protected
        C.sphere(name + "_hood", 0.121, (-0.045, 0, ez + 0.018), M["cloth_white"], scale=(1.0, 0.90, 1.08), parent=head)
        C.cyl(name + "_hoodneck", 0.072, 0.11, (-0.03, 0, ez - 0.15), M["cloth_white"], parent=head, verts=24, r2=0.085)
        hf, ex_ = dm["head_front"], dm["eye_x"]
        rub = C.mat("respirator_rubber", (0.10, 0.10, 0.11), rough=0.6)
        C.sphere(name + "_resp", 0.05, (hf - 0.022, 0, ez - 0.072), rub, scale=(0.85, 1.05, 0.95), parent=head, segs=20, rings=10)
        cart = C.mat("cartridge_magenta", (0.55, 0.08, 0.30), rough=0.5)
        for k in (-1, 1):
            c_ = C.cyl(name + f"_cart{k}", 0.028, 0.026, (hf - 0.032, k * 0.052, ez - 0.088), cart, parent=head, verts=18)
            c_.rotation_euler = Vector((0.55, k * 0.83, -0.1)).to_track_quat("Z", "Y").to_euler()
        C.box(name + "_gogframe", (0.03, 0.17, 0.058), (ex_ + 0.030, 0, ez + 0.006), rub, parent=head, bevel=0.012)
        C.box(name + "_goglens", (0.006, 0.15, 0.044), (ex_ + 0.047, 0, ez + 0.006),
              C.mat("goggle_lens", (0.75, 0.82, 0.88), rough=0.03, alpha=0.30), parent=head, bevel=0.004)
        # goggle strap: a continuous band round the hood (not two dark slits)
        st = C.cyl(name + "_gogstrap", 0.1238, 0.022, (-0.045, 0, ez + 0.006), rub, parent=head, verts=40)
        st.scale = (1.0, 0.905, 1.0)
    elif helmet == "cap":
        cz = ez + 0.04
        HB.dome(name + "_cap", (0.118, 0.098, top - cz + 0.012), (-0.008, 0, cz), M["cloth_black"], head, thickness=0.004)
        C.box(name + "_capbill", (0.09, 0.15, 0.008), (dm["head_front"] + 0.02, 0, cz + 0.004), M["cloth_black"], parent=head)
    if glasses:
        gz = ez + 0.004
        # clear polycarbonate lens with a thin dark top frame and temple arms (a solid grey bar read as a
        # blindfold): the eyes stay visible through the lens
        gx = dm["head_front"] - 0.006
        lens = C.mat("safety_lens", (0.80, 0.86, 0.90), rough=0.02, alpha=0.18)
        frame = C.mat("safety_frame", (0.04, 0.045, 0.05), rough=0.4)
        C.box(name + "_glasses", (0.003, 0.150, 0.034), (gx, 0, gz - 0.002), lens, parent=head, bevel=0.0012)
        C.box(name + "_glframe", (0.006, 0.152, 0.005), (gx, 0, gz + 0.016), frame, parent=head)
        C.box(name + "_glbridge", (0.006, 0.014, 0.010), (gx + 0.001, 0, gz + 0.008), frame, parent=head)
        hw = dm["head_half_w"]
        for k in (-1, 1):
            C.box(name + f"_gltemple{k}", (0.11, 0.003, 0.004), (gx - 0.058, k * (hw + 0.004), gz + 0.014), frame, parent=head)
    for side in ("L", "R"):
        ob = bpy.data.objects.new(f"{name}_boot{side}", safety_boot_mesh(side, style))
        ob.parent = J["ankle" + side]
        C.link(ob)
    J["h"] = h
    return J


_BOOT_MATS = {}
_BOOT_MESH = {}


def _boot_mats(style="tan"):
    """Leather safety boot: nubuck upper, darker toe cap / collar / heel counter, lug outsole, laces."""
    if style not in _BOOT_MATS:
        if style == "tan":
            up = C.mat_noise("boot_nubuck_tan", (0.36, 0.21, 0.09), (0.46, 0.29, 0.13), scale=90, rough=(0.65, 0.85), bump=0.15)
            trim = C.mat("boot_leather_brown", (0.13, 0.065, 0.03), rough=0.38)
            sole = C.mat_noise("boot_sole_black", (0.025, 0.022, 0.02), (0.04, 0.036, 0.032), scale=60, rough=(0.6, 0.8), bump=0.3)
            lace = C.mat("boot_lace_brown", (0.10, 0.055, 0.025), rough=0.7)
        else:
            up = C.mat_noise("boot_leather_black", (0.028, 0.028, 0.03), (0.045, 0.045, 0.048), scale=70, rough=(0.35, 0.55), bump=0.08)
            trim = C.mat("boot_collar_honey", (0.42, 0.24, 0.08), rough=0.55)
            sole = C.mat_noise("boot_sole_dark", (0.05, 0.045, 0.04), (0.08, 0.07, 0.06), scale=60, rough=(0.6, 0.8), bump=0.3)
            lace = C.mat("boot_lace_black", (0.03, 0.03, 0.03), rough=0.7)
        metal = C.mat("boot_eyelet", (0.62, 0.58, 0.50), rough=0.3, metal=1.0)
        _BOOT_MATS[style] = (up, trim, sole, lace, metal)
    return _BOOT_MATS[style]


def safety_boot_mesh(side, style="tan"):
    """One shared mesh per (side, style), in the ankle joint's frame (rig units; floor at z = -ANKLE_Z).
    Lofted leather upper with a rounded toe cap, padded collar, heel counter, laced instep and shaft
    with metal eyelets, on a thick lug outsole with toe spring (so a pitched foot rolls instead of
    digging its corner into the floor)."""
    key = (side, style)
    if key in _BOOT_MESH:
        return _BOOT_MESH[key]
    import bmesh
    s = 1 if side == "L" else -1
    F = -ANKLE_Z
    X0, X1 = -0.098, 0.228
    bm = bmesh.new()

    def smooth(e0, e1, x):
        t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
        return t * t * (3 - 2 * t)

    def hw(x):        # half width of the foot at x
        return 0.046 + 0.015 * smooth(-0.06, 0.10, x) - 0.004 * smooth(0.12, 0.20, x)

    def yc(x):        # foot centre line (big toe side is toward the body)
        return s * (0.007 - 0.012 * smooth(0.10, 0.23, x))

    def top(x):       # upper height above the floor
        pts = [(-0.10, 0.092), (-0.04, 0.112), (0.03, 0.118), (0.07, 0.102), (0.10, 0.088), (0.13, 0.078),
               (0.16, 0.071), (0.19, 0.066), (0.21, 0.058), (0.228, 0.040)]
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            if x <= xb:
                return za + (zb - za) * (x - xa) / (xb - xa)
        return pts[-1][1]

    def rounding(x, x0, x1, r=0.035):   # closes the loft at its ends (rounded heel / toe)
        a = min(1.0, max(0.0, (x - x0) / r)); b = min(1.0, max(0.0, (x1 - x) / r))
        return math.sqrt(max(0.0, 1 - (1 - a) ** 2)) * math.sqrt(max(0.0, 1 - (1 - b) ** 2))

    def loft(x0, x1, nx, sect, mi, close0=True, close1=True, na=20):
        """sect(x, ang) -> (y, z); a ring per station, rings joined; ends fanned to a point if closed."""
        rings = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            rings.append([bm.verts.new(Vector((x, *sect(x, 2 * math.pi * k / na)))) for k in range(na)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(na):
                f = bm.faces.new((ra[k], ra[(k + 1) % na], rb[(k + 1) % na], rb[k])); f.material_index = mi; f.smooth = True
        for ring, close, sgn in ((rings[0], close0, -1), (rings[-1], close1, 1)):
            if close:
                c = sum((v.co for v in ring), Vector()) / na
                cv = bm.verts.new(c + Vector((sgn * 0.002, 0, 0)))
                for k in range(na):
                    f = bm.faces.new((ring[k], ring[(k + 1) % na], cv) if sgn > 0 else (ring[(k + 1) % na], ring[k], cv))
                    f.material_index = mi; f.smooth = True

    def supell(ang, n=3.2):
        c, sn = math.cos(ang), math.sin(ang)
        return (math.copysign(abs(c) ** (2 / n), c), math.copysign(abs(sn) ** (2 / n), sn))

    SOLE_T = 0.028
    def upper(off=0.0, zlift=0.0, zmax=9.0):
        def sect(x, ang):
            r = rounding(x, X0, X1)
            cy, cz = supell(ang)
            zb, zt = F + SOLE_T - 0.004, F + min(top(x), zmax) + off + zlift
            zm, hh = 0.5 * (zb + zt), 0.5 * (zt - zb)
            w = (hw(x) + off) * (0.25 + 0.75 * r)
            hh2 = hh * (0.55 + 0.45 * r)
            return (yc(x) + w * cy, zm + hh2 * cz if cz > 0 else zm + hh * cz)
        return sect
    loft(X0, X1, 34, upper(), 0)
    # toe cap (darker leather over the front) and heel counter
    loft(0.150, X1 + 0.003, 10, upper(0.0028, 0.001), 1, close0=False)
    loft(X0 - 0.003, -0.035, 8, upper(0.0025, 0.0, 0.072), 1, close1=False)
    # outsole: thicker footprint with toe spring and a rounded heel
    def sole(x, ang):
        r = rounding(x, X0 - 0.006, X1 + 0.006, 0.03)
        cy, cz = supell(ang, 5.0)
        spring = 0.014 * smooth(0.16, X1 + 0.006, x) ** 1.6 + 0.006 * (1 - smooth(X0 - 0.006, -0.07, x))
        zb, zt = F + spring, F + SOLE_T
        w = (hw(x) + 0.006) * (0.35 + 0.65 * r)
        return (yc(x) + w * cy, 0.5 * (zb + zt) + 0.5 * (zt - zb) * cz)
    loft(X0 - 0.006, X1 + 0.006, 36, sole, 2)
    # shaft: elliptical tube from the heel up past the ankle, padded collar on top
    SX = -0.018
    def shaft_ring(z, rx, ry, mi, nz=1):
        return z, rx, ry
    zs = [F + 0.05, F + 0.11, F + 0.150, F + 0.162]
    rxs = [0.062, 0.058, 0.056, 0.056]; rys = [0.052, 0.050, 0.049, 0.049]
    na = 24
    rings = []
    for z, rx, ry in zip(zs, rxs, rys):
        rings.append([bm.verts.new(Vector((SX + rx * math.cos(2 * math.pi * k / na), s * 0.006 + ry * math.sin(2 * math.pi * k / na), z)))
                      for k in range(na)])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(na):
            f = bm.faces.new((ra[k], ra[(k + 1) % na], rb[(k + 1) % na], rb[k])); f.material_index = 0; f.smooth = True
    # padded collar: a soft torus round the top of the shaft
    nt, nr = 28, 8
    tor = []
    for k in range(nt):
        a = 2 * math.pi * k / nt
        ring = []
        for j in range(nr):
            b = 2 * math.pi * j / nr
            rr = 0.0075
            ring.append(bm.verts.new(Vector((SX + (0.057 + rr * math.cos(b)) * math.cos(a),
                                             s * 0.006 + (0.050 + rr * math.cos(b)) * math.sin(a), F + 0.165 + rr * 1.2 * math.sin(b)))))
        tor.append(ring)
    for k in range(nt):
        for j in range(nr):
            f = bm.faces.new((tor[k][j], tor[(k + 1) % nt][j], tor[(k + 1) % nt][(j + 1) % nr], tor[k][(j + 1) % nr]))
            f.material_index = 1; f.smooth = True
    # laces across the instep (following the upper's slope) and up the front of the shaft, with eyelets
    def bar(p, half, r, mi, along=Vector((0, 1, 0))):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r, depth=2 * half)
        q = Vector((0, 0, 1)).rotation_difference(along)
        for v in res["verts"]:
            v.co = q @ v.co + p
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = mi; f.smooth = True
    def eyelet(p):
        res = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=0.0042)
        for v in res["verts"]:
            v.co = Vector((v.co.x, v.co.y, v.co.z * 0.6)) + p
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 4
    for x in (0.115, 0.093, 0.071, 0.049, 0.030):
        z = F + top(x) + 0.0025
        bar(Vector((x, yc(x), z)), 0.019, 0.0024, 3)
        for k in (-1, 1):
            eyelet(Vector((x, yc(x) + k * 0.021, z - 0.001)))
    for z in (F + 0.122, F + 0.140):
        bar(Vector((SX + 0.059, s * 0.006, z)), 0.017, 0.0024, 3)
        for k in (-1, 1):
            eyelet(Vector((SX + 0.056, s * 0.006 + k * 0.019, z)))
    me = bpy.data.meshes.new(f"safety_boot_{style}_{side}")
    bm.normal_update()
    bm.to_mesh(me); bm.free()
    for m in _boot_mats(style):
        me.materials.append(m)
    _BOOT_MESH[key] = me
    return me


def coat_skirt(name, J, gender, lay, mat):
    """Open-front lab/shop coat skirt from the waist to just above the knee. It is a skinned surface
    (pelvis at the waist blending to each thigh toward the hem), so it follows the legs instead of
    standing round the hips like a rigid tube."""
    dm = J["dims"]
    z0 = dm["waist_z"] + 0.03                                # overlaps the coat body above (no gap)
    z1 = lay["kneeL"][2] + 0.10
    fem = gender == "female"
    wr = dm["waist_ring"]                                      # (x min, x max, half width) of the waist
    cx = 0.5 * (wr[0] + wr[1])
    rx0, ry0 = 0.5 * (wr[1] - wr[0]) + 0.004, wr[2] + 0.005   # at the waist: flush on the coat body
    rx1, ry1 = rx0 + (0.040 if fem else 0.030), ry0 + (0.050 if fem else 0.036)   # hem: a slight A-line
    NA, NZ = 44, 9
    gap = math.radians(22)                                    # open front: half-angle of the opening
    verts, faces, wts = [], [], []
    for iz in range(NZ):
        u = iz / (NZ - 1)
        z = z0 + (z1 - z0) * u
        # hips are widest a third of the way down; the coat drapes from there
        bulge = (0.045 if fem else 0.034) * math.sin(math.pi * min(1.0, u / 0.66) * 0.5 + math.pi * 0.25 * min(1.0, u / 0.66))
        ease = min(1.0, u / 0.12)                             # flare out from the waist seam (no ledge)
        rx = rx0 + 0.012 * ease + (rx1 - rx0) * u + bulge * 0.7
        ry = ry0 + 0.013 * ease + (ry1 - ry0) * u + bulge
        for ia in range(NA):
            a = gap + (2 * math.pi - 2 * gap) * ia / (NA - 1)
            x, y = cx + rx * math.cos(a), ry * math.sin(a)
            # front panels lap slightly inward toward the opening (coat closed by its buttons above)
            verts.append((x, y, z))
            leg = 0.92 * (u ** 1.15)
            wl = max(0.0, min(1.0, 0.5 + y / (1.4 * ry)))
            wts.append((1 - leg, leg * wl, leg * (1 - wl)))
    for iz in range(NZ - 1):
        for ia in range(NA - 1):
            i = iz * NA + ia
            faces.append((i, i + 1, i + NA + 1, i + NA))
    me = bpy.data.meshes.new(name + "_coatskirt")
    me.from_pydata(verts, [], faces)
    for pg in me.polygons:
        pg.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name + "_coatskirt", me)
    ob.parent = J["rig"]
    C.link(ob)
    groups = [ob.vertex_groups.new(name=g) for g in ("pelvis", "hipL", "hipR")]
    for vi, w3 in enumerate(wts):
        for g, w in zip(groups, w3):
            if w > 1e-3:
                g.add([vi], w, "REPLACE")
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.007; so.offset = 1.0
    md = ob.modifiers.new("skin", "ARMATURE"); md.object = J["rig"]
    ob.modifiers.move(1, 0)                                   # deform first, then thicken
    J["coatskirt"] = ob
    return ob


# ------------------------------------------------------------------ poses

def pose(J, **kw):
    """Set joint rotations in degrees: e.g. pose(J, shL=(0,-30,0), elL=(0,-60,0), chest=(0,10,0))."""
    for k, v in kw.items():
        J[k].rotation_euler = tuple(math.radians(a) for a in v)


def key_pose(J, frame, **kw):
    pose(J, **kw)
    for k in kw:
        J[k].keyframe_insert("rotation_euler", frame=frame)


POSES = {
    "stand": dict(shL=(8, 0, 0), shR=(-8, 0, 0), elL=(0, -10, 0), elR=(0, -10, 0)),
    "work_bench": dict(chest=(0, 18, 0), shL=(10, -50, 0), shR=(-10, -50, 0), elL=(0, -60, 0), elR=(0, -60, 0), head=(0, 18, 0)),
    "reach_low": dict(chest=(0, 40, 0), shL=(5, -70, 0), shR=(-5, -70, 0), elL=(0, -20, 0), elR=(0, -20, 0), head=(0, 10, 0),
                      hipL=(0, -20, 0), hipR=(0, -20, 0), kneeL=(0, 35, 0), kneeR=(0, 35, 0)),
    "crouch": dict(pelvis=(0, 0, 0), chest=(0, 25, 0), hipL=(0, -95, 0), hipR=(0, -85, 0), kneeL=(0, 130, 0), kneeR=(0, 120, 0),
                   ankleL=(0, -35, 0), ankleR=(0, -35, 0), shL=(10, -60, 0), shR=(-10, -60, 0), elL=(0, -70, 0), elR=(0, -60, 0), head=(0, 15, 0)),
    "arms_crossed": dict(shL=(30, -20, 0), shR=(-30, -20, 0), elL=(0, -110, -60), elR=(0, -110, 60)),
    "hand_chin": dict(shL=(25, -15, 0), shR=(-20, -35, 0), elL=(0, -115, -60), elR=(0, -140, 30), head=(0, 5, 10)),
    "point": dict(shR=(-10, -80, 0), elR=(0, -5, 0), shL=(8, 0, 0), elL=(0, -10, 0), head=(0, 0, -10)),
    "tablet": dict(shL=(15, -35, 0), shR=(-15, -35, 0), elL=(0, -80, -20), elR=(0, -80, 20), head=(0, 25, 0)),
    "overhead": dict(shL=(10, -150, 0), shR=(-10, -150, 0), elL=(0, -30, 0), elR=(0, -30, 0), head=(0, -25, 0), chest=(0, -5, 0)),
    "spray": dict(shR=(-10, -75, 0), elR=(0, -25, 0), shL=(10, -40, 0), elL=(0, -70, 0), chest=(0, 10, 0)),
    "carry": dict(shL=(5, -35, 0), shR=(-5, -35, 0), elL=(0, -70, 0), elR=(0, -70, 0)),
}


POSES["kneel"] = dict(POSES["crouch"])           # upper body as the crouch; legs set by kneel_legs
PELVIS_Z = {"crouch": 0.50, "reach_low": 0.91, "kneel": 0.47}


FEET = {"crouch": ((0.10, None), (0.02, None)), "reach_low": ((0.03, None), (0.03, None))}


def apply_pose(J, name, frame=None):
    pose(J, **POSES[name])
    if frame is not None:
        for k in POSES[name]:
            J[k].keyframe_insert("rotation_euler", frame=frame)
    if name == "kneel":
        kneel_legs(J, frame, PELVIS_Z[name])
    elif name in FEET:
        plant_legs(J, frame, PELVIS_Z[name], FEET[name])
    else:
        plant_legs(J, frame, PELVIS_Z.get(name, HB.RIG["pelvis_z"]))


def add_prop_clipboard(J, M, side="L"):
    """Hardboard clipboard with a check sheet and a steel clip, held like the tablet."""
    HB.set_grip(J, side, 48); J["_grip_set" + side] = True; J["_tablet" + side] = True
    n = J["root"].name
    t = C.box(n + "_clipboard", (0.012, 0.23, 0.31), (0.03, 0, -0.12), C.mat("hardboard", (0.36, 0.24, 0.13), rough=0.7),
              parent=J["hand" + side], bevel=0.004)
    sheet = C.mat_image("checksheet_mat", "tablet_progress.png", rough=0.8) if False else C.mat("paper_white", (0.92, 0.92, 0.90), rough=0.85)
    lines = C.mat("paper_lines", (0.25, 0.30, 0.45), rough=0.8)
    for k, sgn in (("a", 1), ("b", -1)):
        C.box(n + "_paper" + k, (0.002, 0.205, 0.26), (sgn * 0.0068, 0, -0.018), sheet, parent=t)
        for j in range(9):
            C.box(n + f"_pline{k}{j}", (0.0005, 0.16, 0.0025), (sgn * 0.0080, 0.0, 0.085 - j * 0.024), lines, parent=t)
        C.box(n + "_clip" + k, (0.010, 0.08, 0.025), (sgn * 0.009, 0, 0.140), C.mat("clip_steel", (0.7, 0.7, 0.72), rough=0.25, metal=1.0), parent=t)
    return t


def add_prop_pen(J, M, side="R"):
    HB.set_grip(J, side, 70); J["_grip_set" + side] = True; J["_tool" + side] = True
    px, py, pz = grip_bar(side)
    C.cyl(J["root"].name + "_pen", 0.0045, 0.14, (px + 0.035, py, pz), C.mat("pen_blue", (0.05, 0.12, 0.45), rough=0.3),
          rot=(0, math.pi / 2, 0), parent=J["hand" + side], verts=8)


def add_prop_tablet(J, M, side="L"):
    HB.set_grip(J, side, 48); J["_grip_set" + side] = True; J["_tablet" + side] = True
    t = C.box(J["root"].name + "_tablet", (0.02, 0.22, 0.16), (0.03, 0, -0.10), M["black_plastic"], parent=J["hand" + side], bevel=0.006)
    sm = C.mat_image("tablet_screen_mat", "tablet_progress.png", rough=0.15, emit=0.8)
    for k, sgn in (("a", 1), ("b", -1)):
        C.plane(J["root"].name + "_tabscr" + k, (0.20, 0.14), (sgn * 0.0105, 0, 0), sm, rot=(math.pi / 2, 0, sgn * math.pi / 2), parent=t)
    return t


# ------------------------------------------------------------------ animation

def work_loop(J, f0, f1, kind="bench", period=48, phase=0, amp=1.0):
    """Repeating working motion between frames f0..f1."""
    base = dict(POSES["work_bench" if kind in ("bench", "torque") else
                     "reach_low" if kind == "reach" else
                     "crouch" if kind == "crouch" else
                     "overhead" if kind == "overhead" else
                     "spray" if kind == "spray" else
                     "tablet" if kind == "tablet" else "stand"])
    f = f0 - phase
    k = 0
    while f <= f1 + period:
        for half, sgn in ((0, 1), (period // 2, -1)):
            p = dict(base)
            def add(j, dv):
                b = p.get(j, (0, 0, 0))
                p[j] = tuple(b[i] + dv[i] * amp * sgn for i in range(3))
            if kind in ("bench", "torque", "reach", "crouch"):
                add("elR", (0, -18, 0)); add("shR", (0, -8, 6)); add("elL", (0, 8, 0)); add("chest", (0, 3, 2))
            elif kind == "overhead":
                add("elR", (0, -15, 0)); add("elL", (0, 12, 0))
            elif kind == "spray":
                add("chest", (0, 0, 14)); add("shR", (0, -6, 14)); add("head", (0, 0, 10))
            elif kind == "tablet":
                add("head", (0, 6, 8)); add("elR", (0, -10, 0))
            else:
                add("head", (0, 0, 15)); add("chest", (0, 0, 4))
            key_pose(J, f + half, **p)
        f += period
        k += 1


# ------------------------------------------------------------------ legs: feet planted on the floor
_R = HB.RIG
L_TH, L_SH = _R["L_thigh"], _R["L_shin"]
ANKLE_Z = _R["ankle_z"]
HEEL = (-0.075, -ANKLE_Z)          # boot heel / ball contact points relative to the ankle joint (rig units)
BALL = (0.165, -ANKLE_Z)


def _leg_angles(H, A, foot_pitch=0.0, foot_yaw=0.0, side="L", prev=None):
    """Two-bone leg in the root frame: hip joint H -> ankle joint A (rig units). Returns euler tuples
    (hip, knee, ankle) with the knee bending forward and the sole at 'foot_pitch' (toes-down +)."""
    v = Quaternion((0, 0, 1), -foot_yaw) @ (Vector(A) - Vector(H))
    roll = math.atan2(v.y, -v.z)
    vz = -math.sqrt(v.y * v.y + v.z * v.z)
    d = min(L_TH + L_SH - 1e-4, max(0.05, math.hypot(v.x, vz)))
    a_v = math.atan2(-v.x, -vz)
    beta = math.acos(max(-1.0, min(1.0, (L_TH ** 2 + d * d - L_SH ** 2) / (2 * L_TH * d))))
    knee = math.pi - math.acos(max(-1.0, min(1.0, (L_TH ** 2 + L_SH ** 2 - d * d) / (2 * L_TH * L_SH))))
    a_h = a_v - beta
    hm = Quaternion((0, 0, 1), foot_yaw) @ Quaternion((1, 0, 0), roll) @ Quaternion((0, 1, 0), a_h)
    he = hm.to_euler("XYZ", prev) if prev is not None else hm.to_euler("XYZ")
    return tuple(he), (0.0, knee, 0.0), (-roll, foot_pitch - a_h - knee, 0.0), a_v


def plant_legs(J, frame=None, pelvis_z=None, feet=((0.0, None), (0.0, None)), pitch=0.0, pelvis_x=0.0):
    """Pose (and key at 'frame') pelvis height and both legs so the boots stand flat on the floor at the
    given root-frame foot positions [(x, y|None) for L, R]; y None = under the hip."""
    pz = HB.RIG["pelvis_z"] if pelvis_z is None else pelvis_z
    J["pelvis"].location = (pelvis_x, 0.0, pz)
    if frame is not None:
        J["pelvis"].keyframe_insert("location", frame=frame)
    for (fx, fy), side in zip(feet, ("L", "R")):
        sg = 1 if side == "L" else -1
        H = Vector((pelvis_x, sg * _R["hip_y"], pz + _R["hip_dz"]))
        A = Vector((fx, sg * _R["hip_y"] if fy is None else fy, ANKLE_Z))
        hp, kn, an, _ = _leg_angles(H, A, pitch, 0.0, side)
        for j, v in (("hip", hp), ("knee", kn), ("ankle", an)):
            J[j + side].rotation_euler = v
            if frame is not None:
                J[j + side].keyframe_insert("rotation_euler", frame=frame)


def kneel_legs(J, frame=None, pelvis_z=0.47, down="R", front_x=0.36, knee_r=0.055, pelvis_x=0.0):
    """One-knee kneel: the 'down' knee rests on the floor under the hip with the shin flat behind it and the
    toes tucked; the other foot stands flat in front. Keeps both hips well short of the deep-squat flexion
    that balloons the seat of the coverall."""
    J["pelvis"].location = (pelvis_x, 0.0, pelvis_z)
    if frame is not None:
        J["pelvis"].keyframe_insert("location", frame=frame)
    for side in ("L", "R"):
        sg = 1 if side == "L" else -1
        H = Vector((pelvis_x, sg * _R["hip_y"], pelvis_z + _R["hip_dz"]))
        if side == down:
            dz = H.z - knee_r
            dx = math.sqrt(max(0.0, L_TH ** 2 - dz * dz))          # knee slightly ahead of the hip
            a_h = math.atan2(-dx, dz)                                # thigh (0,0,-1) rotated about Y
            knee = math.pi / 2 - a_h                                 # shin lies flat, pointing back
            hp, kn, an = (0.0, a_h, 0.0), (0.0, knee, 0.0), (0.0, -a_h - knee + math.radians(70), 0.0)
        else:
            A = Vector((front_x, H.y, ANKLE_Z))
            hp, kn, an, _ = _leg_angles(H, A, 0.0, 0.0, side)
        for j, v in (("hip", hp), ("knee", kn), ("ankle", an)):
            J[j + side].rotation_euler = v
            if frame is not None:
                J[j + side].keyframe_insert("rotation_euler", frame=frame)


def kneel_blend(J, frame, t, pz_stand, pz_kneel=0.47, down="R", front_x=0.26, pelvis_x=0.0):
    """Go down from a two-foot stand (t=0) into kneel_legs (t=1): joint angles blend, so the knee lowers
    toward the floor as the pelvis drops."""
    legs = [j + sd for j in ("hip", "knee", "ankle") for sd in ("L", "R")]
    plant_legs(J, None, pz_stand)
    a0 = {j: Vector(J[j].rotation_euler) for j in legs}
    kneel_legs(J, None, pz_kneel, down=down, front_x=front_x, pelvis_x=pelvis_x)
    a1 = {j: Vector(J[j].rotation_euler) for j in legs}
    J["pelvis"].location = (pelvis_x * t, 0.0, pz_stand + (pz_kneel - pz_stand) * t)
    J["pelvis"].keyframe_insert("location", frame=frame)
    for j in legs:
        J[j].rotation_euler = a0[j].lerp(a1[j], t)
        J[j].keyframe_insert("rotation_euler", frame=frame)


class _Path:
    def __init__(self, pts):
        self.p = [Vector((x, y)) for x, y in pts]
        self.c = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.c.append(self.c[-1] + (b - a).length)
        self.L = self.c[-1]

    def at(self, s):
        s = max(0.0, min(self.L, s))
        for i in range(len(self.p) - 1):
            if s <= self.c[i + 1] or i == len(self.p) - 2:
                seg = max(1e-9, self.c[i + 1] - self.c[i])
                return self.p[i].lerp(self.p[i + 1], (s - self.c[i]) / seg)
        return self.p[-1].copy()

    def heading(self, s, w=0.35):
        a, b = self.at(s - w), self.at(s + w)
        if (b - a).length < 1e-6:
            a, b = self.p[0], self.p[1]
        return math.atan2(b.y - a.y, b.x - a.x)


def walk(J, waypoints, speed=1.25, f_start=1, fps=30, hold_pose="stand", arms="swing", end_heading=None):
    """Walk along [(x,y),...] from f_start; returns the arrival frame.
    Real locomotion, not a sliding root: footsteps are planted on the floor along the path and each leg
    is solved every frame (two-bone IK) so a stance foot never slides; heel strike and toe-off roll the
    boot over heel and ball, the swing foot clears the floor, the pelvis drops at double support and
    sways over the stance foot, arms swing against the legs and the chest counter-rotates.
    arms='none' leaves the arms free for hold() (carrying something)."""
    root, h = J["root"], J["h"]
    z0 = root.location.z
    path = _Path(waypoints)
    S = path.L
    # speed profile: smooth start and stop
    acc_t = 0.55
    a = speed / acc_t
    tr = min(acc_t, math.sqrt(S / a))
    vpk = a * tr
    T = 2 * tr + max(0.0, S - a * tr * tr) / vpk
    nF = max(2, int(math.ceil(T * fps)))

    def s_of(t):
        if t <= tr:
            return 0.5 * a * t * t
        if t >= T - tr:
            u = T - t
            return S - 0.5 * a * u * u
        return 0.5 * a * tr * tr + vpk * (t - tr)

    # footsteps
    l_nom = 0.68 * h * min(1.15, max(0.75, speed / 1.25))
    n = max(2, int(round(S / l_nom)))
    l = S / n
    hip_w = _R["hip_y"] * h

    def foot_pt(sv, side):
        c = path.at(sv); hd = path.heading(sv)
        sg = 1 if side == "L" else -1
        return Vector((c.x - sg * hip_w * math.sin(hd), c.y + sg * hip_w * math.cos(hd))), hd
    plants = {"L": [], "R": []}       # (s_plant, root_s_land, root_s_lift)
    plants["L"].append((0.0, -1e9, 0.12 * l))
    plants["R"].append((0.0, -1e9, 0.55 * l))
    for k in range(1, n + 1):
        side = "L" if k % 2 == 1 else "R"
        plants[side].append((k * l, k * l - 0.45 * l, k * l + 0.55 * l if k < n else 1e9))
    other = "R" if n % 2 == 1 else "L"
    lst = plants[other]
    lst[-1] = (lst[-1][0], lst[-1][1], min(lst[-1][2], S - 0.45 * l))
    lst.append((S, S, 1e9))

    def ankle_world(plant, q, is_final):
        sp, _, _ = plant
        xy, hd = foot_pt(sp, side_now)
        fwd = Vector((math.cos(hd), math.sin(hd)))
        if q < 0.12:
            pch = math.radians(-9) * (1 - q / 0.12)
            pv, rel = HEEL, (-HEEL[0], -HEEL[1])
        elif q > 0.68 and not is_final:
            pch = math.radians(19) * ((q - 0.68) / 0.32) ** 1.4
            pv, rel = BALL, (-BALL[0], -BALL[1])
        else:
            pch, pv, rel = 0.0, (0.0, -ANKLE_Z), (0.0, ANKLE_Z)
        rx = rel[0] * math.cos(pch) + rel[1] * math.sin(pch)
        rz = -rel[0] * math.sin(pch) + rel[1] * math.cos(pch)
        base = xy + fwd * (pv[0] * h)
        w = base + fwd * (rx * h)
        return Vector((w.x, w.y, z0 + (ANKLE_Z + pv[1] + rz) * h)), pch, hd

    def foot_state(side, sr):
        lst = plants[side]
        for j, pl in enumerate(lst):
            sp, land, lift = pl
            if land <= sr <= lift:
                if land <= -1e8:            # standing start: heel peels off as the body moves over
                    q = 0.5 + 0.5 * min(1.0, max(0.0, sr / max(1e-6, lift)))
                elif lift >= 1e8:           # last steps: foot settles flat
                    q = min(0.5, (sr - land) / l)
                else:
                    q = (sr - land) / (lift - land)
                return ankle_world(pl, q, lift > 1e8), True
            if j + 1 < len(lst) and lift < sr < lst[j + 1][1]:
                nxt = lst[j + 1]
                u = (sr - lift) / max(1e-6, nxt[1] - lift)
                us = u * u * (3 - 2 * u)
                a0, p0, h0 = ankle_world(pl, 1.0, False)
                a1, p1, h1 = ankle_world(nxt, 0.0, nxt[2] > 1e8)
                pos = a0.lerp(a1, us)
                pos.z += 0.085 * h * math.sin(math.pi * u) ** 0.7
                u2 = min(1.0, u * 1.8); u2 = u2 * u2 * (3 - 2 * u2)
                pch = p0 + (p1 - p0) * u2
                dh = (h1 - h0 + math.pi) % (2 * math.pi) - math.pi
                return (pos, pch, h0 + dh * us), False
        sp = lst[-1]
        return ankle_world(sp, 0.5, True), True

    frames = list(range(f_start, f_start + nF + 1))
    rec = []
    yaw_prev = None
    for f in frames:
        t = min(T, (f - f_start) / fps)
        sr = s_of(t)
        c = path.at(sr)
        yaw = path.heading(sr)
        if yaw_prev is not None:
            yaw = yaw_prev + ((yaw - yaw_prev + math.pi) % (2 * math.pi) - math.pi)
        yaw_prev = yaw
        st = {}
        for side_now in ("L", "R"):
            (A, pch, fh), stance = foot_state(side_now, sr)
            st[side_now] = (A, pch, fh, stance)
        rec.append((f, c, yaw, st))

    # pelvis height: as high as the legs allow (drops at double support), smoothed
    pz_nom = HB.RIG["pelvis_z"]
    Lmax = (L_TH + L_SH) * 0.997
    reach, loc_ank, sway = [], [], []
    for f, c, yaw, st in rec:
        Rz = Quaternion((0, 0, 1), -yaw)
        r = pz_nom
        la = {}
        for side in ("L", "R"):
            A, pch, fh, stance = st[side]
            al = Rz @ (A - Vector((c.x, c.y, z0))) / h
            la[side] = al
            sg = 1 if side == "L" else -1
            dx, dy = al.x, al.y - sg * _R["hip_y"]
            r = min(r, al.z + math.sqrt(max(0.0, Lmax ** 2 - dx * dx - dy * dy)) - _R["hip_dz"])
        reach.append(r); loc_ank.append(la)
        sL, sR = st["L"][3], st["R"][3]
        sway.append(0.0 if sL == sR else (0.022 if sL else -0.022))
    N = len(rec)
    pz = []
    for i in range(N):
        w = [reach[j] for j in range(max(0, i - 3), min(N, i + 4))]
        pz.append(min(reach[i], sum(w) / len(w) - 0.004))
    sw = [sum(sway[max(0, i - 5):i + 6]) / len(sway[max(0, i - 5):i + 6]) for i in range(N)]
    if N:
        sw[0] = sw[-1] = 0.0

    prev = {}
    for i, (f, c, yaw, st) in enumerate(rec):
        root.location = (c.x, c.y, z0); root.keyframe_insert("location", frame=f)
        root.rotation_euler = (0, 0, yaw); root.keyframe_insert("rotation_euler", frame=f)
        J["pelvis"].location = (0.0, sw[i], pz[i]); J["pelvis"].keyframe_insert("location", frame=f)
        a_v = {}
        for side in ("L", "R"):
            A, pch, fh, stance = st[side]
            sg = 1 if side == "L" else -1
            H = Vector((0.0, sg * _R["hip_y"] + sw[i], pz[i] + _R["hip_dz"]))
            fy = (fh - yaw + math.pi) % (2 * math.pi) - math.pi
            hp, kn, an, av = _leg_angles(H, loc_ank[i][side], pch, fy, side, prev.get(side))
            prev[side] = Euler(hp)
            a_v[side] = av
            for j, v in (("hip", hp), ("knee", kn), ("ankle", an)):
                J[j + side].rotation_euler = v
                J[j + side].keyframe_insert("rotation_euler", frame=f)
        if arms == "swing":
            for side, opp in (("L", "R"), ("R", "L")):
                sg = 1 if side == "L" else -1
                swing = -0.85 * a_v[side]
                J["sh" + side].rotation_euler = (math.radians(6) * sg, swing, 0.0)
                J["el" + side].rotation_euler = (0.0, math.radians(-12) - max(0.0, -swing) * 0.9, 0.0)
                J["hand" + side].rotation_euler = (0.0, 0.0, 0.0)
                for j in ("sh", "el", "hand"):
                    J[j + side].keyframe_insert("rotation_euler", frame=f)
            J["chest"].rotation_euler = (0.0, math.radians(3), -0.30 * (a_v["L"] - a_v["R"]) / 2)
            J["chest"].keyframe_insert("rotation_euler", frame=f)
    f_end = frames[-1]
    for fc in C.fcurves(root):
        for kp in fc.keyframe_points:
            if f_start <= kp.co.x <= f_end:
                kp.interpolation = "LINEAR"
    if end_heading is not None:
        root.rotation_euler = (0, 0, yaw_prev + ((math.radians(end_heading) - yaw_prev + math.pi) % (2 * math.pi) - math.pi))
        root.keyframe_insert("rotation_euler", frame=f_end + 12)
    if arms == "swing":
        key_pose(J, f_end + 8, chest=(0, 0, 0), **{k: v for k, v in POSES[hold_pose].items()
                                                    if k not in ("hipL", "hipR", "kneeL", "kneeR", "ankleL", "ankleR", "chest", "pelvis")})
    return f_end


def idle(J, f0, f1, seed=0):
    """Subtle breathing/head motion so standing people never freeze."""
    rnd = random.Random(seed)
    f = f0
    while f < f1:
        J["head"].rotation_euler.z = math.radians(rnd.uniform(-20, 20))
        J["head"].keyframe_insert("rotation_euler", frame=f, index=2)
        J["chest"].rotation_euler.x = math.radians(rnd.uniform(-2, 2))
        J["chest"].keyframe_insert("rotation_euler", frame=f, index=0)
        f += rnd.randint(40, 90)


# ------------------------------------------------------------------ hands on the work (arm IK)
# Arms are solved analytically (two-bone IK) so the palm lands exactly on a world-space point:
# a part, a tool handle, a steering wheel. Bodies of IK workers stay still (no chest keys), so the
# chest matrix captured at build time stays valid; workers that shuffle sideways pass root_track.
from mathutils import Matrix, Quaternion, Euler

L_UP = HB.RIG["L_up"]              # shoulder->elbow (unscaled)
L_FA = HB.RIG["L_fore"]            # elbow->wrist
L_FORE = L_FA + 0.07               # elbow->palm centre
SH_Y, SH_Z = HB.RIG["sh_y"], HB.RIG["sh_dz"]
PALM = (0.0, 0.0, -0.07)           # palm centre in hand-joint space


def _chest0(J):
    if "_chestM" not in J:
        bpy.context.view_layer.update()
        J["_chestM"] = J["chest"].matrix_world.copy()
        J["_root0"] = J["root"].matrix_world.translation.copy()
    return J["_chestM"]


def _track_at(track, f):
    """Linear interpolation of [(frame, (x,y,z))...]."""
    if f <= track[0][0]:
        return Vector(track[0][1])
    for (fa, a), (fb, b) in zip(track, track[1:]):
        if f <= fb:
            t = (f - fa) / max(1e-6, fb - fa)
            return Vector(a).lerp(Vector(b), t)
    return Vector(track[-1][1])


def _two_bone(p, s, pole, L2):
    d = max(0.12, min(L_UP + L2 - 0.004, p.length))
    ci = (L_UP ** 2 + L2 ** 2 - d ** 2) / (2 * L_UP * L2)
    e = -(math.pi - math.acos(max(-1.0, min(1.0, ci))))
    q = Vector((-L2 * math.sin(e), 0, -L_UP - L2 * math.cos(e)))
    pd = p.normalized() * d
    r1 = q.rotation_difference(pd)
    a = pd.normalized()
    E = r1 @ Vector((0, 0, -L_UP))
    Ep, Pp = E - a * E.dot(a), pole - a * pole.dot(a)
    if Ep.length > 1e-5 and Pp.length > 1e-5:
        ang = math.atan2(a.dot(Ep.cross(Pp)), Ep.dot(Pp))
        r1 = Quaternion(a, ang) @ r1
    return r1, e


def _chest_at(J, f):
    """Chest matrix used by the arm solver: build-time pose, or (J['_live']) the evaluated pose at f."""
    if J.get("_live") and f is not None:
        sc = bpy.context.scene
        if sc.frame_current != int(round(f)):
            sc.frame_set(int(round(f)))
        return J["chest"].matrix_world.copy(), True
    return _chest0(J), False


TWIST_MAX = math.radians(95)       # forearm pronation / supination range from neutral
SWING_MAX = math.radians(62)       # wrist flexion-extension / deviation (combined)


def _split_twist(q):
    """q = T(z) @ S : twist about the forearm axis (local Z), then a swing (wrist bend)."""
    tw = Quaternion((q.w, 0.0, 0.0, q.z))
    if tw.magnitude < 1e-9:
        tw = Quaternion()
    tw.normalize()
    return tw, tw.inverted() @ q


def _clamp_quat(q, lim):
    ax, ang = q.to_axis_angle()
    if ang > math.pi:
        ang -= 2 * math.pi
    if abs(ang) > lim:
        return Quaternion(ax, math.copysign(lim, ang))
    return q


def _wrist(he_min, dc_local, up_local=None, tool_up=None, free_roll=True, prev=None):
    """Choose the roll of the tool about its own axis that the hand can reach most naturally, then move
    the forearm twist out of the wrist (it is done by the radius/ulna, i.e. the forearm bone) and keep
    the remaining wrist bend within anatomical limits. Returns (twist angle, hand quaternion)."""
    best = None
    for k in range(24 if free_roll else 1):
        q = Quaternion(dc_local, k * math.pi / 12) @ he_min
        tw, sw = _split_twist(q)
        t_ang = 2 * math.atan2(tw.z, tw.w)
        t_ang = (t_ang + math.pi) % (2 * math.pi) - math.pi
        s_ang = sw.angle if sw.angle <= math.pi else 2 * math.pi - sw.angle
        cost = s_ang + 0.35 * abs(t_ang) + 4.0 * max(0.0, abs(t_ang) - TWIST_MAX) + 4.0 * max(0.0, s_ang - SWING_MAX)
        if up_local is not None:
            cost += 1.5 * (q @ Vector(tool_up)).angle(up_local, 0.0)
        if prev is not None:               # keep the hand's roll continuous from key to key (no finger flips)
            cost += 0.9 * q.rotation_difference(prev).angle
        if best is None or cost < best[0]:
            best = (cost, t_ang, sw)
    _, t_ang, sw = best
    t_ang = max(-TWIST_MAX, min(TWIST_MAX, t_ang))
    return t_ang, _clamp_quat(sw, SWING_MAX)


def arm_solve(J, side, target, f=None, root_track=None, pole=None, aim=None, tool_axis=(1, 0, 0), tip=None,
              up=None, tool_up=(1, 0, 0), free_roll=True, prev_hq=None):
    """Return (shoulder rotation, elbow angle, hand rotation|None, forearm twist) putting the palm at
    world 'target'. Without aim the hand stays straight (palm on the forearm line); with aim the tool
    axis is turned along aim: the forearm takes the pronation/supination twist and the wrist only bends
    within its range, so hands never look reversed or twisted at the wrist.
    tip: hand-local point (e.g. a bent torch's nozzle) that must land on 'target' instead of the palm.
    up: world direction the tool's tool_up axis should face (pistol grips stay upright)."""
    s = 1 if side == "L" else -1
    if J.get("_tablet" + side):
        free_roll = False                  # a tablet keeps its screen upright in the hand
    Mc, live = _chest_at(J, f)
    tw = Vector(target)
    if root_track is not None and not live:
        tw = tw - (_track_at(root_track, f) - J["_root0"])
    p = Mc.inverted() @ tw - Vector((0, s * J.get("sh_y", SH_Y), SH_Z))
    pole = Vector(pole) if pole is not None else Vector((-0.35, s * 0.55, -1.0))
    if aim is None:
        if tip is None:
            r1, e = _two_bone(p, s, pole, L_FORE)
            return r1, e, None, 0.0
        pw = p.copy()                      # straight wrist, but the given hand point (fist cavity) on target
        for _ in range(5):
            r1, e = _two_bone(pw, s, pole, L_FA)
            pw = p - (r1 @ Quaternion((0, 1, 0), e)) @ Vector(tip)
        return r1, e, Quaternion(), 0.0
    Mi = Mc.to_3x3().inverted()
    dc = (Mi @ Vector(aim)).normalized()
    upc = (Mi @ Vector(up)).normalized() if up is not None else None
    palm = Vector(tip) if tip is not None else Vector(PALM)
    pw = p.copy()
    t_ang, hq = 0.0, Quaternion()
    for _ in range(4):
        r1, e = _two_bone(pw, s, pole, L_FA)
        Q = r1 @ Quaternion((0, 1, 0), e)
        dl = Q.inverted() @ dc
        he = Vector(tool_axis).rotation_difference(dl)
        t_ang, hq = _wrist(he, dl, (Q.inverted() @ upc) if upc is not None else None, tool_up, free_roll, prev_hq)
        full = Quaternion((0, 0, 1), t_ang) @ hq
        pw = p - (Q @ full) @ palm
    return r1, e, hq, t_ang


PALM_SKIN = 0.017                  # palm centre -> palm skin (glove) surface


def grip_bar(side):
    """Hand-space centre of a bar (rim, rail, handle ~32 mm thick) enclosed by a fist closed to ~64:
    in front of the palm and under the curled fingers; the bar runs along hand X (the knuckle line)."""
    s = 1 if side == "L" else -1
    return (0.0, -s * 0.034, -0.100)


def reach(J, side, frame, target, palm=None, **kw):
    """Key shoulder/elbow (and hand if aim is given) so the palm is at 'target' at 'frame'.
    palm=<world direction into the surface>: physical contact - the palm skin (not the palm centre) is
    placed on 'target' with the palm facing the surface, fingers laid along it (no fingers in parts)."""
    if palm is not None:
        s = 1 if side == "L" else -1
        kw = dict(kw)
        kw.update(aim=palm, tool_axis=(0, -s, 0), tip=(0.0, -s * PALM_SKIN, PALM[2] - 0.005))
    r1, e, he, t_ang = arm_solve(J, side, target, f=frame, prev_hq=J.get("_prev_hq" + side), **kw)
    J["_prev_hq" + side] = (Quaternion((0, 0, 1), t_ang) @ he) if he is not None else None
    sh, el, hd = J["sh" + side], J["el" + side], J["hand" + side]
    prev = J.get("_prev_sh" + side)
    sh.rotation_euler = r1.to_euler("XYZ", prev) if prev is not None else r1.to_euler("XYZ")
    J["_prev_sh" + side] = sh.rotation_euler.copy()
    sh.keyframe_insert("rotation_euler", frame=frame)
    qe = Quaternion((0, 1, 0), e) @ Quaternion((0, 0, 1), t_ang)      # bend at the elbow, forearm twist
    pe = J.get("_prev_el" + side)
    el.rotation_euler = qe.to_euler("XYZ", pe) if pe is not None else qe.to_euler("XYZ")
    J["_prev_el" + side] = el.rotation_euler.copy()
    el.keyframe_insert("rotation_euler", frame=frame)
    if he is not None:
        ph = J.get("_prev_hd" + side)
        hd.rotation_euler = he.to_euler("XYZ", ph) if ph is not None else he.to_euler("XYZ")
        J["_prev_hd" + side] = hd.rotation_euler.copy()
        hd.keyframe_insert("rotation_euler", frame=frame)


def rest_arm(J, side, frame, pose_name="stand"):
    """Key the arm hanging relaxed (used when a hand lets go of the work)."""
    pz = POSES[pose_name]
    for j in ("sh" + side, "el" + side):
        v = pz.get(j, (0, 0, 0))
        J[j].rotation_euler = tuple(math.radians(x) for x in v)
        J[j].keyframe_insert("rotation_euler", frame=frame)
    J["_prev_sh" + side] = J["sh" + side].rotation_euler.copy()
    J["_prev_el" + side] = J["el" + side].rotation_euler.copy()
    J["hand" + side].rotation_euler = (0, 0, 0)
    J["hand" + side].keyframe_insert("rotation_euler", frame=frame)
    J["_prev_hd" + side] = J["hand" + side].rotation_euler.copy()
    J["_prev_hq" + side] = None


def hold(J, side, f0, f1, fn, step=4, rest_pose="stand", **kw):
    """Keep a palm on a moving/handled point: fn(frame) -> target or (target, aim) or None (let go)."""
    if "rig" in J and not J.get("_grip_set" + side):
        # flat contact: a relaxed open hand (fingers lie on the surface); otherwise a closed hold
        HB.set_grip(J, side, 11 if "palm" in kw else 50)
    f = f0
    was_free = None
    last = None
    while True:
        r = fn(f)
        if r is None:
            if was_free is not True:
                if last is not None:                   # lift the palm 12 cm off the part, then let the arm hang
                    hd = J["hand" + side]; keep = hd.rotation_euler.copy()
                    reach(J, side, f, last[0] - last[1] * 0.12, palm=last[1], **{k: v for k, v in kw.items() if k != "palm"})
                    hd.rotation_euler = keep; hd.keyframe_insert("rotation_euler", frame=f)   # same hand set while lifting
                    rest_arm(J, side, f + 8, rest_pose)
                else:
                    rest_arm(J, side, f, rest_pose)
            was_free = True
        else:
            tgt, aim = (r if isinstance(r, tuple) and len(r) == 2 and hasattr(r[0], "__len__") else (r, None))
            if "palm" in kw:
                pd = kw["palm"](f) if callable(kw["palm"]) else kw["palm"]
                reach(J, side, f, tgt, palm=pd, **{k: v for k, v in kw.items() if k != "palm"})
                last = (Vector(tgt), Vector(pd).normalized())
            else:
                kw2 = kw if "tip" in kw else dict(kw, tip=grip_bar(side))   # held point in the fist, not in the palm
                reach(J, side, f, tgt, aim=aim, **kw2)
            was_free = False
        if f >= f1:
            break
        f = min(f1, f + step)


def local_pt(J, p):
    """Point given in the person's root frame (x forward, y left, z up; metres) -> world."""
    _chest0(J)
    return J["root"].matrix_world @ (Vector(p) / J["h"])


def tool_on_hand(J, side, name, M, length, kind="wrench"):
    """Hand tool lying along hand-local +X from the palm; returns tip empty (for aim=tool direction)."""
    hd = J["hand" + side]
    HB.set_grip(J, side, 66); J["_grip_set" + side] = True
    px, py, pz = grip_bar(side)        # handle in the fist cavity, along the knuckle line
    J["_tool" + side] = True
    if kind == "wrench":
        C.cyl(name + "_grip", 0.016, 0.12, (px + 0.02, py, pz), M["black_plastic"], rot=(0, math.pi / 2, 0), parent=hd, verts=10)
        C.cyl(name + "_shaft", 0.011, length, (px + length / 2, py, pz), M["chrome"], rot=(0, math.pi / 2, 0), parent=hd, verts=10)
        C.cyl(name + "_socket", 0.022, 0.05, (px + length, py, pz - 0.02), M["chrome"], parent=hd, verts=12)
    elif kind == "mig":
        C.cyl(name + "_handle", 0.02, 0.14, (px + 0.02, py, pz), M["black_plastic"], rot=(0, math.pi / 2, 0), parent=hd, verts=10)
        C.cyl(name + "_neck", 0.012, length - 0.08, (px + 0.04 + (length - 0.08) / 2, py, pz), M["copper"] if "copper" in M else M["chrome"],
              rot=(0, math.pi / 2, 0), parent=hd, verts=10)
        C.cyl(name + "_nozzle", 0.014, 0.05, (px + length - 0.02, py, pz), M["chrome"], rot=(0, math.pi / 2, 0), parent=hd, verts=10, r2=0.010)
        C.tube_between(name + "_cable", (px - 0.05, py, pz), (px - 0.30, py, pz - 0.35), 0.012, M["black_plastic"], parent=hd)
    elif kind == "spray":
        C.box(name + "_body", (0.10, 0.03, 0.05), (px + 0.06, py, pz + 0.03), M["chrome"], parent=hd)
        C.cyl(name + "_cup", 0.035, 0.09, (px + 0.06, py, pz + 0.10), M["machine_grey"], parent=hd)
        C.cyl(name + "_noz", 0.012, 0.05, (px + length - 0.02, py, pz + 0.03), M["chrome"], rot=(0, math.pi / 2, 0), parent=hd, verts=10)
        C.box(name + "_grip", (0.03, 0.025, 0.10), (px, py, pz - 0.02), M["black_plastic"], parent=hd)
    elif kind == "gauge":
        C.box(name + "_blade", (length, 0.012, 0.002), (px + length / 2, py, pz), M["chrome"], parent=hd)
    elif kind == "scanner":
        C.box(name + "_body", (0.14, 0.05, 0.06), (px + 0.05, py, pz), M["safety_yellow"], parent=hd)
    tip = C.empty(name + "_tip", (px + length, py, pz + (0.03 if kind == "spray" else 0)), parent=hd, size=0.03)
    return tip


def clap(J, f0, f1, seed=0):
    """Celebration: hands meet in front of the chest."""
    rnd = random.Random(seed)
    for sd in ("L", "R"):
        HB.set_grip(J, sd, 6); J["_grip_set" + sd] = True
    f = f0
    c = local_pt(J, (0.30, 0.0, 1.20))
    while f < f1:
        for k, gap in ((0, 0.10), (4, 0.0)):
            reach(J, "L", f + k, c + Vector((0, 0, 0)) + (J["root"].matrix_world.to_3x3() @ Vector((0, gap / 2 + 0.035, 0))))
            reach(J, "R", f + k, c + (J["root"].matrix_world.to_3x3() @ Vector((0, -gap / 2 - 0.035, 0))))
        f += 8 + rnd.randint(0, 1)


def idle_head(J, f0, f1, seed=0, amp=18):
    """Head-only glances: safe for IK workers (does not move the chest/shoulders)."""
    rnd = random.Random(seed)
    f = f0
    while f < f1:
        J["head"].rotation_euler.z = math.radians(rnd.uniform(-amp, amp))
        J["head"].keyframe_insert("rotation_euler", frame=f, index=2)
        f += rnd.randint(50, 110)


# ------------------------------------------------------------------ complete hand tools (hand-local geometry)
# Hand frame: fingers along -Z, thumb / index side +X, palm centre PALM. A fist closes around a bar along X.

def mig_torch(J, side, name, M):
    """MIG welding gun in the fist: handle through the grip, trigger under the index finger, 50 deg
    swan neck, nozzle and contact tip; the cable leaves the rear of the handle. Returns tip empty,
    tip point / nozzle axis in hand space (for the IK) and the cable anchor empty."""
    hd = J["hand" + side]
    HB.set_grip(J, side, 70); J["_grip_set" + side] = True
    s = 1 if side == "L" else -1
    _, yp, pz = grip_bar(side)          # handle runs through the closed fist (not through the palm)
    ang = math.radians(50)
    d = Vector((math.cos(ang), 0, -math.sin(ang)))
    C.cyl(name + "_handle", 0.019, 0.17, (0.005, yp, pz), M["black_plastic"], rot=(0, math.pi / 2, 0), parent=hd, verts=14)
    C.box(name + "_trigger", (0.034, 0.012, 0.012), (0.035, yp, pz - 0.022), M["machine_dark"], parent=hd, bevel=0.004)
    C.cyl(name + "_collar", 0.017, 0.022, (0.098, yp, pz), M["copper"], rot=(0, math.pi / 2, 0), parent=hd, verts=12)
    a = Vector((0.108, yp, pz)); b = Vector((0.15, yp, pz))
    C.tube_between(name + "_neck1", a, b, 0.0105, M["machine_dark"], parent=hd)
    c = b + d * 0.065
    C.tube_between(name + "_neck2", b - d * 0.004, c, 0.0105, M["machine_dark"], parent=hd)
    C.sphere(name + "_bend", 0.0108, tuple(b), M["machine_dark"], parent=hd, segs=10, rings=6)
    e = c + d * 0.055
    noz = C.tube_between(name + "_nozzle", c, e, 0.016, M["copper"], parent=hd)
    tipp = e + d * 0.007
    C.tube_between(name + "_ctip", e - d * 0.004, tipp, 0.004, M["copper"], parent=hd)
    C.cyl(name + "_boot", 0.017, 0.05, (-0.105, yp, pz), M["rubber"], rot=(0, math.pi / 2, 0), parent=hd, verts=12, r2=0.021)
    tip = C.empty(name + "_tip", tuple(tipp), parent=hd, size=0.02)
    tip.rotation_mode = "QUATERNION"; tip.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(d)
    rear = C.empty(name + "_rear", (-0.13, yp, pz), parent=hd, size=0.02)
    return dict(tip=tip, tip_local=tipp, axis=d, rear=rear)


def spray_gun(J, side, name, M):
    """Pressure-feed spray gun held like a pistol: grip through the fist, gun body above the index finger
    pointing along the hand, trigger pulled by the fingers, air cap / fluid nozzle in front; air hose on
    the grip butt, fluid hose on the body underside. Returns tip, tip point / axis / up (hand space) and
    the two hose anchors."""
    hd0 = J["hand" + side]
    HB.set_grip(J, side, 66); J["_grip_set" + side] = True
    s = 1 if side == "L" else -1
    gb = Vector(grip_bar(side))
    MOUNT = Vector((0.0, gb.y + s * 0.010, gb.z + 0.075))   # gun designed round (0, -s*0.01, -0.075): shift into the fist
    hd = C.empty(name + "_mount", tuple(MOUNT), parent=hd0, size=0.02)
    yp = -s * 0.010
    alu = C.mat("gun_alu", (0.70, 0.71, 0.73), metal=1.0, rough=0.25)
    C.box(name + "_grip", (0.125, 0.030, 0.034), (-0.022, yp, -0.075), M["black_plastic"], parent=hd, bevel=0.008)
    C.box(name + "_body", (0.046, 0.030, 0.165), (0.060, yp, -0.110), alu, parent=hd, bevel=0.010)
    C.cyl(name + "_needle", 0.011, 0.03, (0.060, yp, -0.015), M["machine_dark"], parent=hd, verts=12)
    C.box(name + "_trig", (0.062, 0.010, 0.012), (0.012, yp, -0.140), alu, parent=hd, bevel=0.004)
    C.cyl(name + "_aircap", 0.019, 0.022, (0.060, yp, -0.203), M["chrome"], parent=hd, verts=16)
    for k in (-1, 1):
        C.box(name + f"_horn{k}", (0.010, 0.008, 0.026), (0.060 + k * 0.021, yp, -0.212), M["chrome"], parent=hd)
    C.cyl(name + "_fluidfit", 0.008, 0.03, (0.026, yp, -0.170), M["copper"], rot=(0, math.pi / 2, 0), parent=hd, verts=10)
    C.cyl(name + "_airfit", 0.009, 0.025, (-0.096, yp, -0.075), M["chrome"], rot=(0, math.pi / 2, 0), parent=hd, verts=10)
    tipp = Vector((0.060, yp, -0.216))
    tip = C.empty(name + "_tip", tuple(tipp), parent=hd, size=0.02)
    tipp = tipp + MOUNT                                    # hand space
    return dict(tip=tip, tip_local=tipp, axis=Vector((0, 0, -1)), up=Vector((1, 0, 0)),
                air=C.empty(name + "_air", (-0.112, yp, -0.075), parent=hd, size=0.02),
                fluid=C.empty(name + "_fluid", (0.008, yp, -0.170), parent=hd, size=0.02))
