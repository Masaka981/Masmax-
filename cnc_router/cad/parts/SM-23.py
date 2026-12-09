"""SM-23 Beam-end backing plate (Rev C, new). 6 mm S235, flat, one per side outside SM-01. The 8 M8 bolts of the beam clips AN-05
pass through clip, ACP side plate (sleeved) and this plate, so the beam moment is carried by steel on both faces of the ACP.
The right-hand plate also carries the X motor U-bracket SM-07, WELDED to its outer face (steel to steel, before assembly).
Local frame: x 0..230 = world Y - (foot centre - 115), y 0..280 = world Z - 935, z 0..6 = thickness, world X outward from the SM-01
outer face (left plate: toward -X)."""
import params as P, lib
W = 2 * P.SM23["half"]; L = P.SM23["z1"] - P.SM23["z0"]
c = W / 2
holes = [(c + (P.X_SCREW_YB - P.FOOT_C_FROM_BF), P.X_SCREW_Z - P.SM23["z0"], 30.0)]
for z0 in (P.BEAM_LO_Z0, P.BEAM_HI_Z0):
    for s in (-1, 1):
        for dz in (13.0, 37.0): holes.append((c + s * (P.RT["b"] / 2 + P.CLIP_Z["leg"] / 2), z0 + dz - P.SM23["z0"], 9.0))
SM = lib.SheetMetal("SM-23", "Beam-end backing plate", W, L, t=P.SM23["t"], holes=holes, qty=2,
                    note="Drill together with SM-01 and the clips (match-drill). Right plate: weld SM-07 on the outer face, pilot concentric to the Ø30.")
PART = dict(pn="SM-23", name="Beam-end backing plate (steel, outside SM-01)", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
