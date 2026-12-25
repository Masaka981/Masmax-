/*
  HAIR BRAIDING MACHINE - Arduino Nano (ATmega328P), DRV8833, two N20 gearmotors with encoders.

  Rotor A swaps the left and middle strand, then rotor B swaps the middle and right strand
  the opposite way. Repeating that makes a three-strand plait.

  BUTTON   hold        braid. Let go and it stops at once; hold again to carry on.
           double tap  change direction (LED blinks = reverse, which undoes the plait)
  LED      steady = braiding, slow blink = reverse chosen, fast blink = jam (tap to clear)

  SERIAL (115200 baud), for setting up. Send one letter:
    a / A  nudge rotor A forward / back        b / B  nudge rotor B forward / back
    z      "both rotors are lined up now"      p      print positions
    c      after z, nudge rotor A exactly one half turn, then send c to save that count
    1      make one swap                       d      return to the default count
*/
#include <EEPROM.h>

// ---------- Pins ----------
const uint8_t ENC_A1 = 2, ENC_A2 = 4;    // motor A encoder, C1 on an interrupt pin
const uint8_t ENC_B1 = 3, ENC_B2 = 7;    // motor B encoder
const uint8_t MA1 = 5, MA2 = 6;          // DRV8833 AIN1, AIN2
const uint8_t MB1 = 9, MB2 = 10;         // DRV8833 BIN1, BIN2
const uint8_t DRV_SLEEP = 8;             // DRV8833 SLP (EEP)
const uint8_t BUTTON = 12;               // to GND
const uint8_t LED = LED_BUILTIN;

// ---------- Settings ----------
// Default count: 7 pulses x 2 edges x 100:1 gearbox x 2 pinion turns. Check yours with z and c.
const long DEFAULT_HALF_TURN = 2800;
const uint8_t PWM_MAX = 150;             // of 255. Limits the pull on the hair: raise with care
const uint8_t PWM_MIN = 70;              // just enough to creep
const uint8_t PWM_NUDGE = 80;
const unsigned long STALL_MS = 150;      // no movement for this long = jam
const unsigned long SETTLE_MS = 30;
const bool FLIP_MOTOR_A = false;         // set true if a rotor turns the wrong way
const bool FLIP_MOTOR_B = false;
const bool FLIP_ENC_A = false;           // set true if p counts down on a forward nudge
const bool FLIP_ENC_B = false;

// ---------- State ----------
volatile long countA = 0, countB = 0;
long halfTurn = DEFAULT_HALF_TURN;
long goalA = 0, goalB = 0;               // running totals, so errors never add up
bool nextIsA = true, moving = false, reverseWay = false, jammed = false;
bool movingA = true;
long lastSeen = 0;
unsigned long lastMoveAt = 0, reachedAt = 0, lastTapAt = 0, pressedAt = 0, stoppedAt = 0;
bool wasPressed = false, tapUsed = false, needSave = false;

struct Saved { uint16_t mark; long half, offA, offB; uint8_t flags; uint8_t sum; };
const uint16_t MARK = 0xB4A2;

uint8_t sumOf(const Saved &s) {
  const uint8_t *p = (const uint8_t *)&s; uint8_t t = 0x5A;
  for (size_t i = 0; i < offsetof(Saved, sum); i++) t = (uint8_t)(t * 31 + p[i]);
  return t;
}

void encA() { bool f = (digitalRead(ENC_A1) == digitalRead(ENC_A2)) != FLIP_ENC_A; countA += f ? 1 : -1; }
void encB() { bool f = (digitalRead(ENC_B1) == digitalRead(ENC_B2)) != FLIP_ENC_B; countB += f ? 1 : -1; }

long readCount(bool a) { noInterrupts(); long v = a ? countA : countB; interrupts(); return v; }

// speed: -255..255, 0 = brake
void drive(bool a, int speed) {
  if (a ? FLIP_MOTOR_A : FLIP_MOTOR_B) speed = -speed;
  uint8_t p1 = a ? MA1 : MB1, p2 = a ? MA2 : MB2;
  if (speed == 0)      { analogWrite(p1, 255);   analogWrite(p2, 255); }
  else if (speed > 0)  { analogWrite(p1, speed); analogWrite(p2, 0); }
  else                 { analogWrite(p1, 0);     analogWrite(p2, -speed); }
}
void stopAll()   { drive(true, 0); drive(false, 0); }
void releaseAll() { analogWrite(MA1, 0); analogWrite(MA2, 0); analogWrite(MB1, 0); analogWrite(MB2, 0); }

void save() {                            // remembers a swap that was interrupted
  Saved s; memset(&s, 0, sizeof s);
  s.mark = MARK; s.half = halfTurn;
  s.offA = goalA - readCount(true); s.offB = goalB - readCount(false);
  s.flags = (nextIsA ? 1 : 0) | (moving ? 2 : 0) | (movingA ? 4 : 0) | (reverseWay ? 8 : 0);
  s.sum = sumOf(s);
  EEPROM.put(0, s);                      // only writes bytes that changed
}
void load() {
  Saved s; EEPROM.get(0, s);
  if (s.mark != MARK || s.sum != sumOf(s) || s.half < 200 || s.half > 60000) return;
  halfTurn = s.half; goalA = s.offA; goalB = s.offB;
  nextIsA = s.flags & 1; moving = s.flags & 2; movingA = s.flags & 4; reverseWay = s.flags & 8;
}

void watchReset() { lastSeen = readCount(movingA); lastMoveAt = millis(); reachedAt = 0; }

// Forward: A +half, B -half, A +half ...   Reverse undoes them in the opposite order.
void startSwap() {
  if (!reverseWay) {
    movingA = nextIsA;
    if (movingA) goalA += halfTurn; else goalB -= halfTurn;
  } else {
    movingA = !nextIsA;
    if (movingA) goalA -= halfTurn; else goalB += halfTurn;
  }
  nextIsA = !nextIsA;
  moving = true;
  watchReset();
}

// Turns the swap in progress around. Its goal goes back to where it began.
void turnAround() {
  if (moving) {
    bool forward = !reverseWay;
    if (movingA) goalA += forward ? -halfTurn : halfTurn;
    else         goalB += forward ? halfTurn : -halfTurn;
    nextIsA = !nextIsA;
    watchReset();
  }
  reverseWay = !reverseWay;
}

void jam() {
  releaseAll();                          // let go of the hair first, and hold nothing
  jammed = true; needSave = true; stoppedAt = millis();
  Serial.println(F("JAM: motors off. Free the hair, then tap the button."));
}

void runSwap() {
  long here = readCount(movingA), left = (movingA ? goalA : goalB) - here;
  long dist = labs(left);
  long tolerance = max(2L, halfTurn / 360);       // half a degree. The rotors accept 0.8
  if (dist <= tolerance) {
    drive(movingA, 0);
    if (!reachedAt) reachedAt = max(1UL, millis());
    if (millis() - reachedAt >= SETTLE_MS) moving = false;
    lastMoveAt = millis();
    return;
  }
  reachedAt = 0;
  if (dist > halfTurn + halfTurn / 8) { jam(); Serial.println(F("Running away: check the FLIP settings.")); return; }
  long slow = halfTurn / 5;                       // ease off over the last fifth
  int power = dist >= slow ? PWM_MAX : PWM_MIN + (int)((long)(PWM_MAX - PWM_MIN) * dist / slow);
  drive(movingA, left > 0 ? power : -power);
  if (labs(here - lastSeen) >= 3) { lastSeen = here; lastMoveAt = millis(); }
  else if (millis() - lastMoveAt > STALL_MS) jam();
}

void nudge(bool a, int way) {
  drive(a, way * PWM_NUDGE); delay(25); drive(a, 0); delay(60);
}

void serialCommands() {
  if (!Serial.available()) return;
  char ch = Serial.read();
  switch (ch) {
    case 'a': nudge(true, 1);   break;
    case 'A': nudge(true, -1);  break;
    case 'b': nudge(false, 1);  break;
    case 'B': nudge(false, -1); break;
    case 'z':
      noInterrupts(); countA = 0; countB = 0; interrupts();
      goalA = goalB = 0; moving = jammed = false; nextIsA = true; reverseWay = false; save();
      Serial.println(F("Zero set.")); break;
    case 'c': {
      long n = labs(readCount(true));
      if (n >= 200 && n <= 60000) {
        halfTurn = n; noInterrupts(); countA = 0; interrupts(); goalA = 0; save();
        Serial.print(F("Half turn saved: ")); Serial.println(n);
      } else Serial.println(F("Count out of range: send z, nudge rotor A one half turn, then c."));
      break; }
    case 'd': halfTurn = DEFAULT_HALF_TURN; save(); Serial.println(F("Default count.")); break;
    case '1':
      if (!moving) startSwap(); else watchReset();
      while (moving && !jammed) runSwap();
      if (!jammed) { stopAll(); save(); }
      break;
    case 'p': break;
    default: return;
  }
  Serial.print(F("A ")); Serial.print(readCount(true));
  Serial.print(F("  B ")); Serial.print(readCount(false));
  Serial.print(F("  half turn ")); Serial.println(halfTurn);
}

void setup() {
  pinMode(MA1, OUTPUT); pinMode(MA2, OUTPUT); pinMode(MB1, OUTPUT); pinMode(MB2, OUTPUT);
  pinMode(DRV_SLEEP, OUTPUT); digitalWrite(DRV_SLEEP, LOW);
  releaseAll();
  pinMode(ENC_A1, INPUT_PULLUP); pinMode(ENC_A2, INPUT_PULLUP);
  pinMode(ENC_B1, INPUT_PULLUP); pinMode(ENC_B2, INPUT_PULLUP);
  pinMode(BUTTON, INPUT_PULLUP); pinMode(LED, OUTPUT);
  Serial.begin(115200);
  load();
  attachInterrupt(digitalPinToInterrupt(ENC_A1), encA, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_B1), encB, CHANGE);
  digitalWrite(DRV_SLEEP, HIGH);
  // A button that is already down at power-up must be let go first
  while (digitalRead(BUTTON) == LOW) { digitalWrite(LED, (millis() / 80) & 1); delay(5); }
  Serial.println(F("Hair braider ready."));
}

void loop() {
  serialCommands();
  unsigned long now = millis();
  bool pressed = digitalRead(BUTTON) == LOW;

  if (pressed && !wasPressed && now - stoppedAt > 40) {          // new press, debounced
    pressedAt = now; wasPressed = true; tapUsed = false;
    if (jammed) { jammed = false; lastTapAt = 0; pressedAt = now + 400; }
    else if (lastTapAt && now - lastTapAt < 350) { turnAround(); lastTapAt = 0; tapUsed = true; needSave = true; }
    watchReset();
  } else if (!pressed && wasPressed && now - pressedAt > 20) {   // let go
    wasPressed = false;
    lastTapAt = (!tapUsed && now - pressedAt < 200) ? now : 0;
    if (!jammed) stopAll();
    stoppedAt = now; needSave = true;
  }

  bool run = pressed && wasPressed && !jammed && (long)(now - pressedAt) > 200;
  if (run) {
    if (!moving) startSwap();
    static bool wasRunning = false;
    if (now - lastMoveAt > STALL_MS && !wasRunning) watchReset();
    wasRunning = true;
    runSwap();
    if (jammed) wasRunning = false;
  } else {
    if (pressed) watchReset();
    if (needSave && now - stoppedAt > 800) { needSave = false; save(); releaseAll(); }
  }
  digitalWrite(LED, jammed ? (now / 80) & 1 : run ? HIGH : reverseWay ? (now / 500) & 1 : LOW);
}
