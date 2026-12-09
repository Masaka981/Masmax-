"""SM-05 X carriage front plate. Rev C: DOUBLED ACP 2 x 4 mm, flat; steel pads FB-07 on the front face behind each roller unit. Front wall of the X carriage box (with SM-19 rear, SM-20 top and bottom):
carries the 4 front X roller units (on the beam front faces), the Z spine FB-03 (4x M10) and the Z home sensor.
Local frame: x 0..220 = world X - (tool x - 110), y 0..494 = world Z - 906, z 0..8 = thickness toward -Y (z = 0 at the
inner face, beam front face - 38). Joined to SM-20 by the corner angles AN-02 (no flanges, no welds)."""
import params as P, lib
W = 2 * P.XC_HALF_W
Z0 = P.XC_BOT_Z[0]
L = P.XC_FRONT_Z1 - Z0
cx = W / 2
holes = []
for zc in (P.BEAM_LO_Z0 + P.RT["h"] / 2, P.BEAM_HI_Z0 + P.RT["h"] / 2):
    for s in (-1, 1): holes += lib.ru_holes(cx + s * P.XC_RU_DX, zc - Z0, "x", d=12.5)
SPINE_Z = (1040.0, 1110.0, 1290.0, 1350.0)
holes += [(cx, z - Z0, 14.5) for z in SPINE_Z]                                            # Z spine bolts (2 inside the box, 2 above it)
holes += [(cx + P.X_NUT_DX + 20.0, z, 12.5) for z in (1039.5 - Z0, 1110.5 - Z0)]            # nut plate SM-06 front flange
holes += [(x, z, 10.5) for x in (30.0, cx, W - 30.0) for z in (P.XC_BOT_Z[1] + 15.0 - Z0, P.XC_TOP_Z[0] - 15.0 - Z0)]   # AN-02 corner angles (M6)
holes += [(cx + P.ZLIM_SENSOR_DX, P.ZLIM_SENSOR_Z - Z0, 12.5)]                              # Z home sensor (M12)
SM = lib.SheetMetal("SM-05", "X carriage front plate", W, L, t=P.XC_T, holes=holes, qty=1,
                    note="DOUBLED ACP 2x4 bonded, all holes sleeved (HW-14). Bolt the Z spine (FB-03) on BEFORE the carriage is closed around the beam (2 of the 4 bolts are inside the box).")
PART = dict(pn="SM-05", name="X carriage front plate, doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 8, flat", qty=1,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()
