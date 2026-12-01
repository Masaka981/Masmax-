// =====================================================================
//  RUNTIME PARAMETERS (editable over Bluetooth, stored in EEPROM)
//  X(name, min, max, default)
//  Units: angles in degrees, lengths in mm, times in ms unless noted.
//  The app reads this table with "$LIST", so adding a line here makes
//  a new editable parameter appear in the app automatically.
// =====================================================================
#pragma once

// Joint parameter block: offset, direction (+1/-1), min and max servo angle.
#define JOINT_PARAMS(X, J, DIR) \
  X(J##_off, -90, 90, 0)        \
  X(J##_dir, -1, 1, DIR)        \
  X(J##_min, 0, 180, 10)        \
  X(J##_max, 0, 180, 170)

#define PARAM_LIST(X)                                                     \
  /* --- Joint calibration (left side +1, right side mirrored -1) --- */ \
  JOINT_PARAMS(X, FLh,  1) JOINT_PARAMS(X, FLk,  1)                       \
  JOINT_PARAMS(X, FRh, -1) JOINT_PARAMS(X, FRk, -1)                       \
  JOINT_PARAMS(X, BLh,  1) JOINT_PARAMS(X, BLk,  1)                       \
  JOINT_PARAMS(X, BRh, -1) JOINT_PARAMS(X, BRk, -1)                       \
  /* --- Knee bend direction per leg: +1 knee points back, -1 forward */ \
  X(FL_bend, -1, 1, 1) X(FR_bend, -1, 1, 1)                               \
  X(BL_bend, -1, 1, 1) X(BR_bend, -1, 1, 1)                               \
  /* --- Geometry --- */                                                  \
  X(L1, 20, 250, 55)        /* thigh: hip axis -> knee axis        */     \
  X(L2, 20, 250, 60)        /* shin:  knee axis -> foot tip         */     \
  X(bodyLen, 40, 500, 140)  /* front hip axis -> rear hip axis      */     \
  X(bodyWid, 20, 400, 80)   /* left hip -> right hip                */     \
  X(xNeu, -80, 80, 0)       /* neutral foot x (forward +)           */     \
  /* --- Posture --- */                                                   \
  X(zMin, 15, 400, 55)      /* lowest body height  (J0)             */     \
  X(zMax, 15, 400, 100)     /* highest body height (J255)           */     \
  X(zDef, 15, 400, 80)      /* height at power-up                   */     \
  X(pitchMax, 0, 45, 15)    /* G0 / G255 = -/+ this many degrees    */     \
  X(pitchStep, 1, 15, 2)    /* Q / P increment                      */     \
  X(rollMax, 0, 45, 10)     /* $ROLL 0 / 255 = -/+ this many deg    */     \
  /* --- Gait --- */                                                      \
  X(stepLen, 0, 150, 40)                                                  \
  X(stepHt, 0, 100, 20)                                                   \
  X(trotMs, 150, 5000, 600)  /* full trot cycle                     */     \
  X(crawlMs, 300, 10000, 2000) /* full crawl cycle                  */     \
  X(tickMs, 10, 60, 20)      /* servo update period                 */     \
  X(trn, 0, 5000, 300)       /* default smoothing for stop/manual   */     \
  /* --- Nozzle --- */                                                    \
  X(nzMin, 0, 180, 30)                                                    \
  X(nzMax, 0, 180, 150)                                                   \
  X(nzHome, 0, 180, 90)                                                   \
  X(nzMode, 0, 2, 2)   /* 0 step per H/K, 1 move to limit, 2 auto sweep */ \
  X(nzStep, 1, 90, 10)                                                    \
  X(nzSpeed, 1, 30, 2) /* degrees per tick when moving                 */ \
  X(nzRev, 0, 1, 0)    /* 1 = "up" means decreasing angle              */ \
  /* --- Safety / protocol --- */                                         \
  X(pumpMaxS, 0, 900, 0) /* auto pump OFF after N s (0 = never)       */  \
  X(stopPump, 0, 1, 0)   /* 1 = "S" also turns the pump OFF           */  \
  X(btWdMs, 0, 30000, 0) /* stop walking if silent N ms (0 = off)     */  \
  X(echo, 0, 1, 1)       /* 1 = send @EV / @ERR feedback lines        */

#define PARAM_ENUM(n, mn, mx, df) P_##n,
enum ParamId { PARAM_LIST(PARAM_ENUM) PARAM_COUNT };
