// =====================================================================================================================
//  DragonDog example firmware: creep gait, CRAWL mode and body rotation on 12 MG996R through a PCA9685,
//  commands from the HC-05 (Serial). Board: Arduino Nano (ATmega328P). Library: "Adafruit PWM Servo Driver Library".
//  Manual: cad/dragondog/out/DragonDog_Kinematics_Gaits_Manual.pdf (chapters "Crawl mode and body rotation" and
//  "The Arduino firmware"). The whole state machine is dd::Controller in DragonDogKinematics.h: this sketch only
//  reads commands and writes the servos, so the same controller runs in the PC simulation (test/crawl_sim.cpp).
//
//  SAFETY: power the servos only with the robot lifted off the ground the first time; check every joint direction
//  and offset (CAL table) at low speed before walking. Values marked PROV are provisional.
//
//  Bluetooth / Serial commands (9600 baud, one character):
//    w forward 30 mm/s   s backward   a turn left 5 deg/s   d turn right   q side left 10 mm/s   e side right
//    x stop (speed ramps to 0, the cycle finishes, the body sway fades out)   h stand / level the body
//    c crawl on / off: feet step out 20 mm, body 20 mm lower; all speeds x 2/3 (standing only)
//    i / k pitch nose up / down   j / l roll left side up / right side up   u / o yaw left / right
//      (2 deg per key, standing only, refused outside the joint limits)   b level the body   ? state
//
//  Main board rev 1 (docs/dragondog/12_ELECTRONICS_PCB.md): servo headers front row = PCA9685 ch 0-7, rear row =
//  ch 8-15 (table CH below); red LED eyes on D5 (left) / D6 (right) through 330 R; battery voltage on A0 (VBAT / 3).
//  The HC-05 shares D0/D1 with USB: pull both JP1 shunts to upload a sketch.
// =====================================================================================================================
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include "DragonDogKinematics.h"
using namespace dd;

Adafruit_PWMServoDriver pwm(0x40);

// PCA9685 channel per leg joint, main board rev 1 (PROV): front header row FR 0-2, head 3-4, FL 5-7;
// rear header row RL 8-10, tail 11-12, RR 13-15. Leg order of the table: FL, FR, RL, RR; joints abd, hip, knee.
const uint8_t CH[4][3] = {{5, 6, 7}, {0, 1, 2}, {8, 9, 10}, {13, 14, 15}};
const uint8_t CH_HEAD_YAW = 3, CH_HEAD_PITCH = 4, CH_TAIL_UD = 11, CH_TAIL_LR = 12;

// eyes + battery (main board rev 1)
const uint8_t PIN_EYE_L = 5, PIN_EYE_R = 6;        // PWM, 330 R -> red 5 mm LED -> GND (9 mA at full brightness)
const uint8_t PIN_VBAT = A0;                       // R3 20k / R4 10k: VBAT / 3
const float VBAT_SCALE = 3.0f * 5.0f / 1023.0f;    // PROV: calibrate against a meter (5 V rail and resistor tolerance)
const float VBAT_LOW = 6.6f;                       // 2S Li-ion: 3.3 V per cell -> stop and charge
float vbat = 0;
uint16_t tickCount = 0;
// calibration per leg: direction (+1/-1) and offset (deg) of abduction, hip, knee servo (PROV: calibrate)
Cal CAL[4] = {{{1, 1, 1}, {0, 0, 0}}, {{-1, -1, -1}, {0, 0, 0}}, {{1, 1, 1}, {0, 0, 0}}, {{-1, -1, -1}, {0, 0, 0}}};

const uint16_t TICK_MS = 20;            // 50 Hz control loop = PCA9685 frame rate
Controller dog;
uint32_t nextTick = 0;

void writeLeg(int leg, const Joints &q) {
  real s[3];
  jointsToServo(q, CAL[leg], s);
  for (int j = 0; j < 3; j++) pwm.setPWM(CH[leg][j], 0, servoToCounts(s[j]));
}

void writeAll() {
  for (int leg = 0; leg < 4; leg++) writeLeg(leg, dog.q[leg]);
}

void updateEyes() {
  // eyes: dim when idle, bright when walking, slow pulse in crawl mode, blinking when the battery is low
  uint8_t b = dog.mode == IDLE ? 60 : 230;
  if (dog.crawl) b = 80 + (uint8_t)(70 * (1 + sin(tickCount * 0.08f)));
  if (vbat > 1.0f && vbat < VBAT_LOW && (tickCount / 25) % 2) b = 0;
  analogWrite(PIN_EYE_L, b);
  analogWrite(PIN_EYE_R, b);
}

void printState() {
  Serial.print(F("mode ")); Serial.print((int)dog.mode);
  Serial.print(dog.crawl ? F(" CRAWL") : F(" WALK"));
  Serial.print(F(" v ")); Serial.print(dog.v[0]); Serial.print(' '); Serial.print(dog.v[1]);
  Serial.print(' '); Serial.print(dog.v[2]);
  Serial.print(F(" feet y ")); Serial.print(YA + dog.yOut);
  Serial.print(F(" pose r/p/y/z ")); Serial.print(dog.pose.roll); Serial.print(' '); Serial.print(dog.pose.pitch);
  Serial.print(' '); Serial.print(dog.pose.yaw); Serial.print(' '); Serial.print(dog.pose.z);
  Serial.print(F(" VBAT ")); Serial.println(vbat);
}

void setup() {
  Serial.begin(9600);
  pwm.begin();
  pwm.setOscillatorFrequency(25000000);  // PROV: trim to your board (measure the 50 Hz frame)
  pwm.setPWMFreq(50);
  Wire.setClock(400000);                 // fast-mode I2C: 12 setPWM writes ~1.7 ms instead of ~6.5 ms at 100 kHz
  dog.begin();                           // WALK stance, body level
  writeAll();
  pwm.setPWM(CH_HEAD_YAW, 0, servoToCounts(90)); pwm.setPWM(CH_HEAD_PITCH, 0, servoToCounts(90));
  pwm.setPWM(CH_TAIL_UD, 0, servoToCounts(90)); pwm.setPWM(CH_TAIL_LR, 0, servoToCounts(90));
  pinMode(PIN_EYE_L, OUTPUT); pinMode(PIN_EYE_R, OUTPUT);
  vbat = analogRead(PIN_VBAT) * VBAT_SCALE;
  nextTick = millis();
}

void loop() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '?') printState();
    else if (c > ' ' && !dog.command(c)) Serial.println(F("refused (busy, walking or joint limit)"));
  }
  if ((int32_t)(millis() - nextTick) < 0) return;
  nextTick += TICK_MS;
  dog.tick(TICK_MS / 1000.0);            // state machine, gait, body pose, IK, joint limits
  writeAll();
  if (++tickCount % 50 == 0) {           // battery once per second (low-pass 1:4)
    vbat += (analogRead(PIN_VBAT) * VBAT_SCALE - vbat) * 0.25f;
    if (vbat > 1.0f && vbat < VBAT_LOW) Serial.println(F("battery low: stop and charge"));
  }
  updateEyes();
}
