"""SM-01 Gantry side plate (outer). 6 mm S235, laser cut, flat. One per side, identical (left plate shown; the right
plate is the same part, slid along X). The tapered "A" profile carries the twin beam (welded to its inner face), the
X motor U-bracket SM-07 (welded to the right plate's outer face), the Y drive leg SM-02 (2x M10) and the outer Y rollers.
Local frame: x 0..420 = world Y - (foot centre - 210), y 0..564 = world Z - 736, plate z 0..6 = world X from the outer face
(-194) inward (left side)."""
import params as P, lib
H0 = P.GS_STRIP_Z - P.GS_T                       # 736 plate bottom
W = 2 * P.GS_HALF
KN = P.GS_KNEE_Z - H0
TOP = P.GS_PLATE_TOP - H0
c = P.GS_HALF
OUTLINE = [(0, 0), (W, 0), (W, KN), (c + P.GS_TOP_HALF, TOP), (c - P.GS_TOP_HALF, TOP), (0, KN)]
zr = P.GS_SIDE_RU_Z - H0
holes = [(c + (P.X_SCREW_YB - P.FOOT_C_FROM_BF), P.X_SCREW_Z - H0, 30.0)]                     # X screw / coupler clearance
for s in (-1, 1): holes += lib.ru_holes(c + s * P.RU_STATION_Y, zr, "x")                    # outer Y roller units
holes += [(c + s * dy, P.Y_LEG_BOLT_Z - H0, 11.0) for s in (-1, 1) for dy in (40.0, 150.0)]   # Y drive leg, both hands
holes += [(c + s * 10.0, P.XLIM_TAB_Z + P.SM_T_LIGHT - 15.0 - H0, 5.5) for s in (-1, 1)]                       # SM-15 X limit tab
SM = lib.SheetMetal("SM-01", "Gantry side plate", W, TOP, t=P.GS_T, outline=OUTLINE, holes=holes, qty=2,
     note="Weld beam tubes FR-10 (fillet all round), top plate SM-04, end plates SM-12, web SM-14, strip SM-17, stiffeners FB-02 to the inner face.")
PART = dict(pn="SM-01", name="Gantry side plate (outer)", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {TOP:.0f}, flat, tapered", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
