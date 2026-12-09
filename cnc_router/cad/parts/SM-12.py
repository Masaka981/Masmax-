"""SM-12 Beam rear web plate (closes the twin-tube box). 3 mm S235, flat.
Local frame: x 0..W = world X from the left inner gusset, y 0..L = world Z from beam bottom."""
import params as P, lib
W = P.YRAIL_SPAN - P.TUBE - 2 * P.SM_T        # between inner gusset plates
L = P.BEAM_TOP - P.BEAM_LO_BOT
SM = lib.SheetMetal("SM-12", "Beam rear web", W, L, holes=[(W / 2 + s * 300, L / 2, 8.5) for s in (-1, 1)], qty=1,
                    note="Stitch-weld 30 mm every 150 mm to both tubes, alternate sides, to limit distortion. 2x M8 holes: chain bracket.")
PART = dict(pn="SM-12", name="Beam rear web", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=1,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
