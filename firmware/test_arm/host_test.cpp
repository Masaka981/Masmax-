// Runs MasmaxArmController.ino on a PC with fake time, serial ports and servos.
//   g++ -std=c++17 -I stubs -I ../test/stubs -x c++ host_test.cpp -o host_test && ./host_test
#include "Arduino.h"
#include "Servo.h"
#include "SoftwareSerial.h"
#include <cstdio>
uint32_t g_millis = 1000; int g_pins[64];
int g_servoDeg[16]; bool g_servoAtt[16]; int g_servoCount = 0; uint32_t g_attachMs[16];
FakeSerial Serial;
#include "../MasmaxArmController/MasmaxArmController.ino"

static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { printf("FAIL: %s\n", msg); fails++; } else printf("ok   %s\n", msg); } while (0)
static void run(uint32_t ms) { uint32_t end = g_millis + ms; while (g_millis < end) { g_millis++; loop(); } }
static std::string btcmd(const std::string &s, uint32_t settle = 5) {
  bt.out.clear(); for (char c : s) bt.in.push_back(c); run(settle); return bt.out;
}
static std::string usbcmd(const std::string &s) {
  Serial.out.clear(); for (char c : s) Serial.in.push_back(c); run(5); return Serial.out;
}

int main() {
  setup();
  CHECK(Serial.out.find("MASMAX ARM") != std::string::npos, "banner on USB");
  run(1);
  int attachedNow = 0; for (int j = 0; j < NJ; j++) attachedNow += g_servoAtt[j];
  CHECK(attachedNow == 1, "only one servo attached at power-up instant");
  run(2000);
  bool staggered = true;
  for (int j = 1; j < NJ; j++) if (g_attachMs[j] - g_attachMs[j - 1] < SERVO_ATTACH_GAP_MS) staggered = false;
  CHECK(staggered, "servos attached >= 250 ms apart");
  CHECK(g_servoDeg[0] == 90 && g_servoDeg[5] == 60, "home pose 90..90/60");

  std::string r = btcmd("J0 150\n");
  CHECK(r.find("OK J0 150") != std::string::npos, "BT J0 150 accepted");
  run(500);
  CHECK(g_servoDeg[0] > 100 && g_servoDeg[0] < 140, "slew-limited (60 deg/s): ~120 after 0.5 s");
  run(1000);
  CHECK(g_servoDeg[0] == 150, "reaches target");

  r = btcmd("J1 200\n");
  CHECK(r.find("OK J1 165") != std::string::npos, "joint limit clamps 200 -> 165");
  r = btcmd("J9 10\n");  CHECK(r.find("ERR") != std::string::npos, "bad joint rejected");
  r = btcmd("A 10 20 30 40 50\n"); CHECK(r.find("ERR") != std::string::npos, "A with 5 angles rejected");
  r = btcmd("V 360\n");  CHECK(r.find("OK V 360") != std::string::npos, "speed set");
  r = btcmd("A 10 20 30 40 50 70\n"); CHECK(r.find("OK A") != std::string::npos, "A accepted");
  run(1500);
  CHECK(g_servoDeg[0] == 10 && g_servoDeg[1] == 20 && g_servoDeg[5] == 70, "A reaches all targets");
  r = btcmd("J2 170\n"); run(100); r = btcmd("S\n"); int held = g_servoDeg[2]; run(1000);
  CHECK(g_servoDeg[2] == held && held < 170, "S holds current position");
  r = usbcmd("?\n"); CHECK(r.find("POS 10 20 ") == 0, "USB status works");
  r = btcmd("R\n"); bool any = false; for (int j = 0; j < NJ; j++) any |= g_servoAtt[j];
  CHECK(!any, "R detaches all servos");
  r = btcmd("E\n"); run(2000); bool all = true; for (int j = 0; j < NJ; j++) all &= g_servoAtt[j];
  CHECK(all, "E re-attaches all servos");
  r = btcmd("x"); r = btcmd(std::string(60, 'J') + "\n"); CHECK(r.find("ERR long") != std::string::npos, "overlong line rejected");
  r = btcmd("H\n"); run(3000); CHECK(g_servoDeg[1] == 90 && g_servoDeg[5] == 60, "H returns home");
  printf(fails ? "\n%d FAILED\n" : "\nALL PASSED\n", fails);
  return fails ? 1 : 0;
}
