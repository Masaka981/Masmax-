"""SM-05 X carriage plate. 3 mm S235, 2 bends (flanges forward).
Local frame: x 0..W along world X (x=W/2 = carriage centre), y 0..L = world Z up from XCAR_Z0, back face z=0 on the X blocks,
flanges bend toward +z (= world -Y, toward the spindle)."""
import params as P, lib
W = P.X_CARRIAGE_W + 2.0             # 330
L = P.XCAR_H                         # 570
cx = W / 2
zl, zu = P.BEAM_LO_C - P.XCAR_Z0, P.BEAM_HI_C - P.XCAR_Z0
holes = []
for bx in (cx - P.BLOCK_PITCH_X / 2, cx + P.BLOCK_PITCH_X / 2):
    for bz in (zl, zu):
        holes += [(bx + sx * P.BLK35["C"] / 2, bz + sz * P.BLK35["B"] / 2, 11.0) for sx in (-1, 1) for sz in (-1, 1)]
NUTB_X = 25.0 + 18.0                 # SM-06 flange holes, world x = tool + 43
zw = (P.BEAM_LO_C + P.BEAM_HI_C) / 2 - P.XCAR_Z0
holes += [(cx + NUTB_X, zw - 15, 6.6), (cx + NUTB_X, zw + 15, 6.6)]
holes += [(cx - 30, P.ZMOTOR_SHELF_Z + P.SM_T - 15 - P.XCAR_Z0, 5.5), (cx + 30, P.ZMOTOR_SHELF_Z + P.SM_T - 15 - P.XCAR_Z0, 5.5)]  # SM-10
holes += [(cx - 120, L - 30, 6.6), (cx + 120, L - 30, 6.6)]   # drag-chain end bracket
holes += [(cx - P.XLIM_SENSOR_DX, P.XLIM_SENSOR_Z - P.XCAR_Z0, 12.5), (cx + P.XLIM_SENSOR_DX, P.XLIM_SENSOR_Z - P.XCAR_Z0, 12.5)]   # X limit sensors
holes += [(cx + P.ZLIM_SENSOR_DX, z - P.XCAR_Z0, 12.5) for z in P.ZLIM_SENSOR_Z]                                                  # Z limit sensors
SM = lib.SheetMetal("SM-05", "X carriage plate", W, L, flanges=[
        dict(edge="-x", h=P.XCAR_FL, a=0, b=L, dir="up"), dict(edge="+x", h=P.XCAR_FL, a=0, b=L, dir="up")],
     holes=holes, qty=1, note="Z columns FR-13 and seat bars FB-05 are welded to the front face. Blocks: 16x M10x16 (8.8), 50 Nm.")
PART = dict(pn="SM-05", name="X carriage plate", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, 2 bends", qty=1,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()
