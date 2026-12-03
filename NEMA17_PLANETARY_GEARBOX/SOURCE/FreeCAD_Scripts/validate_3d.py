"""PHASE 6 - 3-D mechanical validation of the assembly (FreeCAD).

  1. Pairwise interference (boolean common volume) of every solid in the motor-mounted
     assembly. Only the listed intended fits (press fits, screw threads) may overlap.
  2. Clearance (minimum distance) between all bodies that move relative to each other.
  3. Motion sweep: the same checks with the gear train rotated through a full mesh
     cycle and part of a carrier revolution (true kinematics, ring fixed).
  4. Measured axial float of every moving group (translate until first contact).
  5. Carrier / planet-pin alignment measured from the solid's cylindrical faces.
Writes SOURCE/build/validation_3d.json; exit code 1 on failure.
"""
import itertools
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import FreeCAD as App
import Part

import gb_params
import parts
import assembly

V = App.Vector
G = gb_params.load()
BUILD = os.path.join(gb_params.PROJECT, "SOURCE", "build")
TOL_VOL = 1e-2     # mm3 (numerical residue of coincident faces is ~1e-3)
MIN_GAP = 0.05     # mm, minimum running clearance between relatively moving bodies


def motion_group(it):
    g = it["group"]
    if g == "planet":
        return "planet_" + it["name"][-1]
    if g == "hardware":
        return "static"
    if g == "motor":
        return "static"
    return g


def bb_near(a, b, m):
    A, B = a.BoundBox, b.BoundBox
    return not (A.XMax + m < B.XMin or B.XMax + m < A.XMin or A.YMax + m < B.YMin or B.YMax + m < A.YMin
                or A.ZMax + m < B.ZMin or B.ZMax + m < A.ZMin)


def pair_checks(items, close_report=1.0, full=True):
    """full=False (motion sweep): only pairs in relative motion, distances only for gear flanks."""
    overl, fits, gaps = [], [], []
    for a, b in itertools.combinations(items, 2):
        if not bb_near(a["shape"], b["shape"], close_report):
            continue
        ga, gb = motion_group(a), motion_group(b)
        if not full and ga == gb:
            continue
        vol = 0.0
        if bb_near(a["shape"], b["shape"], 0.0):
            vol = a["shape"].common(b["shape"]).Volume
        why = assembly.intended(a["name"], b["name"])
        if vol > TOL_VOL:
            (fits if why else overl).append(dict(a=a["name"], b=b["name"], volume=vol, reason=why))
            continue
        if why:
            continue
        if ga != gb and (full or ("Gear" in a["name"] and "Gear" in b["name"])):
            d = a["shape"].distToShape(b["shape"])[0]
            if d < close_report:
                gaps.append(dict(a=a["name"], b=b["name"], gap=d, groups=f"{ga}/{gb}"))
    return overl, fits, gaps


def axial_float(items, group_names, step0=1.0):
    """Translate the union of named items along +Z / -Z until first overlap with any other item."""
    mov = [it for it in items if it["name"] in group_names]
    oth = [it for it in items if it["name"] not in group_names]
    res = {}
    for sgn in (+1, -1):
        def hit(dz):
            for m in mov:
                s = m["shape"].copy()
                s.translate(V(0, 0, sgn * dz))
                for o in oth:
                    if assembly.intended(m["name"], o["name"]):
                        continue
                    if bb_near(s, o["shape"], 0.0) and s.common(o["shape"]).Volume > 1e-4:
                        return o["name"]
            return None
        lo, hi = 0.0, step0
        while not hit(hi):
            lo, hi = hi, hi * 2
            if hi > 64:
                break
        who = hit(hi)
        while hi - lo > 0.01:
            mid = (lo + hi) / 2
            w = hit(mid)
            if w:
                hi, who = mid, w
            else:
                lo = mid
        res["+z" if sgn > 0 else "-z"] = dict(travel=lo, stops_on=who)
    return res


def carrier_alignment(G):
    c = parts.carrier(G)
    found = []
    for f in c.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Radius - G.D.pin_hole_plate / 2) < 1e-6:
            found.append(s)
    pins = []
    for s in found:
        r = math.hypot(s.Center.x, s.Center.y)
        ang = math.degrees(math.atan2(s.Center.y, s.Center.x)) % 360
        tilt = math.degrees(s.Axis.getAngle(V(0, 0, 1)))
        tilt = min(tilt, 180 - tilt)
        pins.append(dict(radius=r, angle=ang, axis_tilt_deg=tilt))
    pins.sort(key=lambda p: p["angle"])
    sp = [(pins[(i + 1) % len(pins)]["angle"] - pins[i]["angle"]) % 360 for i in range(len(pins))]
    cap = parts.carrier_cap(G)
    cpins = []
    for f in cap.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Radius - G.D.pin_hole_cap / 2) < 1e-6:
            cpins.append((s.Center.x, s.Center.y))
    coax = []
    for p in pins:
        x, y = p["radius"] * math.cos(math.radians(p["angle"])), p["radius"] * math.sin(math.radians(p["angle"]))
        coax.append(min(math.hypot(x - a, y - b) for a, b in cpins))
    sock = [f.Surface for f in c.Faces if isinstance(f.Surface, Part.Cylinder)
            and abs(f.Surface.Radius - G.D.socket / 2) < 1e-6]
    sock_off = max((math.hypot(s.Center.x, s.Center.y) for s in sock), default=None)
    return dict(pins=pins, spacing_deg=sp, plate_to_cap_pin_offset=coax, socket_axis_offset=sock_off,
                ok=(len(pins) == G.N and all(abs(p["radius"] - G.center_distance) < 1e-6 for p in pins)
                    and all(abs(s - 360.0 / G.N) < 1e-6 for s in sp) and max(coax) < 1e-6
                    and all(p["axis_tilt_deg"] < 1e-6 for p in pins)))


SWEEP_FRACTIONS = (0.1, 0.3, 0.5, 0.7, 0.9)
SWEEP_EXTRA = (60.0, 211.0, 457.0)


def sweep_one(a):
    base = assembly.build_base_shapes(G)
    it = assembly.assembly_items(G, base, a, motor=True, hardware=True)
    ov_a, fits_a, gaps_a = pair_checks(it, full=False)
    return dict(sun_deg=a, carrier_deg=a / G.ratio, unintended_overlaps=len(ov_a), overlap_list=ov_a,
                intended_fits=len(fits_a), min_tooth_gap=min(g["gap"] for g in gaps_a),
                tooth_gaps=gaps_a)


def run_sweep(cycle):
    """Each angle in its own freecadcmd process (4 in parallel)."""
    import subprocess
    angles = [cycle * f for f in SWEEP_FRACTIONS] + list(SWEEP_EXTRA)
    exe = sys.executable if "freecad" in sys.executable.lower() else "freecadcmd"
    exe = os.environ.get("FREECADCMD", exe)
    procs, res = [], []
    for a in angles:
        env = dict(os.environ, GB_SWEEP_ANGLE=repr(a))
        procs.append(subprocess.Popen([exe, os.path.join(HERE, "validate_3d.py")], env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        while sum(p.poll() is None for p in procs) >= 4:
            time.sleep(1)
    for p in procs:
        p.wait()
    for a in angles:
        res.append(json.load(open(os.path.join(BUILD, f"_sweep_{a:.4f}.json"))))
    return res


def main():
    t0 = time.time()
    base = assembly.build_base_shapes(G)
    out = {}
    # ---------------- 1 + 2 static nominal position
    items = assembly.assembly_items(G, base, 0.0, motor=True, hardware=True)
    ov, fits, gaps = pair_checks(items)
    out["nominal"] = dict(n_bodies=len(items), unintended_overlaps=ov, intended_fits=fits,
                          close_moving_pairs=sorted(gaps, key=lambda g: g["gap"]))
    print(f"[nominal] bodies={len(items)} overlaps={len(ov)} fits={len(fits)} "
          f"min moving gap={min(g['gap'] for g in gaps):.3f}  ({time.time() - t0:.0f}s)", flush=True)
    # ---------------- 3 motion sweep
    cycle = 360.0 / G.zs * G.ratio / (G.ratio - 1)
    sweep = run_sweep(cycle)
    for s_ in sweep:
        print(f"[sweep] sun={s_['sun_deg']:7.2f} overlaps={s_['unintended_overlaps']} "
              f"min tooth gap={s_['min_tooth_gap']:.4f}", flush=True)
    out["sweep"] = sweep
    # ---------------- 4 axial float
    names = [i["name"] for i in items]
    carrier_grp = [n for n in names if n.startswith(("Planet_Carrier", "Carrier_Cap", "Planet_Pin", "CapScrew",
                                                     "Planet_Gear", "Planet_Bushing", "Output_Shaft"))
                   and not n.startswith("Output_Shaft_Bushing")]
    floats = {}
    floats["carrier_assembly (carrier+cap+pins+planets+output shaft)"] = axial_float(items, carrier_grp)
    floats["output_shaft (in carrier socket)"] = axial_float(items, ["Output_Shaft"])
    floats["planet_1 + bushing (between carrier plates)"] = axial_float(items, ["Planet_Gear_1", "Planet_Bushing_1"])
    floats["sun_gear (between adapter collar and carrier)"] = axial_float(items, ["Sun_Gear"])
    floats["ring_gear (between spigot and cone seat)"] = axial_float(items, ["Ring_Gear"])
    out["axial_float"] = floats
    for k, v in floats.items():
        print(f"[axial] {k:58s} +z {v['+z']['travel']:.3f} ({v['+z']['stops_on']})  "
              f"-z {v['-z']['travel']:.3f} ({v['-z']['stops_on']})", flush=True)
    # ---------------- radial clearances (design values)
    D = G.D
    out["radial_clearances"] = {
        "output shaft in bushing (diametral, CAD)": D.obush_id - D.shaft,
        "planet pin in planet bushing (diametral, CAD)": D.pin_hole_bushing - D.pin,
        "carrier cap bore on motor-plate journal (diametral, CAD)": D.cap_bore - D.lip_od,
        "pin in carrier cap (diametral, CAD)": D.pin_hole_cap - D.pin,
        "pin in carrier plate (press, CAD incl. hole_comp)": D.pin_hole_plate - D.pin,
        "adapter bore on motor shaft (diametral, CAD)": D.adapter_bore - G.P.motor.shaft_dia,
        "sun hex on adapter hex (across flats, CAD)": D.sun_hex_hole - D.adapter_hex,
        "drive head in carrier socket (diameter / flats, CAD)": [D.socket - D.shaft_drive,
                                                                 D.socket_flats - D.shaft_drive_flats],
        "ring OD in housing bore (diametral, CAD)": D.housing_bore - D.ring_od,
    }
    # ---------------- 5 alignment
    out["carrier_alignment"] = carrier_alignment(G)
    print("[align]", out["carrier_alignment"]["ok"], out["carrier_alignment"]["spacing_deg"])
    # ---------------- verdict
    fails = []
    if ov:
        fails.append("unintended overlaps in nominal assembly")
    if any(s["unintended_overlaps"] for s in sweep):
        fails.append("unintended overlaps during motion sweep")
    if min(g["gap"] for g in gaps) < MIN_GAP or any(s["min_tooth_gap"] < MIN_GAP for s in sweep):
        fails.append("moving clearance below %.2f mm" % MIN_GAP)
    for k, v in floats.items():
        if v["+z"]["travel"] <= 0 and v["-z"]["travel"] <= 0 and not k.startswith("ring"):
            fails.append("no axial freedom: " + k)
        if v["+z"]["travel"] + v["-z"]["travel"] > 2.0:
            fails.append("excessive axial float: " + k)
    if not out["carrier_alignment"]["ok"]:
        fails.append("carrier alignment")
    out["fails"] = fails
    out["ok"] = not fails
    out["runtime_s"] = time.time() - t0
    json.dump(out, open(os.path.join(BUILD, "validation_3d.json"), "w"), indent=1, default=str)
    print("3-D VALIDATION:", "PASS" if not fails else "FAIL " + "; ".join(fails))
    return 0 if not fails else 1


if os.environ.get("GB_SWEEP_ANGLE"):
    _a = float(os.environ["GB_SWEEP_ANGLE"])
    json.dump(sweep_one(_a), open(os.path.join(BUILD, f"_sweep_{_a:.4f}.json"), "w"), indent=1, default=str)
else:
    import traceback
    try:
        rc = main()
    except Exception:
        traceback.print_exc(file=sys.stdout)
        rc = 2
    if rc:
        sys.exit(rc)
