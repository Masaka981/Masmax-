// Host test of DragonDogKinematics.h against the Python reference (cad/dragondog/matlab/ref_gait.csv, from gait.py).
//   g++ -std=c++11 -O2 -DDD_REAL=double test/host_test.cpp -o /tmp/dd_test && /tmp/dd_test ../../cad/dragondog/matlab/ref_gait.csv
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include "../DragonDog/DragonDogKinematics.h"
using namespace dd;

int main(int argc, char **argv) {
  const char *path = argc > 1 ? argv[1] : "../../cad/dragondog/matlab/ref_gait.csv";
  FILE *f = fopen(path, "r");
  if (!f) { printf("cannot open %s\n", path); return 2; }
  const real cases[7][3] = {{30, 0, 0}, {-30, 0, 0}, {0, 10, 0}, {0, -10, 0}, {0, 0, 5}, {20, 0, 4}, {0, 0, 0}};
  double ep = 0, eq = 0, efk = 0; int n = 0;
  double v[32];
  char line[1024];
  while (fgets(line, sizeof line, f)) {
    int k = 0; char *s = line, *e;
    while (k < 32) { v[k] = strtod(s, &e); if (e == s) break; k++; s = e; if (*s == ',') s++; }
    if (k < 30) continue;
    int c = (int)v[0];
    Vec3 p[4]; unsigned char m;
    gaitFeet((real)v[1], cases[c][0], cases[c][1], cases[c][2], CREEP, p, m);
    for (int leg = 0; leg < 4; leg++) {
      const double *r = v + 5 + leg * 6;
      ep = fmax(ep, fmax(fabs(p[leg].x - r[0]), fmax(fabs(p[leg].y - r[1]), fabs(p[leg].z - r[2]))));
      Joints q;
      if (!ik(leg, p[leg], q)) { printf("IK failed\n"); return 1; }
      eq = fmax(eq, fmax(fabs(q.th1 - r[3]), fmax(fabs(q.th2 - r[4]), fabs(q.th3 - r[5]))));
      Vec3 b = fk(leg, q);
      efk = fmax(efk, fmax(fabs(b.x - p[leg].x), fmax(fabs(b.y - p[leg].y), fabs(b.z - p[leg].z))));
    }
    n++;
  }
  fclose(f);
  printf("%d samples (sizeof(real) = %d): feet vs Python %.2e mm, joints vs Python %.2e deg, FK(IK) %.2e mm\n",
         n, (int)sizeof(real), ep, eq, efk);
  Cal cal = {{1, 1, 1}, {0, 0, 0}};
  Joints home = {0, 40, -80}; real s[3];
  jointsToServo(home, cal, s);
  printf("HOME -> servo %.1f %.1f %.1f deg -> counts %u %u %u (MATLAB: 307 307 319)\n", s[0], s[1], s[2],
         servoToCounts(s[0]), servoToCounts(s[1]), servoToCounts(s[2]));
  double tol = sizeof(real) == 8 ? 1e-6 : 2e-2;
  bool ok = n > 400 && ep < tol && eq < tol && efk < tol && servoToCounts(s[2]) == 319;
  printf(ok ? "PASS\n" : "FAIL\n");
  return ok ? 0 : 1;
}
