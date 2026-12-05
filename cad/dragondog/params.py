"""DragonDog: single source of truth for every dimension (mm).

Every value carries a tag:
  GIVEN    supplied in the design brief / confirmed by the owner
  STD      catalogue nominal, still to be checked on the real part
  PROV     provisional engineering choice or placeholder, MUST be confirmed
  DERIVED  computed from the values above (never edit directly)

Frame: X forward, Y left, Z up. Origin = body centreline, underside of the hip
stations. Hip axes are parallel to Y.
"""
from collections import OrderedDict

REGISTRY = OrderedDict()


def p(name, value, tag, note=""):
    assert tag in ("GIVEN", "STD", "PROV", "DERIVED"), tag
    REGISTRY[name] = (value, tag, note)
    return value


# ----------------------------------------------------------------- brief
BODY_LEN = p("BODY_LEN", 280.0, "GIVEN", "main body only (owner, Q3)")
BODY_WID = p("BODY_WID", 105.0, "GIVEN", "main body width")
THIGH_LEN = p("THIGH_LEN", 75.0, "GIVEN", "hip axis -> knee pivot (owner, Q2)")
PCB_L = p("PCB_L", 105.0, "GIVEN", "main PCB long side")
PCB_W = p("PCB_W", 70.0, "GIVEN", "main PCB short side")

# ----------------------------------------------------------------- 608 bearing
BRG_D = p("BRG_D", 22.0, "STD", "608 outer diameter (M10)")
BRG_d = p("BRG_d", 8.0, "STD", "608 bore (M10)")
BRG_B = p("BRG_B", 7.0, "STD", "608 width (M10)")
BRG_INNER_LAND = p("BRG_INNER_LAND", 11.0, "PROV", "max OD of parts touching the inner race only")
BRG_OUTER_LAND = p("BRG_OUTER_LAND", 19.0, "PROV", "housing shoulder ID: touches outer race only")

# ----------------------------------------------------------------- MG996R
SV_L = p("SV_L", 40.7, "STD", "case length (M1)")
SV_W = p("SV_W", 19.7, "STD", "case width (M1)")
SV_H_CASE = p("SV_H_CASE", 37.0, "PROV", "case bottom -> case top (M2)")
SV_H_SPLINE = p("SV_H_SPLINE", 42.9, "STD", "case bottom -> spline top (M3)")
SV_EAR_LEN = p("SV_EAR_LEN", 54.5, "STD", "overall length across ears (M4)")
SV_EAR_T = p("SV_EAR_T", 2.5, "PROV", "ear thickness (M4)")
SV_EAR_Z = p("SV_EAR_Z", 27.0, "PROV", "case bottom -> ear underside (M4)")
SV_SPLINE_OFF = p("SV_SPLINE_OFF", 10.0, "PROV", "spline centre -> nearest case end (M6)")
HORN_D = p("HORN_D", 24.0, "PROV", "round disc horn diameter (M8)")
HORN_ABOVE_SPLINE = p("HORN_ABOVE_SPLINE", 2.0, "PROV", "horn outer face above spline top (M8)")
HORN_SCREW_HEAD_H = p("HORN_SCREW_HEAD_H", 2.6, "PROV", "horn centre-screw head height (M8)")
HORN_SCREW_HEAD_D = p("HORN_SCREW_HEAD_D", 6.0, "PROV", "horn centre-screw head dia (M8)")
HORN_HOLE_R = p("HORN_HOLE_R", 7.5, "PROV", "radius of horn holes used by coupler screws (M8)")

# ----------------------------------------------------------------- fasteners
M6_HEAD_AF = p("M6_HEAD_AF", 10.0, "STD", "ISO 4017 M6 hex head across flats")
M6_HEAD_H = p("M6_HEAD_H", 4.0, "STD", "M6 hex head height")
M6_NUT_AF = p("M6_NUT_AF", 10.0, "STD", "ISO 4032 M6 nut across flats")
M6_NUT_H = p("M6_NUT_H", 5.2, "STD", "ISO 4032 M6 nut height")
HIP_BOLT_L = p("HIP_BOLT_L", 30.0, "PROV", "hip bolt: M6x30 ISO 4017 (fully threaded OK)")
SLEEVE_OD = p("SLEEVE_OD", 8.0, "PROV", "8 mm OD metal tube = true bearing seat (ID >= 6.1)")
SLEEVE_ID = p("SLEEVE_ID", 6.2, "PROV", "tube ID")
INSERT_M3_HOLE = p("INSERT_M3_HOLE", 4.0, "PROV", "M3 heat-set insert hole (coupon)")
INSERT_M3_DEPTH = p("INSERT_M3_DEPTH", 4.6, "PROV", "M3x4 heat-set insert hole depth")
M3_CLR = p("M3_CLR", 3.4, "STD", "M3 clearance hole")
M2_CLR = p("M2_CLR", 2.2, "STD", "M2 clearance hole")

# ----------------------------------------------------------------- printing fits
FIT_BRG_BORE = p("FIT_BRG_BORE", 22.10, "PROV", "CAD bore for 608 press fit - set from coupon")
FIT_SLIDE = p("FIT_SLIDE", 0.25, "PROV", "per-side clearance for sliding/locating fits")
FIT_HEX = p("FIT_HEX", 0.2, "PROV", "added to hex across-flats for captive pockets")
FIT_SLEEVE = p("FIT_SLEEVE", 8.10, "PROV", "CAD hole for 8 mm sleeve ends")
WALL = p("WALL", 3.0, "PROV", "general wall")

# ----------------------------------------------------------------- hip joint stack (along Y, left side)
SERVO_CENTRE_GAP = p("SERVO_CENTRE_GAP", 2.0, "PROV", "rib between L/R hip servo backs")
Y_SV_BOTTOM = p("Y_SV_BOTTOM", SERVO_CENTRE_GAP / 2, "DERIVED")
Y_SPLINE_TOP = p("Y_SPLINE_TOP", Y_SV_BOTTOM + SV_H_SPLINE, "DERIVED")
Y_HORN = p("Y_HORN", Y_SPLINE_TOP + HORN_ABOVE_SPLINE, "DERIVED", "horn outer face")
STATION_WALL_T = p("STATION_WALL_T", 5.0, "PROV", "station side wall (holds M3 inserts)")
Y_WALL_OUT = p("Y_WALL_OUT", BODY_WID / 2, "DERIVED")
Y_WALL_IN = p("Y_WALL_IN", Y_WALL_OUT - STATION_WALL_T, "DERIVED")
SPIGOT_D = p("SPIGOT_D", 30.0, "PROV", "cartridge locating spigot")
SPIGOT_L = p("SPIGOT_L", 1.5, "PROV", "spigot / counterbore depth")
CPL_RECESS = p("CPL_RECESS", HORN_SCREW_HEAD_H + 0.3, "DERIVED", "coupler recess over horn screw head")
CPL_FLOOR = p("CPL_FLOOR", 2.5, "PROV", "coupler floor outboard of nut")
CPL_D = p("CPL_D", 20.0, "PROV", "coupler OD")
NOSE = p("NOSE", 0.5, "PROV", "inner-race contact nose length")
Y_NUT0 = p("Y_NUT0", Y_HORN + CPL_RECESS, "DERIVED", "nut inner face")
Y_CPL_END = p("Y_CPL_END", Y_NUT0 + M6_NUT_H + CPL_FLOOR, "DERIVED")
Y_B1 = p("Y_B1", Y_CPL_END + NOSE, "DERIVED", "inner bearing inner face")
SHOULDER = p("SHOULDER", 4.0, "PROV", "housing shoulder between bearings")
PRELOAD = p("PRELOAD", 0.1, "PROV", "spacer shorter than shoulder by this")
Y_B2 = p("Y_B2", Y_B1 + BRG_B + SHOULDER, "DERIVED", "outer bearing inner face")
Y_CART_END = p("Y_CART_END", Y_B2 + BRG_B, "DERIVED", "cartridge outer face = outer bearing outer face")
HUB_GAP = p("HUB_GAP", 0.8, "PROV", "hub to cartridge end clearance")
Y_HUB0 = p("Y_HUB0", Y_CART_END + HUB_GAP, "DERIVED")
Y_HEAD = p("Y_HEAD", Y_NUT0 + 0.2 + HIP_BOLT_L, "DERIVED", "bolt head bearing face (bolt end 0.2 into nut)")
Y_HUB1 = p("Y_HUB1", Y_HEAD + M6_HEAD_H + 0.2, "DERIVED", "hub outer face")
SLEEVE_SOCKET = p("SLEEVE_SOCKET", 1.5, "PROV", "sleeve end socket depth in coupler/hub noses")
SLEEVE_L = p("SLEEVE_L", (Y_CART_END - Y_B1) + 2 * SLEEVE_SOCKET - 0.2, "DERIVED")
CART_FLANGE = p("CART_FLANGE", 38.0, "PROV", "square flange size")
CART_FLANGE_T = p("CART_FLANGE_T", 3.0, "PROV")
CART_SCREW = p("CART_SCREW", 13.5, "PROV", "flange screw offset (x,z) from axis")
CART_OD = p("CART_OD", 30.0, "PROV")

# ----------------------------------------------------------------- hip station
HIP_Z = p("HIP_Z", 20.0, "PROV", "hip axis height above station underside")
STATION_H = p("STATION_H", 40.0, "PROV")
POCKET_CLR = p("POCKET_CLR", 0.2, "PROV", "servo pocket per-side clearance")
STN_END_WALL = p("STN_END_WALL", 4.0, "PROV")
# servo long axis along X; spline end towards the body end
ST_X_FRONT = p("ST_X_FRONT", SV_SPLINE_OFF + (SV_EAR_LEN - SV_L) / 2 + STN_END_WALL, "DERIVED",
               "station local: axis -> outer end face")
ST_X_BACK = p("ST_X_BACK", (SV_L - SV_SPLINE_OFF) + (SV_EAR_LEN - SV_L) / 2 + STN_END_WALL, "DERIVED",
              "station local: axis -> inner end face")
STATION_LEN = p("STATION_LEN", ST_X_FRONT + ST_X_BACK, "DERIVED")
HIP_X = p("HIP_X", BODY_LEN / 2 - ST_X_FRONT, "DERIVED", "hip axis x (front +, rear -)")
TRAY_LEN = p("TRAY_LEN", BODY_LEN - 2 * STATION_LEN, "DERIVED")
CAP_T = p("CAP_T", 3.0, "PROV", "station top cap")

# ----------------------------------------------------------------- thigh (knee mount pending M12-M18)
HUB_D = p("HUB_D", 34.0, "PROV")
KNEE_BOSS_D = p("KNEE_BOSS_D", 16.0, "PROV")
KNEE_PIN_HOLE = p("KNEE_PIN_HOLE", 4.1, "PROV", "for 4 mm OD brass tube bushing (M18)")
HIP_SWING = p("HIP_SWING", 90.0, "PROV", "+/- range checked in sweep")

# ----------------------------------------------------------------- electronics (M24-M27 pending)
PCB_T = p("PCB_T", 1.6, "PROV", "PCB thickness (M24)")
PCB_UNDER = p("PCB_UNDER", 5.0, "PROV", "clearance below PCB for solder joints (M24)")
BUCK_L = p("BUCK_L", 51.0, "PROV", "XL4015 module length (M26)")
BUCK_W = p("BUCK_W", 26.0, "PROV", "XL4015 module width (M26)")
HC05_L = p("HC05_L", 37.5, "PROV", "HC-05 length (M27)")
HC05_W = p("HC05_W", 16.0, "PROV", "HC-05 width (M27)")
PCB_X0 = p("PCB_X0", -(BODY_LEN / 2 - 62.5) + 3.0 + 8.0, "PROV", "PCB rear edge x (tray frame)")
PCB_Y0 = p("PCB_Y0", -(BODY_WID / 2) + 3.0 + 1.0, "PROV", "PCB right edge y")
PCB_PILLAR_X = (PCB_X0 - 4.0, PCB_X0 + PCB_L + 4.0)
PCB_PILLAR_Y = (PCB_Y0 + 10.0, PCB_Y0 + PCB_W - 10.0)
BUCK_PLANE_Y = p("BUCK_PLANE_Y", BODY_WID / 2 - 3.0 - 3.5, "PROV", "buck PCB plane (vertical), solder side to wall")
BUCK_X0 = (-(BODY_LEN / 2 - 62.5) + 3.0 + 6.0, -(BODY_LEN / 2 - 62.5) + 3.0 + 6.0 + 51.0 + 12.0)
HC05_X0 = p("HC05_X0", (BODY_LEN / 2 - 62.5) - 3.0 - 4.0 - 16.0, "PROV")
HC05_Y0 = p("HC05_Y0", -(BODY_WID / 2) + 3.0 + 4.0, "PROV")
RIDGE_TAB_X = tuple(-55.0 + i * 27.5 for i in range(5))
GUIDE_SLOT = p("GUIDE_SLOT", PCB_T + 0.4, "DERIVED", "card-guide groove width")


def report():
    lines = ["| Name | Value | Tag | Note |", "|---|---|---|---|"]
    for k, (v, t, n) in REGISTRY.items():
        lines.append(f"| {k} | {v:.2f} | {t} | {n} |")
    return "\n".join(lines)
