// =====================================================================
//  PORT-CRANE Rev B: shared dimensions (mm)
//  Frame: 3/4" aluminium square tube; drives: yellow "TT" DC gear motors
//  with slot encoders; every rolling part runs on a 608 bearing;
//  spreader with two servo-driven twistlocks (no electromagnet).
// =====================================================================
$fn = 56;
CLR = 0.25;

// ---- frame tube: 0.75 in square aluminium tube, 0.85 mm wall ----
TUBE = 19.05;  TUBE_WALL = 0.85;  T2 = TUBE / 2;
TS   = TUBE + 0.45;          // printed pocket (slip fit, tube slides through)
JW   = 3.2;                  // joint wall
JB   = TS / 2 + JW;          // 12.95: half width of a joint block
SOCK = 20;                   // blind socket depth

// ---- fasteners ----
M8 = 8.4;  M8_NUT = 15.0;  M8_HEAD = 13.5;
M4 = 4.3;  M4_NUT = 8.1;
M3 = 3.3;  M3_NUT = 6.4;
M2 = 2.2;

// ---- 608 bearing (8 x 22 x 7) ----
B608 = [8, 22, 7];  B_R = 11;  B_W = 7;
RACE_D = 12;                 // boss that touches only the inner race

// ---- yellow TT gear motor 1:48 (typical; measure yours) ----
// TT frame: output shaft on Z, drive-side face of the gearbox at z = 0,
// gearbox z 0..TT_GB.z, motor can along +X.
TT_GB    = [37.5, 22.4, 18.8];     // gearbox length, width, thickness
TT_SX    = 11.25;                  // shaft axis from the -X end of the gearbox
TT_CAN   = [27, 20, 15.6];         // can length, diameter, across flats
TT_SH    = [5.4, 3.7, 8.5];        // D-shaft: diameter, across flats, length beyond each face
TT_HOLES = [[20.2, 8.6], [20.2, -8.6]];   // 2 x M3 through the gearbox (x, y from the shaft)
// ---- encoder: printed 20-slot disc + LM393 "H206" slot sensor board ----
ENC_D = 25;  ENC_SLOTS = 20;  ENC_T = 1.6;
CR_T  = 3;                         // motor cradle plate (on the encoder side)
ENC_Z = TT_GB[2] + CR_T + 0.5 + 5; // disc underside in the TT frame (= shaft end)
SENS_PCB = [14, 32, 1.6];          // board: width, length, thickness
SENS_Y = -19.5;                    // board front face (TT frame y)

// ---- GT2 belt, printed 24T pulley, 608 idler tyre ----
GT2_W = 6;  GT2_T = 1.4;
PULLEY_T = 24;  PULLEY_PR = PULLEY_T * 2 / (2 * PI);   // 7.64
PULLEY_H = TT_SH[2];                                     // fits the drive-side shaft
TYRE_PR = B_R + 1.5 + GT2_T / 2;                         // 13.2
TYRE_FL = 15;                                            // tyre flange radius

// ---- ropes and sheaves (all on 608) ----
SHEAVE_PR = 13.5;  SHEAVE_R = 15.5;  SHEAVE_W = 9;
SHEAVE_X = 2 * SHEAVE_PR;      // trolley sheaves at t -+ 27: all falls vertical
ROPE_Y = 36;

// ---- bought electro-mechanics ----
SG90 = [22.8, 12.2, 22.7];  SG90_TAB = [32.3, 2.5, 15.9];   // body; tab length, thickness, height above the bottom
SG90_SHAFT = 5.9;                                           // shaft offset from the body centre
SG90_HOLES = 27.8;                                          // tab hole spacing
KW12 = [20, 6.4, 10];  KW12_HOLES = 9.5;

// ---- layout (world X across the quay, Y along the rails, Z up) ----
DECK_Z = 40;
RAIL_X = [200, 500];
RAIL_TOP = DECK_Z + TUBE;            // 59.05; rail frame z = 0 here
RAIL_Y = [-191, 689];
LEG_Y = 112;  GY = 90;               // legs at Y -+112, girders at Y -+90 (22 = TS + 2.5)
// bogie (rail frame)
BG_WY = 22;                          // load rollers at y -+22
BG_PLATE = [23, 28];
SILL_Z = BG_PLATE[1] + TS / 2;       // 37.725
LEG_Z0 = RAIL_TOP + BG_PLATE[1] + TS + JW;   // leg foot (world)
// gantry drive (rail frame)
G_BELT_X = -38;  G_BELT_Z = -T2;
G_IDLER_X = G_BELT_X - TYRE_PR;  G_IDLER_Y = 30;
G_PULLEY_X = G_IDLER_X - 24;
G_TT_Z = G_BELT_Z + 4.25;            // TT drive face: the belt runs 4.25 below it
// portal
BEAM_Z = 160;
GIRDER_Z = 560;
G_X0 = -130;  G_X1 = 830;
TIE_X = [G_X0 + JB, G_X1 - JB];  TIE_Z = GIRDER_Z - 22;
TOP_Z = 645;                         // top ties (along Y) over the legs
LEG_Z1 = TOP_Z - JB;                 // leg top
// hoist
HOIST_X = -45;  DRUM_PR = 10;  DRUM_Z = GIRDER_Z;
ROPE_Z = DRUM_Z + DRUM_PR;           // 570
SHEAVE_Z = ROPE_Z - SHEAVE_PR;       // 556.5
HB_Y = GY + JB;                      // hoist block outer face of the sleeve (102.95)
HB_F = HB_Y + 8;                     // bearing boss outer face (110.95)
HM_TT_Y = 131;                       // hoist motor drive face
// trolley (trolley frame: x from t, world y and z)
TW_X = 25;  TW_R = 13;  TW_FL = 16;  // wheels: tread and flange radius
TW_Z = GIRDER_Z + T2 + TW_R;         // 582.525
TP_Z = TW_Z + TW_FL + 1;             // truck plate underside
CT_X = 27;  CT_Z = TP_Z + 5 + TS / 2;   // cross tubes
// trolley drive
BELT_Y = 56;  BELT_Z = 575.5;
T_PULLEY_X = -80;  TIP_IDLER_X = 802;
T_TT_Z = BELT_Z + 4.25;
// spreader (spreader frame: x from t, world y, z from the underside)
SP_AXLE_Z = 25;  TL_Y = 55;  SP_W = 30;  SP_L = 145;
HORN_R = 13;  LOCK_Z = 8;            // horn / crank arms
