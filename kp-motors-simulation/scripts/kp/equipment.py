"""Industrial equipment: generic, unbranded machines with realistic proportions.
Every builder returns a dict with a 'root' empty and the animatable sub-parts."""
import bpy, math, random
from mathutils import Vector
from . import common as C


def _root(name, loc, rz=0.0):
    return C.empty(name, loc, rot=(0, 0, rz), size=0.5)


def _p(o, parent):
    o.parent = parent
    return o


# ---------------------------------------------------------------- materials store

def sheet_rack(name, loc, M, rz=0.0, levels=4):
    r = _root(name, loc, rz)
    objs = []
    for x in (-1.6, 0, 1.6):
        objs.append(C.box(f"{name}_up{x}", (0.12, 0.12, 2.6), (x, -0.6, 1.3), M["machine_blue"]))
        for k in range(levels):
            objs.append(C.box(f"{name}_arm{x}{k}", (0.08, 1.3, 0.08), (x, 0.0, 0.3 + k * 0.6), M["safety_yellow"]))
    for k in range(levels):
        n = random.Random(k).randint(4, 9)
        objs.append(C.box(f"{name}_stack{k}", (3.0, 1.25, 0.01 * n), (0, 0.02, 0.34 + k * 0.6 + 0.005 * n), M["galv"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def rhs_rack(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = []
    for x in (-2.5, -0.8, 0.8, 2.5):
        objs.append(C.box(f"{name}_c{x}", (0.15, 0.15, 2.2), (x, -0.5, 1.1), M["machine_blue"]))
        for k in range(3):
            objs.append(C.box(f"{name}_a{x}{k}", (0.08, 1.0, 0.08), (x, 0.0, 0.4 + k * 0.7), M["machine_blue"]))
    for k in range(3):
        for i in range(7):
            objs.append(C.box(f"{name}_t{k}{i}", (6.0, 0.05, 0.1), (0, -0.3 + i * 0.09, 0.49 + k * 0.7), M["yellow_primer"] if k == 0 else M["steel_dark"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def forklift(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_body", (1.9, 1.05, 0.9), (-0.2, 0, 0.75), M["safety_yellow"], bevel=0.05),
            C.box(f"{name}_cw", (0.4, 1.05, 0.7), (-1.05, 0, 0.75), M["machine_dark"], bevel=0.05),
            C.box(f"{name}_seat", (0.45, 0.45, 0.4), (-0.4, 0, 1.35), M["black_plastic"], bevel=0.04)]
    for x in (-0.9, 0.5):
        for y in (-0.42, 0.42):
            objs.append(C.cyl(f"{name}_w{x}{y}", 0.28 if x > 0 else 0.22, 0.2, (x, y, 0.28 if x > 0 else 0.22), M["rubber"], rot=(math.pi / 2, 0, 0)))
    for y in (-0.48, 0.48):  # overhead guard
        for x in (-0.75, 0.25):
            objs.append(C.box(f"{name}_post{x}{y}", (0.05, 0.05, 1.3), (x, y, 1.75), M["machine_dark"]))
    objs.append(C.box(f"{name}_roof", (1.1, 1.0, 0.05), (-0.25, 0, 2.4), M["machine_dark"]))
    for y in (-0.3, 0.3):  # mast
        objs.append(C.box(f"{name}_mast{y}", (0.08, 0.1, 2.3), (0.82, y, 1.25), M["machine_dark"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    car = C.empty(f"{name}_carriage", (0.92, 0, 0.1), parent=r)
    f = C.join([C.box(f"{name}_fork{y}", (1.1, 0.1, 0.05), (0.55, y, 0.0), M["machine_dark"]) for y in (-0.3, 0.3)] +
               [C.box(f"{name}_back", (0.06, 0.9, 0.9), (0.0, 0, 0.45), M["machine_dark"])], name + "_forks")
    _p(f, car)
    return {"root": r, "carriage": car}


# ---------------------------------------------------------------- CNC

def laser_table(name, loc, M, rz=0.0):
    """Fibre-laser flat-bed cutter 3 x 1.5 m: bed, gantry (moves X), head (moves Y)."""
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_bed", (3.6, 2.0, 0.75), (0, 0, 0.375), M["machine_grey"], bevel=0.02)]
    for i in range(22):
        objs.append(C.box(f"{name}_slat{i}", (0.01, 1.6, 0.06), (-1.55 + i * 0.148, 0, 0.78), M["steel_dark"]))
    for y in (-1.02, 1.02):
        objs.append(C.box(f"{name}_rail{y}", (3.6, 0.12, 0.15), (0, y, 0.85), M["machine_dark"]))
    objs.append(C.box(f"{name}_cab", (0.9, 0.7, 1.9), (2.4, -1.4, 0.95), M["machine_grey"], bevel=0.02))
    objs.append(C.box(f"{name}_chiller", (0.6, 0.6, 1.0), (2.4, 1.2, 0.5), M["machine_blue"], bevel=0.02))
    # galvanised sheet on bed with cut grille-panel outline (dark kerf lines)
    sheet = C.box(f"{name}_sheet", (3.0, 1.5, 0.003), (0, 0, 0.812), M["galv"])
    objs.append(sheet)
    j = C.join(objs, name + "_mesh"); _p(j, r)
    hmi = C.box(f"{name}_hmi", (0.05, 0.45, 0.32), (2.0, -1.07, 1.45), M["screen"], rot=(0, 0, 0)); _p(hmi, r)
    gan = C.empty(f"{name}_gantry", (0, 0, 0), parent=r)
    g = C.join([C.box(f"{name}_beam", (0.25, 2.3, 0.3), (0, 0, 1.25), M["machine_blue"], bevel=0.02),
                C.box(f"{name}_leg1", (0.3, 0.18, 0.5), (0, -1.05, 1.0), M["machine_blue"]),
                C.box(f"{name}_leg2", (0.3, 0.18, 0.5), (0, 1.05, 1.0), M["machine_blue"])], name + "_gantry_mesh")
    _p(g, gan)
    head = C.empty(f"{name}_head", (0.18, 0, 0), parent=gan)
    h = C.join([C.box(f"{name}_carr", (0.16, 0.22, 0.32), (0, 0, 1.18), M["machine_grey"], bevel=0.01),
                C.cyl(f"{name}_noz", 0.035, 0.25, (0, 0, 0.93), M["chrome"], r2=0.015)], name + "_head_mesh")
    _p(h, head)
    tip = C.empty(f"{name}_tip", (0, 0, 0.815), parent=head)
    return {"root": r, "gantry": gan, "head": head, "tip": tip}


def press_brake(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = []
    for x in (-1.6, 1.6):
        objs.append(C.box(f"{name}_side{x}", (0.25, 1.4, 2.6), (x, 0, 1.3), M["machine_blue"], bevel=0.03))
    objs.append(C.box(f"{name}_bed", (3.2, 0.3, 0.9), (0, 0.1, 0.45), M["machine_blue"]))
    objs.append(C.box(f"{name}_die", (3.0, 0.08, 0.1), (0, 0.0, 0.95), M["steel"]))
    objs.append(C.box(f"{name}_top", (3.45, 1.0, 0.45), (0, 0.15, 2.4), M["machine_blue"], bevel=0.03))
    objs.append(C.box(f"{name}_guard{-1}", (0.05, 0.25, 1.2), (-1.45, -0.55, 1.4), M["safety_yellow"]))
    objs.append(C.box(f"{name}_guard{1}", (0.05, 0.25, 1.2), (1.45, -0.55, 1.4), M["safety_yellow"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    ram = C.empty(f"{name}_ram", (0, 0, 0), parent=r)
    rm = C.join([C.box(f"{name}_ramb", (3.0, 0.25, 0.8), (0, 0.0, 1.65), M["machine_dark"]),
                 C.box(f"{name}_punch", (3.0, 0.04, 0.16), (0, 0.0, 1.17), M["steel"])], name + "_ram_mesh")
    _p(rm, ram)
    hmi = C.box(f"{name}_hmi", (0.4, 0.05, 0.32), (2.1, -0.5, 1.5), M["screen"]); _p(hmi, r)
    C.cyl(f"{name}_hmipole", 0.03, 1.4, (2.1, -0.45, 0.7), M["machine_dark"], parent=r)
    part = C.box(f"{name}_part", (0.8, 0.45, 0.003), (0, -0.2, 1.0), M["galv"]); _p(part, r)
    return {"root": r, "ram": ram, "part": part}


def vmc(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_enc", (2.2, 1.9, 2.4), (0, 0.2, 1.2), M["machine_grey"], bevel=0.04),
            C.box(f"{name}_top", (1.0, 1.0, 0.4), (0.2, 0.6, 2.6), M["machine_grey"], bevel=0.03),
            C.box(f"{name}_stripe", (2.21, 1.91, 0.12), (0, 0.2, 0.15), M["machine_blue"])]
    j = C.join(objs, name + "_mesh"); _p(j, r)
    win = C.box(f"{name}_win", (0.9, 0.02, 0.6), (-0.2, -0.76, 1.5),
                C.mat("vmc_window_lit", (0.05, 0.07, 0.08), rough=0.05, coat=1.0, emit=(0.35, 0.5, 0.6), emit_str=0.6), parent=r)
    win.visible_shadow = False
    C.box(f"{name}_interior_light", (0.8, 0.02, 0.05), (-0.2, -0.5, 1.95), M["led"], parent=r)
    sp = C.empty(f"{name}_spindle", (-0.2, -0.3, 1.55), parent=r)
    C.cyl(f"{name}_spm", 0.08, 0.3, (0, 0, 0), M["steel"], parent=sp)
    C.cyl(f"{name}_tool", 0.02, 0.12, (0, 0, -0.2), M["chrome"], parent=sp)
    C.cyl(f"{name}_part", 0.12, 0.06, (-0.2, -0.3, 1.18), M["steel"], parent=r)
    C.box(f"{name}_hmi", (0.05, 0.4, 0.5), (1.12, -0.5, 1.5), M["screen"], parent=r)
    return {"root": r, "spindle": sp}


def folding_brake(name, loc, M, rz=0.0):
    """The existing manual yellow folding machine (F3) with the hand-marked grille panel."""
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_beam", (2.6, 0.3, 0.22), (0, 0, 1.0), M["safety_yellow"]),
            C.box(f"{name}_leg1", (0.15, 0.5, 1.0), (-1.1, 0, 0.5), M["safety_yellow"]),
            C.box(f"{name}_leg2", (0.15, 0.5, 1.0), (1.1, 0, 0.5), M["safety_yellow"]),
            C.box(f"{name}_clamp", (2.4, 0.1, 0.12), (0, -0.05, 1.18), M["safety_yellow"]),
            C.tube_between(f"{name}_lever1", (-1.3, 0, 1.0), (-1.3, -0.3, 1.6), 0.02, M["machine_dark"]),
            C.tube_between(f"{name}_lever2", (1.3, 0, 1.0), (1.3, -0.3, 1.6), 0.02, M["machine_dark"])]
    objs.append(C.box(f"{name}_panel", (1.6, 0.6, 0.004), (0, 0.15, 1.13), M["galv"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


# ---------------------------------------------------------------- fabrication

def jig_table(name, loc, M, rz=0.0, size=(3.2, 1.4)):
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_top", (size[0], size[1], 0.08), (0, 0, 0.70), M["steel_dark"])]
    for x in (-size[0] / 2 + 0.15, size[0] / 2 - 0.15):
        for y in (-size[1] / 2 + 0.15, size[1] / 2 - 0.15):
            objs.append(C.box(f"{name}_leg{x}{y}", (0.1, 0.1, 0.66), (x, y, 0.33), M["steel_dark"]))
    for i in range(6):
        x = -size[0] / 2 + 0.3 + i * (size[0] - 0.6) / 5
        for y in (-0.33, 0.33):
            objs.append(C.box(f"{name}_clamp{i}{y}", (0.08, 0.12, 0.16), (x, y + (0.1 if y > 0 else -0.1), 0.82), M["safety_red"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def robot(name, loc, M, rz=0.0, color="machine_grey"):
    """Generic 6-axis industrial arm (~1.4 m reach). Joints: j1 (base yaw), j2 (shoulder), j3 (elbow),
    j4 (forearm roll), j5 (wrist pitch), j6 (tool roll). Tool: MIG torch with tip empty."""
    cm, dm = M[color], M["machine_dark"]
    r = _root(name, loc, rz)
    C.cyl(f"{name}_ped", 0.3, 0.5, (0, 0, 0.25), dm, parent=r)
    C.cyl(f"{name}_base", 0.25, 0.2, (0, 0, 0.6), cm, parent=r)
    j1 = C.empty(f"{name}_j1", (0, 0, 0.7), parent=r)
    C.cyl(f"{name}_turret", 0.21, 0.32, (0.05, 0, 0.16), cm, parent=j1)
    j2 = C.empty(f"{name}_j2", (0.12, 0, 0.35), parent=j1)
    C.cyl(f"{name}_j2m", 0.14, 0.36, (0, 0, 0), dm, rot=(math.pi / 2, 0, 0), parent=j2)
    C.box(f"{name}_upper", (0.16, 0.2, 0.68), (0, 0.0, 0.34), cm, parent=j2, bevel=0.04)
    j3 = C.empty(f"{name}_j3", (0, 0, 0.68), parent=j2)
    C.cyl(f"{name}_j3m", 0.11, 0.3, (0, 0, 0), dm, rot=(math.pi / 2, 0, 0), parent=j3)
    C.box(f"{name}_elbowhousing", (0.26, 0.2, 0.2), (0.04, 0, 0.05), cm, parent=j3, bevel=0.04)
    j4 = C.empty(f"{name}_j4", (0.12, 0, 0.08), parent=j3)
    C.cyl(f"{name}_fore", 0.07, 0.62, (0.31, 0, 0), cm, rot=(0, math.pi / 2, 0), parent=j4)
    j5 = C.empty(f"{name}_j5", (0.64, 0, 0), parent=j4)
    C.cyl(f"{name}_wrist", 0.06, 0.14, (0, 0, 0), dm, rot=(math.pi / 2, 0, 0), parent=j5)
    j6 = C.empty(f"{name}_j6", (0.08, 0, 0), parent=j5)
    C.cyl(f"{name}_flange", 0.04, 0.04, (0.02, 0, 0), M["steel"], rot=(0, math.pi / 2, 0), parent=j6)
    torch = C.tube_between(f"{name}_torch", (0.04, 0, 0), (0.30, 0, -0.10), 0.022, M["machine_dark"])
    _p(torch, j6)
    C.tube_between(f"{name}_nozzle", (0.30, 0, -0.10), (0.36, 0, -0.14), 0.014, M["chrome"]).parent = j6
    tip = C.empty(f"{name}_tip", (0.37, 0, -0.15), parent=j6)
    # torch hose
    C.tube_between(f"{name}_hose", (0.0, -0.12, 0.3), (0.1, -0.1, 0.62), 0.02, M["black_plastic"]).parent = j2
    return {"root": r, "j1": j1, "j2": j2, "j3": j3, "j4": j4, "j5": j5, "j6": j6, "tip": tip}


def turntable(name, loc, M, rz=0.0):
    """Two-station welding turntable with a central screen wall between stations."""
    r = _root(name, loc, rz)
    C.cyl(f"{name}_base", 2.4, 0.3, (0, 0, 0.15), M["machine_dark"], parent=r, verts=48)
    rot = C.empty(f"{name}_rot", (0, 0, 0.3), parent=r)
    objs = [C.box(f"{name}_arm", (3.0, 4.6, 0.12), (0, 0, 0.06), M["machine_blue"]),
            C.box(f"{name}_screen", (3.2, 0.08, 1.3), (0, 0, 0.75), C.mat("screen_wall", (0.35, 0.1, 0.03), rough=0.5))]
    for y in (-1.6, 1.6):
        for x in (-1.1, 0, 1.1):
            objs.append(C.box(f"{name}_fix{x}{y}", (0.12, 0.8, 0.35), (x, y, 0.29), M["safety_red"]))
    j = C.join(objs, name + "_mesh"); _p(j, rot)
    return {"root": r, "rot": rot}


def fence(name, pts, M, h=2.0):
    objs = []
    planes = []
    for (a, b) in zip(pts[:-1], pts[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        n = max(1, int(L / 1.5))
        for k in range(n + 1):
            p = a + (b - a) * (k / n)
            objs.append(C.box(f"{name}_post", (0.06, 0.06, h), (p.x, p.y, h / 2), M["safety_yellow"]))
        c = (a + b) / 2
        pl = C.plane(f"{name}_mesh", (L, h - 0.15), (c.x, c.y, h / 2 + 0.05), M["fence"],
                     rot=(math.pi / 2, 0, math.atan2(b.y - a.y, b.x - a.x)))
        planes.append(pl)
    C.join(objs, name + "_posts")
    return planes


def light_curtain(name, a, b, M, h=1.8):
    objs = []
    for p in (a, b):
        objs.append(C.box(f"{name}_col", (0.06, 0.06, h), (p[0], p[1], h / 2), M["safety_yellow"]))
        objs.append(C.box(f"{name}_lens", (0.02, 0.02, h - 0.2), (p[0], p[1] + 0.04, h / 2), C.mat("curtain_red", (0.5, 0, 0), emit=(1, 0.05, 0.02), emit_str=3)))
    return C.join(objs, name)


def hmi_stand(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    C.cyl(f"{name}_pole", 0.04, 1.2, (0, 0, 0.6), M["machine_dark"], parent=r)
    C.box(f"{name}_box", (0.12, 0.5, 0.4), (0, 0, 1.35), M["machine_grey"], parent=r, bevel=0.01)
    C.box(f"{name}_scr", (0.01, 0.42, 0.3), (0.065, 0, 1.36), M["screen"], parent=r)
    C.cyl(f"{name}_estop", 0.035, 0.03, (0.07, 0.18, 1.12), M["safety_red"], rot=(0, math.pi / 2, 0), parent=r)
    return {"root": r}


def beacon(name, loc, M, color="green"):
    m = M["screen_green"] if color == "green" else C.mat("beacon_amber", (1, 0.5, 0), emit=(1, 0.5, 0), emit_str=8)
    C.cyl(f"{name}_pole", 0.02, 0.4, (loc[0], loc[1], loc[2] + 0.2), M["machine_dark"])
    C.cyl(f"{name}_lamp", 0.05, 0.12, (loc[0], loc[1], loc[2] + 0.46), m)


# ---------------------------------------------------------------- assembly

def dolly(name, loc, M, rz=0.0):
    """Low assembly trolley carrying a chassis (push line)."""
    r = _root(name, loc, rz)
    objs = []
    for x in (-0.9, 0.9):
        objs.append(C.box(f"{name}_beam{x}", (0.12, 0.9, 0.1), (x, 0, 0.18), M["safety_yellow"]))
        objs.append(C.box(f"{name}_post{x}", (0.1, 0.1, 0.16), (x, 0, 0.30), M["safety_yellow"]))
        for y in (-0.4, 0.4):
            objs.append(C.cyl(f"{name}_cast{x}{y}", 0.06, 0.05, (x, y, 0.06), M["rubber"], rot=(math.pi / 2, 0, 0)))
    objs.append(C.box(f"{name}_spine", (1.9, 0.12, 0.08), (0, 0, 0.18), M["safety_yellow"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def lift_table(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    C.box(f"{name}_base", (1.2, 0.8, 0.1), (0, 0, 0.05), M["machine_blue"], parent=r)
    top = C.empty(f"{name}_top", (0, 0, 0.12), parent=r)
    C.box(f"{name}_plat", (1.0, 0.7, 0.06), (0, 0, 0.0), M["machine_blue"], parent=top)
    for s in (-1, 1):
        C.tube_between(f"{name}_x{s}", (-0.45, s * 0.3, 0.1), (0.45, s * 0.3, 0.12), 0.025, M["machine_dark"]).parent = r
    return {"root": r, "top": top}


def gantry_hoist(name, loc, M, rz=0.0, span=4.0, h=3.6):
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_beam", (0.2, span, 0.25), (0, 0, h), M["safety_yellow"])]
    for y in (-span / 2, span / 2):
        objs.append(C.box(f"{name}_leg{y}", (0.15, 0.15, h), (0, y, h / 2), M["safety_yellow"]))
        objs.append(C.box(f"{name}_foot{y}", (1.2, 0.2, 0.1), (0, y, 0.05), M["safety_yellow"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    C.box(f"{name}_hoistbody", (0.25, 0.25, 0.35), (0, 0, h - 0.3), M["safety_red"], parent=r)
    ch = C.empty(f"{name}_chainroot", (0, 0, h - 0.47), parent=r)
    C.cyl(f"{name}_chain", 0.01, 1.0, (0, 0, -0.5), M["steel"], parent=ch, verts=6)
    hook = C.empty(f"{name}_hook", (0, 0, h - 1.2), parent=r)
    C.box(f"{name}_hookblock", (0.08, 0.05, 0.12), (0, 0, 0.0), M["safety_yellow"], parent=hook)
    return {"root": r, "hook": hook, "chain": ch, "base": h - 0.47}


def key_hook(H, frame, z):
    """Key a hoist hook height (local z) and stretch its chain to match."""
    H["hook"].location.z = z
    H["hook"].keyframe_insert("location", frame=frame, index=2)
    H["chain"].scale.z = max(0.01, H["base"] - z)
    H["chain"].keyframe_insert("scale", frame=frame, index=2)


def jib_crane(name, loc, M, rz=0.0, arm=4.0, h=4.2):
    r = _root(name, loc, rz)
    C.cyl(f"{name}_pillar", 0.14, h, (0, 0, h / 2), M["safety_yellow"], parent=r)
    arm_e = C.empty(f"{name}_arm", (0, 0, h), parent=r)
    C.box(f"{name}_boom", (arm, 0.2, 0.25), (arm / 2, 0, 0), M["safety_yellow"], parent=arm_e)
    trol = C.empty(f"{name}_trolley", (arm * 0.7, 0, -0.2), parent=arm_e)
    C.box(f"{name}_hoist", (0.25, 0.25, 0.3), (0, 0, -0.1), M["safety_red"], parent=trol)
    ch = C.empty(f"{name}_chainroot", (0, 0, -0.25), parent=trol)
    C.cyl(f"{name}_chain", 0.01, 1.0, (0, 0, -0.5), M["steel"], parent=ch, verts=6)
    hook = C.empty(f"{name}_hook", (0, 0, -1.5), parent=trol)
    C.box(f"{name}_hookblock", (0.08, 0.05, 0.12), (0, 0, 0.0), M["safety_yellow"], parent=hook)
    return {"root": r, "arm": arm_e, "trolley": trol, "hook": hook, "chain": ch, "base": -0.25}


def four_post_lift(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = []
    for x in (-2.0, 2.0):
        for y in (-1.1, 1.1):
            objs.append(C.box(f"{name}_post{x}{y}", (0.2, 0.2, 2.2), (x, y, 1.1), M["machine_blue"]))
    for x in (-2.0, 2.0):
        objs.append(C.box(f"{name}_top{x}", (0.2, 2.4, 0.15), (x, 0, 2.25), M["machine_blue"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    plat = C.empty(f"{name}_plat", (0, 0, 0), parent=r)
    for y in (-0.54, 0.54):
        C.box(f"{name}_runway{y}", (4.2, 0.4, 0.08), (0, y, 0.04), M["galv"], parent=plat)
    # alignment heads (on the wheels)
    return {"root": r, "plat": plat}


def workbench(name, loc, M, rz=0.0, w=2.0):
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_top", (w, 0.75, 0.05), (0, 0, 0.9), M["wood"]),
            C.box(f"{name}_shelf", (w, 0.7, 0.03), (0, 0, 0.25), M["steel_dark"])]
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        for y in (-0.32, 0.32):
            objs.append(C.box(f"{name}_l{x}{y}", (0.05, 0.05, 0.9), (x, y, 0.45), M["machine_blue"]))
    objs.append(C.box(f"{name}_vice", (0.18, 0.12, 0.12), (w / 2 - 0.25, 0.25, 0.98), M["machine_blue"]))
    for i in range(3):
        objs.append(C.box(f"{name}_part{i}", (0.2, 0.15, 0.05), (-w / 2 + 0.3 + i * 0.35, -0.1, 0.95), M["steel"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def toolbox(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_b", (0.7, 0.45, 0.9), (0, 0, 0.5), M["orange_box"], bevel=0.02)]
    for k in range(5):
        objs.append(C.box(f"{name}_d{k}", (0.02, 0.4, 0.008), (0.355, 0, 0.2 + k * 0.15), M["steel_dark"]))
    for y in (-0.15, 0.15):
        for x in (-0.25, 0.25):
            objs.append(C.cyl(f"{name}_w{x}{y}", 0.05, 0.04, (x, y, 0.05), M["rubber"], rot=(math.pi / 2, 0, 0)))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def parts_bins(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_frame", (1.8, 0.5, 1.8), (0, 0, 0.9), M["machine_blue"])]
    cols = [M["machine_blue"], M["safety_red"], M["safety_yellow"], C.mat("bin_green", (0.1, 0.4, 0.15), rough=0.5)]
    for i in range(4):
        for k in range(5):
            objs.append(C.box(f"{name}_bin{i}{k}", (0.38, 0.4, 0.22), (-0.66 + i * 0.44, -0.1, 0.25 + k * 0.33), cols[(i + k) % 4]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def cable_reel(name, loc, M):
    C.cyl(name, 0.25, 0.15, loc, M["orange_box"], rot=(math.pi / 2, 0, 0))
    C.cyl(name + "_c", 0.18, 0.16, loc, M["black_plastic"], rot=(math.pi / 2, 0, 0))


def shop_press(name, loc, M, rz=0.0):
    """Red hydraulic shop press (F2/F3)."""
    r = _root(name, loc, rz)
    objs = [C.box(f"{name}_c1", (0.15, 0.3, 2.2), (-0.6, 0, 1.1), M["red_machine"]),
            C.box(f"{name}_c2", (0.15, 0.3, 2.2), (0.6, 0, 1.1), M["red_machine"]),
            C.box(f"{name}_top", (1.4, 0.3, 0.2), (0, 0, 2.1), M["red_machine"]),
            C.box(f"{name}_bed", (1.2, 0.3, 0.12), (0, 0, 0.9), M["red_machine"]),
            C.cyl(f"{name}_ram", 0.08, 0.6, (0, 0, 1.7), M["chrome"]),
            C.box(f"{name}_gauge", (0.12, 0.05, 0.12), (0.4, -0.18, 1.6), M["machine_dark"])]
    for x in (-0.6, 0.6):
        objs.append(C.box(f"{name}_foot{x}", (0.2, 0.9, 0.08), (x, 0, 0.04), M["red_machine"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def laptop_cart(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    C.box(f"{name}_tray", (0.6, 0.5, 0.04), (0, 0, 0.95), M["machine_grey"], parent=r)
    C.cyl(f"{name}_pole", 0.03, 0.95, (0, 0, 0.47), M["machine_dark"], parent=r)
    C.box(f"{name}_laptopbase", (0.33, 0.24, 0.02), (0, 0, 0.98), M["machine_dark"], parent=r)
    C.box(f"{name}_laptopscr", (0.02, 0.32, 0.22), (-0.12, 0, 1.1), M["screen_green"], parent=r, rot=(0, math.radians(-15), 0))
    C.tube_between(f"{name}_cable", (0.0, 0.1, 0.98), (0.9, 0.5, 0.5), 0.008, M["machine_dark"]).parent = r
    return {"root": r}


def headlamp_tester(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    C.box(f"{name}_rail", (0.1, 1.6, 0.05), (0, 0, 0.03), M["steel_dark"], parent=r)
    C.box(f"{name}_col", (0.1, 0.1, 1.2), (0, 0, 0.6), M["machine_grey"], parent=r)
    C.box(f"{name}_head", (0.4, 0.35, 0.35), (0, 0, 0.85), M["machine_grey"], parent=r, bevel=0.02)
    C.cyl(f"{name}_lens", 0.12, 0.02, (-0.2, 0, 0.85), M["glass_dark"], rot=(0, math.pi / 2, 0), parent=r)
    return {"root": r}


def paint_carrier(name, loc, M, rz=0.0):
    r = _root(name, loc, rz)
    objs = []
    for x in (-0.8, 0.8):
        objs.append(C.box(f"{name}_up{x}", (0.06, 0.06, 1.2), (x, 0, 0.6), M["steel_dark"]))
        objs.append(C.box(f"{name}_foot{x}", (0.1, 1.2, 0.06), (x, 0, 0.03), M["steel_dark"]))
    objs.append(C.box(f"{name}_bar", (1.7, 0.06, 0.06), (0, 0, 0.42), M["steel_dark"]))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r}


def spray_gun(name, parent, M):
    g = C.box(name, (0.18, 0.03, 0.05), (0.08, 0, -0.12), M["chrome"], parent=parent)
    C.cyl(name + "_cup", 0.035, 0.08, (0.05, 0, -0.05), M["machine_grey"], parent=parent)
    return g


def torque_wrench(name, parent, M):
    return C.box(name, (0.45, 0.025, 0.025), (0.18, 0, -0.12), M["chrome"], parent=parent)


def scanner(name, parent, M):
    return C.box(name, (0.14, 0.05, 0.08), (0.05, 0, -0.12), M["safety_yellow"], parent=parent)


# ---------------------------------------------------------------- effects

def sparks(name, emitter_parent, M, f0, f1, rate=600, speed=2.0, life=10, size=0.006, gravity=True):
    """Welding/cutting sparks: particle system on a tiny emitter attached to a tool tip."""
    em = C.sphere(name + "_em", 0.01, (0, 0, 0), M["spark"], parent=emitter_parent, segs=6, rings=4)
    em.hide_render = False
    inst = bpy.data.objects.get("spark_instance")
    if inst is None:
        inst = C.sphere("spark_instance", 1.0, (0, -500, -500), M["spark"], segs=6, rings=4)
        inst.scale = (1.0, 1.0, 3.5)
        inst.hide_render = True
    ps_mod = em.modifiers.new(name + "_ps", "PARTICLE_SYSTEM")
    ps = ps_mod.particle_system
    st = ps.settings
    st.count = int(rate * (f1 - f0) / 30)
    st.frame_start, st.frame_end = f0, f1
    st.lifetime = life
    st.lifetime_random = 0.6
    st.emit_from = "VERT"
    st.normal_factor = speed
    st.factor_random = speed * 1.2
    st.effector_weights.gravity = 1.0 if gravity else 0.0
    st.render_type = "OBJECT"
    st.instance_object = inst
    st.particle_size = size
    st.size_random = 0.6
    st.use_rotations = True
    st.rotation_mode = "VEL"
    st.physics_type = "NEWTON"
    em.show_instancer_for_render = False
    return em


def flicker_light(name, parent, f0, f1, color=(0.6, 0.8, 1.0), energy=400, seed=0):
    L = bpy.data.lights.new(name, "POINT")
    L.color = color
    L.shadow_soft_size = 0.02
    ob = bpy.data.objects.new(name, L)
    C.link(ob)
    ob.parent = parent
    rnd = random.Random(seed)
    L.energy = 0
    L.keyframe_insert("energy", frame=f0 - 1)
    f = f0
    while f <= f1:
        L.energy = energy * rnd.uniform(0.5, 1.3)
        L.keyframe_insert("energy", frame=f)
        f += 2
    L.energy = 0
    L.keyframe_insert("energy", frame=f1 + 1)
    return ob
