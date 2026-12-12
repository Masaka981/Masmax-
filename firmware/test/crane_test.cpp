// Runs the real PORT-CRANE firmware on a PC against a simulated crane:
// physical limit switches, a spreader that lands on containers, an
// electromagnet that picks them up, and a swinging rope pendulum.
//   g++ -std=c++17 -I stubs -x c++ crane_test.cpp -o crane_test && ./crane_test
#include "Arduino.h"
#include "EEPROM.h"
uint32_t g_millis = 0; int g_pins[64];
FakeSerial Serial; FakeEEPROM EEPROM;
#include "../PortCrane/PortCrane.ino"
#include <cstdio>
#include <vector>

static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { printf("FAIL: %s\n", msg); fails++; } else printf("ok   %s\n", msg); } while (0)

// ---------------- simulated world ----------------
const float GROUND = 40;     // quay / ship deck height under the spreader (mm)
const float BOX_H = 30;      // HO-scale container height
struct Box { float g, t, z; };  // centre along quay, across quay, bottom height
std::vector<Box> boxes = {{230, 600, GROUND}, {230, 600, GROUND + BOX_H}};  // a stack of two on the ship
int carried = -1;
double physPos[3];  // real position, advanced only by step pulses (firmware may rewrite its counter)
bool estopPressed = false;

// pendulum (trolley direction) for anti-sway measurement
double th = 0, thd = 0, lastX = 0, lastV = 0;
bool pendInit = false;

float phys(int a) { return (float)physPos[a]; }
float surfaceBelow(float g, float t) {
  float top = GROUND;
  for (int i = 0; i < (int)boxes.size(); i++) {
    if (i == carried) continue;
    const Box &b = boxes[i];
    if (fabs(b.g - g) < 69 && fabs(b.t - t) < 14) top = std::max(top, b.z + BOX_H);
  }
  return top;
}
void updateWorld() {
  float g = phys(AG), t = phys(AT), h = phys(AH);
  g_pins[PIN_LIM_G] = g <= 0 ? LOW : HIGH;
  g_pins[PIN_LIM_T] = t <= 0 ? LOW : HIGH;
  g_pins[PIN_LIM_H] = h >= P[P_hTop] ? LOW : HIGH;
  g_pins[PIN_ESTOP] = estopPressed ? HIGH : LOW;
  float bottom = carried >= 0 ? h - BOX_H : h;
  bool landed = bottom <= surfaceBelow(g, t) + 0.3f;
  g_pins[PIN_LANDED] = landed ? LOW : HIGH;
  bool mag = g_pins[PIN_MAGNET] == MAGNET_ON;
  if (mag && carried < 0 && landed) {
    for (int i = 0; i < (int)boxes.size(); i++)
      if (fabs(boxes[i].g - g) < 5 && fabs(boxes[i].t - t) < 5 && fabs(boxes[i].z + BOX_H - h) < 1) carried = i;
  }
  if (carried >= 0) {
    Box &b = boxes[carried];
    b.g = g; b.t = t; b.z = std::max(h - BOX_H, surfaceBelow(g, t));
    if (!mag) carried = -1;
  }
  // pendulum driven by trolley acceleration, 1 ms step
  double x = t / 1000.0, L = pendulumL();
  if (!pendInit) { lastX = x; lastV = 0; pendInit = true; }
  double v = (x - lastX) / 0.001, acc = (v - lastV) / 0.001;
  lastX = x; lastV = v;
  thd += (-(9.81 / L) * sin(th) - acc / L * cos(th)) * 0.001;
  th += thd * 0.001;
}
void run(uint32_t ms) {
  for (uint32_t i = 0; i < ms; i++) {
    for (uint32_t k = 0; k < STEP_TICK_HZ / 1000; k++) {
      int32_t before[3] = {stepPos[0], stepPos[1], stepPos[2]};
      stepTick();
      for (int a = 0; a < 3; a++) physPos[a] += (stepPos[a] - before[a]) / spm(a);
    }
    g_millis++;
    updateWorld();
    loop();
  }
}
std::string cmd(const std::string &s, uint32_t settle = 30) {
  Serial.out.clear(); for (char c : s) Serial.in.push_back(c); run(settle); return Serial.out;
}
bool has(const std::string &out, const char *s) { return out.find(s) != std::string::npos; }
// Run until the firmware prints `ev` (or timeout); returns everything printed.
std::string waitFor(const char *ev, uint32_t maxMs) {
  std::string all;
  for (uint32_t t = 0; t < maxMs; t += 10) {
    Serial.out.clear(); run(10); all += Serial.out;
    if (has(all, ev)) break;
  }
  return all;
}
// Run until every axis (including the shaper tail) has stopped.
void waitIdle(uint32_t maxMs) {
  for (uint32_t t = 0; t < maxMs; t += 10) {
    run(10);
    if (state() == ST_IDLE && fabs(ax[AG].pCmd - ax[AG].pRef) < 1e-3 && fabs(ax[AT].pCmd - ax[AT].pRef) < 1e-3) return;
  }
  printf("     (waitIdle timed out)\n");
}
double swayMm() { return pendulumL() * 1000.0 * fabs(th); }
// amplitude of residual sway over the next `ms`
double residualSway(uint32_t ms) {
  double m = 0;
  for (uint32_t i = 0; i < ms; i += 5) { run(5); m = std::max(m, swayMm()); }
  return m;
}

int main() {
  // physical crane somewhere in the middle at power-up
  for (int p = 0; p < 64; p++) g_pins[p] = HIGH;
  g_pins[PIN_ESTOP] = LOW;
  physPos[AG] = 200; physPos[AT] = 300; physPos[AH] = 380;  // firmware will guess "hoist at the top"
  setup();
  updateWorld();
  CHECK(g_pins[PIN_MAGNET] != MAGNET_ON, "magnet OFF at power-up");
  CHECK(has(Serial.out, "@INFO PORT-CRANE 1.0"), "prints @INFO at boot");
  cmd("$SET stMs 0\n");

  std::string r = cmd("?\n");
  CHECK(has(r, "@INFO PORT-CRANE"), "answers ? probe");
  r = cmd("M 100 100 100\n");
  CHECK(has(r, "@ERR NOT HOMED"), "absolute moves refused before homing");
  r = cmd("P 1 2 3 4 5 6\n");
  CHECK(has(r, "@ERR NOT HOMED"), "auto mode refused before homing");

  // ---- homing ----
  r = cmd("$H\n");
  CHECK(has(r, "HOME START"), "$H starts homing");
  r = waitFor("HOME DONE", 120000);
  CHECK(has(r, "HOME DONE"), "homing completes");
  printf("     after homing: phys g=%.2f t=%.2f h=%.2f\n", phys(AG), phys(AT), phys(AH));
  CHECK(fabs(phys(AG) - P[P_gMin]) < 0.5 && fabs(phys(AT) - P[P_tMin]) < 0.5, "gantry/trolley parked at min after homing");
  CHECK(fabs(phys(AH) - (P[P_hTop] - P[P_homeOff])) < 0.5, "hoist parked just below top switch");
  CHECK(fabs(posMm(AG) - phys(AG)) < 0.3 && fabs(posMm(AH) - phys(AH)) < 0.3, "firmware coordinates match the real crane");

  // ---- jog dead-man ----
  cmd("J 0 50 0\n", 200);
  float t0 = phys(AT);
  r = waitFor("WATCHDOG", 2000);
  CHECK(has(r, "WATCHDOG"), "jog stops when the console goes silent (dead-man)");
  run(1500);
  float t1 = phys(AT); run(300);
  CHECK(t1 > t0 && fabs(phys(AT) - t1) < 0.01, "trolley really stopped after watchdog");

  // ---- soft limit ----
  for (int i = 0; i < 100; i++) cmd("J 0 100 0\n", 100);
  printf("     trolley at end of jog: %.2f (tMax %d)\n", phys(AT), P[P_tMax]);
  CHECK(phys(AT) <= P[P_tMax] + 0.2 && phys(AT) > P[P_tMax] - 2, "trolley stops at soft limit tMax");
  cmd("J 0 0 0\n", 1500);

  // ---- interlocks ----
  cmd("M * 300 200\n"); waitIdle(15000);
  CHECK(fabs(phys(AH) - 200) < 0.3, "hoist moved to 200");
  r = cmd("M 300 * *\n");
  CHECK(has(r, "INTERLOCK"), "gantry move refused with spreader low");
  r = cmd("M 300 * 100\n");
  CHECK(has(r, "INTERLOCK"), "gantry move refused when the same move lowers the hoist");
  float g0 = phys(AG);
  for (int i = 0; i < 10; i++) cmd("J 100 0 0\n", 100);
  CHECK(fabs(phys(AG) - g0) < 0.01, "gantry jog blocked with spreader low");
  float tA = phys(AT), maxV = 0;
  for (int i = 0; i < 20; i++) { float p = phys(AT); cmd("J 0 -100 0\n", 100); maxV = std::max(maxV, (p - phys(AT)) * 10); }
  printf("     trolley speed with spreader low: %.1f mm/s (limit %d)\n", maxV, P[P_tV] * P[P_slowPct] / 100);
  CHECK(tA > phys(AT) && maxV <= P[P_tV] * P[P_slowPct] / 100.0f + 1.0f, "trolley slowed below hSafe");
  cmd("J 0 0 0\n", 1000);

  // ---- magnet rules ----
  r = cmd("L1\n");
  CHECK(has(r, "@EV LOCK") && g_pins[PIN_MAGNET] == MAGNET_ON, "L1 locks spreader");
  r = cmd("L0\n");
  CHECK(has(r, "UNLOCK refused") && g_pins[PIN_MAGNET] == MAGNET_ON, "unlock refused in the air");
  // lower onto the ground: slack-rope stop
  for (int i = 0; i < 60; i++) cmd("J 0 0 -100\n", 100);
  printf("     spreader stopped at h=%.2f (ground %.0f)\n", phys(AH), GROUND);
  CHECK(phys(AH) > GROUND - 1.0 && phys(AH) < GROUND + 1.0, "lowering stops when the spreader lands (slack rope)");
  cmd("J 0 0 0\n", 300);
  r = cmd("L0\n");
  CHECK(has(r, "@EV UNLOCK") && g_pins[PIN_MAGNET] != MAGNET_ON, "unlock allowed once landed");

  // ---- automatic pick & place ----
  cmd("M * * 330\n"); waitIdle(12000);
  char pc[96];
  // h = spreader height at landing = top of the box being picked / top of the box once placed.
  // pick the TOP container of the ship stack (top at 40+30+30=100), place it on the quay (top 70)
  snprintf(pc, sizeof pc, "P 230 600 %.0f 100 150 %.0f\n", GROUND + 2 * BOX_H, GROUND + BOX_H);
  r = cmd(pc);
  CHECK(has(r, "TASK START"), "P command starts pick & place");
  r = waitFor("TASK DONE", 90000);
  CHECK(has(r, "TASK DONE") && !has(r, "@ERR"), "pick & place completes without errors");
  printf("     box1 now at g=%.1f t=%.1f z=%.1f\n", boxes[1].g, boxes[1].t, boxes[1].z);
  CHECK(fabs(boxes[1].g - 100) < 1 && fabs(boxes[1].t - 150) < 1 && fabs(boxes[1].z - GROUND) < 1, "container delivered to the quay");
  CHECK(fabs(boxes[0].g - 230) < 0.01 && fabs(boxes[0].z - GROUND) < 0.01, "container below it untouched");
  CHECK(g_pins[PIN_MAGNET] != MAGNET_ON && carried < 0, "spreader released the container");
  // ship stack now has one box (top at 70). Expecting two boxes (top 100) -> nothing found.
  snprintf(pc, sizeof pc, "P 230 600 %.0f 100 300 %.0f\n", GROUND + 2 * BOX_H, GROUND + BOX_H);
  r = cmd(pc); r += waitFor("@ERR", 60000);
  CHECK(has(r, "NO LANDING") && g_pins[PIN_MAGNET] != MAGNET_ON, "auto mode stops when the expected container is not there");
  // expecting bare deck (40) but a box is there (top 70) -> spreader touches it early
  snprintf(pc, sizeof pc, "P 230 600 %.0f 100 300 %.0f\n", GROUND, GROUND + BOX_H);
  cmd("M * * 330\n"); waitIdle(12000);
  r = cmd(pc); r += waitFor("@ERR", 60000);
  CHECK(has(r, "LANDED EARLY") && g_pins[PIN_MAGNET] != MAGNET_ON, "auto mode stops on an unexpected obstacle");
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
  CHECK(fabs(phys(AT) - 500) < 0.3, "shaped move still ends on target");
  CHECK(shapedSway < rawSway * 0.25, "ZV shaper removes >75% of residual sway");

  // ---- E-stop ----
  cmd("L1\n");
  for (int i = 0; i < 5; i++) cmd("J 0 -100 0\n", 100);
  estopPressed = true;
  r = cmd("J 0 -100 0\n", 50);
  float tE = phys(AT); run(500);
  CHECK(has(r, "ESTOP button") && fabs(phys(AT) - tE) < 0.01, "E-stop button stops motion at once");
  CHECK(g_pins[PIN_MAGNET] == MAGNET_ON && g_pins[PIN_EN] == LOW, "E-stop keeps magnet and holding torque (no dropped load)");
  r = cmd("$ST\n");
  CHECK(has(r, "st=ESTOP"), "status shows ESTOP");
  r = cmd("J 0 50 0\n");
  CHECK(has(r, "@ERR ESTOP"), "commands refused during E-stop");
  r = cmd("$RESET\n");
  CHECK(has(r, "still pressed"), "reset refused while button pressed");
  estopPressed = false;
  r = cmd("$RESET\n");
  CHECK(has(r, "@EV RESET"), "reset accepted after release");
  cmd("J 0 30 0\n", 200);
  r = cmd("J 0 30 !", 20);
  CHECK(has(r, "ESTOP software") && state() == ST_ESTOP, "'!' is an immediate software E-stop, even mid-line");
  cmd("$RESET\n");

  // ---- parameters ----
  r = cmd("$GET tV\n");
  CHECK(has(r, "@P tV 120 1 500"), "$GET");
  r = cmd("$SET tV 9999\n");
  CHECK(has(r, "@P tV 500"), "$SET clamps to max");
  cmd("$SAVE\n"); cmd("$SET tV 33\n");
  r = cmd("$LOAD\n");
  CHECK(has(r, "LOADED") && P[P_tV] == 500, "$SAVE / $LOAD round trip");
  r = cmd("$LIST\n");
  CHECK(has(r, "@P gSpm") && has(r, "@END LIST"), "$LIST prints the table");
  r = cmd("$SET nope 1\n");
  CHECK(has(r, "UNKNOWN PARAM"), "unknown parameter rejected");

  printf("\n%s (%d failures)\n", fails ? "SOME CRANE TESTS FAILED" : "ALL CRANE TESTS PASSED", fails);
  return fails ? 1 : 0;
}
