// Text lines with an NMEA-style checksum: "T,1200,0.15,...*5A". See docs/03.
#pragma once
#include <Arduino.h>

class LineOut {
 public:
  explicit LineOut(const char* type) { while (*type) put(*type++); }
  LineOut& i(long v) { char t[12]; ltoa(v, t, 10); return s(t); }
  LineOut& f(float v, uint8_t decimals) {
    char t[16]; dtostrf(clampForPrint(v), 1, decimals, t); return s(t);
  }
  LineOut& s(const char* t) { put(','); while (*t) put(*t++); return *this; }
  void send() {
    uint8_t cs = 0;
    for (uint8_t k = 0; k < len; k++) cs ^= buf[k];
    Serial.write((const uint8_t*)buf, len);
    const char* hex = "0123456789ABCDEF";
    const char tail[] = { '*', hex[cs >> 4], hex[cs & 15], '\n' };
    Serial.write((const uint8_t*)tail, 4);
  }
 private:
  char buf[120]; uint8_t len = 0;
  void put(char c) { if (len < sizeof(buf)) buf[len++] = c; }
  static float clampForPrint(float v) {
    if (!(v == v)) return 0;                     // NaN
    return v > 99999 ? 99999 : (v < -99999 ? -99999 : v);
  }
};

// Checks "*hh" and cuts it off. Lines typed by hand may leave the checksum out,
// unless `required` is set.
inline bool checkLine(char* line, bool required) {
  char* star = strchr(line, '*');
  if (!star) return !required;
  uint8_t cs = 0;
  for (char* p = line; p < star; p++) cs ^= *p;
  *star = 0;
  return strtoul(star + 1, nullptr, 16) == cs && star[1] != 0;
}
