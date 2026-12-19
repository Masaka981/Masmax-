"""Crawl mode and body rotation: run the firmware controller on the PC and check what it commands.

    python3 crawl_check.py      -> out/manual/crawl_sim.txt, crawl_timeline.png, crawl_sim.csv (frames for the video)

1. Compiles firmware/DragonDog/test/crawl_sim.cpp (the real dd::Controller from DragonDogKinematics.h, float like the
   AVR) and runs it on test/crawl_script.txt: walk, crawl on, crawl forward, crawl turn, body rotation, crawl off.
2. Rebuilds the world motion: odometry of the commanded body twist + the body sway + the body pose.
3. Checks every 20 ms tick: IK consistency (FK of the commanded joints), joint limits, world slip of the stance feet,
   static stability margin, static joint torques (real foot-load share, gravity vertical in the world), joint speeds.
Also: stance sweep (crawl height vs servo torque) used by the manual. Static analysis: see the manual's limitations.
"""
import math
import os
import subprocess

import numpy as np

import gait as G
import kinematics as K

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.normpath(os.path.join(HERE, "..", "..", "firmware", "DragonDog"))
MAN = os.path.join(HERE, "out", "manual")
CSV = os.path.join(MAN, "crawl_sim.csv")
SCRIPT = os.path.join(FW, "test", "crawl_script.txt")
LEGS = ["FL", "FR", "RL", "RR"]
GROUND = K.Z_A - 155.0                     # level-frame foot-centre height on the ground (WALK_DEPTH 155)
MODES = ["IDLE", "SWAY_IN", "WALKING", "SWAY_OUT"]


def rot(roll, pitch, yaw):
    a, b, c = math.radians(roll), math.radians(-pitch), math.radians(yaw)
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def run_controller(script=SCRIPT, csv=CSV):
    exe = os.path.join(MAN, "_crawl_sim")
    subprocess.run(["g++", "-std=c++11", "-O2", "-DDD_REAL=float", os.path.join(FW, "test", "crawl_sim.cpp"), "-o",
                    exe], check=True)
    r = subprocess.run([exe, script, csv], capture_output=True, text=True)
    os.remove(exe)
    return (r.stdout + r.stderr).strip()


def load(csv=CSV):
    d = np.loadtxt(csv, delimiter=",")
    o = {"t": d[:, 0], "mode": d[:, 1].astype(int), "crawl": d[:, 2].astype(int), "restance": d[:, 3].astype(int),
         "tg": d[:, 4], "v": d[:, 5:8], "ys": d[:, 8], "yout": d[:, 9], "pose": d[:, 10:14],
         "level": d[:, 14:26].reshape(-1, 4, 3), "body": d[:, 26:38].reshape(-1, 4, 3),
         "q": d[:, 38:50].reshape(-1, 4, 3), "swing": d[:, 50].astype(int)}
    return o


def world(o):
    """Level-frame odometry (x, y, yaw) per tick and the 4x4 world transform of the body."""
    n = len(o["t"])
    odo = np.zeros((n, 3))
    x = y = psi = 0.0
    for i in range(1, n):
        dt = o["t"][i] - o["t"][i - 1]
        vx, vy, wz = o["v"][i]
        c, s = math.cos(psi), math.sin(psi)
        x += (c * vx - s * vy) * dt
        y += (s * vx + c * vy) * dt
        psi += math.radians(wz) * dt
        odo[i] = (x, y, psi)
    return odo


def body_world(o, odo, i, h_level):
    """Body -> world: level frame (odometry, height) . sway (0, ys, 0) . pose (rotation R, height z)."""
    x, y, psi = odo[i]
    L = np.eye(4)
    L[:3, :3] = rot(0, 0, math.degrees(psi))
    L[:3, 3] = (x, y, h_level)
    S = np.eye(4)
    S[1, 3] = o["ys"][i]
    roll, pitch, yaw, z = o["pose"][i]
    B = np.eye(4)
    B[:3, :3] = rot(roll, pitch, yaw)
    B[2, 3] = z
    return L @ S @ B


def check(o):
    n = len(o["t"])
    odo = world(o)
    res = dict(fk=0.0, lim=0, slip=0.0, step=0.0, margin=1e9, tau=0.0, tau_leg=None, wmax=[0.0, 0.0, 0.0],
               zmin=1e9, series=[])
    planted = {}
    for i in range(n):
        Wb = body_world(o, odo, i, -GROUND)                 # ground at world z = 0 (foot centres)
        sw = {LEGS[k] for k in range(4) if o["swing"][i] >> k & 1}
        R = Wb[:3, :3]
        fw = {}
        for k, lg in enumerate(LEGS):
            q = tuple(o["q"][i, k])
            pb = np.array(K.fk(lg, *q))
            res["fk"] = max(res["fk"], float(np.linalg.norm(pb - o["body"][i, k])))
            res["lim"] += not K.within_limits(q)
            fw[lg] = R @ pb + Wb[:3, 3]
            if lg in sw:
                planted.pop(lg, None)
            else:
                if lg in planted:
                    res["slip"] = max(res["slip"], float(np.linalg.norm(fw[lg][:2] - planted[lg][:2])))
                else:
                    planted[lg] = fw[lg]
                res["zmin"] = min(res["zmin"], abs(fw[lg][2]))
            if i:
                res["step"] = max(res["step"], float(np.linalg.norm(o["level"][i, k] - o["level"][i - 1, k])))
                dt = o["t"][i] - o["t"][i - 1]
                for j in range(3):
                    res["wmax"][j] = max(res["wmax"][j], abs(o["q"][i, k, j] - o["q"][i - 1, k, j]) / dt)
        com = Wb[:3, 3]                                     # centre of mass at the body origin (PROV)
        fp = {lg: tuple(fw[lg]) for lg in LEGS}
        m = G.support_margin(fp, sw, (com[0], com[1]))
        ff = G.foot_forces(fp, sw, (com[0], com[1]))
        tmax = 0.0
        for k, lg in enumerate(LEGS):
            if lg in sw:
                continue
            Fb = R.T @ np.array([0.0, 0.0, -ff[lg]])         # foot pushes down on the ground, seen from the body
            J = np.array(G.jacobian_body(lg, tuple(o["q"][i, k])))
            tau = J.T @ Fb / 1000.0
            tmax = max(tmax, float(np.max(np.abs(tau))))
        res["margin"] = min(res["margin"], m)
        if tmax > res["tau"]:
            res["tau"], res["tau_t"] = tmax, o["t"][i]
        res["series"].append((m, tmax, Wb[2, 3]))
    res["odo"] = odo
    return res


def sections(o):
    """Time spans of the demo: (name, t0, t1) from the controller state."""
    t, mode, crawl, rest = o["t"], o["mode"], o["crawl"], o["restance"]
    spans, cur, t0 = [], None, 0.0
    for i in range(len(t)):
        pz = o["pose"][i]
        if rest[i]:
            name = "stance change (step out)" if crawl[i] else "stance change (step in)"
        elif mode[i] != 0:
            v = o["v"][i]
            pre = "crawl " if o["yout"][i] > 30 else "walk "
            if not np.any(np.abs(v) > 1e-6):
                name = pre + {1: "start (sway in)", 2: "stop (steps in place)", 3: "sway out"}[int(mode[i])]
            else:
                name = pre + ("turn" if abs(v[2]) > 1e-6 and abs(v[0]) < 1e-6 else "forward")
        elif abs(pz[3] - (-20.0 if crawl[i] else 0.0)) > 1e-6 or (pz[3] != 0 and not crawl[i]):
            name = "body lowers" if crawl[i] else "body rises"
        elif np.any(np.abs(pz[:3]) > 1e-6) or (cur == "body rotation" and np.any(np.abs(o["pose"][min(i + 3,
                                                                                         len(t) - 1)][:3]) > 1e-6)):
            name = "body rotation"
        else:
            name = "stand (crawl)" if crawl[i] and o["yout"][i] > 30 else "stand (walk)"
        if name != cur:
            if cur is not None:
                spans.append((cur, t0, t[i]))
            cur, t0 = name, t[i]
    spans.append((cur, t0, t[-1]))
    return [s for s in spans if s[2] - s[1] > 0.1]


def stance_sweep():
    rows = []
    for name, yo, z in (("WALK", 53, -135), ("", 63, -125), ("CRAWL", 73, -115), ("", 83, -105), ("", 83, -95)):
        N = {lg: (K.X_H * (1 if lg[0] == "F" else -1), yo * (1 if lg[1] == "L" else -1), z) for lg in LEGS}
        sc = 1.0 if name == "WALK" else 2 / 3
        tau, m, ok = 0.0, 1e9, True
        for _, v in G.CASES:
            r = G.analyse(tuple(a * sc for a in v), N=N, n=300)
            tau, m, ok = max(tau, max(r["tau"])), min(m, r["min_margin"]), ok and r["limits"] and r["reach"]
        rows.append((name, yo, z, 135 + z, tau, 100 * tau / G.STALL[1], m, ok))
    return rows


def pose_envelope():
    out = {}
    for name, yo, z in (("WALK", 53, -135), ("CRAWL", 73, -115)):
        N = {lg: np.array((K.X_H * (1 if lg[0] == "F" else -1), yo * (1 if lg[1] == "L" else -1), z)) for lg in LEGS}
        lim = []
        for ax in range(3):
            for sg in (1, -1):
                a = 0.0
                while a < 40:
                    ang = [0.0, 0.0, 0.0]
                    ang[ax] = sg * (a + 0.5)
                    R = rot(*ang)
                    try:
                        ok = all(K.within_limits(K.ik(lg, *(R.T @ N[lg]))) for lg in LEGS)
                    except ValueError:
                        ok = False
                    if not ok:
                        break
                    a += 0.5
                lim.append(a)
        out[name] = lim                                    # roll +/-, pitch +/-, yaw +/-
    return out


def fig_timeline(o, res, spans, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = o["t"]
    ser = np.array(res["series"])
    fig, ax = plt.subplots(5, 1, figsize=(11, 9.5), sharex=True)
    cols = {"walk": "#E3F2FD", "stance": "#FFF3E0", "body": "#F3E5F5", "crawl": "#E8F5E9"}
    for a in ax:
        for name, t0, t1 in spans:
            key = "stance" if "stance" in name else ("body" if "body" in name else
                                                       ("crawl" if "crawl" in name else "walk"))
            a.axvspan(t0, t1, color=cols[key], lw=0)
        a.grid(alpha=.3)
    ax[0].plot(t, ser[:, 2], color="#0D47A1")
    ax[0].set_ylabel("body origin above\nfoot centres (mm)")
    ax[0].set_ylim(105, 145)
    import matplotlib.patches as mpatches
    ax[0].legend(handles=[mpatches.Patch(color=c, label=l) for l, c in
                          (("walk (WALK stance)", cols["walk"]), ("stance change", cols["stance"]),
                           ("crawl (CRAWL stance)", cols["crawl"]), ("body height / rotation", cols["body"]))],
                 fontsize=7, loc="lower left", ncol=4)
    fy = np.abs(o["level"][:, 0, 1])
    ax[1].plot(t, fy, color="#2E7D32", label="FL foot |y| (level frame)")
    ax[1].plot(t, o["level"][:, 0, 2] - GROUND, color="#EF6C00", label="FL foot lift")
    ax[1].set_ylabel("mm")
    ax[1].legend(fontsize=7, loc="upper left")
    for j, (lab, c) in enumerate((("roll", "#C62828"), ("pitch", "#1565C0"), ("yaw", "#6A1B9A"))):
        ax[2].plot(t, o["pose"][:, j], color=c, label=lab)
    ax[2].set_ylabel("body pose\n(deg)")
    ax[2].legend(fontsize=7, loc="upper left")
    for j, (lab, c) in enumerate(((r"$\theta_1$", "#1565C0"), (r"$\theta_2$", "#2E7D32"), (r"$\theta_3$", "#EF6C00"))):
        ax[3].plot(t, o["q"][:, 0, j], color=c, label="FL " + lab)
    ax[3].set_ylabel("FL joints\n(deg)")
    ax[3].legend(fontsize=7, loc="upper left", ncol=3)
    ax[4].plot(t, 100 * ser[:, 1] / G.STALL[1], color="#C62828", label="peak static joint torque, % of 6 V stall")
    m = np.clip(ser[:, 0], 0, 80)
    ax[4].plot(t, m, color="#00838F", label="stability margin (mm)")
    ax[4].axhline(75, color="#C62828", ls="--", lw=0.8)
    ax[4].legend(fontsize=7, loc="upper left")
    ax[4].set_xlabel("time (s)")
    fig.suptitle("Firmware controller (dd::Controller) running test/crawl_script.txt: walk, crawl, body rotation",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)


def main():
    os.makedirs(MAN, exist_ok=True)
    log = run_controller()
    o = load()
    res = check(o)
    spans = sections(o)
    lines = ["$ crawl_sim test/crawl_script.txt   (dd::Controller, float, 50 Hz)", log, "",
             "Demo timeline (from the controller state):"]
    lines += [f"  {t0:6.2f} - {t1:6.2f} s  {name}" for name, t0, t1 in spans]
    walk_i = [i for i in range(len(o["t"])) if o["mode"][i] == 2 and not o["restance"][i]]
    lines += ["", "Checks over %d ticks:" % len(o["t"]),
              f"  FK(commanded joints) vs body targets  {res['fk']:.1e} mm",
              f"  joints outside the limits             {res['lim']}",
              f"  stance-foot slip in the world         {res['slip']:.2f} mm (speed ramps, first-order turn)",
              f"  largest foot-target step per tick     {res['step']:.1f} mm",
              f"  min stability margin                  {res['margin']:.1f} mm",
              f"  peak static joint torque              {res['tau']:.2f} N m = {100 * res['tau'] / G.STALL[1]:.0f} % "
              f"of 6 V stall (t = {res['tau_t']:.1f} s)",
              "  peak joint speed th1/th2/th3          " + " / ".join(f"{w:.0f}" for w in res["wmax"]) + " deg/s",
              f"  crawl speed                           {30 * 2 / 3:.0f} mm/s forward, {5 * 2 / 3:.1f} deg/s turn"]
    sw = stance_sweep()
    lines += ["", "Stance sweep (creep, all 7 cases; speeds x 2/3 below WALK):",
              "  stance    feet y  foot z  lower  peak tau  % stall  margin  limits"]
    for name, yo, z, low, tau, pct, m, ok in sw:
        lines.append(f"  {name or '-':8s} {yo:6.0f} {z:7.0f} {low:6.0f} {tau:8.2f} {pct:7.0f} {m:7.1f}  "
                     f"{'ok' if ok else 'OUT'}")
    env = pose_envelope()
    lines += ["", "Body rotation alone, standing (deg): roll +/-, pitch +/-, yaw +/-"]
    for k, v in env.items():
        lines.append(f"  {k:6s} roll {v[0]:.1f}/{v[1]:.1f}  pitch {v[2]:.1f}/{v[3]:.1f}  yaw {v[4]:.1f}/{v[5]:.1f}")
    txt = "\n".join(lines)
    open(os.path.join(MAN, "crawl_sim.txt"), "w").write(txt + "\n")
    fig_timeline(o, res, spans, os.path.join(MAN, "crawl_timeline.png"))
    print(txt)
    return o, res, spans


if __name__ == "__main__":
    main()
