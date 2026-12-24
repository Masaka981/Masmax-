// Minimal Arduino API stubs so the firmware can run on a PC for testing.
#pragma once
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <cctype>
#include <string>
#include <deque>
#include <algorithm>
typedef bool boolean;
typedef uint8_t byte;
#define PROGMEM
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT 0
#define INPUT_PULLUP 2
#define A0 14
#define A1 15
#define A2 16
#define A3 17
#define PI 3.14159265358979323846
#define DEG_TO_RAD 0.017453292519943295
#define RAD_TO_DEG 57.29577951308232
class __FlashStringHelper;
#define F(s) (reinterpret_cast<const __FlashStringHelper *>(s))
template <class T, class L, class H> auto constrain(T x, L lo, H hi) -> decltype(x + lo + hi) { return x < lo ? lo : (x > hi ? hi : x); }
using std::min; using std::max;
inline float min(float a, int b) { return a < b ? a : b; }
inline float max(float a, int b) { return a > b ? a : b; }
inline void *memcpy_P(void *d, const void *s, size_t n) { return memcpy(d, s, n); }
inline int strcmp_P(const char *a, const char *b) { return strcmp(a, b); }
inline int strncmp_P(const char *a, const char *b, size_t n) { return strncmp(a, b, n); }
inline char *strncpy_P(char *d, const char *s, size_t n) { return strncpy(d, s, n); }
#define PSTR(s) (s)
inline void noInterrupts() {}
inline void interrupts() {}
using std::lround;
extern uint32_t g_millis;
inline uint32_t millis() { return g_millis; }
extern int g_pins[64];
inline void digitalWrite(int p, int v) { g_pins[p] = v; }
inline void pinMode(int, int) {}
inline int digitalRead(int p) { return g_pins[p]; }
// PWM, external interrupts (used by the Rev B firmware)
#define CHANGE 1
extern int g_pwm[64];
extern void (*g_isr[64])();
inline void analogWrite(int p, int v) { g_pwm[p] = v; }
inline int digitalPinToInterrupt(int p) { return p; }
inline void attachInterrupt(int n, void (*f)(), int) { g_isr[n] = f; }
struct FakeSerial {
  std::deque<char> in; std::string out;
  void begin(long) {}
  int available() { return (int)in.size(); }
  int read() { if (in.empty()) return -1; char c = in.front(); in.pop_front(); return c; }
  void print(const __FlashStringHelper *s) { out += reinterpret_cast<const char *>(s); }
  void print(const char *s) { out += s; }
  void print(char c) { out += c; }
  void print(int v) { out += std::to_string(v); }
  void print(long v) { out += std::to_string(v); }
  void print(unsigned v) { out += std::to_string(v); }
  void print(unsigned long v) { out += std::to_string(v); }
  template <class T> void println(T v) { print(v); out += "\r\n"; }
  void println() { out += "\r\n"; }
};
extern FakeSerial Serial;
