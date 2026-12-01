// Runs the real firmware source on a PC with fake time, serial, servos and EEPROM.
#include "Arduino.h"
#include "Servo.h"
#include "EEPROM.h"
uint32_t g_millis = 0; int g_pins[64]; int g_servoUs[16]; int g_servoCount = 0;
FakeSerial Serial; FakeEEPROM EEPROM;
#include "../BooleanRobotDog/BooleanRobotDog.ino"
#include <cstdio>
#include <cassert>

static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { printf("FAIL: %s\n", msg); fails++; } else printf("ok   %s\n", msg); } while (0)

static void run(uint32_t ms) { uint32_t end = g_millis + ms; while (g_millis < end) { g_millis++; loop(); } }
static std::string cmd(const std::string &s, uint32_t settle = 60) {
  Serial.out.clear(); for (char c : s) Serial.in.push_back(c); run(settle); return Serial.out;
}
static float servoDeg(int i) { return (g_servoUs[i] - 544) * 180.0f / 1856.0f; }
static bool pumpIsOn() { return g_pins[PIN_PUMP] == (PUMP_ACTIVE_LOW ? LOW : HIGH); }

int main() {
  setup();
  CHECK(!pumpIsOn(), "pump OFF at power-up");
  CHECK(Serial.out.find("@INFO BOOLEAN-DOG") != std::string::npos, "prints @INFO at boot");
  run(100);
  std::string r = cmd("$?\n");
  CHECK(r.find("@INFO BOOLEAN-DOG 2.0") != std::string::npos, "answers $? probe");
  float hip0 = servoDeg(0), knee0 = servoDeg(1);
  printf("     stand FL hip=%.1f knee=%.1f  FR hip=%.1f knee=%.1f\n", hip0, knee0, servoDeg(2), servoDeg(3));
  CHECK(fabs(hip0 + servoDeg(2) - 180) < 0.6 && fabs(knee0 + servoDeg(3) - 180) < 0.6, "left/right servos mirrored");

  r = cmd("J255\n");  CHECK(r.find("@EV J255") != std::string::npos, "J255 accepted");
  r = cmd("G255\n");  CHECK(r.find("@ERR posture G255") != std::string::npos, "G255 at max height rejected (safety)");
  r = cmd("J128");    CHECK(r.find("@EV J128") != std::string::npos, "J128 without terminator accepted (timeout)");
  r = cmd("G255\n");  CHECK(r.find("@EV G255") != std::string::npos, "G255 at mid height accepted");
  r = cmd("G128\n");
  r = cmd("QQP");     CHECK(r.find("@EV Q") != std::string::npos && r.find("@EV P") != std::string::npos, "Q / P step pitch");
  r = cmd("G128J141"); CHECK(r.find("@EV G128") != std::string::npos && r.find("@EV J141") != std::string::npos, "back-to-back J/G");

  r = cmd("M");  CHECK(pumpIsOn(), "M turns pump ON");
  r = cmd("n");  CHECK(!pumpIsOn(), "n turns pump OFF");
  r = cmd("$SET pumpMaxS 2\n"); cmd("M"); run(2500);
  CHECK(!pumpIsOn(), "pump auto-off after pumpMaxS");
  cmd("$SET pumpMaxS 0\n");

  // trot: only diagonal pairs may be lifted -> measure knee motion over a cycle
  cmd("F");
  bool okPairs = true; float minFLk = 999, maxFLk = -999;
  for (int i = 0; i < 1200; i += 20) {
    run(20);
    float flk = servoDeg(1), brk = servoDeg(7);
    minFLk = std::min(minFLk, flk); maxFLk = std::max(maxFLk, flk);
    // FL and BR are in phase: their knee servo angles (after mirroring) move together
    if (fabs((flk - knee0) - (-(brk - (180 - knee0)))) > 3.0f) okPairs = false;
  }
  CHECK(maxFLk - minFLk > 5, "trot moves the legs");
  CHECK(okPairs, "trot moves FL and BR together (diagonal pairing)");
  r = cmd("S"); run(600);
  CHECK(fabs(servoDeg(0) - hip0) < 1.0 && fabs(servoDeg(1) - knee0) < 1.0, "S returns to home pose");

  r = cmd("$LEG 1 0 25 200\n"); run(300);
  CHECK(r.find("@OK LEG") != std::string::npos && fabs(servoDeg(1) - knee0) > 5, "$LEG lifts FL");
  CHECK(fabs(servoDeg(3) - (180 - knee0)) < 0.6, "$LEG leaves FR alone");
  r = cmd("$LEG 1 400 0 0\n"); CHECK(r.find("@ERR reach") != std::string::npos, "$LEG out of reach rejected");
  r = cmd("$JNT 15 10 0 0\n"); run(50); CHECK(r.find("@OK JNT") != std::string::npos, "$JNT accepted");
  r = cmd("$NEUTRAL 0\n"); run(50); CHECK(fabs(servoDeg(0) - hip0) < 1.0, "$NEUTRAL back to home");

  r = cmd("$ROLL 255\n"); CHECK(r.find("@EV ROLL 255") != std::string::npos, "$ROLL accepted");
  cmd("$ROLL 128\n");

  r = cmd("$GET FLh_off\n"); CHECK(r.find("@P FLh_off 0 -90 90") != std::string::npos, "$GET");
  r = cmd("$SET FLh_off 7\n"); run(40); CHECK(fabs(servoDeg(0) - (hip0 + 7)) < 0.6, "$SET offset moves servo live");
  r = cmd("$SET FLh_off 999\n"); CHECK(r.find("@P FLh_off 90") != std::string::npos, "$SET clamps to max");
  cmd("$SET FLh_off 7\n");
  r = cmd("$SAVE\n"); CHECK(r.find("@OK SAVE") != std::string::npos, "$SAVE");
  cmd("$DEFAULTS\n"); r = cmd("$GET FLh_off\n"); CHECK(r.find("@P FLh_off 0 ") != std::string::npos, "$DEFAULTS");
  r = cmd("$LOAD\n"); r = cmd("$GET FLh_off\n"); CHECK(r.find("@P FLh_off 7 ") != std::string::npos, "$LOAD restores EEPROM");
  r = cmd("$LIST\n", 200); int n = 0; for (size_t p = 0; (p = r.find("@P ", p)) != std::string::npos; p++) n++;
  CHECK(n == PARAM_COUNT && r.find("@END LIST") != std::string::npos, "$LIST lists every parameter");

  // EEPROM survives a reboot
  g_servoCount = 0; setup(); r = cmd("$GET FLh_off\n"); CHECK(r.find("@P FLh_off 7 ") != std::string::npos, "params survive reboot");

  r = cmd("$CAL\n"); run(40);
  CHECK(fabs(servoDeg(0) - 97) < 0.6 && fabs(servoDeg(2) - 90) < 0.6, "$CAL = 90 + offset");
  r = cmd("$RAW 2 120\n"); run(40); CHECK(fabs(servoDeg(2) - 120) < 0.6, "$RAW in calibration");
  cmd("S"); run(400);
  r = cmd("$RAW 2 120\n"); CHECK(r.find("@ERR") != std::string::npos, "$RAW refused outside calibration");

  cmd("$SET btWdMs 500\n"); cmd("F"); run(800);
  r = Serial.out; CHECK(r.find("WATCHDOG") != std::string::npos, "watchdog stops gait when link silent");
  cmd("$SET btWdMs 0\n");

  cmd("H"); run(5000); float nz1 = servoDeg(8); run(1000); float nz2 = servoDeg(8);
  CHECK(fabs(nz1 - nz2) > 1, "H starts nozzle sweep (nzMode 2)");
  cmd("$NZH\n"); run(100); nz1 = servoDeg(8); run(500);
  CHECK(fabs(servoDeg(8) - nz1) < 0.1, "$NZH holds nozzle");
  r = cmd("$BOGUS\n"); CHECK(r.find("@ERR unknown") != std::string::npos, "unknown $ command reports error");
  r = cmd("xyz \r\n"); CHECK(r.empty(), "garbage bytes ignored");

  printf("\n%s (%d failures)\n", fails ? "FIRMWARE TESTS FAILED" : "ALL FIRMWARE TESTS PASSED", fails);
  return fails ? 1 : 0;
}
