"""Figures for the calculation reports (matplotlib): tooth profiles, mesh, load charts."""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import gb_params
import gear_geometry as gg

G = gb_params.load()
BUILD = os.path.join(gb_params.PROJECT, "SOURCE", "build")
IMG = os.path.join(BUILD, "img")
os.makedirs(IMG, exist_ok=True)
plt.rcParams.update({"font.size": 8, "axes.grid": True, "grid.alpha": 0.3})


def circle(ax, r, c, ls, lab, cx=0, cy=0):
    t = [2 * math.pi * i / 720 for i in range(721)]
    ax.plot([cx + r * math.cos(a) for a in t], [cy + r * math.sin(a) for a in t], ls, color=c, lw=0.7, label=lab)


def tooth_fig():
    G.P.gears.spline_points_per_flank = 30
    fig, axs = plt.subplots(1, 3, figsize=(11, 4.2))
    data = [("Sun 18T", gg.sun_outline(G)[0], G.sun, False), ("Planet 27T", gg.planet_outline(G, 0)[0], G.planet, False),
            ("Ring 72T (internal)", gg.ring_former_outline(G)[0], G.ring, True)]
    for ax, (t, segs, g, internal) in zip(axs, data):
        pts = gg.to_polyline(segs, 10)
        if internal:
            ax.fill([p[0] for p in pts] + [pts[0][0]], [p[1] for p in pts] + [pts[0][1]], color="#dddddd")
            circle(ax, G.D.ring_od / 2, "k", "-", None)
            ax.set_facecolor("#9aa0aa")
        ax.plot([p[0] for p in pts] + [pts[0][0]], [p[1] for p in pts] + [pts[0][1]], "k", lw=1.0)
        circle(ax, g.rp, "tab:red", "--", "pitch")
        circle(ax, g.rb, "tab:blue", ":", "base")
        if internal:
            circle(ax, g.r_tip, "tab:green", "-.", "tip (minor)")
            circle(ax, g.r_root, "tab:purple", "-.", "root (major)")
            ax.set_xlim(g.rp - 4, g.rp + 5)
        else:
            circle(ax, g.ra, "tab:green", "-.", "tip")
            circle(ax, g.rf, "tab:purple", "-.", "root")
            ax.set_xlim(g.rp - 4, g.rp + 3)
        ax.set_ylim(-3.5, 3.5)
        ax.set_aspect("equal")
        ax.set_title(t)
        ax.legend(loc="lower left", fontsize=6)
    fig.suptitle("As-modelled tooth profiles (exact involute, CAD thinning included) - mm")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "tooth_profiles.png"), dpi=170)
    plt.close(fig)


def mesh_fig():
    G.P.gears.spline_points_per_flank = 20
    fig, ax = plt.subplots(figsize=(7.2, 7.2))
    sun = gg.to_polyline(gg.sun_outline(G)[0], 6)
    ring = gg.to_polyline(gg.ring_former_outline(G)[0], 6)
    circle(ax, G.D.ring_od / 2, "0.3", "-", None)
    ax.fill([p[0] for p in ring], [p[1] for p in ring], color="white", zorder=1)
    ax.set_facecolor("#c9ccd2")
    ax.plot([p[0] for p in ring] + [ring[0][0]], [p[1] for p in ring] + [ring[0][1]], color="0.3", lw=0.6, zorder=2)
    ax.fill([p[0] for p in sun], [p[1] for p in sun], color="#e8743b", zorder=3)
    for k in range(G.N):
        ph = gb_params.planet_phase_deg(G, k)
        th = math.radians(G.planet_angles[k])
        pl = gg.transform(gg.to_polyline(gg.planet_outline(G, 0)[0], 6), ph,
                          G.center_distance * math.cos(th), G.center_distance * math.sin(th))
        ax.fill([p[0] for p in pl], [p[1] for p in pl], color="#2f8fd8", zorder=3)
        circle(ax, G.D.pin / 2, "k", "-", None, G.center_distance * math.cos(th), G.center_distance * math.sin(th))
    circle(ax, G.center_distance, "tab:red", "--", "planet centre circle Ø45")
    ax.set_aspect("equal")
    ax.set_xlim(-42, 42)
    ax.set_ylim(-42, 42)
    ax.legend(loc="lower right", fontsize=7)
    ax.set_title("Assembled gear train at sun = 0° (3 planets, 120°, phased: tooth space towards the sun)")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "gear_train_2d.png"), dpi=160)
    plt.close(fig)


def mesh_zoom():
    G.P.gears.spline_points_per_flank = 40
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.5))
    sun = gg.to_polyline(gg.sun_outline(G)[0], 8)
    ph = gb_params.planet_phase_deg(G, 0)
    pl = gg.transform(gg.to_polyline(gg.planet_outline(G, 0)[0], 8), ph, G.center_distance, 0)
    ring = gg.to_polyline(gg.ring_former_outline(G)[0], 8)
    for ax, (xl, t) in zip(axs, (((5, 13), "Sun-planet mesh"), ((31, 40), "Planet-ring mesh"))):
        ax.plot([p[0] for p in sun], [p[1] for p in sun], color="#e8743b")
        ax.plot([p[0] for p in pl], [p[1] for p in pl], color="#2f8fd8")
        ax.plot([p[0] for p in ring], [p[1] for p in ring], color="0.3")
        ax.set_xlim(*xl)
        ax.set_ylim(-4, 4)
        ax.set_aspect("equal")
        ax.set_title(t + " (zoom, mm) - visible gap = backlash + print allowance")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "mesh_zoom.png"), dpi=170)
    plt.close(fig)


def load_fig():
    R = json.load(open(os.path.join(BUILD, "mech_calcs.json")))
    sw = R["sweep"]
    T = [s["T_motor"] for s in sw]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for k, lab in (("SF_tooth_sun_static", "sun tooth bending (static)"),
                   ("SF_tooth_sun_fatigue", "sun tooth bending (assumed fatigue)"),
                   ("SF_pin", "planet pin bending"), ("SF_shaft_xy", "output shaft torsion (XY strength)"),
                   ("SF_shaft_interlayer", "output shaft torsion (interlayer strength)")):
        ax.plot(T, [s[k] for s in sw], label=lab)
    ax.axhline(R["motor_torque_limits_at_SF"]["required_SF"], color="k", ls="--", lw=0.8, label="required SF")
    ax.set_yscale("log")
    ax.set_xlabel("Motor (sun) torque [N·m]")
    ax.set_ylabel("Safety factor (theoretical)")
    ax.legend(fontsize=6.5)
    ax.set_title("Theoretical safety factors vs motor torque (PLA, see assumptions)")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "sf_vs_torque.png"), dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    tooth_fig()
    mesh_fig()
    mesh_zoom()
    load_fig()
    print("plots done")
