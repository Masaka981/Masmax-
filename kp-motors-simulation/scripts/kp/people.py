"""Procedural factory workforce: Black African engineers and technicians with zone-correct PPE.

Each person is a hierarchy of joint empties with simple organic meshes (designed to be seen at
medium and wide distances). Poses are joint rotations; animations are keyframed loops.
"""
import bpy, math, random
from mathutils import Vector
from . import common as C

OUTFITS = {
    # torso, legs, arms(sleeve), extra
    "coverall": ("cloth_navy", "cloth_navy", "cloth_navy"),
    "shopcoat": ("cloth_lblue", "cloth_black", "cloth_lblue"),
    "whitecoat": ("cloth_white", "cloth_black", "cloth_white"),
    "office": ("cloth_lblue", "cloth_black", "cloth_lblue"),
    "tshirt": ("cloth_black", "cloth_black", None),
    "welder": ("cloth_leather", "cloth_navy", "cloth_leather"),
    "painter": ("cloth_white", "cloth_white", "cloth_white"),
}


def _seg(name, r_top, r_bot, length, m, parent, flat=1.0):
    """Limb segment hanging down from its joint (local -Z), tapered, with rounded ends."""
    o = C.cyl(name, r_bot, length, (0, 0, -length / 2), m, verts=20, r2=r_top, parent=parent)
    o.scale = (1.0, flat, 1.0)
    for p in o.data.polygons:
        p.use_smooth = True
    # rounded joint at the top of the segment hides the seam when the joint bends
    C.sphere(name + "_j", r_top * 1.02, (0, 0, 0), m, parent=parent, segs=16, rings=8)
    return o


def person(name, loc, rot_z=0.0, outfit="coverall", skin=0, helmet="white", vest=False, glasses=False,
           height=1.0, M=None, seed=0):
    rnd = random.Random(seed)
    h = height * rnd.uniform(0.95, 1.05)
    top_m, leg_m, arm_m = (M[k] if k else None for k in OUTFITS[outfit])
    sk = C.skin_mat(skin)
    J = {}
    root = C.empty(name, loc, rot=(0, 0, rot_z), size=0.3)
    root.scale = (h, h, h)
    J["root"] = root
    pelvis = C.empty(name + "_pelvis", (0, 0, 0.95), parent=root); J["pelvis"] = pelvis
    chest = C.empty(name + "_chest", (0, 0, 0.0), parent=pelvis); J["chest"] = chest
    # torso: hips->shoulders
    t = C.cyl(name + "_torso", 0.155, 0.50, (0, 0, 0.25), top_m, verts=20, r2=0.185, parent=chest)
    t.scale = (0.62, 1.0, 1.0)  # x is the person's front/back depth (person faces +X)
    C.sphere(name + "_hips", 0.165, (0, 0, -0.01), leg_m, scale=(0.62, 1.0, 0.55), parent=pelvis)
    for p in t.data.polygons:
        p.use_smooth = True
    sh = C.sphere(name + "_shoulders", 0.19, (0, 0, 0.47), top_m, scale=(0.62, 1.15, 0.45), parent=chest)
    if vest:
        v = C.cyl(name + "_vest", 0.165, 0.36, (0, 0, 0.30), M["hiviz"], verts=20, r2=0.195, parent=chest)
        v.scale = (0.66, 1.0, 1.0)
        for z in (0.22, 0.33):
            st = C.cyl(name + f"_tape{z}", 0.172 if z < 0.3 else 0.185, 0.035, (0, 0, z), M["reflect"], verts=20, parent=chest)
            st.scale = (0.68, 1.0, 1.0)
    if outfit in ("shopcoat", "whitecoat"):  # coat skirt
        sk_o = C.cyl(name + "_coatskirt", 0.18, 0.30, (0, 0, -0.12), top_m, verts=20, r2=0.16, parent=chest)
        sk_o.scale = (0.68, 1.0, 1.0)
    # neck + head
    neck = C.empty(name + "_neck", (0, 0, 0.56), parent=chest); J["neck"] = neck
    C.cyl(name + "_neckm", 0.055, 0.12, (0, 0, 0.04), sk, verts=12, parent=neck)
    head = C.empty(name + "_head", (0.0, 0, 0.10), parent=neck); J["head"] = head
    C.sphere(name + "_skull", 0.105, (0.0, 0, 0.10), sk, scale=(1.05, 0.88, 1.12), parent=head)
    C.sphere(name + "_jaw", 0.08, (0.03, 0, 0.03), sk, scale=(1.0, 0.95, 0.9), parent=head)
    C.sphere(name + "_nose", 0.022, (0.105, 0, 0.08), sk, scale=(0.9, 1.0, 1.1), parent=head)
    for s in (-1, 1):
        C.sphere(name + f"_ear{s}", 0.025, (-0.005, s * 0.095, 0.10), sk, scale=(0.6, 0.4, 1.0), parent=head)
        C.sphere(name + f"_eye{s}", 0.012, (0.095, s * 0.035, 0.115), M["black_plastic"], parent=head)
    if helmet in ("white", "yellow", "blue"):
        hm = M["helmet_" + helmet]
        hs = C.sphere(name + "_helmet", 0.13, (0.0, 0, 0.16), hm, scale=(1.08, 0.95, 0.85), parent=head, rings=8)
        C.cyl(name + "_brim", 0.135, 0.012, (0.02, 0, 0.13), hm, verts=24, parent=head).scale = (1.15, 0.98, 1)
    elif helmet == "welding":
        C.box(name + "_weldmask", (0.06, 0.24, 0.30), (0.12, 0, 0.08), M["black_plastic"], parent=head, bevel=0.03)
        C.box(name + "_weldlens", (0.01, 0.10, 0.05), (0.152, 0, 0.12), C.mat("weld_lens", (0.1, 0.25, 0.1), rough=0.05), parent=head)
        C.sphere(name + "_weldcap", 0.12, (0.0, 0, 0.14), M["black_plastic"], scale=(1.05, 0.95, 0.9), parent=head)
    elif helmet == "hood":
        C.sphere(name + "_hood", 0.14, (0.0, 0, 0.10), M["cloth_white"], scale=(1.05, 0.95, 1.2), parent=head)
        C.box(name + "_visor", (0.02, 0.18, 0.14), (0.14, 0, 0.11), C.mat("visor", (0.3, 0.35, 0.4), rough=0.05, metal=0.5), parent=head)
    else:
        C.sphere(name + "_hair", 0.108, (-0.005, 0, 0.13), C.mat("hair", (0.01, 0.008, 0.006), rough=0.9),
                 scale=(1.05, 0.9, 1.0), parent=head)
        if helmet == "cap":
            C.sphere(name + "_cap", 0.112, (0.0, 0, 0.15), M["cloth_black"], scale=(1.05, 0.95, 0.8), parent=head)
            C.box(name + "_capbill", (0.09, 0.15, 0.01), (0.11, 0, 0.16), M["cloth_black"], parent=head)
    if glasses:
        C.box(name + "_glasses", (0.02, 0.17, 0.035), (0.105, 0, 0.115), C.mat("safety_glass", (0.2, 0.25, 0.3), rough=0.05, metal=0.3), parent=head)
    # arms
    for side, s in (("L", 1), ("R", -1)):
        shp = C.empty(f"{name}_sh{side}", (0, s * 0.215, 0.46), parent=chest); J["sh" + side] = shp
        sleeve = arm_m or sk
        _seg(f"{name}_uarm{side}", 0.055, 0.045, 0.30, sleeve, shp)
        el = C.empty(f"{name}_el{side}", (0, 0, -0.30), parent=shp); J["el" + side] = el
        _seg(f"{name}_farm{side}", 0.045, 0.038, 0.26, arm_m if outfit in ("welder", "painter", "whitecoat", "shopcoat", "coverall") else sk, el)
        hand_m = M["glove"] if outfit in ("coverall", "welder", "painter") else sk
        hd = C.empty(f"{name}_hand{side}", (0, 0, -0.26), parent=el); J["hand" + side] = hd
        C.sphere(f"{name}_handm{side}", 0.05, (0.0, 0, -0.06), hand_m, scale=(0.55, 0.9, 1.5), parent=hd, segs=12, rings=8)
    # legs
    for side, s in (("L", 1), ("R", -1)):
        hp = C.empty(f"{name}_hip{side}", (0, s * 0.095, -0.02), parent=pelvis); J["hip" + side] = hp
        _seg(f"{name}_thigh{side}", 0.085, 0.065, 0.45, leg_m, hp)
        kn = C.empty(f"{name}_knee{side}", (0, 0, -0.45), parent=hp); J["knee" + side] = kn
        _seg(f"{name}_shin{side}", 0.062, 0.048, 0.43, leg_m, kn)
        an = C.empty(f"{name}_ankle{side}", (0, 0, -0.43), parent=kn); J["ankle" + side] = an
        C.box(f"{name}_boot{side}", (0.27, 0.105, 0.10), (0.06, 0, -0.03), M["boot"], parent=an, bevel=0.03)
    J["h"] = h
    return J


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


PELVIS_Z = {"crouch": 0.50, "reach_low": 0.89}


def apply_pose(J, name):
    pose(J, **POSES[name])
    J["pelvis"].location.z = PELVIS_Z.get(name, 0.95)


def add_prop_tablet(J, M, side="L"):
    t = C.box(J["root"].name + "_tablet", (0.02, 0.22, 0.16), (0.03, 0, -0.10), M["screen"], parent=J["hand" + side])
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


def walk(J, waypoints, speed=1.25, f_start=1, fps=30, hold_pose="stand"):
    """Walk along [(x,y),...] starting at f_start. Returns end frame."""
    root = J["root"]
    pts = [Vector((x, y, root.location.z)) for x, y in waypoints]
    f = f_start
    for i, p in enumerate(pts):
        if i > 0:
            f += max(1, int((p - pts[i - 1]).length / speed * fps))
        root.location = p
        root.keyframe_insert("location", frame=f)
        if i < len(pts) - 1:
            d = pts[i + 1] - p
            root.rotation_euler = (0, 0, math.atan2(d.y, d.x))
            root.keyframe_insert("rotation_euler", frame=f)
            root.keyframe_insert("rotation_euler", frame=f + max(1, int((pts[i + 1] - p).length / speed * fps)) - 4)
    f_end = f
    C.set_interp(root, "LINEAR")
    # gait cycle, ~1.05 s per stride at 1.25 m/s
    stride = int(fps * 1.05)
    g = f_start
    while g < f_end:
        for t, sgn in ((0, 1), (stride // 2, -1)):
            key_pose(J, g + t, hipL=(0, -24 * sgn, 0), hipR=(0, 24 * sgn, 0),
                     kneeL=(0, 8 if sgn > 0 else 38, 0), kneeR=(0, 38 if sgn > 0 else 8, 0),
                     shL=(6, 20 * sgn, 0), shR=(-6, -20 * sgn, 0), elL=(0, -15, 0), elR=(0, -15, 0),
                     chest=(0, 3, 4 * sgn))
        g += stride
    key_pose(J, f_end + 6, hipL=(0, 0, 0), hipR=(0, 0, 0), kneeL=(0, 0, 0), kneeR=(0, 0, 0), chest=(0, 0, 0),
             **{k: v for k, v in POSES[hold_pose].items() if k not in ("hipL", "hipR", "kneeL", "kneeR", "chest")})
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

L_UP, L_FORE = 0.30, 0.33          # shoulder->elbow, elbow->palm centre (unscaled)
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


def arm_solve(J, side, target, f=None, root_track=None, pole=None, aim=None, tool_axis=(1, 0, 0)):
    """Return (shoulder rotation, elbow angle, hand rotation|None) putting the palm at world 'target'.
    Without aim the hand stays straight (palm on the forearm line); with aim the hand turns so
    tool_axis points along aim, and the wrist is solved so the rotated palm still lands on target."""
    s = 1 if side == "L" else -1
    Mc = _chest0(J)
    tw = Vector(target)
    if root_track is not None:
        tw = tw - (_track_at(root_track, f) - J["_root0"])
    p = Mc.inverted() @ tw - Vector((0, s * 0.215, 0.46))
    pole = Vector(pole) if pole is not None else Vector((-0.35, s * 0.55, -1.0))
    if aim is None:
        r1, e = _two_bone(p, s, pole, L_FORE)
        return r1, e, None
    dc = (Mc.to_3x3().inverted() @ Vector(aim)).normalized()
    palm = Vector(PALM)
    pw = p.copy()
    for _ in range(4):
        r1, e = _two_bone(pw, s, pole, 0.26)
        Q = r1 @ Quaternion((0, 1, 0), e)
        he = Vector(tool_axis).rotation_difference(Q.inverted() @ dc)
        pw = p - (Q @ he) @ palm
    return r1, e, he


def reach(J, side, frame, target, **kw):
    """Key shoulder/elbow (and hand if aim is given) so the palm is at 'target' at 'frame'."""
    r1, e, he = arm_solve(J, side, target, f=frame, **kw)
    sh, el, hd = J["sh" + side], J["el" + side], J["hand" + side]
    prev = J.get("_prev_sh" + side)
    sh.rotation_euler = r1.to_euler("XYZ", prev) if prev is not None else r1.to_euler("XYZ")
    J["_prev_sh" + side] = sh.rotation_euler.copy()
    sh.keyframe_insert("rotation_euler", frame=frame)
    el.rotation_euler = (0, e, 0)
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
    J["hand" + side].rotation_euler = (0, 0, 0)
    J["hand" + side].keyframe_insert("rotation_euler", frame=frame)
    J["_prev_hd" + side] = J["hand" + side].rotation_euler.copy()


def hold(J, side, f0, f1, fn, step=4, rest_pose="stand", **kw):
    """Keep a palm on a moving/handled point: fn(frame) -> target or (target, aim) or None (let go)."""
    f = f0
    was_free = None
    while True:
        r = fn(f)
        if r is None:
            if was_free is not True:
                rest_arm(J, side, f, rest_pose)
            was_free = True
        else:
            tgt, aim = (r if isinstance(r, tuple) and len(r) == 2 and hasattr(r[0], "__len__") else (r, None))
            reach(J, side, f, tgt, aim=aim, **kw)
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
    px, py, pz = PALM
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
