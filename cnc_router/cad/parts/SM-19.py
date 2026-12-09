"""SM-19 X carriage rear plate. 6 mm S235, flat. Carries the 4 rear X roller units (on the beam rear faces).
Local frame: x 0..220 = world X - (tool x - 110), y 0..338 = world Z - 906, z 0..6 = thickness toward -Y from the outer face
(beam front face + 144); i.e. z = 6 is the inner face."""
import params as P, lib
W = 2 * P.XC_HALF_W
Z0 = P.XC_BOT_Z[0]
L = P.XC_TOP_Z[1] - Z0
cx = W / 2
holes = []
for zc in (P.BEAM_LO_Z0 + P.RT["h"] / 2, P.BEAM_HI_Z0 + P.RT["h"] / 2):
    for s in (-1, 1): holes += lib.ru_holes(cx + s * P.XC_RU_DX, zc - Z0, "x")
holes += [(cx + P.X_NUT_DX + 20.0, z, 9.0) for z in (1039.5 - Z0, 1110.5 - Z0)]
holes += [(x, z, 9.0) for x in (30.0, W - 30.0) for z in (18.0, L - 18.0)]
SM = lib.SheetMetal("SM-19", "X carriage rear plate", W, L, t=P.SM_T_HEAVY, holes=holes, qty=1, note="Bolted box: 4x M8 to SM-20 flanges, 2x M8 to SM-06.")
PART = dict(pn="SM-19", name="X carriage rear plate", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=1,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()
