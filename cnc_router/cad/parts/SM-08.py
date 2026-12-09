"""SM-08 Beam end cap (-X end). 3 mm S235, flat.
Local frame: x 0..W = world Y, y 0..L = world Z."""
import params as P, lib
W, L = P.TUBE + 2 * P.SM_T, P.BEAM_TOP - P.BEAM_LO_BOT
SM = lib.SheetMetal("SM-08", "Beam end cap", W, L, holes=[(W / 2, L / 2 - 30, 6.6), (W / 2, L / 2 + 30, 6.6)], qty=1,
                    note="Welded to -X tube ends. 2x M6 for the X-min limit switch bracket AL-06 and bumper PP-08.")
PART = dict(pn="SM-08", name="Beam end cap", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=1,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
