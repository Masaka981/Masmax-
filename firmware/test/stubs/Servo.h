#pragma once
extern int g_servoUs[16];
extern int g_servoCount;
class Servo {
  int idx;
 public:
  Servo() : idx(g_servoCount++) {}
  void attach(int) {}
  void writeMicroseconds(int us) { g_servoUs[idx] = us; }
  void write(int deg) { g_servoUs[idx] = 544 + (long)deg * (2400 - 544) / 180; }
};
