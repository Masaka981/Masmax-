"""PP-02 NEMA 34 (86HS78) rear cover (keeps MDF dust out of the encoder/rear bearing). ASA. NON-STRUCTURAL.
Local frame: open face on z=0, cover in +z, centred on the motor axis."""
import params as P, lib
S, H, T = P.NEMA34["sq"] + 4, P.MOTOR_COVER_H, 2.0
PART = dict(pn="PP-02", name="NEMA 34 (86HS78) rear cover", material="ASA", size=f"{S:.0f} x {S:.0f} x {H:.0f}", qty=3, source="Print",
            subassy="SA-2 Y gantry", kind="printed", structural=False, settings="0.4 mm nozzle, 0.2 mm layers, 3 walls, 15% infill, open face down, 250/100 °C, enclosure")
def make():
    c = lib.box(-S/2, -S/2, 0, S/2, S/2, H).cut(lib.box(-S/2 + T, -S/2 + T, -1, S/2 - T, S/2 - T, H - T))
    return c.cut(lib.box(-10, -S/2 - 1, -1, 10, -S/2 + T + 1, 14))          # cable exit
