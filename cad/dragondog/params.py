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
SV_W = p("SV_W", 20.0, "STD", "case width (user drawings: 20)")
SV_H_CASE = p("SV_H_CASE", 37.0, "PROV", "case bottom -> case top (M2)")
SV_H_SPLINE = p("SV_H_SPLINE", 42.9, "STD", "case bottom -> spline top (M3)")
SV_EAR_LEN = p("SV_EAR_LEN", 53.4, "STD", "overall length across ears (user drawing 2: 53.4; drawing 1: 52.8)")
SV_EAR_T = p("SV_EAR_T", 2.5, "STD", "ear thickness (user drawing 2)")
SV_EAR_Z = p("SV_EAR_Z", 26.7, "STD", "case bottom -> ear underside (user drawing 2: 26.7; drawing 1: 26.5)")
SV_HOLE_L = p("SV_HOLE_L", 48.0, "STD", "ear hole pitch along the case (drawings 47.8 / 48.2 -> mount holes slotted +/-0.4)")
SV_HOLE_W = p("SV_HOLE_W", 10.0, "STD", "ear hole pitch across the case (drawings 10.2 / 9.9)")
SV_HOLE_D = p("SV_HOLE_D", 4.4, "STD", "ear hole diameter (drawing 2); fixed with M3 screws + nuts")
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
M3_NUT_AF = p("M3_NUT_AF", 5.5, "STD", "ISO 4032 M3 nut across flats")
M3_NUT_H = p("M3_NUT_H", 2.4, "STD", "ISO 4032 M3 nut height")
M3_TRAP_AF = p("M3_TRAP_AF", 5.8, "PROV", "printed M3 nut trap across flats (coupon)")
M3_TRAP_T = p("M3_TRAP_T", 2.7, "PROV", "printed M3 nut trap / slot thickness (coupon)")
M3_HEAD_D = p("M3_HEAD_D", 5.5, "STD", "M3 socket head diameter (ISO 4762)")
M3_HEAD_H = p("M3_HEAD_H", 3.0, "STD", "M3 socket head height")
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
SPIGOT_D = p("SPIGOT_D", 30.0, "PROV", "locating spigot (stage 1-4 cartridge; unused since stage 5)")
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
Y_CART_END = p("Y_CART_END", Y_B2 + BRG_B, "DERIVED", "boss outer face = outer bearing outer face (stage 5: no cartridge)")
HUB_GAP = p("HUB_GAP", 0.8, "PROV", "hub to boss end clearance")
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
STN_END_WALL = p("STN_END_WALL", 6.0, "PROV", "station inner end wall (stage 5: holds tray and cap inserts clear of the servo pockets)")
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
# ================================================================= 3-DOF LEG ARCHITECTURE (stage 2)
# Abduction (hip roll) servo: in the body station, standing (long axis Z), output along +X.
# It re-uses the stage-1 joint stack (J frame: axis = Yj) rotated so Yj -> body X.
Y_A = p("Y_A", 33.0, "PROV", "abduction axis lateral position |y|")
Z_A = p("Z_A", HIP_Z, "DERIVED", "abduction & hip-pitch axis height")
J_INSET = p("J_INSET", 14.0, "PROV", "stage 5: abduction stack moved into the station; the 608 pair sits in the station end wall")
X_J0 = p("X_J0", BODY_LEN / 2 - Y_WALL_OUT - J_INSET, "DERIVED", "J-frame Yj=0 maps to this body x (front)")
STN_H = p("STN_H", 61.0, "PROV", "station / body height (standing abduction servos with ears)")
X_HSG0 = p("X_HSG0", X_J0 + Y_B1 - 3.0, "DERIVED", "stage 5: thick station end wall (608 housings) starts here")
X_EW_IN = p("X_EW_IN", BODY_LEN / 2 - STATION_WALL_T, "DERIVED", "end wall inner face between the housings")
X_SV_BOT = p("X_SV_BOT", X_J0 + Y_SV_BOTTOM, "DERIVED", "abduction servo case bottom x")
STN_LEN = p("STN_LEN", BODY_LEN / 2 - (X_SV_BOT - STN_END_WALL), "DERIVED", "station length")
TRAY_LEN2 = p("TRAY_LEN2", BODY_LEN - 2 * STN_LEN, "DERIVED")
X_HUB1 = p("X_HUB1", X_J0 + Y_HUB1, "DERIVED", "shoulder-bracket hub outer face")
HOLDER_WALL = p("HOLDER_WALL", 2.5, "PROV")
# stage 4 (Go2-style side shoulders): the hip-pitch servo lies flat (long axis X, case towards +X, output +Y)
# in a pod BESIDE the body corner; the hip axis is inside the 280 mm body length on every leg.
X_H = p("X_H", 132.0, "PROV", "hip-pitch axis |x| (stage 4: beside the body corner, was 183.25 in front of it)")
W_STN = p("W_STN", 47.5, "PROV", "station half-width beside the leg pods (body narrows from 52.5 here)")
YS0 = p("YS0", 60.0, "PROV", "hip-pitch servo case bottom |y| (pod clears the W_STN station wall over the abduction range)")
# hip-pitch / knee stacks (left leg, along +Y)
Y_T0 = p("Y_T0", YS0 + SV_H_SPLINE + HORN_ABOVE_SPLINE, "DERIVED", "thigh inner face = hip horn face")
THIGH_T = p("THIGH_T", 10.0, "PROV", "thigh plate thickness")
Y_T1 = p("Y_T1", Y_T0 + THIGH_T, "DERIVED")
NOSE2 = p("NOSE2", 1.5, "PROV", "inner-race nose on thigh (hip & knee)")
LIP = p("LIP", 1.0, "PROV", "608 retaining lip in cheek/shank")
Y_BRG = p("Y_BRG", Y_T1 + NOSE2, "DERIVED", "608 inner face (hip cheek & knee)")
Y_P0 = p("Y_P0", Y_BRG - LIP, "DERIVED", "cheek / shank plane inner face")
Y_P1 = p("Y_P1", Y_BRG + BRG_B, "DERIVED", "cheek / shank plane outer face")
WASHER_T = p("WASHER_T", 1.6, "STD", "M6 washer DIN 433 (OD 11)")
NYLOC6_H = p("NYLOC6_H", 6.0, "STD", "M6 nyloc DIN 985")
L2_BOLT = p("L2_BOLT", 25.0, "PROV", "hip-pitch bolt M6x25 ISO 4017 / knee bolt M6x25 ISO 4762")
KNEE_HEAD_D = p("KNEE_HEAD_D", 10.0, "STD", "ISO 4762 M6 socket head dia")
KNEE_HEAD_H = p("KNEE_HEAD_H", 6.0, "STD", "ISO 4762 M6 socket head height")
D_KS_NEAR = p("D_KS_NEAR", 24.5, "PROV", "knee-servo case end distance from hip axis (clearance)")
D_KS = p("D_KS", D_KS_NEAR + SV_SPLINE_OFF, "DERIVED", "knee-servo axis distance from hip axis")
YK0 = p("YK0", Y_T0 - SV_EAR_Z - SV_EAR_T, "DERIVED", "knee servo case bottom y (ears on thigh inner face)")
Y_KHORN = p("Y_KHORN", YK0 + SV_H_SPLINE + HORN_ABOVE_SPLINE, "DERIVED", "knee horn outer face")
CRANK_T = p("CRANK_T", 3.5, "PROV")
CRANK_R = p("CRANK_R", 16.0, "PROV", "parallelogram crank radius (servo and shank)")
BETA = p("BETA", 175.0, "PROV", "shank crank angle from shank axis (deg)")
Y_CPL0 = p("Y_CPL0", max(Y_KHORN + CRANK_T, Y_P1) + 0.5, "DERIVED", "coupler inner face")
COUPLER_T = p("COUPLER_T", 4.0, "PROV")
# link lengths (kinematic)
L2 = p("L2", THIGH_LEN, "GIVEN", "thigh: hip-pitch axis -> knee axis")
L3 = p("L3", 80.0, "PROV", "shank: knee axis -> foot centre (M13)")
FOOT_D = p("FOOT_D", 20.0, "PROV", "rubber foot cap diameter")
L1 = p("L1", (Y_P0 + Y_P1) / 2 - Y_A, "DERIVED", "lateral hip link: abduction axis -> leg plane")
HOME = (0.0, 40.0, -80.0)   # theta1, theta2, theta3 (deg); stage 4 knee-back stance, foot under the hip axis
PCB_X0 = p("PCB_X0", -PCB_L / 2, "PROV", "PCB rear edge x (stage 5: centred in the rounded tray)")
PCB_Y0 = p("PCB_Y0", -PCB_W / 2, "PROV", "PCB right edge y (centred)")
PCB_LIFT = p("PCB_LIFT", 4.0, "PROV", "stage 5: PCB raised above the curved belly floor")
PCB_PILLAR_X = (PCB_X0 - 4.0, PCB_X0 + PCB_L + 4.0)
PCB_PILLAR_Y = (PCB_Y0 + 10.0, PCB_Y0 + PCB_W - 10.0)
SHELF_Z = p("SHELF_Z", 34.0, "PROV", "stage 5: top of the electronics shelf (bucks + HC-05 above the PCB)")
SHELF_T = p("SHELF_T", 2.5, "PROV", "electronics shelf thickness")
BUCK_XY = ((-58.0, -29.0), (-58.0, 3.0))   # stage 5: XL4015 lying on the shelf, side by side (x0, y0), long side along X
HC05_X0 = p("HC05_X0", 44.0, "PROV", "stage 7: HC-05 moved in front of the battery, turned ACROSS the body (long side along Y): x of its rear edge")
HC05_Y0 = p("HC05_Y0", -HC05_L / 2, "PROV", "stage 7: HC-05 y of its right end (pins at the +Y end)")
RIDGE_TAB_X = tuple(-50.0 + i * 25.0 for i in range(5))
GUIDE_SLOT = p("GUIDE_SLOT", PCB_T + 0.4, "DERIVED", "card-guide groove width")


def report():
    lines = ["| Name | Value | Tag | Note |", "|---|---|---|---|"]
    for k, (v, t, n) in REGISTRY.items():
        lines.append(f"| {k} | {v:.2f} | {t} | {n} |")
    return "\n".join(lines)

# ================================================================= HEAD (2-DOF, 2 x SG90) and TAIL (passive) - stage 3
SG_L = p("SG_L", 22.5, "STD", "SG90 case length (M11)")
SG_W = p("SG_W", 11.8, "STD", "SG90 case width (M11)")
SG_H = p("SG_H", 22.7, "STD", "SG90 case bottom -> case top (M11)")
SG_H_SPL = p("SG_H_SPL", 26.7, "PROV", "SG90 case bottom -> spline top (M11)")
SG_EAR_LEN = p("SG_EAR_LEN", 32.2, "STD", "SG90 length across ears (M11)")
SG_EAR_Z = p("SG_EAR_Z", 15.9, "PROV", "SG90 case bottom -> ear underside (M11)")
SG_EAR_T = p("SG_EAR_T", 2.5, "PROV", "SG90 ear thickness (M11)")
SG_SPL_OFF = p("SG_SPL_OFF", 5.9, "PROV", "SG90 spline centre -> nearest case end (M11)")
SG_HORN_T = p("SG_HORN_T", 1.5, "PROV", "SG90 horn plate thickness")
NECK_X = p("NECK_X", 150.0, "PROV", "yaw axis x")
NECK_Z0 = p("NECK_Z0", STN_H + CAP_T, "DERIVED", "neck base plate underside = front cap top")
YAW_SPL_Z = p("YAW_SPL_Z", 100.0, "PROV", "yaw servo spline top z")
YAW_SV_Z0 = p("YAW_SV_Z0", YAW_SPL_Z - SG_H_SPL, "DERIVED", "yaw servo case bottom z")
YAW_EAR_Z = p("YAW_EAR_Z", YAW_SV_Z0 + SG_EAR_Z, "DERIVED", "neck housing top (ears rest here)")
YOKE_Z0 = p("YOKE_Z0", YAW_SPL_Z + SG_HORN_T, "DERIVED", "yoke plate underside")
RING_ID = p("RING_ID", 46.0, "PROV", "lazy-susan tube on the neck (clears SG90 ears)")
PITCH_X = p("PITCH_X", NECK_X + 14.0, "PROV", "head pitch axis x")
PITCH_Z = p("PITCH_Z", 136.0, "PROV", "head pitch axis z (jaw clears the yoke plate at pitch -30)")
HEAD_HW = p("HEAD_HW", 25.3, "PROV", "head half-width at the pitch axis (cheek faces)")
YOKE_ARM_IN = p("YOKE_ARM_IN", HEAD_HW + SG_HORN_T + (SG_H_SPL - SG_H), "DERIVED", "yoke arm inner face |y|")
YOKE_ARM_OUT = p("YOKE_ARM_OUT", YOKE_ARM_IN + (SG_H - SG_EAR_Z - SG_EAR_T), "DERIVED", "arm outer face = ear seat")
HEAD_WALL = p("HEAD_WALL", 1.8, "PROV", "head shell wall")
# ================================================================= TAIL (stage 4): 2-axis cable-driven continuum
# SpiRob / octopus-arm inspired: tapered segments scaled by a constant ratio (logarithmic spiral), ball joints
# with conical wedge gaps (hard stop per joint), 4 cables at 90 deg (up / left / down / right), tapered TPU core.
TAIL_N = p("TAIL_N", 10, "PROV", "tail segments")
TAIL_Q = p("TAIL_Q", 0.92, "PROV", "geometric scale ratio segment to segment (log-spiral taper)")
TAIL_L0 = p("TAIL_L0", 24.0, "PROV", "first segment length (joint to joint)")
TAIL_D0 = p("TAIL_D0", 26.0, "PROV", "tail diameter at joint 0")
TAIL_STOP = p("TAIL_STOP", 16.0, "PROV", "max bend per joint (deg, any direction) = wedge gap angle")
TAIL_RK = p("TAIL_RK", 0.30, "PROV", "ball-joint knob radius / local diameter")
TAIL_RC = p("TAIL_RC", 0.36, "PROV", "cable radius / local diameter")
TAIL_CORE_D0 = p("TAIL_CORE_D0", 6.0, "PROV", "TPU core diameter at the base (tapers with TAIL_Q)")
TAIL_ANGLE = p("TAIL_ANGLE", 0.0, "PROV", "tail root axis rise above horizontal (deg)")
TAIL_Z = p("TAIL_Z", 46.0, "PROV", "tail root axis height (between the rear bosses)")
TAIL_BASE_L = p("TAIL_BASE_L", 16.0, "PROV", "rear end wall -> joint 0")
TAIL_DRUM_R = p("TAIL_DRUM_R", 12.0, "PROV", "tail servo cable drum radius")
HEAD_LIM = {"yaw": (-45.0, 45.0), "pitch": (-30.0, 25.0)}   # requested; build.py verifies/clips
# ================================================================= WIRING / POWER (stage 7)
# MG996R lead boot, measured from the owner's photos (spline end face, low on the case); width not visible -> PROV
MG_BOOT_ZC = p("MG_BOOT_ZC", 3.0, "PROV", "MG996R lead boot centre above the case bottom (photos: 0..4.6)")
MG_BOOT_H = p("MG_BOOT_H", 4.6, "PROV", "MG996R boot height (towards the spline axis), photos")
MG_BOOT_W = p("MG_BOOT_W", 7.0, "PROV", "MG996R boot width (across the case): NOT visible in the photos, measure")
MG_BOOT_P = p("MG_BOOT_P", 6.2, "PROV", "MG996R boot protrusion from the end face (flange 1.5 + nozzle 4.7)")
LEAD_W = p("LEAD_W", 4.0, "PROV", "servo lead ribbon width (3 x 22-26 AWG, bonded)")
LEAD_T = p("LEAD_T", 1.4, "PROV", "servo lead ribbon thickness")
LEAD_BEND_R = p("LEAD_BEND_R", 3.0, "PROV", "min. inside bend radius used for the lead routes")
SV_LEAD_LEN = p("SV_LEAD_LEN", 300.0, "PROV", "MG996R lead length out of the boot (typ. 300; measure)")
SG_LEAD_LEN = p("SG_LEAD_LEN", 250.0, "PROV", "SG90 / MG90S lead length (typ. 250; measure)")
BATT_L = p("BATT_L", 70.0, "PROV", "battery 2S1P 18650 Li-ion + BMS: length (lies across the body, y)")
BATT_W = p("BATT_W", 38.0, "PROV", "battery width (x)")
BATT_H = p("BATT_H", 20.0, "PROV", "battery height (z)")
BATT_X0 = p("BATT_X0", 4.0, "PROV", "battery rear face x (front half of the shelf)")
CHG_HOLE_D = p("CHG_HOLE_D", 8.0, "GIVEN", "charging-port hole (owner): DC-022B 5.5 x 2.1 jack, M8 x 0.75 thread")
CHG_X = p("CHG_X", 55.0, "PROV", "charging port x (left tray flank, between the battery and the front leg)")
CHG_Z = p("CHG_Z", 45.0, "PROV", "charging port axis height")
CHG_SPOT_D = p("CHG_SPOT_D", 14.0, "PROV", "spot face (flat) for the jack flange / nut, inside and outside")
CHG_Y_OUT = p("CHG_Y_OUT", 52.0, "PROV", "outer spot-face plane |y| (tray outer surface 52.2..52.5 there)")
CHG_Y_IN = p("CHG_Y_IN", 49.6, "PROV", "inner spot-face plane |y|: 2.4 mm flat panel (DC-022B takes <= 4)")
