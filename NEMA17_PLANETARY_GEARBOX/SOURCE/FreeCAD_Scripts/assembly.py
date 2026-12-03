"""PHASE 5 - assembly definition (FreeCAD).

assembly_items(G, base, sun_deg, motor, hardware) returns a list of dicts
    name, key, shape (positioned copy), base (unplaced shape), placement, group, color, moving
group  : 'rotating_input' (turns with the sun), 'carrier' (turns at sun/5), 'planet',
         'static', 'motor', 'hardware'.
"""
import math

import FreeCAD as App
import Part

import gb_params
import parts

V = App.Vector

COLORS = {
    "sun_gear": (0.90, 0.35, 0.10), "planet_gear": (0.15, 0.55, 0.85), "ring_gear": (0.55, 0.55, 0.60),
    "carrier": (0.95, 0.75, 0.10), "carrier_cap": (0.95, 0.80, 0.25), "planet_pin": (0.85, 0.85, 0.85),
    "planet_bushing": (0.20, 0.75, 0.35), "output_shaft": (0.80, 0.20, 0.25), "output_bushing": (0.20, 0.75, 0.35),
    "input_adapter": (0.60, 0.30, 0.75), "motor_plate": (0.30, 0.30, 0.35), "housing": (0.70, 0.72, 0.78),
    "cover": (0.45, 0.48, 0.55), "motor": (0.12, 0.12, 0.12), "hardware": (0.25, 0.25, 0.25),
}

GROUP = {"sun_gear": "rotating_input", "input_adapter": "rotating_input",
         "carrier": "carrier", "carrier_cap": "carrier", "output_shaft": "carrier", "planet_pin": "carrier",
         "planet_gear": "planet", "planet_bushing": "planet",
         "ring_gear": "static", "motor_plate": "static", "housing": "static", "cover": "static",
         "output_bushing": "static"}


def build_base_shapes(G):
    keys = ["sun_gear", "planet_gear", "ring_gear", "carrier", "carrier_cap", "planet_pin", "planet_bushing",
            "input_adapter", "output_shaft", "output_bushing", "motor_plate", "housing", "cover"]
    return {k: getattr(parts, k)(G) for k in keys}


def _rotz(deg):
    return App.Placement(V(0, 0, 0), App.Rotation(V(0, 0, 1), deg))


def assembly_items(G, base, sun_deg=0.0, motor=False, hardware=True):
    car, _ = gb_params.kinematics(G, sun_deg)
    items = []

    def add(name, key, shp, pl, group=None, moving=None):
        s = shp.copy()
        s.Placement = pl.multiply(s.Placement)
        grp = group or GROUP.get(key, "static")
        items.append(dict(name=name, key=key, shape=s, base=shp, placement=pl, group=grp,
                          color=COLORS.get(key, COLORS["hardware"]),
                          moving=(grp in ("rotating_input", "carrier", "planet")) if moving is None else moving))

    add("Sun_Gear", "sun_gear", base["sun_gear"], _rotz(sun_deg))
    add("Input_Adapter", "input_adapter", base["input_adapter"], _rotz(sun_deg))
    add("Ring_Gear", "ring_gear", base["ring_gear"], App.Placement())
    add("Planet_Carrier", "carrier", base["carrier"], _rotz(car))
    add("Carrier_Cap_Plate", "carrier_cap", base["carrier_cap"], _rotz(car))
    add("Output_Shaft", "output_shaft", base["output_shaft"], _rotz(car))
    add("Output_Shaft_Bushing", "output_bushing", base["output_bushing"], App.Placement())
    add("Motor_Mounting_Plate", "motor_plate", base["motor_plate"], App.Placement())
    add("Main_Housing", "housing", base["housing"], App.Placement())
    add("Gearbox_Cover", "cover", base["cover"], App.Placement())
    for k, pl in enumerate(parts.planet_placements(G, sun_deg)):
        add(f"Planet_Gear_{k + 1}", "planet_gear", base["planet_gear"], pl["gear"])
        add(f"Planet_Bushing_{k + 1}", "planet_bushing", base["planet_bushing"], pl["bush"])
        add(f"Planet_Pin_{k + 1}", "planet_pin", base["planet_pin"], pl["pin"])
    if hardware:
        for nm, shp in parts.hardware(G):
            add(nm, "hardware", shp, App.Placement(), group="hardware", moving=False)
        for i, (x, y) in enumerate(parts.web_screw_xy(G)):
            Z = G.Z
            csk = Part.makeCone(2.9, 1.5, 1.4, V(x, y, Z.cap0 + 0.15)).fuse(
                Part.makeCylinder(1.5, 12.0 - 1.4, V(x, y, Z.cap0 + 1.55)))
            add(f"CapScrew_M3x12_CSK_{i + 1}", "hardware", csk, _rotz(car), group="carrier", moving=True)
    if motor:
        add("NEMA17_Motor_reference", "motor", parts.nema17_dummy(G), _rotz(0), group="motor", moving=False)
        add("NEMA17_Motor_shaft", "motor", parts.nema17_shaft(G), _rotz(sun_deg), group="rotating_input", moving=True)
    return items


# intended overlaps (press fits / thread engagement) - name prefixes
INTENDED = [
    ("Planet_Pin_", "Planet_Carrier", "press fit of pin in output plate"),
    ("Planet_Bushing_", "Planet_Gear_", "press fit of bushing in planet"),
    ("Output_Shaft_Bushing", "Gearbox_Cover", "press fit of bushing in cover boss"),
    ("CapScrew_M3x12_CSK_", "Planet_Carrier", "self-tapping thread engagement in web pilot"),
    ("MotorScrew_M3x8_", "NEMA17_Motor_reference", "screw thread in motor"),
    ("NEMA17_Motor_shaft", "NEMA17_Motor_reference", "motor internal (reference geometry, not checked)"),
]


def intended(a, b):
    for p, q, why in INTENDED:
        if (a.startswith(p) and b.startswith(q)) or (b.startswith(p) and a.startswith(q)):
            if p == "Planet_Bushing_" and a[-1] != b[-1]:
                return None
            return why
    return None


EXPLODE_ORDER = ["NEMA17_Motor_reference", "NEMA17_Motor_shaft", "Nut_M3_", "Motor_Mounting_Plate", "MotorScrew_M3x8_", "Input_Adapter",
                 "Sun_Gear", "CapScrew_M3x12_CSK_", "Planet_Pin_", "Carrier_Cap_Plate", "Planet_Bushing_",
                 "Planet_Gear_", "Planet_Carrier", "Output_Shaft", "Ring_Gear", "Main_Housing",
                 "Output_Shaft_Bushing", "Gearbox_Cover", "TieBolt_M3x35_"]


def explode(items, gap=8.0, radial=None):
    """Stack groups along Z so no two groups share a Z range. Planet parts also move out radially."""
    radial = radial or {"Planet_Gear_": 14.0, "Planet_Bushing_": 14.0, "Planet_Pin_": 14.0}
    groups = []
    for pre in EXPLODE_ORDER:
        g = [it for it in items if it["name"].startswith(pre)]
        if g:
            groups.append((pre, g))
    z_top = None
    out = []
    for pre, g in groups:
        zmin = min(it["shape"].BoundBox.ZMin for it in g)
        zmax = max(it["shape"].BoundBox.ZMax for it in g)
        dz = 0.0 if z_top is None else (z_top + gap) - zmin
        if pre in ("NEMA17_Motor_reference", "NEMA17_Motor_shaft"):
            dz = 0.0
        for it in g:
            s = it["shape"].copy()
            r = radial.get(pre, 0.0)
            c = s.BoundBox.Center
            d = math.hypot(c.x, c.y)
            dx, dy = ((c.x / d * r, c.y / d * r) if d > 1e-6 and r else (0.0, 0.0))
            s.translate(V(dx, dy, dz))
            n = dict(it)
            n["shape"] = s
            n["explode_offset"] = (dx, dy, dz)
            out.append(n)
        z_top = zmax + dz
    return out


def section(items, keep_neg_y=True):
    """Cut every item with the XZ plane (removes y > 0); returns new items."""
    big = Part.makeBox(400, 200, 400, V(-200, 0, -200))
    out = []
    for it in items:
        s = it["shape"].cut(big)
        if s.Volume > 1e-6:
            n = dict(it)
            n["shape"] = s
            out.append(n)
    return out
