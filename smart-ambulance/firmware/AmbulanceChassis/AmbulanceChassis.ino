/* Smart ambulance, Phase 1: active-leveling patient deck, telemetry and V2X triggers.
   Board: Arduino Uno or Nano. Libraries: Servo, Wire, EEPROM.
   Settings: Config.h.  Serial lines and commands: docs/03-telemetry-protocol.md

   Tabletop demonstrator only. Not for carrying people or for use on public roads. */
#include <EEPROM.h>
#include <Servo.h>
#include <Wire.h>
#include "Config.h"
#include "Leveling.h"
#include "Mpu6050.h"
#include "Protocol.h"
#include "RouteV2X.h"

const Crossing ROUTE[CROSSING_COUNT] = ROUTE_CROSSINGS;
const LevelGains GAINS = { LEVEL_KP, LEVEL_KI, LEAD_S, MAX_TILT_DEG, MAX_SLEW_DPS, DEADBAND_DEG };

Mpu6050 imuDeck(IMU_DECK_ADDR), imuChassis(IMU_CHASSIS_ADDR);
TiltFilter tiltDeck, tiltChassis;
VibrationMeter vibDeck, vibChassis;
AxisLeveler levelRoll, levelPitch;
RouteTracker<CROSSING_COUNT> tracker(ROUTE);
Servo servoRoll, servoPitch;

// "Level" reference angles, saved in EEPROM by the CAL command.
struct Calibration { uint16_t magic; float deckRoll, deckPitch, chassisRoll, chassisPitch; };
const uint16_t CAL_MAGIC = 0xA3B1;
Calibration cal = { CAL_MAGIC, 0, 0, 0, 0 };

// Where the position along the route comes from.
enum Source : uint8_t { SRC_ENCODER, SRC_SIM, SRC_EXTERNAL };
Source source = SRC_ENCODER;
bool stabilise = true, running = true;
float positionMm = 0, speedMmS = 0, triggerMm = TRIGGER_DISTANCE_MM;
char signalFor[CROSSING_COUNT];   // 'G','Y','R' for our approach, '?' = not heard yet
uint32_t lastExternalMs = 0;
uint16_t worstLoopUs = 0;

volatile uint32_t encoderPulses = 0;
volatile uint32_t encoderLastUs = 0;
void onEncoder() {
  const uint32_t now = micros();
  if (now - encoderLastUs >= ENCODER_MIN_US) { encoderPulses++; encoderLastUs = now; }
}
uint32_t readPulses() { noInterrupts(); uint32_t p = encoderPulses; interrupts(); return p; }

void info(const char* text) { LineOut("I").s(text).send(); }

void driveServos(float roll, float pitch) {
  const float r = ROLL_DIR  * deckToHornDeg(roll,  ROLL_LEVER_MM,  HORN_MM);
  const float p = PITCH_DIR * deckToHornDeg(pitch, PITCH_LEVER_MM, HORN_MM);
  servoRoll.writeMicroseconds(ROLL_CENTRE_US + (int)(r * SERVO_US_PER_DEG));
  servoPitch.writeMicroseconds(PITCH_CENTRE_US + (int)(p * SERVO_US_PER_DEG));
}

// Averages one second of readings. Returns false if the sensor failed or was moved.
bool averageImu(Mpu6050& imu, bool setLevel, float& roll, float& pitch) {
  if (!imu.ok) return false;
  imu.biasX = imu.biasY = imu.biasZ = 0;
  float sum[6] = {0}, gMin = 1e6f, gMax = -1e6f;
  const uint8_t n = 100;
  for (uint8_t i = 0; i < n; i++) {
    ImuSample m;
    if (!imu.read(m)) return false;
    sum[0] += m.ax; sum[1] += m.ay; sum[2] += m.az;
    sum[3] += m.gx; sum[4] += m.gy; sum[5] += m.gz;
    const float g = m.gx + m.gy + m.gz;
    if (g < gMin) gMin = g;
    if (g > gMax) gMax = g;
    delay(10);
  }
  if (gMax - gMin > 12.0f) return false;     // moved while measuring
  imu.biasX = sum[3] / n; imu.biasY = sum[4] / n; imu.biasZ = sum[5] / n;
  if (setLevel) {
    roll  = atan2f(sum[1], sum[2]) * RAD2DEG;
    pitch = atan2f(-sum[0], sqrtf(sum[1] * sum[1] + sum[2] * sum[2])) * RAD2DEG;
  }
  return true;
}

// Both horns go to centre, then the present position is stored as "level".
void calibrate() {
  info("CAL_START");
  while (fabsf(levelRoll.output) > 0.5f || fabsf(levelPitch.output) > 0.5f) {
    driveServos(levelRoll.release(0.01f, GAINS), levelPitch.release(0.01f, GAINS));
    delay(10);
  }
  delay(400);
  Calibration c = cal;
  const bool good = averageImu(imuDeck, true, c.deckRoll, c.deckPitch)
      && (!imuChassis.ok || averageImu(imuChassis, true, c.chassisRoll, c.chassisPitch));
  if (good) { cal = c; EEPROM.put(0, cal); }
  tiltDeck.reset(); tiltChassis.reset();
  info(good ? "CAL_OK" : "CAL_FAILED");
}

void resetTrip() {
  noInterrupts(); encoderPulses = 0; interrupts();
  positionMm = speedMmS = 0;
  tracker.reset();
  for (uint8_t i = 0; i < CROSSING_COUNT; i++) signalFor[i] = '?';
}

void updatePosition(float dt) {
  static uint32_t lastPulses = 0, lastSpeedMs = 0;
  const float mmPerPulse = PI * WHEEL_DIAMETER_MM / ENCODER_SLOTS;
  const uint32_t now = millis();
  if (source == SRC_ENCODER) {
    const uint32_t p = readPulses();
    positionMm = p * mmPerPulse;
    if (p < lastPulses) lastPulses = p;      // after a reset
    if (now - lastSpeedMs >= 250) {
      speedMmS = (p - lastPulses) * mmPerPulse * 1000.0f / (now - lastSpeedMs);
      lastPulses = p; lastSpeedMs = now;
    }
  } else if (source == SRC_SIM) {
    // Virtual drive: constant speed, waits at the stop line unless our signal is green.
    const int8_t n = tracker.next(positionMm);
    const bool atLine = n >= 0 && ROUTE[n].stopMm - positionMm < 5
                        && signalFor[n] != 'G' && signalFor[n] != '?';
    speedMmS = (running && !atLine && positionMm < ROUTE_LENGTH_MM) ? SIM_SPEED_MM_S : 0;
    positionMm = min(positionMm + speedMmS * dt, ROUTE_LENGTH_MM);
  } else if (now - lastExternalMs > 3000) {
    speedMmS = 0;                            // phone position has gone quiet
  }
}

void handleCommand(char* line) {
  if (!checkLine(line, false)) { info("ERR_CHECKSUM"); return; }
  const char* name = strtok(line, ",");
  const char* a = strtok(nullptr, ",");
  const char* b = strtok(nullptr, ",");
  if (!name) return;
  if (!strcmp(name, "PING")) { info("AMBULANCE_1"); return; }
  if (!strcmp(name, "RESET")) { resetTrip(); info("OK_RESET"); return; }
  if (!strcmp(name, "CAL")) { calibrate(); return; }
  if (!strcmp(name, "STAT")) {
    LineOut("I").s("LOOP_US").i(worstLoopUs).send(); worstLoopUs = 0; return;
  }
  if (a) {
    if (!strcmp(name, "STAB")) { stabilise = *a == '1'; info("OK_STAB"); return; }
    if (!strcmp(name, "RUN"))  { running = *a == '1'; info("OK_RUN"); return; }
    if (!strcmp(name, "SRC")) {
      if (!strcmp(a, "ENC")) source = SRC_ENCODER;
      else if (!strcmp(a, "SIM")) source = SRC_SIM;
      else if (!strcmp(a, "EXT")) source = SRC_EXTERNAL;
      else { info("ERR_VALUE"); return; }
      resetTrip(); info("OK_SRC"); return;
    }
    if (!strcmp(name, "TRIG")) {
      const float v = atof(a);
      if (v < 50 || v > 2000) { info("ERR_VALUE"); return; }
      triggerMm = v; info("OK_TRIG"); return;
    }
    if (b && !strcmp(name, "POS")) {         // position from the phone, no reply (sent often)
      if (source == SRC_EXTERNAL) {
        positionMm = clampf(atof(a), 0, ROUTE_LENGTH_MM);
        speedMmS = clampf(atof(b), 0, 5000);
        lastExternalMs = millis();
      }
      return;
    }
    if (b && !strcmp(name, "SIG")) {         // signal state from the edge server, no reply
      for (uint8_t i = 0; i < CROSSING_COUNT; i++)
        if (ROUTE[i].id == atoi(a)) signalFor[i] = *b;
      return;
    }
  }
  info("ERR_COMMAND");
}

void readSerial() {
  static char buf[48];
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

void sendV2x() {
  uint8_t i;
  const V2xEvent e = tracker.update(positionMm, triggerMm, i);
  if (e == V2X_NONE) return;
  const float dist = max(0.0f, ROUTE[i].stopMm - positionMm);
  const long etaMs = speedMmS > 1 ? (long)(dist / speedMmS * 1000) : -1;
  LineOut("V").i(millis()).i(ROUTE[i].id).s(e == V2X_REQUEST ? "REQ" : "CLR")
      .f(dist, 0).i(etaMs).send();
}

void sendTelemetry() {
  const int8_t n = tracker.next(positionMm);
  const uint8_t flags = (stabilise ? 1 : 0) | (imuDeck.ok ? 2 : 0) | (imuChassis.ok ? 4 : 0)
                      | (source == SRC_SIM ? 8 : 0) | (source == SRC_EXTERNAL ? 16 : 0);
  LineOut("T").i(millis())
      .f(tiltDeck.roll - cal.deckRoll, 2).f(tiltDeck.pitch - cal.deckPitch, 2)
      .f(tiltChassis.roll - cal.chassisRoll, 2).f(tiltChassis.pitch - cal.chassisPitch, 2)
      .f(vibDeck.rms(), 2).f(vibChassis.rms(), 2)
      .f(levelRoll.output, 1).f(levelPitch.output, 1)
      .f(positionMm, 0).f(speedMmS, 0)
      .i(n < 0 ? 0 : ROUTE[n].id).f(n < 0 ? 0 : ROUTE[n].stopMm - positionMm, 0)
      .i(flags).send();
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(PIN_LED_PRIO, OUTPUT);
  pinMode(PIN_BTN_CAL, INPUT_PULLUP);
  pinMode(PIN_ENCODER, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_ENCODER), onEncoder, FALLING);

  servoRoll.writeMicroseconds(ROLL_CENTRE_US);    // set before attach: no jump at power-up
  servoPitch.writeMicroseconds(PITCH_CENTRE_US);
  servoRoll.attach(PIN_SERVO_ROLL);
  servoPitch.attach(PIN_SERVO_PITCH);

  Wire.begin();
  Wire.setClock(400000);
  Wire.setWireTimeout(3000, true);                // a loose I2C wire must not freeze the loop
  delay(100);
  imuDeck.begin();
  imuChassis.begin();
  Calibration saved;
  EEPROM.get(0, saved);
  if (saved.magic == CAL_MAGIC) cal = saved; else info("NOT_CALIBRATED");
  float unused;
  if (imuDeck.ok && !averageImu(imuDeck, false, unused, unused)) info("MOVED_AT_START");
  if (imuChassis.ok) averageImu(imuChassis, false, unused, unused);
  resetTrip();
  info(imuDeck.ok ? "READY" : "NO_DECK_IMU");
}

void loop() {
  static uint32_t nextUs = micros(), lastTelemetryMs = 0, lastRetryMs = 0, btnMs = 0;
  readSerial();
  if ((int32_t)(micros() - nextUs) < 0) return;
  const uint32_t startUs = micros();
  const uint32_t periodUs = 1000000UL / LOOP_HZ;
  nextUs += periodUs;
  if ((int32_t)(startUs - nextUs) > 50000L) nextUs = startUs + periodUs;  // after CAL
  const float dt = 1.0f / LOOP_HZ;
  const uint32_t now = millis();

  ImuSample d, c;
  const bool gotDeck = imuDeck.read(d), gotChassis = imuChassis.read(c);
  if (gotDeck)    { tiltDeck.update(d, dt, FILTER_TAU_S);    vibDeck.update(d, dt); }
  if (gotChassis) { tiltChassis.update(c, dt, FILTER_TAU_S); vibChassis.update(c, dt); }

  if (!stabilise || !imuDeck.ok) {
    levelRoll.release(dt, GAINS); levelPitch.release(dt, GAINS);
  } else if (gotDeck) {
    const bool ff = gotChassis;
    levelRoll.update(tiltDeck.roll - cal.deckRoll, ff,
                     tiltChassis.roll - cal.chassisRoll, ff ? c.gx : 0, dt, GAINS);
    levelPitch.update(tiltDeck.pitch - cal.deckPitch, ff,
                      tiltChassis.pitch - cal.chassisPitch, ff ? c.gy : 0, dt, GAINS);
  }
  driveServos(levelRoll.output, levelPitch.output);

  if (now - lastRetryMs >= 1000) {                // reconnect a lost sensor
    lastRetryMs = now;
    if (!imuDeck.ok) imuDeck.begin();
    if (!imuChassis.ok) imuChassis.begin();
  }

  updatePosition(dt);
  sendV2x();
  const int8_t n = tracker.next(positionMm);
  digitalWrite(PIN_LED_PRIO, n >= 0 && signalFor[n] == 'G');

  if (digitalRead(PIN_BTN_CAL) == HIGH) btnMs = now;
  else if (now - btnMs > 1000) { calibrate(); btnMs = millis(); }

  if (now - lastTelemetryMs >= 1000 / TELEMETRY_HZ) { lastTelemetryMs = now; sendTelemetry(); }
  const uint32_t used = micros() - startUs;
  if (used > worstLoopUs) worstLoopUs = used > 65535 ? 65535 : used;
}
