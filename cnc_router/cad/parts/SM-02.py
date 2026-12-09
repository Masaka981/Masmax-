"""SM-02 Y drive upper plate (shelf). 3 mm S235, 1 bend (upright leg bolts to the SM-01 down-flange).
Carries bearing 1 (BP-23, 2-bolt flange under the shelf, bolt line along Y) of the pinion shaft MC-01; four Ø9 holes for the
spacer tubes to the lower plate SM-16.
Local frame: shelf x 0..W (x=0 = outboard face of the leg), y 0..L along Y (pinion axis at y = -Y_SHELF_Y0), shelf z 0..t.
World (left): X = -183 + x, Y = pinion_y + Y_SHELF_Y0 + y, Z = Y_SHELF_Z + z."""
import params as P, lib
X0 = -183.0
W = -90.0 - X0                            # shelf reaches to x = -90 (clear of rack spacer at -88)
L = P.Y_PLATE_L
mx, my = P.PINION_X - X0, -P.Y_SHELF_Y0  # pinion / shaft axis
LEG_H = P.YCAR_TOP - P.Y_SHELF_Z           # 97
SPACERS = P.Y_SPACERS
holes = [(mx, my, 20.0)] + [(mx, my + s * P.FL15["J"] / 2, 11.0) for s in (-1, 1)] + [(x, y, 9.0) for x, y in SPACERS]
SM = lib.SheetMetal("SM-02", "Y drive upper plate", W, L, flanges=[
        dict(edge="-x", h=LEG_H, a=0, b=L, dir="up", holes=[(my - 40, LEG_H - 25.0, 9.0), (my + 40, LEG_H - 25.0, 9.0)])],
     holes=holes, qty=2, note="Bolts to SM-01 flange with 2x M8; set pinion mesh with shim washers between SM-02 and SM-01. Bearing 1: 2x M10x30 + nyloc.")
PART = dict(pn="SM-02", name="Y drive upper plate (bearing 1)", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, 1 bend, leg {LEG_H:.0f}", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
