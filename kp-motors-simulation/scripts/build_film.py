"""Build the complete KP MOTORS film scene (environment, equipment, vehicles, workforce,
process animation and all cameras) and save it as blender/kp_motors_film.blend.

Run:  python build_film.py            (needs the 'bpy' module, Blender 5.x)
Timeline: 30 fps, frames 1-5280 (see SHOTS below and docs/02_storyboard.md).
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from kp import common as C, scene as S, factory as F, vehicle as V, equipment as E, people as P, ik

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
        objs.append(C.box(name + f"_rhs{k}", (5.0, 0.08, 0.12), (-1.3, -1.0 + k * 0.08, 1.33), M["yellow_primer"]))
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

    def worker(loc, rz_deg, outfit="coverall", helmet="white", vest=False, glasses=True, pose_name="stand"):
        C.set_coll(people)
        pid[0] += 1
        J = P.person(f"W{pid[0]:02d}", (loc[0], loc[1], 0), math.radians(rz_deg), outfit=outfit, skin=pid[0] % 5,
                     helmet=helmet, vest=vest, glasses=glasses, M=M, seed=pid[0])
        P.apply_pose(J, pose_name)
        return J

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
    g = worker((31.0, -38.6), 180, "office", "cap", vest=True, glasses=False)
    P.idle(g, 1, 1100, seed=1)
    # reception sliding doors
    for side, dx in (("L", -1.0), ("R", 1.0)):
        d = bpy.data.objects[f"rec_door_{side}"]
        x = d.location.x
        key_loc(d, 950, (x, d.location.y, d.location.z)); key_loc(d, 1000, (x + dx, d.location.y, d.location.z))
        key_loc(d, 1160, (x + dx, d.location.y, d.location.z)); key_loc(d, 1210, (x, d.location.y, d.location.z))
    # receptionist + visiting engineer
    rcp = worker((26.6, -5.2), 90, "office", "none", glasses=False, pose_name="stand"); P.idle(rcp, 900, 1500, seed=3)
    vis = worker((25.2, -3.6), -60, "office", "none", glasses=True, pose_name="tablet"); P.add_prop_tablet(vis, M); P.idle(vis, 900, 1500, seed=4)
    rc2 = worker((27.6, -3.2), 200, "whitecoat", "none", glasses=True, pose_name="hand_chin"); P.idle(rc2, 900, 1500, seed=8)

    # =============================================================== STAGE 1 raw materials (S06)
    C.set_coll(eq)
    E.sheet_rack("RACK_sheet", (4.2, 23.4), M, rz=math.pi)
    E.rhs_rack("RACK_rhs", (4.2, 20.6), M, rz=math.pi)
    E.parts_bins("BINS_store1", (1.5, 6.0), M, rz=-math.pi / 2)
    E.parts_bins("BINS_store2", (1.5, 8.2), M, rz=-math.pi / 2)
    E.sheet_rack("RACK_store", (4.6, 9.2), M, rz=math.pi, levels=3)
    FL = E.forklift("FORKLIFT", (-4.0, 17.2), M, rz=0.0)
    bundle = C.box("FL_bundle", (2.4, 1.2, 0.16), (0.55, 0, 0.13), M["galv"]); bundle.parent = FL["carriage"]
    fr = FL["root"]
    key_loc(fr, 1, (-4.0, 17.2, 0)); key_loc(fr, 1700, (-4.0, 17.2, 0)); key_loc(fr, 1800, (3.0, 17.2, 0))
    fr.rotation_euler.z = 0; fr.keyframe_insert("rotation_euler", frame=1800, index=2)
    key_loc(fr, 1840, (4.2, 18.0, 0))
    fr.rotation_euler.z = math.pi / 2; fr.keyframe_insert("rotation_euler", frame=1850, index=2)
    key_loc(fr, 1900, (4.2, 19.8, 0)); key_loc(fr, 1925, (4.2, 19.9, 0))
    car = FL["carriage"]
    key_loc(car, 1680, (0.92, 0, 0.1)); key_loc(car, 1840, (0.92, 0, 0.1)); key_loc(car, 1915, (0.92, 0, 0.95))
    drv = worker((0, 0), 0, "coverall", "yellow", vest=True, pose_name="carry")
    drv["root"].parent = fr; drv["root"].location = (-0.4, 0, 0.75); drv["pelvis"].location.z = 0.45
    P.pose(drv, hipL=(0, -85, 0), hipR=(0, -85, 0), kneeL=(0, 85, 0), kneeR=(0, 85, 0))
    sm = worker((6.6, 18.4), 140, "coverall", "white", vest=True, pose_name="tablet")
    E.scanner("scanner", sm["handR"], M)
    P.work_loop(sm, 1650, 1930, "tablet", period=70)
    cw = worker((2.0, 13.2), 10, "coverall", "white", vest=True)
    P.walk(cw, [(2.0, 13.2), (7.5, 12.6), (12.0, 13.0)], f_start=1700)

    # =============================================================== STAGE 2 CNC (S07)
    LZ = E.laser_table("LASER", (13.0, 19.6), M)
    gan, head = LZ["gantry"], LZ["head"]
    # cut path: trace the grille-panel outline repeatedly (rectangle + two lamp openings)
    path = [(-1.0, -0.5), (1.0, -0.5), (1.0, 0.5), (-1.0, 0.5), (-1.0, -0.5), (-0.6, -0.15), (-0.2, -0.15), (-0.2, 0.15),
            (-0.6, 0.15), (-0.6, -0.15), (0.2, -0.15), (0.6, -0.15), (0.6, 0.15), (0.2, 0.15), (0.2, -0.15)]
    f = 1
    k = 0
    while f < LAST:
        x, y = path[k % len(path)]
        key_loc(gan, f, (x, 0, 0)); key_loc(head, f, (0.18, y, 0))
        nx, ny = path[(k + 1) % len(path)]
        f += max(8, int(math.hypot(nx - x, ny - y) * 40))
        k += 1
    C.set_interp(gan, "LINEAR"); C.set_interp(head, "LINEAR")
    E.sparks("laser_sp", LZ["tip"], M, 1500, 2100, rate=900, speed=1.2, life=6, size=0.004)
    E.flicker_light("laser_light", LZ["tip"], 1500, 2100, color=(1.0, 0.7, 0.4), energy=60, seed=2)
    op = worker((15.0, 17.75), 90, "coverall", "white", vest=False, pose_name="work_bench")
    P.work_loop(op, 1400, 2420, "tablet", period=90)
    PB = E.press_brake("PRESSBRAKE", (18.5, 21.9), M)
    ram = PB["ram"]
    f = 1
    while f < LAST:
        key_loc(ram, f, (0, 0, 0)); key_loc(ram, f + 30, (0, 0, -0.16)); key_loc(ram, f + 40, (0, 0, -0.16)); key_loc(ram, f + 70, (0, 0, 0))
        f += 110
    pbo = worker((18.4, 20.95), 90, "coverall", "white", vest=False, pose_name="work_bench")
    P.work_loop(pbo, 1900, 2420, "bench", period=110, amp=0.6)
    VM = E.vmc("VMC", (22.2, 20.2), M)
    sp = VM["spindle"]
    f = 1
    while f < LAST:
        key_loc(sp, f, (-0.2, -0.3, 1.55)); key_loc(sp, f + 40, (-0.2, -0.3, 1.42)); key_loc(sp, f + 80, (0.0, -0.3, 1.42)); key_loc(sp, f + 120, (-0.2, -0.3, 1.55))
        f += 120
    sp.rotation_euler.z = 0; sp.keyframe_insert("rotation_euler", frame=1, index=2)
    sp.rotation_euler.z = 900; sp.keyframe_insert("rotation_euler", frame=LAST, index=2)
    vmo = worker((22.9, 18.55), 100, "coverall", "white", pose_name="hand_chin")
    P.idle(vmo, 1, LAST, seed=11)
    E.folding_brake("FOLDING_BRAKE_manual", (10.6, 15.9), M)
    fb = worker((10.6, 15.1), 90, "shopcoat", "none", glasses=True, pose_name="work_bench")
    P.work_loop(fb, 1, LAST, "bench", period=100, amp=0.5)
    E.workbench("WB_cnc", (21.0, 24.0), M)
    E.toolbox("TB_cnc", (16.0, 24.1), M)

    # =============================================================== STAGE 3 body fabrication (S08)
    E.jig_table("JIG_chassis", (28.0, 18.8), M)
    fr3 = V.build_vehicle("FAB_frame", "frame", "sand", loc=(28.0, 18.8, 0.36), M=M)
    E.jig_table("JIG_cab", (32.6, 21.6), M, size=(1.6, 1.6))
    cage = V.cab_spaceframe("FAB_cabcage", M); cage.location = (32.0, 21.6, 0.30)
    w1 = worker((27.3, 17.75), 90, "welder", "welding", pose_name="work_bench")
    P.work_loop(w1, 1, LAST, "bench", period=60, amp=0.3)
    E.sparks("fab_sp", w1["handR"], M, 2420, 2700, rate=700, speed=1.6, life=8)
    E.flicker_light("fab_arc", w1["handR"], 2420, 2700, color=(0.6, 0.75, 1.0), energy=250, seed=5)
    w2 = worker((29.0, 17.85), 100, "shopcoat", "none", glasses=True, pose_name="reach_low")
    P.work_loop(w2, 1, LAST, "reach", period=90, amp=0.4)
    w3 = worker((33.8, 21.2), 160, "coverall", "white", pose_name="work_bench")
    P.work_loop(w3, 1, LAST, "bench", period=80)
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
    RB = [E.robot("ROBOT1", (38.6, 22.9), M, rz=-math.pi / 2), E.robot("ROBOT2", (41.4, 22.9), M, rz=-math.pi / 2)]
    # weld seams on the north rail of station B (world y ~ 21.53) + cross-members
    rail_y, z_w = 19.6 + 1.6 + 0.33, 0.415 + 0.30 + 0.115 + 0.08
    seams = [[(38.4, rail_y, z_w), (39.4, rail_y, z_w), (39.2, 21.0, z_w + 0.02)],
             [(40.6, rail_y, z_w), (41.6, rail_y, z_w), (40.8, 21.0, z_w + 0.02)]]
    weld_windows = []
    for ri, R in enumerate(RB):
        f = 1
        cyc = 0
        while f < LAST:
            s0, s1, s2 = seams[ri][cyc % 1], seams[ri][1], seams[ri][2]
            home = Vector(R["root"].location) + Vector((0, -0.7, 1.3))
            ik.key_robot(R, f, home)
            ik.key_robot(R, f + 25, Vector(seams[ri][0]) + Vector((0, 0, 0.12)))
            ik.key_robot(R, f + 35, seams[ri][0])
            ik.key_robot(R, f + 85, seams[ri][1])
            ik.key_robot(R, f + 95, Vector(seams[ri][1]) + Vector((0, 0, 0.15)))
            ik.key_robot(R, f + 110, seams[ri][2])
            ik.key_robot(R, f + 125, Vector(seams[ri][2]) + Vector((0, 0, 0.2)))
            if ri == 0:
                weld_windows.append((f + 35, f + 85))
            f += 150
            cyc += 1
    for ri, R in enumerate(RB):
        for (a, b) in weld_windows:
            if (1480 <= a <= 1680) or (2700 <= a <= 3060):
                E.sparks(f"rob{ri}_sp{a}", R["tip"], M, a, b, rate=800, speed=1.8, life=10)
                E.flicker_light(f"rob{ri}_arc{a}", R["tip"], a, b, color=(0.55, 0.7, 1.0), energy=500, seed=a + ri)
    rop = worker((40.0, 16.75), 90, "coverall", "white", vest=True, pose_name="reach_low")
    P.work_loop(rop, 1, LAST, "reach", period=120, amp=0.5)
    E.hmi_stand("HMI_cell", (43.6, 15.7), M, rz=-math.pi / 2)
    sup = worker((43.6, 14.95), 90, "whitecoat", "white", glasses=True, pose_name="tablet")
    P.add_prop_tablet(sup, M); P.idle(sup, 1, LAST, seed=21)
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
    m1 = worker((48.5, 18.75), 90, "coverall", "white", pose_name="crouch"); E.torque_wrench("tw1", m1["handR"], M)
    P.work_loop(m1, 1, LAST, "crouch", period=50, amp=0.6)
    m2 = worker((50.3, 18.7), 70, "coverall", "white", vest=True, pose_name="reach_low"); P.work_loop(m2, 1, LAST, "reach", period=70)
    m3 = worker((54.0, 18.4), 80, "coverall", "yellow", vest=True, pose_name="work_bench"); P.work_loop(m3, 1, LAST, "bench", period=90)
    m3b = worker((53.4, 20.9), -60, "shopcoat", "white", glasses=True, pose_name="point"); P.idle(m3b, 1, LAST, seed=31)
    m4 = worker((57.9, 18.55), 90, "coverall", "white", vest=True, pose_name="reach_low"); P.work_loop(m4, 1, LAST, "reach", period=80)
    E.shop_press("SHOP_PRESS", (47.2, 24.0), M)
    E.workbench("WB_mech", (50.5, 24.1), M, w=2.4)
    E.parts_bins("BINS_mech", (53.5, 24.4), M)
    E.toolbox("TB_mech1", (49.2, 21.4), M); E.toolbox("TB_mech2", (56.4, 21.4), M, rz=0.4)
    C.box("BATT_spare", (0.8, 0.56, 0.24), (45.9, 22.8, 0.12), M["battery_black"], bevel=0.01)
    C.box("BATT_spare2", (0.8, 0.56, 0.24), (45.9, 22.8, 0.37), M["battery_black"], bevel=0.01)

    # =============================================================== STAGE 6 paint (S11)
    E.paint_carrier("CARRIER1", (45.2, 29.4), M)
    E.paint_carrier("CARRIER2", (47.9, 31.4), M)
    spray_m = C.mat("cab_spray_live", (0.42, 0.42, 0.40), rough=0.6, coat=0.6)
    pbsdf = spray_m.node_tree.nodes["Principled BSDF"]
    for fr_, col, rgh in ((3560, (0.42, 0.42, 0.40), 0.7), (3860, (0.55, 0.50, 0.38), 0.25)):
        pbsdf.inputs["Base Color"].default_value = (*col, 1); pbsdf.inputs["Base Color"].keyframe_insert("default_value", frame=fr_)
        pbsdf.inputs["Roughness"].default_value = rgh; pbsdf.inputs["Roughness"].keyframe_insert("default_value", frame=fr_)
    C.set_coll(veh)
    cab1 = V.cab_shell("PAINT_cab1", M, spray_m); cab1.location = (45.2 - 0.62, 29.4, 0.0)
    cab2 = V.cab_shell("PAINT_cab2", M, M["green_paint"]); cab2.location = (47.9 - 0.62, 31.4, 0.0)
    pt = worker((43.6, 29.2), 0, "painter", "hood", pose_name="spray")
    E.spray_gun("SPRAYGUN", pt["handR"], M)
    P.work_loop(pt, 1, LAST, "spray", period=70)
    mist = C.sphere("SPRAY_mist", 0.25, (0.45, 0, -0.15), C.mat("mist", (0.8, 0.75, 0.6), alpha=0.06, rough=1.0), scale=(1.6, 0.8, 0.8), parent=pt["handR"])
    mist.visible_shadow = False
    pt2 = worker((52.0, 27.2), 180, "coverall", "white", pose_name="tablet"); P.idle(pt2, 1, LAST, seed=41)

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
    a1 = worker((56.6, 5.4), 90, "coverall", "white", vest=True, pose_name="overhead"); P.work_loop(a1, 1, LAST, "overhead", period=90)
    a2 = worker((55.0, 8.3), -90, "coverall", "white", pose_name="overhead"); P.work_loop(a2, 1, LAST, "overhead", period=100, phase=20)
    # F2 glass/doors
    V.build_vehicle("F2", "complete", "sand", loc=(50.5, 6.7, 0), rot_z=math.pi, M=M)
    a3 = worker((49.6, 5.2), 60, "coverall", "white", pose_name="work_bench"); P.work_loop(a3, 1, LAST, "bench", period=80)
    # F3 interior
    V.build_vehicle("F3", "complete", "sand", loc=(45.0, 6.7, 0), rot_z=math.pi, M=M)
    a4 = worker((44.6, 5.5), 80, "shopcoat", "none", glasses=True, pose_name="reach_low"); P.work_loop(a4, 1, LAST, "reach", period=90)
    E.parts_bins("BINS_final", (47.5, 9.4), M, rz=math.pi)
    # F4 wheels: front-left (vehicle local +y => world -y because rz=pi) wheel slides on
    F4v = V.build_vehicle("F4", "complete", "sand", loc=(39.5, 6.7, 0), rot_z=math.pi, M=M)
    wfl = F4v["wheels"][0]
    key_loc(wfl, 1, (V.AXLE_F, 1.25, V.WHEEL_R)); key_loc(wfl, 4090, (V.AXLE_F, 1.25, V.WHEEL_R)); key_loc(wfl, 4150, (V.AXLE_F, V.TRACK_Y, V.WHEEL_R))
    a5 = worker((39.15, 4.95), 115, "coverall", "white", pose_name="crouch"); E.torque_wrench("tw2", a5["handR"], M)
    P.work_loop(a5, 1, LAST, "crouch", period=40, amp=0.7)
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
    a6 = worker((30.5, 4.9), 60, "coverall", "yellow", vest=True, pose_name="overhead"); P.work_loop(a6, 1, LAST, "overhead", period=90)
    a7 = worker((33.4, 8.6), -120, "coverall", "white", vest=True, pose_name="point"); P.idle(a7, 1, LAST, seed=51)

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
    q1 = worker((16.1, 4.45), 95, "whitecoat", "none", glasses=True, pose_name="tablet"); P.add_prop_tablet(q1, M); P.idle(q1, 1, LAST, seed=61)
    q2 = worker((17.05, 5.3), 90, "whitecoat", "none", glasses=True, pose_name="work_bench"); P.work_loop(q2, 1, 4740, "bench", period=60, amp=0.4)
    q3 = worker((13.8, 8.7), -40, "coverall", "white", vest=True, pose_name="hand_chin"); P.idle(q3, 1, LAST, seed=63)
    tag = C.box("PASS_tag", (0.01, 0.07, 0.12), (17.5 - 0.66, 6.8 - 0.80, 1.12), M["screen_green"])
    tag.scale = (0, 0, 0); tag.keyframe_insert("scale", frame=4680)
    tag.scale = (1, 1, 1); tag.keyframe_insert("scale", frame=4690)
    # alignment heads come off before driving away
    for h in heads:
        h.scale = (1, 1, 1); h.keyframe_insert("scale", frame=4740)
        h.scale = (0, 0, 0); h.keyframe_insert("scale", frame=4741)
        C.set_interp(h, "CONSTANT")
    tag2 = C.plane("PASS_tag_text", (0.06, 0.03), (17.5 - 0.66 - 0.006, 6.8 - 0.80, 1.14), M["led"], rot=(math.pi / 2, 0, -math.pi / 2))
    tag2.parent = tag
    tag2.location = (-0.006, 0, 0.02)
    # S14 drive-out
    rd = bpy.data.objects["roller_door_reveal"]
    key_loc(rd, 1, rd.location.copy()); key_loc(rd, 4760, rd.location.copy())
    rd.scale = (1, 1, 1); rd.keyframe_insert("scale", frame=4760)
    key_loc(rd, 4850, (rd.location.x, rd.location.y, 4.35))
    rd.scale = (1, 1, 0.03); rd.keyframe_insert("scale", frame=4850)
    hero_path = [(4741, (17.5, 6.8)), (4800, (17.5, 6.8)), (4870, (14.6, 6.5)), (4930, (10.5, 4.6)), (4990, (6.0, 2.8)),
                 (5040, (1.5, 2.6)), (5090, (-4.0, 2.6)), (5140, (-9.0, 1.6)), (5165, (-11.0, 0.9)), (LAST, (-11.2, 0.85))]
    drive(hero, [(1, (17.5, 6.8))] + hero_path, rz_offset=0.0)
    # vehicle faces direction of travel (west) -> start yaw already pi ; rz_offset keeps local +x forward
    # team gathering at the door for the reveal
    team = []
    spots = [((8.0, 0.9), 75), ((9.0, 0.8), 85), ((10.1, 0.9), 95), ((11.2, 1.0), 100), ((2.5, 4.6), -80), ((3.6, 4.7), -90),
             ((4.7, 4.6), -95), ((5.8, 4.5), -100), ((6.9, 4.4), -110), ((12.3, 1.1), 110)]
    outfits = ["coverall", "shopcoat", "whitecoat", "coverall", "office", "coverall", "welder", "coverall", "whitecoat", "shopcoat"]
    for i, ((x, y), rz) in enumerate(spots):
        J = worker((x, y), rz, outfits[i], "white" if outfits[i] == "coverall" else "none", vest=(i % 3 == 0),
                   pose_name=["stand", "arms_crossed", "hand_chin", "stand", "arms_crossed"][i % 5])
        appear(J["root"], 4741, (x, y, 0))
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
        (940, (25.5, -22, 1.8), (25.5, -7, 1.6)), (1020, (25.5, -8.4, 1.65), (25.5, 0, 1.6)),
        (1080, (24.8, -4.6, 1.65), (23.0, -0.2, 1.9)), (1170, (22.8, -3.0, 1.6), (21.2, -0.2, 2.25)),
        (1260, (20.6, -2.9, 1.6), (19.2, -0.2, 2.25)), (1350, (18.2, -3.0, 1.6), (16.8, -0.2, 2.2)),
        (1420, (15.0, -2.2, 1.65), (13.7, 0.0, 1.7)), (1480, (13.7, 0.4, 1.75), (13.9, 8.0, 2.0)),
        (1580, (14.2, 3.0, 3.8), (32, 15, 1.5)), (1680, (13.0, 2.0, 6.2), (36, 17, 0.8))], lens=24)
    cam_path("CAM_S06", [(1681, (9.0, 11.6, 2.1), (3.6, 19.0, 0.9)), (1920, (8.2, 12.8, 2.0), (3.8, 20.0, 1.0))], lens=26, dof=8.0)
    c = cam_path("CAM_S07a", [(1921, (13.9, 17.0, 1.75), (13.0, 19.5, 0.85)), (2080, (12.4, 17.1, 1.65), (13.0, 19.6, 0.85))], lens=40, dof=4.0)
    c.constraints[0].target = LZ["tip"]; c.data.dof.focus_object = LZ["tip"]
    cam_path("CAM_S07b", [(2081, (15.6, 18.6, 1.9), (18.5, 21.6, 1.05)), (2240, (16.2, 18.3, 1.85), (18.6, 21.6, 1.05))], lens=28, dof=5.6)
    cam_path("CAM_S07c", [(2241, (19.6, 17.0, 1.8), (22.0, 19.8, 1.3)), (2400, (20.2, 16.7, 1.75), (22.1, 19.8, 1.3))], lens=30, dof=5.6)
    cam_path("CAM_S08", [(2401, (25.2, 15.0, 2.3), (28.2, 19.0, 0.8)), (2700, (26.2, 14.7, 2.1), (28.3, 19.1, 0.8))], lens=26, dof=5.6)
    cam_path("CAM_S09a", [(2701, (46.2, 21.0, 3.3), (40.0, 21.6, 0.9)), (2880, (45.9, 19.6, 2.9), (40.0, 21.4, 0.9))], lens=24)
    c = cam_path("CAM_S09b", [(2881, (40.5, 22.7, 1.95), (38.9, 21.5, 0.82)), (3000, (40.6, 22.3, 1.85), (39.3, 21.5, 0.82))], lens=32, dof=5.6)
    c.constraints[0].target = RB[0]["tip"]; c.data.dof.focus_object = RB[0]["tip"]
    cam_path("CAM_S09c", [(3001, (41.5, 13.1, 1.75), (43.7, 15.3, 1.3)), (3120, (41.8, 13.2, 1.75), (43.2, 16.6, 1.3))], lens=30, dof=5.6)
    cam_path("CAM_S10", [(3121, (46.0, 16.4, 0.75), (48.5, 19.6, 0.6)), (3540, (56.4, 16.6, 0.95), (58.5, 19.8, 0.8))], lens=28, interp="LINEAR")
    cam_path("CAM_S11", [(3541, (49.3, 27.5, 1.7), (45.3, 29.4, 1.2)), (3900, (48.4, 27.9, 1.6), (45.0, 29.4, 1.1))], lens=30, dof=4.0)
    cam_path("CAM_S12a", [(3901, (59.0, 10.6, 2.4), (55.8, 6.7, 1.3)), (4060, (59.2, 10.0, 2.0), (55.8, 6.7, 1.0))], lens=28)
    cam_path("CAM_S12b", [(4061, (37.2, 3.4, 0.9), (38.57, 6.0, 0.35)), (4200, (37.6, 3.5, 0.8), (38.57, 6.0, 0.3))], lens=32, dof=4.0)
    cam_path("CAM_S12c", [(4201, (33.2, 1.4, 5.4), (32.0, 6.7, 1.4)), (4380, (31.0, 1.8, 4.8), (32.0, 6.7, 1.2))], lens=24)
    cam_path("CAM_S13a", [(4381, (13.4, 3.4, 1.45), (16.4, 6.6, 0.85)), (4500, (13.8, 3.2, 1.45), (16.6, 6.6, 0.9))], lens=28, dof=5.6)
    cam_path("CAM_S13b", [(4501, (18.9, 4.6, 1.65), (17.0, 6.15, 1.2)), (4620, (18.6, 4.8, 1.6), (17.0, 6.15, 1.15))], lens=35, dof=4.0)
    cam_path("CAM_S13c", [(4621, (15.8, 4.6, 1.5), (16.84, 6.0, 1.15)), (4740, (16.0, 4.8, 1.45), (16.84, 6.0, 1.15))], lens=50, dof=2.8)
    hero_root = hero["root"]
    c14 = cam_path("CAM_S14", [
        (4741, (6.0, 1.2, 0.8), (14.5, 5.8, 0.9)), (4880, (4.6, 1.0, 0.8), (13.6, 6.0, 0.9)),
        (4990, (1.0, 0.6, 0.85), (6.0, 2.8, 0.9)), (5060, (-6.0, -1.5, 0.95), (-1.0, 2.6, 0.95)),
        (5120, (-15.0, -5.0, 2.0), (-7.5, 1.8, 1.0)), (5160, (-21.0, -8.5, 4.6), (-8.0, 3.5, 1.6))], lens=30)
    cam_path("CAM_END", [(5161, (ex, ey - 3.3, 1.6), (ex, ey, 1.6)), (5280, (ex, ey - 2.9, 1.62), (ex, ey, 1.6))], lens=55)
    # camera switching via timeline markers
    for name, f0, f1, cam in SHOTS:
        mk = sc.timeline_markers.new(name.split()[0], frame=f0)
        mk.camera = bpy.data.objects[cam]
    sc.camera = bpy.data.objects["CAM_A_drone"]

    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    print("SAVED", OUT_BLEND, "objects:", len(bpy.data.objects))


if __name__ == "__main__":
    build()
