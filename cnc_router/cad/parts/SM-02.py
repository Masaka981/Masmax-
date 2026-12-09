"""SM-02 Y drive shelf (upper plate). 6 mm S235, 1 bend: the leg bolts to the gantry side plate SM-01 outer face (2x M10),
the shelf carries bearing 1 (BP-23 underneath, bolt line along Y) of the pinion shaft MC-01; pinion BP-08 runs on top.
Joined to the lower plate SM-16 by 4 spacer tubes HW-10.
Local frame: x 0..W = world X - Y_SHELF_X[0] (left side; x = 0 is the leg outer face), y 0..L = world Y - (pinion y - 70),
shelf z 0..6 = world Z from Y_SHELF_Z; leg up to Y_LEG_TOP.  Right side: rotated 180° about Z."""
import params as P, lib
X0, X1 = P.Y_SHELF_X
W, T = X1 - X0, P.Y_PLATE_T
Y0 = P.Y_PLATE_Y[0]
L = P.Y_PLATE_Y[1] - Y0
mx, my = P.PINION_X - X0, -Y0
LEG_H = P.Y_LEG_TOP - P.Y_SHELF_Z
R = P.PINION_PD / 2 + P.PINION["mn"] + 4
holes = [(mx, my, 20.0)] + [(mx, my + s * P.FL15["J"] / 2, 11.0) for s in (-1, 1)] \
      + [(x - X0, y - Y0, 9.0) for x, y in P.Y_SPACERS] + [(mx - R + 3, my + s * 28.0, 4.4) for s in (-1, 1)]
SM = lib.SheetMetal("SM-02", "Y drive shelf", W, L, t=T, flanges=[
        dict(edge="-x", h=LEG_H, a=0, b=L, dir="up", holes=[(my + dy, P.Y_LEG_BOLT_Z - P.Y_SHELF_Z, 11.0, 4.0) for dy in (40.0, 150.0)])],
     holes=holes, qty=2, note="Leg slots vertical ±2 (pinion height). Set mesh with shim washers between leg and SM-01. Bearing 1: 2x M10x35 + nyloc.")
PART = dict(pn="SM-02", name="Y drive shelf (bearing 1)", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, 1 bend, leg {LEG_H:.0f}", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
