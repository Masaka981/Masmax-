"""SM-02 Y drive shelf (upper plate). 6 mm S235, 1 bend: the leg bolts to the gantry side plate SM-01 outer face (2x M10),
the 4:1 planetary gearbox BP-25 bolts up under the shelf (4x M6 from above on PCD 70, spigot in the Ø52.5 bore);
the pinion BP-08 sits on the gearbox output shaft above the shelf.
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
_rb = P.GBOX["pcd"] / 2 / 2 ** 0.5
holes = [(mx, my, P.GBOX["cen"] + 0.5)] + [(mx + a * _rb, my + b * _rb, 6.6) for a in (-1, 1) for b in (-1, 1)] \
      + [(mx - R + 3, my + s * P.GUARD_TAB_Y, 4.4) for s in (-1, 1)]
SM = lib.SheetMetal("SM-02", "Y drive shelf", W, L, t=T, flanges=[
        dict(edge="-x", h=LEG_H, a=0, b=L, dir="up", holes=[(my + dy, P.Y_LEG_BOLT_Z - P.Y_SHELF_Z, 11.0, 4.0) for dy in (40.0, 150.0)])],
     holes=holes, qty=2, note="Leg slots vertical ±2 (pinion height). Set mesh with shim washers between leg and SM-01. Gearbox: 4x M6x16 8.8 from above + Loctite 243; Ø52.5 bore is the spigot fit (ream if needed).")
PART = dict(pn="SM-02", name="Y drive shelf (gearbox mount)", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, 1 bend, leg {LEG_H:.0f}", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
