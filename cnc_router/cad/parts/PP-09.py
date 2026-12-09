"""PP-09 Electronics standoff (driver / breakout board mounting, 10 mm). PETG. NON-STRUCTURAL.
Local frame: axis Z, base z=0."""
import lib
PART = dict(pn="PP-09", name="Electronics standoff", material="PETG", size="D10 x 10", qty=24, source="Print",
            subassy="SA-6 Electrical", kind="printed", in_model=False, structural=False, settings="0.4 mm nozzle, 0.2 mm layers, 100% infill, 240/80 °C")
def make():
    return lib.cyl_z(5, 0, 10).cut(lib.cyl_z(2.25, -1, 11))
