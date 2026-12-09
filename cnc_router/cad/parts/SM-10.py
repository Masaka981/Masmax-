"""SM-10 Z motor bracket. 3 mm S235, 1 bend (flange down onto the X carriage plate front face).
Local frame: shelf x 0..W = world X (centre = tool), y 0..L = world Y (y=L at the carriage front face), z 0..t = world Z from ZMOTOR_SHELF_Z."""
import params as P, lib
W, L = 90.0, 75.0
mx, my = W / 2, L - P.ZSCREW_Y_FROM_CF
bs = P.NEMA23["bolt_sq"] / 2
holes = [(mx, my, P.NEMA23["pilot"] + 0.4)] + [(mx + sx * bs, my + sy * bs, 5.5) for sx in (-1, 1) for sy in (-1, 1)]
SM = lib.SheetMetal("SM-10", "Z motor bracket", W, L, flanges=[
        dict(edge="+y", h=30.0, a=0, b=W, dir="down", holes=[(mx - 30, 15.0, 5.5), (mx + 30, 15.0, 5.5)])],
     holes=holes, qty=1, note="NEMA 23 on top, shaft down. 2x M5x12 + nyloc to SM-05.")
PART = dict(pn="SM-10", name="Z motor bracket", material="S235 mild steel, 3 mm", size="90 x 75, 1 bend", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()
