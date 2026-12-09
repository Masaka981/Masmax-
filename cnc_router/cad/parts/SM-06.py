"""SM-06 X ball-nut bracket. 3 mm S235, 1 bend.
Local frame: plate x 0..W = world Y forward-to-back (x=0 on the X-carriage back face), y 0..L = world Z, flange toward +z (= world +X)."""
import math, params as P, lib
W, L = 54.0, 60.0
ax, ay = P.FB_T + P.BLK35["H"] - P.BK12["h"], 30.0     # screw axis: 56-25 = 31 from carriage back face
holes = [(ax, ay, 28.5)] + [(ax + 19 * math.cos(math.radians(a)), ay + 19 * math.sin(math.radians(a)), 5.5) for a in range(30, 360, 60)]
SM = lib.SheetMetal("SM-06", "X ball-nut bracket", W, L, flanges=[
        dict(edge="-x", h=30.0, a=0, b=L, dir="up", holes=[(15.0, 18.0, 6.6), (45.0, 18.0, 6.6)])],
     holes=holes, qty=1, note="Nut flange: 6x M5x16. To SM-05: 2x M6x12 + nyloc. Shim to align with screw axis before tightening.")
PART = dict(pn="SM-06", name="X ball-nut bracket", material="S235 mild steel, 3 mm", size="54 x 60, 1 bend", qty=1,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()
