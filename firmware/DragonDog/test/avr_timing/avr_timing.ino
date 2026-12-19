// Compute time of one control tick on an ATmega328P (16 MHz), measured in the simavr simulator:
//   arduino-cli compile --fqbn arduino:avr:nano --output-dir build \
//     --build-property "compiler.cpp.extra_flags=-I$PWD/DragonDog" test/avr_timing
//   simavr -m atmega328p -f 16000000 build/avr_timing.ino.elf
// One tick = gaitFeet (4 feet) + 4 x ik + clampJoints + jointsToServo + servoToCounts (12 outputs).
// Controller tick = dd::Controller::tick (state machine, stateful feet, body pose, IK) + servo mapping, as in the sketch.
// I2C writes to the PCA9685 are not included (simavr has no PCA9685 model): see the manual, chapter 9.
#include "DragonDogKinematics.h"   // from ../../DragonDog (see the -I flag above)
#include <avr/sleep.h>
using namespace dd;
volatile unsigned int sink = 0;
const int N = 50;

void setup() {
  Serial.begin(9600);
  Cal cal = {{1, 1, 1}, {0, 0, 0}};
  Vec3 p[4]; unsigned char m; Joints q; real s[3];
  unsigned long t0 = micros();
  for (int i = 0; i < N; i++) gaitFeet(0.037f * i, 30, 0, 4, CREEP, p, m);
  unsigned long t1 = micros();
  for (int i = 0; i < N; i++) for (int leg = 0; leg < 4; leg++) { ik(leg, p[leg], q); sink += (int)q.th1; }
  unsigned long t2 = micros();
  for (int i = 0; i < N; i++) {
    gaitFeet(0.037f * i, 30, 0, 4, CREEP, p, m);
    for (int leg = 0; leg < 4; leg++)
      if (ik(leg, p[leg], q)) { jointsToServo(clampJoints(q), cal, s); for (int j = 0; j < 3; j++) sink += servoToCounts(s[j]); }
  }
  unsigned long t3 = micros();
  static Controller dog;                 // full firmware tick: crawl stance, walking, body pose (stateful feet)
  dog.begin(); dog.crawl = true; dog.yOut = CRAWL_Y_OUT; dog.pose.z = dog.poseCmd.z = -CRAWL_DROP;
  dog.command('w');
  for (int i = 0; i < 150; i++) dog.tick(0.02f);   // reach WALKING at full speed
  unsigned long t4 = micros();
  for (int i = 0; i < N; i++) { dog.tick(0.02f); for (int l = 0; l < 4; l++) { jointsToServo(dog.q[l], cal, s); for (int j = 0; j < 3; j++) sink += servoToCounts(s[j]); } }
  unsigned long t5 = micros();
  Serial.print("gaitFeet (4 feet)     us "); Serial.println((t1 - t0) / N);
  Serial.print("ik x 4                us "); Serial.println((t2 - t1) / N);
  Serial.print("full tick (no I2C)    us "); Serial.println((t3 - t2) / N);
  Serial.print("Controller tick       us "); Serial.println((t5 - t4) / N);
  Serial.print("  (crawl, walking, mode "); Serial.print((int)dog.mode); Serial.println(", + servo mapping, no I2C)");
  Serial.flush();
  cli(); sleep_cpu();
}
void loop() {}
