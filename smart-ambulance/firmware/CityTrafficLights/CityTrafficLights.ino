/* Mock-city traffic lights: 3 intersections, each with an east-west and a north-south head.
   Board: a second Arduino Uno. One LED + 330 ohm resistor per pin, cathodes to GND.
   The edge server decides the colours and sends e.g. "L,1,G,R*hh" (id, E-W, N-S).

   Fail-safe: conflicting colours, a bad line or 3 s of silence never leave a stale green.
   All heads flash red until good data arrives. */
#include <Arduino.h>

const uint8_t COUNT = 3;
//                               E-W: R   Y   G   N-S: R   Y   G
const uint8_t PINS[COUNT][6] = { {     2,  3,  4,       5,  6,  7 },
                                 {     8,  9, 10,      11, 12, 13 },
                                 {    A0, A1, A2,      A3, A4, A5 } };
const uint32_t TIMEOUT_MS = 3000;

char shown[COUNT][2];
uint32_t lastGoodMs[COUNT];
bool valid[COUNT];

bool isColour(char c) { return c == 'R' || c == 'Y' || c == 'G'; }

bool checksumOk(char* line) {
  char* star = strchr(line, '*');
  if (!star || !star[1]) return false;
  uint8_t cs = 0;
  for (char* p = line; p < star; p++) cs ^= *p;
  *star = 0;
  return strtoul(star + 1, nullptr, 16) == cs;
}

void handleLine(char* line) {
  if (!checksumOk(line)) { Serial.println(F("ERR_CHECKSUM")); return; }
  if (!strcmp(line, "PING")) { Serial.println(F("CITY_LIGHTS_1")); return; }
  // L,<id>,<ew>,<ns>
  if (strlen(line) != 7 || line[0] != 'L' || line[1] != ',' || line[3] != ',' || line[5] != ',') {
    Serial.println(F("ERR_COMMAND")); return;
  }
  const uint8_t i = line[2] - '1';
  const char ew = line[4], ns = line[6];
  if (i >= COUNT || !isColour(ew) || !isColour(ns)) { Serial.println(F("ERR_VALUE")); return; }
  if (ew != 'R' && ns != 'R') { valid[i] = false; Serial.println(F("ERR_CONFLICT")); return; }
  shown[i][0] = ew; shown[i][1] = ns;
  lastGoodMs[i] = millis(); valid[i] = true;
}

void setup() {
  Serial.begin(115200);
  for (uint8_t i = 0; i < COUNT; i++)
    for (uint8_t k = 0; k < 6; k++) pinMode(PINS[i][k], OUTPUT);
  Serial.println(F("CITY_LIGHTS_1"));
}

void loop() {
  static char buf[24];
  static uint8_t len = 0;
  static bool tooLong = false;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (len && !tooLong) { buf[len] = 0; handleLine(buf); }
      len = 0; tooLong = false;
    } else if (len < sizeof(buf) - 1) buf[len++] = c;
    else tooLong = true;
  }
  const uint32_t now = millis();
  const bool blink = (now / 500) & 1;
  for (uint8_t i = 0; i < COUNT; i++) {
    if (valid[i] && now - lastGoodMs[i] > TIMEOUT_MS) valid[i] = false;
    for (uint8_t head = 0; head < 2; head++) {
      const char c = valid[i] ? shown[i][head] : (blink ? 'R' : '-');
      const uint8_t* p = &PINS[i][head * 3];
      // Switch off before switching on, so two colours never overlap.
      if (c != 'R') digitalWrite(p[0], LOW);
      if (c != 'Y') digitalWrite(p[1], LOW);
      if (c != 'G') digitalWrite(p[2], LOW);
      if (c == 'R') digitalWrite(p[0], HIGH);
      if (c == 'Y') digitalWrite(p[1], HIGH);
      if (c == 'G') digitalWrite(p[2], HIGH);
    }
  }
}
