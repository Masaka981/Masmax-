"""Build the realistic worker body assets from the CC0 MakeHuman base mesh.

Input  (blender/assets/makehuman/, CC0 assets from the MakeHuman / MPFB2 project):
  base.obj, rig.game_engine.json, weights.game_engine.json, african-{male,female}-young.target.gz
Output (blender/assets/):
  human_male.npz, human_female.npz   body mesh fitted to the film's joint rig (rest pose, arms down,
                                     person facing +X, feet on z=0, 1.0 = standard stature),
                                     clothing regions, skin weights per rig joint, finger bones
  human_rig.json                     joint layout of the rig (derived from the male body)

Run with any Python 3 that has numpy:  python3 make_humans.py
"""
import gzip, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "blender", "assets", "makehuman")
OUT = os.path.join(ROOT, "blender", "assets")
CLAV = float(os.environ.get("KP_CLAV", 0.15))     # share of the arm drop taken by the clavicle
SMOOTH = int(os.environ.get("KP_SMOOTH", 10))      # shoulder relaxation iterations
GROW = int(os.environ.get("KP_GROW", 2))
BEND_DIFFUSE = int(os.environ.get("KP_BEND", 12))
NARROW_M = float(os.environ.get("KP_NM", 0.91))
NARROW_F = float(os.environ.get("KP_NF", 0.88))
LIP_DZ = float(os.environ.get("KP_LIPDZ", 0.036))
TAPER_IT = int(os.environ.get("KP_TAPER", 6))     # smoothing passes of the cloth thickness at its edges
LOOSE = float(os.environ.get("KP_LOOSE", 1.0))    # 0 = skin-tight clothing, 1 = loose work clothing
DRAPE_IT = int(os.environ.get("KP_DRAPE", 14))    # smoothing passes that take the anatomy out of the cloth
HEM_DZ = float(os.environ.get("KP_HEM", 0.075))   # trouser hem above the ankle joint (inside the boot shaft)
BEND_MIX = float(os.environ.get("KP_MIX", 0.8))       # 1 = rotation-blended bend, 0 = plain linear blend
STATURE = 1.76          # metres for the reference (h = 1.0) worker

# material slots (people.py relies on this order)
SKIN, TOP, SLEEVE, LEGS, HAND, BOOT, HAIR, SCLERA, IRIS, VEST, STRIPE, LIPS = range(12)

FINGERS = ["thumb", "index", "middle", "ring", "pinky"]


def load_obj(path):
    V, groups, faces, cur = [], {}, [], None
    for line in open(path):
        if line.startswith("v "):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("g "):
            cur = line.split()[1]
        elif line.startswith("f "):
            idx = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
            groups.setdefault(cur, []).append(len(faces))
            faces.append(idx)
    return np.array(V), groups, faces


def load_target(path, n):
    d = np.zeros((n, 3))
    for line in gzip.open(path, "rt"):
        p = line.split()
        if len(p) == 4 and p[0].isdigit():
            d[int(p[0])] = [float(x) for x in p[1:]]
    return d


def to_film(v):
    """MakeHuman (decimetres, Y up, facing +Z) -> film (metres, Z up, facing +X, left = +Y)."""
    return np.stack([v[:, 2], v[:, 0], v[:, 1]], axis=1) * 0.1


def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    v = np.cross(a, b); c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


def partial_rot(Rm, t):
    """Rotation by the fraction t of Rm's angle about the same axis."""
    c = max(-1.0, min(1.0, (np.trace(Rm) - 1) / 2))
    ang = np.arccos(c)
    if ang < 1e-6:
        return np.eye(3)
    ax = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0], Rm[1, 0] - Rm[0, 1]]) / (2 * np.sin(ang))
    a = ang * t
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def frame_from(y, z_hint):
    """Rotation matrix whose columns are X, Y, Z with Y along y and Z as close as possible to z_hint."""
    y = y / np.linalg.norm(y)
    z = z_hint - np.dot(z_hint, y) * y
    z /= np.linalg.norm(z)
    x = np.cross(y, z)
    return np.stack([x, y, z], axis=1)


def align_two(d_src, k_src, d_dst, k_dst):
    """Rotation taking direction d_src -> d_dst while k_src (a second, roughly orthogonal axis) -> k_dst."""
    A = frame_from(d_src, k_src)
    B = frame_from(d_dst, k_dst)
    return B @ A.T


def build(gender, V0, groups, faces, rig_json, wjson, rig=None):
    n = len(V0)
    V = V0 + load_target(os.path.join(SRC, f"african-{gender}-young.target.gz"), n)
    P = to_film(V)

    P_raw = P.copy()

    def joint(name):
        vs = sorted({i for f in groups["joint-" + name] for i in faces[f]})
        return P_raw[vs].mean(axis=0)

    body_faces = groups["body"]
    eye_faces = groups["helper-l-eye"] + groups["helper-r-eye"]
    used = sorted({i for f in body_faces + eye_faces for i in faces[f]})
    zmin = P[sorted({i for f in body_faces for i in faces[f]}), 2].min()
    ztop = P[sorted({i for f in body_faces for i in faces[f]}), 2].max()
    scale = STATURE / (ztop - zmin) if gender == "male" else rig["female_scale"]
    off = np.array([0.0, 0.0, -zmin])
    P = (P + off) * scale

    def J(name):
        return (joint(name) + off) * scale

    # ---------------------------------------------------------------- MakeHuman joints
    mh = {"pelvis": J("pelvis"), "neck": J("neck"), "head": J("head"), "head2": J("head-2")}
    for s, side in (("l", "L"), ("r", "R")):
        mh["sh" + side] = J(f"{s}-shoulder"); mh["el" + side] = J(f"{s}-elbow"); mh["hand" + side] = J(f"{s}-hand")
        mh["hip" + side] = J(f"{s}-upper-leg"); mh["knee" + side] = J(f"{s}-knee"); mh["ankle" + side] = J(f"{s}-ankle")
        mh["toe" + side] = J(f"{s}-foot-1")
        for k in range(1, 6):
            for m in range(1, 5):
                mh[f"f{side}{k}{m}"] = J(f"{s}-finger-{k}-{m}")
        mh["eye" + side] = J(f"{s}-eye")

    # ---------------------------------------------------------------- rig layout (from the male body)
    if rig is None:
        sh_y = (mh["shL"][1] - mh["shR"][1]) / 2
        hip_y = (mh["hipL"][1] - mh["hipR"][1]) / 2
        L_up = (np.linalg.norm(mh["shL"] - mh["elL"]) + np.linalg.norm(mh["shR"] - mh["elR"])) / 2
        L_fa = (np.linalg.norm(mh["elL"] - mh["handL"]) + np.linalg.norm(mh["elR"] - mh["handR"])) / 2
        L_th = (np.linalg.norm(mh["hipL"] - mh["kneeL"]) + np.linalg.norm(mh["hipR"] - mh["kneeR"])) / 2
        L_sh = (np.linalg.norm(mh["kneeL"] - mh["ankleL"]) + np.linalg.norm(mh["kneeR"] - mh["ankleR"])) / 2
        ankle_z = (mh["ankleL"][2] + mh["ankleR"][2]) / 2
        hip_dz = (mh["hipL"][2] + mh["hipR"][2]) / 2 - mh["pelvis"][2]
        pelvis_z = ankle_z + L_sh + L_th - hip_dz
        rig = dict(pelvis_z=pelvis_z, hip_y=hip_y, hip_dz=hip_dz, L_thigh=L_th, L_shin=L_sh,
                   neck_dz=mh["neck"][2] - mh["pelvis"][2], head_dz=mh["head"][2] - mh["neck"][2],
                   sh_dz=(mh["shL"][2] + mh["shR"][2]) / 2 - mh["pelvis"][2],
                   L_up=L_up, L_fore=L_fa, ankle_z=ankle_z, stature=STATURE)
    R = rig
    # narrower shoulder joints than MakeHuman's (its arms-out A-pose joint sits outside the real
    # glenohumeral centre once the arm hangs): target bideltoid breadth ~0.48 m (men) / ~0.43 m (women)
    sh_key = "sh_y" if gender == "male" else "sh_y_female"
    if sh_key not in R:
        R[sh_key] = (mh["shL"][1] - mh["shR"][1]) / 2 * (NARROW_M if gender == "male" else NARROW_F)
    pz = R["pelvis_z"]
    tgt = {"pelvis": np.array([0, 0, pz]), "chest": np.array([0, 0, pz]),
           "neck": np.array([0, 0, pz + R["neck_dz"]]), "head": np.array([0, 0, pz + R["neck_dz"] + R["head_dz"]])}
    for side, s in (("L", 1), ("R", -1)):
        sh = np.array([0, s * R[sh_key], pz + R["sh_dz"]])
        tgt["sh" + side] = sh
        tgt["el" + side] = sh - [0, 0, R["L_up"]]
        tgt["hand" + side] = sh - [0, 0, R["L_up"] + R["L_fore"]]
        hp = np.array([0, s * R["hip_y"], pz + R["hip_dz"]])
        tgt["hip" + side] = hp
        tgt["knee" + side] = hp - [0, 0, R["L_thigh"]]
        tgt["ankle" + side] = hp - [0, 0, R["L_thigh"] + R["L_shin"]]

    # ---------------------------------------------------------------- per-joint rigid fit (MakeHuman -> rig rest)
    down = np.array([0.0, 0, -1])
    T = {}

    def put(name, Rm, pivot_mh, pivot_rig):
        T[name] = (Rm, pivot_mh, pivot_rig)

    put("pelvis", np.eye(3), mh["pelvis"], tgt["pelvis"])
    put("chest", np.eye(3), mh["pelvis"], tgt["chest"])
    put("neck", np.eye(3), mh["neck"], tgt["neck"])
    put("head", np.eye(3), mh["head"], tgt["head"])
    for side in ("L", "R"):
        knuck = mh[f"f{side}51"] - mh[f"f{side}21"]          # index -> pinky knuckle line (finger-2 = index, finger-5 = little)
        fing = mh[f"f{side}31"] - mh["hand" + side]
        # arm chain: point down, knuckle line (index->pinky) to -X  => palm faces the thigh, thumb forward
        Ru = align_two(mh["el" + side] - mh["sh" + side], -knuck, down, np.array([1.0, 0, 0]))
        Rf = align_two(mh["hand" + side] - mh["el" + side], -knuck, down, np.array([1.0, 0, 0]))
        Rh = align_two(fing, -knuck, down, np.array([1.0, 0, 0]))
        put("sh" + side, Ru, mh["sh" + side], tgt["sh" + side])
        # the clavicle / acromion takes ~30 % of the arm's drop from the A-pose (real shoulder girdle), so
        # the deltoid is not rotated out into a pad; fit-only group, merged into the chest afterwards
        clav = J(f"{side.lower()}-clavicle")
        put("clav" + side, partial_rot(Ru, CLAV), clav, clav + (tgt["chest"] - mh["pelvis"]))
        put("el" + side, Rf, mh["el" + side], tgt["el" + side])
        put("hand" + side, Rh, mh["hand" + side], tgt["hand" + side])
        put("hip" + side, rot_between(mh["knee" + side] - mh["hip" + side], down), mh["hip" + side], tgt["hip" + side])
        put("knee" + side, rot_between(mh["ankle" + side] - mh["knee" + side], down), mh["knee" + side], tgt["knee" + side])
        put("ankle" + side, np.eye(3), mh["ankle" + side], tgt["ankle" + side])
        for k, fn in enumerate(FINGERS, start=1):
            for m in range(1, 4):
                put(f"{fn}{m}{side}", Rh, mh["hand" + side], tgt["hand" + side])

    # ---------------------------------------------------------------- weights
    bone_map = {"Root": "pelvis", "pelvis": "pelvis", "spine_01": "chest", "spine_02": "chest", "spine_03": "chest",
                "clavicle_l": "clavL", "clavicle_r": "clavR", "neck_01": "neck", "head": "head"}
    for s, side in (("l", "L"), ("r", "R")):
        bone_map.update({f"upperarm_{s}": "sh" + side, f"lowerarm_{s}": "el" + side, f"hand_{s}": "hand" + side,
                         f"thigh_{s}": "hip" + side, f"calf_{s}": "knee" + side, f"foot_{s}": "ankle" + side,
                         f"ball_{s}": "ankle" + side})
        for fn in FINGERS:
            for m in range(1, 4):
                bone_map[f"{fn}_0{m}_{s}"] = f"{fn}{m}{side}"
    gnames = list(T.keys())
    gi = {g: i for i, g in enumerate(gnames)}
    W = np.zeros((n, len(gnames)))
    for b, lst in wjson["weights"].items():
        for vi, w in lst:
            W[vi, gi[bone_map[b]]] += w
    eye_vs = sorted({i for f in eye_faces for i in faces[f]})
    W[eye_vs] = 0; W[eye_vs, gi["head"]] = 1
    s = W.sum(1); W[s == 0, gi["chest"]] = 1; W /= W.sum(1, keepdims=True)

    # ---------------------------------------------------------------- linear-blend fit to the rig rest pose
    out = np.zeros_like(P)
    for g, (Rm, pm, pr) in T.items():
        w = W[:, gi[g]][:, None]
        if w.max() == 0:
            continue
        out += w * ((P - pm) @ Rm.T + pr)
    P2 = out

    # ---------------------------------------------------------------- shoulder: rotation-blended bend
    # Linear blending of the 45 deg A-pose -> arms-down rotation collapses the top of the shoulder and
    # leaves a squared deltoid. Around the shoulder joint the arm rotation is instead interpolated as a
    # rotation (angle fraction s, a smooth field diffused from the skin weights) about the joint centre,
    # like dual-quaternion skinning: the deltoid rolls over the acromion and keeps its round volume.
    adj_i0, adj_j0 = [], []
    for f in [faces[k] for k in groups["body"]]:
        for a, b in zip(f, f[1:] + f[:1]):
            adj_i0 += [a, b]; adj_j0 += [b, a]
    adj_i0, adj_j0 = np.array(adj_i0), np.array(adj_j0)
    deg0 = np.bincount(adj_i0, minlength=n).astype(float)
    for side in ("L", "R"):
        Ru_, pm_, pr_ = T["sh" + side]
        lower = W[:, gi["el" + side]] + W[:, gi["hand" + side]] + sum(W[:, gi[f"{fn}{m}{side}"]] for fn in FINGERS for m in range(1, 4))
        sfield = W[:, gi["sh" + side]] + lower
        for _ in range(BEND_DIFFUSE):
            nb = np.zeros(n); np.add.at(nb, adj_i0, sfield[adj_j0])
            sfield = np.where(deg0 > 0, 0.5 * sfield + 0.5 * nb / np.maximum(deg0, 1), sfield)
        sfield = np.clip(sfield, 0, 1)
        dist = np.linalg.norm(P - pm_, axis=1)
        region = (dist < 0.26) & (lower < 0.02) & (W[:, gi["neck"]] + W[:, gi["head"]] < 0.05)
        region &= np.sign(P[:, 1] - 0.0) == (1 if side == "L" else -1)
        fade = np.clip((0.26 - dist) / 0.08, 0, 1) * BEND_MIX
        cpiv = mh["pelvis"]; ctr = tgt["chest"] - mh["pelvis"]
        for i in np.where(region)[0]:
            sv = sfield[i] * sfield[i] * (3 - 2 * sfield[i])
            Rp = partial_rot(Ru_, sv)
            q = (P[i] - pm_) @ Rp.T + pm_ + (1 - sv) * ctr + sv * (pr_ - pm_)
            P2[i] = fade[i] * q + (1 - fade[i]) * P2[i]

    # ---------------------------------------------------------------- shoulder band relaxation
    # Laplacian smoothing where the arm blends into the torso removes the pinch / bulge left by the
    # large A-pose -> arms-down rotation (deltoid, armpit, trapezius slope).
    adj_i, adj_j = [], []
    for f in [faces[k] for k in groups["body"]]:
        for a, b in zip(f, f[1:] + f[:1]):
            adj_i += [a, b]; adj_j += [b, a]
    adj_i, adj_j = np.array(adj_i), np.array(adj_j)
    deg = np.bincount(adj_i, minlength=n).astype(float)
    band = np.zeros(n)
    for side in ("L", "R"):
        wa = W[:, gi["sh" + side]]
        wt = W[:, gi["chest"]] + W[:, gi["clav" + side]]
        band = np.maximum(band, np.clip(4 * wa * wt / np.maximum(wa + wt, 1e-6) ** 2, 0, 1) * ((wa + wt) > 0.6))
    # grow the band a little so the smoothing fades out
    for _ in range(GROW):
        nb = np.zeros(n); np.add.at(nb, adj_i, band[adj_j])
        band = np.maximum(band, 0.6 * nb / np.maximum(deg, 1))
    band[deg == 0] = 0
    for _ in range(SMOOTH):
        avg = np.zeros_like(P2); np.add.at(avg, adj_i, P2[adj_j])
        avg /= np.maximum(deg, 1)[:, None]
        P2 = P2 + (0.5 * band)[:, None] * (avg - P2)
    # fit-only clavicle groups -> chest (the film rig has no clavicle bone)
    for side in ("L", "R"):
        W[:, gi["chest"]] += W[:, gi["clav" + side]]
    keep = [g for g in gnames if not g.startswith("clav")]
    W = W[:, [gi[g] for g in keep]]
    gnames = keep
    gi = {g: i for i, g in enumerate(gnames)}

    # ---------------------------------------------------------------- subset, regions
    remap = -np.ones(n, int); remap[used] = np.arange(len(used))
    Vs, Ws = P2[used], W[used]
    flist = [faces[f] for f in body_faces] + [faces[f] for f in eye_faces]
    is_eye = np.array([False] * len(body_faces) + [True] * len(eye_faces))
    dom = Ws.argmax(1)
    gname = np.array(gnames)[dom]
    neck_z = tgt["neck"][2]; head_z = tgt["head"][2]; pel_z = tgt["pelvis"][2]
    sh_z = tgt["shL"][2]
    eye_mid = ((J("l-eye") + J("r-eye")) / 2 - mh["head"]) @ T["head"][0].T + tgt["head"]
    mat = np.zeros(len(flist), int)
    for i, f in enumerate(flist):
        ids = remap[f]
        c = Vs[ids].mean(0)
        if is_eye[i]:
            cen = eye_mid.copy(); cen[1] = np.sign(c[1]) * abs(eye_mid[1] - tgt["head"][1]) if False else c[1]
            mat[i] = SCLERA
            continue
        g = gname[ids]
        vals, cnt = np.unique(g, return_counts=True)
        G = vals[cnt.argmax()]
        if G.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")):
            m = HAND
        elif G.startswith("ankle") or (G.startswith("knee") and c[2] < tgt["ankleL"][2] + HEM_DZ):
            m = BOOT
        elif G.startswith(("knee", "hip")) or G == "pelvis":
            m = LEGS if c[2] < pel_z + 0.06 else TOP
        elif G.startswith("el"):
            m = SLEEVE if c[2] < tgt["elL"][2] - 0.02 or True else TOP
        elif G.startswith("sh"):
            m = TOP
        elif G == "chest":
            m = TOP if c[2] < neck_z - 0.012 else SKIN
        else:   # neck / head
            m = SKIN
            if G == "neck" and c[2] < neck_z - 0.012:
                m = TOP
            if G == "head":
                rel = c - tgt["head"]
                er = eye_mid - tgt["head"]
                # short hair: skull above the brow line, behind the forehead / temples
                if rel[2] > er[2] + 0.045 - 0.25 * max(0.0, -(rel[0] - 0.02)) and rel[0] < er[0] - 0.005:
                    m = HAIR
                if rel[2] > er[2] + 0.075:
                    m = HAIR
                if rel[0] < er[0] - 0.10 and rel[2] > er[2] - 0.05:
                    m = HAIR
        mat[i] = m
    # vest (hi-viz) over the torso; two reflective stripes
    for i, f in enumerate(flist):
        if mat[i] != TOP:
            continue
        ids = remap[f]; c = Vs[ids].mean(0)
        G = gname[ids][0]
        if G in ("chest",) and pel_z + 0.06 < c[2] < sh_z + 0.05:
            mat[i] = VEST          # the vest's exact edges and stripes are cut in the shader (generated z)
    # eyes: iris where the eyeball faces forward
    for i, f in enumerate(flist):
        if not is_eye[i]:
            continue
        ids = remap[f]
        c = Vs[ids].mean(0)
        side_c = Vs[[remap[v] for v in f]].mean(0)
    eyes = {}
    for side, gname_e in (("L", "helper-l-eye"), ("R", "helper-r-eye")):
        vs = remap[sorted({i for f in groups[gname_e] for i in faces[f]})]
        cen = Vs[vs].mean(0); eyes[side] = cen
    k0 = len(body_faces)
    for j, f in enumerate([faces[f] for f in eye_faces]):
        ids = remap[f]
        c = Vs[ids].mean(0)
        side = "L" if c[1] > 0 else "R"
        d = c - eyes[side]
        d /= np.linalg.norm(d) + 1e-9
        mat[k0 + j] = IRIS if d[0] > 0.86 else SCLERA

    # lips: small region in front of the mouth
    mouth = (J("mouth") - mh["head"]) @ T["head"][0].T + tgt["head"]
    for i, f in enumerate(flist):
        if mat[i] != SKIN or is_eye[i]:
            continue
        c = Vs[remap[f]].mean(0)
        d = c - mouth
        d[2] += LIP_DZ                 # MakeHuman's 'mouth' joint sits at the nose base: lips are lower
        if abs(d[1]) < 0.025 and abs(d[2]) < 0.0085 and d[0] > -0.012:
            mat[i] = LIPS

    # ---------------------------------------------------------------- clothing thickness (offset along normals)
    nrm = np.zeros_like(Vs)
    for f in flist:
        ids = remap[f]
        p = Vs[ids]
        nrm[ids] += np.cross(p[1] - p[0], p[2] - p[0])
        if len(ids) == 4:
            nrm[ids] += np.cross(p[2] - p[0], p[3] - p[0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    # Loose work clothing: the cloth surface is (1) smoothed so it no longer follows the anatomy (no
    # moulded seat, chest or calves), (2) offset along the normals, and (3) hung straight: trouser legs
    # and sleeves keep a minimum radius round their limb axis, so they fall as tubes of fabric instead of
    # a second skin. The boot region is pulled inside the separate safety-boot mesh (people.py).
    th = 0.006 + 0.009 * LOOSE
    inflate = {TOP: th, SLEEVE: th - 0.001, LEGS: th + 0.001, BOOT: 0.0, VEST: th + 0.005, STRIPE: th + 0.0055,
               HAIR: 0.004}
    nb = [[] for _ in range(len(Vs))]
    for f in flist:
        ids = remap[f]
        for a_, b_ in zip(ids, np.roll(ids, 1)):
            nb[a_].append(b_); nb[b_].append(a_)
    nb = [np.unique(q) for q in nb]
    CLOTH = (TOP, SLEEVE, LEGS, VEST, STRIPE)
    vcloth = np.zeros(len(Vs), bool); vother = np.zeros(len(Vs), bool)
    for i, f in enumerate(flist):
        ids = remap[f]
        if mat[i] in CLOTH:
            vcloth[ids] = True
        else:
            vother[ids] = True
    inner = vcloth & ~vother
    if DRAPE_IT > 0 and LOOSE > 0:
        # Taubin (lambda|mu) smoothing keeps the volume while it removes the anatomical detail
        for it in range(2 * DRAPE_IT):
            k = 0.5 if it % 2 == 0 else -0.53
            avg = np.array([Vs[q].mean(0) if len(q) else Vs[i] for i, q in enumerate(nb)])
            Vs = np.where(inner[:, None], Vs + k * LOOSE * (avg - Vs), Vs)
    # pull the body's feet and ankles inside the boot (the boot object is the visible footwear)
    vboot = np.zeros(len(Vs), bool)
    for i, f in enumerate(flist):
        if mat[i] == BOOT:
            vboot[remap[f]] = True
    vboot &= ~vcloth
    floor_z = tgt["ankleL"][2] - R["ankle_z"]
    for side, s in (("L", 1), ("R", -1)):
        sel = vboot & (np.sign(Vs[:, 1]) == s)
        ax = np.array([0.0, s * R["hip_y"]])
        Vs[sel, 0] = ax[0] + 0.02 + (Vs[sel, 0] - ax[0] - 0.02) * 0.86
        Vs[sel, 1] = ax[1] + 0.006 * s + (Vs[sel, 1] - ax[1] - 0.006 * s) * 0.80
        Vs[sel, 2] = np.maximum(Vs[sel, 2], floor_z + 0.03)
    nrm = np.zeros_like(Vs)                       # normals of the smoothed surface
    for f in flist:
        ids = remap[f]
        p = Vs[ids]
        nrm[ids] += np.cross(p[1] - p[0], p[2] - p[0])
        if len(ids) == 4:
            nrm[ids] += np.cross(p[2] - p[0], p[3] - p[0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    push = np.zeros(len(Vs))
    for i, f in enumerate(flist):
        a = inflate.get(mat[i], 0.0)
        ids = remap[f]
        push[ids] = np.maximum(push[ids], a)
    # taper the thickness across each cloth edge (neckline, cuffs, ankles): a hard step at the material
    # boundary showed as a ridge round the neck and a ragged edge at the sleeve cuff
    edge = np.array([len(q) > 0 and np.ptp(push[q]) > 1e-6 for q in nb])
    zone = edge.copy()
    for _ in range(3):
        zone = zone | np.array([zone[q].any() if len(q) else False for q in nb])
    for _ in range(TAPER_IT):
        avg = np.array([push[q].mean() if len(q) else push[i] for i, q in enumerate(nb)])
        push = np.where(zone, avg, push)
    Vs = Vs + nrm * push[:, None]
    if LOOSE > 0:
        # fabric falls from the highest protrusion instead of following the body under it: the front
        # from the chest, the back from the shoulder blades, the trouser seat from the buttocks
        def drape(sel, sign, slope, reach, win=0.05, up=False):
            idx = np.where(sel)[0]
            P_ = Vs[idx]
            newx = P_[:, 0].copy()
            for k0 in range(0, len(idx), 512):
                Q = P_[k0:k0 + 512]
                dy = np.abs(Q[:, None, 1] - P_[None, :, 1])
                dz = P_[None, :, 2] - Q[:, None, 2]
                if up:
                    dz = -dz
                ok = (dy < win) & (dz > 0) & (dz < reach)
                cand = sign * P_[None, :, 0] - slope * dz - 0.6 * dy
                cand = np.where(ok, cand, -1e9).max(1)
                newx[k0:k0 + 512] = sign * np.maximum(sign * Q[:, 0], cand)
            Vs[idx, 0] = newx
        V_pre = Vs.copy()
        torso_g = np.isin(gname, ["chest", "pelvis", "hipL", "hipR", "neck"])
        vtop = np.zeros(len(Vs), bool); vleg2 = np.zeros(len(Vs), bool)
        for i, f in enumerate(flist):
            if mat[i] in (TOP, VEST, STRIPE):
                vtop[remap[f]] = True
            if mat[i] == LEGS:
                vleg2[remap[f]] = True
        # less moulded: the seat and (women) the bust stand out less under work cloth
        zb = tgt["hipL"][2] - 0.06
        wseat = np.clip(1 - np.abs(Vs[:, 2] - zb) / 0.20, 0, 1) * (Vs[:, 0] < 0) * (vleg2 | vtop) * ~vother
        Vs[:, 0] *= 1 - 0.27 * wseat
        if gender == "female":
            zc = sh_z - 0.17
            wb = np.clip(1 - np.abs(Vs[:, 2] - zc) / 0.13, 0, 1) * (Vs[:, 0] > 0) * vtop * ~vother * torso_g
            Vs[:, 0] *= 1 - 0.13 * wb
        tz = (Vs[:, 2] > pel_z - 0.05) & (Vs[:, 2] < sh_z - 0.02) & torso_g & ~vother
        drape(vtop & tz & (Vs[:, 0] > 0.0), 1, 0.30, 0.30)
        drape(vtop & tz & (Vs[:, 0] < 0.0), -1, 0.30, 0.30)
        sz = (Vs[:, 2] > tgt["kneeL"][2]) & (Vs[:, 2] < pel_z + 0.08) & ~vother
        for s_ in (1, -1):
            drape(vleg2 & sz & (Vs[:, 0] < 0.0) & (np.sign(Vs[:, 1]) == s_), -1, 0.22, 0.35)
        # the back runs straight from the seat up to the shoulder blades (no lumbar hollow)
        bz = (Vs[:, 2] > tgt["hipL"][2] - 0.10) & (Vs[:, 2] < sh_z - 0.05) & (Vs[:, 0] < 0.0) & ~vother & (torso_g)
        drape((vtop | vleg2) & bz, -1, 0.25, 0.30, up=True)
        # relax the draped cloth (no creases where the drape meets the undraped surface)
        moved = np.linalg.norm(Vs - V_pre, axis=1) > 5e-4
        zone2 = moved.copy()
        for _ in range(2):
            zone2 = zone2 | np.array([zone2[q].any() if len(q) else False for q in nb])
        zone2 &= inner
        for _ in range(6):
            avg = np.array([Vs[q].mean(0) if len(q) else Vs[i] for i, q in enumerate(nb)])
            Vs = np.where(zone2[:, None], 0.5 * Vs + 0.5 * avg, Vs)

        def hang(sel, axis_xy, rmin_of_z):
            """Minimum radius round a vertical limb axis (rest pose): the fabric tube hangs straight."""
            d = Vs[sel, :2] - axis_xy
            r = np.linalg.norm(d, axis=1) + 1e-9
            rm = rmin_of_z(Vs[sel, 2])
            sc = np.maximum(1.0, rm / r)
            Vs[sel, :2] = axis_xy + d * sc[:, None]
        gsc = 1.0 if gender == "male" else 0.95
        ank, kn = tgt["ankleL"][2], tgt["kneeL"][2]
        crotch = tgt["hipL"][2] - 0.10
        vlegs = np.zeros(len(Vs), bool)
        vsl = np.zeros(len(Vs), bool)
        for i, f in enumerate(flist):
            if mat[i] == LEGS:
                vlegs[remap[f]] = True
            if mat[i] in (SLEEVE, TOP):
                vsl[remap[f]] = True
        for side, s in (("L", 1), ("R", -1)):
            sel = vlegs & (np.sign(Vs[:, 1]) == s) & (Vs[:, 2] < crotch)
            # axis: per-height centre of the trouser leg (the shin sits behind the knee line)
            zz = Vs[sel, 2]; bins = np.linspace(zz.min(), zz.max(), 14)
            cx = np.array([Vs[sel][(zz >= a) & (zz <= b), 0].mean() for a, b in zip(bins, bins[1:])])
            cz = 0.5 * (bins[1:] + bins[:-1])
            cxs = np.convolve(np.pad(cx, 2, mode="edge"), np.ones(5) / 5, mode="valid")
            idx = np.where(sel)[0]
            for j in idx:
                axis_xy = np.array([np.interp(Vs[j, 2], cz, cxs), s * (R["hip_y"] + 0.004)])
                t = np.clip((Vs[j, 2] - ank) / (crotch - ank), 0, 1)
                rm = gsc * (0.071 + 0.008 * t) * (0.15 + 0.85 * np.clip((kn + 0.25 - Vs[j, 2]) / 0.25, 0, 1))
                d = Vs[j, :2] - axis_xy; r = np.linalg.norm(d) + 1e-9
                if r < rm:
                    Vs[j, :2] = axis_xy + d * (rm / r)
            # sleeves: upper arm and forearm (below the deltoid), arms hang straight down at rest
            ys = tgt["sh" + side][1]
            sel = vsl & np.isin(gname, ["sh" + side, "el" + side]) & (Vs[:, 2] < sh_z - 0.10)
            idx = np.where(sel)[0]
            zz = Vs[sel, 2]; bins = np.linspace(zz.min(), zz.max(), 10)
            cxa = np.array([Vs[sel][(zz >= a) & (zz <= b), 0].mean() for a, b in zip(bins, bins[1:])])
            cya = np.array([Vs[sel][(zz >= a) & (zz <= b), 1].mean() for a, b in zip(bins, bins[1:])])
            cz = 0.5 * (bins[1:] + bins[:-1])
            hz, ez_ = tgt["hand" + side][2], tgt["el" + side][2]
            for j in idx:
                axis_xy = np.array([np.interp(Vs[j, 2], cz, cxa), np.interp(Vs[j, 2], cz, cya)])
                t = np.clip((Vs[j, 2] - hz) / (sh_z - 0.10 - hz), 0, 1)
                rm = gsc * (0.040 + 0.014 * t)
                rm *= np.clip((Vs[j, 2] - hz - 0.01) / 0.03, 0, 1)        # the cuff closes onto the wrist
                d = Vs[j, :2] - axis_xy; r = np.linalg.norm(d) + 1e-9
                if r < rm:
                    Vs[j, :2] = axis_xy + d * (rm / r)

    # ---------------------------------------------------------------- finger bones (rest, in rig space)
    def fitp(p, g):
        Rm, pm, pr = T[g]
        return (p - pm) @ Rm.T + pr
    fb = {}
    for side, s in (("L", 1), ("R", -1)):
        palm = np.array([0.0, -s, 0.0])          # palm faces the body centre-line
        for k, fn in enumerate(FINGERS, start=1):
            for m in range(1, 4):
                h0 = fitp(mh[f"f{side}{k}{m}"], "hand" + side)
                h1 = fitp(mh[f"f{side}{k}{m + 1}"], "hand" + side)
                z = palm if fn != "thumb" else (palm + np.array([-0.6, 0, 0]))   # thumb flexes across the palm, toward the little finger
                fb[f"{fn}{m}{side}"] = dict(head=h0.tolist(), tail=h1.tolist(), z=z.tolist(),
                                          parent=("hand" + side) if m == 1 else f"{fn}{m - 1}{side}")

    flat = np.concatenate([remap[f] for f in flist])
    counts = np.array([len(f) for f in flist])
    head_v = Vs[gname == "head"] if False else Vs[(Ws[:, gi["head"]] > 0.5)]
    hl = head_v - tgt["head"]
    def ring(z, groups_ok, tol=0.012):
        sel = (np.abs(Vs[:, 2] - z) < tol) & np.isin(gname, groups_ok)
        q = Vs[sel]
        return [float(q[:, 0].min()), float(q[:, 0].max()), float(np.abs(q[:, 1]).max())]
    dims_extra = dict(neck_ring=ring(neck_z - 0.01, ["neck"]), collar_ring=ring(neck_z - 0.03, ["neck", "chest"], 0.006), waist_ring=ring(pel_z + 0.06, ["chest", "pelvis"]),
                      neck_z=float(neck_z), waist_z=float(pel_z + 0.06), vest_z=[float(pel_z + 0.10), float(sh_z + 0.02)],
                      stripes=[float(pel_z + 0.20), float(pel_z + 0.33)], zmin=float(Vs[:, 2].min()), zmax=float(Vs[:, 2].max()),
                      xmin=float(Vs[:, 0].min()), xmax=float(Vs[:, 0].max()), ymax=float(np.abs(Vs[:, 1]).max()))
    dims = dict(**dims_extra, head_top=float(hl[:, 2].max()), head_front=float(hl[:, 0].max()), head_back=float(hl[:, 0].min()),
                head_half_w=float(np.abs(hl[:, 1]).max()), eye_z=float((eye_mid - tgt["head"])[2]),
                eye_x=float((eye_mid - tgt["head"])[0]))
    np.savez_compressed(os.path.join(OUT, f"human_{gender}.npz"), verts=Vs.astype(np.float32), loops=flat.astype(np.int32),
                        counts=counts.astype(np.int32), mat=mat.astype(np.int8), weights=Ws.astype(np.float32),
                        groups=np.array(gnames), fingers=json.dumps(fb), dims=json.dumps(dims))
    sel = (Vs[:, 2] > sh_z - 0.14) & (Vs[:, 2] < sh_z + 0.03)
    print(gender, "verts", len(Vs), "faces", len(flist), "height", round(float(Vs[:, 2].max()), 3),
          "bideltoid", round(float(2 * np.abs(Vs[sel, 1]).max()), 3))
    return rig


def main():
    V0, groups, faces = load_obj(os.path.join(SRC, "base.obj"))
    rig_json = json.load(open(os.path.join(SRC, "rig.game_engine.json")))
    wjson = json.load(open(os.path.join(SRC, "weights.game_engine.json")))
    rig = build("male", V0, groups, faces, rig_json, wjson)
    rig["female_scale"] = rig["stature"] / 1.76 * 0.97 * STATURE / STATURE * (1.76 / 1.0) / 1.76 * 1.0
    # female body fitted to the same joint layout (the fit stretches it gently to the rig)
    V = V0 + load_target(os.path.join(SRC, "african-female-young.target.gz"), len(V0))
    P = to_film(V)
    bf = sorted({i for f in groups["body"] for i in faces[f]})
    rig["female_scale"] = 1.70 / (P[bf, 2].max() - P[bf, 2].min())
    build("female", V0, groups, faces, rig_json, wjson, rig)
    json.dump({k: float(v) for k, v in rig.items()}, open(os.path.join(OUT, "human_rig.json"), "w"), indent=1)
    print(json.dumps(rig, indent=1, default=float))


if __name__ == "__main__":
    main()
