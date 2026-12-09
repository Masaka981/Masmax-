"""SM-14 Gantry side-box web. Rev C: single ACP 4 mm, flat, moved out to x -162 (clear of the top-roller pads). Vertical web between
the top plate SM-04 and the lower beam tube: closes the region under the beam into a box (portal sway). Held by 4 clip angles
HW-15 (2 on SM-04, 2 under the lower FR-10), M5 + sleeves. Outside the X carriage travel.
Local frame: x 0..300 = world Y - (foot centre - 150), y 0..74 = world Z - 876, z 0..4 = world X from -162 (left side)."""
import params as P, lib
W = 2 * P.GS_WEB_HALF
L = P.BEAM_LO_Z0 - (P.GS_TOP_Z + P.GS_T)
holes = [(W / 2, L / 2, 30.0)] + [(x, y, 8.5) for x in (40.0, W - 40.0) for y in (14.0, L - 14.0)]
SM = lib.SheetMetal("SM-14", "Side-box web", W, L, t=P.ACP_T, holes=holes, qty=2, note="ACP 4. 4 clip angles HW-15, M5 + sleeves. Ø30 = cable pass.")
PART = dict(pn="SM-14", name="Gantry side-box web, ACP", material="ACP 4 mm (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 4, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
