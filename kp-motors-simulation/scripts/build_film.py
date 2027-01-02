"""Build the complete KP MOTORS film scene (environment, equipment, vehicles, workforce,
process animation and all cameras) and save it as blender/kp_motors_film.blend.

Run:  python build_film.py            (needs the 'bpy' module, Blender 5.x)
Timeline: 30 fps, frames 1-5280 (see SHOTS below and docs/02_storyboard.md).
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
from kp import common as C, scene as S, factory as F, vehicle as V, equipment as E, people as P, ik
from kp import human_body as HB

ROOT = C.ROOT
OUT_BLEND = os.path.join(ROOT, "blender", "kp_motors_film.blend")
FPS = 30

# shot table: name, first frame, last frame, camera object name
SHOTS = [
    ("S01-S05 drone + walkthrough", 1, 1680, "CAM_A_drone"),
    ("S06 raw materials", 1681, 1920, "CAM_S06"),
    ("S07a laser", 1921, 2080, "CAM_S07a"),
    ("S07b press brake", 2081, 2240, "CAM_S07b"),
    ("S07c machining", 2241, 2400, "CAM_S07c"),
    ("S08 body fabrication", 2401, 2700, "CAM_S08"),
    ("S09a robot cell wide", 2701, 2880, "CAM_S09a"),
    ("S09b torch close-up", 2881, 3000, "CAM_S09b"),
    ("S09c supervisor", 3001, 3120, "CAM_S09c"),
    ("S10 mechanical assembly", 3121, 3540, "CAM_S10"),
    ("S11 paint", 3541, 3900, "CAM_S11"),
    ("S12a cab marriage", 3901, 4060, "CAM_S12a"),
    ("S12b wheels", 4061, 4200, "CAM_S12b"),
    ("S12c box body", 4201, 4380, "CAM_S12c"),
    ("S13a QC alignment", 4381, 4500, "CAM_S13a"),
    ("S13b QC door gap", 4501, 4620, "CAM_S13b"),
    ("S13c QC sign-off", 4621, 4740, "CAM_S13c"),
    ("S14 final reveal", 4741, 5160, "CAM_S14"),
    ("END emblem", 5161, 5280, "CAM_END"),
]
LAST = 5280

# Inserted shots (revision 5). They are rendered separately with a camera override (render.py --camera)
# and spliced into the edit by post.py. Their content exists only inside the window W0-W1, while the
# main timeline shows the S10 camera at the far end of the hall, so the 5280 main frames are unchanged.
W0, W1 = 3121, 3540
INSERTS = [
    # (name, camera, first, last, output folder)
    ("S07d tube saw wide", "CAM_SAW_wide", 3121, 3300, "ins_saw"),
    ("S07e tube saw close", "CAM_SAW_close", 3301, 3480, "ins_saw"),
    ("S13d cab interior", "CAM_QC_cab", 3121, 3300, "ins_qc"),
    ("S13e X-ray", "CAM_QC_xray", 3301, 3540, "ins_qc"),
]


# ------------------------------------------------------------------ helpers

def cam_path(name, keys, lens=28, dof=None, interp="BEZIER"):
    """keys: [(frame, loc, target)]; camera tracks a keyed target empty."""
    cam = S.camera(name, lens=lens, loc=keys[0][1])
    tgt = C.empty(name + "_target", keys[0][2])
    for f, loc, t in keys:
        cam.location = loc; cam.keyframe_insert("location", frame=f)
        tgt.location = t; tgt.keyframe_insert("location", frame=f)
    C.set_interp(cam, interp); C.set_interp(tgt, interp)
    tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    if dof:
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = dof
        cam.data.dof.focus_object = tgt
    return cam


def key_loc(ob, frame, loc, interp=None):
    ob.location = loc
    ob.keyframe_insert("location", frame=frame)


def drive(veh, waypoints, wheel_r=V.WHEEL_R, rz_offset=0.0):
    """Animate a vehicle dict along [(frame,(x,y))...]; yaw follows the path, wheels spin."""
    root = veh["root"]
    dist = 0.0
    prev = None
    yaw = root.rotation_euler.z
    for i, (f, (x, y)) in enumerate(waypoints):
        p = Vector((x, y, root.location.z))
        if prev is not None:
            dist += (p - prev).length
        if i < len(waypoints) - 1:
            nx, ny = waypoints[i + 1][1]
            if math.hypot(nx - x, ny - y) > 0.05:
                yaw = math.atan2(ny - y, nx - x) + rz_offset
        root.location = p
        root.keyframe_insert("location", frame=f)
        root.rotation_euler.z = yaw
        root.keyframe_insert("rotation_euler", frame=f, index=2)
        for w in veh.get("wheels", []):
            w.rotation_euler.y = dist / wheel_r
            w.keyframe_insert("rotation_euler", frame=f, index=1)
        prev = p
    # unwrap yaw to avoid spins
    for fc in C.fcurves(root):
        if fc.data_path == "rotation_euler" and fc.array_index == 2:
            pts = fc.keyframe_points
            for k in range(1, len(pts)):
                while pts[k].co.y - pts[k - 1].co.y > math.pi:
                    pts[k].co.y -= 2 * math.pi
                while pts[k].co.y - pts[k - 1].co.y < -math.pi:
                    pts[k].co.y += 2 * math.pi
            for k in pts:
                k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"


def _local_matrix_at(ob, f):
    loc, rot, sc = ob.location.copy(), ob.rotation_euler.copy(), ob.scale.copy()
    for fc in C.fcurves(ob):
        v = fc.evaluate(f)
        if fc.data_path == "location":
            loc[fc.array_index] = v
        elif fc.data_path == "rotation_euler":
            rot[fc.array_index] = v
        elif fc.data_path == "scale":
            sc[fc.array_index] = v
    return Matrix.LocRotScale(loc, rot.to_quaternion(), sc) @ ob.matrix_parent_inverse if ob.parent else \
        Matrix.LocRotScale(loc, rot.to_quaternion(), sc)


def world_at(ob, f, local=(0, 0, 0)):
    """World position of a point given in ob's local space, at frame f (evaluates keyframes up the parent chain)."""
    m = Matrix.Identity(4)
    o = ob
    while o is not None:
        m = _local_matrix_at(o, f) @ m
        o = o.parent
    return m @ Vector(local)


def growing_line(name, pts, frames, parent, radius, m_cold, m_hot, hot_len=0.06):
    """A cut kerf / weld bead that grows behind a moving tool tip.
    pts: polyline in parent space; frames: frame at which the tip reaches each point.
    A cold (dark) line follows the tip exactly; a short glowing section trails just behind it."""
    seg = [(Vector(a) - Vector(b)).length for a, b in zip(pts[1:], pts[:-1])]
    total = sum(seg)
    cum = [0.0]
    for L in seg:
        cum.append(cum[-1] + L)
    objs = []
    for kind, m, r in (("cold", m_cold, radius), ("hot", m_hot, radius * 1.25)):
        cu = bpy.data.curves.new(f"{name}_{kind}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = r
        cu.bevel_resolution = 1
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, q in enumerate(pts):
            sp.points[i].co = (*q, 1)
        cu.bevel_factor_mapping_start = "SPLINE"
        cu.bevel_factor_mapping_end = "SPLINE"
        ob = bpy.data.objects.new(f"{name}_{kind}", cu)
        C.link(ob)
        ob.parent = parent
        ob.data.materials.append(m)
        ob.visible_shadow = False
        objs.append(ob)
        # for a POLY spline 'SPLINE' mapping is linear in point index, so key per point
        n = len(pts) - 1
        def kf(fac_end, fac_start, fr):
            cu.bevel_factor_end = max(0.0, min(1.0, fac_end)); cu.keyframe_insert("bevel_factor_end", frame=fr)
            cu.bevel_factor_start = max(0.0, min(1.0, fac_start)); cu.keyframe_insert("bevel_factor_start", frame=fr)
        kf(0.0, 0.0, 1)
        kf(0.0, 0.0, frames[0])
        for i in range(1, len(pts)):
            end = i / n
            if kind == "cold":
                kf(end, 0.0, frames[i])
            else:
                # start lags the tip by hot_len metres, converted to this segment's parameter
                back = cum[i] - hot_len
                j = max(0, next((k for k in range(len(cum)) if cum[k] >= back), 0) - 1)
                frac = j + (back - cum[j]) / max(1e-6, seg[j]) if back > 0 else 0.0
                kf(end, frac / n, frames[i])
        if kind == "hot":
            kf(1.0, 1.0, frames[-1] + 25)   # glow cools off after the tool leaves
        for fc in C._fcurves(cu.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    return objs


def densify(pts, step=0.02):
    """Split each polyline segment into ~step-long pieces so per-point keys give constant speed."""
    out = [Vector(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / step))
        for k in range(1, n + 1):
            out.append(a.lerp(b, k / n))
    return out


def appear(ob, frame, where, away=(0, 0, -60)):
    """Teleport ob from far below the floor to 'where' at 'frame' (constant interpolation)."""
    ob.location = away; ob.keyframe_insert("location", frame=1)
    ob.location = away; ob.keyframe_insert("location", frame=frame - 1)
    ob.location = where; ob.keyframe_insert("location", frame=frame)
    C.set_interp(ob, "CONSTANT")


def truck(name, M, loc=(0, 0, 0)):
    r = C.empty(name, loc, size=1.0)
    objs = [C.box(name + "_cab", (1.9, 2.3, 2.1), (2.6, 0, 1.75), C.mat("truck_white", (0.85, 0.85, 0.85), rough=0.3), bevel=0.05),
            C.box(name + "_ws", (0.02, 2.0, 0.8), (3.56, 0, 2.2), M["glass_dark"]),
            C.box(name + "_bed", (5.6, 2.4, 0.25), (-1.3, 0, 1.15), M["machine_dark"]),
            C.box(name + "_chassis", (7.6, 0.9, 0.3), (0, 0, 0.8), M["machine_dark"])]
    for k in range(3):
        objs.append(C.box(name + f"_bundle{k}", (2.6, 1.3, 0.18), (-2.6 + k * 1.0 if k < 2 else 0.4, 0, 1.38 + 0.0), M["galv"]))
    for k in range(6):
        objs.append(C.box(name + f"_rhs{k}", (5.0, 0.08, 0.12), (-1.3, -1.0 + k * 0.08, 1.33), M["raw_steel"]))
    j = C.join(objs, name + "_mesh"); j.parent = r
    wheels = []
    for x in (2.6, -1.6, -2.8):
        for y in (-1.0, 1.0):
            w = C.empty(f"{name}_w{x}{y}", (x, y, 0.5), parent=r)
            C.cyl(f"{name}_wt{x}{y}", 0.5, 0.35, (0, 0, 0), M["rubber"], rot=(math.pi / 2, 0, 0), parent=w)
            C.cyl(f"{name}_wr{x}{y}", 0.28, 0.36, (0, 0, 0), M["steel"], rot=(math.pi / 2, 0, 0), parent=w, verts=12)
            wheels.append(w)
    return {"root": r, "wheels": wheels}


def small_vehicle(name, M, kind, color):
    r = C.empty(name, (0, 0, 0))
    m = C.mat(name + "_paint", color, rough=0.3, coat=0.5)
    if kind == "bajaji":
        objs = [C.box(name + "_b", (2.3, 1.3, 1.1), (0, 0, 0.95), m, bevel=0.15),
                C.box(name + "_roof", (2.0, 1.3, 0.08), (-0.1, 0, 1.75), C.mat("canvas_black", (0.03, 0.03, 0.03), rough=0.9))]
        wl = [(0.9, 0), (-0.7, 0.55), (-0.7, -0.55)]
        wr = 0.25
    elif kind == "bus":
        objs = [C.box(name + "_b", (9.0, 2.4, 2.6), (0, 0, 1.75), m, bevel=0.1),
                C.box(name + "_win", (8.0, 2.42, 0.8), (0, 0, 2.3), M["glass_dark"])]
        wl = [(3.0, 1.0), (3.0, -1.0), (-3.0, 1.0), (-3.0, -1.0)]
        wr = 0.5
    else:
        objs = [C.box(name + "_b", (4.3, 1.75, 0.8), (0, 0, 0.75), m, bevel=0.12),
                C.box(name + "_top", (2.3, 1.6, 0.6), (-0.2, 0, 1.4), m, bevel=0.12),
                C.box(name + "_win", (2.2, 1.62, 0.45), (-0.2, 0, 1.42), M["glass_dark"])]
        wl = [(1.3, 0.8), (1.3, -0.8), (-1.3, 0.8), (-1.3, -0.8)]
        wr = 0.32
    for i, (x, y) in enumerate(wl):
        objs.append(C.cyl(f"{name}_w{i}", wr, 0.2, (x, y, wr), M["rubber"], rot=(math.pi / 2, 0, 0)))
    j = C.join(objs, name + "_mesh"); j.parent = r
    return r


# ------------------------------------------------------------------ build

def build():
    S.reset()
    S.render_settings()
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, LAST
    sc.render.fps = FPS
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.4
    S.sky_and_sun(38, 105)  # mid-morning sun from the east-south-east
    M = C.M()
    rnd = random.Random(42)

    F.build_hall(M)
    F.floor_markings(M)
    F.build_reception(M)
    F.build_paint_annex(M)
    F.build_exterior(M)

    people = C.coll("20_workforce")
    eq = C.coll("10_equipment")
    veh = C.coll("15_vehicles")
    pid = [0]

    def worker(loc, rz_deg, outfit="coverall", helmet="white", vest=False, glasses=True, pose_name="stand", gender="male"):
        C.set_coll(people)
        pid[0] += 1
        J = P.person(f"W{pid[0]:02d}", (loc[0], loc[1], 0), math.radians(rz_deg), outfit=outfit, skin=pid[0] % 5,
                     helmet=helmet, vest=vest, glasses=glasses, M=M, seed=pid[0], gender=gender)
        P.apply_pose(J, pose_name)
        return J

    def tablet_hold(J, write=False):
        """Left hand holds the tablet / clipboard; the right finger (or pen) works across the screen /
        sheet: it moves to a new spot, taps (or writes a short line), pauses, moves on."""
        face = Vector(J["root"].matrix_world.to_3x3() @ Vector((-0.5, 0, 0.85)))
        sd = sum(map(ord, J["root"].name))
        def spot(k):
            r = random.Random(sd * 131 + k)
            return (r.uniform(-0.02, 0.03), r.uniform(-0.085, -0.03))
        def right(f):
            per = 46 if not write else 70
            k, ph = int(f // per), (f % per) / per
            (x0, y0), (x1, y1) = spot(k), spot(k + 1)
            if write:
                # a written line: pen tip on the sheet across 4 cm, lifted between lines
                if ph < 0.75:
                    u = ph / 0.75
                    x, y, dz = x0, y0 - 0.02 + 0.045 * u, -0.004 + 0.0025 * math.sin(u * 40)
                else:
                    u = (ph - 0.75) / 0.25; u = u * u * (3 - 2 * u)
                    x, y, dz = x0 + (x1 - x0) * u, (y0 + 0.025) + (y1 - 0.02 - y0 - 0.025) * u, 0.012
            else:
                if ph < 0.35:
                    u = ph / 0.35; u = u * u * (3 - 2 * u)
                    x, y, dz = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 0.02
                elif ph < 0.6:
                    x, y, dz = x1, y1, 0.02 - 0.03 * math.sin(math.pi * (ph - 0.35) / 0.25)
                else:
                    x, y, dz = x1, y1, 0.02
            return P.local_pt(J, (0.31 + x, y, 1.10 + dz))
        return (lambda f: (P.local_pt(J, (0.30, 0.07, 1.07)), face), right)
    def clipboard_job(J, f0=1, f1=LAST, seed=0):
        P.add_prop_clipboard(J, M); P.add_prop_pen(J, M)
        tl, tr = tablet_hold(J, write=True)
        P.hold(J, "L", f0, f1, tl, step=600); P.hold(J, "R", f0, f1, tr, step=3)
        P.idle_head(J, f0, f1, seed=seed, amp=6)

    # =============================================================== exterior traffic (S01-S03)
    C.set_coll(veh)
    T = truck("TRUCK", M)
    drive(T, [(1, (-140, -70)), (300, (14, -70)), (360, (23.5, -66)), (400, (25.5, -58)), (540, (25.5, -43)),
              (640, (25.5, -30)), (720, (19, -22)), (820, (6, -14)), (900, (-7, -4)), (990, (-9, 8)), (1060, (-9, 15)),
              (LAST, (-9, 15.5))], wheel_r=0.5)
    gate = bpy.data.objects["gate_leaf"]
    key_loc(gate, 420, (25.5, -40.3, 1.1)); key_loc(gate, 520, (19.3, -40.3, 1.1))
    for i, (kind, col, y, x0, v) in enumerate((("bajaji", (0.1, 0.35, 0.15), -70.8, -200, 9), ("car", (0.6, 0.6, 0.62), -73.5, 200, -14),
                                               ("bus", (0.85, 0.55, 0.05), -73.5, 60, -11), ("bajaji", (0.65, 0.05, 0.03), -70.8, -60, 8),
                                               ("car", (0.05, 0.1, 0.3), -70.8, -320, 15))):
        r = small_vehicle(f"traffic_{i}", M, kind, col)
        r.rotation_euler.z = 0 if v > 0 else math.pi
        key_loc(r, 1, (x0, y, 0)); key_loc(r, LAST, (x0 + v * LAST / FPS, y, 0))
        C.set_interp(r, "LINEAR")
    g = worker((30.6, -38.95), 180, "office", "cap", vest=True, glasses=False, pose_name="tablet")
    clipboard_job(g, 1, 1100, seed=1)           # gate log: the guard books the delivery truck in
    # reception sliding doors
    for side, dx in (("L", -1.0), ("R", 1.0)):
        d = bpy.data.objects[f"rec_door_{side}"]
        x = d.location.x
        key_loc(d, 950, (x, d.location.y, d.location.z)); key_loc(d, 1000, (x + dx, d.location.y, d.location.z))
        key_loc(d, 1160, (x + dx, d.location.y, d.location.z)); key_loc(d, 1210, (x, d.location.y, d.location.z))
    # receptionist + visiting engineer
    rcp = worker((26.6, -5.2), 90, "office", "none", glasses=False, pose_name="tablet", gender="female")
    P.add_prop_tablet(rcp, M); tl, tr = tablet_hold(rcp)
    P.hold(rcp, "L", 900, 1500, tl, step=600); P.hold(rcp, "R", 900, 1500, tr, step=3); P.idle_head(rcp, 900, 1500, seed=3, amp=8)
    vis = worker((25.2, -3.6), -60, "office", "none", glasses=True, pose_name="tablet"); P.add_prop_tablet(vis, M)
    tl, tr = tablet_hold(vis)
    P.hold(vis, "L", 900, 1500, tl, step=600); P.hold(vis, "R", 900, 1500, tr, step=3); P.idle_head(vis, 900, 1500, seed=4, amp=8)
    rc2 = worker((27.6, -3.2), 200, "whitecoat", "none", glasses=True, pose_name="tablet"); clipboard_job(rc2, 900, 1500, seed=8)

    # =============================================================== STAGE 1 raw materials (S06)
    C.set_coll(eq)
    E.sheet_rack("RACK_sheet", (4.2, 23.4), M, rz=math.pi)
    E.rhs_rack("RACK_rhs", (4.2, 20.6), M, rz=math.pi)
    E.parts_bins("BINS_store1", (1.5, 6.0), M, rz=-math.pi / 2)
    E.parts_bins("BINS_store2", (1.5, 8.2), M, rz=-math.pi / 2)
    E.sheet_rack("RACK_store", (4.6, 9.2), M, rz=math.pi, levels=3)
    FL = E.forklift("FORKLIFT", (-4.0, 17.2), M, rz=0.0)
    fr, car = FL["root"], FL["carriage"]
    # Pallet of cut door blanks on the floor in front of the racks. Its stringers run along the fork
    # direction so the forks slide in between them, under the top deck (real 4-way pallet geometry).
    PAL_X, PAL_Y = 2.55, 17.2
    pal = C.empty("FL_pallet", (PAL_X, PAL_Y, 0.0))
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        C.box(f"FL_pal_bot{i}", (0.10, 1.0, 0.022), (x, 0, 0.011), M["wood"], parent=pal)
    for i, y in enumerate((-0.45, 0.0, 0.45)):
        C.box(f"FL_pal_str{i}", (1.2, 0.10, 0.10), (0, y, 0.072), M["wood"], parent=pal)
    for i in range(7):
        C.box(f"FL_pal_top{i}", (0.12, 1.0, 0.022), (-0.54 + i * 0.18, 0, 0.133), M["wood"], parent=pal)
    C.box("FL_load", (1.10, 0.90, 0.20), (0, 0, 0.144 + 0.10), M["galv"], parent=pal)
    for i, x in enumerate((-0.32, 0.32)):
        C.box(f"FL_strap{i}", (0.03, 0.915, 0.205), (x, 0, 0.144 + 0.10), C.mat("strap_blue", (0.05, 0.12, 0.45), rough=0.6), parent=pal)
    for i, x in enumerate((-0.32, 0.32)):
        C.box(f"FL_strap_top{i}", (0.03, 0.03, 0.006), (x, 0, 0.144 + 0.203), C.mat("strap_blue", (0.05, 0.12, 0.45)), parent=pal)
    # carriage heights (fork centre, carriage space): forks 50 mm thick, deck underside at 0.122 m
    FORK_IN, FORK_CONTACT, FORK_TRAVEL = 0.070, 0.122 - 0.025, 0.30
    STOP_X = PAL_X - 0.60 - 0.97          # fork back-plate face against the pallet edge
    AX = 0.5                              # front (drive) axle; forklifts steer with the rear wheels
    def fl_state(f):
        """(x, y, yaw, carriage z) of the forklift at frame f."""
        def ease(t):
            t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
        if f <= 1688:
            return (-3.4, PAL_Y, 0.0, FORK_IN)
        if f <= 1764:                     # approach, braking to a stop with the forks inside the pallet
            t = (f - 1688) / 76.0
            u = 1 - (1 - t) ** 2.2 if t < 1 else 1.0
            u = 0.35 * t + 0.65 * u
            return (-3.4 + (STOP_X + 3.4) * u, PAL_Y, 0.0, FORK_IN)
        if f <= 1792:                     # lift: forks meet the deck, the load rises vertically
            t = ease((f - 1768) / 24.0)
            return (STOP_X, PAL_Y, 0.0, FORK_IN + (FORK_TRAVEL - FORK_IN) * t)
        if f <= 1834:                     # reverse out 1.3 m
            t = ease((f - 1796) / 38.0)
            return (STOP_X - 1.3 * t, PAL_Y, 0.0, FORK_TRAVEL)
        # drive forward, turning right towards the main aisle: the front axle follows a 1.7 m arc,
        # then straightens; root = front axle - AX along the heading
        t = (f - 1836) / 84.0
        t = max(0.0, min(1.0, t))
        dist = 4.1 / 0.875 * (t * t / 0.5 if t < 0.25 else 0.125 + (t - 0.25))   # pull away, then cruise
        Rr = 1.7
        cx, cy = STOP_X - 1.3 + AX, PAL_Y - Rr
        arc = Rr * math.pi / 2
        if dist <= arc:
            th = dist / Rr
            fx, fy, yaw = cx + Rr * math.sin(th), cy + Rr * math.cos(th), -th
        else:
            fx, fy, yaw = cx + Rr, cy - (dist - arc), -math.pi / 2
        return (fx - AX * math.cos(yaw), fy - AX * math.sin(yaw), yaw, FORK_TRAVEL)
    F_CONTACT = 1768 + 24 * 0.18          # fork top reaches the deck underside (~0.1 of the lift)
    for f in range(1, LAST + 1):
        if f > 1925 and f != LAST:
            continue
        if f < 1680 and f not in (1, 1679):
            continue
        x, y, yaw, cz = fl_state(min(f, 1920))
        fr.location = (x, y, 0); fr.keyframe_insert("location", frame=f)
        fr.rotation_euler = (0, 0, yaw); fr.keyframe_insert("rotation_euler", frame=f, index=2)
        car.location = (0.92, 0, cz); car.keyframe_insert("location", frame=f)
        # the pallet stays on the floor until the forks take it, then rides on them (no sliding)
        lift = max(0.0, cz - FORK_CONTACT) if f >= 1768 else 0.0
        if f >= 1768:
            off = PAL_X - (STOP_X + 0.92)
            pal.location = (x + math.cos(yaw) * (0.92 + off), y + math.sin(yaw) * (0.92 + off), lift)
        else:
            pal.location = (PAL_X, PAL_Y, 0.0)
        pal.keyframe_insert("location", frame=f)
        pal.rotation_euler = (0, 0, yaw if f >= 1768 else 0.0); pal.keyframe_insert("rotation_euler", frame=f, index=2)
    for o in (fr, car, pal):
        C.set_interp(o, "LINEAR")
    # driver seated on the seat cushion, boots flat on the footwell plate, both hands on the steering wheel
    drv = worker((0, 0), 0, "coverall", "yellow", vest=True, pose_name="carry")
    drv["root"].parent = fr; drv["root"].location = (-0.42, 0, 0.0); drv["root"].rotation_euler = (0, 0, 0)
    h_ = drv["h"]
    pz_seat = (FL["seat_z"] + 0.115) / h_
    P.plant_legs(drv, None, pz_seat, ((0.42 / h_, None), (0.42 / h_, None)))
    for side in ("L", "R"):            # ankle height = floor plate, not the hall floor
        sg = 1 if side == "L" else -1
        Hh = Vector((0.0, sg * HB.RIG["hip_y"], pz_seat + HB.RIG["hip_dz"]))
        A = Vector((0.42 / h_, sg * HB.RIG["hip_y"], (FL["floor_z"] / h_) + HB.RIG["ankle_z"]))
        hp, kn, an, _ = P._leg_angles(Hh, A, 0.0, 0.0, side)
        drv["hip" + side].rotation_euler = hp; drv["knee" + side].rotation_euler = kn; drv["ankle" + side].rotation_euler = an
    drv["chest"].rotation_euler = (0, math.radians(8), 0)
    bpy.context.view_layer.update()
    drv["_chestM"] = drv["chest"].matrix_world.copy(); drv["_root0"] = drv["root"].matrix_world.translation.copy()
    sp = fr.matrix_world @ Vector(FL["steer_pt"])
    # fists closed round the rim at a quarter to three: rim through the grip, thumbs toward the top of the
    # wheel, palms toward the dash (as the QC driver in the cab)
    swm = FL["steer"].matrix_world
    for side in ("L", "R"):
        sg = 1 if side == "L" else -1
        tgt = swm @ Vector((0, sg * E.FORKLIFT_RIM, 0))
        tang = (swm.to_3x3() @ Vector((1, 0, 0))).normalized()
        if tang.z < 0:
            tang = -tang
        palm_dir = -(swm.to_3x3() @ Vector((0, 0, 1))).normalized()      # wheel normal, away from the driver
        HB.set_grip(drv, side, 64); drv["_grip_set" + side] = True
        P.reach(drv, side, 1, tgt, aim=tang, tip=P.grip_bar(side), tool_axis=(1, 0, 0), up=tuple(palm_dir), tool_up=(0, -sg, 0))
    # the driver looks back over the shoulder while reversing
    for f_, deg in ((1, 0), (1792, 0), (1800, 75), (1832, 75), (1842, -10), (LAST, -10)):
        drv["head"].rotation_euler = (0, 0, math.radians(deg)); drv["head"].keyframe_insert("rotation_euler", frame=f_)
    sm = worker((6.6, 18.4), 140, "coverall", "white", vest=True, pose_name="tablet")
    P.tool_on_hand(sm, "R", "scanner", M, 0.12, kind="scanner")
    fwd = Vector((math.cos(math.radians(140)), math.sin(math.radians(140)), -0.15))
    P.hold(sm, "R", 1, LAST, lambda f: (P.local_pt(sm, (0.34, -0.06, 1.12 + 0.04 * math.sin(f / 40.0))), fwd), step=6)
    P.hold(sm, "L", 1, LAST, lambda f: P.local_pt(sm, (0.30, 0.10, 1.05)), step=600)
    P.idle_head(sm, 1, LAST, seed=7)
    cw = worker((2.0, 13.2), 10, "coverall", "white", vest=True)
    P.walk(cw, [(2.0, 13.2), (7.5, 12.6), (12.0, 13.0)], f_start=1700)

    # =============================================================== STAGE 2 CNC (S07)
    LZ = E.laser_table("LASER", (13.0, 19.6), M)
    gan, head = LZ["gantry"], LZ["head"]
    # Cutting job: one van side-door blank from the galvanised sheet (door 0.80 m wide x 1.05 m tall).
    # Real nest order: inner features first (handle slot, window opening), outer contour last.
    def door(u, v):  # door coords (u across, v up) -> table-local tip position
        return (v - 0.525 + 0.18, u - 0.40, 0.8136)
    slot = [(0.56, 0.43), (0.70, 0.43), (0.70, 0.47), (0.56, 0.47), (0.56, 0.43)]
    window = [(0.07, 0.62), (0.73, 0.62), (0.73, 0.97), (0.25, 0.97), (0.07, 0.68), (0.07, 0.62)]
    outer = [(0.02, 0.0), (0.78, 0.0), (0.80, 0.02), (0.80, 1.00), (0.76, 1.05), (0.22, 1.05), (0.0, 0.62), (0.0, 0.02), (0.02, 0.0)]
    jobs = [(slot, 1450, 1484), (window, 1500, 1690), (outer, 1720, 2060)]
    m_kerf = C.mat("kerf_dark", (0.015, 0.015, 0.017), rough=0.6, metal=0.3)
    m_hot = C.mat("kerf_hot", (1.0, 0.4, 0.1), emit=(1.0, 0.42, 0.08), emit_str=25)
    home = (-1.35, -0.62)
    tip_keys = [(1, home), (1430, home)]
    for k, (poly, fa, fb) in enumerate(jobs):
        pts = densify([door(u, v) for u, v in poly], 0.02)
        n = len(pts) - 1
        frs = [fa + (fb - fa) * i / n for i in range(n + 1)]
        growing_line(f"LASER_kerf{k}", [tuple(q) for q in pts], frs, LZ["root"], 0.0016, m_kerf, m_hot, hot_len=0.05)
        for q, fr_ in zip(pts, frs):
            tip_keys.append((fr_, (q.x - 0.18, q.y)))
        E.sparks(f"laser_sp{k}", LZ["tip"], M, fa, fb, rate=2800, speed=0.8, life=6, size=0.0036)
        E.flicker_light(f"laser_light{k}", LZ["tip"], fa, fb, color=(1.0, 0.75, 0.5), energy=110, seed=2 + k)
        glow = C.sphere(f"LASER_spot{k}", 0.005, (0, 0, 0.002), C.mat("laser_spot", (1, 0.9, 0.8), emit=(1.0, 0.85, 0.7), emit_str=80), parent=LZ["tip"])
        glow.visible_shadow = False
        glow.scale = (0, 0, 0); glow.keyframe_insert("scale", frame=fa - 1)
        glow.scale = (1, 1, 1); glow.keyframe_insert("scale", frame=fa)
        glow.keyframe_insert("scale", frame=fb)
        glow.scale = (0, 0, 0); glow.keyframe_insert("scale", frame=fb + 1)
        C.set_interp(glow, "CONSTANT")
    tip_keys += [(2100, home), (LAST, home)]
    tip_keys.sort(key=lambda t: t[0])
    for fr_, (x, y) in tip_keys:
        gan.location = (x, 0, 0); gan.keyframe_insert("location", frame=fr_)
        head.location = (0.18, y, 0); head.keyframe_insert("location", frame=fr_)
    C.set_interp(gan, "LINEAR"); C.set_interp(head, "LINEAR")
    # operator works the laser's HMI panel on the control cabinet (screen faces +Y at world y ~18.605)
    op = worker((15.4, 19.08), -90, "coverall", "white", vest=False, pose_name="stand")
    hmi_c = Vector((15.4, 18.607, 1.45))
    P.hold(op, "R", 1, LAST, lambda f: hmi_c + Vector((0.08 * math.sin(f / 37.0) - 0.06, 0.004 * (int(f / 9) % 2), 0.05 * math.sin(f / 23.0))),
           step=3, palm=Vector((0, -1, 0)))
    P.hold(op, "L", 1, LAST, lambda f: Vector((15.4 + 0.30, 18.552, 1.20)), step=300, palm=Vector((0, -1, 0)))
    P.idle_head(op, 1, LAST, seed=9)
    PB = E.press_brake("PRESSBRAKE", (18.5, 21.9), M)
    ram = PB["ram"]
    piv = C.empty("PB_bendpivot", (0, 0, 1.0), parent=PB["root"])
    PB["part"].parent = piv; PB["part"].location = (0, -0.2, 0.0)
    f = 1
    while f < LAST:
        key_loc(ram, f, (0, 0, 0)); key_loc(ram, f + 30, (0, 0, -0.16)); key_loc(ram, f + 40, (0, 0, -0.16)); key_loc(ram, f + 70, (0, 0, 0))
        for fr_, ang in ((f, 0.0), (f + 22, 0.0), (f + 40, -24.0), (f + 70, -24.0), (f + 100, 0.0)):
            piv.rotation_euler = (math.radians(ang), 0, 0); piv.keyframe_insert("rotation_euler", frame=fr_)
        f += 110
    pbo = worker((18.5, 21.08), 90, "coverall", "white", vest=False, pose_name="work_bench")
    for side, xx in (("L", -0.27), ("R", 0.27)):
        P.hold(pbo, side, 1, LAST, lambda f, xx=xx: world_at(PB["part"], f, (xx, -0.215, 0.004)), step=4)
    P.idle_head(pbo, 1, LAST, seed=12, amp=8)
    VM = E.vmc("VMC", (22.2, 20.2), M)
    sp = VM["spindle"]
    # program loop: rapid down, climb-mill a rounded pocket contour in the part, retract, index across
    PT = VM["part_top"]
    HX, HY = -0.13, 0.15
    def vmc_tip(f):
        ph = (f - 1) % 150
        cut = Vector((HX + 0.06, HY, PT - 0.006)); up = cut + Vector((0, 0, 0.09))
        e_ = lambda t: t * t * (3 - 2 * t)
        if ph < 14:
            return up.lerp(cut, e_(ph / 14.0))
        if ph < 128:
            a = 2 * math.pi * (ph - 14) / 114.0
            cx_, cy_ = math.cos(a), math.sin(a)
            sx = math.copysign(abs(cx_) ** 0.45, cx_); sy = math.copysign(abs(cy_) ** 0.45, cy_)
            return Vector((HX + 0.06 * sx, HY + 0.032 * sy, PT - 0.006))   # rounded-rectangle pocket wall
        return cut.lerp(up, e_((ph - 128) / 22.0))
    for f in range(1, LAST + 1, 2):
        sp.location = vmc_tip(f); sp.keyframe_insert("location", frame=f)
    C.set_interp(sp, "LINEAR")
    ts = VM["toolspin"]
    ts.rotation_euler.z = 0; ts.keyframe_insert("rotation_euler", frame=1, index=2)
    ts.rotation_euler.z = 0.9 * LAST; ts.keyframe_insert("rotation_euler", frame=LAST, index=2)
    C.set_interp(ts, "LINEAR")
    chip_m = C.mat("alu_chip", (0.85, 0.86, 0.88), metal=1.0, rough=0.2)
    E.sparks("VMC_chips", sp, M, 2200, 2420, rate=260, speed=0.55, life=12, size=0.0022, stretch=2.2, mat=chip_m)
    vmo = worker((22.9, 18.55), 100, "coverall", "white", pose_name="tablet")
    clipboard_job(vmo, seed=11)
    E.folding_brake("FOLDING_BRAKE_manual", (10.6, 15.9), M)
    fb = worker((10.6, 15.04), 90, "shopcoat", "none", glasses=True, pose_name="work_bench")
    for side, xx in (("L", -0.28), ("R", 0.28)):
        P.hold(fb, side, 1, LAST, lambda f, xx=xx: Vector((10.6 + xx + 0.015 * math.sin(f / 45.0), 15.46 + 0.02 * math.sin(f / 60.0), 1.120)), step=5,
               palm=Vector((0, 0, -1)))
    P.idle_head(fb, 1, LAST, seed=13, amp=10)
    E.workbench("WB_cnc", (21.0, 24.0), M)
    E.toolbox("TB_cnc", (16.0, 24.1), M)

    # =============================================================== STAGE 3 body fabrication (S08)
    E.jig_table("JIG_chassis", (28.0, 18.8), M)
    fr3 = V.build_vehicle("FAB_frame", "frame", "sand", loc=(28.0, 18.8, 0.36), M=M)
    E.jig_table("JIG_cab", (32.6, 21.6), M, size=(1.6, 1.6))
    cage = V.cab_spaceframe("FAB_cabcage", M); cage.location = (32.0, 21.6, 0.30)
    w1 = worker((27.50, 17.98), 90, "welder", "welding", pose_name="work_bench")    # centred between the two seams
    TORCH = P.mig_torch(w1, "R", "MIG", M)
    torch_tip = TORCH["tip"]
    rail_y, rail_z = 18.8 - 0.33 - 0.028, 0.36 + 0.45 + 0.004
    aim = Vector((0.0, 0.55, -0.83)).normalized()
    # the two outrigger brackets nearest the welder: the bead runs in the real bracket / rail fillet joint
    FR_O = Vector((28.0, 18.8, 0.36))
    sj = [tuple(FR_O + Vector(q)) for q in V.bracket_seam(-0.70, -1) + V.bracket_seam(-0.30, -1)]
    seam_y, seam_z = sj[0][1], sj[0][2]
    seams = [((sj[0][0], sj[1][0]), 2420, 2540), ((sj[2][0], sj[3][0]), 2575, 2695)]
    m_bead = C.mat("weld_bead", (0.18, 0.16, 0.15), rough=0.45, metal=0.8)
    m_bhot = C.mat("weld_hot", (1.0, 0.5, 0.15), emit=(1.0, 0.45, 0.1), emit_str=18)
    wkeys = [(1, sj[0][0] - 0.04, 0.05), (2405, sj[0][0] - 0.04, 0.05)]
    for k, ((xa, xb), fa, fb) in enumerate(seams):
        pts = densify([(xa, seam_y, seam_z), (xb, seam_y, seam_z)], 0.005)
        frs = [fa + (fb - fa) * i / (len(pts) - 1) for i in range(len(pts))]
        growing_line(f"WELD_bead{k}", [tuple(q) for q in pts], frs, None, 0.0045, m_bead, m_bhot, hot_len=0.03)
        wkeys += [(fa - 12, xa, 0.04), (fa, xa, 0.0), (fb, xb, 0.0), (fb + 10, xb, 0.05)]
        E.sparks(f"fab_sp{k}", torch_tip, M, fa, fb, rate=700, speed=1.4, life=8)
        E.flicker_light(f"fab_arc{k}", torch_tip, fa, fb, color=(0.6, 0.75, 1.0), energy=250, seed=5 + k)
    wkeys += [(LAST, sj[3][0], 0.05)]
    def torch_target(f):
        for (fa, xa, za), (fb, xb, zb) in zip(wkeys, wkeys[1:]):
            if fa <= f <= fb:
                t = (f - fa) / max(1, fb - fa)
                x, z = xa + (xb - xa) * t, za + (zb - za) * t
                break
        tip = Vector((x, seam_y, seam_z + z)) - aim * 0.010   # nozzle 10 mm back along the torch: wire stick-out on the joint
        return (tip, aim)
    P.hold(w1, "R", 1, LAST, torch_target, step=3, tip=TORCH["tip_local"], tool_axis=TORCH["axis"])
    # left hand steadies the work on the rail beside the arc (gloved), clear of the torch
    P.hold(w1, "L", 1, LAST, lambda f: Vector((torch_target(f)[0].x - 0.22, rail_y + 0.02, rail_z + 0.0)), step=6, palm=Vector((0, 0, -1)))
    # the welding set: power source + wire feeder + gas, torch cable to the feeder's euro socket,
    # work-return lead clamped to the jig
    WS = E.mig_welder("MIG_SET", (26.55, 17.25), M, rz=math.radians(35))
    bpy.context.view_layer.update()
    sock = WS["socket"].matrix_world.translation.copy()
    sock_dir = WS["root"].matrix_world.to_3x3() @ Vector((1, 0, 0))
    m_cable = C.mat("weld_cable", (0.015, 0.015, 0.016), rough=0.55)
    C.hooked_cable("MIG_cable", [(TORCH["rear"], (0, 0, 0)), (TORCH["rear"], (-0.10, 0, -0.03)),
                                 (None, (28.02, 18.05, 0.30)), (None, (28.05, 17.86, 0.016)), (None, (27.75, 17.52, 0.016)),
                                 (None, (27.15, 17.38, 0.016)), (None, tuple(sock + sock_dir * 0.30 - Vector((0, 0, 0.55)))),
                                 (None, tuple(sock + sock_dir * 0.12)), (None, tuple(sock))], 0.011, m_cable)
    lead = E.earth_clamp("EARTH_clamp", (26.65, 18.13, 0.745), M, rz=math.pi / 2)
    bpy.context.view_layer.update()
    ep = WS["earth"].matrix_world.translation.copy()
    lp = lead.matrix_world.translation.copy()
    C.hooked_cable("MIG_earth", [(None, tuple(lp)), (None, tuple(lp + Vector((0, -0.12, -0.2)))), (None, (26.7, 17.85, 0.016)),
                                 (None, (26.95, 17.55, 0.016)), (None, tuple(ep + sock_dir * 0.15 - Vector((0, 0, 0.29)))),
                                 (None, tuple(ep))], 0.009, m_cable)
    w2 = worker((28.95, 17.92), 90, "shopcoat", "none", glasses=True, pose_name="reach_low")
    for side, xx in (("L", -0.22), ("R", 0.20)):
        P.hold(w2, side, 1, LAST, lambda f, xx=xx: Vector((28.95 + xx, rail_y + 0.01, rail_z + 0.02)), step=600, palm=Vector((0, 0, -1)))
    P.idle_head(w2, 1, LAST, seed=22, amp=12)
    w3 = worker((33.68, 21.36), 180, "coverall", "white", pose_name="work_bench")
    for side, yy in (("L", 21.18), ("R", 21.55)):
        P.hold(w3, side, 1, LAST, lambda f, yy=yy: Vector((33.19, yy + 0.04 * math.sin(f / 50.0 + yy), 1.30)), step=5)
    P.idle_head(w3, 1, LAST, seed=23, amp=10)
    for i in range(4):  # GRP panels leaning (light-blue panel, F3)
        p = C.box(f"GRP_panel{i}", (1.4, 0.04, 0.9), (33.8 + i * 0.06, 15.9, 0.5), M["grp_blue"], rot=(0.25, 0, 0), bevel=0.05)
    E.cable_reel("REEL1", (26.0, 20.6, 0.25), M)
    E.toolbox("TB_fab", (30.5, 20.5), M, rz=0.3)

    # =============================================================== STAGE 4 robot welding cell (S09)
    E.fence("FENCE_cell", [(38.4, 15.3), (35.7, 15.3), (35.7, 24.3), (44.4, 24.3), (44.4, 15.3), (41.6, 15.3)], M)
    E.light_curtain("LIGHT_CURTAIN", (38.4, 15.3), (41.6, 15.3), M)
    E.beacon("BEACON", (44.4, 15.3, 2.0), M)
    TT = E.turntable("TURNTABLE", (40.0, 19.6), M)
    fA = V.build_vehicle("CELL_frameA", "frame", "sand", loc=(0, -1.6, 0.115), M=M); fA["root"].parent = TT["rot"]
    fB = V.build_vehicle("CELL_frameB", "frame", "sand", loc=(0, 1.6, 0.115), M=M); fB["root"].parent = TT["rot"]
    rot = TT["rot"]
    rot.rotation_euler.z = 0; rot.keyframe_insert("rotation_euler", frame=1, index=2)
    for f0 in (1200, 3050):  # index the turntable 180 deg between weld cycles
        rot.keyframe_insert("rotation_euler", frame=f0, index=2)
        rot.rotation_euler.z += math.pi
        rot.keyframe_insert("rotation_euler", frame=f0 + 70, index=2)
    RB = [E.robot("ROBOT1", (38.9, 22.6), M, rz=-math.pi / 2), E.robot("ROBOT2", (41.1, 22.6), M, rz=-math.pi / 2)]
    for R_ in RB:
        E.robot_dress(R_, M)
    # Each robot welds the outrigger brackets of the chassis rail facing it: the torch contact tip is keyed
    # onto the real bracket/rail fillet joint of whichever frame the turntable has brought to the robot
    # station (computed from the frame's evaluated transform), traces it at constant speed, and only then
    # do the arc, sparks and the growing weld bead start - at the contact point, on the metal.
    INDEX = [(f0 - 12, f0 + 82) for f0 in (1200, 3050)]          # turntable moving: robots parked
    def station_frame(f):
        return max((fA, fB), key=lambda fv: world_at(fv["root"], f).y)
    def near_rail(fv, f):
        return max((-1, 1), key=lambda sy: world_at(fv["root"], f, (0, sy * 0.33, 0)).y)
    m_rbead = C.mat("robot_weld_bead", (0.20, 0.19, 0.18), rough=0.4, metal=0.85)
    m_rhot = C.mat("robot_weld_hot", (1.0, 0.5, 0.15), emit=(1.0, 0.45, 0.1), emit_str=18)
    welded = set()
    weld_windows = {0: [], 1: []}
    for ri, R in enumerate(RB):
        home = Vector(R["root"].location) + Vector((0, -0.7, 1.3))
        guess = [None]
        def kr(f, tgt):
            e = ik.key_robot(R, f, Vector(tgt))
            if e > 0.004:
                print("ROBOT IK residual", R["root"].name, f, round(e, 4))
        f = 1
        ik.key_robot(R, 1, home)
        while f + 200 < LAST:
            if any(a_ - 200 < f < b_ for a_, b_ in INDEX):
                ik.key_robot(R, f, home); f += 40
                continue
            fv = station_frame(f + 100); sy = near_rail(fv, f + 100)
            # this robot's two brackets: the ones on its side of the cell (world x)
            mine = sorted(V.BRACKETS_X, key=lambda xb: world_at(fv["root"], f + 100, (xb, 0, 0)).x)
            mine = mine[:2] if ri == 0 else mine[2:]
            kr(f, home)
            t = f + 22
            for xb in mine:
                pa, pb = V.bracket_seam(xb, sy)
                wa = world_at(fv["root"], t, pa); wb = world_at(fv["root"], t, pb)
                kr(t, wa + Vector((0, 0, 0.12)))              # approach above the joint
                kr(t + 10, wa)                                  # contact tip on the joint
                n = 10
                for k in range(1, n + 1):                       # weld travel along the joint line
                    kr(t + 10 + 5 * k, wa.lerp(wb, k / n))
                f0w, f1w = t + 10, t + 10 + 5 * n
                weld_windows[ri].append((f0w, f1w)); print("WELDWIN", ri, f0w, f1w, round(wa.x, 3), round(wa.y, 3), round(wa.z, 3))
                key = (fv["root"].name, xb, sy)
                if key not in welded:                           # the bead stays on that frame (turns with it)
                    welded.add(key)
                    pts = densify([pa, pb], 0.008)
                    frs = [f0w + (f1w - f0w) * i / (len(pts) - 1) for i in range(len(pts))]
                    growing_line(f"RWELD_{fv['root'].name}_{xb}_{sy}", [tuple(q) for q in pts], frs, fv["root"], 0.0042,
                                 m_rbead, m_rhot, hot_len=0.025)
                kr(f1w + 8, wb + Vector((0, 0, 0.12)))          # lift off
                t = f1w + 18
            kr(t + 22, home)
            f = t + 40
    # fine, white-hot MIG spatter: thin short streaks (the close-up S09b is ~0.4 m from the arc)
    m_rspark = C.mat("rob_spark", (1.0, 0.7, 0.3), emit=(1.0, 0.62, 0.25), emit_str=70)
    for ri, R in enumerate(RB):
        for (a_, b_) in weld_windows[ri]:
            if (1480 <= a_ <= 1680) or (2690 <= a_ <= 3060):
                E.sparks(f"rob{ri}_sp{a_}", R["tip"], M, a_ + 1, b_, rate=2000, speed=2.0, life=4,
                         size=0.0009, stretch=10.0, mat=m_rspark)
                E.flicker_light(f"rob{ri}_arc{a_}", R["tip"], a_ + 1, b_, color=(0.55, 0.7, 1.0), energy=500, seed=a_ + ri)
    rop = worker((40.0, 16.90), 90, "coverall", "white", vest=True, pose_name="reach_low")
    def load_pt(f, xx):
        if any(f0 - 8 <= f <= f0 + 78 for f0 in (1200, 3050)):
            return None
        cands = [world_at(fv["root"], f, (xx, sy * 0.33, 0.45)) for fv in (fA, fB) for sy in (-1, 1)]
        return min(cands, key=lambda v: v.y)
    for side, xx in (("L", -0.25), ("R", 0.22)):
        P.hold(rop, side, 1, LAST, lambda f, xx=xx: load_pt(f, xx), step=4, palm=Vector((0, 0, -1)))
    P.idle_head(rop, 1, LAST, seed=24, amp=10)
    E.hmi_stand("HMI_cell", (43.6, 15.7), M, rz=-math.pi / 2)
    sup = worker((43.6, 14.95), 90, "whitecoat", "white", glasses=True, pose_name="tablet")
    P.add_prop_tablet(sup, M); P.idle_head(sup, 1, LAST, seed=21)
    tl, tr = tablet_hold(sup)
    P.hold(sup, "L", 1, LAST, tl, step=600); P.hold(sup, "R", 1, LAST, tr, step=3)
    curtain = C.box("WELD_CURTAIN", (2.8, 0.02, 1.8), (36.9, 15.32, 0.95), M["weld_curtain"])

    # =============================================================== STAGE 5 mechanical assembly (S10)
    mech_x = [47.6, 51.2, 54.8, 58.0]
    stages5 = ["rolling", "rolling", "powertrain", "powertrain"]
    mechs = []
    for i, (x, st) in enumerate(zip(mech_x, stages5)):
        E.dolly(f"DOLLY_m{i}", (x, 19.6), M)
        mechs.append(V.build_vehicle(f"MECH{i}", st, "sand", loc=(x, 19.6, 0), M=M))
    # M3: drive motor lowered by gantry hoist ; M4: battery raised on lift table
    GH = E.gantry_hoist("HOIST_m3", (54.8 - 0.92 + 0.05, 19.6), M)
    mot = mechs[2]["motor"]
    key_loc(mot, 1, (V.AXLE_R + 0.05, 0, 1.7)); key_loc(mot, 3180, (V.AXLE_R + 0.05, 0, 1.7)); key_loc(mot, 3420, (V.AXLE_R + 0.05, 0, V.WHEEL_R))
    for fr_, mz in ((1, 1.7), (3180, 1.7), (3420, V.WHEEL_R)):
        E.key_hook(GH, fr_, mz + 0.2)
    LT = E.lift_table("LIFT_m4", (58.0 - 0.2, 19.6), M)
    bat = mechs[3]["battery"]
    key_loc(bat, 1, (-0.20, 0, -0.30)); key_loc(bat, 3250, (-0.20, 0, -0.30)); key_loc(bat, 3480, (-0.20, 0, 0.0))
    key_loc(LT["top"], 1, (0, 0, 0.12 - 0.12)); key_loc(LT["top"], 3250, (0, 0, 0.0)); key_loc(LT["top"], 3480, (0, 0, 0.17))
    hvsign = C.plane("HV_SIGN", (0.45, 0.45), (59.2, 18.0, 1.5), C.mat_image("hv_mat", "sign_hv.png", rough=0.4), rot=(math.pi / 2, 0, -math.pi / 2 - 0.5))
    C.cyl("HV_sign_pole", 0.025, 1.3, (59.25, 18.05, 0.65), M["machine_dark"])
    def ratchet(J, side, nut, f0, f1, plane="xz", length=0.36, a0=40, a1=80, period=30, axis=None, out=(0, -1, 0)):
        """Torque wrench on a nut: the handle sweeps through a short arc and returns (ratcheting)."""
        def fn(f):
            ph = ((f - f0) % period) / period
            t = ph / 0.65 if ph < 0.65 else 1 - (ph - 0.65) / 0.35
            a = math.radians(a0 + (a1 - a0) * t)
            d = Vector((math.cos(a), 0, math.sin(a))) if plane == "xz" else Vector((0, math.cos(a), math.sin(a)))
            return (Vector(nut) + d * length, -d)
        # the socket (hand +Z side of the wrench) sits square on the nut: wrench face toward the worker
        P.hold(J, side, f0, f1, fn, step=3, up=out, tool_up=(0, 0, 1))
    m1 = worker((48.56, 18.42), 90, "coverall", "white", pose_name="kneel")
    P.tool_on_hand(m1, "R", "tw1", M, 0.36)
    hub1 = (47.6 + V.AXLE_F, 19.6 - V.TRACK_Y - 0.085, V.WHEEL_R + 0.03)
    ratchet(m1, "R", hub1, 1, LAST)
    P.hold(m1, "L", 1, LAST, lambda f: Vector((hub1[0] - 0.17, 19.6 - V.TRACK_Y - V.WHEEL_W / 2 - 0.004, V.WHEEL_R + 0.13)), step=600,
           palm=Vector((0, 1, 0)))
    P.idle_head(m1, 1, LAST, seed=30, amp=8)
    m2 = worker((50.75, 18.86), 90, "coverall", "white", vest=True, pose_name="reach_low")
    P.tool_on_hand(m2, "R", "tw_m2", M, 0.22)
    ratchet(m2, "R", (51.0, 19.6 - 0.33 - 0.03, 0.40), 1, LAST, plane="yz", length=0.22, a0=200, a1=240, period=34, out=(-1, 0, 0))
    P.hold(m2, "L", 1, LAST, lambda f: Vector((50.55, 19.6 - 0.33 - 0.026, 0.455)), step=600)
    P.idle_head(m2, 1, LAST, seed=32, amp=8)
    m3 = worker((53.95, 18.62), 90, "coverall", "yellow", vest=True, pose_name="stand")
    motor = mechs[2]["motor"]
    def guide(f):
        p = world_at(motor, f, (0.0, -0.20, 0.02))
        return p if p.z > 0.85 else None
    P.hold(m3, "R", 1, LAST, guide, step=4, palm=Vector((0, 1, 0)))
    pend = C.box("HOIST_m3_pendant", (0.06, 0.05, 0.16), (0, 0, 0), M["safety_yellow"], bevel=0.01)
    pend.parent = m3["handL"]; pend.location = (0.0, 0.0, -0.09)
    pend_pt = P.local_pt(m3, (0.26, 0.20, 1.10))
    C.tube_between("HOIST_m3_pcable", pend_pt + Vector((0, 0, 0.08)), (54.8 - 0.92 + 0.05, 19.6, 3.0), 0.006, M["black_plastic"])
    P.hold(m3, "L", 1, LAST, lambda f: (pend_pt + Vector((0, 0, 0.003 * (int(f / 11) % 2))), Vector((0, 0, 1))), step=600)
    P.idle_head(m3, 1, LAST, seed=33, amp=6)
    # production supervisor: tablet with the assembly progress board, held in both hands while he
    # follows the hoist lift and talks it through with the hoist operator (no empty pointing hand)
    m3b = worker((53.4, 20.9), -60, "shopcoat", "white", glasses=True, pose_name="tablet")
    P.add_prop_tablet(m3b, M)
    tl, tr = tablet_hold(m3b)
    P.hold(m3b, "L", 1, LAST, tl, step=600); P.hold(m3b, "R", 1, LAST, tr, step=3)
    look = [(1, 0), (2990, 0), (3040, -35), (3150, -35), (3190, 10), (3260, 10), (3300, -40), (3420, -40), (3460, 0), (LAST, 0)]
    for f, deg in look:
        m3b["head"].rotation_euler = (0, math.radians(14 if deg == 0 else 4), math.radians(deg))
        m3b["head"].keyframe_insert("rotation_euler", frame=f)
    m4 = worker((57.85, 18.72), 90, "coverall", "white", vest=True, pose_name="kneel")
    def steady(f, xx):
        p = world_at(bat, f, (xx, -0.285, 0.36))
        return p if p.z > 0.22 else None
    for side, xx in (("L", -0.25), ("R", 0.25)):
        P.hold(m4, side, 1, LAST, lambda f, xx=xx: steady(f, xx), step=5, rest_pose="kneel", palm=Vector((0, 1, 0)))
    P.idle_head(m4, 1, LAST, seed=34, amp=6)
    E.shop_press("SHOP_PRESS", (47.2, 24.0), M)
    E.workbench("WB_mech", (50.5, 24.1), M, w=2.4)
    E.parts_bins("BINS_mech", (53.5, 24.4), M)
    E.toolbox("TB_mech1", (49.2, 21.4), M); E.toolbox("TB_mech2", (56.4, 21.4), M, rz=0.4)
    C.box("BATT_spare", (0.8, 0.56, 0.24), (45.9, 22.8, 0.12), M["battery_black"], bevel=0.01)
    C.box("BATT_spare2", (0.8, 0.56, 0.24), (45.9, 22.8, 0.37), M["battery_black"], bevel=0.01)

    # =============================================================== STAGE 6 paint (S11)
    E.paint_carrier("CARRIER1", (45.2, 29.4), M)
    E.paint_carrier("CARRIER2", (47.9, 31.4), M)
    # live paint: a wet sand top coat spreads down the grey-primed cab, following the painter's passes
    spray_m = bpy.data.materials.new("cab_spray_live")
    nt_ = spray_m.node_tree if spray_m.use_nodes else None
    spray_m.use_nodes = True; nt_ = spray_m.node_tree; nn_ = nt_.nodes; ll_ = nt_.links
    pbsdf = nn_["Principled BSDF"]
    pbsdf.inputs["Coat Weight"].default_value = 0.0
    geo = nn_.new("ShaderNodeNewGeometry")
    sep = nn_.new("ShaderNodeSeparateXYZ"); ll_.new(geo.outputs["Position"], sep.inputs[0])
    nzp = nn_.new("ShaderNodeTexNoise"); nzp.inputs["Scale"].default_value = 9.0; nzp.inputs["Detail"].default_value = 4.0
    ll_.new(geo.outputs["Position"], nzp.inputs["Vector"])
    wob = nn_.new("ShaderNodeMath"); wob.operation = "MULTIPLY_ADD"; wob.inputs[1].default_value = 0.06; wob.inputs[2].default_value = -0.03
    ll_.new(nzp.outputs["Fac"], wob.inputs[0])
    zz = nn_.new("ShaderNodeMath"); zz.operation = "ADD"; ll_.new(sep.outputs["Z"], zz.inputs[0]); ll_.new(wob.outputs[0], zz.inputs[1])
    edge = nn_.new("ShaderNodeValue"); edge.name = "paint_edge"
    msk = nn_.new("ShaderNodeMapRange"); ll_.new(zz.outputs[0], msk.inputs["Value"])
    d1 = nn_.new("ShaderNodeMath"); d1.operation = "SUBTRACT"; ll_.new(edge.outputs[0], d1.inputs[0]); d1.inputs[1].default_value = 0.015
    d2 = nn_.new("ShaderNodeMath"); d2.operation = "ADD"; ll_.new(edge.outputs[0], d2.inputs[0]); d2.inputs[1].default_value = 0.015
    ll_.new(d1.outputs[0], msk.inputs["From Min"]); ll_.new(d2.outputs[0], msk.inputs["From Max"])
    cmix = nn_.new("ShaderNodeMix"); cmix.data_type = "RGBA"
    cmix.inputs["A"].default_value = (0.24, 0.25, 0.26, 1); cmix.inputs["B"].default_value = (0.60, 0.52, 0.36, 1)
    ll_.new(msk.outputs["Result"], cmix.inputs["Factor"]); ll_.new(cmix.outputs["Result"], pbsdf.inputs["Base Color"])
    rmix = nn_.new("ShaderNodeMapRange"); rmix.inputs["To Min"].default_value = 0.75; rmix.inputs["To Max"].default_value = 0.08
    ll_.new(msk.outputs["Result"], rmix.inputs["Value"]); ll_.new(rmix.outputs["Result"], pbsdf.inputs["Roughness"])
    cw = nn_.new("ShaderNodeMapRange"); cw.inputs["To Min"].default_value = 0.0; cw.inputs["To Max"].default_value = 1.0
    ll_.new(msk.outputs["Result"], cw.inputs["Value"]); ll_.new(cw.outputs["Result"], pbsdf.inputs["Coat Weight"])
    pbsdf.inputs["Coat Roughness"].default_value = 0.03
    spray_m.diffuse_color = (0.4, 0.38, 0.33, 1)
    C.set_coll(veh)
    cab1 = V.cab_shell("PAINT_cab1", M, spray_m); cab1.location = (45.2 - 0.62, 29.4, 0.0)
    cab2 = V.cab_shell("PAINT_cab2", M, M["green_paint"]); cab2.location = (47.9 - 0.62, 31.4, 0.0)
    GRATE = 0.04
    for nm in ("CARRIER1", "CARRIER2"):
        bpy.data.objects[nm].location.z = GRATE
    cab1.location.z = GRATE; cab2.location.z = GRATE
    pt = worker((45.2, 27.90), 90, "painter", "hood", pose_name="stand")
    pt["root"].location.z = GRATE
    GUN = P.spray_gun(pt, "R", "SPRAYGUN", M)
    gun_tip = GUN["tip"]
    face_y = 29.4 - 0.62 - 0.01           # south side face of the cab shell
    GUN_DIST = 0.20                       # HVLP gun-to-panel distance
    S11_0, PASS = 3541, 36
    def pass_of(f):
        k = int((f - S11_0) // PASS) if f >= S11_0 else int((f - 1) // PASS) % 3
        t = ((f - S11_0) % PASS) / PASS if f >= S11_0 else ((f - 1) % PASS) / PASS
        return max(0, min(9, k)), t * t * (3 - 2 * t)
    def pass_z(k):
        return 1.40 - 0.085 * k              # ten passes, 50 % overlap, top of the cab side down to the sill
    def spray(f):
        k, t = pass_of(f)
        d = 1 if k % 2 == 0 else -1
        x = 45.40 + d * (-0.30 + 0.60 * t)  # stroke centred on the gun (right) shoulder: the arm never folds across the chest
        z = pass_z(k)
        aim = Vector((0.0, 1.0, -0.10 if z > 1.0 else 0.05)).normalized()
        return (Vector((x, face_y, z)) - aim * GUN_DIST, aim)
    # body follows the gun: the torso turns with each stroke, bends and the knees flex for the low passes
    pz0 = HB.RIG["pelvis_z"]
    for f in range(1, LAST + 1, 3):
        k, t = pass_of(f)
        d = 1 if k % 2 == 0 else -1
        u = d * (-1 + 2 * t)                  # -1 .. 1 across the stroke (left -> right of the painter)
        low = max(0.0, (1.15 - pass_z(k)) / 0.5)
        pt["chest"].rotation_euler = (math.radians(2.5 * u), math.radians(5 + 18 * low), math.radians(-9 * u))
        pt["chest"].keyframe_insert("rotation_euler", frame=f)
        pt["head"].rotation_euler = (0, math.radians(8 - 6 * low), math.radians(-5 * u))
        pt["head"].keyframe_insert("rotation_euler", frame=f)
        P.plant_legs(pt, f, pz0 - 0.035 * low, ((0.02, None), (-0.02, None)), pelvis_x=0.01 * low)
        if f >= S11_0 - 30:
            edge.outputs[0].default_value = 2.5 if f < S11_0 else pass_z(k) + 0.06 - 0.085 * t
            edge.outputs[0].keyframe_insert("default_value", frame=f)
    edge.outputs[0].default_value = 2.5; edge.outputs[0].keyframe_insert("default_value", frame=S11_0 - 31)
    pt["_live"] = True
    P.hold(pt, "R", 1, LAST, spray, step=3, pole=(-0.45, -0.25, -1.0), tip=GUN["tip_local"], tool_axis=GUN["axis"], up=(0, 0, 1), tool_up=GUN["up"])
    # the left hand carries the hose bundle away from the fresh paint
    hose_hold = lambda f: P.local_pt(pt, (0.26, 0.19, 1.00 + 0.015 * math.sin(f / 23.0)))
    P.hold(pt, "L", 1, LAST, hose_hold, step=6, pole=(-0.55, 0.12, -1.0))   # elbow hangs by the side
    HB.set_grip(pt, "L", 62)
    pt["_live"] = False
    # paint supply: pressure pot fed from the booth's compressed-air drop; fluid + air hoses to the gun
    POT = E.pressure_pot("PAINT_POT", (44.25, 27.45, GRATE), M, rz=math.radians(20))
    AIR = E.air_drop("AIR_DROP", (43.55, 27.05, GRATE), M, rz=math.radians(20))
    m_fluid = C.mat("fluid_hose", (0.02, 0.02, 0.025), rough=0.5)
    m_air = C.mat("air_hose", (0.45, 0.04, 0.03), rough=0.5)
    for nm, gun_pt, pot_pt, mm, off in (("SPRAY_fluid", GUN["fluid"], POT["fluid"], m_fluid, 0.0),
                                        ("SPRAY_air", GUN["air"], POT["air"], m_air, 0.03)):
        bpy.context.view_layer.update()
        pp = pot_pt.matrix_world.translation.copy()
        C.hooked_cable(nm, [(gun_pt, (0, 0, 0)), (gun_pt, (-0.06, 0, 0)), (pt["handL"], (0.0, -0.01 + off * 0.3, -0.075)),
                            (pt["handL"], (-0.05, 0.0, -0.20)), (None, (44.95 + off, 28.05, GRATE + 0.016)), (None, (44.62 + off, 27.75, GRATE + 0.016)),
                            (None, tuple(pp + Vector((0.12, 0.05, -0.62)))), (None, tuple(pp + Vector((0.05, 0.10, -0.05)))),
                            (None, tuple(pp))], 0.008 if mm is m_fluid else 0.0065, mm)
    bpy.context.view_layer.update()
    a_out, a_in = AIR["out"].matrix_world.translation.copy(), POT["air_in"].matrix_world.translation.copy()
    C.hooked_cable("AIR_supply", [(None, tuple(a_out)), (None, tuple(a_out + Vector((0, 0, -0.5)))), (None, (43.75, 27.2, GRATE + 0.016)),
                                  (None, (44.0, 27.35, GRATE + 0.016)), (None, tuple(a_in + Vector((-0.12, 0, -0.5)))), (None, tuple(a_in))],
                   0.0075, C.mat("air_hose_blue", (0.04, 0.15, 0.55), rough=0.5))
    # atomised spray: a flat fan from the air cap to the panel (horns set for a vertical fan)
    # atomised spray: a volumetric fan from the air cap to the panel plus a soft overspray cloud at the panel
    def mist_mat(nm, dens):
        m = bpy.data.materials.new(nm); m.use_nodes = True
        nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Color"].default_value = (0.80, 0.72, 0.54, 1); vol.inputs["Density"].default_value = dens
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0; nz.inputs["Detail"].default_value = 3.0
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = dens
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], vol.inputs["Density"])
        nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
        return m
    mist = C.cyl("SPRAY_mist0", 0.075, GUN_DIST - 0.005, (0, 0, -(GUN_DIST - 0.005) / 2 - 0.004), mist_mat("mist_vol", 170.0),
                 parent=gun_tip, r2=0.004, verts=24)
    mist.scale = (1.0, 0.30, 1.0); mist.visible_shadow = False
    cloud = C.sphere("SPRAY_cloud", 0.13, (0, 0, -GUN_DIST + 0.02), mist_mat("mist_cloud", 30.0), parent=gun_tip)
    cloud.scale = (1.0, 0.55, 0.35); cloud.visible_shadow = False
    pt2 = worker((50.55, 29.6), 180, "coverall", "white", pose_name="tablet", gender="female")   # at the booth window
    P.add_prop_tablet(pt2, M); P.idle_head(pt2, 1, LAST, seed=41, amp=6)
    tl, tr = tablet_hold(pt2)
    P.hold(pt2, "L", 1, LAST, tl, step=600); P.hold(pt2, "R", 1, LAST, tr, step=3)

    # =============================================================== STAGE 7 final assembly (S12)
    C.set_coll(eq)
    # F1 cab marriage at x 56.0 (vehicles face west: rz = pi)
    F1v = V.build_vehicle("F1", "complete", "sand", loc=(56.0, 6.7, 0), rot_z=math.pi, M=M)
    E.dolly("DOLLY_f1", (56.0, 6.7), M)
    cab = F1v["cab"]
    key_loc(cab, 1, (0, 0, 1.25)); key_loc(cab, 3930, (0, 0, 1.25)); key_loc(cab, 4050, (0, 0, 0.0))
    GH2 = E.gantry_hoist("HOIST_f1", (56.0 - 0.6, 6.7), M, h=3.9)
    for fr_, cz in ((1, 1.25), (3930, 1.25), (4050, 0.0)):
        E.key_hook(GH2, fr_, 1.83 + cz + 0.30)
    C.tube_between("HOIST_f1_strap", (0, 0, 0.0), (0, 0, -0.30), 0.012, M["orange_stripe"]).parent = GH2["hook"]
    def cab_guide(f, xl, yl):
        p = world_at(cab, f, (xl, yl, 0.50))                         # lower door edge, about chest height
        return p if p.z > 1.00 else None                              # hands come off before the cab seats
    a1 = worker((55.65, 5.76), 90, "coverall", "white", vest=True, pose_name="stand")
    a2 = worker((55.30, 7.66), -90, "coverall", "white", pose_name="stand")
    for J_, yl in ((a1, 0.634), (a2, -0.634)):
        for side, xl in (("L", 0.20), ("R", 0.62)):
            sgn = 1 if J_ is a1 else -1
            xl2 = 0.82 - xl if sgn > 0 else xl
            P.hold(J_, side, 1, LAST, lambda f, xl2=xl2, yl=yl: cab_guide(f, xl2, yl), step=4,
                   palm=Vector((0, 1, 0)) if J_ is a1 else Vector((0, -1, 0)))
        P.idle_head(J_, 1, LAST, seed=50 + (J_ is a1), amp=8)
    CAB_SIDE = 6.7 - V.BODY_W / 2 - 0.012
    # F2 glass/doors
    V.build_vehicle("F2", "complete", "sand", loc=(50.5, 6.7, 0), rot_z=math.pi, M=M)
    a3 = worker((50.15, 5.62), 90, "coverall", "white", pose_name="work_bench")
    P.hold(a3, "L", 1, LAST, lambda f: Vector((49.90, CAB_SIDE, 1.02)), step=600, palm=Vector((0, 1, 0)))
    P.hold(a3, "R", 1, LAST, lambda f: Vector((50.30 + 0.10 * math.sin(f / 30.0), CAB_SIDE, 1.08 + 0.05 * math.cos(f / 30.0))), step=4,
           palm=Vector((0, 1, 0)))
    P.idle_head(a3, 1, LAST, seed=52, amp=6)
    # F3 interior
    V.build_vehicle("F3", "complete", "sand", loc=(45.0, 6.7, 0), rot_z=math.pi, M=M)
    a4 = worker((44.5, 5.42), 90, "shopcoat", "none", glasses=True, pose_name="reach_low")
    P.hold(a4, "L", 1, LAST, lambda f: Vector((44.25, CAB_SIDE, 1.05)), step=600, palm=Vector((0, 1, 0)))
    P.hold(a4, "R", 1, LAST, lambda f: Vector((44.65 + 0.06 * math.sin(f / 25.0), CAB_SIDE, 0.95)), step=5, palm=Vector((0, 1, 0)))
    P.idle_head(a4, 1, LAST, seed=53, amp=6)
    E.parts_bins("BINS_final", (47.5, 9.4), M, rz=math.pi)
    # F4 wheels (S12b, ~2:15-2:20): the fitter WALKS in carrying the front-left wheel at chest height
    # (planted-foot walk, no sliding), stops square to the hub, squats with heels down, lowers the wheel
    # level with the hub, aligns the bolt circle and pushes it onto the studs while shifting his weight
    # forward, steadies it with the left hand and runs the nuts down with the torque wrench.
    F4v = V.build_vehicle("F4", "complete", "sand", loc=(39.5, 6.7, 0), rot_z=math.pi, M=M)
    wfl = F4v["wheels"][0]
    HUB = Vector((39.5 - V.AXLE_F, 6.7 - V.TRACK_Y, V.WHEEL_R))      # mounted wheel centre (world)
    PRE = HUB - Vector((0, 0.10, 0))                                  # wheel held off the studs, aligned
    Y_END = PRE.y - 0.60                  # squat stance: arms reach the wheel, helmet clears the cab side
    a5 = worker((HUB.x, 4.10), 90, "coverall", "white", pose_name="carry")
    a5["_live"] = True                    # arm IK follows the body as it walks and squats
    WALK0 = 4046
    f_arr = P.walk(a5, [(HUB.x, 4.10), (HUB.x, Y_END)], speed=1.05, f_start=WALK0, arms="none")
    F_SQ0, F_SQ1, F_ON, F_REL, F_WR = f_arr + 2, f_arr + 20, f_arr + 40, f_arr + 44, f_arr + 52
    def ease(t):
        t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
    # squat (feet stay planted where the walk left them), then lean into the push
    pz_walk_end = a5["pelvis"].location.z
    for f in range(F_SQ0, F_ON + 9, 2):
        t = ease((f - F_SQ0) / (F_SQ1 - F_SQ0))
        t2 = ease((f - F_SQ1) / (F_ON - F_SQ1))
        # one knee down (a deep two-foot squat ballooned the seat of the coverall)
        P.kneel_blend(a5, f, t, pz_walk_end, 0.47, down="R", front_x=0.26, pelvis_x=0.045 * t2 / max(t, 1e-3))
        a5["chest"].rotation_euler = (0, math.radians(38 * t + 7 * t2), 0); a5["chest"].keyframe_insert("rotation_euler", frame=f)
        a5["head"].rotation_euler = (0, math.radians(10 - 15 * t), 0); a5["head"].keyframe_insert("rotation_euler", frame=f)
    for f in (1, WALK0):
        a5["chest"].rotation_euler = (0, 0, 0); a5["chest"].keyframe_insert("rotation_euler", frame=f)
        a5["head"].rotation_euler = (0, math.radians(18), 0); a5["head"].keyframe_insert("rotation_euler", frame=f)
    def wheel_at(f):
        """Wheel centre (world) at frame f."""
        if f <= f_arr:
            pw = world_at(a5["pelvis"], min(max(f, WALK0), f_arr))
            return Vector((HUB.x, pw.y + 0.36, pw.z + 0.02))
        if f <= F_SQ1:
            c0 = wheel_at(f_arr)
            return c0.lerp(PRE, ease((f - f_arr) / (F_SQ1 - f_arr)))
        if f <= F_ON:
            return PRE.lerp(HUB, ease((f - F_SQ1) / (F_ON - F_SQ1)))
        return HUB.copy()
    def to_local(w):
        return Vector((39.5 - w.x, 6.7 - w.y, w.z))                  # vehicle rotated 180 deg
    for f in [1] + list(range(WALK0, F_ON + 2, 2)):
        wfl.location = to_local(wheel_at(f)); wfl.keyframe_insert("location", frame=f)
    C.set_interp(wfl, "LINEAR")
    # hands on the tyre at 3 and 9 o'clock (palms on the tread), then the right hand takes the wrench
    def tyre_side(f, side):
        """Carrying: palms on the tread at 3 / 9 o'clock; low down at the hub: at 2 / 10 o'clock."""
        c = wheel_at(f)
        tread = Vector((c.x + (-1 if side == "L" else 1) * (V.WHEEL_R + 0.004), c.y - 0.03, c.z + 0.03))
        if side == "R":                                               # right palm stays on the tread at 3 o'clock
            return tread
        # left palm slides round the shoulder of the tyre onto its outer sidewall (clear of the bumper)
        # and pushes the wheel square onto the studs
        t = ease((f - F_SQ0) / (F_SQ1 - F_SQ0))
        face = Vector((c.x - 0.16, c.y - V.WHEEL_W / 2 - 0.006, c.z - 0.04))
        return tread.lerp(face, t) + Vector((-0.05, -0.05, 0.0)) * math.sin(math.pi * t)
    def tyre_palm(f, side):
        if side == "R":
            return Vector((-1, 0, 0))
        t = ease((f - F_SQ0) / (F_SQ1 - F_SQ0))
        return Vector((1, 0, 0)).lerp(Vector((0, 1, 0)), t).normalized()
    HB.set_grip(a5, "L", 14, frame=1); HB.set_grip(a5, "R", 14, frame=1)
    HB.set_grip(a5, "L", 14, frame=F_SQ0); HB.set_grip(a5, "L", 6, frame=F_SQ1)
    a5["_grip_setL"] = a5["_grip_setR"] = True
    hub_nut = Vector((HUB.x, HUB.y - 0.11, HUB.z + 0.03))
    tw2tip = P.tool_on_hand(a5, "R", "tw2", M, 0.36)
    HB.set_grip(a5, "R", 14, frame=1); HB.set_grip(a5, "R", 14, frame=F_REL); HB.set_grip(a5, "R", 72, frame=F_WR - 2)
    tw2 = [o for o in bpy.data.objects if o.name.startswith("tw2_")]
    for o in tw2:  # the wrench is taken from the trolley once the wheel is on
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=1); o.keyframe_insert("scale", frame=F_WR - 3)
        o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=F_WR - 2)
        C.set_interp(o, "CONSTANT")
    P.hold(a5, "L", 1, WALK0, lambda f: tyre_side(f, "L"), step=WALK0, palm=lambda f: tyre_palm(f, "L"))
    P.hold(a5, "L", WALK0 + 2, F_ON + 2, lambda f: tyre_side(f, "L"), step=2, palm=lambda f: tyre_palm(f, "L"))
    P.hold(a5, "L", F_ON + 4, LAST, lambda f: Vector((HUB.x - 0.16, HUB.y - V.WHEEL_W / 2 - 0.006, HUB.z - 0.04)), step=600,
           palm=Vector((0, 1, 0)))
    P.hold(a5, "R", 1, WALK0, lambda f: tyre_side(f, "R"), step=WALK0, palm=lambda f: tyre_palm(f, "R"))
    P.hold(a5, "R", WALK0 + 2, F_REL, lambda f: tyre_side(f, "R"), step=2, palm=lambda f: tyre_palm(f, "R"))
    def ratchet_fn(f):
        ph = ((f - F_WR) % 30) / 30.0
        t = ph / 0.65 if ph < 0.65 else 1 - (ph - 0.65) / 0.35
        ang = math.radians(-22 + 36 * t)                              # handle below the wheel arch
        d = Vector((math.cos(ang), 0, math.sin(ang)))
        return (hub_nut + d * 0.36, -d)
    def reach_wrench(f):                                              # hand travels to the nut
        t = ease((f - F_REL) / (F_WR - F_REL))
        p0 = tyre_side(F_REL, "R"); p1, a1 = ratchet_fn(F_WR)
        return (p0.lerp(p1, t) + Vector((0, -0.10 * math.sin(math.pi * t), 0)), a1)   # hand comes out round the tyre
    P.hold(a5, "R", F_REL + 2, F_WR - 2, reach_wrench, step=2, up=(0, -1, 0), tool_up=(0, 0, 1))
    P.hold(a5, "R", F_WR, LAST, ratchet_fn, step=3, up=(0, -1, 0), tool_up=(0, 0, 1))
    a5["_live"] = False
    E.toolbox("TB_f4", (40.9, 4.4), M)
    # F5 box body lowered by jib crane
    F5v = V.build_vehicle("F5", "boxvan", "sand", loc=(32.0, 6.7, 0), rot_z=math.pi, M=M)
    bx = F5v["box"]
    key_loc(bx, 1, (0, 0, 0.9)); key_loc(bx, 4230, (0, 0, 0.9)); key_loc(bx, 4360, (0, 0, 0.0))
    JC = E.jib_crane("JIB_f5", (32.0 + 0.6, 9.7), M, rz=-math.pi / 2)
    hook = JC["hook"]
    # box top centre (vehicle local x -0.6) sits under the trolley
    for fr_, bz in ((1, 0.9), (4230, 0.9), (4360, 0.0)):
        E.key_hook(JC, fr_, (2.10 + bz + 0.55) - 4.0)
    for k, (dx, dy) in enumerate(((-0.6, -0.5), (-0.6, 0.5), (0.6, -0.5), (0.6, 0.5))):
        st = C.tube_between(f"JIB_sling{k}", (0, 0, 0), (dx, dy, -0.55), 0.008, M["orange_stripe"])
        st.parent = hook
    a6 = worker((32.75, 5.68), 90, "coverall", "yellow", vest=True, pose_name="stand")
    def box_guide(f, xl):
        p = world_at(bx, f, (xl, 0.668, 0.82))                       # near the lower edge of the body
        return p if p.z > 1.01 else None
    for side, xl in (("L", -0.50), ("R", -0.95)):
        P.hold(a6, side, 1, LAST, lambda f, xl=xl: box_guide(f, xl), step=4, palm=Vector((0, 1, 0)))
    P.idle_head(a6, 1, LAST, seed=56, amp=8)
    a7 = worker((33.4, 8.6), -120, "coverall", "white", vest=True, pose_name="tablet"); P.add_prop_tablet(a7, M)
    tl, tr = tablet_hold(a7)
    P.hold(a7, "L", 1, LAST, tl, step=600); P.hold(a7, "R", 1, LAST, tr, step=3); P.idle_head(a7, 1, LAST, seed=51)

    # =============================================================== STAGE 8 QC + hero vehicle (S13, S14)
    E.four_post_lift("QC_LIFT", (17.5, 6.8), M)
    HT = E.headlamp_tester("QC_HEADLAMP", (15.2, 6.8), M, rz=math.pi)
    key_loc(HT["root"], 4745, (15.2, 6.8, 0)); key_loc(HT["root"], 4800, (15.2, 9.2, 0))
    E.laptop_cart("QC_LAPTOP", (15.9, 4.9), M, rz=math.pi / 2)
    hero = V.build_vehicle("HERO", "boxvan", "sand", loc=(17.5, 6.8, 0), rot_z=math.pi, M=M, lights_on=True)
    heads = []
    for i, w in enumerate(hero["wheels"]):
        h = C.box(f"QC_alignhead{i}", (0.12, 0.08, 0.12), (0, (0.13 if i % 2 == 0 else -0.13), 0), M["machine_dark"], parent=w)
        heads.append(h)
    q1 = worker((16.1, 4.45), 95, "whitecoat", "none", glasses=True, pose_name="tablet", gender="female"); P.add_prop_tablet(q1, M); P.idle_head(q1, 1, LAST, seed=61)
    tl, tr = tablet_hold(q1)
    P.hold(q1, "L", 1, LAST, tl, step=600); P.hold(q1, "R", 1, LAST, tr, step=3)
    # inspector: feeler gauge along the door shut-line, then fixes the PASS tag
    q2 = worker((17.1, 5.55), 90, "whitecoat", "none", glasses=True, pose_name="work_bench")
    P.tool_on_hand(q2, "R", "GAUGE", M, 0.08, kind="gauge")
    seam_x, side_y = 17.0, 6.8 - 0.62
    def inspect(f):
        z = 0.82 + 0.22 * (0.5 - 0.5 * math.cos(f / 40.0))   # door skin below the window line
        # fist 8 cm off the door: the 8 cm feeler blade sits in the shut-line (it hung 6 cm short in the air)
        return (Vector((seam_x, side_y - 0.081, z)), Vector((0, 1, 0)))
    P.hold(q2, "R", 1, 4636, inspect, step=4)
    # gauge back in the pocket, then the open palm presses the PASS sticker onto the door, below the window
    gauge = [o for o in bpy.data.objects if o.name.startswith("GAUGE_") and o.type == "MESH"]
    for o in gauge:
        o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=4640)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=4641)
        C.set_interp(o, "CONSTANT")
    HB.set_grip(q2, "R", 80, frame=1); HB.set_grip(q2, "R", 80, frame=4640); HB.set_grip(q2, "R", 12, frame=4652)
    HB.set_grip(q2, "R", 12, frame=LAST)
    TAG = Vector((17.20, side_y, 1.02))                      # sticker centre on the door skin
    def press(f):
        if f > 4700:
            return None
        t = min(1.0, max(0.0, (f - 4642) / 28.0)); t = t * t * (3 - 2 * t)
        start = Vector((seam_x, side_y - 0.14, 1.10))
        return start.lerp(TAG - Vector((0, 0.003, 0)), t)
    P.hold(q2, "R", 4642, 4704, press, step=2, palm=Vector((0, 1, 0)))
    P.add_prop_tablet(q2, M, side="L")
    P.hold(q2, "L", 1, LAST, lambda f: (P.local_pt(q2, (0.26, 0.14, 1.02)), Vector(q2["root"].matrix_world.to_3x3() @ Vector((-0.5, 0, 0.85)))), step=600)
    P.idle_head(q2, 1, LAST, seed=62, amp=6)
    q3 = worker((13.8, 8.7), -40, "coverall", "white", vest=True, pose_name="tablet"); clipboard_job(q3, seed=63)
    tag = C.box("PASS_tag", (0.09, 0.003, 0.07), (TAG.x, TAG.y - 0.0015, TAG.z), M["screen_green"])
    tag.scale = (0, 0, 0); tag.keyframe_insert("scale", frame=4671)      # appears under the pressing palm
    tag.scale = (1, 1, 1); tag.keyframe_insert("scale", frame=4672)
    C.set_interp(tag, "CONSTANT")
    # alignment heads come off before driving away
    for h in heads:
        h.scale = (1, 1, 1); h.keyframe_insert("scale", frame=4740)
        h.scale = (0, 0, 0); h.keyframe_insert("scale", frame=4741)
        C.set_interp(h, "CONSTANT")
    tag2 = C.plane("PASS_tag_text", (0.06, 0.03), (0, -0.0018, 0), M["led"], rot=(math.pi / 2, 0, 0))
    tag2.parent = tag
    tag2.location = (-0.006, 0, 0.02)
    # S14 reveal: roller door opens to daylight; the finished van turns on a lit display turntable
    rd = bpy.data.objects["roller_door_reveal"]
    key_loc(rd, 1, rd.location.copy()); key_loc(rd, 4760, rd.location.copy())
    rd.scale = (1, 1, 1); rd.keyframe_insert("scale", frame=4760)
    key_loc(rd, 4850, (rd.location.x, rd.location.y, 4.35))
    rd.scale = (1, 1, 0.03); rd.keyframe_insert("scale", frame=4850)
    TX, TY, TOP = 6.5, 4.2, 0.11
    C.set_coll(eq)
    C.cyl("SHOW_base", 2.15, 0.08, (TX, TY, 0.04), M["machine_dark"], verts=96)
    C.cyl("SHOW_ledring", 2.16, 0.018, (TX, TY, 0.055), C.mat("show_led", (0.9, 0.95, 1.0), emit=(0.85, 0.92, 1.0), emit_str=6), verts=96)
    srot = C.empty("SHOW_rot", (TX, TY, 0.08))
    C.cyl("SHOW_top", 2.05, 0.03, (0, 0, 0.015), C.mat_noise("show_plate", (0.16, 0.16, 0.17), (0.22, 0.22, 0.23), scale=40, rough=(0.25, 0.45), metal=0.8), verts=96, parent=srot)
    for k in range(8):
        a_ = k * math.pi / 4
        C.box(f"SHOW_groove{k}", (1.9, 0.012, 0.004), (0.98 * math.cos(a_), 0.98 * math.sin(a_), 0.031), M["black_plastic"], rot=(0, 0, a_), parent=srot)
    for i, (dx, dy) in enumerate(((2.6, 2.4), (-2.4, 2.8), (0.5, -3.0))):
        L = bpy.data.lights.new(f"SHOW_light{i}", "AREA"); L.size = 2.5; L.energy = 260; L.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(f"SHOW_light{i}", L); lo.location = (TX + dx, TY + dy, 4.2); C.link(lo)
        d = Vector((TX, TY, 0.8)) - lo.location; lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    hr = hero["root"]
    yaw0, yaw1 = math.radians(62), math.radians(62 + 360)
    for fr_, loc, yaw in ((1, (17.5, 6.8, 0), math.pi), (4740, (17.5, 6.8, 0), math.pi), (4741, (TX, TY, TOP), yaw0), (5160, (TX, TY, TOP), yaw1)):
        hr.location = loc; hr.keyframe_insert("location", frame=fr_)
        hr.rotation_euler = (0, 0, yaw); hr.keyframe_insert("rotation_euler", frame=fr_, index=2)
    C.set_interp(hr, "CONSTANT")
    for fc in C.fcurves(hr):
        if fc.data_path == "rotation_euler":
            for kp in fc.keyframe_points:
                if abs(kp.co.x - 4741) < 0.5:
                    kp.interpolation = "LINEAR"
    srot.rotation_euler = (0, 0, yaw0); srot.keyframe_insert("rotation_euler", frame=4741, index=2)
    srot.rotation_euler = (0, 0, yaw1); srot.keyframe_insert("rotation_euler", frame=5160, index=2)
    C.set_interp(srot, "LINEAR")
    # the team gathers around the turntable (away from the camera side); some applaud
    C.set_coll(people)
    team = []
    outfits = ["coverall", "shopcoat", "whitecoat", "coverall", "office", "coverall", "welder", "coverall", "whitecoat", "shopcoat"]
    for i, ang in enumerate((78, 102, 126, 150, 174, 198, 222, 246, 270, 294)):
        a_ = math.radians(ang)
        x, y = TX + 3.15 * math.cos(a_), TY + 3.15 * math.sin(a_)
        clapper = True                       # the whole team applauds the finished van
        J = worker((x, y), ang + 180, outfits[i], "white" if outfits[i] == "coverall" else "none", vest=(i % 3 == 0),
                   pose_name="stand" if clapper else ["stand", "arms_crossed", "hand_chin", "stand", "arms_crossed"][i % 5],
                   gender="female" if i in (2, 4) else "male")
        appear(J["root"], 4741, (x, y, 0))
        if clapper:
            P.idle_head(J, 4741, LAST, seed=100 + i, amp=10)
            P.clap(J, 4905 + 11 * ((i * 7) % 10), 5150, seed=i)
        else:
            P.idle(J, 4741, LAST, seed=100 + i)
        team.append(J)

    # extra people walking through the hall (life in wide shots)
    for i, (pts, f0) in enumerate(((((25, 12.5), (45, 12.0), (58, 12.4)), 1300), (((50, 11.5), (30, 11.8), (12, 12.2)), 1350),
                                   (((9, 11.8), (24, 12.4), (34, 12.0)), 2650), (((44, 12.6), (52, 12.2), (58, 11.0)), 3100),
                                   (((60, 2.0), (40, 2.2), (24, 2.4)), 3900), (((22, 2.5), (40, 2.0)), 4380))):
        J = worker(pts[0], 0, ["coverall", "whitecoat", "shopcoat"][i % 3], "white" if i % 3 == 0 else "none", vest=(i % 2 == 0))
        P.walk(J, list(pts), f_start=f0)

    # =============================================================== emblem end card (separate black stage)
    C.set_coll(C.coll("30_endcard"))
    ex, ey = 1000.0, 0.0
    blk = C.mat("void_black", (0.002, 0.002, 0.002), rough=0.6)
    C.box("END_room", (12, 12, 8), (ex, ey + 2, 2), blk)
    bpy.data.objects["END_room"].modifiers.new("flip", "SOLIDIFY").thickness = -0.1
    piv = C.empty("END_pivot", (ex, ey, 1.6))
    lg = F.logo_disc(M, "END_logo", (ex, ey, 1.6), 0.6, facing=-1)
    lg.parent = piv
    bez = bpy.data.objects["END_logo_bezel"]; bez.parent = piv; bez.location = (0, 0, 0)
    lg.location = (0, -(0.03 + 0.008), 0)
    piv.rotation_euler = (0, 0, math.radians(-25)); piv.keyframe_insert("rotation_euler", frame=5161)
    piv.rotation_euler = (0, 0, math.radians(8)); piv.keyframe_insert("rotation_euler", frame=5280)
    for i, (pos, en) in enumerate((((ex - 2.5, ey - 2.5, 3.0), 400), ((ex + 2.0, ey - 3.0, 0.8), 150))):
        L = bpy.data.lights.new(f"END_light{i}", "AREA"); L.size = 1.5; L.energy = en
        lo = bpy.data.objects.new(f"END_light{i}", L); lo.location = pos; C.link(lo)
        d = Vector((ex, ey, 1.6)) - Vector(pos); lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sweep = bpy.data.lights.new("END_sweep", "AREA"); sweep.size = 0.4; sweep.size_y = 3.0; sweep.shape = "RECTANGLE"; sweep.energy = 300
    so = bpy.data.objects.new("END_sweep", sweep); C.link(so)
    so.rotation_euler = (math.radians(70), 0, 0)
    key_loc(so, 5161, (ex - 3, ey - 2.0, 2.0)); key_loc(so, 5280, (ex + 3, ey - 2.0, 2.0))

    # =============================================================== cameras
    C.set_coll(C.coll("40_cameras"))
    cam_path("CAM_A_drone", [
        (1, (-160, -340, 150), (25, 0, 0)), (220, (-90, -250, 105), (25, -3, 0)), (420, (-20, -150, 55), (24, -15, 2)),
        (560, (40, -95, 28), (22, -8, 3)), (720, (36, -62, 12), (25, -15, 2)), (840, (26.5, -48, 3.0), (25.5, -25, 1.8)),
        (940, (25.5, -22, 1.8), (21.2, -7, 2.7)), (1020, (25.5, -8.4, 1.65), (23.6, 0, 1.55)),
        (1080, (24.8, -4.6, 1.65), (21.8, -0.2, 1.6)), (1170, (22.8, -3.0, 1.6), (21.2, -0.2, 2.25)),
        (1260, (20.6, -2.9, 1.6), (19.2, -0.2, 2.25)), (1350, (18.2, -3.0, 1.6), (16.8, -0.2, 2.2)),
        (1420, (15.0, -2.2, 1.65), (13.7, 0.0, 1.7)), (1480, (13.7, 0.4, 1.75), (13.9, 8.0, 2.0)),
        (1580, (14.2, 3.0, 3.8), (32, 15, 1.5)), (1680, (13.0, 2.0, 6.2), (36, 17, 0.8))], lens=24)
    cam_path("CAM_S06", [(1681, (9.0, 11.6, 2.1), (3.6, 19.0, 0.9)), (1920, (8.2, 12.8, 2.0), (3.8, 20.0, 1.0))], lens=26, dof=8.0)
    c = cam_path("CAM_S07a", [(1921, (16.7, 21.3, 1.95), (14.2, 19.0, 0.95)), (2080, (16.4, 21.0, 1.85), (14.0, 19.0, 0.95))], lens=26, dof=5.6)
    c.constraints[0].target = LZ["tip"]; c.data.dof.focus_object = LZ["tip"]
    cam_path("CAM_S07b", [(2081, (15.6, 18.6, 1.9), (18.5, 21.6, 1.05)), (2240, (16.2, 18.3, 1.85), (18.6, 21.6, 1.05))], lens=28, dof=5.6)
    cam_path("CAM_S07c", [(2241, (21.05, 17.75, 1.78), (22.05, 19.85, 1.25)), (2400, (21.35, 17.85, 1.72), (22.05, 19.85, 1.22))], lens=30, dof=5.6)
    cam_path("CAM_S08", [(2401, (25.2, 15.0, 2.3), (28.2, 19.0, 0.8)), (2700, (26.2, 14.7, 2.1), (28.3, 19.1, 0.8))], lens=26, dof=5.6)
    cam_path("CAM_S09a", [(2701, (46.2, 21.0, 3.3), (40.0, 21.6, 0.9)), (2880, (45.9, 19.6, 2.9), (40.0, 21.4, 0.9))], lens=24)
    c = cam_path("CAM_S09b", [(2881, (40.05, 22.45, 1.55), (39.32, 21.56, 0.84)), (3000, (40.0, 22.38, 1.50), (39.70, 21.56, 0.84))], lens=35, dof=5.6)
    c.constraints[0].target = RB[0]["tip"]; c.data.dof.focus_object = RB[0]["tip"]
    cam_path("CAM_S09c", [(3001, (41.5, 13.1, 1.75), (43.7, 15.3, 1.3)), (3120, (41.8, 13.2, 1.75), (43.2, 16.6, 1.3))], lens=30, dof=5.6)
    cam_path("CAM_S10", [(3121, (46.0, 16.4, 0.75), (48.5, 19.6, 0.6)), (3540, (56.4, 16.6, 0.95), (58.5, 19.8, 0.8))], lens=28, interp="LINEAR")
    cam_path("CAM_S11", [(3541, (49.3, 27.5, 1.7), (45.3, 29.4, 1.2)), (3900, (48.4, 27.9, 1.6), (45.0, 29.4, 1.1))], lens=30, dof=4.0)
    cam_path("CAM_S12a", [(3901, (59.0, 10.6, 2.4), (55.8, 6.7, 1.3)), (4060, (59.2, 10.0, 2.0), (55.8, 6.7, 1.0))], lens=28)
    cam_path("CAM_S12b", [(4061, (36.3, 4.7, 0.95), (38.5, 5.8, 0.4)), (4200, (36.5, 4.5, 0.9), (38.5, 6.0, 0.35))], lens=30, dof=4.0)
    cam_path("CAM_S12c", [(4201, (33.2, 1.4, 5.4), (32.0, 6.7, 1.4)), (4380, (31.0, 1.8, 4.8), (32.0, 6.7, 1.2))], lens=24)
    cam_path("CAM_S13a", [(4381, (13.4, 3.4, 1.45), (16.4, 6.6, 0.85)), (4500, (13.8, 3.2, 1.45), (16.6, 6.6, 0.9))], lens=28, dof=5.6)
    cam_path("CAM_S13b", [(4501, (18.75, 5.80, 1.52), (17.00, 5.75, 1.15)), (4620, (18.55, 5.78, 1.50), (17.00, 5.75, 1.12))], lens=32, dof=4.0)
    cam_path("CAM_S13c", [(4621, (15.8, 4.6, 1.5), (16.84, 6.0, 1.15)), (4740, (16.0, 4.8, 1.45), (16.84, 6.0, 1.15))], lens=50, dof=2.8)
    hero_root = hero["root"]
    c14 = cam_path("CAM_S14", [
        (4741, (13.2, 7.9, 2.1), (6.5, 4.2, 0.95)), (4950, (12.4, 4.9, 1.55), (6.5, 4.2, 1.0)),
        (5160, (11.3, 1.9, 1.3), (6.5, 4.2, 1.05))], lens=32)
    cam_path("CAM_END", [(5161, (ex, ey - 3.3, 1.6), (ex, ey, 1.6)), (5280, (ex, ey - 2.9, 1.62), (ex, ey, 1.6))], lens=55)
    build_inserts(M, worker, people, eq, hero)

    # camera switching via timeline markers
    for name, f0, f1, cam in SHOTS:
        mk = sc.timeline_markers.new(name.split()[0], frame=f0)
        mk.camera = bpy.data.objects[cam]
    sc.camera = bpy.data.objects["CAM_A_drone"]

    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    print("SAVED", OUT_BLEND, "objects:", len(bpy.data.objects))


# ------------------------------------------------------------------ inserted shots (revision 5)

def only_during(objs, f0, f1, visible=True):
    """Key hide_render so objects render only inside [f0, f1] (visible=True) or everywhere except it."""
    seen = set()
    for o in objs:
        for ob in [o] + list(o.children_recursive):
            if ob.name in seen:
                continue
            seen.add(ob.name)
            for fc in C.fcurves(ob):                     # a later, narrower call replaces earlier keys
                if fc.data_path == "hide_render":
                    fc.keyframe_points.clear()
            for f, h in ((1, visible), (f0, not visible), (f1 + 1, visible)):
                ob.hide_render = h; ob.keyframe_insert("hide_render", frame=f)
            for fc in C.fcurves(ob):
                if fc.data_path == "hide_render":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def chips(name, emitter_parent, M, f0, f1, rate=500):
    """Band-saw chips: small steel curls thrown out of the cut, falling under gravity."""
    em = C.sphere(name + "_em", 0.01, (0, 0, 0), M["steel"], parent=emitter_parent, segs=6, rings=4)
    inst = bpy.data.objects.get("chip_instance")
    if inst is None:
        inst = C.box("chip_instance", (1.0, 0.35, 0.12), (0, -500, -520), C.mat("chip_steel", (0.95, 0.88, 0.72), metal=1.0, rough=0.08))
        inst.hide_render = True
    ps = em.modifiers.new(name + "_ps", "PARTICLE_SYSTEM").particle_system
    st = ps.settings
    st.count = int(rate * (f1 - f0) / 30)
    st.frame_start, st.frame_end = f0, f1
    st.lifetime, st.lifetime_random = 22, 0.5
    st.emit_from = "VERT"
    st.normal_factor, st.factor_random = 0.5, 0.9
    st.render_type = "OBJECT"; st.instance_object = inst
    st.particle_size, st.size_random = 0.0085, 0.6
    st.use_rotations = True; st.rotation_mode = "VEL"; st.use_dynamic_rotation = True
    st.physics_type = "NEWTON"
    em.show_instancer_for_render = False
    return em


def ghost_material(mat, val):
    """Copy of `mat` that blends to an X-ray look (clear with cyan edge glow) as `val` goes 0 -> 1."""
    g = bpy.data.materials.get("XR_" + mat.name)
    if g is not None:
        return g
    g = mat.copy(); g.name = "XR_" + mat.name
    nt = g.node_tree; n = nt.nodes; l = nt.links
    out = [x for x in n if x.type == "OUTPUT_MATERIAL"][0]
    src = out.inputs["Surface"].links[0].from_socket
    tr = n.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.97, 0.99, 1.0, 1)
    lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    pw = n.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.6
    l.new(lw.outputs["Facing"], pw.inputs[0])
    mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.8
    l.new(pw.outputs[0], mul.inputs[0])
    em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.25, 0.70, 1.0, 1)
    l.new(mul.outputs[0], em.inputs["Strength"])
    add = n.new("ShaderNodeAddShader"); l.new(tr.outputs[0], add.inputs[0]); l.new(em.outputs[0], add.inputs[1])
    mx = n.new("ShaderNodeMixShader")
    v = n.new("ShaderNodeValue"); v.name = "xray"
    for f, x in val:
        v.outputs[0].default_value = x; v.outputs[0].keyframe_insert("default_value", frame=f)
    l.new(v.outputs[0], mx.inputs[0]); l.new(src, mx.inputs[1]); l.new(add.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    return g


def build_inserts(M, worker, people, eq, hero):
    import json
    sc = bpy.context.scene
    sc.cycles.transparent_max_bounces = max(sc.cycles.transparent_max_bounces, 24)
    # ============================================================ S07d/e automatic bundle band saw
    C.set_coll(eq)
    CX, CY = 29.0, 23.15
    SW = E.bundle_saw("SAW", (CX, CY), M)
    Z, root = SW["Z"], SW["root"]
    head, stock, sh, shj = SW["head"], SW["stock"], SW["shuttle"], SW["shjaw"]
    Z_UP, Z_APP, Z_CUT = Z + 0.20, Z + 2 * E.RHS_A + 0.015, Z - 0.012
    PIECE, X_HOME, STOP_BACK = 0.66, -1.36, 1.12
    def kl(ob, f, loc):
        ob.location = loc; ob.keyframe_insert("location", frame=f)
    def jaws(f, closed):
        for jw in SW["jaws"]:
            kl(jw, f, (jw.location.x, 0.0 if closed else 0.05, Z))
    s_len = 1.0
    kl(head, W0 - 1, (0, 0, Z_UP)); kl(stock, W0 - 1, (0, 0, 0)); stock.scale = (1, 1, 1); stock.keyframe_insert("scale", frame=W0 - 1)
    kl(sh, W0 - 1, (X_HOME, 0, Z)); kl(shj, W0 - 1, (0, 0, 0)); jaws(W0 - 1, True)
    cool = SW["coolant"]; cool.scale = (0, 0, 0); cool.keyframe_insert("scale", frame=W0 - 1)
    starts = []
    pieces = []
    land_z = [0.14 + 2 * E.RHS_A + E.RHS_A / 2 + 0.004, 0.14 + 3 * E.RHS_A + E.RHS_A / 2 + 0.008]
    for k, c0 in enumerate((3128, 3308)):
        starts.append(c0)
        if k == 0:
            jaws(c0 - 6, True)
        jaws(c0, False)                                               # vises open, shuttle holds the bundle
        kl(sh, c0, (X_HOME, 0, Z)); kl(stock, c0, (0, 0, 0))
        kl(sh, c0 + 22, (X_HOME + PIECE, 0, Z)); kl(stock, c0 + 22, (PIECE, 0, 0))   # feed one piece length
        jaws(c0 + 22, False); jaws(c0 + 28, True)                     # clamp
        kl(shj, c0 + 28, (0, 0, 0)); kl(shj, c0 + 32, (0, 0.04, 0))   # shuttle lets go and returns
        kl(sh, c0 + 32, (X_HOME + PIECE, 0, Z)); kl(sh, c0 + 57, (X_HOME, 0, Z))
        kl(shj, c0 + 57, (0, 0.04, 0)); kl(shj, c0 + 62, (0, 0, 0))
        fa, fb = c0 + 40, c0 + 130                                    # cut
        kl(head, c0 + 28, (0, 0, Z_UP)); kl(head, fa, (0, 0, Z_APP)); kl(head, fb, (0, 0, Z_CUT))
        kl(head, fb + 18, (0, 0, Z_UP))
        cool.scale = (0, 0, 0); cool.keyframe_insert("scale", frame=fa - 2)
        cool.scale = (1, 1, 1); cool.keyframe_insert("scale", frame=fa)
        cool.keyframe_insert("scale", frame=fb)
        cool.scale = (0, 0, 0); cool.keyframe_insert("scale", frame=fb + 2)
        for j_, tp in enumerate(SW["tips"]):
            chips(f"SAW_chips{k}{j_}", tp, M, fa + 3, fb - 2, rate=2600)
        kf = SW["kerf"]
        kf.scale = (1, 1, 0.0001); kf.keyframe_insert("scale", frame=fa)
        kf.scale = (1, 1, (Z + 2 * E.RHS_A) - Z_CUT); kf.keyframe_insert("scale", frame=fb)
        kf.scale = (1, 1, 0.0001); kf.keyframe_insert("scale", frame=fb + 1)
        # stock loses the cut piece: front end back at the blade, back end stays where it was
        kl(stock, fb, (PIECE, 0, 0)); stock.scale = (s_len, 1, 1); stock.keyframe_insert("scale", frame=fb)
        s_len = (4.6 * s_len - PIECE - 0.002) / 4.6
        kl(stock, fb + 1, (0, 0, 0)); stock.scale = (s_len, 1, 1); stock.keyframe_insert("scale", frame=fb + 1)
        for fc in C.fcurves(stock):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - fb) < 0.5:
                    kp.interpolation = "CONSTANT"
        jaws(fb + 4, True); jaws(fb + 10, False)
        # the cut piece: 6 loose tubes riding on a carrier empty along the outfeed, then kicked into the basket
        pe = C.empty(f"SAW_piece{k}", (0.0015, 0, 0), parent=root, size=0.1)
        kl(pe, fb, (0.0015, 0, 0)); kl(pe, fb + 8, (0.0015, 0, 0)); kl(pe, fb + 36, (STOP_BACK, 0, 0))
        tubes = []
        rnd = random.Random(30 + k)
        for i, (iy, iz) in enumerate(E.BUNDLE):
            t = E.square_tube(f"SAW_p{k}_{i}", PIECE, SW["m_rhs"], x0=0.0)
            t.parent = pe
            y0, z0 = iy * (E.RHS_A + E.RHS_GAP), Z + E.RHS_A / 2 + iz * E.RHS_A
            kl(t, fb + 36, (0, y0, z0))
            t.rotation_euler = (0, 0, 0); t.keyframe_insert("rotation_euler", frame=fb + 36)
            d = 2 * i + rnd.randint(0, 2)                             # staggered roll-off
            kl(t, fb + 40 + d, (0, 0.30 + y0 * 0.3, z0 - 0.02))
            kl(t, fb + 46 + d, (rnd.uniform(-0.03, 0.03), 0.70, Z - 0.20))
            tx = SW["basket"][1] - 0.16 + (i % 3) * 0.08 + rnd.uniform(-0.01, 0.01)
            kl(t, fb + 52 + d, (rnd.uniform(-0.05, 0.05), tx, land_z[k] + (i // 3) * 0.0))
            t.rotation_euler = (math.radians(rnd.uniform(-25, 25)), 0, math.radians(rnd.uniform(-5, 5)))
            t.keyframe_insert("rotation_euler", frame=fb + 46 + d)
            t.rotation_euler = (0, 0, math.radians(rnd.uniform(-5, 5))); t.keyframe_insert("rotation_euler", frame=fb + 52 + d)
            tubes.append(t)
        pe.scale = (0, 0, 0); pe.keyframe_insert("scale", frame=fb - 1)
        pe.scale = (1, 1, 1); pe.keyframe_insert("scale", frame=fb)
        C.set_interp(pe, "LINEAR")
        pieces.append(pe)
    for ob in (sh, shj, *SW["jaws"]):
        C.set_interp(ob, "BEZIER")
    C.set_interp(SW["kerf"], "LINEAR")
    for fc in C.fcurves(head):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    # operator at the pendant: presses Start before each cycle, then watches the cut
    C.set_coll(people)
    op = worker((CX - 0.95, CY - 1.38), 90, "coverall", "white", vest=True, pose_name="stand")
    pd = SW["pendant"]
    btn = pd.matrix_world @ Vector((0.13, -0.052 - 0.004, 0.01))
    def press(f):
        for c0 in starts:
            if c0 - 14 <= f <= c0 + 2:
                return btn
        return None
    P.hold(op, "R", W0, W1, press, step=2, palm=Vector((0, 1, -0.15)))
    P.idle_head(op, W0, W1, seed=71, amp=6)
    saw_objs = [root, op["root"], bpy.data.objects["chip_instance"]]
    only_during([o for o in saw_objs if o.name != "chip_instance"], W0, 3480)

    # ============================================================ S13d/e QC: cab interior + X-ray
    C.set_coll(bpy.data.collections["15_vehicles"] if "15_vehicles" in bpy.data.collections else eq)
    hx = V.build_vehicle("HEROX", "boxvan", "sand", loc=(17.5, 6.8, 0), rot_z=math.pi, M=M, lights_on=True, open_cab=True)
    for i, w in enumerate(hx["wheels"]):
        C.box(f"QCX_alignhead{i}", (0.12, 0.08, 0.12), (0, (0.13 if i % 2 == 0 else -0.13), 0), M["machine_dark"], parent=w)
    pack = bpy.data.objects["HEROX_pack"]
    pack.material_slots[0].material = C.mat("pack_casing", (0.20, 0.24, 0.30), metal=0.7, rough=0.35)
    C.box("HEROX_packstripe", (0.80, 0.006, 0.04), (0, -0.283, 0.36), M["orange_hv"], parent=pack.parent)
    only_during([hero["root"]], W0, W1, visible=False)
    only_during([hx["root"]], W0, W1, visible=True)
    cab = hx["cab"]
    it = hx["interior"]
    # cab courtesy light (soft), only for the interior shot
    L = bpy.data.lights.new("HEROX_cablight", "AREA"); L.size = 0.4; L.energy = 6; L.color = (1.0, 0.93, 0.82)
    lo = bpy.data.objects.new("HEROX_cablight", L); C.link(lo); lo.parent = cab; lo.location = (0.30, 0, 1.70)
    # diagnostic screen: 3 states during the interior shot
    for k, (a, b) in enumerate(((W0, 3185), (3186, 3245), (3246, W1))):
        only_during([it["touch"][k]], a, b)
    # QC inspector in the driver's seat: hands on the wheel, turns it lock-to-lock for the steering check
    C.set_coll(people)
    qi = worker((0, 0), 0, "whitecoat", "none", glasses=True, pose_name="carry")
    qi["root"].parent = cab; qi["root"].location = (0.25, V.DRIVER_Y, 0.0); qi["root"].rotation_euler = (0, 0, 0)
    h_ = qi["h"]
    pz_seat = (V.SEAT_TOP + 0.115) / h_
    P.plant_legs(qi, None, pz_seat, ((0.45 / h_, None), (0.45 / h_, None)))
    for side in ("L", "R"):
        sg = 1 if side == "L" else -1
        Hh = Vector((0.0, sg * HB.RIG["hip_y"], pz_seat + HB.RIG["hip_dz"]))
        A = Vector((0.45 / h_, sg * HB.RIG["hip_y"], (V.CAB_FLOOR / h_) + HB.RIG["ankle_z"]))
        hp, kn, an, _ = P._leg_angles(Hh, A, 0.0, 0.0, side)
        qi["hip" + side].rotation_euler = hp; qi["knee" + side].rotation_euler = kn; qi["ankle" + side].rotation_euler = an
    qi["chest"].rotation_euler = (0, math.radians(6), 0)
    bpy.context.view_layer.update()
    qi["_chestM"] = qi["chest"].matrix_world.copy(); qi["_root0"] = qi["root"].matrix_world.translation.copy()
    spin = it["spin"]
    steer = ((W0, 0), (3192, 0), (3212, 75), (3226, 75), (3250, -75), (3264, -75), (3282, 0), (W1, 0))
    for f, deg in steer:
        spin.rotation_euler = (0, 0, math.radians(deg)); spin.keyframe_insert("rotation_euler", frame=f, index=2)
    # Hands at ten-to-two: the rim tube runs through each closed fist (P.GRIP_BAR), along the knuckle line,
    # thumb toward the top of the wheel, palm toward the dash, back of the hand toward the driver. The fist
    # turns with the rim, so it never slides into or through it.
    bpy.context.view_layer.update()
    wc = world_at(spin, W0)
    wn = world_at(spin, W0, (0, 0, 1)) - wc
    if wn.dot(wc - qi["chest"].matrix_world.translation) < 0:
        wn = -wn
    RIM = 0.175
    for side, a0 in (("L", 60), ("R", -60)):
        ca, sa = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        tang = Vector((-sa, ca, 0.0))
        if (world_at(spin, W0, tuple(Vector((RIM * ca, RIM * sa, 0)) + tang * 0.05)) - world_at(spin, W0, (RIM * ca, RIM * sa, 0))).z < 0:
            tang = -tang                                     # knuckle line (thumb side) toward 12 o'clock
        def rim(f, ca=ca, sa=sa, tang=tang):
            p = world_at(spin, f, (RIM * ca, RIM * sa, 0))
            return (p, world_at(spin, f, tuple(Vector((RIM * ca, RIM * sa, 0)) + tang)) - p)
        HB.set_grip(qi, side, 64); qi["_grip_set" + side] = True
        P.hold(qi, side, W0, 3300, rim, step=2, tip=P.grip_bar(side), tool_axis=(1, 0, 0), up=tuple(wn), tool_up=(0, -(1 if side == "L" else -1), 0))
    # head: road ahead -> cluster -> touchscreen -> wheel -> screen (PASS)
    for f, yaw, pitch in ((W0, 0, -8), (3150, 0, -18), (3172, 32, -16), (3200, 32, -16), (3210, 0, -10), (3262, 0, -10), (3270, 34, -16), (3300, 34, -14)):
        qi["head"].rotation_euler = (0, math.radians(-pitch), math.radians(yaw)); qi["head"].keyframe_insert("rotation_euler", frame=f)
    only_during([qi["root"]], W0, 3300)
    # the standing inspector beside the van would show through the glass body: keep him out of the X-ray shot
    q2r = bpy.data.objects["GAUGE_blade"]
    while q2r.parent:
        q2r = q2r.parent
    only_during([q2r], 3301, W1, visible=False)
    # X-ray: body panels fade to glass with a cyan edge glow, revealing chassis, drivetrain and cab
    fade = ((W0, 0.0), (3326, 0.0), (3386, 1.0), (W1, 1.0))
    shell = [o for o in hx["root"].children_recursive if o.type in ("MESH", "CURVE", "FONT") and (
        o.name.startswith(("HEROX_cab", "HEROX_bumper", "HEROX_box", "HEROX_badge", "HEROX_hlglow", "HEROX_int_trim")))]
    for o in shell:
        for sl in o.material_slots:
            if sl.material:
                sl.material = ghost_material(sl.material, fade)
    # cameras
    C.set_coll(C.coll("40_cameras"))
    sw_ = lambda x, y, z: (CX + x, CY + y, z)
    cam_path("CAM_SAW_wide", [(3121, sw_(2.35, -2.75, 1.75), sw_(-0.75, 0.05, 0.92)), (3300, sw_(2.0, -2.5, 1.65), sw_(-0.65, 0.05, 0.90))], lens=22, dof=8.0)
    c = cam_path("CAM_SAW_close", [(3301, sw_(1.35, -0.62, 1.34), sw_(0.10, 0.0, 0.93)), (3350, sw_(0.92, -0.26, 1.17), sw_(0.0, 0.0, 0.935)),
                                   (3480, sw_(0.80, -0.21, 1.12), sw_(0.0, 0.0, 0.92))], lens=38, dof=4.0)
    # task light on the cut (the close-up reads the blade, the kerf and the chips)
    Ls = bpy.data.lights.new("SAW_cutlight", "SPOT"); Ls.energy = 60; Ls.spot_size = math.radians(40); Ls.shadow_soft_size = 0.08
    lso = bpy.data.objects.new("SAW_cutlight", Ls); C.link(lso); lso.location = sw_(0.70, -0.45, 1.50)
    lso.rotation_euler = (Vector(sw_(0.0, 0.0, 0.90)) - Vector(lso.location)).to_track_quat("-Z", "Y").to_euler()
    only_during([lso], 3301, 3480)
    def cabw(x, y, z):
        return tuple(cab.matrix_world @ Vector((x, y, z)))
    bpy.context.view_layer.update()
    cam_path("CAM_QC_cab", [(3121, cabw(0.12, 0.36, 1.60), cabw(0.78, -0.20, 1.06)), (3300, cabw(0.16, 0.33, 1.58), cabw(0.78, -0.24, 1.05))], lens=18, dof=8.0)
    cam_path("CAM_QC_xray", [(3301, (14.2, 10.6, 2.6), (17.6, 6.8, 0.75)), (3540, (16.6, 11.3, 2.2), (17.4, 6.8, 0.75))], lens=30)
    # X-ray callout anchors -> screen positions for post.py
    pts = {"Battery pack": (hx["battery"], (0, 0, 0.30)), "Electric drive motor": (hx["motor"], (0, 0, 0)),
           "Motor inverter": (hx["root"], (V.AXLE_R + 0.42, 0.0, 0.47)), "Ladder-frame chassis": (hx["root"], (0.40, 0.33, 0.40)),
           "Front suspension": (hx["root"], (V.AXLE_F, -0.40, 0.48)), "Driver cab and controls": (hx["root"], (0.47, V.DRIVER_Y, 1.09))}
    from bpy_extras.object_utils import world_to_camera_view
    cam = bpy.data.objects["CAM_QC_xray"]
    res = {}
    for f in range(3301, 3541):
        sc.frame_set(f)
        res[f] = {k: list(world_to_camera_view(sc, cam, ob.matrix_world @ Vector(p)))[:2] for k, (ob, p) in pts.items()}
    sc.frame_set(1)
    os.makedirs(os.path.join(ROOT, "renders", "ins_qc"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "blender", "xray_callouts.json"), "w"))


if __name__ == "__main__":
    build()
