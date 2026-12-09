"""SM-20 X carriage top / bottom plate (same part twice; the bottom one is turned over). Rev C: DOUBLED ACP 2 x 4 mm, FLAT (the
Rev B bent flanges are replaced by the steel corner angles AN-02, 3x M6 per edge). Carries 4 roller units each: on the upper tube
top (gravity) / under the lower tube bottom, each with a steel pad FB-07 on the outer face. Top plate also carries the 2 X limit
sensors (BP-19, pointing up) and the X drag-chain end (PP-06).
Local frame: x 0..220 = world X - (tool x - 110), y 0..176 = world Y - (beam front - 38), plate z 0..8 (top: world Z from 1238)."""
import params as P, lib
W = 2 * P.XC_HALF_W
L = P.XC_REAR_Y[0] - P.XC_FRONT_Y[1]
cx = W / 2
holes = []
for yb in P.XC_RU_Y:
    for s in (-1, 1): holes += lib.ru_holes(cx + s * P.XC_RU_DX, yb - P.XC_FRONT_Y[1], "x", d=12.5)
yc = P.X_SCREW_YB - P.XC_FRONT_Y[1]
holes += [(cx + s * P.XLIM_SENSOR_DX, yc, 12.5) for s in (-1, 1)]              # M12 sensors (top plate) / drain holes (bottom)
holes += [(cx + dx, yc + 4, 6.6) for dx in (-20, 20)]                        # PP-06 chain adapter (rivet nuts)
holes += [(x, y, 10.5) for x in (30.0, cx, W - 30.0) for y in (15.0, L - 15.0)]   # AN-02 corner angles (M6, sleeved)
SM = lib.SheetMetal("SM-20", "X carriage top/bottom plate", W, L, t=P.XC_T, holes=holes, qty=2,
                    note="DOUBLED ACP 2x4 bonded, flat, sleeved. Length 176 +0/-0.3: it sets the front-rear roller preload gap.")
PART = dict(pn="SM-20", name="X carriage top / bottom plate, doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 8, flat", qty=2,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()
