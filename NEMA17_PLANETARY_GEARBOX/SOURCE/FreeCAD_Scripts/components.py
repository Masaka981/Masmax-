"""Component registry (pure Python) - names, quantities, print settings, orientation.

Used by the FreeCAD build (file names, print orientation), the BOM and the
documentation, so every deliverable lists the same parts.
"""

# print orientation codes used by build_all.py
AS_IS = "as_is"            # print in the modelled orientation (z up)
FLIP = "flip"              # rotate 180 deg about X (top face on the bed)
LAY_FLAT_NEG_Y = "lay_y"   # rotate +90 deg about X: the -Y print flat goes onto the bed

COMPONENTS = [
    dict(id="01", key="sun_gear", name="Sun_Gear", qty=1, builder="sun_gear", frame="assembly",
         desc="Input sun gear, 18T m1 20deg involute, hex bore onto the input adapter",
         orient=AS_IS, orient_text="Flat on a gear face (teeth vertical)",
         walls=5, infill=60, layer=0.12, top_bottom=6, supports="none",
         notes="0.12 mm layers recommended for m1 teeth; 100 % solid if walls fill the teeth anyway."),
    dict(id="02", key="planet_gear", name="Planet_Gear", qty=3, builder="planet_gear", frame="local",
         desc="Planet gear 27T m1 20deg involute, press-fit seat for the planet bushing",
         orient=AS_IS, orient_text="Flat on a gear face (teeth vertical)",
         walls=5, infill=50, layer=0.12, top_bottom=6, supports="none",
         notes="Print all three in one job so they shrink identically."),
    dict(id="03", key="ring_gear", name="Ring_Gear", qty=1, builder="ring_gear", frame="assembly",
         desc="Internal ring gear 72T m1 20deg, six anti-rotation keys, 45deg seating chamfer",
         orient=AS_IS, orient_text="Flat, chamfered edge up",
         walls=5, infill=50, layer=0.12, top_bottom=6, supports="none",
         notes="Disable seam alignment on teeth (use 'random' or 'back' seam)."),
    dict(id="04", key="carrier", name="Planet_Carrier", qty=1, builder="carrier", frame="assembly",
         desc="Planet carrier main body: output plate, three webs, drive socket for the output shaft",
         orient=FLIP, orient_text="Output face down on the bed, webs pointing up",
         walls=5, infill=60, layer=0.2, top_bottom=6, supports="none",
         notes="Webs are loaded in bending across layers: keep infill >= 60 % and 5 walls."),
    dict(id="04B", key="carrier_cap", name="Carrier_Cap_Plate", qty=1, builder="carrier_cap", frame="assembly",
         desc="Input-side carrier plate: second support for the planet pins (straddle mounting), runs on the motor-plate journal",
         orient=FLIP, orient_text="Gear-side face down (pin-head pockets and countersinks up)",
         walls=4, infill=60, layer=0.2, top_bottom=5, supports="none", notes=""),
    dict(id="05", key="planet_pin", name="Planet_Pin", qty=3, builder="planet_pin", frame="local",
         desc="Replaceable 5 mm planet pin with D-head (anti-rotation), 0.3 mm print flat",
         orient=LAY_FLAT_NEG_Y, orient_text="Lying on its side on the 0.3 mm print flat (layers run along the pin)",
         walls=4, infill=100, layer=0.12, top_bottom=6, supports="none",
         notes="Never print pins upright - layer lines would be across the bending stress."),
    dict(id="06", key="output_shaft", name="Output_Shaft", qty=1, builder="output_shaft", frame="assembly",
         desc="8 mm output shaft with double-D drive head and configurable coupling end (D-flat default)",
         orient=LAY_FLAT_NEG_Y, orient_text="Lying on its side on the print flat (layers along the shaft for torsion)",
         walls=5, infill=100, layer=0.12, top_bottom=6, supports="none",
         notes="Torsion is the limiting load of the gearbox: print 100 % solid, lying down."),
    dict(id="07", key="input_adapter", name="Input_Adapter", qty=1, builder="input_adapter", frame="assembly",
         desc="Motor shaft adapter: 5 mm D-bore, M3 set screw, hex drive for the sun gear",
         orient=AS_IS, orient_text="Upright, collar down",
         walls=5, infill=100, layer=0.12, top_bottom=6, supports="none",
         notes="Tap the 2.5 mm set-screw hole M3 after printing (or let the set screw form the thread)."),
    dict(id="08", key="motor_plate", name="Motor_Mounting_Plate", qty=1, builder="motor_plate", frame="assembly",
         desc="NEMA 17 mounting plate: pilot recess, counterbored motor screws, ring-support spigot, carrier journal lip, nut traps",
         orient=AS_IS, orient_text="Motor face down",
         walls=4, infill=40, layer=0.2, top_bottom=5, supports="none",
         notes="The pilot-recess ceiling is a short annular bridge; nut-trap ceilings are 5.5 mm bridges."),
    dict(id="09", key="housing", name="Main_Housing", qty=1, builder="housing", frame="assembly",
         desc="Cylindrical housing tube: ring bore with key grooves, 45deg ring seat cone, cover spigot, tie-bolt lobes",
         orient=AS_IS, orient_text="Motor end down (the 45deg cone is then self-supporting)",
         walls=4, infill=40, layer=0.2, top_bottom=5, supports="none", notes=""),
    dict(id="10", key="cover", name="Gearbox_Cover", qty=1, builder="cover", frame="assembly",
         desc="Removable cover with output bushing boss, spigot groove, 4 x M3 mounting holes",
         orient=AS_IS, orient_text="Inner face down, boss up",
         walls=4, infill=40, layer=0.2, top_bottom=5, supports="none",
         notes="Groove and flange-recess ceilings are short bridges (< 2.5 mm)."),
    dict(id="11", key="output_bushing", name="Output_Shaft_Bushing", qty=1, builder="output_bushing", frame="assembly",
         desc="Replaceable flanged printed bushing for the output shaft, with grease grooves; flange is the carrier thrust face",
         orient=AS_IS, orient_text="Flange down",
         walls=4, infill=100, layer=0.12, top_bottom=6, supports="none", notes=""),
    dict(id="12", key="planet_bushing", name="Planet_Bushing", qty=3, builder="planet_bushing", frame="local",
         desc="Replaceable press-in planet bushing (runs on the fixed pin), grease grooves; protruding ends take axial thrust",
         orient=AS_IS, orient_text="Upright",
         walls=4, infill=100, layer=0.12, top_bottom=6, supports="none", notes=""),
]

CALIBRATION = [
    dict(id="C1", key="cal_coupon", name="Calibration_Clearance_Coupon", qty=1, builder="cal_coupon",
         desc="Hole-fit coupon: 5 mm, 8 mm and 12 mm holes at +0.0 ... +0.5 mm (dots = step index)",
         orient=AS_IS, orient_text="Flat", walls=3, infill=30, layer=0.2, top_bottom=4, supports="none", notes=""),
    dict(id="C2", key="cal_mesh_jig", name="Calibration_Sun_Planet_Mesh_Jig", qty=1, builder="cal_mesh_jig",
         desc="Holds a printed sun (on a 9 mm hex peg) and a planet (on a printed pin) at the true 22.5 mm centre distance",
         orient=AS_IS, orient_text="Flat, peg up", walls=4, infill=50, layer=0.2, top_bottom=5, supports="none", notes=""),
    dict(id="C3", key="cal_ring_segment", name="Calibration_Ring_Segment", qty=1, builder="cal_ring_segment",
         desc="90deg segment of the ring gear (same profile) to roll against a planet on the mesh jig",
         orient=AS_IS, orient_text="Flat", walls=5, infill=50, layer=0.12, top_bottom=6, supports="none", notes=""),
]

HARDWARE = [
    dict(item="Socket head cap screw M3x8 (ISO 4762)", qty=4, use="Motor plate to NEMA 17"),
    dict(item="Socket head cap screw M3x35 (ISO 4762)", qty=4, use="Tie bolts: cover - housing - motor plate"),
    dict(item="Hex nut M3 (ISO 4032)", qty=4, use="Tie bolts, captive in motor-plate nut traps"),
    dict(item="Countersunk screw M3x12 (ISO 10642)", qty=3, use="Carrier cap to carrier webs (self-tapping into 2.5 mm pilots)"),
    dict(item="Set screw M3x4 cup point (ISO 4029)", qty=1, use="Input adapter to motor shaft"),
    dict(item="NEMA 17 stepper motor, 5 mm D-shaft, 31 mm M3 pattern", qty=1, use="Drive (not supplied)"),
    dict(item="PTFE or lithium grease (plastic-safe)", qty=1, use="Gear teeth, bushings, pins (see maintenance guide)"),
]


def all_printed():
    return COMPONENTS + CALIBRATION
