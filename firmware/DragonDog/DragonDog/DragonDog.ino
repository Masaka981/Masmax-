// =====================================================================================================================
//  DragonDog example firmware: creep gait on 12 MG996R through a PCA9685, commands from the HC-05 (Serial).
//  Board: Arduino Nano (ATmega328P). Library: "Adafruit PWM Servo Driver Library".
//  Manual: cad/dragondog/out/DragonDog_Kinematics_Gaits_Manual.pdf (chapter 9: programming).
//
//  SAFETY: power the servos only with the robot lifted off the ground the first time; check every joint direction
//  and offset (CAL table) at low speed before walking. Values marked PROV are provisional.
//
//  Bluetooth / Serial commands (9600 baud, one character):
//    w forward 30 mm/s   s backward   a turn left 5 deg/s   d turn right   q side left 10 mm/s   e side right
//    x stop (speed ramps to 0, the cycle finishes, the body sway fades out)   h stand (= x while walking)   ? state
//
//  Sequence (manual, chapter 7.6): IDLE -> SWAY_IN (1 s, body shifts over the first support triangle, feet down)
//  -> WALKING -> (x: speed ramps to 0, wait for the end of the cycle) -> SWAY_OUT (1 s) -> IDLE.
// =====================================================================================================================
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include "DragonDogKinematics.h"
using namespace dd;

Adafruit_PWMServoDriver pwm(0x40);

// PCA9685 channel per leg joint (PROV, chapter 9 of the manual): FL 0-2, FR 3-5, RL 6-8, RR 9-11
const uint8_t CH[4][3] = {{0, 1, 2}, {3, 4, 5}, {6, 7, 8}, {9, 10, 11}};
const uint8_t CH_HEAD_YAW = 12, CH_HEAD_PITCH = 13, CH_TAIL_UD = 14, CH_TAIL_LR = 15;
// calibration per leg: direction (+1/-1) and offset (deg) of abduction, hip, knee servo (PROV: calibrate, chapter 9)
Cal CAL[4] = {{{1, 1, 1}, {0, 0, 0}}, {{-1, -1, -1}, {0, 0, 0}}, {{1, 1, 1}, {0, 0, 0}}, {{-1, -1, -1}, {0, 0, 0}}};

const uint16_t TICK_MS = 20;            // 50 Hz control loop = PCA9685 frame rate
const real ACC = 20;                    // mm/s^2 (and deg/s^2) velocity ramp
const real SWAY_TIME = 1.0;             // s, sway fade in / out with all four feet down
enum Mode : uint8_t { IDLE, SWAY_IN, WALKING, SWAY_OUT };
Mode mode = IDLE;
real vCmd[3] = {0, 0, 0}, v[3] = {0, 0, 0};
real tGait = 0;                         // gait clock (s); phase = tGait / T
real swayGain = 0;                      // 0..1
bool stopping = false;
uint32_t nextTick = 0;

void writeLeg(int leg, const Joints &q) {
  real s[3];
  jointsToServo(q, CAL[leg], s);
  for (int j = 0; j < 3; j++) pwm.setPWM(CH[leg][j], 0, servoToCounts(s[j]));
}

void writeFeet() {                      // evaluate the gait at the current state and command all 12 servos
  Vec3 p[4]; unsigned char swingMask;
  gaitFeet(tGait, v[0], v[1], v[2], CREEP, p, swingMask, swayGain);
  for (int leg = 0; leg < 4; leg++) {
    Joints q;
    if (!ik(leg, p[leg], q)) continue;   // unreachable target: keep the last command
    writeLeg(leg, clampJoints(q));
  }
}

void standPose() {                      // all four feet at the WALK stance, no sway
  for (int leg = 0; leg < 4; leg++) {
    Joints q;
    if (ik(leg, walkFoot(leg), q)) writeLeg(leg, clampJoints(q));
  }
}

void command(char c) {
  real f[3] = {0, 0, 0};
  switch (c) {
    case 'w': f[0] = 30; break;
    case 's': f[0] = -30; break;
    case 'q': f[1] = 10; break;
    case 'e': f[1] = -10; break;
    case 'a': f[2] = 5; break;
    case 'd': f[2] = -5; break;
    case 'x': case 'h':
      if (mode == IDLE) standPose(); else stopping = true;
      return;
    case '?':
      Serial.print(F("mode ")); Serial.print((int)mode); Serial.print(F(" v ")); Serial.print(v[0]);
      Serial.print(' '); Serial.print(v[1]); Serial.print(' '); Serial.print(v[2]);
      Serial.print(F(" phase ")); Serial.print(tGait / CREEP.T); Serial.print(F(" sway ")); Serial.println(swayGain);
      return;
    default: return;
  }
  for (int i = 0; i < 3; i++) vCmd[i] = f[i];
  stopping = false;
  if (mode == IDLE || mode == SWAY_OUT) { mode = SWAY_IN; tGait = 0; }
}

void setup() {
  Serial.begin(9600);
  pwm.begin();
  pwm.setOscillatorFrequency(25000000);  // PROV: trim to your board (measure the 50 Hz frame)
  pwm.setPWMFreq(50);
  Wire.setClock(400000);                 // fast-mode I2C: 12 setPWM writes ~1.7 ms instead of ~6.5 ms at 100 kHz
  standPose();
  pwm.setPWM(CH_HEAD_YAW, 0, servoToCounts(90)); pwm.setPWM(CH_HEAD_PITCH, 0, servoToCounts(90));
  pwm.setPWM(CH_TAIL_UD, 0, servoToCounts(90)); pwm.setPWM(CH_TAIL_LR, 0, servoToCounts(90));
  nextTick = millis();
}

void loop() {
  while (Serial.available()) command((char)Serial.read());
  if ((int32_t)(millis() - nextTick) < 0) return;
  nextTick += TICK_MS;
  const real dt = TICK_MS / 1000.0;
  switch (mode) {
    case IDLE:
      return;
    case SWAY_IN:                         // clock held at 0, speed 0: the feet stay, the body shifts sideways
      swayGain += dt / SWAY_TIME;
      if (swayGain >= 1) { swayGain = 1; mode = stopping ? SWAY_OUT : WALKING; }
      break;
    case WALKING: {
      for (int i = 0; i < 3; i++) {       // ramp the body twist (a jump would make the stance feet slip)
        real target = stopping ? 0 : vCmd[i];
        v[i] += clampr(target - v[i], -ACC * dt, ACC * dt);
      }
      real tOld = tGait;
      tGait += dt;
      bool still = v[0] == 0 && v[1] == 0 && v[2] == 0;
      if (stopping && still && floor(tGait / CREEP.T) > floor(tOld / CREEP.T)) {
        tGait = 0; mode = SWAY_OUT;       // cycle complete at zero speed: every foot is down on its WALK point
      }
      break;
    }
    case SWAY_OUT:
      swayGain -= dt / SWAY_TIME;
      if (swayGain <= 0) { swayGain = 0; mode = IDLE; stopping = false; }
      break;
  }
  writeFeet();
}
