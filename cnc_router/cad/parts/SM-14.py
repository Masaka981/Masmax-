"""SM-14 Gantry side-box web. 6 mm S235, flat. Vertical web between the top plate SM-04 and the lower beam tube, 46 mm inboard
of the side plate: closes the region under the beam into a box (portal sway stiffness). Outside the X carriage travel.
Local frame: x 0..300 = world Y - (foot centre - 150), y 0..76 = world Z - 874, z 0..6 = world X from -140 (left side)."""
import params as P, lib
W = 2 * P.GS_WEB_HALF
L = P.BEAM_LO_Z0 - (P.GS_TOP_Z + P.GS_T)
SM = lib.SheetMetal("SM-14", "Side-box web", W, L, t=P.GS_T, holes=[(W / 2, L / 2, 30.0)], qty=2, note="Weld to SM-04 and to the underside of the lower FR-10. Ø30 = cable pass.")
PART = dict(pn="SM-14", name="Gantry side-box web", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
