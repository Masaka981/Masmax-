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
    """Counterbalance forklift: rear counterweight hood with the seat on top, open operator compartment
    (footwell floor plate, side frames), dash and steering column, overhead guard, mast and carriage."""
    r = _root(name, loc, rz)
    y_, d_ = M["safety_yellow"], M["machine_dark"]
    # engine hood ends behind the seat front so the operator's shins drop into an open footwell
    objs = [C.box(f"{name}_hood", (0.93, 1.05, 0.85), (-0.685, 0, 0.725), y_, bevel=0.05),
            C.box(f"{name}_cw", (0.30, 1.05, 0.75), (-1.20, 0, 0.70), d_, bevel=0.05),
            C.box(f"{name}_floor", (0.78, 0.95, 0.22), (0.16, 0, 0.67), d_, bevel=0.02),
            C.box(f"{name}_dash", (0.22, 1.05, 0.62), (0.64, 0, 0.61), y_, bevel=0.04)]
    for y in (-0.50, 0.50):
        objs.append(C.box(f"{name}_side{y}", (0.78, 0.05, 0.12), (0.16, y, 0.82), y_, bevel=0.015))
    objs += [C.box(f"{name}_seat", (0.42, 0.46, 0.09), (-0.45, 0, 1.195), M["black_plastic"], bevel=0.03),
             C.box(f"{name}_seatback", (0.09, 0.46, 0.42), (-0.69, 0, 1.45), M["black_plastic"], bevel=0.03)]
    for x in (-0.9, 0.5):
        for y in (-0.42, 0.42):
            objs.append(C.cyl(f"{name}_w{x}{y}", 0.28 if x > 0 else 0.22, 0.2, (x, y, 0.28 if x > 0 else 0.22), M["rubber"], rot=(math.pi / 2, 0, 0)))
    for y in (-0.48, 0.48):  # overhead guard
        objs.append(C.box(f"{name}_postr{y}", (0.05, 0.05, 1.25), (-0.95, y, 1.775), d_))
        objs.append(C.tube_between(f"{name}_postf{y}", (0.70, y, 0.90), (0.32, y, 2.40), 0.03, d_))
    objs.append(C.box(f"{name}_roof", (1.30, 1.0, 0.05), (-0.32, 0, 2.4), d_))
    for k in range(5):
        objs.append(C.box(f"{name}_roofbar{k}", (0.03, 0.96, 0.03), (-0.85 + k * 0.26, 0, 2.43), d_))
    for y in (-0.3, 0.3):  # mast
        objs.append(C.box(f"{name}_mast{y}", (0.08, 0.1, 2.3), (0.82, y, 1.25), d_))
    objs.append(C.tube_between(f"{name}_column", (0.58, 0, 0.90), (0.14, 0, 1.40), 0.025, d_))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    C.cyl(f"{name}_steer", 0.16, 0.03, (0.12, 0, 1.42), M["black_plastic"], rot=(0, math.radians(-42), 0), parent=r, verts=24)
    car = C.empty(f"{name}_carriage", (0.92, 0, 0.1), parent=r)
    f = C.join([C.box(f"{name}_fork{y}", (1.1, 0.1, 0.05), (0.55, y, 0.0), M["machine_dark"]) for y in (-0.3, 0.3)] +
               [C.box(f"{name}_back", (0.06, 0.9, 0.9), (0.0, 0, 0.45), M["machine_dark"])], name + "_forks")
    _p(f, car)
    return {"root": r, "carriage": car, "steer_pt": (0.12, 0, 1.42), "seat_z": 1.24, "floor_z": 0.78}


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
    hmi = C.box(f"{name}_hmi", (0.45, 0.05, 0.32), (2.4, -1.02, 1.45), M["screen"], rot=(0, 0, 0)); _p(hmi, r)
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
    # sheet clamped under the beam; the flange to be folded sticks out towards the operator
    objs.append(C.box(f"{name}_panel", (1.6, 0.6, 0.004), (0, -0.30, 1.116), M["galv"]))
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
    # wire feeder on the upper arm and the torch cable package dressed along the forearm to the torch
    C.box(f"{name}_feeder", (0.24, 0.16, 0.16), (-0.06, 0, 0.21), C.mat("rob_feeder", (0.05, 0.22, 0.55), rough=0.45), parent=j3, bevel=0.02)
    C.box(f"{name}_spool", (0.03, 0.16, 0.16), (-0.19, 0, 0.21), M["machine_dark"], parent=j3, bevel=0.01)
    C.tube_between(f"{name}_hose", (0.0, -0.12, 0.3), (0.1, -0.1, 0.62), 0.02, M["black_plastic"]).parent = j2
    return {"root": r, "j1": j1, "j2": j2, "j3": j3, "j4": j4, "j5": j5, "j6": j6, "tip": tip}


def robot_dress(R, M):
    """Torch cable package from the wire feeder on the upper arm, along the forearm, into the torch
    neck: a flexible hose hooked to the moving links (follows every robot motion)."""
    name = R["root"].name
    return C.hooked_cable(f"{name}_dress", [(R["j6"], (0.05, 0, 0.0)), (R["j6"], (-0.03, 0, 0.06)), (R["j4"], (0.50, 0, 0.11)),
                                            (R["j4"], (0.22, 0, 0.12)), (R["j3"], (0.10, 0, 0.21)), (R["j3"], (0.06, 0, 0.21))],
                          0.017, M["black_plastic"])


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


# ---------------------------------------------------------------- welding and painting supply equipment

def mig_welder(name, loc, M, rz=0.0):
    """MIG/MAG welding set on its trolley: inverter power source, wire feeder on top (euro torch socket
    at the front), shielding-gas cylinder chained at the back with regulator, earth (work-return) lead.
    Returns the root and the torch-socket empty (where the torch cable plugs in)."""
    r = _root(name, loc, rz)
    m_body = C.mat("mig_body", (0.05, 0.22, 0.55), rough=0.45, metal=0.2)
    objs = [C.box(f"{name}_trolley", (0.78, 0.42, 0.05), (0, 0, 0.16), M["machine_dark"], bevel=0.01),
            C.box(f"{name}_psu", (0.62, 0.34, 0.44), (0.04, 0, 0.41), m_body, bevel=0.025),
            C.box(f"{name}_front", (0.012, 0.30, 0.34), (0.356, 0, 0.42), M["black_plastic"]),
            C.box(f"{name}_feeder", (0.52, 0.30, 0.30), (0.06, 0, 0.79), m_body, bevel=0.02),
            C.box(f"{name}_fdoor", (0.40, 0.006, 0.22), (0.06, 0.153, 0.79), M["machine_grey"]),
            C.box(f"{name}_handle", (0.40, 0.03, 0.03), (0.06, 0, 0.97), M["black_plastic"], bevel=0.01),
            C.box(f"{name}_mast", (0.04, 0.04, 0.85), (-0.36, 0, 0.6), M["machine_dark"]),
            C.cyl(f"{name}_cyl", 0.11, 1.05, (-0.47, 0, 0.72), C.mat("gas_cyl", (0.12, 0.35, 0.18), rough=0.35, metal=0.4), verts=24),
            C.sphere(f"{name}_cyltop", 0.11, (-0.47, 0, 1.245), C.mat("gas_cyl", (0.12, 0.35, 0.18)), scale=(1, 1, 0.55)),
            C.cyl(f"{name}_valve", 0.025, 0.08, (-0.47, 0, 1.33), M["chrome"], verts=12),
            C.cyl(f"{name}_reg", 0.035, 0.03, (-0.43, 0, 1.33), M["chrome"], rot=(0, math.pi / 2, 0), verts=16),
            C.cyl(f"{name}_chain", 0.118, 0.015, (-0.47, 0, 0.95), M["steel_dark"], verts=24)]
    for x, rr in ((0.30, 0.09), (-0.30, 0.09)):
        for y in (-0.2, 0.2):
            objs.append(C.cyl(f"{name}_wh{x}{y}", rr, 0.05, (x, y, rr), M["rubber"], rot=(math.pi / 2, 0, 0)))
    for i, y in enumerate((-0.09, -0.03)):
        objs.append(C.cyl(f"{name}_knob{i}", 0.022, 0.025, (0.37, y, 0.52), M["black_plastic"], rot=(0, math.pi / 2, 0), verts=16))
    objs.append(C.box(f"{name}_display", (0.006, 0.09, 0.05), (0.364, 0.07, 0.53), M["screen_green"] if "screen_green" in M else M["screen"]))
    for i, y in enumerate((-0.08, 0.08)):    # +/- output sockets
        objs.append(C.cyl(f"{name}_dinse{i}", 0.02, 0.03, (0.37, y, 0.30), M["copper"], rot=(0, math.pi / 2, 0), verts=12))
    objs.append(C.cyl(f"{name}_euro", 0.028, 0.05, (0.345, -0.08, 0.74), M["copper"], rot=(0, math.pi / 2, 0), verts=16))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    sock = C.empty(f"{name}_socket", (0.37, -0.08, 0.74), parent=r, size=0.03)
    earth = C.empty(f"{name}_earth", (0.385, 0.08, 0.30), parent=r, size=0.03)
    gas = C.empty(f"{name}_gasout", (-0.40, 0, 1.33), parent=r, size=0.03)
    gas_in = C.empty(f"{name}_gasin", (-0.20, 0, 0.82), parent=r, size=0.03)
    bpy.context.view_layer.update()
    g0, g1 = gas.matrix_world.translation, gas_in.matrix_world.translation
    C.hooked_cable(f"{name}_gashose", [(None, g0), (None, g0 + Vector((0.05, 0.0, -0.18))), (None, g1 + Vector((-0.08, 0, 0.0))), (None, g1)],
                   0.006, C.mat("gas_hose", (0.05, 0.12, 0.45), rough=0.6))
    return {"root": r, "socket": sock, "earth": earth}


def earth_clamp(name, pt, M, rz=0.0):
    """Work-return clamp gripping a steel edge at world point pt."""
    r = _root(name, pt, rz)
    objs = [C.box(f"{name}_jaw1", (0.09, 0.025, 0.02), (-0.03, 0, 0.018), M["copper"]),
            C.box(f"{name}_jaw2", (0.09, 0.025, 0.02), (-0.03, 0, -0.018), M["copper"]),
            C.box(f"{name}_h1", (0.10, 0.03, 0.025), (-0.12, 0, 0.03), C.mat("clamp_red", (0.6, 0.05, 0.03), rough=0.5), bevel=0.008),
            C.box(f"{name}_h2", (0.10, 0.03, 0.025), (-0.12, 0, -0.03), C.mat("clamp_red", (0.6, 0.05, 0.03), rough=0.5), bevel=0.008)]
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return C.empty(f"{name}_lead", (-0.17, 0, 0), parent=r, size=0.02)


def pressure_pot(name, loc, M, rz=0.0):
    """Pressure-feed paint tank (10 l) with air regulators and gauges; returns fluid / air outlets and
    the air inlet (fed from the booth's compressed-air drop)."""
    r = _root(name, loc, rz)
    tank_m = C.mat("pot_steel", (0.62, 0.63, 0.65), metal=0.9, rough=0.3)
    objs = [C.cyl(f"{name}_tank", 0.15, 0.40, (0, 0, 0.30), tank_m, verts=32),
            C.cyl(f"{name}_ring", 0.17, 0.02, (0, 0, 0.12), M["machine_dark"], verts=32),
            C.cyl(f"{name}_lid", 0.165, 0.03, (0, 0, 0.515), tank_m, verts=32),
            C.cyl(f"{name}_manif", 0.025, 0.14, (0.0, 0, 0.60), M["chrome"], verts=12),
            C.box(f"{name}_regblk", (0.14, 0.05, 0.05), (0.0, 0, 0.69), M["chrome"], bevel=0.008)]
    for i, (x, col) in enumerate(((-0.07, "black_plastic"), (0.07, "black_plastic"))):
        objs.append(C.cyl(f"{name}_gauge{i}", 0.032, 0.018, (x, -0.03, 0.73), M[col], rot=(math.pi / 2, 0, 0), verts=20))
        objs.append(C.cyl(f"{name}_gface{i}", 0.027, 0.004, (x, -0.04, 0.73), C.mat("gauge_face", (0.92, 0.92, 0.88), rough=0.3),
                          rot=(math.pi / 2, 0, 0), verts=20))
    for k in range(3):
        a = k * 2 * math.pi / 3
        objs.append(C.box(f"{name}_leg{k}", (0.03, 0.03, 0.12), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.06), M["machine_dark"]))
        objs.append(C.cyl(f"{name}_cast{k}", 0.025, 0.02, (0.15 * math.cos(a), 0.15 * math.sin(a), 0.025), M["rubber"], rot=(math.pi / 2, 0, a)))
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r,
            "fluid": C.empty(f"{name}_fluid", (0.02, 0.05, 0.66), parent=r, size=0.02),
            "air": C.empty(f"{name}_air", (-0.02, 0.05, 0.70), parent=r, size=0.02),
            "air_in": C.empty(f"{name}_airin", (-0.07, 0.0, 0.69), parent=r, size=0.02)}


def air_drop(name, loc, M, rz=0.0):
    """Compressed-air drop: pipe from the roof line with filter-regulator-lubricator and quick coupler."""
    r = _root(name, loc, rz)
    objs = [C.cyl(f"{name}_pipe", 0.02, 2.6, (0, 0, 1.3 + 0.4), C.mat("air_pipe", (0.05, 0.25, 0.6), rough=0.4, metal=0.5), verts=12),
            C.box(f"{name}_bracket", (0.06, 0.16, 0.06), (0, 0, 1.30), M["machine_dark"]),
            C.cyl(f"{name}_filter", 0.035, 0.16, (0.0, -0.05, 1.18), C.mat("frl_bowl", (0.7, 0.72, 0.75), rough=0.1), verts=16),
            C.cyl(f"{name}_reg", 0.035, 0.16, (0.0, 0.05, 1.18), M["black_plastic"], verts=16),
            C.cyl(f"{name}_gauge", 0.03, 0.015, (0.03, 0.05, 1.30), C.mat("gauge_face", (0.92, 0.92, 0.88), rough=0.3),
                  rot=(0, math.pi / 2, 0), verts=16),
            C.box(f"{name}_foot", (0.25, 0.25, 0.02), (0, 0, 0.01), M["machine_dark"])]
    j = C.join(objs, name + "_mesh"); _p(j, r)
    return {"root": r, "out": C.empty(f"{name}_out", (0.0, 0.05, 1.08), parent=r, size=0.02)}
