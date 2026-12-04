"""Step-by-step assembly illustrations for the Assembly Manual (OpenSCAD, from the exported assembly meshes).

python3 render_assembly_steps.py [step_name ...]  -> SOURCE/build/img/asm_*.png

Each step shows parts that are already installed in light grey and the parts added in that step in
their own colour, displaced along the direction in which they are inserted. A thin line marks the
insertion path of every displaced part. Sub-assemblies that are built upside down are shown upside down.
"""
import json
import os
import sys

from render import IMG, BUILD, render

M = {m["name"]: m for m in json.load(open(os.path.join(BUILD, "render", "motor", "meta.json")))}
GREY = (0.80, 0.81, 0.83)
HILITE = (0.86, 0.20, 0.47)    # new hardware and pins
NEW_GREY_PART = (0.30, 0.62, 0.70)  # new housing / cover / motor plate / ring
HARDWARE = ("Planet_Pin_", "CapScrew_", "MotorScrew_", "Nut_", "TieBolt_")

PLANET = ("Planet_Gear_", "Planet_Bushing_")
CARRIER = ("Planet_Carrier", "Carrier_Cap_Plate", "Planet_Pin_", "CapScrew_M3x12_CSK_", "Output_Shaft") + PLANET
HOUSING_SUB = CARRIER + ("Main_Housing", "Ring_Gear")
MOTOR = ("NEMA17_Motor_reference", "NEMA17_Motor_shaft")


def names(prefixes, exclude=()):
    out = [n for n in M if any(n == p or n.startswith(p) for p in prefixes)]
    return [n for n in out if not any(n == e or n.startswith(e) for e in exclude)]


def scene(old, new, flip=False, alpha=None, extra="", natural=False):
    """old: names drawn grey; new: {name: (dx,dy,dz)} drawn in colour, displaced (world frame after flip)."""
    alpha = alpha or {}
    L = []
    fl = "rotate([180,0,0]) " if flip else ""
    for n in old:
        a = alpha.get(n, 1.0)
        L.append(f'{fl}color([{GREY[0]},{GREY[1]},{GREY[2]},{a}]) import("{M[n]["file"]}", convexity=10);')
    for n, (dx, dy, dz) in new.items():
        r, g, b = M[n]["color"][:3]
        if not natural and max(r, g, b) - min(r, g, b) < 0.15:  # grey part: highlight it as "new"
            r, g, b = HILITE if n.startswith(HARDWARE) else NEW_GREY_PART
        a = alpha.get(n, 1.0)
        L.append(f'translate([{dx},{dy},{dz}]) {fl}color([{r},{g},{b},{a}]) import("{M[n]["file"]}", convexity=10);')
    return "\n".join(L) + extra


def path(x, y, z0, z1, r=0.25):
    """thin dark rod = insertion path"""
    lo, hi = min(z0, z1), max(z0, z1)
    return f'\ncolor([0.15,0.15,0.15]) translate([{x},{y},{lo}]) cylinder(r={r}, h={hi - lo}, $fn=8);'


def xy(n):
    """centre of a part from its mesh bounding box (only used to place the insertion path)."""
    import trimesh
    b = trimesh.load(M[n]["file"]).bounds
    return (b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2


def zspan(n, flip=False):
    import trimesh
    b = trimesh.load(M[n]["file"]).bounds
    z0, z1 = b[0][2], b[1][2]
    return (-z1, -z0) if flip else (z0, z1)


def paths_for(new, flip=False, only=None):
    s = ""
    seen = set()
    for n, (dx, dy, dz) in new.items():
        if abs(dz) < 1e-6 or (only is not None and n not in only):
            continue
        x, y = xy(n)
        key = (round(x), round(y))
        if key in seen:
            continue
        seen.add(key)
        if flip:
            y = -y
        z0, z1 = zspan(n, flip)
        if dz > 0:
            s += path(x + dx, y + dy, z1, z0 + dz)
        else:
            s += path(x + dx, y + dy, z0, z1 + dz)
    return s


def step(name, old, new, cam, flip=False, alpha=None, size=(1400, 1050), paths=None, natural=False):
    txt = scene(old, new, flip, alpha, extra=paths_for(new, flip, paths), natural=natural)
    out = render(txt, os.path.join(IMG, f"asm_{name}.png"), cam, size)
    print("rendered", out)


def jobs():
    pl1 = ["Planet_Gear_1", "Planet_Bushing_1"]
    carrier_flip_all = names(CARRIER, exclude=("Output_Shaft",))
    J = {}
    # A planet + bushing (planet 1 only, close-up)
    J["A_planet_bushing"] = dict(old=["Planet_Gear_1"], new={"Planet_Bushing_1": (0, 0, 22)},
                                 cam="22.5,0,22,55,0,25,120")
    # B carrier sub-assembly - built upside down (output face on the bench)
    J["B1_planets_in_carrier"] = dict(old=["Planet_Carrier"], new={n: (0, 0, 28) for n in names(PLANET)},
                                      cam="0,0,-5,55,0,25,230", flip=True, paths=names(("Planet_Gear_",)))
    J["B2_cap"] = dict(old=["Planet_Carrier"] + names(PLANET), new={"Carrier_Cap_Plate": (0, 0, 24)},
                       cam="0,0,-5,55,0,25,230", flip=True)
    J["B3_pins"] = dict(old=["Planet_Carrier", "Carrier_Cap_Plate"] + names(PLANET),
                        new={n: (0, 0, 34) for n in names(("Planet_Pin_",))}, cam="0,0,0,55,0,25,240", flip=True)
    J["B4_cap_screws"] = dict(old=["Planet_Carrier", "Carrier_Cap_Plate"] + names(PLANET + ("Planet_Pin_",)),
                              new={n: (0, 0, 28) for n in names(("CapScrew_M3x12_CSK_",))},
                              cam="0,0,0,55,0,25,240", flip=True)
    # C housing sub-assembly - housing cover end down (= upside down)
    hous_alpha = {"Main_Housing": 0.35}
    J["C1_carrier_into_housing"] = dict(old=["Main_Housing"], new={n: (0, 0, 55) for n in carrier_flip_all},
                                        cam="0,0,5,60,0,25,330", flip=True, alpha=hous_alpha,
                                        paths=["Planet_Carrier"])
    J["C2_ring_into_housing"] = dict(old=["Main_Housing"] + carrier_flip_all, new={"Ring_Gear": (0, 0, 40)},
                                     cam="0,0,5,60,0,25,330", flip=True, alpha=hous_alpha)
    # D motor side - normal orientation (motor at the bottom)
    J["D1_adapter"] = dict(old=names(MOTOR), new={"Input_Adapter": (0, 0, 30)}, cam="0,0,12,65,0,25,260")
    J["D2_nuts"] = dict(old=["Motor_Mounting_Plate"], new={n: (0, 0, -18) for n in names(("Nut_M3_",))},
                        cam="0,0,0,120,0,25,230")
    J["D3_motor_plate"] = dict(old=names(MOTOR) + ["Input_Adapter"],
                               new={**{"Motor_Mounting_Plate": (0, 0, 25)}, **{n: (0, 0, 25) for n in names(("Nut_M3_",))},
                                    **{n: (0, 0, 55) for n in names(("MotorScrew_M3x8_",))}},
                               cam="0,0,5,62,0,25,280", paths=["Motor_Mounting_Plate"] + names(("MotorScrew_M3x8_",)))
    J["D4_sun"] = dict(old=names(MOTOR + ("Input_Adapter", "Motor_Mounting_Plate", "Nut_M3_", "MotorScrew_M3x8_")),
                       new={"Sun_Gear": (0, 0, 30)}, cam="0,0,5,62,0,25,260")
    # E final assembly
    base_motor = names(MOTOR + ("Input_Adapter", "Motor_Mounting_Plate", "Nut_M3_", "MotorScrew_M3x8_", "Sun_Gear"))
    J["E1_housing_onto_plate"] = dict(old=base_motor, new={n: (0, 0, 50) for n in names(HOUSING_SUB, exclude=("Output_Shaft",))},
                                      cam="0,0,25,65,0,25,380", alpha={"Main_Housing": 0.45},
                                      paths=["Main_Housing"])
    J["E2_output_shaft"] = dict(old=base_motor + names(HOUSING_SUB, exclude=("Output_Shaft",)),
                                new={"Output_Shaft": (0, 0, 40)}, cam="0,0,30,62,0,25,330")
    J["E3_output_bushing"] = dict(old=["Gearbox_Cover"], new={"Output_Shaft_Bushing": (0, 0, -25)},
                                  cam="0,0,25,118,0,25,200")
    J["E4_cover_and_bolts"] = dict(old=base_motor + names(HOUSING_SUB),
                                   new={**{"Gearbox_Cover": (0, 0, 35), "Output_Shaft_Bushing": (0, 0, 35)},
                                        **{n: (0, 0, 70) for n in names(("TieBolt_M3x35_",))}},
                                   cam="0,0,40,65,0,25,470", paths=["Gearbox_Cover"] + names(("TieBolt_M3x35_",)))
    J["E5_complete"] = dict(old=[], new={n: (0, 0, 0) for n in M}, cam="0,0,15,68,0,25,300", natural=True)
    return J


if __name__ == "__main__":
    sel = sys.argv[1:]
    for k, v in jobs().items():
        if sel and k not in sel:
            continue
        step(k, **v)
