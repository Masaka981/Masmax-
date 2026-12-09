"""PP-06 Drag-chain end adapter (fits 25 x 38 chains with 2x M4 end holes). PA12-CF (stiff). NON-STRUCTURAL.
Local frame: base on z=0 bolts to SM-05/SM-12/AL tray with 2x M6, chain end bolts to the upright tab."""
import cadquery as cq, lib
PART = dict(pn="PP-06", name="Drag-chain end adapter", material="PA12-CF (nylon carbon-fibre)", size="60 x 40 x 45", qty=4, source="Print",
            subassy="SA-2 Y gantry", kind="printed", structural=False, settings="0.6 mm hardened nozzle, 0.25 mm layers, 5 walls, 40% infill, dry filament, 260/90 °C")
def make():
    b = lib.box(-30, -20, 0, 30, 20, 6).union(lib.box(-30, -20, 0, 30, -14, 45))
    for x in (-20, 20):
        b = b.cut(lib.cyl_z(3.3, -1, 7, x, 4))
    for x in (-12, 12):
        b = b.cut(cq.Workplane("XZ").circle(2.2).extrude(-10).translate((x, -21, 32)))
    g = cq.Workplane("YZ").polyline([(-14, 6), (-14, 30), (6, 6)]).close().extrude(4)
    return b.union(g.translate((-2, 0, 0)))
