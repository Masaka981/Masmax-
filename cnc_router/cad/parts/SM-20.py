"""SM-20 X carriage top / bottom plate (same part twice; the bottom one is turned over). 6 mm S235, 2 bends: flanges bolt to the
inner faces of SM-05 and SM-19. Carries 4 roller units each: on the upper tube top (gravity) / under the lower tube bottom.
Top plate also carries the 2 X limit sensors (BP-19, pointing up) and the X drag-chain end (PP-06).
Local frame: x 0..220 = world X - (tool x - 110), y 0..176 = world Y - (beam front - 38), plate z 0..6 (top: world Z from 1238),
flanges toward -z."""
import params as P, lib
W = 2 * P.XC_HALF_W
L = P.XC_REAR_Y[0] - P.XC_FRONT_Y[1]
cx = W / 2
holes = []
for yb in P.XC_RU_Y:
    for s in (-1, 1): holes += lib.ru_holes(cx + s * P.XC_RU_DX, yb - P.XC_FRONT_Y[1], "x")
yc = P.X_SCREW_YB - P.XC_FRONT_Y[1]
holes += [(cx + s * P.XLIM_SENSOR_DX, yc, 12.5) for s in (-1, 1)]              # M12 sensors (top plate) / drain holes (bottom)
holes += [(cx + dx, yc + 4, 6.6) for dx in (-20, 20)]                        # PP-06 chain adapter
fl = [dict(edge=e, h=30.0, a=0, b=W, dir="down", holes=[(30.0, 18.0, 9.0), (W - 30.0, 18.0, 9.0)]) for e in ("-y", "+y")]
SM = lib.SheetMetal("SM-20", "X carriage top/bottom plate", W, L, t=P.SM_T_HEAVY, flanges=fl, holes=holes, qty=2,
                    note="Flanges bent DOWN 90°. Inside flange-to-flange 176 +0.5/-0: the plates must close on SM-05/SM-19 without gaps.")
PART = dict(pn="SM-20", name="X carriage top / bottom plate", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, 2 bends, flanges 30", qty=2,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()
