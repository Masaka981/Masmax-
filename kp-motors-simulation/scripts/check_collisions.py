"""Physical-plausibility QC over the whole timeline (run on the built .blend):

  * body penetration: skinned worker bodies (evaluated, with the animation applied) tested against every
    nearby mesh (vehicles, chassis, machines, racks, props) with a BVH; inside-points deeper than 15 mm
    are reported per worker / object / shot
  * grounding: lowest boot point of every standing worker (floating > 30 mm with both feet, sinking < -20 mm)

python check_collisions.py [--every 20] [--out report.txt]
"""
import sys, os, math, argparse, collections
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_film as BF

ap = argparse.ArgumentParser()
ap.add_argument("--blend", default=os.path.join(os.path.dirname(HERE), "blender", "kp_motors_film.blend"))
ap.add_argument("--every", type=int, default=20)
ap.add_argument("--out", default="")
ap.add_argument("--probe", default="", help="WORKER,OBJECT,FRAME: print the deepest body points in object-local space")
a = ap.parse_args([x for x in sys.argv[1:] if x != "--"])
bpy.ops.wm.open_mainfile(filepath=a.blend)
sc = bpy.context.scene

bodies = [o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_body") and o.parent and o.parent.type == "ARMATURE"]
people = {}
for b in bodies:
    root = b.parent.parent
    people[root.name] = dict(body=b, root=root, boots=[bpy.data.objects.get(root.name + "_bootL"), bpy.data.objects.get(root.name + "_bootR")])


def owner(o):
    """Root name of the person an object belongs to (walks up the parent chain), else None."""
    p = o
    while p is not None:
        if p.name in people:
            return p.name
        p = p.parent
    return None


SKIP_PREFIX = ("floor", "HALL_floor", "ground", "SPRAY_mist", "spark", "END_")
cands = []
for o in bpy.data.objects:
    if o.type not in ("MESH", "CURVE") or o.hide_render:
        continue
    if o in bodies or o.name.startswith(SKIP_PREFIX):
        continue
    if o.type == "CURVE":          # cables / hoses run through hands on purpose
        continue
    if max(o.dimensions) > 25:      # hall shell, floor slabs, site
        continue
    cands.append(o)
cand_owner = {o.name: owner(o) for o in cands}

dg = bpy.context.evaluated_depsgraph_get()
cam_of = {}
for name, f0, f1, cam in BF.SHOTS:
    for f in range(f0, f1 + 1):
        cam_of[f] = (name, cam)


REGION = {}


def regions(body):
    """Body region of every vertex from its dominant skin weight: hand / arm / torso / leg / head."""
    me = body.data
    if me.name in REGION:
        return REGION[me.name]
    names = {g.index: g.name for g in body.vertex_groups}
    out = []
    for v in me.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        n = names.get(best.group, "chest") if best else "chest"
        if n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")):
            r = "hand"
        elif n.startswith(("sh", "el")):
            r = "arm"
        elif n.startswith(("hip", "knee", "ankle")):
            r = "leg"
        elif n in ("head", "neck"):
            r = "head"
        else:
            r = "torso"
        out.append(r)
    REGION[me.name] = out
    return out


def world_verts(o, step=1):
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    mw = oe.matrix_world
    vs = [mw @ me.vertices[i].co for i in range(0, len(me.vertices), step)]
    oe.to_mesh_clear()
    return vs


def bvh_world(o):
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    mw = oe.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    if not polys:
        return None, None
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return BVHTree.FromPolygons(vs, polys), (lo, hi)


def in_view(cam, p):
    from bpy_extras.object_utils import world_to_camera_view
    c = world_to_camera_view(sc, cam, p)
    return 0 <= c.x <= 1 and 0 <= c.y <= 1 and c.z > 0 and c.z < 30


if a.probe:
    pn, on, pf = a.probe.split(","); sc.frame_set(int(pf))
    P = people[pn]; o = bpy.data.objects[on]
    tree, bb = bvh_world(o)
    me = P["body"].evaluated_get(dg).to_mesh(); mw = P["body"].matrix_world
    reg = regions(P["body"]); out = []
    for i, vv in enumerate(me.vertices):
        v = mw @ vv.co
        loc, nor, idx, dist = tree.find_nearest(v, 0.3)
        if loc is not None and (v - loc).dot(nor) < -0.015:
            out.append(((v - loc).dot(nor), reg[i], v, o.matrix_world.inverted() @ v))
    out.sort(key=lambda t: t[0])
    for d, r_, v, lv in out[:12]:
        print(f"{d:+.3f} {r_:5s} world {tuple(round(x, 3) for x in v)} local {tuple(round(x, 3) for x in lv)}")
    print("root", P["root"].matrix_world.translation, "obj", o.matrix_world.translation, "n", len(out))
    sys.exit(0)

hits = collections.defaultdict(lambda: [0, 0.0, set()])
ground = collections.defaultdict(lambda: [0, 0.0, set()])
regs = collections.defaultdict(collections.Counter)
lowest = {}
frames = list(range(1, BF.LAST + 1, a.every))
for f in frames:
    sc.frame_set(f)
    shot, camname = cam_of.get(f, ("?", None))
    cam = bpy.data.objects.get(camname)
    vis = []
    for pn, P in people.items():
        rp = P["root"].matrix_world.translation
        if rp.z < -5:
            continue
        if cam is not None and not (in_view(cam, rp + Vector((0, 0, 1.0))) or in_view(cam, rp + Vector((0, 0, 0.2)))):
            continue
        vis.append(pn)
    if not vis:
        continue
    cache = {}
    for pn in vis:
        P = people[pn]
        bv = world_verts(P["body"], 3)
        reg = regions(P["body"])[::3]
        lo = Vector((min(v.x for v in bv), min(v.y for v in bv), min(v.z for v in bv)))
        hi = Vector((max(v.x for v in bv), max(v.y for v in bv), max(v.z for v in bv)))
        for o in cands:
            if cand_owner[o.name] == pn:
                continue
            c = o.matrix_world.translation
            if (c.xy - P["root"].matrix_world.translation.xy).length > 6.0:
                continue
            if o.name not in cache:
                cache[o.name] = bvh_world(o)
            tree, bb = cache[o.name]
            if tree is None:
                continue
            if any(bb[1][i] < lo[i] - 0.02 or bb[0][i] > hi[i] + 0.02 for i in range(3)):
                continue
            n_in, depth, rg = 0, 0.0, collections.Counter()
            for v, r_ in zip(bv, reg):
                if not all(bb[0][i] - 0.01 <= v[i] <= bb[1][i] + 0.01 for i in range(3)):
                    continue
                loc, nor, idx, dist = tree.find_nearest(v, 0.25)
                if loc is None:
                    continue
                d = (v - loc).dot(nor)
                if d < -0.015:
                    # confirm inside with a ray along +z / -z parity (robust for closed meshes)
                    hit = tree.ray_cast(v, Vector((0, 0, 1)), 5.0)
                    if hit[0] is not None and hit[1].z > 0:
                        n_in += 1; depth = max(depth, -d); rg[r_] += 1
            if n_in >= 4:
                key = (pn, o.name)
                h = hits[key]; h[0] += 1; h[1] = max(h[1], depth); h[2].add(f"{shot}@{f}")
                regs[key].update(rg)
        # grounding (people not riding on something)
        if P["root"].parent is None and P["boots"][0] is not None:
            zs = []
            for b in P["boots"]:
                vs = world_verts(b)
                zs.append(min(v.z for v in vs))
            base = P["root"].matrix_world.translation.z
            base = base if 0.0 < base < 0.1 else 0.0          # standing on a raised grate / platform
            zs = [z - base for z in zs]
            lowest[pn] = min(lowest.get(pn, 9), min(zs))
            if min(zs) > 0.03 or min(zs) < -0.02:
                g = ground[pn]; g[0] += 1; g[1] = max(g[1], abs(min(zs))) if min(zs) < 0 else max(g[1], min(zs)); g[2].add(f"{shot}@{f}:{min(zs):+.3f}")

lines = ["BODY PENETRATION (worker, object): samples, max depth m, where"]
for (pn, on), (n, d, where) in sorted(hits.items(), key=lambda kv: -kv[1][1]):
    lines.append(f"  {pn:6s} {on:34s} n={n:3d} depth={d:.3f} {dict(regs[(pn, on)].most_common(3))} {sorted(where)[:3]}")
lines.append("GROUNDING (boot lowest point off the floor):")
for pn, (n, d, where) in sorted(ground.items()):
    lines.append(f"  {pn:6s} n={n:3d} worst={d:.3f}  {sorted(where)[:4]}")
lines.append("lowest boot point per standing worker (m): " + ", ".join(f"{k}:{v:+.3f}" for k, v in sorted(lowest.items())))
lines.append(f"checked frames: {len(frames)} (every {a.every}), people: {len(people)}, candidate objects: {len(cands)}")
txt = "\n".join(lines)
print(txt)
if a.out:
    open(a.out, "w").write(txt + "\n")
