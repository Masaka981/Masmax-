"""PP-03 NEMA 23 rear cover. ASA. NON-STRUCTURAL.  Local frame as PP-02."""
import params as P, lib
S, H, T = P.NEMA23["sq"] + 4, 24.0, 2.0
PART = dict(pn="PP-03", name="NEMA 23 rear cover", material="ASA", size=f"{S:.0f} x {S:.0f} x {H:.0f}", qty=1, source="Print",
            subassy="SA-4 Z assembly", kind="printed", structural=False, settings="0.4 mm nozzle, 0.2 mm layers, 3 walls, 15% infill, 250/100 °C")
def make():
    c = lib.box(-S/2, -S/2, 0, S/2, S/2, H).cut(lib.box(-S/2 + T, -S/2 + T, -1, S/2 - T, S/2 - T, H - T))
    return c.cut(lib.box(-8, -S/2 - 1, -1, 8, -S/2 + T + 1, 12))
