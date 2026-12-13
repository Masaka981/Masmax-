// Runs the real PORT-CRANE Rev B firmware on a PC against a simulated crane:
// four DC gear motors (first-order speed response, dead band, brake/coast)
// with 20-slot single-channel encoders, limit switches, a spreader whose
// twistlocks pick up containers, and a swinging rope pendulum.
//   g++ -std=c++17 -O2 -I stubs -x c++ crane_b_test.cpp -o crane_b_test && ./crane_b_test
#include "Arduino.h"
#include "EEPROM.h"
#include "Servo.h"
uint32_t g_millis = 0; int g_pins[64]; int g_pwm[64]; void (*g_isr[64])();
int g_servoUs[16]; int g_servoCount = 0;
FakeSerial Serial; FakeEEPROM EEPROM;
#include "../PortCraneB/PortCraneB.ino"
#include <cstdio>
#include <vector>

static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { printf("FAIL: %s\n", msg); fails++; } else printf("ok   %s\n", msg); } while (0)

// ---------------- simulated motors ----------------
struct Motor {
  double pos = 0, vel = 0;   // mm along the axis, mm/s
  double vmax;               // no-load speed at PWM 255 (mm/s)
  double gain = 1;           // motor-to-motor spread; 0 = jammed
  double cpm;                // real encoder counts per metre
  int32_t lastCnt = 0;
  int encPin;
};
Motor mot[NMOT];
const double DEAD = 35;      // PWM below which the motor does not turn
bool estopPressed = false;

void initMotors() {
  const double vm[NMOT] = {136, 136, 132, 105};   // mm/s at full PWM (capstan 39.6 mm/rev)
  const double cp[NMOT] = {1010.6, 1010.6, 1010.6, 1273.2};
  const int ep[NMOT] = {PIN_ENC0, PIN_ENC1, PIN_ENC2, PIN_ENC3};
  for (int m = 0; m < NMOT; m++) { mot[m].vmax = vm[m]; mot[m].cpm = cp[m]; mot[m].encPin = ep[m]; }
  mot[0].gain = 1.06; mot[1].gain = 0.93;   // land and sea gantry motors are not identical
}
int32_t physCnt(const Motor &m) { return (int32_t)floor(m.pos * m.cpm / 1000.0); }
void stepMotors(double dt) {
  for (int m = 0; m < NMOT; m++) {
    Motor &M = mot[m];
    int in1 = g_pins[PIN_IN0A + 2 * m], in2 = g_pins[PIN_IN0A + 2 * m + 1], pwm = g_pwm[PWM_PIN[m]];
    double vss = 0, tau = 0.025;
    if (g_pins[PIN_STBY] == LOW) tau = 0.15;                       // coasting
    else if (in1 == HIGH && in2 == HIGH) { vss = 0; tau = 0.008; } // short brake
    else {
      int raw = (in1 == HIGH && in2 == LOW) ? 1 : -1;
      if (P[P_gInv + MOT_AX[m]]) raw = -raw;
      vss = raw * std::max(0.0, pwm - DEAD) / (255 - DEAD) * M.vmax * M.gain;
      if (m == 3) vss -= 6;                                        // load on the hoist: slower up, faster down
    }
    if (M.gain == 0) vss = 0;
    M.vel += (vss - M.vel) * std::min(1.0, dt / tau);
    M.pos += M.vel * dt;
    int32_t c = physCnt(M);
    while (M.lastCnt != c) {                                       // one interrupt per slot edge
      M.lastCnt += c > M.lastCnt ? 1 : -1;
      g_pins[M.encPin] ^= 1;
      if (g_isr[M.encPin]) g_isr[M.encPin]();
    }
  }
}

// ---------------- simulated world ----------------
const float GROUND = 40, BOX_H = 30;
struct Box { float g, t, z; };
std::vector<Box> boxes = {{230, 600, GROUND}, {230, 600, GROUND + BOX_H}};
int carried = -1;
double th = 0, thd = 0, lastX = 0, lastV = 0; bool pendInit = false;

float phys(int a) { return a == AG ? (float)(0.5 * (mot[0].pos + mot[1].pos)) : (float)mot[a + 1].pos; }
float surfaceBelow(float g, float t) {
  float top = GROUND;
  for (int i = 0; i < (int)boxes.size(); i++) {
    if (i == carried) continue;
    const Box &b = boxes[i];
    if (fabs(b.g - g) < 69 && fabs(b.t - t) < 14) top = std::max(top, b.z + BOX_H);
  }
  return top;
}
bool locksTurned() { return g_servoUs[0] > 1472; }  // past 90 deg
void updateWorld() {
  float g = phys(AG), t = phys(AT), h = phys(AH);
  g_pins[PIN_LIM_G] = mot[0].pos <= 0 ? LOW : HIGH;   // switch on the land-side bogie
  g_pins[PIN_LIM_T] = t <= 0 ? LOW : HIGH;
  g_pins[PIN_LIM_H] = h >= P[P_hTop] ? LOW : HIGH;   // screw limit on the drum shaft
  g_pins[PIN_ESTOP] = estopPressed ? HIGH : LOW;
  float bottom = carried >= 0 ? h - BOX_H : h;
  bool landed = bottom <= surfaceBelow(g, t) + 0.3f;
  g_pins[PIN_LANDED] = landed ? LOW : HIGH;
  bool lk = locksTurned();
  if (lk && carried < 0 && landed) {
    for (int i = 0; i < (int)boxes.size(); i++)   // the twistlocks only catch if they went into the roof slots
      if (fabs(boxes[i].g - g) < 3 && fabs(boxes[i].t - t) < 2.5 && fabs(boxes[i].z + BOX_H - h) < 1.5) carried = i;
  }
  if (carried >= 0) {
    Box &b = boxes[carried];
    b.g = g; b.t = t; b.z = std::max(h - BOX_H, surfaceBelow(g, t));
    if (!lk) carried = -1;
  }
  double x = t / 1000.0, L = pendulumL();
  if (!pendInit) { lastX = x; lastV = 0; pendInit = true; }
  double v = (x - lastX) / 0.001, acc = (v - lastV) / 0.001;
  lastX = x; lastV = v;
  thd += (-(9.81 / L) * sin(th) - acc / L * cos(th)) * 0.001;
  th += thd * 0.001;
}
void run(uint32_t ms) {
  for (uint32_t i = 0; i < ms; i++) {
    for (int k = 0; k < 4; k++) stepMotors(0.00025);
    g_millis++;
    updateWorld();
    loop();
  }
}
std::string cmd(const std::string &s, uint32_t settle = 30) {
  Serial.out.clear(); for (char c : s) Serial.in.push_back(c); run(settle); return Serial.out;
}
bool has(const std::string &out, const char *s) { return out.find(s) != std::string::npos; }
std::string waitFor(const char *ev, uint32_t maxMs) {
  std::string all;
  for (uint32_t t = 0; t < maxMs; t += 10) {
    Serial.out.clear(); run(10); all += Serial.out;
    if (has(all, ev)) break;
  }
  return all;
}
void waitIdle(uint32_t maxMs) {
  for (uint32_t t = 0; t < maxMs; t += 10) {
    run(10);
    if (state() == ST_IDLE && fabs(ax[AG].pCmd - ax[AG].pRef) < 1e-3 && fabs(ax[AT].pCmd - ax[AT].pRef) < 1e-3) { run(200); return; }
  }
  printf("     (waitIdle timed out)\n");
}
double swayMm() { return pendulumL() * 1000.0 * fabs(th); }
double residualSway(uint32_t ms) {
  double m = 0;
  for (uint32_t i = 0; i < ms; i += 5) { run(5); m = std::max(m, swayMm()); }
  return m;
}

int main() {
  for (int p = 0; p < 64; p++) g_pins[p] = HIGH;
  g_pins[PIN_ESTOP] = LOW;
  initMotors();
  mot[0].pos = mot[1].pos = 200; mot[2].pos = 300; mot[3].pos = 380;
  for (int m = 0; m < NMOT; m++) mot[m].lastCnt = physCnt(mot[m]);
  setup();
  updateWorld();
  CHECK(!locksTurned() && g_servoUs[0] > 0, "twistlocks driven OPEN at power-up");
  CHECK(has(Serial.out, "@INFO PORT-CRANE 2.1B"), "prints @INFO at boot");
  CHECK(g_isr[PIN_ENC0] && g_isr[PIN_ENC1] && g_isr[PIN_ENC2] && g_isr[PIN_ENC3], "4 encoder interrupts attached");
  cmd("$SET stMs 0\n");

  std::string r = cmd("M 100 100 100\n");
  CHECK(has(r, "@ERR NOT HOMED"), "absolute moves refused before homing");

  // ---- encoders follow the motors ----
  float h0 = posMm(AH);
  for (int i = 0; i < 4; i++) cmd("J 0 0 -40\n", 300);
  cmd("J 0 0 0\n", 400);
  printf("     hoist jogged down: firmware %.1f mm, real %.1f mm\n", h0 - posMm(AH), 380 - phys(AH));
  CHECK(posMm(AH) < h0 - 5 && fabs((h0 - posMm(AH)) - (380 - phys(AH))) < 2.0, "hoist encoder counts the real travel");

  // ---- homing ----
  r = cmd("$H\n");
  CHECK(has(r, "HOME START"), "$H starts homing");
  r = waitFor("HOME DONE", 120000);
  CHECK(has(r, "HOME DONE") && !has(r, "@ERR"), "homing completes");
  run(500);
  printf("     after homing: real g=%.2f (land %.2f sea %.2f) t=%.2f h=%.2f\n", phys(AG), mot[0].pos, mot[1].pos, phys(AT), phys(AH));
  CHECK(fabs(phys(AG) - P[P_gMin]) < 2 && fabs(phys(AT) - P[P_tMin]) < 2, "gantry/trolley parked at min after homing");
  CHECK(fabs(phys(AH) - (P[P_hTop] - P[P_homeOff])) < 1.5, "hoist parked just below the screw limit");
  CHECK(fabs(posMm(AG) - phys(AG)) < 1.5 && fabs(posMm(AH) - phys(AH)) < 1.5, "firmware coordinates match the real crane");

  // ---- jog dead-man ----
  cmd("J 0 50 0\n", 200);
  float t0 = phys(AT);
  r = waitFor("WATCHDOG", 2000);
  CHECK(has(r, "WATCHDOG"), "jog stops when the console goes silent (dead-man)");
  run(1500);
  float t1 = phys(AT); run(300);
  CHECK(t1 > t0 && fabs(phys(AT) - t1) < 0.05, "trolley really stopped (brake) after watchdog");

  // ---- soft limit ----
  for (int i = 0; i < 100; i++) cmd("J 0 100 0\n", 100);
  printf("     trolley at end of jog: %.2f (tMax %d)\n", phys(AT), P[P_tMax]);
  CHECK(phys(AT) <= P[P_tMax] + 2 && phys(AT) > P[P_tMax] - 3, "trolley stops at soft limit tMax");
  cmd("J 0 0 0\n", 1500);

  // ---- position accuracy and gantry sync ----
  cmd("M 300 400 *\n"); waitIdle(20000);
  printf("     M 300 400: real g=%.2f (land %.2f sea %.2f) t=%.2f\n", phys(AG), mot[0].pos, mot[1].pos, phys(AT));
  CHECK(fabs(phys(AG) - 300) < 1.5 && fabs(phys(AT) - 400) < 1.5, "DC position loops reach the target (+-1 encoder count)");
  CHECK(fabs(mot[0].pos - mot[1].pos) < 3, "land and sea gantry motors stay in step");

  // ---- interlocks ----
  cmd("M * 300 200\n"); waitIdle(15000);
  CHECK(fabs(phys(AH) - 200) < 1.5, "hoist moved to 200");
  r = cmd("M 200 * *\n");
  CHECK(has(r, "INTERLOCK"), "gantry move refused with spreader low");
  float g0 = phys(AG);
  for (int i = 0; i < 10; i++) cmd("J 100 0 0\n", 100);
  CHECK(fabs(phys(AG) - g0) < 0.2, "gantry jog blocked with spreader low");
  cmd("J 0 0 0\n", 1000);

  // ---- twistlock rules ----
  r = cmd("L1\n");
  CHECK(has(r, "LOCK refused") && !locksTurned(), "twistlocks will not turn in the air");
  for (int i = 0; i < 60; i++) cmd("J 0 0 -100\n", 100);
  printf("     spreader stopped at h=%.2f (ground %.0f)\n", phys(AH), GROUND);
  CHECK(phys(AH) > GROUND - 2.0 && phys(AH) < GROUND + 2.0, "lowering stops when the spreader lands (slack rope)");
  cmd("J 0 0 0\n", 300);
  r = cmd("L1\n", 300);
  CHECK(has(r, "@EV LOCK") && locksTurned(), "L1 turns the twistlocks once landed");
  CHECK(abs(g_servoUs[0] - (544 + P[P_lkDeg] * (2400 - 544) / 180)) < 2, "servo at lkDeg");
  cmd("J 0 0 60\n", 600); cmd("J 0 0 0\n", 400);
  r = cmd("L0\n");
  CHECK(has(r, "UNLOCK refused") && locksTurned(), "unlock refused in the air");
  for (int i = 0; i < 20; i++) cmd("J 0 0 -100\n", 100);
  cmd("J 0 0 0\n", 300);
  r = cmd("L0\n");
  CHECK(has(r, "@EV UNLOCK") && !locksTurned(), "unlock allowed once landed");

  // ---- automatic pick & place ----
  cmd("M * * 330\n"); waitIdle(12000);
  char pc[96];
  snprintf(pc, sizeof pc, "P 230 600 %.0f 100 150 %.0f\n", GROUND + 2 * BOX_H, GROUND + BOX_H);
  r = cmd(pc);
  CHECK(has(r, "TASK START"), "P command starts pick & place");
  r = waitFor("TASK DONE", 90000);
  CHECK(has(r, "TASK DONE") && !has(r, "@ERR"), "pick & place completes without errors");
  printf("     box1 now at g=%.1f t=%.1f z=%.1f\n", boxes[1].g, boxes[1].t, boxes[1].z);
  CHECK(fabs(boxes[1].g - 100) < 2 && fabs(boxes[1].t - 150) < 2 && fabs(boxes[1].z - GROUND) < 1, "container delivered to the quay");
  CHECK(fabs(boxes[0].g - 230) < 0.01 && fabs(boxes[0].z - GROUND) < 0.01, "container below it untouched");
  CHECK(!locksTurned() && carried < 0, "spreader released the container");
  snprintf(pc, sizeof pc, "P 230 600 %.0f 100 300 %.0f\n", GROUND + 2 * BOX_H, GROUND + BOX_H);
  r = cmd(pc); r += waitFor("@ERR", 60000);
  CHECK(has(r, "NO LANDING") && !locksTurned(), "auto mode stops when the expected container is not there");
  cmd("M * * 330\n"); waitIdle(12000);
  snprintf(pc, sizeof pc, "P 230 600 %.0f 100 300 %.0f\n", GROUND, GROUND + BOX_H);
  r = cmd(pc); r += waitFor("@ERR", 60000);
  CHECK(has(r, "LANDED EARLY") && !locksTurned(), "auto mode stops on an unexpected obstacle");
  CHECK(fabs(boxes[0].g - 230) < 0.01 && carried < 0, "nothing was picked up by mistake");
  cmd("M * * 330\n"); waitIdle(12000);

  // ---- anti-sway shaper ----
  cmd("M * 100 200\n"); waitIdle(20000);
  run(20000); th = thd = 0;
  cmd("$SET shaper 0\n");
  cmd("M * 500 *\n", 10); waitIdle(20000);
  double rawSway = residualSway(3000);
  cmd("M * 100 *\n"); waitIdle(20000); run(30000); th = thd = 0;
  cmd("$SET shaper 1\n");
  cmd("M * 500 *\n", 10); waitIdle(20000);
  double shapedSway = residualSway(3000);
  printf("     residual sway after a 400 mm trolley move: %.2f mm without shaper, %.2f mm with shaper\n", rawSway, shapedSway);
  CHECK(fabs(phys(AT) - 500) < 1.5, "shaped move still ends on target");
  CHECK(shapedSway < rawSway * 0.35, "ZV shaper removes >65% of residual sway (DC drives)");

  // ---- stall and skew protection ----
  cmd("M * * 330\n"); waitIdle(12000);
  mot[2].gain = 0;                                   // jam the trolley (thread off, obstacle...)
  r = cmd("M * 300 *\n"); r += waitFor("@ERR", 5000);
  CHECK(has(r, "STALL T") && state() == ST_IDLE, "jammed trolley motor -> STALL stop");
  mot[2].gain = 1;
  float tj = phys(AT);
  cmd("M * 300 *\n"); waitIdle(15000);
  CHECK(fabs(phys(AT) - 300) < 1.5 && tj > 400, "trolley moves again once freed");
  mot[1].gain = 0.35;                                // sea-side gantry motor weak / slipping
  r = cmd("M 400 * *\n"); r += waitFor("@ERR", 8000);
  CHECK((has(r, "SKEW") || has(r, "STALL g")) && state() == ST_IDLE, "gantry land/sea mismatch -> stop before the portal racks");
  printf("     stopped with land %.1f, sea %.1f\n", mot[0].pos, mot[1].pos);
  mot[1].gain = 0.93;

  // ---- E-stop ----
  for (int i = 0; i < 5; i++) cmd("J 0 -100 0\n", 100);
  estopPressed = true;
  r = cmd("J 0 -100 0\n", 50);
  float tE = phys(AT); run(500);
  CHECK(has(r, "ESTOP button") && fabs(phys(AT) - tE) < 2.5, "E-stop button brakes motion at once");
  CHECK(motU[0] == 0 && motU[2] == 0 && motU[3] == 0 && g_pins[PIN_IN0A + 6] == HIGH && g_pins[PIN_IN0A + 7] == HIGH, "E-stop: all motors in short brake");
  r = cmd("$ST\n");
  CHECK(has(r, "st=ESTOP"), "status shows ESTOP");
  r = cmd("$RESET\n");
  CHECK(has(r, "still pressed"), "reset refused while button pressed");
  estopPressed = false;
  r = cmd("$RESET\n");
  CHECK(has(r, "@EV RESET"), "reset accepted after release");

  // ---- parameters ----
  r = cmd("$GET hCpm\n");
  CHECK(has(r, "@P hCpm 1273 50 30000"), "$GET hCpm");
  r = cmd("$SET lkDeg 150\n");
  CHECK(has(r, "@P lkDeg 150"), "$SET lkDeg");
  cmd("$SAVE\n"); cmd("$SET tV 33\n");
  r = cmd("$LOAD\n");
  CHECK(has(r, "LOADED") && P[P_tV] == 120, "$SAVE / $LOAD round trip");
  r = cmd("$LIST\n");
  CHECK(has(r, "@P gCpm") && has(r, "@P kP") && has(r, "@END LIST"), "$LIST prints the table");
  r = cmd("$OFF\n");
  CHECK(g_pins[PIN_STBY] == LOW, "$OFF puts the TB6612s in standby");

  printf("\n%s (%d failures)\n", fails ? "SOME CRANE B TESTS FAILED" : "ALL CRANE B TESTS PASSED", fails);
  return fails ? 1 : 0;
}
