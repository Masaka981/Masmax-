"""PP-04 Y limit-switch post: holds one M12 inductive sensor (axis along Y, at gantry-foot height) and one PP-08 bumper.
PETG. NON-STRUCTURAL (the bumper only stops a coasting gantry after the drives are cut).
Local frame: base on z=0 (sits on the rail seat bar FB-01, 2x M5 into tapped holes), sensor axis along +Y,
face of the post at y = D (toward the gantry), sensor at x = +dx, bumper at x = -dx."""
import cadquery as cq, params as P, lib
W, D, dx = P.YLIM_POST["W"], P.YLIM_POST["D"], P.YLIM_POST["sensor_dx"]
H = P.YCAR_TOP + P.TUBE / 2 - (P.SIDE_TOP + P.FB_T) + 12          # sensor axis at foot-tube centre height
ZS = H - 12
PART = dict(pn="PP-04", name="Y limit-switch post", material="PETG", size=f"{W:.0f} x {D:.0f} x {H:.0f}", qty=4, source="Print",
            subassy="SA-1 Frame", kind="printed", structural=False, settings="0.4 mm nozzle, 0.2 mm layers, 4 walls, 40% gyroid, 240/80 °C")
def make():
    b = lib.box(-W/2, 0, 0, W/2, D, H)
    b = b.cut(lib.box(-W/2 + 4, 4, 8, W/2 - 4, D - 4, ZS - 10))                          # lightening pocket
    b = b.cut(cq.Workplane("XZ").circle(6.2).extrude(-(D + 2)).translate((dx, -1, ZS)))  # M12 sensor bore
    b = b.cut(lib.box(dx - 10, 6, ZS - 10, dx + 10, 12, ZS + 10))                         # nut slot
    b = b.cut(cq.Workplane("XZ").circle(2.5).extrude(-12).translate((-dx, D - 11, ZS)))   # M5 for bumper
    for x in (-12, 12):
        b = b.cut(lib.cyl_z(2.75, -1, 9, x, D / 2)).cut(lib.cyl_z(5, 6, ZS - 9, x, D / 2))  # M5 cap-screw counterbores
    return b
