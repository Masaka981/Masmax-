"""SM-01 Y carriage plate (gantry foot plate). 3 mm S235, 1 bend.
Local frame: base plate x 0..W (x=0 is the OUTBOARD edge), y 0..L along the Y rail, top face z=t.
World (left side): X = x - W, Y = foot start + y, Z = YBLK_TOP + z.  Right side: same part turned 180° about Z."""
import params as P, lib
W, L = 177.0, P.FOOT_L                 # inner edge 3 mm short of the bed edge (clears AL-01)
rx = 180.0 + P.YRAIL_X                 # rail centreline in local x (=120); outboard edge at world X = -180
yc = L / 2
blk = [yc - P.BLOCK_PITCH_Y / 2, yc + P.BLOCK_PITCH_Y / 2]
holes = [(rx + sx * P.BLK35["B"] / 2, by + sy * P.BLK35["C"] / 2, 11.0) for by in blk for sx in (-1, 1) for sy in (-1, 1)]
holes += [(rx, 20.0, 6.6), (rx, L - 20.0, 6.6)]          # limit-switch flag / wiper bracket M6
FL_H = 50.0
SM = lib.SheetMetal("SM-01", "Y carriage plate", W, L, flanges=[
        dict(edge="-x", h=FL_H, a=0, b=L, dir="down", holes=[(yc - 40, 25.0, 9.0), (yc + 40, 25.0, 9.0)])],
     holes=holes, qty=2, note="M10 x 25 (8.8) into HGW35CC, 8 per plate, 50 Nm. Foot tube FR-11 welded on top centred on the rail line.")
PART = dict(pn="SM-01", name="Y carriage plate", material="S235 mild steel, 3 mm", size="177 x 400, 1 bend", qty=2,
            source="Fabricate (laser/plasma + brake)", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
