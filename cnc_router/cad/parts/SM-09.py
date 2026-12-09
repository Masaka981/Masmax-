"""SM-09 Z box front plate (moving). 6 mm S235, flat. Front wall of the Z roller box; carries the spindle clamp BP-17 on its front
face, the 4 front Z roller units (on FB-05 packers) behind it and the nut bracket SM-11.
Local frame: x 0..188 = world X - (tool x - 94), y 0..280 = world Z - box bottom, z 0..6 = thickness toward -Y from the inner face."""
import params as P, lib
W = 2 * (P.ZB_SIDE + P.SM_T_HEAVY)
L = P.ZB_H
cx = W / 2
holes = []
for zs in P.ZB_RU_Z:
    for s in (-1, 1): holes += lib.ru_holes(cx + s * P.ZB_RU_X, zs, "y")
holes += [(cx + s * 35.0, z, 9.0) for s in (-1, 1) for z in (12.0, 48.0)]                   # spindle clamp (lower pair into the packers, tapped M8)
holes += [(cx + s * 15.0, P.ZB_NUT_Z + P.SM_T_HEAVY - 25.0, 9.0) for s in (-1, 1)]          # SM-11 flange
SM = lib.SheetMetal("SM-09", "Z box front plate", W, L, t=P.SM_T_HEAVY, holes=holes, qty=1, note="Weld SM-21 side plates behind the side edges (square!).")
PART = dict(pn="SM-09", name="Z box front plate", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()
