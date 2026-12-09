"""
Single source of truth for every key dimension of the 4x8 CNC router.
Units: mm, N, kg, s.  Change a value here and re-run build_all.py; parts,
assembly, STEP, DXF, STL, drawings and calculations all regenerate.

Machine axes (fixed decision): X = across the machine (short, carriage on gantry),
Y = along the machine (long, gantry), Z = vertical.
Origin: floor level (Z=0), at the front-left corner of the cutting bed (X=0, Y=0).
"""
import math

# ---------------------------------------------------------------- fixed decisions
TUBE = 40.0              # square steel tube 40 x 40 x 2 for EVERY frame member
TUBE_T = 2.0
BED_X = 1450.0           # cutting bed (spoilboard) size
BED_Y = 2700.0
TRAVEL_X = 1450.0        # tool-centre travel (fixed decision)
TRAVEL_Y = 2700.0
TRAVEL_Z = 150.0
SHEET = (1220.0, 2440.0, 18.0)
FOOTPRINT_TARGET = (1600.0, 2850.0)

# ---------------------------------------------------------------- stock sizes
FB_W, FB_T = 40.0, 8.0        # steel flat bar 40 x 8: rail seats & rack spacer
AL_LEG, AL_T = 38.1, 2.5      # aluminium equal angle 1.5" x 1.5" x 0.1"
SM_T = 3.0                    # sheet metal, structural parts (mild steel S235)
SM_T_LIGHT = 2.0              # sheet metal, light brackets
SM_R = 3.0                    # inside bend radius = t
SM_K = 0.38                   # K-factor, air bending mild steel R/t = 1 (calibrate with a test bend)
MDF_T = 18.0

# ---------------------------------------------------------------- linear guides (HIWIN-pattern, check supplier sheet)
RAIL35 = dict(W=34.0, H=29.0, P=80.0, E=20.0, bolt="M8x25", cb_d=14.0, hole=9.0)
BLK35 = dict(W=100.0, L=158.0, H=48.0, H1=7.5, B=82.0, C=62.0, bolt="M10", K_body=40.5)  # HGW35CC flanged
RAIL20 = dict(W=20.0, H=17.5, P=60.0, E=20.0, bolt="M5x16", cb_d=9.5, hole=6.0)
BLK20 = dict(W=63.0, L=77.5, H=30.0, H1=4.6, B=53.0, C=40.0, bolt="M6")                # HGW20CC
BLOCK_PITCH_Y = 230.0    # block centre spacing along each Y rail
BLOCK_PITCH_X = 170.0    # block centre spacing along each X rail
BLOCK_PITCH_Z = 120.0    # Z block centre spacing

# ---------------------------------------------------------------- drives
PINION = dict(z=20, mn=2.0, helix_deg=20.0, face=24.0, bore=15.0)   # bore 15 H7 + key (own shaft, MC-01)
PINION_PD = PINION["mn"] * PINION["z"] / math.cos(math.radians(PINION["helix_deg"]))  # 42.57
RACK = dict(W=24.0, H=24.0, pitch_from_back=22.0, seg_len=1000.0, n_seg=3)
X_SCREW = dict(d=16.0, lead=10.0, d_root=12.9, name="SFU1610")
Z_SCREW = dict(d=16.0, lead=5.0, d_root=13.2, name="SFU1605")
BK12 = dict(L=25.0, W=60.0, H=43.0, h=25.0, P=46.0)   # fixed support, mounts on face parallel to screw
BF12 = dict(L=20.0, W=60.0, H=43.0, h=25.0, P=46.0)   # floating support
NUT16 = dict(D=28.0, flange=48.0, L=42.0, L_flange=10.0, bolt_pcd=38.0)
NEMA32 = dict(sq=86.0, L=118.0, bolt_sq=69.6, pilot=73.0, shaft=14.0, shaft_L=32.0)  # 86-frame; confirm with motor bought
# Y reduction (approved as a technical fix): HTD 5M, 15 mm belt, 15T on the motor, 45T on the pinion shaft
Y_RATIO = 3.0
HTD_P = 5.0
YPUL_S = dict(z=15, pd=15 * HTD_P / math.pi, w=21.0, bore=14.0, hub=0.0)    # PD 23.87
YPUL_L = dict(z=45, pd=45 * HTD_P / math.pi, w=21.0, bore=15.0, hub=0.0)    # PD 71.62
Y_BELT_L = 355.0                                                          # 355-5M-15 (71 teeth), stock length
def _centre(L, D, d):
    b = L / 2 - math.pi * (D + d) / 4
    return (b + math.sqrt(b * b - (D - d) ** 2 / 2)) / 2
Y_BELT_C = _centre(Y_BELT_L, YPUL_L["pd"], YPUL_S["pd"])                  # ≈ 99.4 mm nominal, ±5 slot for tension
FL15 = dict(A=113.0, J=90.0, W=60.0, T=11.5, H=25.5, boss=38.0, bolt=11.5)  # 2-bolt flange bearing KFL002 / UCFL202 (15 mm)
Y_SHELF_Z = 742.0            # underside of SM-02 shelf (bearing 1 under it)
Y_LOWER_Z = 672.0            # underside of SM-16 lower plate (bearing 2 and motor flange under it)
Y_SPACER_L = Y_SHELF_Z - (Y_LOWER_Z + 3.0)                               # 67
Y_BRG2_ANG = 36.87           # bearing-2 bolt line rotated from Y so it clears the motor (+Y) and the legs (inboard)
Y_PUL_Z0 = Y_LOWER_Z + 3.0 + 8.0                                         # bottom of both pulleys (683)
Y_SHELF_Y0 = -65.0           # shelf / lower plate start, relative to pinion axis (plates are 215 long)
Y_PLATE_L = 215.0
Y_SPACERS = [(8.0, 15.0), (85.0, 15.0), (8.0, -Y_SHELF_Y0 + Y_BELT_C), (85.0, -Y_SHELF_Y0 + Y_BELT_C)]   # plate-local (x, y): rear pair on the motor axis line, clear of the motor bolts
YCHAIN_TRAY_Z = 500.0        # Y drag-chain tray (AL-04) below the Y motor (motor bottom = Y_LOWER_Z - 118 = 554)
NEMA23 = dict(sq=57.0, L=76.0, bolt_sq=47.14, pilot=38.1, shaft=8.0, shaft_L=21.0)
SPINDLE = dict(D=65.0, L=185.0, nose_L=30.0, stickout=25.0, mass=2.2)  # 1.5 kW ER11 air-cooled
CLAMP = dict(H=60.0, W=100.0, depth=45.0)   # bought cast clamp for 65 mm spindle

# ---------------------------------------------------------------- vertical stack (Z datums)
FOOT_Z = 33.0                           # top of leveling foot + 3 mm foot plate
SIDE_TOP = 780.0                        # top of side (Y) tubes and cross members
SIDE_BOT = SIDE_TOP - TUBE
STRINGER_TOP = SIDE_TOP + TUBE          # bed stringers sit on top of cross members
BED_TOP = STRINGER_TOP + 2 * MDF_T      # plenum board + spoilboard = 856
YRAIL_BASE = SIDE_TOP + FB_T            # 788
YRAIL_TOP = YRAIL_BASE + RAIL35["H"]    # 817
YBLK_TOP = YRAIL_BASE + BLK35["H"]      # 836
YCAR_TOP = YBLK_TOP + SM_T              # 839 top of Y carriage plate
FOOT_TUBE_TOP = YCAR_TOP + TUBE         # 879
BEAM_LO_BOT = 950.0                     # underside of lower gantry beam tube
BEAM_TUBE_PITCH = 180.0                 # centre spacing of the two beam tubes (window between X blocks = 80 mm for BF12/nut)
BEAM_LO_C = BEAM_LO_BOT + TUBE / 2
BEAM_HI_C = BEAM_LO_C + BEAM_TUBE_PITCH
BEAM_TOP = BEAM_HI_C + TUBE / 2
STUB_L = BEAM_LO_BOT - FOOT_TUBE_TOP    # short upright between foot and beam
LEG_L = SIDE_BOT - FOOT_Z
STRETCHER_Z = 150.0                     # centre height of lower stretchers

# ---------------------------------------------------------------- plan layout (X datums)
YRAIL_X = -60.0                         # left Y rail centreline (right is mirrored about bed centre)
X_MID = BED_X / 2
YRAIL_SPAN = 2 * (X_MID - YRAIL_X)      # rail centre spacing across the machine (racking lever)
SIDE_IN = YRAIL_X + TUBE / 2            # inner face of left side tube (-40)
SIDE_OUT = YRAIL_X - TUBE / 2           # outer face (-80)
CROSS_L = YRAIL_SPAN - TUBE             # cross member, between side-tube inner faces
RACK_BACK_X = SIDE_OUT - FB_T           # rack back face (on 8 mm spacer bar)
PINION_X = RACK_BACK_X - RACK["pitch_from_back"] - PINION_PD / 2
STRINGER_N = 5
LEG_ROWS_X = (YRAIL_X, X_MID, BED_X - YRAIL_X)   # three rows of legs

# ---------------------------------------------------------------- gantry / carriage stack (Y datums, relative to tool)
# Everything is referenced to the tool (spindle) axis. y_tool = tool position.
BEAM_FRONT_FROM_TOOL = None  # computed below
_xcar_front_to_tool = TUBE + FB_T + BLK20["H"] + SM_T + 10.0 + SPINDLE["D"] / 2  # Z column + Z rail/block + Z plate + clamp base + spindle radius
_beamfront_to_xcar_front = FB_T + BLK35["H"] + SM_T
BEAM_FRONT_FROM_TOOL = _xcar_front_to_tool + _beamfront_to_xcar_front   # beam front face is this far BEHIND (+Y) the tool
BEAM_C_FROM_TOOL = BEAM_FRONT_FROM_TOOL + TUBE / 2
FOOT_L = 400.0                       # gantry foot (Y carriage) length
FOOT_FRONT_AHEAD = 110.0             # foot extends this far in front of beam front face (keeps foot clear of the dust shoe)
FOOT_C_FROM_TOOL = BEAM_FRONT_FROM_TOOL - FOOT_FRONT_AHEAD + FOOT_L / 2
GUSSET_D = FOOT_L - FOOT_FRONT_AHEAD - TUBE      # depth (Y) of gusset box behind the beam = 220

# ---------------------------------------------------------------- lengths derived from travel
OVERTRAVEL = 20.0                    # rail beyond each travel end: limit switch trips at ~10, bumper at ~16, rail end at 20
X_CARRIAGE_W = BLOCK_PITCH_X + BLK35["L"]                 # 328
XRAIL_L = TRAVEL_X + X_CARRIAGE_W + 2 * OVERTRAVEL
BEAM_END_GAP = 26.0                                       # rail end to beam end (room for BK/BF)
BEAM_L = XRAIL_L + 2 * BEAM_END_GAP                       # 1830
BEAM_X0 = X_MID - BEAM_L / 2
XRAIL_X0 = BEAM_X0 + BEAM_END_GAP
XRAIL_X1 = XRAIL_X0 + XRAIL_L
XBK_X0 = XRAIL_X1
XBF_XC = -(NUT16["L"] / 2 + 30.0)
X_SCREW_UNSUP = (XBK_X0 + BK12["L"] / 2) - XBF_XC
X_SCREW_X0 = XBF_XC - BF12["L"] / 2 - 15
X_MOTOR_STANDOFF = 55.0
X_SCREW_X1 = BEAM_X0 + BEAM_L + 3 + 17            # 17 mm into the coupler
X_SCREW_L = X_SCREW_X1 - X_SCREW_X0
Z_SCREW_L = None
YRAIL_L = TRAVEL_Y + BLOCK_PITCH_Y + BLK35["L"] + 2 * OVERTRAVEL
YRAIL_Y0 = FOOT_C_FROM_TOOL - (BLOCK_PITCH_Y + BLK35["L"]) / 2 - OVERTRAVEL   # rail start, tool at Y=0
FOOT_FRONT_FROM_TOOL = BEAM_FRONT_FROM_TOOL - FOOT_FRONT_AHEAD
YLIM_POST = dict(W=40.0, D=30.0, bump=15.0, sensor_dx=10.0)       # PP-04 post + PP-08 bumper
YLIM_FRONT_FACE = FOOT_FRONT_FROM_TOOL - 0.8 * OVERTRAVEL           # bumper face, front
YLIM_REAR_FACE = FOOT_FRONT_FROM_TOOL + FOOT_L + TRAVEL_Y + 0.8 * OVERTRAVEL
FRAME_Y0 = min(-TUBE, YRAIL_Y0 - 10)                      # front end of side tubes
FRAME_Y1 = max(BED_Y + TUBE, YRAIL_Y0 + YRAIL_L + 10, YLIM_REAR_FACE + YLIM_POST["bump"] + YLIM_POST["D"] + 5)
SIDE_L = FRAME_Y1 - FRAME_Y0
N_STATIONS = 5                                            # leg stations along Y
STATIONS_Y = [FRAME_Y0 + TUBE / 2 + i * (SIDE_L - TUBE) / (N_STATIONS - 1) for i in range(N_STATIONS)]
CROSS_Y = sorted(set(STATIONS_Y + [(a + b) / 2 for a, b in zip(STATIONS_Y, STATIONS_Y[1:])]))
STRINGER_Y0 = FRAME_Y0
STRINGER_Y1 = min(c for c in CROSS_Y if c + TUBE / 2 >= BED_Y) + TUBE / 2
STRINGER_L = STRINGER_Y1 - STRINGER_Y0
STRINGER_X = [TUBE / 2 + i * (BED_X - TUBE) / (STRINGER_N - 1) for i in range(STRINGER_N)]

# ---------------------------------------------------------------- stiffness fixes (requirement 2 options; set False to revert)
FIX_CENTRE_LEGS_ALL_CROSS = True   # centre leg under EVERY cross member (else only at leg stations)
FIX_TWIN_BEAM = True               # gantry beam = two 40x40x2 tubes + 3 mm webs (else one tube)
LEGS = [(x, y) for x in (LEG_ROWS_X[0], LEG_ROWS_X[2]) for y in STATIONS_Y] + \
       [(LEG_ROWS_X[1], y) for y in (CROSS_Y if FIX_CENTRE_LEGS_ALL_CROSS else STATIONS_Y)]

RACK_L = RACK["seg_len"] * RACK["n_seg"]
RACK_Y0 = FOOT_C_FROM_TOOL - RACK_L / 2 + TRAVEL_Y / 2     # rack centred on pinion travel

# Z column and Z travel
Z_TIP_MIN = BED_TOP - 3.0                                  # cut 3 mm into spoilboard (through-cut allowance)
Z_TIP_MAX = Z_TIP_MIN + TRAVEL_Z
SPINDLE_BOT_FROM_TIP = SPINDLE["nose_L"] + SPINDLE["stickout"]
ZPLATE_L = 330.0
ZPLATE_W = 200.0
ZPLATE_FL = 25.0                                           # Z plate forward flanges
ZBLOCK_POS = (120.0, 240.0)                                # Z block centres above Z-plate bottom
CLAMP_UP = 20.0                                            # clamp bottom above spindle body bottom
ZPLATE_BOT_MIN = Z_TIP_MIN + SPINDLE_BOT_FROM_TIP + CLAMP_UP   # Z plate bottom with Z at lowest
ZCOL_PITCH = 110.0                                         # Z column tube centre spacing (X)
XCAR_Z0 = 910.0                                            # X carriage plate bottom
XCAR_Z1 = 1480.0                                           # X carriage plate top
XCAR_H = XCAR_Z1 - XCAR_Z0
XCAR_FL = 20.0                                             # forward flanges on X carriage plate
ZCOL_Z0 = XCAR_Z0
ZCOL_Z1 = ZPLATE_BOT_MIN + TRAVEL_Z + ZBLOCK_POS[1] + BLK20["L"] / 2 + OVERTRAVEL
ZCOL_L = ZCOL_Z1 - ZCOL_Z0
ZRAIL_Z0 = ZPLATE_BOT_MIN + ZBLOCK_POS[0] - BLK20["L"] / 2 - OVERTRAVEL
ZRAIL_L = ZCOL_Z1 - ZRAIL_Z0
# Z screw stack (on X carriage front face, between Z columns); BK/BF sit on 8 mm seat bars FB-05
ZSCREW_Y_FROM_CF = FB_T + BK12["h"]                      # screw axis in front of X-carriage front face (33)
ZNUT_BELOW_TOP = 30.0
ZNUT_C_MIN = ZPLATE_BOT_MIN + ZPLATE_L - ZNUT_BELOW_TOP
ZBF_Z1 = ZNUT_C_MIN + 11.0 - NUT16["L"] - 8     # nut body hangs 42 mm below its flange (flange top = centre + 21)
ZBK_Z0 = ZNUT_C_MIN + TRAVEL_Z + NUT16["L"] / 2 + 8
ZMOTOR_SHELF_Z = ZBK_Z0 + BK12["L"] + 44.0
Z_SCREW_UNSUP = (ZBK_Z0 + BK12["L"] / 2) - (ZBF_Z1 - BF12["L"] / 2)

# X screw: BK12 just outside the +X rail end, BF12 in the 80 mm window between X blocks


Z_SCREW_Z0 = ZBF_Z1 - BF12["L"] - 10
Z_SCREW_Z1 = ZBK_Z0 + BK12["L"] + 25
Z_SCREW_L = Z_SCREW_Z1 - Z_SCREW_Z0

# ---------------------------------------------------------------- loads & materials
F_CUT = 240.0            # peak full-slot cutting force (fixed decision)
F_CHECK = 250.0          # member check load (requirement 2)
DEFL_LIMIT = 1.0         # mm, requirement 2
E_STEEL, G_STEEL, RHO_STEEL = 200e3, 80e3, 7.85e-6   # MPa, MPa, kg/mm^3
E_AL, G_AL, RHO_AL = 69e3, 26e3, 2.70e-6
E_MDF, RHO_MDF = 3000.0, 0.75e-6

MOTOR_COVER_H = 28.0     # PP-02 printed rear cover
FOOT_PLATE = 80.0        # SM-13 square
# ---------------------------------------------------------------- footprint (computed)
def footprint():
    x_min = min(BEAM_X0 - 3, PINION_X - NEMA32["sq"] / 2, -183.0)
    x_max = BEAM_X0 + BEAM_L + 3 + X_MOTOR_STANDOFF + NEMA32["L"] + MOTOR_COVER_H   # X motor + PP-02 cover inline at +X end
    x_max = max(x_max, BED_X - PINION_X + NEMA32["sq"] / 2)
    y_min, y_max = FRAME_Y0 - (FOOT_PLATE - TUBE) / 2, FRAME_Y1 + (FOOT_PLATE - TUBE) / 2     # foot plates overhang the legs
    return x_min, x_max, y_min, y_max

if __name__ == "__main__":
    for k, v in sorted(globals().items()):
        if k.isupper() and not callable(v):
            print(f"{k:24s} {v}")
    fx = footprint(); print("footprint X %.0f  Y %.0f" % (fx[1]-fx[0], fx[3]-fx[2]))

# ---------------------------------------------------------------- limit switches (M12 inductive, NC, Sn = 4 mm)
XLIM_SENSOR_DX = 150.0                       # X sensors through SM-05, either side of the carriage centre
XLIM_SENSOR_Z = 1290.0
XLIM_TARGET_EDGE = (-0.5 * OVERTRAVEL - XLIM_SENSOR_DX, BED_X + 0.5 * OVERTRAVEL + XLIM_SENSOR_DX)
ZLIM_SENSOR_DX = 93.0
ZLIM_SENSOR_Z = (ZPLATE_BOT_MIN - 6.0, ZPLATE_BOT_MIN + ZPLATE_L + TRAVEL_Z + 6.0)
