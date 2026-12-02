"""Generate every CAD deliverable (FCStd, STEP, STL, 3MF, DXF) and verify it."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

import params as P
import geneva as G
import parts as PT
import assembly as A
import exporters as X
from cadkit import volume, is_valid, bbox, count, make_trsf

D = {k: os.path.join(ROOT, k) for k in [
    "01_FREECAD_PROJECT", "02_INDIVIDUAL_CAD_PARTS", "03_COMPLETE_ASSEMBLY", "04_STEP_FILES",
    "05_STL_FILES", "06_3MF_FILES", "07_DXF_FILES"]}

SAFE = lambda s: s.replace(" ", "_").replace(",", "").replace("/", "-").replace("Ø", "D").replace("·", "")

# DXF section planes per part (local z) - one layer per plane
DXF_PLANES = {
    "geneva_wheel": [("WHEEL_PROFILE_Z2.5", 2.5), ("HUB_Z9", 9.0)],
    "driver_disc": [("DISC_PROFILE_Z2.5", 2.5), ("NUT_POCKETS_Z1", 1.0), ("HUB_Z-4", -4.0)],
    "locking_cam": [("CAM_PROFILE_Z1.5", 1.5), ("COUNTERBORES_Z4.5", 4.5)],
    "bearing_housing": [("OUTLINE_Z1.5", 1.5), ("BEARING_SEAT_Z7", 7.0), ("SPIGOT_Z-0.75", -0.75)],
    "bearing_retainer": [("PROFILE_Z1.5", 1.5)],
    "motor_bracket": [("MOTOR_PLATE_Z52", 52.0), ("WALLS_Z30", 30.0), ("NUT_SLOTS_Z7", 7.0)],
    "base_plate": [("PROFILE_Z3", 3.0), ("NUT_POCKETS_Z1", 1.0), ("COUNTERBORES_MORTISES_Z5.5", 5.5)],
    "upper_bridge": [("PLATE_Z58", 58.0), ("COUNTERBORES_MORTISES_Z60.5", 60.5), ("NUT_POCKETS_Z56", 56.0),
                     ("WALLS_RIBS_Z50", 50.0)],
    "calibration_coupon": [("COUPON_Z1", 1.0), ("POCKETS_Z4", 4.0), ("PEGS_Z10", 10.0)],
    "motor_coupling": [("LOWER_BORE_Z6", 6.0), ("UPPER_BORE_Z19", 19.0)],
    "shaft_collar": [("PROFILE_Z2", 2.0)],
    "inner_race_spacer": [("PROFILE_Z1.75", 1.75)],
}


def part_rows():
    rows = []
    for pid, key, name, fn, qty, mat, src, printable in PT.PART_INFO:
        rows.append(dict(pid=pid, key=key, name=name, qty=qty, mat=mat, src=src, printable=printable))
    rows.append(dict(pid="GNV-P01", key="bearing_20x8x8", name="Radial ball bearing 20.2x8x8 2Z", qty=4,
                     mat="Bearing steel", src="Purchased", printable=False))
    rows.append(dict(pid="GNV-P02", key="dc_gear_motor", name="12V DC gear motor 30rpm (JGB37-520 class)",
                     qty=1, mat="-", src="Purchased", printable=False))
    return rows


def fname(row):
    return f'{row["pid"]}_{SAFE(row["name"])}'


def build(log=print):
    report = {"parts": [], "assembly": {}, "files": []}
    for d in D.values():
        os.makedirs(d, exist_ok=True)

    def reg(path, kind):
        assert os.path.isfile(path) and os.path.getsize(path) > 0, path
        report["files"].append((os.path.relpath(path, ROOT), kind, os.path.getsize(path)))

    # ------------------------------------------------------------ individual parts
    for row in part_rows():
        key = row["key"]
        shp = A.shape_of(key)
        rgb = A.COLORS.get(key, A.FASTENER_COLOR) if key != "dc_gear_motor" else (0.12, 0.12, 0.12)
        base = fname(row)
        vol = volume(shp); bb = bbox(shp)
        info = dict(row, volume_mm3=vol, mass_g=vol * P.PLA_DENSITY if "PLA" in row["mat"] or "PETG" in row["mat"] else None,
                    bbox=[round(v, 3) for v in bb], valid=is_valid(shp), faces=count(shp, "face"),
                    solids=count(shp, "solid"))
        # STEP
        p = os.path.join(D["04_STEP_FILES"], base + ".step")
        X.write_step_part(shp, f'{row["pid"]} {row["name"]}', rgb, p)
        n, back = X.read_step(p)
        info["step_roundtrip_volume"] = volume(back)
        assert abs(volume(back) - vol) < 1e-3 * max(vol, 1.0), (p, vol, volume(back))
        reg(p, "STEP")
        # FCStd
        p = os.path.join(D["02_INDIVIDUAL_CAD_PARTS"], base + ".FCStd")
        X.write_fcstd(p, base, [dict(name=SAFE(key).title().replace("_", ""), label=f'{row["pid"]} {row["name"]}',
                                     shape=shp, trsf=None, rgb=rgb)],
                      comment=f'{P.PROJECT} - {row["pid"]} {row["name"]} - Rev {P.REVISION}. '
                              f'Generated from source/parts.py; edit params.py and re-run build_all.py.')
        nobj, fvol = X.verify_fcstd(p)
        assert nobj == 1 and abs(fvol - vol) < 1e-6 * max(vol, 1), p
        reg(p, "FCStd")
        # STL + 3MF + DXF for printable parts
        if row["printable"]:
            qty = f'_x{row["qty"]}' if row["qty"] > 1 else ""
            ps = os.path.join(D["05_STL_FILES"], base + qty + ".stl")
            X.write_stl(shp, ps)
            import trimesh
            m = trimesh.load(ps, force="mesh")
            info["stl_triangles"] = len(m.faces)
            info["stl_watertight"] = bool(m.is_watertight)
            info["stl_volume"] = float(m.volume)
            assert m.is_watertight and abs(m.volume - vol) / vol < 0.01, (ps, m.volume, vol)
            reg(ps, "STL")
            p3 = os.path.join(D["06_3MF_FILES"], base + qty + ".3mf")
            X.write_3mf(ps, p3, base)
            m3 = trimesh.load(p3, force="mesh")
            assert abs(m3.volume - vol) / vol < 0.01, p3
            info["3mf_volume"] = float(m3.volume)
            reg(p3, "3MF")
        if key in DXF_PLANES:
            pd = os.path.join(D["07_DXF_FILES"], base + ".dxf")
            layers = [(ln, 1 + i, shp, z, None) for i, (ln, z) in enumerate(DXF_PLANES[key])]
            info["dxf_entities"] = X.write_dxf(pd, layers, base)
            assert info["dxf_entities"] > 0
            import ezdxf
            ezdxf.readfile(pd)
            reg(pd, "DXF")
        report["parts"].append(info)
        log(f'  {row["pid"]:8s} {key:22s} V={vol:10.1f} mm3 valid={info["valid"]}')

    # ------------------------------------------------------------ Geneva layout DXF
    pd = os.path.join(D["07_DXF_FILES"], "GNV-000_Geneva_Kinematic_Layout.dxf")
    wheel_home = A.instances(A.HOME_THETA)
    sh = {i.key: i.shape() for i in wheel_home if i.key in ("geneva_wheel", "locking_cam", "driver_disc", "driving_pin")}
    C, R = P.CENTRE_DIST, P.CRANK_R
    extra = [("circle", (P.X_DRIVER, 0), R), ("line", (P.X_DRIVER - 60, 0), (P.X_WHEEL + 60, 0)),
             ("line", (P.X_DRIVER, -40), (P.X_DRIVER, 40)), ("line", (P.X_WHEEL, -55), (P.X_WHEEL, 55)),
             ("text", (P.X_DRIVER - 60, -70), f"C = {C:.3f}  R = {R:.3f}  pin D{P.PIN_D}  slot {P.SLOT_W}", 3.0)]
    for th in (-60.0, 60.0):
        x, y = G.pin_xy(th)
        extra.append(("line", (P.X_DRIVER, 0), (x, y)))
        extra.append(("line", (P.X_WHEEL, 0), (x, y)))
    X.write_dxf(pd, [("WHEEL_Z38.5", 5, sh["geneva_wheel"], 38.5, None),
                     ("LOCKING_CAM_Z38.5", 2, sh["locking_cam"], 38.5, None),
                     ("PIN_Z38.5", 1, sh["driving_pin"], 38.5, None),
                     ("DRIVER_DISC_Z32.5", 3, sh["driver_disc"], 32.5, None),
                     ("CONSTRUCTION", 8, None, 0, extra)], "layout")
    reg(pd, "DXF")

    # ------------------------------------------------------------ assembly STEP / FCStd
    names = {r["key"]: f'{r["pid"]} {r["name"]}' for r in part_rows()}
    names.update({"motor_body": "GNV-P02 DC gear motor body", "motor_shaft": "GNV-P02 DC gear motor output shaft",
                  "m3x20": "ISO 4762 M3x20", "m3x16": "ISO 4762 M3x16", "m3x10": "ISO 4762 M3x10",
                  "m3x8": "ISO 4762 M3x8", "m4x20": "ISO 4762 M4x20", "m3_nut": "ISO 4032 M3 nut",
                  "m4_nut": "ISO 4032 M4 nut", "m3x6_set": "ISO 4029 M3x6 set screw",
                  "rubber_foot": "Rubber bumper foot D15x6"})
    for exploded in (False, True):
        ins = A.instances(A.HOME_THETA)
        items = []
        for i in ins:
            t = i.trsf
            if exploded and any(i.explode):
                t = make_trsf(*i.explode).Multiplied(t)
            items.append((i.name, i.key, names.get(i.key, i.key), A.shape_of(i.key), t, i.color()))
        suffix = "_Exploded" if exploded else ""
        p = os.path.join(D["03_COMPLETE_ASSEMBLY"], f"GNV-000_Geneva_Mechanism_Assembly{suffix}.step")
        X.write_step_assembly(f"GNV-000 Geneva mechanism assembly{suffix.replace('_', ' ')}", items, p)
        n, back = X.read_step(p)
        tot = sum(volume(A.shape_of(k)) for (_, k, _, _, _, _) in items)
        report["assembly"]["step" + suffix] = dict(instances=len(items), volume=volume(back), expected=tot)
        assert abs(volume(back) - tot) / tot < 1e-3, (volume(back), tot)
        reg(p, "STEP")
        if not exploded:
            import shutil
            q = os.path.join(D["04_STEP_FILES"], os.path.basename(p))
            shutil.copyfile(p, q); reg(q, "STEP")
        # FCStd (assembly + master project)
        objs, groups = _fc_objects(ins, names, exploded)
        targets = [os.path.join(D["03_COMPLETE_ASSEMBLY"], f"GNV-000_Geneva_Mechanism_Assembly{suffix}.FCStd")]
        if not exploded:
            targets.append(os.path.join(D["01_FREECAD_PROJECT"], "GENEVA_MECHANISM_V1.FCStd"))
        for k, tp in enumerate(targets):
            o2, g2 = list(objs), list(groups)
            if k == 1:   # master project also carries the calibration coupon
                o2.append(dict(name="CalibrationCoupon", label="GNV-015 Print-fit calibration test piece",
                               shape=A.shape_of("calibration_coupon"), trsf=make_trsf(0, -140, 0),
                               rgb=(0.9, 0.9, 0.3)))
                g2.append(("Manufacturing_aids", "Manufacturing aids", ["CalibrationCoupon"]))
            X.write_fcstd(tp, "GENEVA_MECHANISM_V1" + suffix, o2, g2,
                          comment=f"{P.PROJECT} Rev {P.REVISION}. Units mm. Home pose: driver at mid-dwell "
                                  f"(theta = 180 deg). C = {C:.3f} mm, R = {R:.3f} mm. Generated by build_all.py.")
            nobj, fvol = X.verify_fcstd(tp)
            report["assembly"][os.path.basename(tp)] = dict(objects=nobj, volume=fvol)
            reg(tp, "FCStd")
    with open(os.path.join(D["01_FREECAD_PROJECT"], "design_parameters.json"), "w") as f:
        json.dump(P.as_dict(), f, indent=2, default=str)
    return report


GROUP_OF = {
    "base_plate": "Frame", "upper_bridge": "Frame", "rubber_foot": "Frame", "motor_bracket": "Frame",
    "bearing_housing": "Bearing_stations", "bearing_retainer": "Bearing_stations", "bearing_20x8x8": "Bearing_stations",
    "motor_body": "Drive_motor", "motor_shaft": "Drive_motor",
}


def _fc_objects(ins, names, exploded):
    objs, groups = [], {}
    used = set()
    for i in ins:
        base = "".join(ch for ch in i.name.title() if ch.isalnum())
        nm, k = base, 1
        while nm in used:
            k += 1; nm = f"{base}{k:03d}"
        used.add(nm)
        t = i.trsf
        if exploded and any(i.explode):
            t = make_trsf(*i.explode).Multiplied(t)
        objs.append(dict(name=nm, label=i.name if not i.part_id else f"{i.part_id} {i.name}",
                         shape=A.shape_of(i.key), trsf=t, rgb=i.color()))
        if i.key in GROUP_OF:
            g = GROUP_OF[i.key]
        elif i.key.startswith(("m3", "m4")):
            g = "Fasteners"
        elif i.group == "driver":
            g = "Input_driver_group"
        elif i.group == "wheel":
            g = "Output_wheel_group"
        else:
            g = "Frame"
        groups.setdefault(g, []).append(nm)
    labels = {"Frame": "Frame", "Bearing_stations": "Bearing stations", "Drive_motor": "Drive motor (purchased)",
              "Fasteners": "Fasteners", "Input_driver_group": "Input shaft / driver group",
              "Output_wheel_group": "Output shaft / Geneva wheel group"}
    return objs, [(g, labels[g], m) for g, m in groups.items()]


if __name__ == "__main__":
    r = build()
    with open(os.path.join(HERE, "..", "..", "14_VALIDATION_REPORT", "cad_build_log.json"), "w") as f:
        json.dump(r, f, indent=1, default=str)
    print(len(r["files"]), "files written and verified")
