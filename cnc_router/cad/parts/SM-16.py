"""SM-16 Y drive lower plate. 6 mm S235, flat. Carries bearing 2 (BP-23 under the plate, bolt line along Y) and the Y motor
BP-06 (flange under the plate, slotted ±5 mm along Y to tension the 425-5M belt). 4 spacer tubes HW-10 to SM-02.
Local frame: x 0..W = world X - Y_LOWER_X[0] (left side), y 0..L = world Y - (pinion y - 70), z 0..6 = world Z from Y_LOWER_Z."""
import math, params as P, lib
X0 = P.Y_LOWER_X[0]
W = P.Y_LOWER_X[1] - X0
Y0 = P.Y_PLATE_Y[0]
L = P.Y_PLATE_Y[1] - Y0
mx, my = P.PINION_X - X0, -Y0
my_m = my + P.Y_BELT_C
a = math.radians(P.Y_BRG2_ANG); J2 = P.FL15["J"] / 2
bs = P.NEMA34["bolt_sq"] / 2
holes = [(mx, my, 20.0)] + [(mx + s * J2 * math.sin(a), my + s * J2 * math.cos(a), 11.0) for s in (-1, 1)] \
      + [("slot", mx, my_m, P.NEMA34["pilot"] + 1 + 10, P.NEMA34["pilot"] + 1, 90)] \
      + [("slot", mx + sx * bs, my_m + sy * bs, 5.5 + 10, 5.5, 90) for sx in (-1, 1) for sy in (-1, 1)] \
      + [(x - X0, y - Y0, 9.0) for x, y in P.Y_SPACERS]
SM = lib.SheetMetal("SM-16", "Y drive lower plate", W, L, t=P.Y_PLATE_T, holes=holes, qty=2,
     note="Motor 4x M5x20 in slots: tension belt (3 mm deflection at 20 N mid-span), lock. Bearing 2: 2x M10x30 from above.")
PART = dict(pn="SM-16", name="Y drive lower plate (bearing 2 + motor)", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
