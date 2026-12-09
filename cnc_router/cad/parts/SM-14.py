"""SM-14 Beam front web strip (between the two beam tubes, flush with their front faces). 3 mm S235, flat.
Local frame: x 0..W = world X from beam start, y 0..L = world Z from lower-tube top."""
import params as P, lib
W = P.BEAM_L
L = P.BEAM_TUBE_PITCH - P.TUBE
zc = (P.BEAM_LO_C + P.BEAM_HI_C) / 2 - (P.BEAM_LO_C + P.TUBE / 2)
bfx = P.XBF_XC - P.BEAM_X0
bkx = P.XBK_X0 + P.BK12["L"] / 2 - P.BEAM_X0
holes = [(bfx, zc - P.BF12["P"] / 2, 7.0), (bfx, zc + P.BF12["P"] / 2, 7.0), (bkx, zc - P.BK12["P"] / 2, 7.0), (bkx, zc + P.BK12["P"] / 2, 7.0)]
SM = lib.SheetMetal("SM-14", "Beam front web strip", W, L, holes=holes, qty=1,
                    note="Ø7 holes take M5 steel rivet nuts for BF12/BK12. Weld flush with tube front faces before machining the rail seats.")
PART = dict(pn="SM-14", name="Beam front web strip", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=1,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()
