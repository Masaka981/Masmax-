"""DragonDog release export: every part and assembly in the usual exchange formats, named by part number.

    python3 release.py          (about 5-10 min; build.py calls export_all() at its end as well)

Output (out/):
  step/      DD-xxx-yy_<name>.step   one per printed part, in assembly coordinates (CAD exchange, editable B-rep)
  stl/       DD-xxx-yy_<name>.stl    one per printed part, print orientation, 0.02 mm chord (slicers)
  3mf/       DD-xxx-yy_<name>.3mf    same as the STL, 3MF container with units (PrusaSlicer, Bambu Studio, Cura)
  assembly/  DragonDog_HOME.step     full robot at HOME, coloured, every component named by part number
             DragonDog_HOME.glb      same, glTF binary (web / Blender / Windows 3D viewer, AR)
             DragonDog_HOME.wrl      same, VRML (legacy viewers)
             DragonDog_HOME.igs      same geometry, IGES (older CAD systems)
             DragonDog_HOME.stl      whole robot as one mesh (quick look)
             DragonDog_EXPLODED.step / .glb   exploded robot (sub-assemblies pulled apart)
             SUB_body.step, SUB_leg_FL.step, SUB_head.step, SUB_tail.step   sub-assemblies
  BOM.csv, BOM.md                    part numbers, descriptions, quantities, mass, files
"""
import csv
import os
import shutil
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import params as P  # noqa: E402
import parts  # noqa: E402
import legs  # noqa: E402
import kinematics as K  # noqa: E402
import head_tail as H  # noqa: E402
import tail as T  # noqa: E402
import partnumbers as PN  # noqa: E402
import exploded as EX  # noqa: E402
import wiring as W  # noqa: E402

OUT = os.path.join(HERE, "out")
HEAVY = ("DragonDog_EXPLODED.step", "DragonDog_HOME.igs", "DragonDog_HOME.wrl", "DragonDog_HOME.stl", "SUB_body.step")
PLA = 1.24e-3

# colours (linear RGB 0..1)
CARROT = (0.93, 0.57, 0.13)          # body, head, tail printed parts
CARROT_LT = (0.96, 0.66, 0.28)       # head / tail segments (slightly lighter)
SPINE = (0.30, 0.17, 0.08)           # dorsal ridge, dark brown
LEG_GREY = (0.33, 0.35, 0.37)        # leg printed parts
DARK = (0.08, 0.08, 0.09)            # servos, horns, feet
METAL = (0.74, 0.75, 0.78)
BRASS = (0.80, 0.60, 0.28)
CABLE = (0.10, 0.35, 0.90)           # stage 6: tail cables (blue, so the routing reads in every view)
PTFE = (0.97, 0.97, 0.95)            # PTFE liners / eyelet


LEAD = (0.98, 0.80, 0.08)            # stage 7: servo leads / harness (yellow)
BATT = (0.12, 0.30, 0.62)            # battery pack
PCB_GREEN = (0.05, 0.45, 0.20)


def colour_of(key):
    n = key.lower()
    if "lettering" in n:                 # stage 9: raised MAS MAX letters, drawn dark (printed in station colour)
        return DARK
    if "harness" in n:
        return LEAD
    if "battery" in n:
        return BATT
    if "hc05" in n:
        return PCB_GREEN
    if "dc_jack" in n:
        return DARK
    if "cable" in n:
        return CABLE
    if "liner" in n or "eyelet" in n:
        return PTFE
    if "servo" in n or "horn" in n or "foot" in n:
        return DARK
    if any(s in n for s in ("608", "bolt", "nut", "nyloc", "washer", "pin_", "screw")):
        return METAL
    if any(s in n for s in ("sleeve", "bush")):
        return BRASS
    if "ridge" in n:
        return SPINE
    if n.startswith(("head_", "tail_", "neck_", "yaw_", "tdrv_")) or "head_l" in n or "head_r" in n:
        return CARROT_LT
    if any(s in n for s in ("station", "cap", "tray", "cover", "clamp", "rump", "shelf", "cassette", "drum")):
        return CARROT
    return LEG_GREY


def S(w):
    return w.val() if isinstance(w, cq.Workplane) else w


def corner(s, sx, sy):
    if sy < 0:
        s = s.mirror("XZ")
    if sx < 0:
        s = s.mirror("YZ")
    return s


def place(s, sx, sy):
    if sx < 0:
        s = s.translate(cq.Vector(-2 * P.X_H, 0, 0))
    if sy < 0:
        s = s.mirror("XZ")
    return s


def build_model():
    """Minimal model (no checks): parts, body dict, leg groups, head, tail. Same construction as build.py."""
    B = {"station_F": S(legs.abd_station(False)), "station_R": S(legs.abd_station(True)),
         "cap_F": S(legs.abd_cap(False)), "cap_R": S(legs.abd_cap(True)), "tray": S(parts.tray()),
         "cover": S(parts.top_cover()), "ridge": S(parts.dorsal_ridge()), "pcb_clamp": S(parts.pcb_clamp()),
         "rump": S(parts.rump_fairing()), "shelf": S(parts.elec_shelf())}
    cx = P.PCB_X0 + P.PCB_L / 2
    body = {"F_station": B["station_F"], "R_station": corner(B["station_R"], -1, 1), "F_cap": B["cap_F"],
            "R_cap": corner(B["cap_R"], -1, 1), "tray": B["tray"], "cover": B["cover"], "ridge": B["ridge"],
            "rump": B["rump"], "shelf": B["shelf"], "pcb_clamp_R": B["pcb_clamp"],
            "pcb_clamp_F": B["pcb_clamp"].mirror("YZ", basePointVector=(cx, 0, 0))}
    body.update(W.body_extras())                                      # stage 7
    G0 = {1: legs.leg_groups(False), -1: legs.leg_groups(True)}
    return dict(B=B, body=body, G0=G0, HG=H.head_groups(), TL=T.tail_groups(), DRIVE=T.drive_parts())


def print_parts(m):
    """print-file key -> (shape in assembly coordinates, rot X, rot Y for printing, quantity)."""
    B, GF, GR, HG, TL, DRIVE = m["B"], m["G0"][1], m["G0"][-1], m["HG"], m["TL"], m["DRIVE"]
    pp = {
        "abd_station_cap_front": (B["cap_F"], 180, 0, 1),
        "abd_station_cap_rear": (B["cap_R"], 180, 0, 1),
        "abd_coupler_x4": (S(parts.coupler()), 90, 0, 4),
        "abd_spacer_x4": (S(parts.spacer()), 90, 0, 4),
        "abd_ear_bar_x8": (GF["BODY"]["abd_ear_bar_lo"], 0, 90, 8),
        "shoulder_pod_FL": (GF["BRACKET"]["bracket"], 0, 0, 1),
        "shoulder_pod_FR": (GF["BRACKET"]["bracket"].mirror("XZ"), 0, 0, 1),
        "shoulder_pod_RL": (GR["BRACKET"]["bracket"], 0, 0, 1),
        "shoulder_pod_RR": (GR["BRACKET"]["bracket"].mirror("XZ"), 0, 0, 1),
        "hip_lead_key_x4": (GF["BRACKET"]["hip_lead_key"], 0, 90, 4),
        "hip_cheek_L_x2": (GF["BRACKET"]["hip_cheek"], -90, 0, 2),
        "hip_cheek_R_x2": (GF["BRACKET"]["hip_cheek"].mirror("XZ"), 90, 0, 2),
        "thigh_L_x2": (GF["THIGH"]["thigh"], -90, 0, 2),
        "thigh_R_x2": (GF["THIGH"]["thigh"].mirror("XZ"), 90, 0, 2),
        "shank_L_x2": (GF["SHANK"]["shank"], -90, 0, 2),
        "shank_R_x2": (GF["SHANK"]["shank"].mirror("XZ"), 90, 0, 2),
        "knee_crank_L_x2": (GF["CRANK"]["crank"], 90, 0, 2),
        "knee_crank_R_x2": (GF["CRANK"]["crank"].mirror("XZ"), -90, 0, 2),
        "knee_link_x4": (GF["LINK"]["link"], 90, 0, 4),
        "elec_shelf": (B["shelf"], 0, 0, 1),
        "dorsal_ridge": (B["ridge"], 90, 0, 1),
        "rump_fairing": (B["rump"], 0, -90, 1),                  # stage 8: stands on its closed tail end
        "pcb_clamp_x2": (B["pcb_clamp"], 0, 0, 2),
        "COUPON_print_first": (S(parts.coupon()[0]), 0, 0, 1),
        "neck_mount": (HG["NECK"]["neck_mount"], 0, 0, 1),
        "yaw_yoke": (HG["YAW"]["yaw_yoke"], 0, 0, 1),
        "head_L": (HG["HEAD"]["head_L"], 90, 0, 1),
        "head_R": (HG["HEAD"]["head_R"], -90, 0, 1),
        "tail_mount": (TL["mount"], 0, -90, 1),
        "tail_cassette": (DRIVE["tail_cassette"], 0, 0, 1),
        "tail_drum_UD": (DRIVE["tail_drum_UD"], 180, 0, 1),     # stage 8: the two drums differ (anchor angles)
        "tail_drum_LR": (DRIVE["tail_drum_LR"], 180, 0, 1),
    }
    # stage 8: split parts (every print < 3 h): station = end plate (on its tray face) + 2 halves (bottom down);
    # tray = 3 pieces (bottom down); cover = 2 halves standing on the seam face (no dome support)
    sb = parts.split_box
    for tag, st in (("front", B["station_F"]), ("rear", B["station_R"])):
        pp[f"abd_station_{tag}_plate"] = (sb(st, x1=legs.XP_ST), 0, -90, 1)
        pp[f"abd_station_{tag}_half_L"] = (sb(st, x0=legs.XP_ST, y0=0.0), 0, 0, 1)
        pp[f"abd_station_{tag}_half_R"] = (sb(st, x0=legs.XP_ST, y1=0.0), 0, 0, 1)
    ts = parts.TRAY_SEAM
    pp["tray_rear"] = (sb(B["tray"], x1=-ts), 0, 0, 1)
    pp["tray_mid"] = (sb(B["tray"], x0=-ts, x1=ts), 0, 0, 1)
    pp["tray_front"] = (sb(B["tray"], x0=ts), 0, 0, 1)
    pp["top_cover_rear"] = (sb(B["cover"], x1=0.0), 0, 90, 1)
    pp["top_cover_front"] = (sb(B["cover"], x0=0.0), 0, -90, 1)
    for i in range(1, P.TAIL_N + 1):
        pp[f"tail_seg{i:02d}{'_spade' if i == P.TAIL_N else ''}"] = (TL[f"seg{i}"], 0, 90, 1)
    return pp


def orient(s, rx=0.0, ry=0.0):
    if rx:
        s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), rx)
    if ry:
        s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), ry)
    b = s.BoundingBox()
    return s.translate(cq.Vector(-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


# ------------------------------------------------------------------ assemblies
def robot_home(m, t=None):
    t = t or P.HOME
    a = dict(m["body"])
    for name in K.LEGS:
        sx, sy = K.LEGS[name]
        for g, d in legs.pose_leg(m["G0"][sx], *t).items():
            for k, v in d.items():
                a[f"{name}_{k}"] = place(v, sx, sy)
    if t == P.HOME:                                                   # stage 7: service loops (modelled at HOME)
        for name, c in W.loops_home().items():
            a[f"{name}_harness_loops"] = c
    for g, d in H.pose_head(m["HG"], 0, 0).items():
        for k, v in d.items():
            a[f"{g}_{k}"] = v
    for k, v in T.pose_tail(m["TL"], [0.0] * P.TAIL_N, 0.0).items():
        a["TAIL_" + k[5:]] = v
    for k, v in m["DRIVE"].items():
        a["TDRV_" + k[5:]] = v
    for k, v in T.cables().items():
        a["TDRV_" + k[5:]] = v
    return a


def robot_exploded(m):
    a = {}
    for k, v in EX.body(m["body"]).items():
        a[k] = v
    for name in K.LEGS:
        sx, sy = K.LEGS[name]
        off = cq.Vector(*EX.leg_off(name))
        for k, v in legs_exploded_compact(m, sx).items():
            a[f"{name}_{k}"] = place(v, sx, sy).translate(off)
    for k, v in EX.head(m["HG"]).items():
        a[f"HEAD_{k}"] = v.translate(cq.Vector(*EX.SUB_OFF["HEAD"]))
    for k, v in EX.tail(m["TL"], m["DRIVE"]).items():
        a[f"TAIL_{k}"] = v.translate(cq.Vector(*EX.SUB_OFF["TAIL"]))
    return a


def legs_exploded_compact(m, sx):
    """Leg at HOME with its groups separated a little (for the whole-robot exploded view)."""
    posed = legs.pose_leg(m["G0"][sx], *P.HOME)
    off = {"BODY": (0, 0, 0), "BRACKET": (0, 20, 0), "THIGH": (0, 45, 0), "SHANK": (0, 65, 0), "CRANK": (0, 55, 0),
           "LINK": (0, 75, 0)}
    return {k: v.translate(cq.Vector(*off[g])) for g, d in posed.items() for k, v in d.items()}


def pn_label(key):
    leg = key[:2] if key[:3] in ("FL_", "FR_", "RL_", "RR_") else None
    pn = PN.pn_of(key, leg)
    return f"{pn}_{key}" if pn else key


def assembly(shapes, name):
    A = cq.Assembly(name=name)
    for k, s in shapes.items():
        A.add(cq.Workplane().add(s), name=pn_label(k), color=cq.Color(*colour_of(k)))
    return A


def write_iges(shapes, path):
    from OCP.IGESControl import IGESControl_Writer
    w = IGESControl_Writer("MM", 1)
    for s in shapes:
        w.AddShape(s.wrapped)
    w.ComputeModel()
    w.Write(path)


def _clean(d):
    p = os.path.join(OUT, d)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)
    return p


def export_all(m, verbose=True):
    say = print if verbose else (lambda *a: None)
    d_step, d_stl, d_3mf, d_asm = (_clean(x) for x in ("step", "stl", "3mf", "assembly"))
    with open(os.path.join(d_asm, ".gitignore"), "w") as f:      # large, regenerable: shipped as an archive instead
        f.write("# Large regenerable assembly exports (python3 release.py); delivered as a download archive.\n"
                + "\n".join(HEAVY) + "\n")
    pp = print_parts(m)
    bom = []
    for key, (s, rx, ry, q) in pp.items():
        pn, desc, sub = PN.PRINTED[key]
        stem = PN.file_stem(key)
        o = orient(s, rx, ry)
        bb = o.BoundingBox()
        cq.exporters.export(cq.Workplane().add(s), os.path.join(d_step, stem + ".step"))
        cq.exporters.export(cq.Workplane().add(o), os.path.join(d_stl, stem + ".stl"), tolerance=0.02,
                            angularTolerance=0.1)
        cq.exporters.export(cq.Workplane().add(o), os.path.join(d_3mf, stem + ".3mf"),
                            exportType=cq.exporters.ExportTypes.THREEMF, tolerance=0.02, angularTolerance=0.1)
        bom.append([pn, desc, sub, "printed (PLA)", q, f"{s.Volume() * PLA:.1f}",
                    f"{bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f}", stem])
    say("parts exported:", len(pp))
    for pn, (desc, q, where) in PN.BOUGHT.items():
        bom.append([pn, desc, "BOUGHT", "purchased", q, "", "", where])
    with open(os.path.join(OUT, "BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part_no", "description", "sub_assembly", "type", "qty", "mass_g_solid_each",
                    "print_size_mm", "file_stem_or_use"])
        w.writerows(bom)
    with open(os.path.join(OUT, "BOM.md"), "w") as f:
        f.write("# DragonDog bill of materials (generated by release.py)\n\n"
                "Printed parts: files `out/step/<stem>.step`, `out/stl/<stem>.stl`, `out/3mf/<stem>.3mf`.\n\n"
                "| Part no. | Description | Sub-assembly | Type | Qty | g each (solid) | Print size (mm) | File stem / use |\n"
                "|---|---|---|---|---|---|---|---|\n")
        for r in bom:
            f.write("| " + " | ".join(str(x) for x in r) + " |\n")

    home = robot_home(m)
    assembly(home, "DragonDog_HOME").save(os.path.join(d_asm, "DragonDog_HOME.step"))
    assembly(home, "DragonDog_HOME").save(os.path.join(d_asm, "DragonDog_HOME.glb"), "GLTF", tolerance=0.05,
                                          angularTolerance=0.2)
    assembly(home, "DragonDog_HOME").save(os.path.join(d_asm, "DragonDog_HOME.wrl"), "VRML", tolerance=0.1,
                                          angularTolerance=0.2)
    write_iges(list(home.values()), os.path.join(d_asm, "DragonDog_HOME.igs"))
    cq.exporters.export(cq.Workplane().add(cq.Compound.makeCompound(list(home.values()))),
                        os.path.join(d_asm, "DragonDog_HOME.stl"), tolerance=0.05, angularTolerance=0.2)
    say("HOME assembly exported")
    exp = robot_exploded(m)
    assembly(exp, "DragonDog_EXPLODED").save(os.path.join(d_asm, "DragonDog_EXPLODED.step"))
    assembly(exp, "DragonDog_EXPLODED").save(os.path.join(d_asm, "DragonDog_EXPLODED.glb"), "GLTF", tolerance=0.05,
                                             angularTolerance=0.2)
    subs = {"SUB_body": dict(m["body"]),
            "SUB_leg_FL": {k: v for k, v in home.items() if k.startswith("FL_")},
            "SUB_head": {k: v for k, v in home.items() if k.startswith(("NECK_", "YAW_", "HEAD_"))},
            "SUB_tail": {k: v for k, v in home.items() if k.startswith(("TAIL_", "TDRV_"))}}
    for n, sh in subs.items():
        assembly(sh, n).save(os.path.join(d_asm, n + ".step"))
    say("exploded + sub-assemblies exported")
    return bom


if __name__ == "__main__":
    print("building model ...")
    M = build_model()
    export_all(M)
    print("release done")
