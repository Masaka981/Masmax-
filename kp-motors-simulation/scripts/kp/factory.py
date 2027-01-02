"""Factory architecture reconstructed from references F1-F4.

World coordinates (metres): main hall x 0..60 (west->east), y 0..25 (south->north), z up.
Reception annex x 12..28, y -7..0. Paint annex x 41..57, y 25..34.
"""
import bpy, bmesh, math, random
from mathutils import Vector
from . import common as C

HALL_L, HALL_W, EAVES = 60.0, 25.0, 8.5
RIDGE = 10.0
T = 0.22  # wall thickness


def wall_with_holes(name, p0, p1, height, holes, m, thickness=T, z0=0.0):
    """Straight wall from p0 to p1 (x,y) with rectangular holes [(u0,u1,z0,z1)] along its length."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    L = (p1 - p0).length
    us = sorted({0.0, L, *[h[0] for h in holes], *[h[1] for h in holes]})
    zs = sorted({z0, height, *[h[2] for h in holes], *[h[3] for h in holes]})
    bm = bmesh.new()
    for i in range(len(us) - 1):
        for j in range(len(zs) - 1):
            u0, u1, za, zb = us[i], us[i + 1], zs[j], zs[j + 1]
            uc, zc = (u0 + u1) / 2, (za + zb) / 2
            if any(h[0] <= uc <= h[1] and h[2] <= zc <= h[3] for h in holes):
                continue
            r = bmesh.ops.create_cube(bm, size=1.0)
            for v in r["verts"]:
                v.co = Vector((u0 + (v.co.x + 0.5) * (u1 - u0), v.co.y * thickness, za + (v.co.z + 0.5) * (zb - za)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = p0
    ob.rotation_euler = (0, 0, math.atan2(p1.y - p0.y, p1.x - p0.x))
    me.materials.append(m)
    C.link(ob)
    return ob


def window(name, p0, p1, u0, u1, z0, z1, M, frame=0.06, mullions=2, glass=True):
    """Window frame + glass inserted into a wall hole. Returns list of objects."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    d = (p1 - p0).normalized()
    ang = math.atan2(d.y, d.x)
    w, h = u1 - u0, z1 - z0
    c = p0 + d * ((u0 + u1) / 2)
    objs = []
    parts = [((w, 0.12, frame), (0, 0, -h / 2 + frame / 2)), ((w, 0.12, frame), (0, 0, h / 2 - frame / 2)),
             ((frame, 0.12, h), (-w / 2 + frame / 2, 0, 0)), ((frame, 0.12, h), (w / 2 - frame / 2, 0, 0))]
    for k in range(1, mullions + 1):
        parts.append(((frame * 0.8, 0.1, h), (-w / 2 + k * w / (mullions + 1), 0, 0)))
    for i, (s, o) in enumerate(parts):
        objs.append(C.box(f"{name}_f{i}", s, (o[0], o[1], o[2]), M["window_frame"]))
    obj = C.join(objs, name + "_frame")
    obj.location = (c.x, c.y, (z0 + z1) / 2)
    obj.rotation_euler = (0, 0, ang)
    out = [obj]
    if glass:
        g = C.plane(name + "_glass", (w - frame, h - frame), (c.x, c.y, (z0 + z1) / 2), M["glass"], rot=(math.pi / 2, 0, ang))
        g.visible_shadow = False
        out.append(g)
    return out


def truss(x, M):
    """Steel roof truss spanning y=0..25 at position x."""
    objs = []
    r = 0.06
    bottom = [(x, 0.2, EAVES), (x, HALL_W - 0.2, EAVES)]
    top_l = [(x, 0.2, EAVES), (x, HALL_W / 2, RIDGE)]
    top_r = [(x, HALL_W / 2, RIDGE), (x, HALL_W - 0.2, EAVES)]
    for i, (a, b) in enumerate((bottom, top_l, top_r)):
        objs.append(C.tube_between(f"tr{x}_{i}", a, b, r * 1.3, M["steel_dark"], square=True))
    n = 10
    for k in range(1, n):
        y = 0.2 + k * (HALL_W - 0.4) / n
        zt = EAVES + (RIDGE - EAVES) * (1 - abs(y - HALL_W / 2) / (HALL_W / 2 - 0.2))
        objs.append(C.tube_between(f"trv{x}_{k}", (x, y, EAVES), (x, y, zt), r * 0.7, M["steel_dark"], square=True))
        if k < n - 1:
            y2 = 0.2 + (k + 1) * (HALL_W - 0.4) / n
            zt2 = EAVES + (RIDGE - EAVES) * (1 - abs(y2 - HALL_W / 2) / (HALL_W / 2 - 0.2))
            if y < HALL_W / 2:
                objs.append(C.tube_between(f"trd{x}_{k}", (x, y, EAVES), (x, y2, zt2), r * 0.6, M["steel_dark"], square=True))
            else:
                objs.append(C.tube_between(f"trd{x}_{k}", (x, y, zt), (x, y2, EAVES), r * 0.6, M["steel_dark"], square=True))
    return C.join(objs, f"truss_{x:.0f}")


def roof(x0, x1, y0, y1, z_eave, z_ridge, M, name):
    """Pitched roof sheeting (two slopes) with corrugation bump, plus purlins."""
    yr = (y0 + y1) / 2
    bm = bmesh.new()
    def quad(a, b, c, d):
        vs = [bm.verts.new(p) for p in (a, b, c, d)]
        bm.faces.new(vs)
    o = 0.6  # overhang
    quad((x0 - o, y0 - o, z_eave - 0.15), (x1 + o, y0 - o, z_eave - 0.15), (x1 + o, yr, z_ridge), (x0 - o, yr, z_ridge))
    quad((x0 - o, yr, z_ridge), (x1 + o, yr, z_ridge), (x1 + o, y1 + o, z_eave - 0.15), (x0 - o, y1 + o, z_eave - 0.15))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(M["roof_sheet"])
    sol = ob.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.04
    C.link(ob)
    return ob


def gable(x, y0, y1, z_eave, z_ridge, M, name):
    bm = bmesh.new()
    yr = (y0 + y1) / 2
    vs = [bm.verts.new((x, y0, z_eave)), bm.verts.new((x, y1, z_eave)), bm.verts.new((x, yr, z_ridge))]
    bm.faces.new(vs)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(M["white_wall"])
    s = ob.modifiers.new("t", "SOLIDIFY"); s.thickness = T
    C.link(ob)
    return ob


def clerestory_holes(L, skip=()):
    holes = []
    u = 2.25
    while u + 0.8 < L:
        if not any(a <= u <= b for a, b in skip):
            holes.append((u - 0.8, u + 0.8, 5.6, 6.8))
        u += 4.5
    return holes


def build_hall(M):
    col = C.coll("01_factory_hall")
    C.set_coll(col)
    # --- floor
    fl = C.plane("hall_floor", (HALL_L, HALL_W), (HALL_L / 2, HALL_W / 2, 0.0), C.mat_concrete_floor())
    # --- walls: south (y=0) runs x 0->60, interior faces +y
    south_low = [(3.5, 7.0, 0.9, 3.4), (8.0, 11.5, 0.9, 3.4), (31.0, 34.5, 0.9, 3.4), (35.5, 39.0, 0.9, 3.4),
                 (45.0, 48.5, 0.9, 3.4), (49.5, 53.0, 0.9, 3.4)]
    south_doors = [(12.7, 14.7, 0.0, 2.7)]
    south_cl = clerestory_holes(HALL_L, skip=[(17.0, 23.0)])
    wall_with_holes("wall_south", (0, 0), (HALL_L, 0), EAVES, south_low + south_doors + south_cl, M["white_wall"])
    for i, h in enumerate(south_low + south_cl):
        window(f"win_s{i}", (0, 0), (HALL_L, 0), *h, M, mullions=2 if h[1] - h[0] > 2 else 1)
    # hall door from reception: glazed double door
    window("door_hall", (0, 0), (HALL_L, 0), 12.7, 14.7, 0.0, 2.7, M, mullions=0, glass=False)
    # north wall (y=25) x 60 -> 0 ; openings to paint annex at x 44-47 and 50-53 (u measured from x=60)
    north_low = [(60 - 11.5, 60 - 8.0, 0.9, 3.4), (60 - 7.0, 60 - 3.5, 0.9, 3.4), (60 - 39.0, 60 - 35.5, 0.9, 3.4),
                 (60 - 34.5, 60 - 31.0, 0.9, 3.4), (60 - 22, 60 - 18.5, 0.9, 3.4)]
    north_doors = [(60 - 47.0, 60 - 44.0, 0.0, 3.2), (60 - 53.0, 60 - 50.0, 0.0, 3.2)]
    north_cl = clerestory_holes(HALL_L)
    wall_with_holes("wall_north", (HALL_L, HALL_W), (0, HALL_W), EAVES, north_low + north_doors + north_cl, M["white_wall"])
    for i, h in enumerate(north_low + north_cl):
        window(f"win_n{i}", (HALL_L, HALL_W), (0, HALL_W), *h, M, mullions=2 if h[1] - h[0] > 2 else 1)
    # west wall (x=0) y 25 -> 0 : steel-in roller door (y 15-19) and reveal door (y 0.8-4.6)
    west_doors = [(25 - 19.5, 25 - 15.0, 0.0, 4.6), (25 - 4.8, 25 - 0.6, 0.0, 4.4)]
    wall_with_holes("wall_west", (0, HALL_W), (0, 0), EAVES, west_doors + [(10.0, 15.0, 5.6, 6.8)], M["white_wall"])
    window("win_w0", (0, HALL_W), (0, 0), 10.0, 15.0, 5.6, 6.8, M, mullions=3)
    gable(0, 0, HALL_W, EAVES, RIDGE, M, "gable_west")
    # east wall (x=60) y 0 -> 25 with large glazed panels (as in F3 background)
    east_low = [(2.0, 6.5, 0.0, 3.4), (8.0, 12.5, 0.0, 3.4), (18.5, 23.0, 0.0, 3.4)]
    wall_with_holes("wall_east", (HALL_L, 0), (HALL_L, HALL_W), EAVES, east_low + [(10.0, 15.0, 5.6, 6.8)], M["white_wall"])
    for i, h in enumerate(east_low):
        window(f"win_e{i}", (HALL_L, 0), (HALL_L, HALL_W), *h, M, mullions=3)
    window("win_e_hi", (HALL_L, 0), (HALL_L, HALL_W), 10.0, 15.0, 5.6, 6.8, M, mullions=3)
    gable(HALL_L, 0, HALL_W, EAVES, RIDGE, M, "gable_east")
    # interior ledge band at 4.5 m (F3) on long walls
    C.box("ledge_s", (HALL_L, 0.25, 0.32), (HALL_L / 2, 0.23, 4.5), M["white_wall"])
    C.box("ledge_n", (HALL_L, 0.25, 0.32), (HALL_L / 2, HALL_W - 0.23, 4.5), M["white_wall"])
    # wall columns (pilasters) every 9 m
    for x in range(0, 61, 9):
        for y in (0.25, HALL_W - 0.25):
            C.box(f"pil_{x}_{y:.0f}", (0.45, 0.3, EAVES), (min(max(x, 0.3), HALL_L - 0.3), y, EAVES / 2), M["white_wall"])
    # roller doors (steel, partly open)
    rd1 = C.box("roller_door_steel_in", (0.08, 4.4, 1.2), (-0.05, 17.25, 4.0), M["galv"])
    rd2 = C.box("roller_door_reveal", (0.08, 4.1, 4.3), (-0.05, 2.7, 2.2), M["galv"])
    rd2["anim"] = "reveal_door"
    # --- roof structure
    for x in [0.3] + [6 * k for k in range(1, 10)] + [HALL_L - 0.3]:
        truss(x, M)
    for k in range(9):  # purlins
        y = 0.3 + k * (HALL_W / 2 - 0.3) / 8
        z = EAVES + (RIDGE - EAVES) * (y / (HALL_W / 2)) + 0.08
        for yy in (y, HALL_W - y):
            C.box(f"purlin_{k}_{yy:.1f}", (HALL_L, 0.08, 0.15), (HALL_L / 2, yy, z), M["steel_dark"])
    roof(0, HALL_L, 0, HALL_W, EAVES, RIDGE, M, "hall_roof")
    # --- high-bay LED lights: 3 rows x 8
    leds = []
    for i in range(8):
        for j, y in enumerate((5.5, 12.5, 19.5)):
            x = 4 + i * 7.4
            leds.append(C.cyl(f"hb_{i}_{j}", 0.28, 0.08, (x, y, 7.4), M["machine_dark"], verts=16))
            leds.append(C.cyl(f"hbl_{i}_{j}", 0.24, 0.01, (x, y, 7.355), M["led"], verts=16, smooth=False))
            leds.append(C.tube_between(f"hbw_{i}_{j}", (x, y, 7.45), (x, y, EAVES), 0.01, M["steel_dark"], verts=6))
            L = bpy.data.lights.new(f"hb_light_{i}_{j}", "AREA"); L.shape = "DISK"; L.size = 0.5
            L.energy = 450; L.color = (1.0, 0.97, 0.92)
            lo = bpy.data.objects.new(f"hb_light_{i}_{j}", L); lo.location = (x, y, 7.33); C.link(lo)
    C.join([o for o in leds if "hbl_" not in o.name], "highbay_housings")
    # electrical trunking along the ledge
    C.box("trunking_s", (HALL_L, 0.12, 0.1), (HALL_L / 2, 0.42, 4.25), M["galv"])
    C.box("trunking_n", (HALL_L, 0.12, 0.1), (HALL_L / 2, HALL_W - 0.42, 4.25), M["galv"])
    # wall fans / ventilation (industrial extract fans on north gable side)
    for i, x in enumerate((15, 30, 45)):
        C.cyl(f"extract_fan_{i}", 0.6, 0.3, (x, HALL_W - 0.25, 7.6), M["galv"], rot=(math.pi / 2, 0, 0))
    # light portals on big openings to help daylight sampling
    for i, (pos, size, rot) in enumerate([((30, -0.3, 2.2), (55, 2.6), (math.pi / 2, 0, 0)),
                                          ((30, HALL_W + 0.3, 2.2), (55, 2.6), (-math.pi / 2, 0, 0)),
                                          ((30, -0.3, 6.2), (58, 1.4), (math.pi / 2, 0, 0)),
                                          ((30, HALL_W + 0.3, 6.2), (58, 1.4), (-math.pi / 2, 0, 0))]):
        L = bpy.data.lights.new(f"portal_{i}", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = size
        L.cycles.is_portal = True
        lo = bpy.data.objects.new(f"portal_{i}", L); lo.location = pos; lo.rotation_euler = rot; C.link(lo)
    return col


def floor_markings(M):
    """Yellow walkway lines and zone boxes, as thin decals on the floor."""
    col = C.coll("02_floor_markings")
    C.set_coll(col)
    objs = []
    def line(x0, y0, x1, y1, w=0.1, m=M["floor_line"]):
        L = math.hypot(x1 - x0, y1 - y0)
        o = C.plane("ml", (L, w), ((x0 + x1) / 2, (y0 + y1) / 2, 0.003), m, rot=(0, 0, math.atan2(y1 - y0, x1 - x0)))
        objs.append(o)
    # central aisle y 10..14 and south vehicle aisle y 0.6..3.4
    for y in (10.0, 14.0, 3.5):
        line(0.5, y, 59.5, y)
    # zone separators
    for x in (8.4, 23.7, 34.9, 45.0):
        line(x, 14.0, x, 24.6)
    for x in (8.4, 25.0):
        line(x, 3.5, x, 10.0)
    # pedestrian crossing stripes
    for k in range(8):
        line(24.6 + k * 0.28, 10.05, 24.6 + k * 0.28, 13.95, w=0.14, m=M["floor_line_white"])
    C.join(objs, "floor_markings")


def build_reception(M):
    col = C.coll("03_reception")
    C.set_coll(col)
    x0, x1, y0, y1, H = 12.0, 28.0, -7.0, 0.0, 4.2
    C.plane("rec_floor", (x1 - x0, y1 - y0), ((x0 + x1) / 2, (y0 + y1) / 2, 0.01),
            C.mat("rec_floor_tile", (0.62, 0.62, 0.60), rough=0.15))
    # south facade: glazed curtain wall with entrance door x 24.5..26.5
    holes = [(1.0, 11.5, 0.3, 3.4), (12.5, 14.5, 0.0, 2.7)]
    wall_with_holes("rec_wall_s", (x0, y0), (x1, y0), H + 0.9, holes, M["white_wall"])
    window("rec_win_0", (x0, y0), (x1, y0), *holes[0], M, mullions=5)
    window("rec_door_frame", (x0, y0), (x1, y0), *holes[1], M, mullions=0, glass=False)
    for side, xc in (("L", 24.5 + 0.5), ("R", 26.5 - 0.5)):
        lf = C.box(f"rec_door_{side}", (0.98, 0.03, 2.6), (xc, y0, 1.32), M["glass"])
        lf.visible_shadow = False
        lf["anim"] = "door_" + side
    wall_with_holes("rec_wall_w", (x0, y1), (x0, y0), H + 0.9, [(2.0, 5.0, 1.0, 3.0)], M["white_wall"])
    window("rec_win_w", (x0, y1), (x0, y0), 2.0, 5.0, 1.0, 3.0, M, mullions=2)
    wall_with_holes("rec_wall_e", (x1, y0), (x1, y1), H + 0.9, [], M["white_wall"])
    C.box("rec_ceiling", (x1 - x0, y1 - y0, 0.15), ((x0 + x1) / 2, (y0 + y1) / 2, H), C.mat("ceiling_white", (0.9, 0.9, 0.9), rough=0.8))
    C.box("rec_roof", (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.25), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.2, H + 0.3), M["roof_sheet"])
    # ceiling panel lights
    for i in range(4):
        for j in range(2):
            x, y = x0 + 2.5 + i * 3.7, y0 + 2.2 + j * 3.0
            C.box(f"rec_panel_{i}{j}", (1.2, 0.6, 0.02), (x, y, H - 0.08), M["led"])
            L = bpy.data.lights.new(f"rec_light_{i}{j}", "AREA"); L.size = 1.2; L.size_y = 0.6; L.shape = "RECTANGLE"; L.energy = 120
            lo = bpy.data.objects.new(f"rec_light_{i}{j}", L); lo.location = (x, y, H - 0.1); C.link(lo)
    # dado on west/east walls (as F2 side room)
    C.box("rec_dado_w", (0.02, 7.0, 1.1), (x0 + 0.12, -3.5, 0.55), M["dado"])
    # identity wall on the inside of the hall's south wall (faces -y), x 15.3..23.7.
    # Order seen by the camera (moving right -> left): flag, President, Mwalimu Nyerere, KP logo.
    C.box("identity_panel", (8.4, 0.06, 3.2), (19.5, -0.14, 2.1), C.mat("identity_panel", (0.10, 0.10, 0.11), rough=0.35))
    fx = 23.0
    C.cyl("flag_pole", 0.025, 2.6, (fx, -0.6, 1.3), M["chrome"])
    C.cyl("flag_base", 0.18, 0.06, (fx, -0.6, 0.03), M["chrome"])
    C.sphere("flag_finial", 0.05, (fx, -0.6, 2.63), C.mat("gold", (0.9, 0.7, 0.3), metal=1, rough=0.2))
    fme = bpy.data.meshes.new("flag")
    bm = bmesh.new()
    nx, nz = 24, 12
    W, Hh = 1.2, 0.8
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # flag hangs from the pole towards -x (hoist at the pole); slight folds
    grid = [[bm.verts.new((fx - 0.02 - W * i / nx, -0.6 - 0.07 * math.sin(i / nx * math.pi * 2.2) * (i / nx), 2.55 - Hh * (1 - j / nz)))
             for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            f = bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
            for loop, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                loop[uv_layer].uv = (a / nx, b / nz)
    bm.to_mesh(fme); bm.free()
    fo = bpy.data.objects.new("flag_tanzania", fme)
    fme.materials.append(C.mat_image("flag_mat", "flag_tanzania.png", rough=0.7))
    for p in fme.polygons:
        p.use_smooth = True
    C.link(fo)
    # portraits: President in the place of honour next to the flag, then Mwalimu Nyerere
    for name, x, tex, pl in (("president", 21.2, "portrait_president.png", "plaque_president.png"),
                             ("nyerere", 19.2, "portrait_nyerere.png", "plaque_nyerere.png")):
        C.box(f"frame_{name}", (0.98, 0.05, 1.22), (x, -0.19, 2.35), C.mat("frame_gold", (0.55, 0.42, 0.18), metal=0.9, rough=0.3), bevel=0.01)
        C.plane(f"portrait_{name}", (0.8, 1.0), (x, -0.222, 2.35), C.mat_image(f"portrait_{name}_mat", tex, rough=0.3),
                rot=(math.pi / 2, 0, 0))
        C.plane(f"plaque_{name}", (0.6, 0.11), (x, -0.20, 1.6), C.mat_image(f"plaque_{name}_mat", pl, rough=0.3, metal=0.6),
                rot=(math.pi / 2, 0, 0))
    # KP logo wall: 1.2 m chrome emblem + wordmark ; motto under the portraits
    logo_disc(M, "logo_reception", (16.8, -0.2, 2.45), 0.6, facing=-1)
    C.plane("reception_wordmark", (1.6, 0.336), (16.8, -0.2, 1.62), C.mat_image("wordmark_mat", "sign_reception.png", rough=0.3, emit=0.2),
            rot=(math.pi / 2, 0, 0))
    C.plane("reception_motto", (2.2, 0.18), (20.2, -0.2, 0.95), C.mat_image("motto_mat", "sign_motto.png", rough=0.3),
            rot=(math.pi / 2, 0, 0))
    # picture lights above frames
    for x in (21.2, 19.2, 16.8):
        L = bpy.data.lights.new(f"pic_spot_{x}", "SPOT"); L.energy = 60; L.spot_size = 0.9; L.spot_blend = 0.6
        lo = bpy.data.objects.new(f"pic_spot_{x}", L); lo.location = (x, -1.3, 3.9); lo.rotation_euler = (math.radians(28), 0, 0)
        C.link(lo)
    # reception desk, sofa, plants
    desk = [C.box("desk_body", (2.8, 0.8, 1.05), (26.5, -4.6, 0.525), C.mat("desk_wood", (0.35, 0.22, 0.12), rough=0.4), bevel=0.02),
            C.box("desk_top", (3.0, 0.9, 0.04), (26.5, -4.6, 1.07), C.mat("desk_white", (0.9, 0.9, 0.88), rough=0.2))]
    C.join(desk, "reception_desk")
    logo_disc(M, "logo_desk", (26.5, -5.03, 0.6), 0.22, facing=-1)
    C.box("sofa", (2.2, 0.8, 0.45), (14.6, -5.6, 0.225), C.mat("sofa_grey", (0.18, 0.2, 0.22), rough=0.9), bevel=0.06)
    C.box("sofa_back", (2.2, 0.2, 0.45), (14.6, -6.0, 0.65), C.mat("sofa_grey", (0.18, 0.2, 0.22), rough=0.9), bevel=0.06)
    for i, p in enumerate(((13.0, -6.2), (27.3, -1.2), (27.4, -6.4))):
        C.cyl(f"pot_{i}", 0.22, 0.5, (p[0], p[1], 0.25), C.mat("pot_dark", (0.08, 0.08, 0.08), rough=0.4))
        for k in range(6):
            a = k * 1.05
            C.sphere(f"plant_{i}_{k}", 0.28, (p[0] + 0.15 * math.cos(a), p[1] + 0.15 * math.sin(a), 0.85 + 0.1 * (k % 3)), M["leaves"], scale=(1, 1, 1.5), segs=10, rings=6)
    return col


def logo_disc(M, name, loc, radius, facing=-1, axis="Y"):
    """3D emblem: chrome bezel ring + disc textured with the official emblem (bright = chrome)."""
    # facing=-1: emblem faces -Y ; facing=+1: faces +Y ; axis="X": faces -X (facing=-1) or +X
    if axis == "X":
        rot = (math.pi / 2, 0, math.pi / 2) if facing > 0 else (math.pi / 2, 0, -math.pi / 2)
    else:
        rot = (math.pi / 2, 0, 0) if facing < 0 else (math.pi / 2, 0, math.pi)
    ring = C.cyl(name + "_bezel", radius, 0.04 * radius / 0.6 + 0.01, loc, M["chrome"], rot=rot, verts=64)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    n = 64
    centre = bm.verts.new((0, 0, 0))
    ring_v = [bm.verts.new((radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), 0)) for i in range(n)]
    for i in range(n):
        f = bm.faces.new((centre, ring_v[i], ring_v[(i + 1) % n]))
        for loop in f.loops:
            co = loop.vert.co
            loop[uv].uv = (0.5 + co.x / (2 * radius), 0.5 + co.y / (2 * radius))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    # place face slightly in front of bezel
    off = Vector((0, 0, 1))
    off.rotate(ob.rotation_euler)
    ob.location = Vector(loc) + off * (0.03 * radius / 0.6 + 0.008)
    me.materials.append(C.mat_image("logo_chrome", "logo_emblem.png", chrome_logo=True))
    C.link(ob)
    return ob


def build_paint_annex(M):
    col = C.coll("04_paint_annex")
    C.set_coll(col)
    x0, x1, y0, y1, H = 41.0, 57.0, 25.0, 34.0, 6.0
    C.plane("paint_floor", (x1 - x0, y1 - y0), ((x0 + x1) / 2, (y0 + y1) / 2, 0.005), C.mat("paint_floor_grey", (0.45, 0.47, 0.48), rough=0.4))
    wall_with_holes("pa_wall_w", (x0, y0), (x0, y1), H, [(3.0, 6.0, 3.6, 4.8)], M["white_wall"])
    wall_with_holes("pa_wall_e", (x1, y1), (x1, y0), H, [(3.0, 6.0, 3.6, 4.8)], M["white_wall"])
    wall_with_holes("pa_wall_n", (x1, y1), (x0, y1), H, clerestory_holes(16)[:3], M["white_wall"])
    for i, h in enumerate(clerestory_holes(16)[:3]):
        window(f"pa_win_{i}", (x1, y1), (x0, y1), h[0], h[1], 3.6, 4.8, M, mullions=1)
    C.box("pa_roof", (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, H + 0.1), M["roof_sheet"])
    # spray booth: x 42..50, y 26..33 ; glass viewing window on east side
    bx0, bx1, by0, by1, bh = 42.0, 50.0, 26.5, 33.0, 3.4
    wall_with_holes("booth_w", (bx0, by0), (bx0, by1), bh, [], C.mat("booth_white", (0.92, 0.92, 0.92), rough=0.3), thickness=0.1)
    wall_with_holes("booth_n", (bx1, by1), (bx0, by1), bh, [], C.mat("booth_white", (0.92, 0.92, 0.92), rough=0.3), thickness=0.1)
    wall_with_holes("booth_e", (bx1, by0), (bx1, by1), bh, [(1.5, 4.5, 1.0, 2.4)], C.mat("booth_white", (0.92, 0.92, 0.92), rough=0.3), thickness=0.1)
    window("booth_view", (bx1, by0), (bx1, by1), 1.5, 4.5, 1.0, 2.4, M, mullions=1)
    wall_with_holes("booth_s", (bx0, by0), (bx1, by0), bh, [(2.5, 5.5, 0.0, 3.0)], C.mat("booth_white", (0.92, 0.92, 0.92), rough=0.3), thickness=0.1)
    C.box("booth_ceiling_filter", (bx1 - bx0, by1 - by0, 0.1), ((bx0 + bx1) / 2, (by0 + by1) / 2, bh), C.mat("filter", (0.95, 0.95, 0.95), rough=0.9))
    C.box("booth_grate", (bx1 - bx0 - 0.4, by1 - by0 - 0.4, 0.04), ((bx0 + bx1) / 2, (by0 + by1) / 2, 0.02), M["galv"])
    for i in range(3):
        for j in range(2):
            x, y = bx0 + 1.5 + i * 2.5, by0 + 1.8 + j * 3.0
            C.box(f"booth_lightpanel_{i}{j}", (1.2, 0.4, 0.02), (x, y, bh - 0.06), M["led"])
            L = bpy.data.lights.new(f"booth_light_{i}{j}", "AREA"); L.size = 1.2; L.size_y = 0.4; L.shape = "RECTANGLE"; L.energy = 260
            lo = bpy.data.objects.new(f"booth_light_{i}{j}", L); lo.location = (x, y, bh - 0.08); C.link(lo)
    # bake oven: x 51..56, y 27..33
    C.box("bake_oven", (5.0, 6.0, 3.2), (53.5, 30.0, 1.6), C.mat("oven_panel", (0.75, 0.76, 0.76), rough=0.4), bevel=0.02)
    dl = C.box("oven_door_l", (0.06, 1.5, 2.9), (51.0, 28.5, 1.5), C.mat("oven_door", (0.68, 0.69, 0.70), rough=0.4))
    dr = C.box("oven_door_r", (0.06, 1.5, 2.9), (51.0, 30.0, 1.5), C.mat("oven_door", (0.68, 0.69, 0.70), rough=0.4))
    # mixing room
    C.box("mixing_room", (3.0, 2.5, 3.0), (55.4, 26.4, 1.5), C.mat("mixing_room", (0.80, 0.80, 0.78), rough=0.5))
    C.plane("sign_mix", (0.8, 0.4), (53.88, 26.4, 2.4), C.mat("sign_red", (0.7, 0.05, 0.03), rough=0.4), rot=(math.pi / 2, 0, -math.pi / 2))
    return col


def tree(name, loc, h=7.0, r=3.0, M=None, kind="broad", seed=0):
    rnd = random.Random(seed)
    objs = []
    x, y = 0.0, 0.0  # built at the origin, then moved (so meshes can be shared by copies)
    if kind == "palm":
        lean = rnd.uniform(-0.6, 0.6)
        pts = [(x + lean * (k / 6) ** 2, y + lean * 0.5 * (k / 6) ** 2, h * k / 6) for k in range(7)]
        for k in range(6):
            objs.append(C.tube_between(f"{name}_t{k}", pts[k], pts[k + 1], 0.18 - 0.01 * k, M["bark"], verts=8))
        top = Vector(pts[-1])
        for k in range(11):
            a = k * 2 * math.pi / 11 + rnd.uniform(-0.2, 0.2)
            L = rnd.uniform(2.4, 3.2)
            d = Vector((math.cos(a), math.sin(a), 0))
            mid = top + d * L * 0.5 + Vector((0, 0, 0.3))
            end = top + d * L + Vector((0, 0, -1.0))
            for seg, (a0, a1) in enumerate(((top, mid), (mid, end))):
                fr = C.box(f"{name}_fr{k}{seg}", (0.55, (a1 - a0).length, 0.02), m=M["leaves"])
                fr.location = (a0 + a1) / 2
                fr.rotation_mode = "QUATERNION"
                fr.rotation_quaternion = (a1 - a0).to_track_quat("Y", "Z")
                objs.append(fr)
    else:
        th = h * 0.45
        objs.append(C.cyl(f"{name}_trunk", 0.22, th, (x, y, th / 2), M["bark"], verts=8))
        for k in range(7):
            a = rnd.uniform(0, 2 * math.pi)
            d = rnd.uniform(0, r * 0.55)
            s = rnd.uniform(0.55, 0.85) * r
            o = C.sphere(f"{name}_c{k}", s, (x + d * math.cos(a), y + d * math.sin(a), th + s * 0.6 + rnd.uniform(0, h * 0.25)),
                         M["leaves"], scale=(1, 1, 0.7), segs=12, rings=8)
            disp = o.modifiers.new("d", "DISPLACE")
            tex = bpy.data.textures.get("leafnoise") or bpy.data.textures.new("leafnoise", "CLOUDS")
            tex.noise_scale = 0.6
            disp.texture = tex; disp.strength = 0.6
            sub = o.modifiers.new("s", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
            o.modifiers.move(1, 0)
            objs.append(o)
    ob = C.join(objs, name)
    ob.location = (loc[0], loc[1], 0)
    return ob


def build_exterior(M):
    col = C.coll("05_exterior")
    C.set_coll(col)
    # ground: 1.2 km square of laterite with grass, a concrete yard and roads
    g = C.plane("ground", (40000, 40000), (30, 0, -0.02), C.mat_ground())
    yard = C.mat_noise("yard_concrete", (0.26, 0.25, 0.23), (0.36, 0.35, 0.33), scale=0.15, rough=(0.75, 0.95), bump=0.15)
    C.plane("yard_concrete", (100, 85), (30, 7.5, -0.008), yard)
    C.plane("access_road", (7, 60), (25.5, -37, -0.006), M["asphalt"])
    C.plane("main_road", (12000, 9), (30, -72, -0.005), M["asphalt"])
    for k in range(-60, 60):  # centre line dashes
        C.plane(f"dash_{k}", (3, 0.15), (k * 10.0, -72, 0.0), M["floor_line_white"])
    # perimeter wall x -20..80, y -40..50 with a gate at x 22.5..28.5 on the south side
    wm = C.mat_noise("perimeter_wall", (0.80, 0.76, 0.66), (0.86, 0.82, 0.72), scale=1, rough=(0.8, 0.95), bump=0.1)
    wall_with_holes("perim_s", (-20, -40), (80, -40), 2.4, [(42.5, 48.5, 0, 2.4)], wm, thickness=0.25)
    wall_with_holes("perim_e", (80, -40), (80, 50), 2.4, [], wm, thickness=0.25)
    wall_with_holes("perim_n", (80, 50), (-20, 50), 2.4, [], wm, thickness=0.25)
    wall_with_holes("perim_w", (-20, 50), (-20, -40), 2.4, [], wm, thickness=0.25)
    # gate + guard house
    gate = C.box("gate_leaf", (6.0, 0.08, 2.2), (25.5, -40.3, 1.1), M["steel_dark"])
    gate["anim"] = "gate"
    C.box("guard_house", (3.0, 3.0, 2.6), (32.5, -37.0, 1.3), M["white_wall"])
    C.box("guard_roof", (3.6, 3.6, 0.15), (32.5, -37.0, 2.7), M["roof_sheet"])
    C.box("guard_window", (1.4, 0.04, 0.8), (32.0, -38.52, 1.5), M["glass_dark"])
    # gate monolith sign with emblem
    C.box("monolith", (0.6, 1.6, 3.2), (20.0, -41.5, 1.6), C.mat("monolith_dark", (0.08, 0.08, 0.09), rough=0.4), rot=(0, 0, math.pi / 2))
    logo_disc(M, "logo_monolith", (20.0, -41.82, 2.3), 0.55, facing=-1)
    C.plane("monolith_text", (1.5, 0.3), (20.0, -41.82, 1.3), C.mat_image("wordmark_mat", "sign_reception.png", emit=0.2), rot=(math.pi / 2, 0, 0))
    # facade signage on reception parapet + emblem on hall gable wall
    C.box("rec_parapet_sign_bg", (14.0, 0.1, 0.9), (20.0, -7.58, 4.65), C.mat("sign_bg_white", (0.95, 0.95, 0.94), rough=0.3))
    C.plane("facade_sign", (13.5, 1.8), (20.0, -7.64, 4.65), C.mat_image("facade_sign_mat", "sign_facade.png", rough=0.3), rot=(math.pi / 2, 0, 0))
    logo_disc(M, "logo_facade", (20.0, -0.14, 6.6), 1.25, facing=-1)
    # parking area with lines and a couple of parked vehicles (simple boxes)
    for k in range(8):
        C.plane(f"park_line_{k}", (0.12, 5.0), (34 + k * 2.8, -12.0, 0.0), M["floor_line_white"])
    # trees: inside compound and around
    rnd = random.Random(7)
    pts = []
    for i in range(60):
        x, y = rnd.uniform(-180, 240), rnd.uniform(-160, 200)
        if -25 < x < 85 and -45 < y < 55:
            continue
        if -80 < y < -64:
            continue
        pts.append((x, y))
    pts += [(-14, -30), (-12, 40), (72, -32), (75, 42), (8, -34), (50, -34), (-15, 10), (76, 10), (0, 44), (60, 44)]
    trees = []
    for i, (x, y) in enumerate(pts[:24] + pts[-10:]):
        kind = "palm" if i % 4 == 0 else "broad"
        trees.append(tree(f"tree_{i}", (x, y), h=rnd.uniform(6, 11), r=rnd.uniform(2.5, 4.5), M=M, kind=kind, seed=i))
    # scatter linked copies (shared meshes) for a lush landscape
    for i in range(420):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(90, 1400)
        x, y = 30 + d * math.cos(a), d * math.sin(a)
        if -80 < y < -64:
            continue
        src = trees[rnd.randrange(len(trees) - 10)]
        o = bpy.data.objects.new(f"treecopy_{i}", src.data)
        o.location = (x, y, 0)
        o.rotation_euler.z = rnd.uniform(0, 6.28)
        sc_ = rnd.uniform(0.8, 1.3)
        o.scale = (sc_, sc_, sc_)
        C.link(o)
    # countryside seen from the drone: murram roads, cultivated shambas and small homesteads
    murram = C.mat_noise("murram_road", (0.42, 0.22, 0.10), (0.52, 0.30, 0.15), scale=0.3, rough=(0.85, 0.95), bump=0.05)
    rr = random.Random(21)
    roads = [((-300, -72), 80), ((420, -72), 100), ((900, -72), 60), ((-750, -72), 115), ((180, -72), -75), ((-520, -72), -100)]
    for i, ((x0, y0), ang) in enumerate(roads):
        L = rr.uniform(700, 1300); a = math.radians(ang)
        cx, cy = x0 + math.cos(a) * L / 2, y0 + math.sin(a) * L / 2
        C.plane(f"murram_{i}", (L, rr.uniform(4.5, 6.0)), (cx, cy, -0.012), murram, rot=(0, 0, a))
    crops = []
    for k, (c1, c2) in enumerate((((0.10, 0.20, 0.04), (0.30, 0.17, 0.08)), ((0.20, 0.26, 0.07), (0.36, 0.22, 0.10)), ((0.28, 0.28, 0.10), (0.38, 0.27, 0.12)))):
        mm = bpy.data.materials.new(f"shamba_{k}"); mm.use_nodes = True
        nt = mm.node_tree; pb = nt.nodes["Principled BSDF"]; pb.inputs["Roughness"].default_value = 0.9
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 60.0; wv.inputs["Distortion"].default_value = 1.5
        rp = nt.nodes.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = (*c2, 1); rp.color_ramp.elements[1].color = (*c1, 1)
        nt.links.new(wv.outputs["Fac"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], pb.inputs["Base Color"])
        mm.diffuse_color = (*c1, 1)
        crops.append(mm)
    houses = []
    wall_m = [C.mat("house_white", (0.78, 0.74, 0.66), rough=0.8), C.mat("house_ochre", (0.62, 0.45, 0.26), rough=0.85)]
    roof_m = [C.mat("tin_roof", (0.55, 0.56, 0.57), metal=0.7, rough=0.4), C.mat("tin_rust", (0.42, 0.20, 0.09), metal=0.3, rough=0.7)]
    n_f = 0
    while n_f < 46:
        a = rr.uniform(0, 2 * math.pi); d = rr.uniform(160, 1100)
        x, y = 30 + d * math.cos(a), d * math.sin(a)
        if -95 < y < -50:
            continue
        w, h = rr.uniform(35, 90), rr.uniform(30, 70)
        C.plane(f"shamba_{n_f}", (w, h), (x, y, -0.014), crops[n_f % 3], rot=(0, 0, rr.uniform(0, math.pi)))
        if n_f % 2 == 0:                                      # a homestead next to the field
            for j in range(rr.randint(1, 3)):
                hx, hy = x + w * 0.6 + rr.uniform(-6, 6) + j * 9, y + rr.uniform(-8, 8)
                rz = rr.uniform(0, math.pi)
                bw, bd = rr.uniform(6, 9), rr.uniform(5, 7)
                C.box(f"house_{n_f}_{j}", (bw, bd, 2.8), (hx, hy, 1.4), wall_m[j % 2], rot=(0, 0, rz))
                C.box(f"houseroof_{n_f}_{j}", (bw + 0.8, bd + 0.8, 0.25), (hx, hy, 3.0), roof_m[(n_f + j) % 2], rot=(0.06, 0, rz))
        n_f += 1
    # neighbouring light-industrial sheds
    for i, (x, y, w, d) in enumerate(((120, -20, 30, 18), (130, 30, 22, 30), (-80, 20, 40, 20), (-70, -110, 25, 16), (90, -110, 35, 20), (190, -100, 20, 14))):
        C.box(f"shed_{i}", (w, d, 6.0), (x, y, 3.0), C.mat_noise("shed_wall", (0.70, 0.68, 0.62), (0.78, 0.76, 0.70), scale=0.5, rough=(0.8, 0.9)))
        roof(x - w / 2, x + w / 2, y - d / 2, y + d / 2, 6.0, 7.5, M, f"shed_roof_{i}")
    return col
