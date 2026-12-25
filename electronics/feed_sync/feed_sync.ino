// Paper feed controller (Arduino Nano). Sends one feed move to GRBL per turn
// of the main shaft. This is NOT a safety device: the safety relay cuts power.
//
// Nano TX -> UNO pin 0 (RX), Nano RX <- UNO pin 1 (TX), GND to GND.
// Unplug the UNO's USB in use. Unplug these wires to program either board.

const byte PIN_WINDOW = 2;     // shaft sensor, LOW during the feed window
const byte PIN_SAFETY = 3;     // safety relay auxiliary contact, LOW = safe
const byte PIN_RESET = 4;      // fault reset button, LOW = pressed
const byte PIN_PRESET[4] = {5, 6, 7, 8};  // rotary switch, LOW = selected
const byte PIN_RUN_OK = 10;    // relay in the VFD run circuit, HIGH = allowed
const byte PIN_FAULT = 13;     // fault lamp

struct Preset { int feedMm; float stepsPerMm; };
// Must match calc/presets.json (the tests check it). Position 4 is spare.
const Preset PRESETS[4] = {
  {270, 8.4883},  // small
  {370, 8.4883},  // medium
  {510, 8.4883},  // large
  {270, 8.4883},  // custom: edit both values
};
const int FEED_MM_MIN = 30000;

bool fault = true;             // start stopped: press reset to begin
int active = -1;

int selectedPreset() {
  int found = -1;
  for (int i = 0; i < 4; i++) {
    if (digitalRead(PIN_PRESET[i]) == LOW) {
      if (found >= 0) return -1;  // two contacts closed: wiring fault
      found = i;
    }
  }
  return found;
}

bool safe() { return digitalRead(PIN_SAFETY) == LOW; }
bool inWindow() { return digitalRead(PIN_WINDOW) == LOW; }

// Wait for "ok". Fails on error, alarm, timeout, lost safety, or (when
// feeding) the end of the feed window, because the blade comes next.
bool waitOk(unsigned long timeoutMs, bool feeding) {
  char line[40];
  byte n = 0;
  unsigned long start = millis();
  while (millis() - start < timeoutMs) {
    if (!safe() || (feeding && !inWindow())) return false;
    while (Serial.available()) {
      char c = Serial.read();
      if (c == '\n') {
        line[n] = 0;
        n = 0;
        if (strncmp(line, "ok", 2) == 0) return true;
        if (strncmp(line, "error", 5) == 0 || strncmp(line, "ALARM", 5) == 0) return false;
      } else if (c != '\r' && n < sizeof(line) - 1) {
        line[n++] = c;
      }
    }
  }
  return false;
}

void stopAll() {
  digitalWrite(PIN_RUN_OK, LOW);
  digitalWrite(PIN_FAULT, HIGH);
  Serial.write(0x18);          // GRBL soft reset: stops the feed at once
  fault = true;
}

bool prepare() {
  active = selectedPreset();
  if (active < 0 || !safe()) return false;
  Serial.write(0x18);
  delay(1500);
  while (Serial.available()) Serial.read();
  Serial.print(F("$X\n"));
  if (!waitOk(1000, false)) return false;
  Serial.print(F("$100="));
  Serial.println(PRESETS[active].stepsPerMm, 4);
  if (!waitOk(1000, false)) return false;
  Serial.print(F("G21 G91\n"));
  return waitOk(1000, false);
}

void setup() {
  digitalWrite(PIN_RUN_OK, LOW);
  pinMode(PIN_RUN_OK, OUTPUT);
  pinMode(PIN_FAULT, OUTPUT);
  digitalWrite(PIN_FAULT, HIGH);
  pinMode(PIN_WINDOW, INPUT_PULLUP);
  pinMode(PIN_SAFETY, INPUT_PULLUP);
  pinMode(PIN_RESET, INPUT_PULLUP);
  for (byte i = 0; i < 4; i++) pinMode(PIN_PRESET[i], INPUT_PULLUP);
  Serial.begin(115200);
}

void loop() {
  static bool lastWindow = true;

  if (fault) {
    if (digitalRead(PIN_RESET) == LOW && safe() && prepare()) {
      while (digitalRead(PIN_RESET) == LOW) {}
      fault = false;
      lastWindow = inWindow(); // never feed part-way through a window
      digitalWrite(PIN_FAULT, LOW);
      digitalWrite(PIN_RUN_OK, HIGH);  // operator must still press Start
    }
    return;
  }

  // The size switch may only be changed while stopped
  if (!safe() || selectedPreset() != active) { stopAll(); return; }

  bool window = inWindow();
  if (window && !lastWindow) {
    Serial.print(F("G1 X"));
    Serial.print(PRESETS[active].feedMm);
    Serial.print(F(" F"));
    Serial.println(FEED_MM_MIN);
    // G4 P0 answers "ok" only when the move has finished
    if (!waitOk(500, true)) { stopAll(); return; }
    Serial.print(F("G4 P0\n"));
    if (!waitOk(3000, true)) { stopAll(); return; }
  }
  lastWindow = window;
}
