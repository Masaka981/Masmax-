"""SM-01 Gantry side plate (outer). Rev C: DOUBLED ACP (2 x 4 mm Alucobond-type panel, bonded face to face), CNC-routed, flat.
One per side, identical (left plate shown; the right plate is the same part, slid along X). No welding: the twin beam is
bolted through it with 4 clips AN-05 per tube end into the steel backing plate SM-23 outside; the top plate SM-04 hangs on the
corner angle AN-01; the anti-lift angle SM-17 and the Y drive leg SM-02 share the 4 M10 bolts at z 763; the sloped edges are
stiffened by the steel angles AN-04. Every hole gets a steel compression sleeve HW-14 (8.0 long).
Local frame: x 0..420 = world Y - (foot centre - 210), y 0..564 = world Z - 736, plate z 0..8 = world X from the outer face
(-196) inward (left side)."""
import math
import params as P, lib
H0 = P.GS_Z0                                     # 736 plate bottom
W = 2 * P.GS_HALF
KN = P.GS_KNEE_Z - H0
TOP = P.GS_PLATE_TOP - H0
c = P.GS_HALF
OUTLINE = [(0, 0), (W, 0), (W, KN), (c + P.GS_TOP_HALF, TOP), (c - P.GS_TOP_HALF, TOP), (0, KN)]
zr = P.GS_SIDE_RU_Z - H0
holes = [(c + (P.X_SCREW_YB - P.FOOT_C_FROM_BF), P.X_SCREW_Z - H0, 30.0)]                     # X screw / coupler clearance
for s in (-1, 1): holes += lib.ru_holes(c + s * P.RU_STATION_Y, zr, "x", d=12.5)              # outer Y roller units (sleeve OD 12)
holes += [(c + s * dy, P.Y_LEG_BOLT_Z - H0, 14.5) for s in (-1, 1) for dy in (40.0, 150.0)]   # Y drive leg + SM-17 flange (M10, sleeve 14)
holes += [(c + s * 10.0, P.XLIM_TAB_Z + P.SM_T_LIGHT - 15.0 - H0, 8.5) for s in (-1, 1)]      # SM-15 X limit tab (M5, sleeve 8)
holes += [(c + y, P.GS_TOP_Z - 15.0 - H0, 10.5) for y in P.GS_CORNER_YS]                       # AN-01 corner angle (M6, sleeve 10)
for z0 in (P.BEAM_LO_Z0, P.BEAM_HI_Z0):                                                        # AN-05 beam clips -> SM-23 (M8, sleeve 12)
    for s in (-1, 1):
        for dz in (13.0, 37.0): holes.append((c + s * (P.RT["b"] / 2 + P.CLIP_Z["leg"] / 2), z0 + dz - H0, 12.5))
# AN-04 edge angles: 3 bolts along each sloped edge, 18 mm in from the edge
L_e = math.hypot(P.GS_HALF - P.GS_TOP_HALF, TOP - KN)
for side in (-1, 1):
    p0 = (c + side * P.GS_HALF, KN); p1 = (c + side * P.GS_TOP_HALF, TOP)
    d = ((p1[0] - p0[0]) / L_e, (p1[1] - p0[1]) / L_e)
    nx, ny = (d[1], -d[0]) if side > 0 else (-d[1], d[0])          # in-plane normal pointing into the plate
    if (c - p0[0]) * nx < 0: nx, ny = -nx, -ny
    for k in (0.15, 0.5, 0.85):
        sk = P.AN04_START + P.AN04_L * k
        holes.append((p0[0] + d[0] * sk + nx * 18.0, p0[1] + d[1] * sk + ny * 18.0, 8.5))
SM = lib.SheetMetal("SM-01", "Gantry side plate", W, TOP, t=P.GS_T, outline=OUTLINE, holes=holes, qty=2,
     note="DOUBLED ACP 2x4 bonded. Route both sheets together, bond, then drill. Sleeve every hole (HW-14). NO welding.")
PART = dict(pn="SM-01", name="Gantry side plate (outer), doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {TOP:.0f} x 8, flat, tapered", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
