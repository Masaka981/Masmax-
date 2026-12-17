"""Figures for the kinematics / gaits programming manual (manual_pdf.py): equations (matplotlib mathtext) and
schematic drawings computed from the real kinematics (kinematics.py, gait.py). Output: out/manual/*.png."""
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Arc, FancyArrowPatch, Polygon, Rectangle  # noqa: E402

import gait as G  # noqa: E402
import kinematics as K  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "out", "manual")
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 10, "mathtext.fontset": "dejavusans", "axes.grid": True, "grid.alpha": 0.3})
ORANGE, BLUE, GREY, RED, GREEN, PURPLE = "#d9661a", "#1f5fa8", "#555b61", "#c62828", "#4c8c2b", "#7b3294"
LEGC = {"FL": "#d95319", "FR": "#0072bd", "RL": "#77ac30", "RR": "#7e2f8e"}

_eq_n = [0]


def eq(tex, name=None, size=13):
    """Render one display equation (mathtext) to PNG; returns (path, width_pt, height_pt) at 1:1 font scale."""
    _eq_n[0] += 1
    name = name or f"eq{_eq_n[0]:03d}"
    fig = plt.figure(figsize=(0.01, 0.01))
    t = fig.text(0, 0, f"${tex}$", fontsize=size)
    fig.canvas.draw()
    bb = t.get_window_extent()
    w, h = bb.width / fig.dpi, bb.height / fig.dpi
    plt.close(fig)
    fig = plt.figure(figsize=(w + 0.06, h + 0.08))
    fig.text(0.03 / (w + 0.06), 0.04 / (h + 0.08), f"${tex}$", fontsize=size)
    p = os.path.join(FIG, name + ".png")
    fig.savefig(p, dpi=300, transparent=False, facecolor="white")
    plt.close(fig)
    return p, (w + 0.06) * 72, (h + 0.08) * 72


def matrix_eq(lhs, rows, name, rhs_note=None, size=12, colw=1.9):
    """lhs = [ row entries ] matrix drawn with brackets (mathtext cells)."""
    nr, nc = len(rows), len(rows[0])
    W, H = 1.2 + nc * colw, 0.36 * nr + 0.3
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.text(0.05, H / 2, f"${lhs}$", fontsize=size, va="center")
    x0, x1 = 1.05, 1.05 + nc * colw
    for x, d in ((x0, 1), (x1, -1)):
        ax.plot([x + 0.08 * d, x, x, x + 0.08 * d], [0.1, 0.1, H - 0.1, H - 0.1], "k-", lw=1.0)
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            ax.text(x0 + (j + 0.5) * colw, H - 0.15 - (i + 0.5) * (H - 0.3) / nr - 0.02, f"${c}$", fontsize=size,
                    ha="center", va="center")
    p = os.path.join(FIG, name + ".png")
    fig.savefig(p, dpi=300, facecolor="white")
    plt.close(fig)
    return p, W * 72, H * 72


def arrow(ax, a, b, c="k", lw=1.2, ms=10):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, color=c, lw=lw))


def fig_body_frame():
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.add_patch(Rectangle((-140, -52.5), 280, 105, fc="#f6d9c2", ec=ORANGE, lw=1.5))
    ax.text(0, 0, "body 280 x 105\n(top view)", ha="center", va="center", color=ORANGE)
    arrow(ax, (0, 0), (70, 0), "k"); arrow(ax, (0, 0), (0, 45), "k")
    ax.text(72, -6, "X (forward)"); ax.text(4, 46, "Y (left)")
    for lg, (sx, sy) in K.LEGS.items():
        hx, hy, _ = K.hip_origin(lg)
        ax.plot([sx * 175 * 0 + hx - 25, hx + 25], [hy, hy], "--", color=GREY, lw=0.8)
        ax.plot(hx, hy, "o", color=LEGC[lg])
        n = G.nominal()[lg]
        ax.plot([hx, hx], [hy, n[1] + sy * 35], "-", color=GREY, lw=0.8)
        ax.plot(n[0], n[1], "s", color=LEGC[lg], ms=8)
        hn = K.fk(lg, *G.HOME_T)
        ax.plot(hn[0], hn[1], "x", color=LEGC[lg], ms=8, mew=2)
        ax.text(hx + (8 if sx > 0 else -8), hy + sy * 60, lg, color=LEGC[lg], fontsize=12, weight="bold",
                ha="left" if sx > 0 else "right")
        ax.text(hx + sx * 48, hy, f"H=({sx * K.X_H:.0f}, {sy * K.Y_A:.0f}, {K.Z_A:.0f})", fontsize=7.5,
                ha="left" if sx > 0 else "right", va="center", color=GREY)
    ax.plot([], [], "s", color="k", label="WALK foot (+-132, +-53, -135)")
    ax.plot([], [], "x", color="k", mew=2, label="HOME foot (x, +-119.4, -98.7)")
    ax.plot([], [], "o", color="k", label="abduction / hip origin H (axes at z = 20)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.36), ncol=2, fontsize=8)
    ax.set_aspect("equal"); ax.set_xlim(-290, 290); ax.set_ylim(-150, 150)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
    ax.set_title("Body frame B and leg numbering (front at the right)")
    fig.tight_layout()
    p = os.path.join(FIG, "body_frame.png"); fig.savefig(p, dpi=200); plt.close(fig)
    return p


def fig_leg_planes():
    q = G.WALK_T
    t1, t2, t3 = (math.radians(a) for a in q)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 4.6))
    # --- side view (leg plane): u backward, v down. Draw with x forward = -u, z = -v
    u2, v2 = K.L2 * math.sin(t2), K.L2 * math.cos(t2)
    u3, v3 = u2 + K.L3 * math.sin(t2 + t3), v2 + K.L3 * math.cos(t2 + t3)
    P0, P1, P2 = (0, 0), (-u2, -v2), (-u3, -v3)
    a1.plot([P0[0], P1[0], P2[0]], [P0[1], P1[1], P2[1]], "-o", color=GREY, lw=4, ms=6)
    a1.plot([0, 0], [0, -150], "--", color="k", lw=0.8)
    a1.plot([P1[0], P1[0] + (P1[0] - P0[0]) * 0.6], [P1[1], P1[1] + (P1[1] - P0[1]) * 0.6], ":", color="k", lw=0.8)
    a1.add_patch(Arc((0, 0), 60, 60, theta1=-90 - q[1], theta2=-90, color=RED, lw=1.5))
    a1.text(-22, -46, r"$\theta_2$", color=RED, fontsize=12)
    ang_th = math.degrees(math.atan2(P1[1] - P0[1], P1[0] - P0[0]))
    ang_sh = math.degrees(math.atan2(P2[1] - P1[1], P2[0] - P1[0]))
    a1.add_patch(Arc(P1, 50, 50, theta1=min(ang_th, ang_sh), theta2=max(ang_th, ang_sh), color=BLUE, lw=1.5))
    a1.text(P1[0] - 6, P1[1] - 40, r"$\theta_3<0$", color=BLUE, fontsize=11)
    a1.text(P0[0] + 4, P0[1] + 6, "hip-pitch axis", fontsize=8)
    a1.text((P0[0] + P1[0]) / 2 - 36, (P0[1] + P1[1]) / 2 + 4, r"$L_2$=75", fontsize=9)
    a1.text((P1[0] + P2[0]) / 2 + 6, (P1[1] + P2[1]) / 2, r"$L_3$=80", fontsize=9)
    a1.plot(*P2, "ko", ms=9)
    arrow(a1, (60, 22), (30, 22)); a1.text(30, 27, "u (backward)", fontsize=8)
    arrow(a1, (62, 15), (62, -15)); a1.text(52, -24, "v (down)", fontsize=8)
    a1.set_aspect("equal"); a1.set_xlim(-95, 80); a1.set_ylim(-150, 40)
    a1.set_title("Side view (leg plane), WALK pose\nfront to the right, knee points backward", fontsize=9)
    a1.set_xlabel("x (mm, forward)"); a1.set_ylabel("z (mm)")
    # --- front view of a left leg: y outward, z up; abduction axis at origin
    v = K.L2 * math.cos(t2) + K.L3 * math.cos(t2 + t3)
    A = (K.L1 * math.cos(t1), K.L1 * math.sin(t1))
    F = (A[0] + v * math.sin(t1), A[1] - v * math.cos(t1))
    a2.plot([0, A[0], F[0]], [0, A[1], F[1]], "-o", color=GREY, lw=4, ms=6)
    a2.plot([0, 100], [0, 0], "--", color="k", lw=0.8)
    a2.add_patch(Arc((0, 0), 70, 70, theta1=min(0, q[0]), theta2=max(0, q[0]), color=RED, lw=1.5))
    a2.text(40, -22, r"$\theta_1$", color=RED, fontsize=12)
    a2.text(A[0] / 2 - 2, A[1] / 2 + 6, r"$L_1$=86.4", fontsize=9, rotation=q[0])
    a2.text((A[0] + F[0]) / 2 + 5, (A[1] + F[1]) / 2, "v", fontsize=11)
    a2.plot(*F, "ko", ms=9)
    a2.text(2, 6, "abduction axis (x)", fontsize=8)
    a2.text(A[0] + 3, A[1] + 5, "hip-pitch axis", fontsize=8)
    a2.set_aspect("equal"); a2.set_xlim(-20, 140); a2.set_ylim(-170, 30)
    a2.set_title("Front view of a left leg (y outward)\nleg plane tilted by " + r"$\theta_1$", fontsize=9)
    a2.set_xlabel("y' (mm, outward from the abduction axis)"); a2.set_ylabel("z' (mm)")
    fig.tight_layout()
    p = os.path.join(FIG, "leg_planes.png"); fig.savefig(p, dpi=200); plt.close(fig)
    return p


def fig_swing_profile():
    import numpy as np
    u = np.linspace(0, 1, 201)
    c = u - np.sin(2 * np.pi * u) / (2 * np.pi)
    cd = 1 - np.cos(2 * np.pi * u)
    z = (1 - np.cos(2 * np.pi * u)) / 2
    zd = np.pi * np.sin(2 * np.pi * u)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 2.9))
    a1.plot(u, c, label=r"$c(u)$ horizontal progress", color=BLUE)
    a1.plot(u, z, label=r"$z(u)/h$ lift", color=ORANGE)
    a1.set_xlabel("swing progress u"); a1.legend(fontsize=8); a1.set_title("Swing profile", fontsize=9)
    a2.plot(u, cd, label=r"$dc/du$", color=BLUE)
    a2.plot(u, zd, label=r"$d(z/h)/du$", color=ORANGE)
    a2.set_xlabel("swing progress u"); a2.legend(fontsize=8)
    a2.set_title("Velocities: zero at lift-off and touch-down", fontsize=9)
    fig.tight_layout()
    p = os.path.join(FIG, "swing_profile.png"); fig.savefig(p, dpi=200); plt.close(fig)
    return p


def fig_sway():
    import numpy as np
    ph = np.linspace(0, 1, 601)
    ys = [G.sway(x) for x in ph]
    fig, ax = plt.subplots(figsize=(7.6, 2.8))
    ax.plot(ph, ys, color="k", lw=1.8, label="body sway y_s (mm, + = left)")
    for lg in ("RL", "FL", "RR", "FR"):
        a = G.CREEP["lift"][lg]
        ax.add_patch(Rectangle((a, -36), G.CREEP["s"], 6, color=LEGC[lg]))
        ax.text(a + G.CREEP["s"] / 2, -40, lg + " up", ha="center", va="top", fontsize=8, color=LEGC[lg])
    for a in (2 / 6, 5 / 6):
        ax.axvspan(a, a + 1 / 6, color="#dddddd", alpha=0.6)
        ax.text(a + 1 / 12, 30, "4 feet:\nshift", ha="center", fontsize=8)
    ax.set_xlim(0, 1); ax.set_ylim(-48, 40); ax.set_xlabel("gait phase  phi = t / T  (mod 1)")
    ax.set_ylabel("mm"); ax.legend(loc="upper left", fontsize=8)
    ax.set_title("Creep: leg order RL - FL - shift - RR - FR - shift, body sway amplitude 24 mm", fontsize=9)
    fig.tight_layout()
    p = os.path.join(FIG, "sway.png"); fig.savefig(p, dpi=200); plt.close(fig)
    return p


def fig_support():
    N = G.nominal()
    fp = G.feet(0.75, (0.0, 0.0, 0.0))          # FL in the air (phase 0.25), body swayed right
    fig, ax = plt.subplots(figsize=(7.0, 3.8))
    order = ["FR", "RR", "RL"]
    pts = [fp[l][:2] for l in order]
    ax.add_patch(Polygon(pts, closed=True, fc="#cfe3f7", ec=BLUE, lw=1.5))
    for l in G.LEGS:
        ax.plot(*fp[l][:2], "s" if l != "FL" else "o", color=LEGC[l], ms=9, mfc=LEGC[l] if l != "FL" else "white",
                mew=2)
        ax.text(fp[l][0] + 6, fp[l][1] + 6, l + (" (in the air)" if l == "FL" else ""), color=LEGC[l])
    ax.plot(0, 0, "kx", ms=12, mew=2.5); ax.text(-30, -14, "CoM", fontsize=10)
    (x1, y1), (x2, y2) = fp["FR"][:2], fp["RL"][:2]
    L = math.hypot(x2 - x1, y2 - y1)
    nx, ny = -(y2 - y1) / L, (x2 - x1) / L
    d = (x2 - x1) * (0 - y1) - (y2 - y1) * (0 - x1)
    d /= L
    fx, fy = 0 - nx * d, 0 - ny * d
    ax.plot([0, fx], [0, fy], "-", color=RED, lw=2)
    ax.text(30, -14, f"margin s = {abs(d):.1f} mm", color=RED)
    ax.set_aspect("equal"); ax.set_xlim(-190, 210); ax.set_ylim(-95, 95)
    ax.set_xlabel("x body (mm)"); ax.set_ylabel("y body (mm)")
    ax.set_title("Support triangle while FL swings (body frame, body swayed 24 mm right)", fontsize=9)
    fig.tight_layout()
    p = os.path.join(FIG, "support.png"); fig.savefig(p, dpi=200); plt.close(fig)
    return p


def fig_loop():
    fig, ax = plt.subplots(figsize=(7.6, 2.6))
    ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 3)
    boxes = [(0.1, "Command\n(HC-05: w a s d q e x)\nvelocity ramp"), (2.1, "Gait clock\nt += dt (20 ms)\nphase = t / T"),
             (4.1, "gaitFeet(t, v)\n4 foot targets\n+ body sway"), (6.1, "ik() per leg\nclampJoints()\nlimits"),
             (8.1, "jointsToServo()\nservoToCounts()\nPCA9685 -> 12 servos")]
    for x, t in boxes:
        ax.add_patch(Rectangle((x, 0.8), 1.75, 1.5, fc="#eef3f8", ec=BLUE, lw=1.2))
        ax.text(x + 0.875, 1.55, t, ha="center", va="center", fontsize=8)
    for i in range(4):
        arrow(ax, (boxes[i][0] + 1.75, 1.55), (boxes[i + 1][0], 1.55), BLUE)
    ax.text(5, 0.35, "every 20 ms (50 Hz = the servo frame rate); stop = ramp v to 0, finish the cycle with all feet down",
            ha="center", fontsize=8, style="italic")
    p = os.path.join(FIG, "control_loop.png"); fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    return p


def all_figs():
    return dict(body=fig_body_frame(), planes=fig_leg_planes(), swing=fig_swing_profile(), sway=fig_sway(),
                support=fig_support(), loop=fig_loop())


if __name__ == "__main__":
    print(all_figs())
