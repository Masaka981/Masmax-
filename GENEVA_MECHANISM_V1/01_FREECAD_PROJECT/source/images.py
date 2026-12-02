"""Rendered images used by the drawings and documents."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
IMG = os.path.join(ROOT, "11_ENGINEERING_REPORT", "figures")

from PIL import Image
import params as P
import parts as PT
import assembly as A
import render as RN
from cadkit import make_trsf

MECH_KEYS = {"geneva_wheel", "driver_disc", "driving_pin", "locking_cam", "input_shaft", "output_shaft",
             "bearing_housing", "bearing_retainer", "bearing_20x8x8", "base_plate",
             "m3x10", "m3x6_set", "m3_nut", "m3x20"}

STEP_OF = [  # (step, predicate on instance)
    (1, lambda i: i.key in ("base_plate", "rubber_foot") or (i.key == "m3_nut" and "lower" in i.name)),
    (2, lambda i: ("lower" in i.name) and i.key in ("bearing_housing", "bearing_20x8x8", "bearing_retainer", "m3x20")),
    (3, lambda i: i.group == "driver" and i.key in ("input_shaft", "driver_disc", "driving_pin", "locking_cam", "m3x10")
     or (i.key in ("m3_nut", "m3x6_set") and ("cam" in i.name or "driver hub" in i.name))),
    (4, lambda i: i.group == "wheel" and i.key in ("output_shaft", "geneva_wheel") or ("wheel hub" in i.name)),
    (5, lambda i: i.key == "upper_bridge" or "bridge" in i.name or ("upper" in i.name and "coupling" not in i.name and i.key in
                                                                     ("bearing_housing", "bearing_20x8x8", "bearing_retainer", "m3x20", "m3_nut"))),
    (6, lambda i: i.key in ("inner_race_spacer", "shaft_collar") or "collar" in i.name),
    (7, lambda i: i.key == "motor_coupling" or "coupling" in i.name),
    (8, lambda i: True),
]


def step_of(inst):
    for s, pred in STEP_OF:
        if pred(inst):
            return s
    return 8


def items_for(theta=A.HOME_THETA, exploded=False, keys=None, hide_static_top=False):
    out = []
    for i in A.instances(theta):
        if keys is not None and i.key not in keys:
            continue
        if keys is MECH_KEYS and ("upper" in i.name.lower() or "bridge" in i.name or "bracket" in i.name
                                  or "collar" in i.name or "coupling" in i.name):
            continue
        t = i.trsf
        if exploded and any(i.explode):
            t = make_trsf(*i.explode).Multiplied(t)
        out.append((i.key, t, i.color(), i.part_id or i.name))
    return out


def build(log=print):
    os.makedirs(IMG, exist_ok=True)
    res = {}
    lab = {pid: pid.replace("GNV-", "") for pid, *_ in PT.PART_INFO if pid not in ("GNV-015",)}
    lab.update({"GNV-P01": "P01", "GNV-P02": "P02"})
    p = os.path.join(IMG, "assembly_iso.png")
    RN.render(items_for(), p, size=(1800, 1300)); res["assembly_iso"] = p
    p = os.path.join(IMG, "assembly_labeled.png")
    RN.render(items_for(), p, size=(1800, 1300), labels={k: v for k, v in lab.items() if k not in ("GNV-003", "GNV-004", "GNV-014", "GNV-002")}); res["assembly_labeled"] = p
    p = os.path.join(IMG, "assembly_front_left.png")
    RN.render(items_for(), p, size=(1800, 1300), azim=-125, elev=22); res["assembly_front_left"] = p
    p = os.path.join(IMG, "exploded_labeled.png")
    RN.render(items_for(exploded=True), p, size=(1500, 1900), azim=-50, elev=18, labels=lab, maxlen=8.0); res["exploded_labeled"] = p
    p = os.path.join(IMG, "exploded_iso.png")
    RN.render(items_for(exploded=True), p, size=(1500, 1900), azim=-50, elev=18, maxlen=8.0); res["exploded_iso"] = p
    # mechanism only, several positions -> strip
    tiles = []
    ext = None
    for th, t in ((-180.0, "Dwell (locked)"), (-60.0, "Pin entry"), (-30.0, "Indexing"), (0.0, "Mid-index"), (60.0, "Pin exit")):
        q = os.path.join(IMG, f"mech_{int(th):+04d}.png")
        _, e = RN.render(items_for(th, keys=MECH_KEYS), q, size=(900, 700), azim=-70, elev=48,
                         title=f"θ = {th:+.0f}°  {t}", extent=ext)
        ext = ext or e
        tiles.append(Image.open(q))
    W = sum(t.width for t in tiles); H = max(t.height for t in tiles)
    strip = Image.new("RGB", (W, H), "white")
    x = 0
    for t in tiles:
        strip.paste(t, (x, 0)); x += t.width
    p = os.path.join(IMG, "mechanism_iso.png"); strip.save(p); res["mechanism_iso"] = p
    res["motion_sequence"] = os.path.join(ROOT, "14_VALIDATION_REPORT", "figures", "motion_sequence.png")
    # assembly steps
    ins = A.instances(A.HOME_THETA)
    steps = {}
    for i in ins:
        steps.setdefault(step_of(i), []).append(i)
    ext = None
    for s in range(1, 9):
        items, hi = [], set()
        for i in ins:
            si = step_of(i)
            if si <= s:
                tag = f"{i.name}#{id(i)}"
                items.append((i.key, i.trsf, i.color(), tag))
                if si == s:
                    hi.add(tag)
        q = os.path.join(IMG, f"assembly_step_{s}.png")
        _, e = RN.render(items, q, size=(1400, 1000), highlight=hi, extent=ext)
        ext = ext or None
        res[f"step_{s}"] = q
    # parts in print orientation
    orient = print_orientations()
    for pid, key, name, fn, qty, mat, src, printable in PT.PART_INFO:
        if not printable:
            continue
        q = os.path.join(IMG, f"print_{key}.png")
        RN.render([(key, orient[key], A.COLORS.get(key, (0.6, 0.6, 0.65)), key)], q, size=(700, 520), azim=-60, elev=25)
        res[f"print_{key}"] = q
    log(f"  {len(res)} images")
    return res


def print_orientations():
    """Transform from part local frame to the recommended print orientation (bed = z 0)."""
    flip = make_trsf(rx_deg=180.0)
    o = {k: make_trsf() for k in [r[1] for r in PT.PART_INFO]}
    for k in ("bearing_housing", "motor_bracket", "upper_bridge", "driver_disc"):
        o[k] = flip
    return o


if __name__ == "__main__":
    build()
