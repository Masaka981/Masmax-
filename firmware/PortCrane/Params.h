// =====================================================================
//  PORT-CRANE runtime parameters (editable over USB/Bluetooth, stored in EEPROM)
//  X(name, min, max, default)
//  Units: mm, mm/s, mm/s^2, ms, % unless noted. "Spm" = steps per mm x 100.
//  "$LIST" prints this table, so the desktop console picks up new lines automatically.
// =====================================================================
#pragma once
#include <stdint.h>

#define PARAM_LIST(X)                                                          \
  /* --- Drive calibration (steps per mm x100, see docs/crane/DESIGN.md) */    \
  X(gSpm, 100, 32000, 4000)  /* gantry: GT2 20T, 1/8 step -> 40.00 st/mm  */   \
  X(tSpm, 100, 32000, 4000)  /* trolley: GT2 20T, 1/8 step -> 40.00 st/mm */   \
  X(hSpm, 100, 32000, 25465) /* hoist: 1/4 st, worm 1:10, drum D20, 2 falls */ \
  X(gInv, 0, 1, 0) X(tInv, 0, 1, 0) X(hInv, 0, 1, 0) /* flip motor dir   */   \
  /* --- Working envelope (home switch = 0 for gantry/trolley)          */   \
  X(gMin, 0, 2000, 5) X(gMax, 0, 2000, 500)                                    \
  X(tMin, 0, 2000, 5) X(tMax, 0, 2000, 700)                                    \
  X(hMin, 0, 2000, 20)   /* lowest spreader height above the desk      */     \
  X(hTop, 50, 2000, 450) /* spreader height when the top switch trips  */     \
  /* --- Speeds and accelerations                                       */   \
  X(gV, 1, 500, 80) X(tV, 1, 500, 120) X(hV, 1, 300, 40)                       \
  X(gA, 10, 3000, 150) X(tA, 10, 3000, 250) X(hA, 10, 3000, 150)              \
  X(homeV, 2, 100, 20)   /* homing approach speed                      */     \
  X(homeOff, 1, 50, 5)   /* back-off after a switch trips              */     \
  X(unhPct, 5, 100, 25)  /* jog speed limit before homing (%)          */     \
  /* --- Safety interlocks                                              */   \
  X(hSafe, 0, 2000, 300) /* gantry may only travel above this height   */     \
  X(hTravel, 0, 2000, 320) /* auto mode carries containers at this h   */     \
  X(slowPct, 5, 100, 30) /* trolley speed limit below hSafe (%)        */     \
  X(landSw, 0, 1, 1)     /* 1 = spreader has a "landed" switch         */     \
  X(jogWd, 0, 5000, 500) /* jog stops if not refreshed for N ms (0=off)*/     \
  /* --- Anti-sway input shaper (ZV) on trolley + gantry                */   \
  X(shaper, 0, 1, 1)                                                           \
  X(ropeL0, 10, 1000, 70) /* pendulum length with spreader at hTop     */     \
  /* --- Automatic pick & place                                         */   \
  X(approach, 0, 200, 25) /* switch to landing speed this far above    */     \
  X(landV, 1, 100, 8)     /* landing speed                              */     \
  X(overTr, 0, 50, 6)     /* max search below the expected height      */     \
  X(dwell, 0, 5000, 400)  /* wait after lock/unlock                     */     \
  /* --- Protocol                                                        */   \
  X(stMs, 0, 5000, 200)  /* auto @ST period (0 = only on $ST)          */     \
  X(echo, 0, 1, 1)       /* 1 = send @EV / @ERR feedback lines         */

#define PARAM_ENUM(n, mn, mx, df) P_##n,
enum ParamId { PARAM_LIST(PARAM_ENUM) PARAM_COUNT };

struct ParamDef {
  const char *name;
  int16_t mn, mx, df;
};
