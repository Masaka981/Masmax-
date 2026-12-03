"""PHASE 1/6 - kinematic 2-D tooth interference and backlash check (needs shapely).

The exact CAD outlines (same code as the FreeCAD models) are rotated through a
complete mesh cycle with the true planetary kinematics (ring fixed, carrier at
sun/5).  For every step the overlap area of sun-planet and planet-ring pairs is
computed for all planets.  The real circumferential backlash is then measured by
rotating each planet about its pin until first contact, both ways.

Also runs a control case with zero backlash and zero print compensation: it must
show ~zero measured backlash (proves the method and the planet phasing).
"""
import json
import math
import os
import sys
import copy

from shapely.geometry import Polygon, Point
from shapely import affinity

import gb_params
import gear_geometry as gg

OUT = os.path.join(gb_params.PROJECT, "SOURCE", "build")


def polys(G, n_pts=40):
    G.P.gears.spline_points_per_flank = n_pts
    sun = Polygon(gg.to_polyline(gg.sun_outline(G)[0], 8))
    planet0 = Polygon(gg.to_polyline(gg.planet_outline(G, 0.0)[0], 8))
    former = Polygon(gg.to_polyline(gg.ring_former_outline(G)[0], 8))
    ring = Point(0, 0).buffer(G.D.ring_od / 2, 720).difference(former)
    return sun, planet0, ring


def place(G, sun, planet0, sun_deg):
    car, pl = gb_params.kinematics(G, sun_deg)
    s = affinity.rotate(sun, sun_deg, origin=(0, 0))
    ps = []
    for k in range(G.N):
        th = math.radians(G.planet_angles[k] + car)
        cx, cy = G.center_distance * math.cos(th), G.center_distance * math.sin(th)
        p = affinity.rotate(planet0, pl[k], origin=(0, 0))
        ps.append((affinity.translate(p, cx, cy), (cx, cy)))
    return s, ps


def play(G, fixed, moving, centre, rp, lim=3.0):
    """Angular free play of 'moving' about 'centre' before touching 'fixed', both ways.
    Returns circumferential backlash at the pitch radius rp (mm)."""
    def hit(deg):
        return fixed.intersection(affinity.rotate(moving, deg, origin=centre)).area > 1e-7
    out = []
    for sgn in (+1, -1):
        lo, hi = 0.0, lim
        if hit(0.0):
            return -1.0
        while hi - lo > 1e-5:
            mid = (lo + hi) / 2
            if hit(sgn * mid):
                hi = mid
            else:
                lo = mid
        out.append(lo)
    return math.radians(sum(out)) * rp


def run(G=None, steps=None, label="design"):
    G = G or gb_params.load()
    steps = steps or G.P.export.check_steps_per_tooth
    sun, planet0, ring = polys(G)
    cycle = 360.0 / G.zs * G.ratio / (G.ratio - 1)   # sun angle for one mesh cycle
    max_sp = max_pr = 0.0
    min_gap_sp = min_gap_pr = 1e9
    for i in range(steps + 1):
        sd = cycle * i / steps
        s, ps = place(G, sun, planet0, sd)
        for p, c in ps:
            max_sp = max(max_sp, s.intersection(p).area)
            max_pr = max(max_pr, p.intersection(ring).area)
            min_gap_sp = min(min_gap_sp, s.distance(p))
            min_gap_pr = min(min_gap_pr, p.distance(ring))
    # backlash at several positions
    bl_sp, bl_pr = [], []
    for i in range(6):
        sd = cycle * i / 6
        s, ps = place(G, sun, planet0, sd)
        for p, c in ps:
            bl_sp.append(play(G, s, p, c, G.planet.rp))
            bl_pr.append(play(G, ring, p, c, G.planet.rp))
    # planet-planet & planet-carrier-free check (neighbour)
    s, ps = place(G, sun, planet0, 0.0)
    pp = min(ps[i][0].distance(ps[(i + 1) % G.N][0]) for i in range(G.N))
    return dict(label=label, steps=steps, mesh_cycle_sun_deg=cycle,
                max_overlap_sun_planet_mm2=max_sp, max_overlap_planet_ring_mm2=max_pr,
                min_flank_gap_sun_planet=min_gap_sp, min_flank_gap_planet_ring=min_gap_pr,
                backlash_sp_min=min(bl_sp), backlash_sp_max=max(bl_sp),
                backlash_pr_min=min(bl_pr), backlash_pr_max=max(bl_pr),
                planet_planet_min_gap=pp,
                designed_backlash_sp=G.backlash_with_comp_sp, designed_backlash_pr=G.backlash_with_comp_pr)


def control():
    raw = json.load(open(gb_params.PARAM_FILE))
    raw["gears"]["backlash_per_mesh"] = 0.0
    raw["gears"]["flank_print_comp"] = 0.0
    raw["gears"]["tip_print_comp"] = 0.0
    tmp = os.path.join(OUT, "_control_params.json")
    os.makedirs(OUT, exist_ok=True)
    json.dump(raw, open(tmp, "w"))
    return run(gb_params.load(tmp), steps=24, label="control (zero backlash, zero comp)")


if __name__ == "__main__":
    r = run()
    c = control()
    res = dict(design=r, control=c)
    json.dump(res, open(os.path.join(OUT, "mesh_check_2d.json"), "w"), indent=1)
    for d in (r, c):
        print("==", d["label"])
        for k, v in d.items():
            if k != "label":
                print(f"   {k:32s} {v:.5f}" if isinstance(v, float) else f"   {k:32s} {v}")
    ok = (r["max_overlap_sun_planet_mm2"] < 1e-6 and r["max_overlap_planet_ring_mm2"] < 1e-6
          and r["backlash_sp_min"] > 0.05 and r["backlash_pr_min"] > 0.05
          and c["backlash_sp_max"] < 0.02 and c["backlash_pr_max"] < 0.02)
    print("2-D MESH CHECK:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
