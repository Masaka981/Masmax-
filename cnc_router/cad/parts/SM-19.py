"""SM-19 X carriage rear plate. Rev C: DOUBLED ACP 2 x 4 mm, flat; steel pads FB-07 on the rear face. Carries the 4 rear X roller units (on the beam rear faces).
Local frame: x 0..220 = world X - (tool x - 110), y 0..338 = world Z - 906, z 0..8 = thickness toward -Y from the outer face
(beam front face + 146); i.e. z = 8 is the inner face."""
import params as P, lib
W = 2 * P.XC_HALF_W
Z0 = P.XC_BOT_Z[0]
L = P.XC_TOP_Z[1] - Z0
cx = W / 2
holes = []
for zc in (P.BEAM_LO_Z0 + P.RT["h"] / 2, P.BEAM_HI_Z0 + P.RT["h"] / 2):
    for s in (-1, 1): holes += lib.ru_holes(cx + s * P.XC_RU_DX, zc - Z0, "x", d=12.5)
holes += [(cx + P.X_NUT_FLANGE_DX, z, 12.5) for z in (1039.5 - Z0, 1110.5 - Z0)]
holes += [(x, z, 10.5) for x in (30.0, cx, W - 30.0) for z in (P.XC_BOT_Z[1] + 15.0 - Z0, P.XC_TOP_Z[0] - 15.0 - Z0)]   # AN-02
SM = lib.SheetMetal("SM-19", "X carriage rear plate", W, L, t=P.XC_T, holes=holes, qty=1, note="DOUBLED ACP, sleeved. Bolted box: 6x M6 to AN-02, 2x M8 to SM-06.")
PART = dict(pn="SM-19", name="X carriage rear plate, doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 8, flat", qty=1,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()
