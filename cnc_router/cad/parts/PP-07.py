"""PP-07 Pinion guard (covers the pinion top and outboard side, rack side open). ASA. NON-STRUCTURAL.
Local frame: pinion axis = Z through (0,0), z=0 at the SM-02 shelf top (pinion 4 mm above it), rack on the +X side."""
import params as P, lib
R = P.PINION_PD/2 + P.PINION["mn"] + 4
PART = dict(pn="PP-07", name="Pinion guard", material="ASA", size=f"{2*R+4:.0f} x 70 x 33", qty=2, source="Print",
            subassy="SA-2 Y gantry", kind="printed", structural=False, settings="0.4 mm nozzle, 0.2 mm layers, 3 walls, 15% infill, 250/100 °C")
def make():
    g = lib.box(-R - 2, -35, 0, 14, 35, 33).cut(lib.box(-R, -33, -1, 20, 33, 31))
    g = g.cut(lib.cyl_z(10, 30, 34))                       # access to pinion set screw
    for y in (-P.GUARD_TAB_Y, P.GUARD_TAB_Y):        # tabs outside the end walls, clear of the gearbox M6 bolts in SM-02
        s = 1 if y > 0 else -1
        g = g.union(lib.box(-R - 2, min(s * 34, y + s * 4), 0, -R + 8, max(s * 34, y + s * 4), 3)).cut(lib.cyl_z(2.2, -1, 4, -R + 3, y))
    return g
