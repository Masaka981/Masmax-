"""DragonDog crawl mode and body rotation video (MP4), driven by the FIRMWARE controller.

    python3 animate_crawl.py               -> out/video/DragonDog_crawl_and_body_rotation.mp4
    python3 animate_crawl.py --preview 10 40 70   (PNG stills, out/video/crawl_preview_*.png)

The motion is not keyframed: crawl_check.py compiles firmware/DragonDog/test/crawl_sim.cpp, which runs dd::Controller
(the exact state machine, gait, body pose and IK of the Arduino sketch, in float) on test/crawl_script.txt, 50 Hz.
Every frame shows the commanded joint angles of the nearest controller tick on the CAD parts (animate.Renderer). The
body is placed in the world by the odometry of the commanded speed, the body sway and the body pose; the stance feet
then stay on the ground (crawl_check reports the slip). Kinematic only: no dynamics, no servo lag, no backlash.
"""
import math
import os
import subprocess
import sys
import time

import numpy as np

import animate as A
import crawl_check as CC

setattr(sys.modules["__main__"], "PX", A.PX)    # mesh_cache.pkl was pickled from animate.py run as __main__

HERE = os.path.dirname(os.path.abspath(__file__))
VOUT = os.path.join(HERE, "out", "video")
MP4 = os.path.join(VOUT, "DragonDog_crawl_and_body_rotation.mp4")
FPS = 30
TICK = 50.0

# camera keyframes: (t, azimuth relative to the body heading deg, elevation deg, distance mm)
CAM = [(0, 62, 12, 1050), (18.3, 62, 12, 1050), (19.8, 90, 5, 900), (26.6, 90, 5, 900), (28.0, 55, 13, 1050),
       (47.4, 55, 13, 1050), (48.8, 28, 22, 1100), (65.3, 28, 22, 1100), (66.4, 38, 14, 900), (78.6, 38, 14, 900),
       (79.8, 90, 5, 900), (200, 90, 5, 900)]

EXPLAIN = {
    "stand (walk)": "WALK stance: feet (+-132, +-53) mm, body at the normal height",
    "stand (crawl)": "CRAWL stance: feet 20 mm further out, body 20 mm lower",
    "stance change (step out)": "'c': one creep cycle in place, each foot steps 20 mm outward in its own swing",
    "stance change (step in)": "crawl off: one creep cycle in place, each foot steps back 20 mm",
    "body lowers": "the body lowers 20 mm at 10 mm/s with all four feet planted",
    "body rises": "crawl off: the body rises 20 mm first, then the feet step in",
    "body rotation": "i/k pitch, j/l roll, u/o yaw: 2 deg per key, ramped 15 deg/s, checked: joint limits + torque",
}


def caption(name):
    if name.startswith("walk forward"):
        return "'w' in WALK: creep forward 30 mm/s (for comparison)"
    if name.startswith("crawl forward"):
        return "'w' in CRAWL: creep forward 20 mm/s (speeds x 2/3), body 20 mm lower"
    if name.startswith("crawl turn"):
        return "'a' in CRAWL: turn left 3.3 deg/s"
    if "stop" in name:
        return "'x': speed ramps to 0 in 2.5 s, every leg steps once onto its stance point"
    if "sway" in name:
        return "body sway fades in / out (1 s) with all four feet down"
    return EXPLAIN.get(name, name)


def cam_at(t):
    for (t0, a0, e0, d0), (t1, a1, e1, d1) in zip(CAM, CAM[1:]):
        if t0 <= t <= t1:
            f = A.sstep((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            return a0 + (a1 - a0) * f, e0 + (e1 - e0) * f, d0 + (d1 - d0) * f
    return CAM[-1][1:]


class Show:
    def __init__(self, data):
        self.d = data
        csv = CC.CSV
        if not os.path.exists(csv):
            CC.main()
        self.o = CC.load(csv)
        self.odo = CC.world(self.o)
        self.spans = CC.sections(self.o)
        sim = A.Sim(data)
        self.sim = sim
        self.h_level = sim.foot_z - CC.GROUND          # level-frame origin above the ground
        self.T = self.o["t"][-1]
        self.n = int(self.T * FPS) + 1
        # smoothed focal point: level-frame origin (no sway), 1 s moving average
        k = int(TICK)
        xy = self.odo[:, :2]
        pad = np.vstack([np.repeat(xy[:1], k, 0), xy, np.repeat(xy[-1:], k, 0)])
        ker = np.ones(2 * k + 1) / (2 * k + 1)
        self.fxy = np.column_stack([np.convolve(pad[:, j], ker, "valid") for j in range(2)])
        self.psi_s = np.convolve(np.concatenate([np.repeat(self.odo[:1, 2], k), self.odo[:, 2],
                                                 np.repeat(self.odo[-1:, 2], k)]), ker, "valid")

    def section(self, t):
        for name, t0, t1 in self.spans:
            if t0 <= t < t1 + 1e-9:
                return name
        return self.spans[-1][0]

    def state(self, fi):
        t = fi / FPS
        i = min(int(round(t * TICK)), len(self.o["t"]) - 1)
        o = self.o
        W = CC.body_world(o, self.odo, i, self.h_level)
        ang = {lg: tuple(o["q"][i, k]) for k, lg in enumerate(CC.LEGS)}
        mats = self.sim.parts(None, ang, (0.0, 0.0), (0.0, 0.0), 0.0, 0.0)
        parts = {k: (px, None, 1) for k, px in mats.items()}
        cab = {k: A.cable_points(self.d["routes"], k, (0.0, 0.0), 0.0) for k in ("up", "down", "left", "right")}
        az, el, dist = cam_at(t)
        fp = np.array([self.fxy[i, 0], self.fxy[i, 1], 95.0])
        name = self.section(t)
        mode = CC.MODES[o["mode"][i]]
        stance = "CRAWL" if o["yout"][i] > 30 else "WALK"
        v = o["v"][i]
        ro, pi, ya, z = o["pose"][i]
        info = (f"t {t:5.1f} s  {mode:8s} {stance:5s}  feet y +-{33 + o['yout'][i]:.0f}\n"
                f"v {v[0]:4.1f} {v[1]:4.1f} mm/s  {v[2]:3.1f} deg/s\n"
                f"pose r/p/y {ro:+5.1f} {pi:+5.1f} {ya:+5.1f} deg\n"
                f"body height {W[2, 3]:5.1f} mm (WALK {self.h_level:.0f})\n"
                f"FL {ang['FL'][0]:+4.0f}/{ang['FL'][1]:+4.0f}/{ang['FL'][2]:+5.0f} deg")
        cap = ("DragonDog - crawl mode + body rotation",
               f"{name}: {caption(name)}")
        return {"t": t, "W": W, "parts": parts, "cables": cab, "translucent": False, "ground": 1,
                "cam": (fp, math.degrees(self.psi_s[i]) + az, el, dist), "cap": cap, "info": info}


def render_range(i0, i1, path):
    data = A.load_cache()
    R = A.Renderer(data)
    S = Show(data)
    ff = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{A.RW}x{A.RH}", "-r", str(FPS), "-i", "-", "-vf",
                           f"scale={A.OW}:{A.OH}:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                           "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    t0 = time.time()
    for fi in range(i0, min(i1, S.n)):
        ff.stdin.write(R.frame(S.state(fi)).tobytes())
        if (fi - i0) % 90 == 0:
            print(f"[{i0}-{i1}] frame {fi} ({(time.time() - t0) / max(fi - i0 + 1, 1):.2f} s/frame)", flush=True)
    ff.stdin.close()
    ff.wait()


def main():
    os.makedirs(VOUT, exist_ok=True)
    if "--range" in sys.argv:
        a = sys.argv.index("--range")
        render_range(int(sys.argv[a + 1]), int(sys.argv[a + 2]), sys.argv[a + 3])
        return
    CC.main()                                   # run the controller, write crawl_sim.csv and the checks
    data = A.load_cache()
    if "--preview" in sys.argv:
        R = A.Renderer(data)
        S = Show(data)
        for ts in sys.argv[sys.argv.index("--preview") + 1:]:
            fi = int(round(float(ts) * FPS))
            img = R.frame(S.state(fi))
            p = os.path.join(VOUT, f"crawl_preview_{float(ts):06.2f}.png")
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{A.RW}x{A.RH}", "-i", "-", "-vf", f"scale={A.OW}:{A.OH}:flags=lanczos", p],
                           input=img.tobytes())
            print("wrote", p)
        return
    n = Show(data).n
    nw = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
    cuts = [round(n * j / nw) for j in range(nw + 1)]
    procs, parts = [], []
    for j in range(nw):
        p = os.path.join(VOUT, f"_crawl_part{j}.mp4")
        parts.append(p)
        procs.append(subprocess.Popen([sys.executable, __file__, "--range", str(cuts[j]), str(cuts[j + 1]), p]))
    rc = [p.wait() for p in procs]
    if any(rc):
        sys.exit(f"render failed: {rc}")
    lst = os.path.join(VOUT, "_crawl_parts.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c",
                    "copy", "-movflags", "+faststart", MP4], check=True)
    for p in parts + [lst]:
        os.remove(p)
    print("video:", MP4, f"{n / FPS:.1f} s")


if __name__ == "__main__":
    main()
