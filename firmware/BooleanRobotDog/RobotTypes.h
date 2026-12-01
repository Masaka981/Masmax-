#pragma once
#include <Arduino.h>

enum Mode : uint8_t {
  MODE_STAND = 0,   // holding posture (after S / power-up)
  MODE_TROT_F,      // F
  MODE_TROT_B,      // B
  MODE_CRAWL_F,     // E
  MODE_CRAWL_B,     // L
  MODE_MANUAL,      // $LEG / $JNT training poses
  MODE_CAL          // $CAL calibration: all servos at 90 + offset
};

// A value that glides linearly from a to b over d milliseconds.
struct Tween {
  float a, b;
  uint32_t t0;
  uint16_t d;
  float at(uint32_t now) const {
    if (d == 0) return b;
    uint32_t e = now - t0;
    if (e >= d) return b;
    return a + (b - a) * ((float)e / (float)d);
  }
  void go(float to, uint16_t ms, uint32_t now) {
    a = at(now);
    b = to;
    t0 = now;
    d = ms;
  }
  void set(float v) { a = b = v; d = 0; }
};

struct ParamDef {
  const char *name;  // PROGMEM string
  int16_t mn, mx, df;
};

struct LegState {
  Tween x, z;     // foot offset from neutral: x forward +, z lift (up) +
  Tween dh, dk;   // extra hip / knee angle on top of IK (joint training)
  float curX, curZ;  // last rendered foot offset (used to blend out of gaits)
};
