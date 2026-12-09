"""PP-05 Cable clip, snaps over a 40 x 40 tube, holds one 6-12 mm cable. PETG. NON-STRUCTURAL.
Local frame: tube axis along X, clip is a C around the tube cross-section in the YZ plane, 15 mm wide."""
import cadquery as cq
PART = dict(pn="PP-05", name="Tube cable clip", material="PETG", size="46 x 15 x 60", qty=30, source="Print",
            subassy="SA-1 Frame", kind="printed", in_model=False, structural=False, settings="0.4 mm nozzle, 0.2 mm layers, 100% infill (flex), print on side, 240/80 °C")
def make():
    o, i = 23.0, 20.2
    c = cq.Workplane("YZ").rect(2*o, 2*o).extrude(15).cut(cq.Workplane("YZ").rect(2*i, 2*i).extrude(15))
    c = c.cut(cq.Workplane("YZ").center(0, -o + 1).rect(28, 6).extrude(15))           # snap opening, lips 6 mm
    saddle = cq.Workplane("YZ").center(0, o + 7).circle(9).extrude(15).cut(cq.Workplane("YZ").center(0, o + 7).circle(6.5).extrude(15))
    saddle = saddle.cut(cq.Workplane("YZ").center(0, o + 14).rect(9, 8).extrude(15))
    return c.union(saddle)
