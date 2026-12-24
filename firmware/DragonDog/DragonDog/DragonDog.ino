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
//    p pump on / off (soft start 0.5 s, stops by itself after PUMP_MAX_MS)   n / m pump flow - / + (40 ... 100 %)
//
//  Main board rev 2 (docs/dragondog/12_ELECTRONICS_PCB.md): servo headers front row = PCA9685 ch 0-7, rear row =
//  ch 8-15 (table CH below); red LED eyes on D5 (left) / D6 (right) through 330 R; battery voltage on A0 (VBAT / 3);
//  pump driver (PROV, doc 13): A1 -> R9 100 R -> Q1 IRLU024N low-side switch, pump on J7 from the buck A 6 V rail,
//  flyback diode D3. A1 has no hardware PWM: Timer2 interrupts make an 8-bit software PWM at 977 Hz on it.
//  The HC-05 shares D0/D1 with USB: pull both JP1 shunts to upload a sketch.
// =====================================================================================================================
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include "DragonDogKinematics.h"
using namespace dd;

Adafruit_PWMServoDriver pwm(0x40);

// PCA9685 channel per leg joint, main board rev 2 (PROV): front header row FR 0-2, head 3-4, FL 5-7;
// rear header row RL 8-10, tail 11-12, RR 13-15. Leg order of the table: FL, FR, RL, RR; joints abd, hip, knee.
const uint8_t CH[4][3] = {{5, 6, 7}, {0, 1, 2}, {8, 9, 10}, {13, 14, 15}};
const uint8_t CH_HEAD_YAW = 3, CH_HEAD_PITCH = 4, CH_TAIL_UD = 11, CH_TAIL_LR = 12;

// eyes + battery (main board rev 2)
const uint8_t PIN_EYE_L = 5, PIN_EYE_R = 6;        // PWM, 330 R -> red 5 mm LED -> GND (9 mA at full brightness)
const uint8_t PIN_VBAT = A0;                       // R3 20k / R4 10k: VBAT / 3
const float VBAT_SCALE = 3.0f * 5.0f / 1023.0f;    // PROV: calibrate against a meter (5 V rail and resistor tolerance)
const float VBAT_LOW = 6.6f;                       // 2S Li-ion: 3.3 V per cell -> stop and charge
float vbat = 0;
uint16_t tickCount = 0;
const uint16_t TICK_MS = 20;            // 50 Hz control loop = PCA9685 frame rate

// pump (main board rev 2, PROV). Timer2 is free: D3/D11 PWM are not used by this sketch.
const uint8_t PIN_PUMP = A1;                       // PC1, gate of Q1 through R9 (R10 100k holds it off in reset)
const uint16_t PUMP_MAX_MS = 12000;                // PROV: one spray <= 12 s (250 ml tank = ~37 s at 6.7 ml/s)
const uint16_t PUMP_RAMP_MS = 500;                 // soft start: limits the inrush dip on the front servo rail
const uint8_t PUMP_LEVEL_MIN = 40, PUMP_LEVEL_MAX = 100;
volatile uint8_t pumpDuty = 0;                     // 0 = off, 255 = always on (read by the Timer2 interrupts)
bool pumpOn = false;
uint8_t pumpLevel = 100;                           // % of 6 V (flow / jet range), keys n / m
uint16_t pumpMs = 0;                               // time since the pump was switched on

ISR(TIMER2_OVF_vect) {                             // start of each 1.02 ms period: gate high
  if (pumpDuty) PORTC |= _BV(PC1);
}
ISR(TIMER2_COMPA_vect) {                           // OCR2A = duty: gate low (never for 255 = 100 %)
  if (pumpDuty < 255) PORTC &= ~_BV(PC1);
}

void pumpBegin() {
  digitalWrite(PIN_PUMP, LOW);
  pinMode(PIN_PUMP, OUTPUT);
  TCCR2A = 0;                                      // normal mode, OC2A/OC2B pins disconnected
  TCCR2B = _BV(CS22);                              // clk / 64: 16 MHz / 64 / 256 = 977 Hz
  OCR2A = 0;
  TIMSK2 = _BV(TOIE2) | _BV(OCIE2A);
}

void pumpSetDuty(uint8_t d) {
  uint8_t s = SREG;
  cli();
  pumpDuty = d;
  OCR2A = d;
  if (!d) PORTC &= ~_BV(PC1);
  SREG = s;
}

void pumpStop(const __FlashStringHelper *why) {
  if (pumpOn) { Serial.print(F("pump off: ")); Serial.println(why); }
  pumpOn = false;
  pumpMs = 0;
  pumpSetDuty(0);
}

bool pumpCommand(char c) {                         // true if c was a pump key
  if (c == 'p') {
    if (pumpOn) pumpStop(F("command"));
    else if (vbat > 1.0f && vbat < VBAT_LOW) Serial.println(F("pump refused: battery low"));
    else { pumpOn = true; pumpMs = 0; Serial.println(F("pump on")); }
  } else if (c == 'n' || c == 'm') {
    int l = pumpLevel + (c == 'm' ? 10 : -10);
    pumpLevel = (uint8_t)constrain(l, PUMP_LEVEL_MIN, PUMP_LEVEL_MAX);
    Serial.print(F("pump level ")); Serial.println(pumpLevel);
  } else {
    return false;
  }
  return true;
}

void pumpTick() {                                  // 50 Hz: soft start ramp, run-time limit, battery cut-off
  if (!pumpOn) return;
  pumpMs += TICK_MS;
  if (pumpMs > PUMP_MAX_MS) { pumpStop(F("time limit")); return; }
  if (vbat > 1.0f && vbat < VBAT_LOW) { pumpStop(F("battery low")); return; }
  uint32_t target = 255UL * pumpLevel / 100;
  uint32_t d = pumpMs >= PUMP_RAMP_MS ? target : target * pumpMs / PUMP_RAMP_MS;
  pumpSetDuty((uint8_t)d);
}
// calibration per leg: direction (+1/-1) and offset (deg) of abduction, hip, knee servo (PROV: calibrate)
Cal CAL[4] = {{{1, 1, 1}, {0, 0, 0}}, {{-1, -1, -1}, {0, 0, 0}}, {{1, 1, 1}, {0, 0, 0}}, {{-1, -1, -1}, {0, 0, 0}}};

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
  if (pumpOn) b = (tickCount / 5) % 2 ? 255 : 40;  // spraying: fast alert blink (5 Hz)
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
  Serial.print(F(" VBAT ")); Serial.print(vbat);
  Serial.print(F(" pump ")); Serial.print(pumpOn ? F("ON ") : F("off ")); Serial.print(pumpLevel); Serial.println('%');
}

void setup() {
  pumpBegin();                           // first: gate low before anything else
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
    else if (pumpCommand(c)) {}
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
  pumpTick();
  updateEyes();
}
