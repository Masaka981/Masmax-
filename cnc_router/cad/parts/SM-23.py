"""SM-23 Beam-end backing bar. Rev C3 (no steel sheet): flat bar 50x6, L = 230, TWO per side (one opposite each beam tube),
outside SM-01. The 4 M8 bolts of the two beam clips AN-05 at that tube pass through clip, ACP side plate (sleeved) and this bar,
so the beam moment is carried by steel on both faces of the ACP.
2 extra Ø9 holes with an M8 nut welded on the outer face carry the X motor-plate standoffs HW-19 (used on the right-hand bars;
drill them on all 4 bars so the bars are identical).
Local frame: x 0..230 = world Y - (foot centre - 115), y 0..50 = world Z - beam tube bottom, z 0..6 = thickness, outward."""
import params as P, lib
W, L = 2 * P.SM23["half"], P.SM23["w"]
c = W / 2
holes = [(c + s * (P.RT["b"] / 2 + P.CLIP_Z["leg"] / 2), dz, 9.0) for s in (-1, 1) for dz in (13.0, 37.0)]
holes += [(c + s * P.XMP["so_dy"], P.XMP["so_dz"], 9.0) for s in (-1, 1)]
SM = lib.SheetMetal("SM-23", "Beam-end backing bar", W, L, t=P.SM23["t"], holes=holes, qty=4,
                    note="Flat bar 50x6, saw L 230. Match-drill with SM-01 and the clips. Weld an M8 nut over each of the 2 middle holes (outer face).")
PART = dict(pn="SM-23", name="Beam-end backing bar (flat bar, outside SM-01)", material="S235 flat bar 50x6 (bar stock, no sheet)", size=f"50x6 L={W:.0f}", qty=4,
            source="Fabricate", subassy="SA-2 Y gantry", kind="bar")
PART["stock"], PART["cuts"] = 'S235 flat bar 50x6', [(230, 1)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()
