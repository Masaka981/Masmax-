// Host test of DragonDogKinematics.h against the Python reference (cad/dragondog/matlab/ref_gait.csv, from gait.py),
// plus the body pose, the static torque and the Controller (constant speed = stateless gait; stop on the stance points).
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
  // body pose and static torque (references from crawl_check.rot and gait.joint_torque)
  Pose b = {5, -3, 7, -10};
  Vec3 pp = {100, 50, -120}, pb = poseFoot(pp, b);
  double epose = fmax(fabs(pb.x - 110.96066164), fmax(fabs(pb.y - 28.20444099), fabs(pb.z + 107.20187068)));
  Joints qw; ik(0, walkFoot(0), qw);
  Vec3 F = {0, 0, -BODY_WEIGHT / 4}; real tau[3];
  legTorque(0, qw, F, tau);
  double etau = fmax(fabs(tau[0] + 0.14631615), fmax(fabs(tau[1]), fabs(tau[2] - 0.27564439)));
  printf("poseFoot vs Python %.2e mm, legTorque vs Python %.2e N m\n", epose, etau);
  // controller at a constant speed = the stateless gait (gaitFeetN), and it ends standing on the stance points
  Controller c; c.begin();
  c.command('w');
  for (int i = 0; i < 1500; i++) c.tick(0.02);              // 30 s: ramp + 7 cycles at 30 mm/s
  Vec3 nom[4], ref[4]; unsigned char mk;
  for (int l = 0; l < 4; l++) nom[l] = walkFoot(l);
  gaitFeetN(c.tGait, c.v[0], c.v[1], c.v[2], CREEP, nom, ref, mk, c.swayGain);
  double ectl = 0;
  for (int l = 0; l < 4; l++)
    ectl = fmax(ectl, fmax(fabs(c.level[l].x - ref[l].x), fmax(fabs(c.level[l].y - ref[l].y), fabs(c.level[l].z - ref[l].z))));
  double vss = c.v[0];
  c.command('x');
  int ticks = 0;
  while (c.mode != IDLE && ticks < 2000) { c.tick(0.02); ticks++; }
  double ehome = 0;
  for (int l = 0; l < 4; l++) {
    Vec3 w = walkFoot(l);
    ehome = fmax(ehome, fmax(fabs(c.level[l].x - w.x), fmax(fabs(c.level[l].y - w.y), fabs(c.level[l].z - w.z))));
  }
  printf("Controller at 30 mm/s vs gaitFeetN %.2e mm (v %.1f); stopped after %.2f s on the WALK points (%.2e mm)\n",
         ectl, vss, ticks * 0.02, ehome);
  double tol = sizeof(real) == 8 ? 1e-6 : 2e-2;
  bool ok = n > 400 && ep < tol && eq < tol && efk < tol && servoToCounts(s[2]) == 319 && epose < 1e-4 &&
            etau < 1e-6 + (sizeof(real) == 8 ? 0 : 1e-5) && ectl < (sizeof(real) == 8 ? 1e-6 : 0.05) &&
            ehome < tol && c.mode == IDLE && c.ikFail == 0 && c.clampHits == 0;
  printf(ok ? "PASS\n" : "FAIL\n");
  return ok ? 0 : 1;
}
