"""PP-08 Y travel-end bumper (screws into PP-04 face). TPU 95A. NON-STRUCTURAL.
Local frame: axis Z, base z=0."""
import params as P, lib
L = P.YLIM_POST["bump"]
PART = dict(pn="PP-08", name="Travel-end bumper", material="TPU 95A", size=f"D20 x {L:.0f}", qty=4, source="Print",
            subassy="SA-1 Frame", kind="printed", structural=False, settings="0.4 mm nozzle, 0.2 mm layers, 3 walls, 30% infill, 25 mm/s, 230 °C")
def make():
    return lib.cyl_z(10, 0, L).cut(lib.cyl_z(2.75, -1, 6)).edges(">Z").fillet(2)
