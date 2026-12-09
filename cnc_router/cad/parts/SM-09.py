"""SM-09 Z box front plate (moving). Rev C: DOUBLED ACP 2 x 4 mm, flat. Front wall of the Z roller box; carries the spindle clamp
BP-17 on its front face, the 4 front Z roller units (on the steel packers FB-05, which act as the backing inserts) behind it and
the nut bracket SM-11. Joined to the side plates SM-21 by the corner angles AN-03 (3x M6 each), no welding.
Local frame: x 0..192 = world X - (tool x - 96), y 0..280 = world Z - box bottom, z 0..8 = thickness toward -Y from the inner face."""
import params as P, lib
W = 2 * (P.ZB_SIDE + P.ZB_T)
L = P.ZB_H
cx = W / 2
holes = []
for zs in P.ZB_RU_Z:
    for s in (-1, 1): holes += lib.ru_holes(cx + s * P.ZB_RU_X, zs, "y", d=12.5)
holes += [(cx + s * 35.0, z, 12.5) for s in (-1, 1) for z in (12.0, 48.0)]                  # spindle clamp (lower pair into the packers, tapped M8)
holes += [(cx + s * 15.0, P.ZB_NUT_Z + P.SM_T_HEAVY - 25.0, 12.5) for s in (-1, 1)]         # SM-11 flange
holes += [(cx + s * (P.ZB_SIDE - P.ZB_CLIP / 2), z, 10.5) for s in (-1, 1) for z in (30.0, 140.0, 250.0)]   # AN-03
SM = lib.SheetMetal("SM-09", "Z box front plate", W, L, t=P.ZB_T, holes=holes, qty=1, note="DOUBLED ACP 2x4 bonded, sleeved. Square the box on a flat plate before tightening AN-03.")
PART = dict(pn="SM-09", name="Z box front plate, doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 8, flat", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()
