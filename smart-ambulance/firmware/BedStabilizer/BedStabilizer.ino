/* Steady bed: holds a model stretcher level on rough ground and leans it against braking.
   Board: Arduino Uno or Nano, two MPU-6050 sensors, three MG90S servos.
   Settings: Config.h.  Building, wiring, commands: docs/06-steady-bed.md

   Tabletop demonstrator only. Never for carrying a person. */
#include <EEPROM.h>
#include <Servo.h>
#include <Wire.h>
#include "Config.h"
#include "BedControl.h"
#include "Mpu6050.h"
#include "Protocol.h"

const AxisGains ROLL_GAINS  = { KP, KI, KD_S, LEAD_S, MAX_ROLL_DEG };
const AxisGains PITCH_GAINS = { KP, KI, KD_S, LEAD_S, MAX_PITCH_DEG };
const LegGeometry LEGS = { ARM_MM, LEG_FRONT_X, LEG_SIDE_Y, MAX_HORN_DEG };
const float DT = 1.0f / LOOP_HZ;
const char LEG_NAMES[] = "FLR";

Mpu6050 imuBed(IMU_BED_ADDR), imuFloor(IMU_FLOOR_ADDR);
TiltFilter tiltBed, tiltFloor;
Shake shakeBed, shakeFloor;
BrakeLean lean;
BedAxis axisRoll, axisPitch;
Servo servos[3];
float horn[3] = { 0, 0, 0 };

struct Saved { uint16_t magic; float bedRoll, bedPitch, floorRoll, floorPitch; int16_t trimUs[3]; };
const uint16_t SAVED_MAGIC = 0xBED1;
Saved saved = { SAVED_MAGIC, 0, 0, 0, 0, { 0, 0, 0 } };

bool leveling = true, braking = true;
int8_t jogLeg = -1; float jogDeg = 0; uint32_t jogUntilMs = 0;
uint32_t gentleUntilMs = 0;
uint16_t worstLoopUs = 0;

// The TEST command: servos off, then on, over the same track.
enum TestPhase : uint8_t { T_IDLE, T_WAIT_OFF, T_OFF, T_WAIT_ON, T_ON };
TestPhase phase = T_IDLE;
uint32_t phaseEndMs = 0, testMs = 0;
bool levelingBefore = true;
RunStats stats;

void info(const char* text) { LineOut("I").s(text).send(); }
void gently() { gentleUntilMs = millis() + 2000; }

void driveServos() {
  for (uint8_t i = 0; i < 3; i++) {
    const float d = clampf(jogLeg == i ? jogDeg : horn[i], -MAX_HORN_DEG, MAX_HORN_DEG);
    servos[i].writeMicroseconds(SERVO_CENTRE_US + saved.trimUs[i]
                                + (int)lroundf(SERVO_DIR[i] * d * SERVO_US_PER_DEG));
  }
}

bool readImu(Mpu6050& imu, const int8_t axes[3], ImuSample& out) {
  ImuSample raw;
  if (!imu.read(raw)) return false;
  out = mountedAs(raw, axes);
  return true;
}

// Averages one second. Stores the gyro bias, and the resting angles if asked.
// Returns 0 = good, 1 = sensor failed, 2 = moved, 3 = mounted the wrong way up.
uint8_t averageImu(Mpu6050& imu, const int8_t axes[3], float* roll, float* pitch) {
  if (!imu.ok) return 1;
  const float old[3] = { imu.biasX, imu.biasY, imu.biasZ };
  imu.biasX = imu.biasY = imu.biasZ = 0;
  ImuSample m, sum = { 0, 0, 0, 0, 0, 0 };
  float lo[3] = { 1e6f, 1e6f, 1e6f }, hi[3] = { -1e6f, -1e6f, -1e6f };
  const uint8_t n = 100;
  uint8_t result = 0;
  for (uint8_t i = 0; i < n && !result; i++) {
    if (!imu.read(m)) { result = 1; break; }
    sum.ax += m.ax; sum.ay += m.ay; sum.az += m.az;
    sum.gx += m.gx; sum.gy += m.gy; sum.gz += m.gz;
    const float w[3] = { m.gx, m.gy, m.gz };
    for (uint8_t k = 0; k < 3; k++) { if (w[k] < lo[k]) lo[k] = w[k]; if (w[k] > hi[k]) hi[k] = w[k]; }
    delay(10);
  }
  for (uint8_t k = 0; k < 3; k++) if (!result && hi[k] - lo[k] > 6.0f) result = 2;
  if (!result) {
    ImuSample mean = { sum.ax / n, sum.ay / n, sum.az / n, 0, 0, 0 };
    mean = mountedAs(mean, axes);
    if (mean.az < 0.8f) result = 3;
    else if (roll) { *roll = accRoll(mean); *pitch = accPitch(mean); }
  }
  if (result) { imu.biasX = old[0]; imu.biasY = old[1]; imu.biasZ = old[2]; }
  else { imu.biasX = sum.gx / n; imu.biasY = sum.gy / n; imu.biasZ = sum.gz / n; }
  return result;
}

void sensorProblem(bool bed, uint8_t why) {
  static const char* const REASON[] = { "", "NO_ANSWER", "MOVED", "WRONG_WAY_UP" };
  LineOut("I").s(bed ? "BED_SENSOR" : "FLOOR_SENSOR").s(REASON[why]).send();
}

// Trolley standing still on a level table: arms go level, then this position is stored as "level".
void calibrate() {
  phase = T_IDLE; jogLeg = -1;
  info("CAL_START");
  for (uint16_t i = 0; i < 300; i++) {
    legAngles(axisRoll.release(DT, 30), axisPitch.release(DT, 30), LEGS, horn);
    driveServos();
    delay(10);
  }
  Saved s = saved;
  const uint8_t b = averageImu(imuBed, BED_AXES, &s.bedRoll, &s.bedPitch);
  const uint8_t f = averageImu(imuFloor, FLOOR_AXES, &s.floorRoll, &s.floorPitch);
  if (b) sensorProblem(true, b);
  if (f) sensorProblem(false, f);
  const bool good = !b && !f;
  if (good) { saved = s; EEPROM.put(0, saved); }
  tiltBed.reset(); tiltFloor.reset(); lean.reset(); gently();
  info(good ? "CAL_OK" : "CAL_FAILED");
}

void startPhase(TestPhase p, uint32_t ms) {
  phase = p; phaseEndMs = millis() + ms;
  const bool on = p == T_WAIT_ON || p == T_ON;
  if (leveling != on) { leveling = on; gently(); }
  if (p == T_OFF || p == T_ON) stats.start();
  static const char* const NAME[] = { "", "TEST_GET_READY_OFF", "TEST_DRIVE_OFF", "TEST_GET_READY_ON", "TEST_DRIVE_ON" };
  info(NAME[p]);
}
void stopTest(const char* why) { phase = T_IDLE; leveling = levelingBefore; gently(); info(why); }

float percent(float bed, float floor) { return floor > 1e-6f ? 100 * bed / floor : 0; }

// R,<OFF|ON>, tilt bed, floor, %, shake bed, floor, %, push bed, floor, %, samples
void reportRun(bool on) {
  const float r[3] = { percent(stats.tiltRms(0), stats.tiltRms(1)),
                       percent(stats.shakeRms(0), stats.shakeRms(1)),
                       percent(stats.pushPeak(0), stats.pushPeak(1)) };
  LineOut("R").s(on ? "ON" : "OFF")
      .f(stats.tiltRms(0), 2).f(stats.tiltRms(1), 2).f(r[0], 0)
      .f(stats.shakeRms(0), 2).f(stats.shakeRms(1), 2).f(r[1], 0)
      .f(stats.pushPeak(0), 3).f(stats.pushPeak(1), 3).f(r[2], 0).i(stats.samples()).send();
}

void runTest() {
  if (phase == T_IDLE || (int32_t)(millis() - phaseEndMs) < 0) return;
  switch (phase) {
    case T_WAIT_OFF: startPhase(T_OFF, testMs); break;
    case T_OFF: reportRun(false); startPhase(T_WAIT_ON, 8000); break;
    case T_WAIT_ON: startPhase(T_ON, testMs); break;
    default: reportRun(true); stopTest("TEST_DONE");
  }
}

int8_t legIndex(const char* s) {
  for (uint8_t i = 0; i < 3; i++) if (*s == LEG_NAMES[i]) return i;
  return -1;
}

void handleCommand(char* line) {
  if (!checkLine(line, false)) { info("ERR_CHECKSUM"); return; }
  const char* name = strtok(line, ",");
  const char* a = strtok(nullptr, ",");
  const char* b = strtok(nullptr, ",");
  if (!name) return;
  if (!strcmp(name, "PING")) { info("STEADY_BED_1"); return; }
  if (!strcmp(name, "CAL"))  { if (phase != T_IDLE) stopTest("TEST_STOPPED"); calibrate(); return; }
  if (!strcmp(name, "STOP")) { jogLeg = -1; if (phase != T_IDLE) stopTest("TEST_STOPPED"); return; }
  if (!strcmp(name, "STAT")) {
    LineOut("I").s("LOOP_US").i(worstLoopUs).send(); worstLoopUs = 0; return;
  }
  if (a && !strcmp(name, "STAB") && phase == T_IDLE) {
    leveling = *a == '1'; gently(); info(leveling ? "LEVELING_ON" : "LEVELING_OFF"); return;
  }
  if (a && !strcmp(name, "BRAKE")) { braking = *a == '1'; info(braking ? "BRAKE_ON" : "BRAKE_OFF"); return; }
  if (a && !strcmp(name, "TEST")) {
    const int s = atoi(a);
    if (s < 3 || s > 120 || !imuBed.ok || !imuFloor.ok) { info("ERR_TEST"); return; }
    if (phase == T_IDLE) levelingBefore = leveling;
    testMs = s * 1000UL; jogLeg = -1;
    startPhase(T_WAIT_OFF, 4000); return;
  }
  if (a && b && legIndex(a) >= 0) {
    const float v = atof(b);
    if (!strcmp(name, "LEG") && phase == T_IDLE) {       // move one leg for 3 s
      jogLeg = legIndex(a); jogDeg = clampf(v, -MAX_HORN_DEG, MAX_HORN_DEG);
      jogUntilMs = millis() + 3000; info("LEG_MOVING"); return;
    }
    if (!strcmp(name, "TRIM")) {                         // adds microseconds and saves; 0 clears it
      int16_t& trim = saved.trimUs[legIndex(a)];
      trim = v == 0 ? 0 : (int16_t)clampf(trim + v, -300, 300);
      EEPROM.put(0, saved);
      LineOut("I").s("TRIM").s(a).i(trim).send(); return;
    }
  }
  info("ERR_COMMAND");
}

void readSerial() {
  static char buf[32];
  static uint8_t len = 0;
  static bool tooLong = false;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (tooLong) info("ERR_LENGTH");
      else if (len) { buf[len] = 0; handleCommand(buf); }
      len = 0; tooLong = false;
    } else if (len < sizeof(buf) - 1) buf[len++] = c;
    else tooLong = true;
  }
}

// B, ms, bed roll, pitch, floor roll, pitch, shake bed, floor, forward g, lean, horns F, L, R, flags
void sendTelemetry(float forwardG) {
  const uint8_t flags = (leveling ? 1 : 0) | (imuBed.ok ? 2 : 0) | (imuFloor.ok ? 4 : 0) | (braking ? 8 : 0);
  LineOut("B").i(millis())
      .f(tiltBed.roll - saved.bedRoll, 2).f(tiltBed.pitch - saved.bedPitch, 2)
      .f(tiltFloor.roll - saved.floorRoll, 2).f(tiltFloor.pitch - saved.floorPitch, 2)
      .f(shakeBed.rms(), 2).f(shakeFloor.rms(), 2).f(forwardG, 3).f(lean.deg, 1)
      .f(horn[0], 1).f(horn[1], 1).f(horn[2], 1).i(flags).send();
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(PIN_BTN_CAL, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);
  Saved s;
  EEPROM.get(0, s);
  const bool known = s.magic == SAVED_MAGIC;
  if (known) saved = s;
  driveServos();                                  // set before attach: no jump at power-up
  for (uint8_t i = 0; i < 3; i++) servos[i].attach(PIN_SERVO[i]);

  Wire.begin();
  Wire.setClock(400000);
  Wire.setWireTimeout(3000, true);                // a loose I2C wire must not freeze the loop
  delay(1000);                                    // lets the bed stop swinging
  imuBed.begin();
  imuFloor.begin();
  const uint8_t b = averageImu(imuBed, BED_AXES, nullptr, nullptr);
  const uint8_t f = averageImu(imuFloor, FLOOR_AXES, nullptr, nullptr);
  if (b) sensorProblem(true, b);
  if (f) sensorProblem(false, f);
  if (b == 3 || f == 3) leveling = false;         // wrong axes would tip the bed over
  if (!known) info("NOT_CALIBRATED");
  gently();
  info("READY");
}

void loop() {
  static uint32_t nextUs = micros(), lastTelemetryMs = 0, lastRetryMs = 0, btnMs = 0;
  readSerial();
  if ((int32_t)(micros() - nextUs) < 0) return;
  const uint32_t startUs = micros();
  const uint32_t periodUs = 1000000UL / LOOP_HZ;
  nextUs += periodUs;
  if ((int32_t)(startUs - nextUs) > 50000L) nextUs = startUs + periodUs;  // after CAL
  const uint32_t now = millis();

  static ImuSample bed, floor_;
  static float forwardG = 0;
  const bool gotBed = readImu(imuBed, BED_AXES, bed), gotFloor = readImu(imuFloor, FLOOR_AXES, floor_);
  if (gotBed)   { tiltBed.update(bed, DT, FILTER_TAU_S, FILTER_GATE_DEG); shakeBed.update(bed, DT); }
  if (gotFloor) { tiltFloor.update(floor_, DT, FILTER_TAU_S, FILTER_GATE_DEG); shakeFloor.update(floor_, DT); }

  // Angles from the calibrated level
  const float bedRoll = tiltBed.roll - saved.bedRoll, bedPitch = tiltBed.pitch - saved.bedPitch;
  const float floorRoll = tiltFloor.roll - saved.floorRoll, floorPitch = tiltFloor.pitch - saved.floorPitch;
  if (gotFloor) {
    forwardG = forwardAccel(floor_, tiltFloor.pitch);
    lean.update(forwardG, DT, LEAN_FILTER_S, LEAN_DEADBAND_G, MAX_LEAN_DEG);
  }
  if (!braking || !imuFloor.ok) lean.reset();

  const float slew = (int32_t)(gentleUntilMs - now) > 0 ? START_SLEW_DPS : MAX_SLEW_DPS;
  if (!leveling || !imuBed.ok) {
    axisRoll.release(DT, slew); axisPitch.release(DT, slew);
  } else if (gotBed) {
    axisRoll.update(0, bedRoll, bed.gx, gotFloor, floorRoll, floor_.gx, DT, slew, ROLL_GAINS);
    axisPitch.update(lean.deg, bedPitch, bed.gy, gotFloor, floorPitch, floor_.gy, DT, slew, PITCH_GAINS);
  }
  legAngles(axisRoll.output, axisPitch.output, LEGS, horn);
  if (jogLeg >= 0 && (int32_t)(now - jogUntilMs) >= 0) { jogLeg = -1; gently(); }
  driveServos();

  if ((phase == T_OFF || phase == T_ON) && gotBed && gotFloor) {
    // A sensor mounted a little crooked feels a constant push: take it out.
    stats.add(0, bedRoll, bedPitch, shakeBed.now, bed.ax + sinf(saved.bedPitch / RAD2DEG), DT);
    stats.add(1, floorRoll, floorPitch, shakeFloor.now, floor_.ax + sinf(saved.floorPitch / RAD2DEG), DT);
  }
  if (phase != T_IDLE && (!imuBed.ok || !imuFloor.ok)) stopTest("TEST_FAILED_SENSOR");
  runTest();
  digitalWrite(LED_BUILTIN, phase == T_OFF || phase == T_ON);

  if (now - lastRetryMs >= 1000) {                // reconnect a lost sensor
    lastRetryMs = now;
    if (!imuBed.ok && imuBed.begin()) { tiltBed.reset(); gently(); }
    if (!imuFloor.ok && imuFloor.begin()) { tiltFloor.reset(); gently(); }
  }
  if (digitalRead(PIN_BTN_CAL) == HIGH) btnMs = now;
  else if (now - btnMs > 1000) { calibrate(); btnMs = millis(); }

  if (now - lastTelemetryMs >= 1000 / TELEMETRY_HZ) { lastTelemetryMs = now; sendTelemetry(forwardG); }
  const uint32_t used = micros() - startUs;
  if (used > worstLoopUs) worstLoopUs = used > 65535 ? 65535 : used;
}
