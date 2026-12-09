"""SM-16 Y drive lower plate. 3 mm S235, flat. Carries bearing 2 (BP-23, under the plate, bolt line turned Y_BRG2_ANG from Y)
and the Y motor BP-06 (flange under the plate, slotted ±5 mm along Y to tension the belt). Joined to SM-02 by 4 spacer tubes
Ø16x3 x Y_SPACER_L with M8 through-bolts (HW-10).
Local frame: x 0..W (x=0 at world X -183 on the left side), y 0..L (pinion axis at y = -Y_SHELF_Y0), z 0..t; world Z = Y_LOWER_Z + z."""
import math, params as P, lib
X0 = -183.0
W = 98.0                                   # to world X -85 (legs/diagonals start at -80)
L = P.Y_PLATE_L
mx, my = P.PINION_X - X0, -P.Y_SHELF_Y0
my_m = my + P.Y_BELT_C                     # motor axis, nominal belt centre distance
a = math.radians(P.Y_BRG2_ANG); J2 = P.FL15["J"] / 2
bs = P.NEMA32["bolt_sq"] / 2
SPACERS = P.Y_SPACERS
holes = [(mx, my, 20.0)] + [(mx + s * J2 * math.sin(a), my + s * J2 * math.cos(a), 11.0) for s in (-1, 1)] \
      + [("slot", mx, my_m, P.NEMA32["pilot"] + 1 + 10, P.NEMA32["pilot"] + 1, 90)] \
      + [("slot", mx + sx * bs, my_m + sy * bs, 5.5 + 10, 5.5, 90) for sx in (-1, 1) for sy in (-1, 1)] \
      + [(x, y, 9.0) for x, y in SPACERS]
SM = lib.SheetMetal("SM-16", "Y drive lower plate", W, L, holes=holes, qty=2,
     note="Motor 4x M5x16 in slots: tension belt (deflect 3 mm at 1.5 kg mid-span), lock. Bearing 2: 2x M10x25 button head from above.")
PART = dict(pn="SM-16", name="Y drive lower plate (bearing 2 + motor)", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
