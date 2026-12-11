"""SM-17 Anti-lift angle. Rev C3: cut from equal angle 80x80x6 (no sheet; 75x75x6 also fits, base then 75), L = 360, base trimmed to 76, flange to 46. The base carries 2 roller units that run on
the underside of the rail tube's outboard overhang; the up-flange lies on the SM-01 inner face and is clamped by the same 4 M10
bolts as the Y drive leg SM-02 (outside) + 2 M8: steel - ACP (sleeved) - steel sandwich, no welding.
Local frame: x 0..76 = world X + 188 (left side), y 0..360 = world Y - (foot centre - 180), z 0..6 = world Z from 736; flange
on the -x edge, up. Right side: rotated 180° about Z."""
import params as P, lib
W = P.GS_STRIP_X1 - P.GS_OUT_IN
L = 360.0
holes = []
for s in (-1, 1): holes += lib.ru_holes(P.GS_ANTI_RU_X - P.GS_OUT_IN, L / 2 + s * P.RU_STATION_Y, "y")
fh = [(L / 2 + s * dy, P.Y_LEG_BOLT_Z - P.GS_Z0, 11.0) for s in (-1, 1) for dy in (40.0, 150.0)]
SM = lib.SheetMetal("SM-17", "Anti-lift angle", W, L, t=P.GS_STRIP_T, holes=holes, flanges=[dict(edge="-x", h=P.GS_FLANGE_H, a=0, b=L, dir="up", holes=fh)],
                    qty=2, note="Angle 80x80x6, saw L 360, trim base to 76 and flange to 46. Flange UP. 4x M10 through SM-02 leg + SM-01 (sleeved) + flange. Units hang below (bolts from above).")
PART = dict(pn="SM-17", name="Anti-lift roller angle", material="S235 equal angle 80x80x6 (bar stock, no sheet)", size=f"L80x80x6 L={L:.0f}, legs trimmed {W:.0f} / {P.GS_FLANGE_H:.0f}", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="bar")
PART["stock"], PART["cuts"] = 'S235 angle 80x80x6', [(360, 1)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()
