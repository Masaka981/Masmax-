"""SM-03 Y drive shelf gusset (2 per shelf, at its front and rear edges). Rev C3: cut from flat bar 40x6 (no sheet), triangle
with a 12 mm chamfer at the heel (clears the root fillet of the angle SM-02), welded in the corner
between the shelf top and the leg of SM-02.
Local frame: triangle legs along +x (shelf, world +X) and +y (leg, world +Z), thickness +z (world -Y)."""
import params as P, lib
S = P.GS_Z0 - (P.Y_SHELF_Z + P.Y_PLATE_T)   # 38: up to the side-plate bottom
T, C = 6.0, 12.0
SM = lib.SheetMetal("SM-03", "Y drive shelf gusset", S, S, t=T, outline=[(C, 0), (S, 0), (0, S), (0, C)], qty=4,
                    note="Cut from flat bar 40x6 (2 triangles per 40 mm of bar, saw on the diagonal), chamfer the heel 12 mm. Fillet weld both sides to SM-02 inside corner, at the two Y edges of the shelf.")
PART = dict(pn="SM-03", name="Y drive shelf gusset", material="S235 flat bar 40x6 (bar stock, no sheet)", size=f"{S:.0f} x {S:.0f} triangle from 40x6", qty=4,
            source="Fabricate", subassy="SA-2 Y gantry", kind="bar")
PART["stock"], PART["cuts"] = 'S235 flat bar 40x6', [(40, 0.5)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()
