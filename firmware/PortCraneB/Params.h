// =====================================================================
//  PORT-CRANE Rev B runtime parameters (editable over USB/Bluetooth, stored in EEPROM)
//  X(name, min, max, default)
//  Units: mm, mm/s, mm/s^2, ms, % unless noted. "Cpm" = encoder counts per metre.
//  "$LIST" prints this table, so the desktop console picks up new lines automatically.
// =====================================================================
#pragma once
#include <stdint.h>

#define PARAM_LIST(X)                                                          \
  /* --- Drive calibration (see mechanical/revB/README.md)              */   \
  X(gCpm, 50, 30000, 1011) /* gantry: 40 counts/rev, capstan 39.6 mm/rev */   \
  X(tCpm, 50, 30000, 1011) /* trolley: same capstan                      */   \
  X(hCpm, 50, 30000, 1273) /* hoist: drum D20 direct, 2 falls = 31.4 mm/rev */ \
  X(gInv, 0, 1, 0) X(tInv, 0, 1, 0) X(hInv, 0, 1, 0) /* flip motor dir   */   \
  /* --- Working envelope (home switch = 0 for gantry/trolley)          */   \
  X(gMin, 0, 2000, 5) X(gMax, 0, 2000, 500)                                    \
  X(tMin, 0, 2000, 5) X(tMax, 0, 2000, 690)                                    \
  X(hMin, 0, 2000, 20)   /* lowest spreader height above the desk      */     \
  X(hTop, 50, 2000, 475) /* spreader height when the screw limit trips */     \
  /* --- Speeds and accelerations                                       */   \
  X(gV, 1, 500, 80) X(tV, 1, 500, 120) X(hV, 1, 300, 60)                       \
  X(gA, 10, 3000, 150) X(tA, 10, 3000, 250) X(hA, 10, 3000, 150)              \
  X(homeV, 2, 100, 20)   /* homing approach speed                      */     \
  X(homeOff, 1, 50, 5)   /* back-off after a switch trips              */     \
  X(unhPct, 5, 100, 25)  /* jog speed limit before homing (%)          */     \
  /* --- DC motor loop (per motor: PWM = ff*v + kP*e + kI*sum(e))       */   \
  X(gFf, 0, 1000, 164)   /* PWM at 100 mm/s, gantry                    */     \
  X(tFf, 0, 1000, 164)   /* PWM at 100 mm/s, trolley                   */     \
  X(hFf, 0, 1000, 205)   /* PWM at 100 mm/s, hoist                     */     \
  X(hLoad, 0, 100, 15)   /* extra PWM when hoisting up (load weight)   */     \
  X(kP, 0, 2000, 120)    /* PWM per mm of error x10                    */     \
  X(kI, 0, 2000, 150)    /* PWM per mm.s of error x10                  */     \
  X(pwmMin, 0, 200, 40)  /* PWM where the motor starts to turn         */     \
  X(ferr, 1, 200, 25)    /* following error -> STALL stop (mm)         */     \
  X(skew, 1, 100, 12)    /* land/sea gantry difference -> SKEW stop    */     \
  /* --- Twistlock servo                                                */   \
  X(lkDeg, 0, 180, 135)  /* servo angle: locked                        */     \
  X(ulDeg, 0, 180, 45)   /* servo angle: open                          */     \
  /* --- Safety interlocks                                              */   \
  X(hSafe, 0, 2000, 300) /* gantry may only travel above this height   */     \
  X(hTravel, 0, 2000, 320) /* auto mode carries containers at this h   */     \
  X(slowPct, 5, 100, 30) /* trolley speed limit below hSafe (%)        */     \
  X(landSw, 0, 1, 1)     /* 1 = spreader has a "landed" switch         */     \
  X(jogWd, 0, 5000, 500) /* jog stops if not refreshed for N ms (0=off)*/     \
  /* --- Anti-sway input shaper (ZV) on trolley + gantry                */   \
  X(shaper, 0, 1, 1)                                                           \
  X(ropeL0, 10, 1000, 60) /* pendulum length with spreader at hTop     */     \
  /* --- Automatic pick & place                                         */   \
  X(approach, 0, 200, 25) /* switch to landing speed this far above    */     \
  X(landV, 1, 100, 8)     /* landing speed                              */     \
  X(overTr, 0, 50, 6)     /* max search below the expected height      */     \
  X(dwell, 0, 5000, 600)  /* wait after lock/unlock (servo travel)      */     \
  /* --- Protocol                                                        */   \
  X(stMs, 0, 5000, 200)  /* auto @ST period (0 = only on $ST)          */     \
  X(echo, 0, 1, 1)       /* 1 = send @EV / @ERR feedback lines         */

#define PARAM_ENUM(n, mn, mx, df) P_##n,
enum ParamId { PARAM_LIST(PARAM_ENUM) PARAM_COUNT };

struct ParamDef {
  const char *name;
  int16_t mn, mx, df;
};
