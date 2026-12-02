"""
Six-slot external Geneva mechanism - master design parameters.

Every CAD part, drawing, check and document is generated from the values in
this file.  Change a value here and re-run build_all.py to regenerate the
complete package.  All lengths in millimetres, angles in degrees.

Design-correction note (see Engineering Report section 4):
  The brief gave wheel OD 100 mm together with centre distance 50 mm and crank
  radius 25 mm.  For a 6-slot external Geneva the pin enters the slot
  tangentially only if  R = C*sin(180/n)  and the slot mouth radius is
  C*cos(180/n).  With C = 50 the slot mouth radius is 43.30 mm, so a 100 mm
  wheel would overhang the pin circle by 6.7 mm and the pin would strike the
  slot walls before entry, and the wheel rim would reach to within 0 mm of the
  driver axis.  The wheel OD (a primary specification) is therefore kept and
  the centre distance / crank radius are derived from it:
      C = (D/2) / cos(30 deg) = 57.735 mm,  R = C * sin(30 deg) = 28.868 mm
"""
import math

# ---------------------------------------------------------------- Geneva core
N_SLOTS = 6
WHEEL_OD = 100.0
WHEEL_R = WHEEL_OD / 2.0
WHEEL_T = 5.0
HALF_PITCH = math.pi / N_SLOTS                       # 30 deg
CENTRE_DIST = WHEEL_R / math.cos(HALF_PITCH)         # 57.735
CRANK_R = CENTRE_DIST * math.sin(HALF_PITCH)         # 28.868
PIN_D = 4.0
SLOT_W = 4.6                                         # 0.30 mm clearance per side
SLOT_BOTTOM_CLEAR = 1.0                              # pin-to-slot-end clearance at deepest point
SLOT_MOUTH_CHAMFER = 0.6                             # 45 deg entry chamfer on slot mouth corners
LOCK_CAM_R = 21.0                                    # locking cam (convex) radius
LOCK_CLEAR = 0.4                                     # radial running clearance cam/wheel
LOCK_ARC_R = LOCK_CAM_R + LOCK_CLEAR                 # concave arc radius on wheel
RELIEF_R = WHEEL_R + 0.8                   # cam relief arc radius (centred C from driver axis); 0.4 mm min swept clearance

# --------------------------------------------------------------- Bearings
BRG_OD = 20.2          # VERIFY with calipers before printing housings
BRG_ID = 8.0
BRG_W = 8.0
BRG_IR_OD = 12.0       # inner-race shoulder diameter (estimate; verify)
BRG_OR_ID = 16.5       # outer-race land diameter (estimate; verify)

# --------------------------------------------------------------- Print-fit allowances (diametral)
FIT_BRG_BORE = 0.15    # housing bore = BRG_OD + 0.15  (light press for PLA, calibrate)
FIT_SHAFT_JOURNAL = -0.05   # journal = 7.95 -> sliding fit in 8.00 inner race
FIT_HUB_BORE = 0.25    # printed hub on printed shaft
FIT_CLEAR_BORE = 0.20  # collars, spacers, couplings on 8 / 6 mm
FIT_PIN_HOLE = -0.05   # 3.95 hole -> press fit for 4 mm steel dowel
M3_CLEAR = 3.4
M3_HEAD_D = 6.0
M3_NUT_AF = 5.7        # across flats incl. print allowance (nut 5.5)
M3_NUT_T = 2.6
M4_CLEAR = 4.5
M4_NUT_AF = 7.2
M4_NUT_T = 3.4

# --------------------------------------------------------------- Shafts
SHAFT_NOM_D = 8.0
SHAFT_JOURNAL_D = SHAFT_NOM_D + FIT_SHAFT_JOURNAL   # 7.95
SHAFT_BODY_D = 10.0                                 # body between bearings (gives shoulders)
SHAFT_FLAT = 0.8                                    # D-flat depth for set screws
FLOAT_GAP = 0.5                                     # lower (floating) bearing axial gap

# --------------------------------------------------------------- Motor (JGB37-520 class, 12 V, 30 rpm)
MOTOR_SPEED_RPM = 30.0
MOTOR_TORQUE_NM = 1.0          # minimum required at output shaft
MOTOR_SHAFT_D = 6.0
MOTOR_SHAFT_FLAT = 0.5         # D-flat depth (5.5 across flat)
MOTOR_SHAFT_L = 15.0
MOTOR_GBX_D = 37.0
MOTOR_GBX_L = 26.0
MOTOR_BODY_D = 35.0
MOTOR_BODY_L = 32.0
MOTOR_BOSS_D = 12.0
MOTOR_BOSS_H = 5.5
MOTOR_SHAFT_OFFSET = 7.0       # output shaft eccentricity from gearbox axis
MOTOR_HOLE_PCD = 31.0
MOTOR_HOLE_N = 6
MOTOR_HOLE_THREAD = "M3"

# --------------------------------------------------------------- Frame
BASE_L, BASE_W, BASE_T = 200.0, 120.0, 6.0
HOUSING_SQ = 40.0
HOUSING_H = 11.0
HOUSING_FLOOR = HOUSING_H - BRG_W     # 3.0
HOUSING_LIP_D = 14.0                  # contacts outer race only
HOUSING_BOLT_SQ = 30.0                # M3 bolt square
RETAINER_T = 3.0
SPIGOT_D, SPIGOT_H = 24.0, 1.5         # housing locating spigot
SPIGOT_CB_D, SPIGOT_CB_H = 24.3, 1.6   # matching counterbore in plates
RETAINER_ID = 14.0
BRIDGE_L, BRIDGE_W, BRIDGE_T = 196.0, 64.0, 6.0
BRIDGE_WALL_T = 10.0
BRIDGE_RIB_W, BRIDGE_RIB_H = 3.0, 8.0
TENON_H, MORTISE_EXTRA = 2.0, 0.3
FOOT_D, FOOT_H = 15.0, 6.0            # adhesive rubber bumper feet
SPACER_OD, SPACER_H = 11.5, 3.5       # inner-race spacer, passes through retainer ID 14
COLLAR_OD, COLLAR_H = 18.0, 8.0
COUPLING_OD = 22.0
HUB_OD, HUB_H = 20.0, 8.0

# --------------------------------------------------------------- Vertical stack (assembly Z levels)
Z_BASE_TOP = BASE_T                               # 6
Z_LH_BOT = Z_BASE_TOP                             # lower housing
Z_LBRG_BOT = Z_LH_BOT + HOUSING_FLOOR             # 9
Z_LBRG_TOP = Z_LBRG_BOT + BRG_W                   # 17
Z_LRET_TOP = Z_LH_BOT + HOUSING_H + RETAINER_T    # 20
Z_DHUB_BOT = 22.0
Z_DISC_BOT = Z_DHUB_BOT + HUB_H                   # 30
DISC_T = 5.0
Z_DISC_TOP = Z_DISC_BOT + DISC_T                  # 35
Z_WHEEL_BOT = Z_DISC_TOP + 1.0                    # 36
Z_WHEEL_TOP = Z_WHEEL_BOT + WHEEL_T               # 41
CAM_T = Z_WHEEL_TOP - Z_DISC_TOP                  # 6 (sits on disc, covers wheel plane)
PIN_L = 14.0
Z_BRIDGE_BOT = 55.0
Z_BRIDGE_TOP = Z_BRIDGE_BOT + BRIDGE_T            # 61
Z_UBRG_BOT = Z_BRIDGE_TOP + HOUSING_FLOOR         # 64
Z_UBRG_TOP = Z_UBRG_BOT + BRG_W                   # 72
Z_URET_TOP = Z_BRIDGE_TOP + HOUSING_H + RETAINER_T  # 75
Z_SPACER_TOP = Z_UBRG_TOP + SPACER_H              # 75.5
Z_COLLAR_TOP = Z_SPACER_TOP + COLLAR_H            # 83.5
Z_COUPLING_BOT = 85.0
COUPLING_L = 24.5
COUPLING_LOWER_BORE = 12.0
COUPLING_WEB = 1.0
Z_COUPLING_TOP = Z_COUPLING_BOT + COUPLING_L      # 109.5
BRACKET_PLATE_T = 6.0
Z_BRACKET_PLATE_BOT = 110.0
Z_BRACKET_PLATE_TOP = Z_BRACKET_PLATE_BOT + BRACKET_PLATE_T   # 116 = motor face
SHAFT_BOTTOM = Z_LBRG_BOT                          # 9
IN_SHAFT_TOP = Z_COUPLING_BOT + COUPLING_LOWER_BORE  # 97
OUT_SHAFT_TOP = Z_COLLAR_TOP                       # 83.5

# --------------------------------------------------------------- Plan positions
X_DRIVER = -CENTRE_DIST / 2.0
X_WHEEL = +CENTRE_DIST / 2.0
MOTOR_OFFSET_DIR = (-1.0, 0.0)   # gearbox axis lies 7 mm in -X from the output shaft

# --------------------------------------------------------------- Materials
PLA_DENSITY = 1.24e-3            # g/mm^3
PLA_E = 3500.0                   # MPa
PLA_UTS_XY = 50.0                # MPa, in-plane
PLA_UTS_Z = 25.0                 # MPa, across layers (conservative)
PETG_UTS_XY = 45.0
PETG_UTS_Z = 30.0

PROJECT = "SIX-SLOT EXTERNAL GENEVA MECHANISM"
DRAWING_PREFIX = "GNV"
REVISION = "A"
DATE = "2026-12-02"


def as_dict():
    return {k: v for k, v in globals().items()
            if k.isupper() and isinstance(v, (int, float, str, tuple))}
