"""SM-17 Anti-lift strip. 6 mm S235, flat. Welded to the bottom of the side plate; carries 2 roller units that run on the
underside of the rail tube's outboard overhang (keeps the gantry down under cutting uplift / tipping).
Local frame: x 0..71 = world X + 188 (left side), y 0..360 = world Y - (foot centre - 180), z 0..6 = world Z from 736.
Right side: rotated 180° about Z."""
import params as P, lib
W = P.GS_STRIP_X1 - P.GS_OUT_IN
L = 360.0
holes = []
for s in (-1, 1): holes += lib.ru_holes(P.GS_ANTI_RU_X - P.GS_OUT_IN, L / 2 + s * P.RU_STATION_Y, "y")
SM = lib.SheetMetal("SM-17", "Anti-lift strip", W, L, t=P.GS_T, holes=holes, qty=2, note="Weld to SM-01 inner face, flush with its bottom edge. Units hang below (bolts from above).")
PART = dict(pn="SM-17", name="Anti-lift roller strip", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
