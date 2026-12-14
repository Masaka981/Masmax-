// =====================================================================
//  PORT-CRANE Rev B: shared dimensions (mm)
//  Frame: 19.5 x 21.6 mm rectangular aluminium tube; drives: yellow "TT" DC gear motors
//  with slot encoders and thread capstans (no belts); every rolling part
//  runs on a 608 bearing; MG996R servo turns two twistlocks.
//  Printed walls are WALL = 3 mm unless a part needs more or less.
// =====================================================================
$fn = 56;
CLR = 0.25;
WALL = 3;                    // default printed wall / plate thickness

// ---- frame tube: 19.5 x 21.6 mm rectangular aluminium tube ----
// Orientation rule: on every horizontal member (rails, sills, beams, ties,
// girders, cross tubes) the 21.6 side is on TOP (horizontal) and the 19.5 side
// is the height seen in side view; on the legs the 19.5 side runs across the
// quay (X) and the 21.6 side along the rails (Y).
TUBE_W = 21.6;   TUBE_H = 19.5;      // width (top face) / height (side face)
TUBE_WALL = 1.0;                     // assumed: measure yours (only used for the drawings)
W2 = TUBE_W / 2;  H2 = TUBE_H / 2;
TPW  = TUBE_W + 0.45;        // printed pocket (slip fit, tube slides through): 22.05
TPH  = TUBE_H + 0.45;        //                                                19.95
JW   = WALL;                 // joint wall
JBW  = TPW / 2 + JW;         // 14.025: half size of a joint block across the width
JBH  = TPH / 2 + JW;         // 12.975: half size across the height
SOCK = 16;                   // blind socket depth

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

// ---- drive thread + capstan (replaces the GT2 belts) ----
// Braided PE (Dyneema) line 0.6 mm, both ends fixed; it wraps 4 turns round a
// printed capstan with a helical groove on the TT output shaft (friction drive,
// the wraps walk along the capstan as it turns).
THREAD_D = 0.6;
CAP_R  = 6;                          // groove root radius
CAP_PR = CAP_R + THREAD_D / 2;       // 6.3: thread centre radius, 39.6 mm per turn
CAP_PITCH = 1.2;  CAP_L = 24;        // groove pitch, grooved length (20 turns)
CAP_FL = 8.5;                        // flange radius

// ---- ropes and sheaves (all on 608) ----
SHEAVE_PR = 13.5;  SHEAVE_R = 15.5;  SHEAVE_W = 9;
SHEAVE_X = 2 * SHEAVE_PR;      // trolley sheaves at t -+ 27: all falls vertical
ROPE_Y = 36;

// ---- bought electro-mechanics ----
// MG996R servo (typical, measure yours): body L x W x H (without the spline boss),
// tabs: overall length, thickness, height of the tab underside above the bottom.
MG = [40.7, 19.7, 37.0];  MG_TAB = [54.5, 2.5, 26.6];
MG_SO = 10.1;                        // output shaft offset from the body centre (along L)
MG_HOLES = [49.5, 10];               // tab holes: along L, across W
KW12 = [20, 6.4, 10];  KW12_HOLES = 9.5;

// ---- layout (world X across the quay, Y along the rails, Z up) ----
DECK_Z = 40;
RAIL_X = [200, 500];
RAIL_TOP = DECK_Z + TUBE_H;          // 61.6; rail frame z = 0 here
RAIL_Y = [-191, 689];
LEG_Y = 112;  GY = 90;               // legs at Y -+112, girders at Y -+90 (22 = TPW + 2.05)
// bogie (rail frame)
BG_WY = 22;                          // load rollers at y -+22
BG_PLATE = [23, 23 + WALL];
SILL_Z = BG_PLATE[1] + TPH / 2;      // 37.025
LEG_Z0 = RAIL_TOP + BG_PLATE[1] + TPH + JW;  // leg foot (world)
// gantry drive (rail frame): thread along the rail at x = G_TH_X, capstan tangent to it
G_TH_X = -38;
G_CAP_X = G_TH_X - CAP_PR;           // capstan axis
G_TT_Z = 11;                         // TT drive face; capstan hangs below it
G_TH_Z = G_TT_Z - 1.5 - CAP_L / 2;   // -2.5: mid height of the thread on the capstan
// portal
BEAM_Z = 160;
GIRDER_Z = 560;
G_X0 = -130;  G_X1 = 830;
CC_DZ = TPH + 2.5;                   // cross clamp: girder above the end tie
TIE_X = [G_X0 + JBH, G_X1 - JBH];  TIE_Z = GIRDER_Z - CC_DZ;
TOP_Z = 645;                         // top ties (along Y) over the legs
LEG_Z1 = TOP_Z - JBH;                // leg top
// hoist
HOIST_X = -45;  DRUM_PR = 10;  DRUM_Z = GIRDER_Z;
ROPE_Z = DRUM_Z + DRUM_PR;           // 570
SHEAVE_Z = ROPE_Z - SHEAVE_PR;       // 556.5
HB_Y = GY + JBW;                     // hoist block outer face of the sleeve (102.975)
HB_F = HB_Y + 8;                     // bearing boss outer face (110.975)
HM_TT_Y = 131;                       // hoist motor drive face
// trolley (trolley frame: x from t, world y and z)
TW_X = 25;  TW_R = 13;  TW_FL = 16;  // wheels: tread and flange radius
TW_Z = GIRDER_Z + H2 + TW_R;         // 583.8
TP_Z = TW_Z + TW_FL + 1;             // truck plate underside
CT_X = 27;  CT_Z = TP_Z + WALL + TPH / 2;  // cross tubes
T_OUT_Y = 96;                        // trucks end here: clear of the top tees (y >= 98) at the legs
CT_LEN = 2 * T_OUT_Y - 2;            // cross tube length (190)
// trolley drive: horizontal thread loop capstan -> tip sheave, both ends on the +Y truck
THREAD_Y = 56;  THREAD_Z = 580;      // capstan / tip sheave axis line, thread height
T_ANCH_Y = THREAD_Y + 10;            // thread anchors on the trolley
T_CAP_X = -80;  TIP_IDLER_X = 802;
T_TT_Z = THREAD_Z + 1.5 + CAP_L / 2; // TT drive face
TSW_Z = 573.5;                       // trolley home switch tab bottom
// spreader (spreader frame: x from t, world y, z from the underside)
// Sheave axles above the servo so the spreader hangs stable (centre of mass
// below the axle line).
SP_AXLE_Z = 42;  TL_Y = 55;  SP_W = 30;  SP_L = 145;
HORN_R = 14;  LOCK_Z = 8;            // horn / crank arms (stock MG996R double horn, hole at 14 mm)
SV_Z = 14;                           // servo output face (servo hangs upside down)
SP_HY = -MG_SO;                      // servo shaft y: body centred on the spreader
