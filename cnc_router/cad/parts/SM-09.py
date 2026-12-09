"""SM-09 Z plate (moving). 3 mm S235, 2 bends (flanges forward).
Local frame: x 0..W = world X (centre at W/2 = tool), y 0..L = world Z up from Z-plate bottom, back face z=0 on the Z blocks,
flanges toward +z (= world -Y)."""
import params as P, lib
W, L = P.ZPLATE_W, P.ZPLATE_L
cx = W / 2
holes = []
for bx in (cx - P.ZCOL_PITCH / 2, cx + P.ZCOL_PITCH / 2):
    for bz in P.ZBLOCK_POS:
        holes += [(bx + sx * P.BLK20["B"] / 2, bz + sz * P.BLK20["C"] / 2, 6.6) for sx in (-1, 1) for sz in (-1, 1)]
holes += [(cx + sx * 40, sz, 6.6) for sx in (-1, 1) for sz in (15.0, 45.0)]      # spindle clamp BP-17
nb = L - P.ZNUT_BELOW_TOP + 11.0 - 25.0                                            # SM-11 flange holes
holes += [(cx - 12, nb, 6.6), (cx + 12, nb, 6.6)]
holes += [(cx, 100.0, 6.6), (cx, 180.0, 6.6)]                                       # dust-shoe bracket / cable clip
SM = lib.SheetMetal("SM-09", "Z plate", W, L, flanges=[
        dict(edge="-x", h=P.ZPLATE_FL, a=0, b=L, dir="up"), dict(edge="+x", h=P.ZPLATE_FL, a=0, b=L, dir="up")],
     holes=holes, qty=1, note="Blocks: 16x M6x12 (8.8) 13 Nm. Clamp: 4x M6x16. Keep the plate flat within 0.1 mm after bending (check on glass/granite).")
PART = dict(pn="SM-09", name="Z plate", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, 2 bends", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()
