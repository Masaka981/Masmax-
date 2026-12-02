#pragma once
extern int g_servoDeg[16]; extern bool g_servoAtt[16]; extern int g_servoCount;
extern uint32_t g_attachMs[16];
class Servo {
  int idx;
 public:
  Servo() : idx(g_servoCount++) { g_servoDeg[idx] = -1; }
  uint8_t attach(int) { g_servoAtt[idx] = true; g_attachMs[idx] = millis(); return idx; }
  void detach() { g_servoAtt[idx] = false; }
  bool attached() { return g_servoAtt[idx]; }
  void write(int deg) { g_servoDeg[idx] = deg; }
};
