"""SM-11 Z ball-nut bracket. 3 mm S235, 1 bend (flange down against the Z-plate back face).
Local frame: x 0..W = world X (centre = tool), y 0..L = world Y (y=0 at the Z-plate back face, +y toward the carriage), z 0..t = world Z."""
import math, params as P, lib
W = 50.0
L = (P.TUBE + P.FB_T + P.BLK20["H"]) - 12.0            # 78 - 12 = 66
ax, ay = W / 2, (P.TUBE + P.FB_T + P.BLK20["H"]) - P.ZSCREW_Y_FROM_CF   # 45
holes = [(ax, ay, 28.5)] + [(ax + 19 * math.cos(math.radians(a)), ay + 19 * math.sin(math.radians(a)), 5.5) for a in range(0, 360, 60)]
SM = lib.SheetMetal("SM-11", "Z ball-nut bracket", W, L, flanges=[
        dict(edge="-y", h=40.0, a=6.0, b=W - 6.0, dir="down", holes=[(W / 2 - 12, 25.0, 6.6), (W / 2 + 12, 25.0, 6.6)])],
     holes=holes, qty=1, note="Nut flange on top: 6x M5x16. To SM-09: 2x M6x12.")
PART = dict(pn="SM-11", name="Z ball-nut bracket", material="S235 mild steel, 3 mm", size="50 x 66, 1 bend", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()
