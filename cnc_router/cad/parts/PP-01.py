"""PP-01 Dust shoe, clamps on the spindle body, 50 mm hose port, brush groove. PETG. NON-STRUCTURAL.
Local frame: spindle axis = Z, z=0 at spindle body bottom; shoe hangs below (negative z); hose port toward +x (front), flat at -x (back)."""
import cadquery as cq, params as P, lib
D = P.SPINDLE["D"]
COL_H, WALL = 18.0, 2.5                 # collar stays below the spindle clamp
REAR_FLAT = 45.0                        # back of the skirt cut flat 45 mm behind the spindle axis
SKIRT_D, DROP = 120.0, P.SPINDLE_BOT_FROM_TIP - 20.0     # skirt bottom 20 mm above tool tip
PART = dict(pn="PP-01", name="Dust shoe", material="PETG", size=f"D{SKIRT_D:.0f} x {COL_H+DROP:.0f}", qty=1, source="Print",
            subassy="SA-4 Z assembly", kind="printed", structural=False,
            settings="0.6 mm nozzle, 0.3 mm layers, 4 walls, 25% gyroid, no supports (print collar-up), 240/80 °C")
def make():
    prof = [(D/2 + 0.3, 0), (D/2 + 0.3 + 5, 0), (D/2 + 5.3, COL_H), (D/2 + 0.3, COL_H)]
    collar = cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))
    outer = cq.Workplane("XY").circle(D/2 + 5.3).workplane(offset=-DROP).circle(SKIRT_D/2).loft()
    inner = cq.Workplane("XY").workplane(offset=0.01).circle(D/2 + 5.3 - WALL).workplane(offset=-DROP - 0.02).circle(SKIRT_D/2 - WALL).loft()
    skirt = outer.cut(inner)
    groove = lib.cyl_z(SKIRT_D/2 - WALL - 0.01, -DROP - 1, -DROP + 8).cut(lib.cyl_z(SKIRT_D/2 - 8, -DROP - 2, -DROP + 9))
    shoe = collar.union(skirt)
    rim = lib.cyl_z(SKIRT_D/2, -DROP, -DROP + 10).cut(lib.cyl_z(SKIRT_D/2 - 10, -DROP - 1, -DROP + 11))
    shoe = shoe.union(rim).cut(lib.cyl_z(SKIRT_D/2 - 4, -DROP - 1, -DROP + 7).cut(lib.cyl_z(SKIRT_D/2 - 7, -DROP - 2, -DROP + 8)))
    port = cq.Workplane("YZ").circle(25.0).extrude(70).translate((SKIRT_D/2 - 25, 0, -DROP / 2 - 2))
    port_in = cq.Workplane("YZ").circle(22.5).extrude(80).translate((SKIRT_D/2 - 35, 0, -DROP / 2 - 2))
    shoe = shoe.union(port).cut(port_in).cut(lib.cyl_z(D/2 + 0.3, -1, COL_H + 1))
    ear = lib.box(D/2 + 3, -8, 2, D/2 + 18, 8, COL_H - 2).cut(lib.box(D/2, -1, 0, D/2 + 20, 1, COL_H + 1))
    ear = ear.cut(cq.Workplane("XZ").circle(2.75).extrude(-20).translate((D/2 + 12, -10, COL_H/2)))
    shoe = shoe.union(ear).cut(lib.box(D/2 - 1, -1, -1, D/2 + 20, 1, COL_H + 1))
    return shoe.cut(lib.box(-200, -200, -200, -REAR_FLAT, 200, 200))     # flat back: clears the fixed BF12 / screw end of the Z column
