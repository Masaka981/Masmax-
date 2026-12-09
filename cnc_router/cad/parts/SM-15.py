"""SM-15 X limit target (steel tab on the beam top that the carriage-mounted sensor sees side-on). 2 mm S235, 1 bend.
Local frame: base x 0..W along world X, y 0..L along world Y (y=0 at the upright), base on the beam top (z=0), upright toward +z."""
import params as P, lib
W = P.XLIM_TARGET_EDGE[0] - P.BEAM_X0
L = P.TUBE - 7.0
H = P.XLIM_SENSOR_Z + 25 - P.BEAM_TOP
SM = lib.SheetMetal("SM-15", "X limit target", W, L, t=P.SM_T_LIGHT, flanges=[dict(edge="-y", h=H, a=0, b=W, dir="up")],
                    holes=[(W * 0.3, L * 0.6, 6.6), (W * 0.75, L * 0.6, 6.6)], qty=2,
                    note="2x M6 into rivet nuts in the beam top tube. Upright must sit 3 mm behind the sensor face.")
PART = dict(pn="SM-15", name="X limit target", material="S235 mild steel, 2 mm", size=f"{W:.0f} x {L:.0f}, 1 bend, upright {H:.0f}", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
