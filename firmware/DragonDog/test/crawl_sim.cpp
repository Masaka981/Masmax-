// PC simulation of the firmware controller (dd::Controller, the exact code the Arduino runs) from a command script.
//   g++ -std=c++11 -O2 -DDD_REAL=float test/crawl_sim.cpp -o crawl_sim && ./crawl_sim test/crawl_script.txt out.csv
// Script: one command per line, "<time> <character>" (# = comment); "<t> ." ends the run. <time> is
//   12.5   absolute time (s)
//   +1.5   1.5 s after the robot is quiet (IDLE, no stance change, body pose reached) following the previous command
//   ^0.14  0.14 s after the previous command
// The controller ticks at 50 Hz like the sketch; the actual time of every command is printed.
// CSV, one row per tick: t, mode, crawl, restance, tGait, v[3], ys (actual body sway, mm), yOut, pose roll pitch yaw z,
//   level-frame feet (4 x xyz), body-frame feet (4 x xyz), joints (4 x th1 th2 th3), swingMask.
// The cad/dragondog/crawl_check.py script checks the output (limits, slip, stability, torque) and animate_crawl.py
// renders it.
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "../DragonDog/DragonDogKinematics.h"
using namespace dd;

struct Cmd { char kind; double t; char c; };

int main(int argc, char **argv) {
  if (argc < 3) { printf("usage: crawl_sim script.txt out.csv\n"); return 2; }
  FILE *f = fopen(argv[1], "r");
  if (!f) { printf("cannot open %s\n", argv[1]); return 2; }
  std::vector<Cmd> cmds;
  char line[256];
  double tEnd = 0;
  while (fgets(line, sizeof line, f)) {
    double t; char c, kind = '=';
    const char *s = line;
    while (*s == ' ') s++;
    if (*s == '#' || *s == 0 || *s == '\n') continue;
    if (*s == '+' || *s == '^') kind = *s++;
    if (sscanf(s, "%lf %c", &t, &c) == 2) cmds.push_back({kind, t, c});
  }
  fclose(f);
  FILE *o = fopen(argv[2], "w");
  Controller dog;
  dog.begin();
  const real dt = 0.02;
  size_t k = 0;
  int refused = 0;
  double tLast = 0, tQuiet = -1;
  FILE *log = fopen(argc > 3 ? argv[3] : "/dev/null", "w");
  for (long i = 0;; i++) {
    double t = i * 0.02;
    bool quiet = dog.mode == IDLE && !dog.restance && !dog.walkReq && dog.pose.roll == dog.poseCmd.roll &&
                 dog.pose.pitch == dog.poseCmd.pitch && dog.pose.yaw == dog.poseCmd.yaw && dog.pose.z == dog.poseCmd.z &&
                 dog.pose.z == (dog.crawl ? -CRAWL_DROP : 0) && dog.yOut == (dog.crawl ? CRAWL_Y_OUT : WALK_Y_OUT);
    if (!quiet) tQuiet = -1; else if (tQuiet < 0) tQuiet = t;
    if (k == cmds.size() && tEnd == 0 && quiet && t - tQuiet >= 1.0) tEnd = t;
    if (tEnd > 0 && t > tEnd + 1e-9) break;
    while (k < cmds.size()) {
      const Cmd &m = cmds[k];
      double due = m.kind == '=' ? m.t : (m.kind == '^' ? tLast + m.t : (tQuiet >= 0 && tQuiet >= tLast ? tQuiet + m.t : 1e9));
      if (due > t + 1e-9) break;
      if (m.c == '.') { tEnd = t; k++; break; }
      bool ok = dog.command(m.c);
      fprintf(log, "%.2f %c%s\n", t, m.c, ok ? "" : "  refused");
      if (!ok) { refused++; fprintf(stderr, "t %6.2f '%c' refused\n", t, m.c); }
      tLast = t;
      k++;
    }
    if (i > 0) dog.tick(dt);
    real ys = dog.swayGain * sway(fmod1(dog.tGait / CREEP.T), CREEP);
    fprintf(o, "%.2f,%d,%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f", t, (int)dog.mode, (int)dog.crawl,
            (int)dog.restance, (double)dog.tGait, (double)dog.v[0], (double)dog.v[1], (double)dog.v[2], (double)ys,
            (double)dog.yOut, (double)dog.pose.roll, (double)dog.pose.pitch, (double)dog.pose.yaw, (double)dog.pose.z);
    for (int l = 0; l < 4; l++) fprintf(o, ",%.6f,%.6f,%.6f", (double)dog.level[l].x, (double)dog.level[l].y, (double)dog.level[l].z);
    for (int l = 0; l < 4; l++) fprintf(o, ",%.6f,%.6f,%.6f", (double)dog.body[l].x, (double)dog.body[l].y, (double)dog.body[l].z);
    for (int l = 0; l < 4; l++) fprintf(o, ",%.6f,%.6f,%.6f", (double)dog.q[l].th1, (double)dog.q[l].th2, (double)dog.q[l].th3);
    fprintf(o, ",%d\n", (int)dog.swingMask);
  }
  fclose(o);
  fclose(log);
  printf("controller: %u unreachable targets, %u joint-limit clamps, %d refused commands\n", dog.ikFail,
         dog.clampHits, refused);
  return dog.ikFail || dog.clampHits ? 1 : 0;
}
