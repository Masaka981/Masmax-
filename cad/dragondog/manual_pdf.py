"""DragonDog Kinematics and Walking Gaits - Programming Manual (book edition).

    python3 manual_pdf.py      -> out/DragonDog_Kinematics_Gaits_Manual.pdf

Typesetting engine: manual_book.py (LaTeX equations, boxes, syntax-coloured code). Every number in the text is
computed from kinematics.py / gait.py at build time. Other inputs (regenerate first when the code changes):
- matlab/figs/*.png and out/manual/octave_*.txt  (cd matlab; octave --eval "sim_one_leg; sim_whole_dog;
  test_dragondog_kinematics; example_01_leg_ik; example_02_jacobian; example_03_control_tick; example_04_head_tail")
- out/manual/host_test.txt, arduino_compile.txt, avr_timing.txt  (firmware/DragonDog/test, chapter 12)
- out/manual/crawl_sim.*, crawl_timeline.png (python3 crawl_check.py), crawl_still_*.png (stills of
  out/video/DragonDog_crawl_and_body_rotation.mp4, python3 animate_crawl.py)
- out/manual/still_*.png  (ffmpeg stills of out/video/DragonDog_assembly_and_maneuvers.mp4)
Requires: latex (texlive-latex-base, -recommended), dvipng, preview-latex-style, pygments, reportlab, matplotlib.
"""
import glob
import inspect
import math
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, NextPageTemplate, PageBreak, Paragraph, Spacer, Table

import crawl_check as CC
import gait as G
import kinematics as K
import manual_figs as MF
import params as P
from manual_book import C, HEX, KEY, ST, TEXT_W, Book, Writer, kw, md, toc_flowable

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAN = os.path.join(OUT, "manual")
MATLAB = os.path.join(HERE, "matlab")
FIGS = os.path.join(MATLAB, "figs")
FW = os.path.normpath(os.path.join(HERE, "..", "..", "firmware", "DragonDog"))
PDF = os.path.join(OUT, "DragonDog_Kinematics_Gaits_Manual.pdf")
REV = "K"
TITLE = "DragonDog - Kinematics and Walking Gaits - Programming Manual"

W = Writer()

# ================================================================================================ numbers from the code
L1, L2, L3 = K.L1, K.L2, K.L3
XH, YA, ZA = K.X_H, K.Y_A, K.Z_A
BETA = K.BETA
NW = G.nominal()
QW = G.WALK_T
HOME = P.HOME
MASS = G.MASS
WGT = MASS * 9.81
LIM = K.LIMITS
TW = TEXT_W - 10 * mm          # equation width inside a step
BW = TEXT_W - 16               # equation width inside a box


def r(a):
    return math.radians(a)


def f(x, n=2):
    return f"{x:.{n}f}"


def vec(v, n=1):
    return "(" + ", ".join(f"{a:.{n}f}" for a in v) + ")"


def tvec(v, n=1):
    return r"\left(" + r",\ ".join(f"{a:.{n}f}" for a in v) + r"\right)"


def leg_plane(q):
    t1, t2, t3 = (r(a) for a in q)
    u = L2 * math.sin(t2) + L3 * math.sin(t2 + t3)
    v = L2 * math.cos(t2) + L3 * math.cos(t2 + t3)
    return u, v, L1 * math.cos(t1) + v * math.sin(t1), L1 * math.sin(t1) - v * math.cos(t1)


def jq(q):
    t1, t2, t3 = (r(a) for a in q)
    u, v, _, _ = leg_plane(q)
    s1, c1, s23, c23 = math.sin(t1), math.cos(t1), math.sin(t2 + t3), math.cos(t2 + t3)
    return [[0.0, v, L3 * c23], [-L1 * s1 + v * c1, -u * s1, -L3 * s23 * s1], [L1 * c1 + v * s1, u * c1, L3 * s23 * c1]]


def det3(m):
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


def tmat(m, n=2):
    return r"\begin{pmatrix}" + r"\\".join(" & ".join(f"{a:.{n}f}" for a in row) for row in m) + r"\end{pmatrix}"


def read(path):
    return open(path, encoding="utf-8").read() if os.path.exists(path) else f"[missing {os.path.basename(path)}]"


def cpp_func(name):
    src = read(os.path.join(FW, "DragonDog", "DragonDogKinematics.h"))
    m = re.search(r"((?://[^\n]*\n)*)inline [^\n]*\b%s\(.*?\n}\n" % name, src, re.S)
    return m.group(0) if m else f"// {name} not found"


def hdr_method(sig):
    """A Controller method (two-space indent) from DragonDogKinematics.h, up to its closing brace."""
    src = read(os.path.join(FW, "DragonDog", "DragonDogKinematics.h"))
    i = src.find(sig)
    j = src.find("\n  }\n", i)
    return "\n".join(ln[2:] if ln.startswith("  ") else ln for ln in src[i - 2:j + 4].split("\n")).strip("\n")


def ino_func(sig):
    src = read(os.path.join(FW, "DragonDog", "DragonDog.ino"))
    i = src.find(sig)
    j = src.find("\n}\n", i)
    return src[i:j + 3]


# ======================================================================================================== new figures
def fig_head():
    p = os.path.join(MAN, "head_geometry.png")
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9))
    a = ax[0]
    a.axvline(K.NECK_X, color=HEX["grey"], ls="--", lw=1)
    a.text(K.NECK_X + 1, 60, "yaw axis\nx = %g" % K.NECK_X, color=HEX["grey"], fontsize=8)
    for pitch, col in ((-30, HEX["blue"]), (0, "k"), (25, HEX["red"])):
        pts = [K.head_fk(0, pitch, aa, 0, cc) for aa, cc in ((-10, 8), (0, 0), (95, -2.5), (60, 25), (0, 22))]
        xs = [q[0] for q in pts] + [pts[0][0]]
        zs = [q[2] for q in pts] + [pts[0][2]]
        a.plot(xs, zs, color=col, lw=1.6, label=f"pitch {pitch:+d} deg")
        n = K.head_fk(0, pitch, 95, 0, -2.5)
        a.plot(n[0], n[2], "o", color=col, ms=5)
    a.plot(K.PITCH_X, K.PITCH_Z, "s", color=HEX["orange"], ms=7)
    a.annotate("pitch axis\n(%g, %g)" % (K.PITCH_X, K.PITCH_Z), (K.PITCH_X, K.PITCH_Z), (100, 160),
               arrowprops=dict(arrowstyle="->", color=HEX["orange"]), color=HEX["orange"], fontsize=8)
    a.plot([60, 140], [61, 61], color=HEX["grey"], lw=3)
    a.text(62, 66, "body top", fontsize=8, color=HEX["grey"])
    a.set_aspect("equal")
    a.set_xlabel("x (mm, forward)")
    a.set_ylabel("z (mm, up)")
    a.set_title("Side view: pitch about the Y line through the pitch axis", fontsize=9)
    a.legend(fontsize=7, loc="lower right")
    a.grid(alpha=.3)
    a = ax[1]
    for yaw, col in ((-45, HEX["blue"]), (0, "k"), (20, HEX["green"]), (45, HEX["red"])):
        n = K.head_fk(yaw, 0, 95, 0, -2.5)
        q = K.head_fk(yaw, 0, 0, 0, 0)
        a.plot([K.NECK_X, q[0], n[0]], [0, q[1], n[1]], "-o", color=col, ms=4, lw=1.6, label=f"yaw {yaw:+d} deg")
    a.plot(K.NECK_X, 0, "s", color=HEX["orange"], ms=7)
    a.text(K.NECK_X - 14, -12, "yaw axis", color=HEX["orange"], fontsize=8)
    a.set_aspect("equal")
    a.set_xlabel("x (mm)")
    a.set_ylabel("y (mm, left)")
    a.set_title("Top view: yaw about +Z through x = NECK_X", fontsize=9)
    a.legend(fontsize=7, loc="lower left")
    a.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(p, dpi=200)
    plt.close(fig)
    return p


def fig_tail():
    p = os.path.join(MAN, "tail_curl.png")
    full = K.tail_cable_full()
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.6), gridspec_kw=dict(width_ratios=[1.2, 1.2, 1]))
    cm = plt.get_cmap("viridis")
    for i, fr in enumerate((0, .25, .5, .75, 1.0)):
        th, psi = K.tail_joint_angles(fr * full, 0)
        pts = K.tail_fk(th, psi)
        ax[0].plot([q[0] for q in pts], [q[2] for q in pts], "-o", ms=2.5, color=cm(i / 4),
                   label=f"d_up = {fr * full:.1f} mm")
        th, psi = K.tail_joint_angles(0, fr * full * 0.7)
        pts = K.tail_fk(th, psi)
        ax[1].plot([q[0] for q in pts], [q[1] for q in pts], "-o", ms=2.5, color=cm(i / 4),
                   label=f"d_left = {0.7 * fr * full:.1f} mm")
    for a, t, yl in ((ax[0], "Side view: up cable pulled (tip curls first)", "z (mm)"),
                     (ax[1], "Top view: left cable pulled (limit 70 %)", "y (mm)")):
        a.set_aspect("equal")
        a.grid(alpha=.3)
        a.set_title(t, fontsize=9)
        a.set_xlabel("x (mm)")
        a.set_ylabel(yl)
        a.legend(fontsize=6.5, loc="lower left")
    for fr, col in ((.25, HEX["blue"]), (.5, HEX["green"]), (.75, HEX["orange"])):
        th, _ = K.tail_joint_angles(fr * full, 0)
        ax[2].plot(range(len(th)), th, "-o", color=col, ms=3, label=f"{fr * 100:.0f} % of full")
    ax[2].axhline(K.TAIL["STOP"], color=HEX["red"], ls="--", lw=1)
    ax[2].text(0, K.TAIL["STOP"] + 0.5, "wedge stop %g deg" % K.TAIL["STOP"], color=HEX["red"], fontsize=8)
    ax[2].set_xlabel("joint k (0 = root)")
    ax[2].set_ylabel("bend (deg)")
    ax[2].set_title("Bend per joint", fontsize=9)
    ax[2].legend(fontsize=7)
    ax[2].grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(p, dpi=200)
    plt.close(fig)
    return p


def fig_states():
    p = os.path.join(MAN, "state_machine.png")
    fig, a = plt.subplots(figsize=(10, 2.8))
    a.axis("off")
    a.set_xlim(0, 10)
    a.set_ylim(-0.2, 2.8)
    boxes = {"IDLE": (0.9, 1.3, HEX["grey"]), "SWAY_IN": (3.4, 1.3, HEX["blue"]),
             "WALKING": (6.0, 1.3, HEX["green"]), "SWAY_OUT": (8.6, 1.3, HEX["orange"])}
    for k, (x, y, c) in boxes.items():
        a.add_patch(matplotlib.patches.FancyBboxPatch((x - .75, y - .32), 1.5, .64, boxstyle="round,pad=0.05",
                                                      fc=c, ec="none"))
        a.text(x, y, k, ha="center", va="center", color="white", fontsize=10, weight="bold")
    for x0, x1, txt in ((1.7, 2.6, "w s q e a d\n(stance ready)"), (4.2, 5.2, "sway gain = 1\n(after 1 s)"),
                        (6.8, 7.8, "x: v = 0, legs\nhome, cycle end")):
        a.annotate("", (x1, 1.3), (x0, 1.3), arrowprops=dict(arrowstyle="-|>", color="#37474F", lw=1.3))
        a.text((x0 + x1) / 2, 1.48, txt, ha="center", fontsize=7.6, color="#37474F")
    a.annotate("", (0.9, 0.93), (8.6, 0.93), arrowprops=dict(arrowstyle="-|>", color="#37474F", lw=1.3,
                                                              connectionstyle="arc3,rad=-0.15"))
    a.text(4.75, -0.1, "sway gain = 0 (after 1 s): stand in WALK", ha="center", fontsize=7.6, color="#37474F")
    a.text(3.4, 2.25, "clock held at 0, feet down,\nbody shifts sideways", ha="center", fontsize=7.4,
           color=HEX["blue"])
    a.text(6.0, 2.25, "gait clock runs,\nspeed ramps in 2.5 s", ha="center", fontsize=7.4, color=HEX["green"])
    a.text(0.9, 2.25, "c (crawl), i k j l u o b\n(body rotation): IDLE only", ha="center", fontsize=7.4,
           color=HEX["grey"])
    a.text(8.6, 2.25, "feet on N,\nbody returns to centre", ha="center", fontsize=7.4, color=HEX["orange"])
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


# ================================================================================================== front matter
def cover():
    W.add(NextPageTemplate("main"))
    title = ParagraphStyle("ct", fontName="DVB", fontSize=30, leading=36, textColor=colors.white)
    sub = ParagraphStyle("cs", fontName="DV", fontSize=13, leading=18, textColor=colors.HexColor("#CFD8DC"))
    band = Table([[Paragraph("DRAGONDOG", ParagraphStyle("cd", parent=sub, textColor=C["gold"], fontName="DVB",
                                                         fontSize=12))],
                  [Paragraph("Kinematics and Walking Gaits", title)],
                  [Paragraph("Programming Manual", ParagraphStyle("c2", parent=title, fontSize=22, leading=28,
                                                                  textColor=C["gold"]))],
                  [Paragraph("Derivations, worked examples, gaits, servo mapping, Arduino firmware and "
                             "MATLAB / Octave simulation of one leg and of the whole robot", sub)]],
                 colWidths=[TEXT_W], style=[("BACKGROUND", (0, 0), (-1, -1), C["navy"]),
                                            ("LEFTPADDING", (0, 0), (-1, -1), 16),
                                            ("TOPPADDING", (0, 0), (-1, 0), 18),
                                            ("BOTTOMPADDING", (0, -1), (-1, -1), 18),
                                            ("LINEBELOW", (0, -1), (-1, -1), 4, C["gold"])])
    W.add(band, Spacer(1, 7 * mm))
    hero = os.path.join(MAN, "still_walk.png")
    if os.path.exists(hero):
        iw, ih = ImageReader(hero).getSize()
        W.add(Image(hero, width=TEXT_W, height=TEXT_W * ih / iw), Spacer(1, 6 * mm))
    W.table([["Robot", "DragonDog quadruped: 12 MG996R leg servos, 2 SG90 head, 2 tail servos; body 280 x 105 mm; "
                       "2.98 kg"],
             ["Design state", f"stage 9, drawing set rev {REV}"],
             ["Code covered", "kinematics.py, gait.py (Python reference) - matlab/*.m (MATLAB, GNU Octave) - "
                              "firmware/DragonDog (Arduino C++)"],
             ["Agreement", "the three implementations agree to 5e-8 mm and 5e-9 deg (chapter 17)"],
             ["Edition", "book edition: colour-coded equations, boxed results, syntax-coloured code"],
             ["Author", "DragonDog project"]], [32, 145], header=False)


def how_to_read():
    W.add(PageBreak())
    W.add(Paragraph("How to read this book", ST["h2"]))
    W.p("Every equation the firmware uses is derived here step by step, boxed when it is a result you program, "
        "checked with a worked example whose numbers come from the real code, and then shown as code in MATLAB, C++ "
        "and Python. The symbols are coloured so that you can see at a glance what kind of quantity you are "
        "looking at:")
    W.table([["Colour", "Meaning", "Examples"],
             [f'<font color="{KEY["joint"]}"><b>blue</b></font>', "joint angles: what you command",
              r"$\ta,\ \tb,\ \tc,\ \tth,\ \thd$"],
             [f'<font color="{KEY["length"]}"><b>orange</b></font>', "fixed robot dimensions",
              r"$\La,\ \Lb,\ \Lc,\ \cL{X_H},\ \cL{Y_A}$"],
             [f'<font color="{KEY["pos"]}"><b>green</b></font>', "foot / point positions: where it is",
              r"$\pp,\ \uu,\ \vv,\ \yy,\ \zz$"],
             [f'<font color="{KEY["force"]}"><b>red</b></font>', "forces and torques", r"$\FF,\ \tauv,\ \cF{f_i}$"],
             [f'<font color="{KEY["gait"]}"><b>purple</b></font>', "gait timing",
              r"$\cG{\phi},\ \cG{T},\ \cG{\beta},\ \cG{\sigma}$"]],
            [24, 70, 83], caption="Colour key for symbols.")
    W.p("The boxes:")
    W.table([["Box", "Use"],
             [kw("Definition", "blue"), "a convention or a quantity introduced for the first time"],
             [kw("Result", "orange"), "an equation you program; all results are collected in the formula sheet, "
                                      "Appendix A"],
             [kw("Example", "green"), "a worked numeric example; the numbers are computed from the code"],
             [kw("Programming tip", "purple"), "how to write it well in firmware"],
             [kw("Caution", "red"), "a limit or a safety point"]], [40, 137])
    W.p("Code boxes are coloured by language (orange bar MATLAB, blue C++, green Python). Inside, "
        '<font name="DVMB" color="#7B1FA2">keywords</font>, '
        '<font name="DVMB" color="#0D47A1">DragonDog functions</font>, '
        '<font name="DVM" color="#1565C0">other calls</font>, '
        '<font name="DVM" color="#2E7D32">strings</font>, '
        '<font name="DVM" color="#D84315">numbers</font> and '
        '<font name="DVMI" color="#7B8A97">comments</font> '
        "are coloured. Dark boxes are the real console output of the code (MATLAB runs in GNU Octave 8.4 "
        "here; the code is plain MATLAB).")
    W.box("note", None, ["Lengths are in mm, angles in degrees at every API (radians inside the maths), time in s, "
                         "forces in N, torques in N m. Leg order everywhere: FL, FR, RL, RR (index 1..4 in MATLAB, "
                         "0..3 in C++). **PROV** marks a provisional value that must be measured on the built robot.",
                         "The MG996R is a hobby servo with gear backlash and a dead band: the equations give the "
                         "commanded angle, never the exact actual angle."])
    W.add(PageBreak(), Paragraph("Contents", ST["h2"]), toc_flowable())


# ======================================================================================================= PART I
def ch_frames():
    W.part("I", "Kinematics", "Where is the foot, which joint angles put it there, how fast and how hard the "
                              "servos must work - for the legs, the body, the head and the tail.")
    W.chapter("Frames, the leg chain and parameters",
              "the body frame, the four legs and their signs, the three joints of a leg, every robot constant "
              "and the named poses used in the rest of the book.", uses=["kinematics.py", "dragondog_params.m"])
    W.section("The body frame")
    W.box("def", "Body frame B", [
        "Origin on the body centreline at the underside of the hip stations. $\\cP{X}$ points forward (to the "
        "head), $\\cP{Y}$ to the left, $\\cP{Z}$ up. Every foot target is a point $\\pp$ in this frame.",
        "Each leg carries two signs: $s_x = +1$ for the front legs and $-1$ for the rear legs, $s_y = +1$ for the "
        "left legs and $-1$ for the right legs."])
    W.figure(MF.fig_body_frame(), 140, "Body frame B, hip origins $\\mathbf{H}$ and the WALK stance feet "
                                       "$\\mathbf{N}$ (top view).")
    W.eq(r"\mathbf{H} = \bigl(s_x \cL{X_H},\ s_y \cL{Y_A},\ \cL{Z_A}\bigr) = (\pm %g,\ \pm %g,\ %g)\ \mathrm{mm}"
         % (XH, YA, ZA), label="H")
    W.p("$\\mathbf{H}$ is the hip origin: where the abduction axis (along X) meets the hip-pitch plane of the leg.")
    W.section("The leg chain")
    W.p("Every leg is the same three-joint chain (front and rear legs are shifted along X, not mirrored, so all "
        "knees point backward):")
    W.table([["Joint", "Axis", "Zero", "Positive"],
             [r"$\ta$ abduction", "body X", "leg plane vertical", "foot moves outward (both sides)"],
             [r"$\tb$ hip pitch", "leg Y", "thigh straight down", "thigh swings backward"],
             [r"$\tc$ knee", "leg Y", "shank in line with thigh", "never: always flexed, $\\tc<0$"]],
            [32, 25, 45, 75], caption="The three joints of a leg (all MG996R).")
    W.figure(MF.fig_leg_planes(), 165, "Leg-plane coordinates: side view $(\\uu, \\vv)$ and front view "
                                       "$(\\yy, \\zz)$.")
    W.box("def", "Leg-plane coordinates", [
        "$\\uu$ = distance of the foot **behind** the hip-pitch axis, $\\vv$ = distance **below** it, both measured "
        "in the plane of thigh and shank. $\\yy$ = lateral distance **outward** from $\\mathbf{H}$, $\\zz$ = height "
        "above $\\mathbf{H}$. These four numbers make the derivations identical for all four legs; only the final "
        "step into the body frame uses the signs."])
    W.section("Parameters")
    W.table([["Symbol", "Value", "Meaning"],
             [r"$\La$", f"{L1} mm", "abduction offset: abduction axis to the hip-pitch plane"],
             [r"$\Lb$", f"{L2} mm", "thigh: hip pitch to knee"],
             [r"$\Lc$", f"{L3} mm (PROV)", "shank: knee to the foot-sphere centre"],
             [r"$\cL{X_H},\ \cL{Y_A},\ \cL{Z_A}$", f"{XH:g}, {YA:g}, {ZA:g} mm", "hip origin, equation " + W.ref("H")],
             [r"$\cL{\beta}$", f"{BETA:g} deg", "knee parallelogram crank offset"],
             [r"$\ta$ limits", f"{LIM['theta1'][0]:g} .. {LIM['theta1'][1]:g} deg", "CAD collision sweep"],
             [r"$\tb$ limits", f"{LIM['theta2'][0]:g} .. {LIM['theta2'][1]:g} deg", "CAD collision sweep"],
             [r"$\tc$ limits", f"{LIM['theta3'][0]:g} .. {LIM['theta3'][1]:g} deg", "CAD sweep, parallelogram"],
             ["mass $m$", f"{MASS} kg, $W$ = {WGT:.2f} N", "mass budget; centre of mass at (0, 0) PROV"],
             ["MG996R", f"stall {G.STALL[0]} / {G.STALL[1]} N m, {G.SPEED[0]:g} / {G.SPEED[1]:g} deg/s",
              "at 4.8 / 6.0 V (datasheet)"]], [38, 50, 89], caption="Robot constants.")
    W.section("Named poses")
    rows = [["Pose", "$\\ta,\\ \\tb,\\ \\tc$ (deg)", "FL foot $\\pp$ (mm)", "Use"]]
    for name, q, use in (("HOME", HOME, "assembly and power-on reference"),
                         ("STAND", G.STAND_T, "tall stand (do not walk in it, chapter 9)"),
                         ("LOW-LOAD", G.LOW_LOAD_T, "low crouch, lowest standing torque"),
                         ("WALK", QW, "walking stance: nominal foot of every gait")):
        rows.append([kw(name, "navy"), vec(q), vec(K.fk("FL", *q)), use])
    W.table(rows, [22, 40, 42, 73], caption="Named poses.")
    W.box("def", "WALK stance", [
        "Each foot $20$ mm outboard of the abduction axis and $155$ mm below the hip axis, under the hip-pitch "
        f"axis: $\\mathbf{{N}} = (\\pm {XH:g},\\ \\pm {YA + G.WALK_Y_OUT:g},\\ {ZA - G.WALK_DEPTH:g})$ mm. "
        "Chosen by a stance sweep in `gait.py` because it gives the lowest servo torque while walking (chapter 9)."])


def ch_fk():
    W.chapter("Forward kinematics",
              "given the three joint angles, compute the foot position - first in the leg plane, then with the "
              "abduction rotation, then in the body frame; the same result follows from a chain of homogeneous "
              "transforms.", uses=["fk()", "fk_leg()", "dragondog_fk.m"])
    W.section("Step by step")
    W.steps([
        ("The thigh and shank in their plane.",
         ["The thigh makes the angle $\\tb$ with the downward vertical, the shank makes $\\tb+\\tc$. Adding the "
          "two link vectors:",
          W.eq_flow(r"\uu = \Lb\sin\tb + \Lc\sin(\tb+\tc),\qquad \vv = \Lb\cos\tb + \Lc\cos(\tb+\tc)",
                    label="uv", width=TW)]),
        ("The abduction rotation.",
         ["Before abduction the foot is $\\La$ outward and $\\vv$ below $\\mathbf{H}$: the front-view point "
          "$(\\La, -\\vv)$. Abduction turns it by $\\ta$ about X:",
          W.eq_flow(r"\begin{pmatrix}\yy\\ \zz\end{pmatrix} = \begin{pmatrix}\cos\ta & -\sin\ta\\ \sin\ta & "
                    r"\cos\ta\end{pmatrix}\begin{pmatrix}\La\\ -\vv\end{pmatrix}\ \Longrightarrow\ "
                    r"\yy = \La\cos\ta + \vv\sin\ta,\quad \zz = \La\sin\ta - \vv\cos\ta", label="yz", width=TW)]),
        ("Into the body frame.",
         ["Backward is $-X$ on every leg; outward is $+Y$ on the left and $-Y$ on the right:",
          W.eq_flow(r"\pp = \mathbf{H} + \mathrm{diag}(-1,\ s_y,\ 1)\,(\uu,\ \yy,\ \zz)^{T}", label="body",
                    width=TW)])])
    W.result("Forward kinematics of one leg", [
        r"\res{\pp = \begin{pmatrix} s_x\cL{X_H} - \Lb\sin\tb - \Lc\sin(\tb+\tc)\\ s_y\bigl[\cL{Y_A} + \La\cos\ta "
        r"+ \vv\sin\ta\bigr]\\ \cL{Z_A} + \La\sin\ta - \vv\cos\ta\end{pmatrix},\quad \vv = \Lb\cos\tb + "
        r"\Lc\cos(\tb+\tc)}"], label="fk")
    W.section("The same result as a transform chain")
    W.p("Robotics texts write the chain as a product of 4x4 homogeneous transforms. With $R_x$ a rotation about "
        "the body X axis and $R_y^{-}$ a rotation about $-Y$ (so that a positive angle swings the link backward):")
    W.eq(r"T_{\mathrm{foot}} = \underbrace{\mathrm{Tr}(\mathbf{H})\,M}_{\text{hip, mirror}}\ "
         r"\underbrace{R_x(\ta)\,\mathrm{Tr}(0,\La,0)}_{\text{abduction link}}\ "
         r"\underbrace{R_y^{-}(\tb)\,\mathrm{Tr}(0,0,-\Lb)}_{\text{thigh}}\ "
         r"\underbrace{R_y^{-}(\tc)\,\mathrm{Tr}(0,0,-\Lc)}_{\text{shank}}\ M", label="chain")
    W.eq(r"R_x(\alpha) = \begin{pmatrix}1&0&0&0\\0&\cos\alpha&-\sin\alpha&0\\0&\sin\alpha&\cos\alpha&0\\0&0&0&1"
         r"\end{pmatrix},\quad R_y^{-}(\alpha) = \begin{pmatrix}\cos\alpha&0&-\sin\alpha&0\\0&1&0&0\\\sin\alpha&0&"
         r"\cos\alpha&0\\0&0&0&1\end{pmatrix},\quad M = \mathrm{diag}(-1,\ s_y,\ 1,\ 1)", number=False)
    W.p("Multiplying out, the translation column of $T_{\\mathrm{foot}}$ is exactly " + W.ref("fk") + ". The "
        "intermediate products are the joint frames that `dragondog_fk.m` returns for drawing the robot "
        "(conjugating by the mirror $M$ keeps the frames right-handed on the right-hand legs).")
    u, v, y, z = leg_plane(HOME)
    p = K.fk("FL", *HOME)
    W.box("example", "FL at HOME", [
        "HOME is $(\\ta, \\tb, \\tc) = (0^\\circ, 40^\\circ, -80^\\circ)$; FL has $s_x = s_y = +1$.",
        W.eq_flow(r"\begin{aligned}\uu &= 75\sin 40^\circ + 80\sin(-40^\circ) = %s\ \mathrm{mm} & \vv &= 75\cos "
                  r"40^\circ + 80\cos(-40^\circ) = %s\ \mathrm{mm}\\ \yy &= 86.4\cos 0^\circ + \vv\sin 0^\circ = "
                  r"%s\ \mathrm{mm} & \zz &= 86.4\sin 0^\circ - \vv\cos 0^\circ = %s\ \mathrm{mm}\\ \pp &= "
                  r"(132 - \uu,\ 33 + \yy,\ 20 + \zz) = %s\ \mathrm{mm}\end{aligned}"
                  % (f(u), f(v), f(y), f(z), tvec(p)), number=False, width=BW),
        "This is the foot-sphere centre of the CAD assembly DD-HOME (135.2, 119.4, -98.7) to 0.0001 mm."])
    W.section("Code: the same function in three languages")
    W.code(read(os.path.join(MATLAB, "dragondog_fk.m")), "matlab", "dragondog_fk.m",
           run=">> p = dragondog_fk(1, [0 40 -80])")
    W.code(cpp_func("fk"), "cpp", "DragonDogKinematics.h", run="dd::fk(0, q)")
    W.code(inspect.getsource(K.fk_leg) + "\n\n" + inspect.getsource(K.fk), "python", "kinematics.py",
           run="K.fk('FL', 0, 40, -80)")


def ch_ik():
    W.chapter("Inverse kinematics",
              "the question the gait asks fifty times a second: which joint angles put the foot on a target "
              "point? A closed-form solution in three steps, the choice of branch, reachability, and a fully "
              "worked example.", uses=["ik()", "ik_leg()", "dragondog_ik.m"])
    W.section("Setting up")
    W.p("Invert " + W.ref("body") + " for the leg with signs $(s_x, s_y)$: the target in leg coordinates is")
    W.eq(r"\uu = -(p_x - s_x\cL{X_H}),\qquad \yy = s_y\,(p_y - s_y\cL{Y_A}),\qquad \zz = p_z - \cL{Z_A}",
         label="ik0")
    W.p("Three unknowns, three equations " + W.ref("uv") + "-" + W.ref("yz") + ". The trick is that abduction acts "
        "only on $(\\yy, \\zz)$, and the hip and knee act only on $(\\uu, \\vv)$: solve $\\ta$ first, which gives "
        "$\\vv$, then the planar two-link problem.")
    W.section("Solution")
    W.steps([
        ("Abduction - rotation keeps lengths.",
         ["$(\\yy,\\zz)$ is $(\\La, -\\vv)$ rotated by $\\ta$. Lengths are equal and angles add:",
          W.eq_flow(r"\yy^2+\zz^2 = \cL{L_1^2} + \vv^2\ \Rightarrow\ \vv = \sqrt{\yy^2+\zz^2-\cL{L_1^2}}"
                    r"\qquad \atantwo(\zz,\yy) = \ta + \atantwo(-\vv,\La)", width=TW, number=False)]),
        ("Knee - law of cosines.",
         ["Square and add the two equations " + W.ref("uv") + ": the cross terms give "
          "$\\cos\\tb\\cos(\\tb+\\tc)+\\sin\\tb\\sin(\\tb+\\tc) = \\cos\\tc$, so",
          W.eq_flow(r"\uu^2+\vv^2 = \cL{L_2^2} + \cL{L_3^2} + 2\Lb\Lc\cos\tc", width=TW, number=False)]),
        ("Hip - a rotated vector.",
         ["Expanding $\\sin(\\tb+\\tc)$ and $\\cos(\\tb+\\tc)$ in " + W.ref("uv") + " shows that $(\\uu,\\vv)$ is "
          "the fixed vector $(\\Lc\\sin\\tc,\\ \\Lb + \\Lc\\cos\\tc)$ rotated by $\\tb$:",
          W.eq_flow(r"\begin{pmatrix}\uu\\ \vv\end{pmatrix} = \begin{pmatrix}\cos\tb & \sin\tb\\ -\sin\tb & "
                    r"\cos\tb\end{pmatrix}\begin{pmatrix}\Lc\sin\tc\\ \Lb+\Lc\cos\tc\end{pmatrix}"
                    r"\ \Rightarrow\ \atantwo(\uu,\vv) = \tb + \atantwo(\Lc\sin\tc,\ \Lb+\Lc\cos\tc)",
                    width=TW, number=False)])])
    W.result("Inverse kinematics of one leg", [
        r"\res{\vv = \sqrt{\yy^2+\zz^2-\cL{L_1^2}},\qquad \ta = \atantwo(\zz,\ \yy) - \atantwo(-\vv,\ \La)}",
        r"\res{c_3 = \frac{\uu^2+\vv^2-\cL{L_2^2}-\cL{L_3^2}}{2\Lb\Lc},\qquad \tc = -\arccos c_3}",
        r"\res{\tb = \atantwo(\uu,\ \vv) - \atantwo\bigl(\Lc\sin\tc,\ \Lb+\Lc\cos\tc\bigr)}"],
        label=["ik1", "ik3", "ik2"], text="Order of evaluation: (1) $\\vv$ and $\\ta$, (2) $\\tc$, (3) $\\tb$. "
                                          "Wrap $\\ta$ to $(-180^\\circ, 180^\\circ]$.")
    W.section("Branches and reachability")
    W.p("The equations have four solutions: $\\pm\\vv$ (foot below or above the hip axis) times $\\pm\\arccos$ "
        "(knee backward or forward). The DragonDog always uses $\\vv > 0$ and $\\tc < 0$, the knee-backward "
        "branch. The target is reachable only if")
    W.eq(r"\yy^2 + \zz^2 \ge \cL{L_1^2}\qquad\text{and}\qquad |c_3| \le 1 \iff |\Lb-\Lc| \le "
         r"\sqrt{\uu^2+\vv^2} \le \Lb+\Lc = %g\ \mathrm{mm}" % (L2 + L3), label="reach")
    W.p("and then all three joint limits must hold. The firmware clamps to the limits (`clampJoints()`) and keeps "
        "the last command for a leg whose target is unreachable.")
    W.box("tip", None, ["Always check the result with forward kinematics while developing: "
                        "$|\\mathrm{FK}(\\mathrm{IK}(\\pp)) - \\pp|$ must be below $10^{-9}$ mm in double and "
                        "$10^{-4}$ mm in float. Every port in this book is tested that way (chapter 17)."])
    p = NW["FL"]
    u, y, z = -(p[0] - XH) + 0.0, (p[1] - YA), p[2] - ZA
    u = 0.0 if abs(u) < 1e-9 else u
    v = math.sqrt(y * y + z * z - L1 * L1)
    t1 = math.degrees(math.atan2(z, y) - math.atan2(-v, L1))
    c3 = (u * u + v * v - L2 * L2 - L3 * L3) / (2 * L2 * L3)
    t3 = -math.degrees(math.acos(c3))
    t2 = math.degrees(math.atan2(u, v) - math.atan2(L3 * math.sin(r(t3)), L2 + L3 * math.cos(r(t3))))
    err = max(abs(a - b) for a, b in zip(K.fk("FL", t1, t2, t3), p))
    W.box("example", "FL at its WALK stance foot", [
        "Target $\\pp = %s$ mm, leg FL ($s_x = s_y = +1$)." % tvec(p),
        W.eq_flow(r"\begin{aligned}(\uu,\ \yy,\ \zz) &= \bigl(-(132-132),\ 53-33,\ -135-20\bigr) = (%s,\ %s,\ %s)"
                  r"\ \mathrm{mm}\\ \vv &= \sqrt{%s^2+(%s)^2-86.4^2} = %s\ \mathrm{mm}\\ \ta &= \atantwo(%s,\ %s)"
                  r" - \atantwo(-%s,\ 86.4) = %s^\circ\\ c_3 &= \frac{%s^2+%s^2-75^2-80^2}{2\cdot 75\cdot 80} = "
                  r"%s\ \Rightarrow\ \tc = -\arccos(%s) = %s^\circ\\ \tb &= \atantwo(%s,\ %s) - \atantwo(80\sin\tc,"
                  r"\ 75+80\cos\tc) = %s^\circ\end{aligned}"
                  % (f(u), f(y), f(z), f(y), f(z), f(v, 3), f(z), f(y), f(v), f(t1, 3), f(u), f(v), f(c3, 5),
                     f(c3, 5), f(t3, 3), f(u), f(v), f(t2, 3)), number=False, width=BW),
        "Check: $|\\mathrm{FK}(\\ta,\\tb,\\tc) - \\pp| = %.1e$ mm. All three angles are inside their limits." % err])
    try:
        K.ik("FL", 132.0, 53.0, -300.0)
        msg = "reachable"
    except ValueError as e:
        msg = str(e)
    reach = math.sqrt(20 ** 2 + 320 ** 2 - L1 ** 2)
    W.box("example", "A target out of reach", [
        "Ask FL for $\\pp = (132, 53, -300)$ mm: $\\vv = %.1f$ mm and $\\uu = 0$, so $\\sqrt{\\uu^2+\\vv^2} = "
        "%.1f$ mm $> \\Lb+\\Lc = 155$ mm and $|c_3| > 1$. The Python reference raises `ValueError` (\"%s\"); "
        "`dragondog_ik.m` returns `ok = false`; the C++ `ik()` returns `false` and the firmware keeps the last "
        "command." % (reach, reach, msg)])
    W.section("Code")
    W.code(read(os.path.join(MATLAB, "dragondog_ik.m")), "matlab", "dragondog_ik.m",
           run=">> [q, ok] = dragondog_ik(1, [132 53 -135])")
    W.code(cpp_func("ik"), "cpp", "DragonDogKinematics.h", run="dd::ik(0, p, q)")
    W.code(inspect.getsource(K.ik_leg) + "\n\n" + inspect.getsource(K.ik), "python", "kinematics.py")


def ch_jac():
    W.chapter("Velocity kinematics and singular poses",
              "how joint speeds map to foot speed (the Jacobian), when that map breaks down (singularities), and "
              "how fast the servos must turn for a given foot velocity.",
              uses=["jacobian_body()", "dragondog_jacobian.m"])
    W.section("Derivation of the Jacobian")
    W.p("Differentiate " + W.ref("uv") + "-" + W.ref("yz") + " with respect to each joint angle. Short names: "
        "$s_1 = \\sin\\ta$, $c_{23} = \\cos(\\tb+\\tc)$ and so on. Two facts make it quick: $\\uu, \\vv$ do not "
        "depend on $\\ta$, and")
    W.eq(r"\frac{\partial \vv}{\partial\tb} = -\Lb s_2 - \Lc s_{23} = -\uu,\qquad \frac{\partial \vv}{\partial\tc} "
         r"= -\Lc s_{23},\qquad \frac{\partial \uu}{\partial\tb} = \vv,\qquad \frac{\partial \uu}{\partial\tc} = "
         r"\Lc c_{23}", number=False)
    W.eq(r"\begin{aligned}\frac{\partial\yy}{\partial\ta} &= -\La s_1 + \vv c_1, & \frac{\partial\yy}{\partial\tb} "
         r"&= s_1\frac{\partial\vv}{\partial\tb} = -\uu s_1, & \frac{\partial\yy}{\partial\tc} &= -\Lc s_{23}s_1\\ "
         r"\frac{\partial\zz}{\partial\ta} &= \La c_1 + \vv s_1, & \frac{\partial\zz}{\partial\tb} &= "
         r"-c_1\frac{\partial\vv}{\partial\tb} = \uu c_1, & \frac{\partial\zz}{\partial\tc} &= \Lc s_{23}c_1"
         r"\end{aligned}", number=False)
    W.result("Jacobian of one leg (leg plane and body frame)", [
        r"\res{J_q = \frac{\partial(\uu,\yy,\zz)}{\partial(\ta,\tb,\tc)} = \begin{pmatrix}0 & \vv & \Lc c_{23}\\ "
        r"-\La s_1+\vv c_1 & -\uu s_1 & -\Lc s_{23}s_1\\ \La c_1+\vv s_1 & \uu c_1 & \Lc s_{23}c_1\end{pmatrix},"
        r"\qquad J_B = \mathrm{diag}(-1,\ s_y,\ 1)\,J_q}",
        r"\res{\pd = J_B\,\thd\qquad\Longleftrightarrow\qquad \thd = J_B^{-1}\,\pd}"], label=["jac", "vel"],
        text="Units: $J$ in mm/rad, so $\\thd$ comes out in rad/s.")
    W.section("The determinant, by hand")
    W.p("Expand along the first row, and write $A = -\\La s_1 + \\vv c_1$, $B = \\La c_1 + \\vv s_1$:")
    W.steps([
        ("Cofactor expansion.", W.eq_flow(
            r"\det J_q = -\vv\bigl(A\,\Lc s_{23}c_1 + \Lc s_{23}s_1 B\bigr) + \Lc c_{23}\bigl(A\,\uu c_1 + \uu s_1 B"
            r"\bigr) = \Lc\,(A c_1 + B s_1)\,(\uu c_{23} - \vv s_{23})", number=False, width=TW)),
        ("The abduction terms collapse.", W.eq_flow(
            r"A c_1 + B s_1 = -\La s_1c_1 + \vv c_1^2 + \La c_1s_1 + \vv s_1^2 = \vv", number=False, width=TW)),
        ("The planar terms collapse.", W.eq_flow(
            r"\uu c_{23} - \vv s_{23} = \Lb(s_2c_{23} - c_2s_{23}) = \Lb\sin(\tb - \tb - \tc) = -\Lb\sin\tc",
            number=False, width=TW))])
    W.result("Determinant", r"\res{\det J_q = -\Lb\Lc\,\vv\,\sin\tc}", label="det")
    J = jq(QW)
    dn, dfm = det3(J), -L2 * L3 * leg_plane(QW)[1] * math.sin(r(QW[2]))
    W.p("Check at the WALK stance: cofactor expansion of the numeric matrix gives $%.1f$ mm$^3$, the formula "
        "$%.1f$ mm$^3$. The leg is **singular** (it cannot move the foot in some direction, and nearby targets need "
        "huge joint speeds) exactly when" % (dn, dfm))
    W.bullets(["$\\sin\\tc = 0$: knee straight. Excluded by the knee limit $\\tc \\le -20^\\circ$; keep "
               "$|\\tc| \\ge 30^\\circ$ in gaits so the Jacobian stays well conditioned.",
               "$\\vv = 0$: foot level with the hip-pitch axis. Never happens below the body."])
    JB = G.jacobian_body("FL", QW)
    W.box("example", "Jacobian of FL at the WALK stance", [
        W.eq_flow(r"J_B = %s\ \tfrac{\mathrm{mm}}{\mathrm{rad}} = %s\ \tfrac{\mathrm{mm}}{\mathrm{deg}}" % (
            tmat(JB, 1), tmat([[a * math.pi / 180 for a in row] for row in JB], 3)), number=False, width=BW),
        "Column 3 says: one degree of knee rotation moves the foot by %.2f mm. This is also how far the foot "
        "sags per degree of gear backlash in the knee." % math.sqrt(sum((JB[i][2] * math.pi / 180) ** 2
                                                                        for i in range(3)))])
    W.section("Joint speeds for a foot velocity")
    W.box("example", "stance stroke at 30 mm/s (MATLAB example 2)", [
        "In the stance phase the foot moves backward under the body at the walking speed. Solving "
        "$J_B\\thd = (-30, 0, 0)$ mm/s at the WALK stance gives $\\thd = (0.0,\\ 13.2,\\ 0.0)$ deg/s.",
        "Only the hip turns, because the WALK foot is directly under the hip-pitch axis ($\\uu = 0$). The swing "
        "phase is five times faster than the stance (1/6 of the cycle instead of 5/6) and adds the lift: the gait "
        "check in chapter 9 finds peak joint speeds near 250 deg/s, below the MG996R's 353 deg/s at 4.8 V."])
    W.code(read(os.path.join(MATLAB, "dragondog_jacobian.m")), "matlab", "dragondog_jacobian.m")


def ch_statics():
    W.chapter("Statics: foot forces, joint torques, stability",
              "how the weight of the robot spreads over the feet, what torque each servo must give to hold it, and "
              "how far the robot is from tipping over.",
              uses=["foot_forces()", "joint_torque()", "support_margin()", "dragondog_foot_forces.m"])
    W.section("Joint torques from foot forces: virtual work")
    W.p("Let the foot push on the ground with force $\\FF$ (the ground pushes back with $-\\FF$). A small joint "
        "motion $\\delta\\tth$ moves the foot by $\\delta\\pp = J_B\\,\\delta\\tth$. The work done by the servos must "
        "equal the work done on the ground:")
    W.eq(r"\tauv^{T}\delta\tth = \FF^{T}\delta\pp = \FF^{T}J_B\,\delta\tth\quad\text{for every }\delta\tth",
         number=False)
    W.result("Static joint torques", r"\res{\tauv = J_B^{T}\,\FF\ /\ 1000\quad[\mathrm{N\,m}],\qquad \FF = (0,\ 0,\ "
                                     r"-\cF{f_z})\ \mathrm{N}}", label="tau",
             text="Divide by 1000 because $J$ is in mm/rad.")
    tq, ff = G.standing_torques()
    W.table([["Leg", "$\\cF{f_z}$ (N)", "$\\tauv$ (N m)", "% of 6 V stall"]] +
            [[lg, f(ff[lg]), vec(tq[lg], 3), " / ".join(f"{100 * abs(a) / G.STALL[1]:.0f}" for a in tq[lg])]
             for lg in G.LEGS], [20, 25, 70, 45], caption="Standing still in WALK, load shared by four feet.")
    W.section("How the weight spreads over the feet")
    W.p("With the centre of mass projecting to $\\mathbf{c} = (c_x, c_y)$, statics gives three equations for the "
        "vertical foot forces: they carry the weight, and the moments about X and Y balance:")
    W.eq(r"\sum_i \cF{f_i} = W,\qquad \sum_i \cF{f_i}\,x_i = W c_x,\qquad \sum_i \cF{f_i}\,y_i = W c_y", label="ff")
    W.p("With three feet on the ground this is a 3x3 linear system with one solution (Cramer's rule, "
        "`_solve3()`). With four feet it is under-determined - the real split depends on how stiff the legs and "
        "the calibration are - and the minimum-norm solution is used:")
    W.result("Foot forces", [r"\res{A = \begin{pmatrix}1&1&1&1\\x_1&x_2&x_3&x_4\\y_1&y_2&y_3&y_4\end{pmatrix},\quad "
                             r"\mathbf{b} = W\begin{pmatrix}1\\c_x\\c_y\end{pmatrix},\quad \cF{\mathbf{f}} = "
                             r"A^{T}(AA^{T})^{-1}\mathbf{b}}"], label="ffsol",
             text="Three feet: $A$ is 3x3 and $\\cF{\\mathbf{f}} = A^{-1}\\mathbf{b}$.")
    fp = G.feet(0.25)
    fr = G.foot_forces({lg: fp[lg] for lg in fp}, {"RL"})
    top = sorted(fr, key=lambda k: -fr[k])[:2]
    W.box("example", "the real load share while a leg swings", [
        "Forward creep at $t = 0.25$ s: RL is in the air and the body is swayed 24 mm to the right. The feet "
        "carry " + ", ".join(f"{lg} {fr.get(lg, 0.0):.2f} N" for lg in G.LEGS)
        + f" (sum {sum(fr.values()):.2f} N = W).",
        f"The diagonal pair {top[0]} + {top[1]} carries {100 * (fr[top[0]] + fr[top[1]]) / sum(fr.values()):.0f} "
        "% of the weight - close to $W/2$ each, not $W/3$. This is why walking needs much more servo torque than "
        "a naive $W/3$-per-foot estimate (the stage 9 mass budget was corrected for this)."])
    W.section("Stability margin")
    W.box("def", "Support polygon and stability margin", [
        "The **support polygon** is the convex hull of the feet on the ground, in the order FL, FR, RR, RL. The "
        "robot is statically stable when the projection of the centre of mass lies inside it. The **margin** $m$ "
        "is the distance from the centre of mass to the nearest polygon edge, positive inside:",
        W.eq_flow(r"m = \min_{\text{edges }(\mathbf{a},\mathbf{b})}\ \frac{(\mathbf{b}-\mathbf{a})\times"
                  r"(\mathbf{c}-\mathbf{a})}{|\mathbf{b}-\mathbf{a}|}", label="margin", width=BW)])
    W.figure(MF.fig_support(), 115, "Support triangle while FL swings and the margin to the nearest edge.")
    W.code(read(os.path.join(MATLAB, "dragondog_foot_forces.m")), "matlab", "dragondog_foot_forces.m")
    W.code(read(os.path.join(MATLAB, "dragondog_support_margin.m")), "matlab", "dragondog_support_margin.m")


def ch_pose():
    W.chapter("Body pose with the feet planted",
              "tilt, turn and lift the body while all four feet stay where they are: one rotation, one "
              "translation and four IK calls.", uses=["ik()", "animate.py"])
    W.section("Derivation")
    W.p("Let the planted feet be fixed world points $\\pp_W$. The body pose is a translation $\\mathbf{o}$ and a "
        "rotation $R$ built from yaw $\\psi$ (nose left +), pitch $\\vartheta$ (nose up +) and roll $\\varphi$ "
        "(left side up +). A world point seen from the body is the inverse transform:")
    W.result("Body pose", [r"\res{R = R_z(\psi)\,R_y(-\vartheta)\,R_x(\varphi),\qquad \pp_B = R^{T}\bigl(\pp_W - "
                           r"\mathbf{o}\bigr),\qquad \tth_{\mathrm{leg}} = \mathrm{IK}_{\mathrm{leg}}(\pp_B)}"],
             label="pose")
    W.p("$R_y(-\\vartheta)$ has the minus sign because a positive rotation about $+Y$ would lower the nose. For "
        "small angles, pitching the nose up by $\\vartheta$ lowers the front feet relative to the body by about "
        "$\\cL{X_H}\\vartheta$ = %.1f mm per degree, and raises the rear feet by the same." % (XH * math.pi / 180))

    def rot(roll, pitch, yaw):
        a, b, c = r(roll), r(-pitch), r(yaw)
        Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
        return Rz @ Ry @ Rx
    rows = [["Pose", "FL $\\tth$ (deg)", "RR $\\tth$ (deg)", "limits"]]
    for name, (dz, ro, pi, ya) in (("level", (0, 0, 0, 0)), ("height +15 mm", (15, 0, 0, 0)),
                                    ("height -20 mm", (-20, 0, 0, 0)), ("pitch +8 deg (nose up)", (0, 0, 8, 0)),
                                    ("roll +8 deg", (0, 8, 0, 0)), ("yaw +10 deg", (0, 0, 0, 10))):
        R = rot(ro, pi, ya)
        q = {lg: K.ik(lg, *(R.T @ (np.array(NW[lg]) - np.array([0, 0, dz])))) for lg in ("FL", "RR")}
        ok = all(K.within_limits(v) for v in q.values())
        rows.append([name, vec(q["FL"]), vec(q["RR"]), kw("ok", "green") if ok else kw("OUT", "red")])
    W.table(rows, [48, 47, 47, 35], caption="Worked poses from the WALK stance (kinematics.py).")
    W.box("tip", None, ["Change the pose slowly (the video uses one 3 s sine cycle per axis): all four legs move "
                        "under load at the same time. Ramp each angle with a rate limit, exactly like the walking "
                        "speed ramp in the firmware."])
    W.code("""% body pose -> joint angles of all four legs (feet planted at the WALK stance)
P     = dragondog_params();
pw    = dragondog_walk_feet(P);          % world feet = initial body-frame feet
o     = [0 0 0];                         % body translation (mm)
roll  = 0;  pitch = 8;  yaw = 0;          % deg: nose up 8
Rx = [1 0 0; 0 cosd(roll) -sind(roll); 0 sind(roll) cosd(roll)];
Ry = [cosd(-pitch) 0 sind(-pitch); 0 1 0; -sind(-pitch) 0 cosd(-pitch)];
Rz = [cosd(yaw) -sind(yaw) 0; sind(yaw) cosd(yaw) 0; 0 0 1];
R  = Rz * Ry * Rx;
for leg = 1:4
    pb      = (R' * (pw(leg, :) - o)')';  % world -> body
    [q, ok] = dragondog_ik(leg, pb, P);
    fprintf('leg %d: %6.2f %6.2f %7.2f   ok %d\\n', leg, q, ok);
end""", "matlab", "body pose (snippet)")


def ch_head():
    W.chapter("Head kinematics",
              "the two-servo head: where a point of the head is for a given yaw and pitch (FK), and which yaw and "
              "pitch point the snout at a target (look-at IK).",
              uses=["head_fk()", "head_look_at()", "head_to_servo()", "dragondog_head_fk.m"])
    W.section("Geometry")
    W.box("def", "Head joints", [
        "**Yaw** $\\psi_h$ (SG90): about $+Z$ through the vertical line $x = \\cL{X_N} = %g$ mm, nose left "
        "positive. **Pitch** $\\vartheta_h$ (SG90): about the $Y$ line through $(\\cL{X_P}, \\cL{Z_P}) = (%g, %g)$ "
        "mm, nose up positive. A head point is given in head coordinates $(a, b, c)$: forward, left and up from "
        "the pitch axis. The snout tip is $(95, 0, -2.5)$ mm." % (K.NECK_X, K.PITCH_X, K.PITCH_Z),
        "Limits (CAD sweep): yaw $%g..%g^\\circ$, pitch $%g..%g^\\circ$." % (*K.HEAD_LIMITS["yaw"],
                                                                         *K.HEAD_LIMITS["pitch"])])
    W.figure(fig_head(), 170, "Head geometry: pitch in the side view, yaw in the top view.")
    W.section("Forward kinematics")
    W.p("Pitch first (it rides on the yaw yoke), then yaw about the neck line:")
    W.eq(r"\pp = \mathrm{Tr}(\cL{X_N},0,0)\,R_z(\psi_h)\,\mathrm{Tr}(-\cL{X_N},0,0)\Bigl[\begin{pmatrix}\cL{X_P}"
         r"\\0\\ \cL{Z_P}\end{pmatrix} + R_y(-\vartheta_h)\begin{pmatrix}a\\b\\c\end{pmatrix}\Bigr]", number=False)
    W.result("Head forward kinematics", [
        r"\res{\begin{aligned}x' &= \cL{X_P} + a\cos\vartheta_h - c\sin\vartheta_h, & p_z &= \cL{Z_P} + a\sin"
        r"\vartheta_h + c\cos\vartheta_h\\ p_x &= \cL{X_N} + (x'-\cL{X_N})\cos\psi_h - b\sin\psi_h, & p_y &= "
        r"(x'-\cL{X_N})\sin\psi_h + b\cos\psi_h\end{aligned}}"], label="headfk")
    n0 = K.head_fk(0, 0, 95, 0, -2.5)
    n1 = K.head_fk(20, -10, 95, 0, -2.5)
    xp = 164 + 95 * math.cos(r(-10)) + 2.5 * math.sin(r(-10))
    W.box("example", "snout tip", [
        "Straight ahead: $\\pp = %s$ mm. At yaw $20^\\circ$, pitch $-10^\\circ$:" % tvec(n0),
        W.eq_flow(r"\begin{aligned}x' &= 164 + 95\cos(-10^\circ) + 2.5\sin(-10^\circ) = %s, & p_z &= 136 + 95\sin"
                  r"(-10^\circ) - 2.5\cos(-10^\circ) = %s\\ p_x &= 150 + %s\cos 20^\circ = %s, & p_y &= %s\sin "
                  r"20^\circ = %s\ \mathrm{mm}\end{aligned}" % (f(xp), f(n1[2]), f(xp - 150), f(n1[0]), f(xp - 150),
                                                                  f(n1[1])), number=False, width=BW),
        "MATLAB and Python agree: (250.66, 36.64, 117.04) mm."])
    W.section("Look-at inverse kinematics")
    W.p("To point the head's forward axis at a target $\\pp$: yaw turns the neck towards the target's top-view "
        "direction; in the vertical plane through the neck, the pitch axis sits $\\cL{X_P} - \\cL{X_N}$ in front "
        "of the neck, so the horizontal distance from the pitch axis is $\\rho$:")
    W.result("Head look-at", [r"\res{\psi_h = \atantwo\bigl(p_y,\ p_x-\cL{X_N}\bigr),\quad \rho = \sqrt{(p_x-\cL{X_N})"
                              r"^2+p_y^2} - (\cL{X_P}-\cL{X_N}),\quad \vartheta_h = \atantwo\bigl(p_z-\cL{Z_P},\ "
                              r"\rho\bigr)}",
                              r"\res{s_{\mathrm{yaw}} = 90^\circ + d\,\psi_h + o,\qquad s_{\mathrm{pitch}} = 90^\circ "
                              r"+ d\,\vartheta_h + o}"],
             label=["look", "headservo"], text="Clamp both angles to the CAD limits. The small offset of the eyes "
                                               "below the pitch axis is ignored (under 1 deg at 300 mm).")
    W.p("Example 4 in chapter 13 points the head at $(400, 120, 60)$ mm: yaw $25.6^\\circ$, pitch "
        "$-16.1^\\circ$, servo commands $(115.6, 73.9)^\\circ$.")
    W.code(read(os.path.join(MATLAB, "dragondog_head_fk.m")), "matlab", "dragondog_head_fk.m")
    W.code(inspect.getsource(K.head_look_at) + "\n\n" + inspect.getsource(K.head_to_servo), "python",
           "kinematics.py")


def ch_tail():
    T = K.TAIL
    full = K.tail_cable_full()
    W.chapter("Tail kinematics",
              "the cable-driven continuum tail: two servos pull cables, ten joints bend tip-first until they reach "
              "their stops. From servo angle to cable travel to joint bends to the position of every segment.",
              uses=["tail_joint_angles()", "tail_fk()", "tail_servo_to_cable()", "dragondog_tail.m"])
    W.section("Model")
    W.box("def", "Tail geometry (all PROV)", [
        "$N = %d$ segments shrinking geometrically by $Q = %g$: segment $k$ is $\\ell_k = \\cL{\\ell_0}Q^k$ long "
        "($\\cL{\\ell_0} = %g$ mm) and has diameter $D_k = \\cL{D_0}Q^k$ ($\\cL{D_0} = %g$ mm). Each joint bends "
        "up to its wedge stop $\\theta_{\\max} = %g^\\circ$ in any direction. Four cables run at radius $r_k = "
        "\\cL{r_c}D_k$ ($\\cL{r_c} = %g$): an up/down pair and a left/right pair, each wound on a $%g$ mm drum on "
        "its servo." % (T["N"], T["Q"], T["L0"], T["D0"], T["STOP"], T["RC"], T["DRUM_R"])])
    W.steps([
        ("Servo to cable travel.", ["A drum of radius $\\cL{R_d}$ turned by $\\Delta s$ winds in one cable of the pair "
                                    "and pays out the other by the same length:",
                                    W.eq_flow(r"d_{\mathrm{up}} = \cL{R_d}\,(s_{\mathrm{ud}} - 90^\circ)\frac{\pi}{180},"
                                              r"\qquad d_{\mathrm{left}} = \cL{R_d}\,(s_{\mathrm{lr}} - 90^\circ)"
                                              r"\frac{\pi}{180}", label="drum", width=TW)]),
        ("Bend direction and amount.", ["The two pairs add as a vector: the tail bends in the direction $\\psi$ "
                                        "(0 up, 90 left, 180 down, 270 right) by a total cable travel $d$:",
                                        W.eq_flow(r"d = \sqrt{d_{\mathrm{up}}^2 + d_{\mathrm{left}}^2},\qquad \psi = "
                                                  r"\atantwo(d_{\mathrm{left}},\ d_{\mathrm{up}})", label="psi",
                                                  width=TW)]),
        ("Which joints bend.", ["The cable moment at joint $k$ grows with $r_k \\propto Q^k$ while the stiffness "
                                "of the tapered TPU core falls like $D_k^4 \\propto Q^{4k}$. So joint $k$ bends in "
                                "proportion to $w_k = Q^{-3k}$ - the tip curls first, like an octopus arm - until "
                                "it meets its stop. The cable travel is the sum of $r_k\\theta_k$:",
                                W.eq_flow(r"\theta_k = \min\bigl(\theta_{\max},\ \sigma\,w_k\bigr),\qquad "
                                          r"\sum_{k=0}^{N-1} r_k\,\theta_k(\sigma) = d", label="bend", width=TW),
                                "The left side increases monotonically with $\\sigma$, so $\\sigma$ is found by "
                                "bisection (80 halvings reach machine precision)."]),
        ("Position of every joint.", ["Start at joint 0 on the tail axis $\\hat{\\mathbf{d}}_0 = (-1, 0, 0)$, bend "
                                      "about $\\hat{\\mathbf{a}} = \\hat{\\mathbf{d}}_0\\times\\hat{\\mathbf{b}}$ with "
                                      "$\\hat{\\mathbf{b}} = (0, \\sin\\psi, \\cos\\psi)$ (Rodrigues' rotation), "
                                      "and step along each segment:",
                                      W.eq_flow(r"\hat{\mathbf{d}}_{k+1} = \hat{\mathbf{d}}_k\cos\theta_k + (\hat{"
                                                r"\mathbf{a}}\times\hat{\mathbf{d}}_k)\sin\theta_k + \hat{\mathbf{a}}"
                                                r"(\hat{\mathbf{a}}\cdot\hat{\mathbf{d}}_k)(1-\cos\theta_k),\qquad "
                                                r"\pp_{k+1} = \pp_k + \ell_k\,\hat{\mathbf{d}}_{k+1}", label="rod",
                                                width=TW)])])
    W.result("Full curl", r"\res{d_{\max} = \theta_{\max}\sum_{k=0}^{N-1} r_k = %.2f\ \mathrm{mm}\ \Rightarrow\ "
                          r"\Delta s_{\max} = \frac{d_{\max}}{\cL{R_d}}\cdot\frac{180}{\pi} = %.1f^\circ}"
             % (full, math.degrees(full / T["DRUM_R"])), label="full",
             text="A full curl needs almost the whole servo range ($\\pm 90^\\circ$): keep the CAD per-direction "
                  "limits (70 % left/right, 50 % on the diagonals).")
    W.figure(fig_tail(), 175, "Tail curl for increasing cable travel, and the bend of each joint.")
    th0, ps0 = K.tail_joint_angles(0, 0)
    tip0 = K.tail_fk(th0, ps0)[-1]
    th, ps = K.tail_joint_angles(0.55 * full, -0.35 * full)
    tip = K.tail_fk(th, ps)[-1]
    W.box("example", "up 55 % and right 35 %", [
        "Straight, the tail tip is at $%s$ mm. Pull the up cable by $0.55\\,d_{\\max} = %.2f$ mm and the right "
        "cable by $0.35\\,d_{\\max} = %.2f$ mm ($d_{\\mathrm{left}} = -%.2f$ mm):" % (tvec(tip0, 2), .55 * full,
                                                                                     .35 * full, .35 * full),
        W.eq_flow(r"d = %.2f\ \mathrm{mm},\quad \psi = %.1f^\circ,\quad \theta_k = (%s)^\circ" % (
            math.hypot(.55, .35) * full, ps, ",\\ ".join(f"{a:.1f}" for a in th)), number=False, width=BW),
        "Tip at $%s$ mm (MATLAB: $(-262.60, -48.66, 122.46)$). The tip joints sit on their stops; the root "
        "joints are still nearly straight." % tvec(tip, 2)])
    W.code(read(os.path.join(MATLAB, "dragondog_tail.m")), "matlab", "dragondog_tail.m",
           run=">> [pts, th, psi] = dragondog_tail(8, -5)")


# ======================================================================================================= PART II
CASE_STATS = {}


def case_rows(N):
    rows = []
    worst_m, worst_t = 1e9, 0.0
    for name, v in G.CASES:
        res = G.analyse(v, N=N, n=600)
        worst_m, worst_t = min(worst_m, res["min_margin"]), max(worst_t, max(res["tau"]))
        tau = max(res["tau"])
        pct = 100 * tau / G.STALL[1]
        col = "green" if pct < 60 else ("orange" if pct < 75 else "red")
        rows.append([name, f(res["min_margin"], 1), f(tau, 2), kw(f"{pct:.0f} %", col),
                     " / ".join(f"{w:.0f}" for w in res["wmax"]), f(res["fmax"], 1),
                     kw("yes", "green") if res["limits"] and res.get("reach", True) else kw("NO", "red")])
    CASE_STATS["walk" if N is None else "stand"] = (worst_m, worst_t)
    return rows


def ch_gait():
    g = G.CREEP
    W.part("II", "Walking gaits", "A statically stable creep gait, written as pure functions of time so the robot "
                                  "can evaluate it at any tick - with its stability, torque and speed checks.")
    W.chapter("The creep gait",
              "the gait clock, the order in which the legs step, the foot paths, the sideways body sway that keeps "
              "the robot balanced, and the check of every walking case against the servo limits.",
              uses=["gait.py", "gaitFeet()", "dragondog_gait_feet.m", "dragondog_sway.m"])
    W.section("A stateless gait")
    W.box("def", "Gait clock and leg phase", [
        "The gait has period $\\cG{T}$. Each leg $i$ lifts at its own phase offset $\\cG{\\lambda_i}$ and stays in "
        "the air for the swing fraction $\\cG{s}$ of the cycle; the duty factor is $\\cG{\\beta} = 1 - \\cG{s}$.",
        W.eq_flow(r"\cG{\phi} = \frac{t}{\cG{T}}\ \bmod 1,\qquad \cG{\psi_i} = (\cG{\phi} - \cG{\lambda_i})\ \bmod 1,"
                  r"\qquad \begin{cases}\cG{\psi_i} < \cG{s}: & \text{swing, } \cG{\sigma} = \cG{\psi_i}/\cG{s}\\ "
                  r"\cG{\psi_i}\ge \cG{s}: & \text{stance, } \cG{\rho} = (\cG{\psi_i}-\cG{s})/(1-\cG{s})\end{cases}",
                  label="phase", width=BW)])
    W.p("Everything below is a function of $t$ only. The firmware can evaluate the gait at any tick and the "
        "MATLAB, Python and C++ versions give identical numbers. A tolerance of $10^{-9}$ (float: $10^{-6}$) on the "
        "phase comparisons keeps two legs from both being in swing at a shared boundary. In the code the swing "
        "progress $\\cG{\\sigma}$ is `u` and the stance progress $\\cG{\\rho}$ is `w`.")
    W.section("Step order")
    W.p("The creep lifts one leg at a time in the order RL, FL, (all four down), RR, FR, (all four down), with "
        "$\\cG{T} = %g$ s, $\\cG{s} = 1/6$, step height $h = %g$ mm and sway amplitude $A = %g$ mm." % (
            g["T"], g["h"], g["sway"]))
    W.table([["Leg", "lift phase $\\cG{\\lambda}$", "in the air for $\\cG{\\phi}\\in$"],
             ["RL", "0", "[0, 1/6)"], ["FL", "1/6", "[1/6, 2/6)"], ["all four down", "", "[2/6, 3/6)"],
             ["RR", "3/6", "[3/6, 4/6)"], ["FR", "4/6", "[4/6, 5/6)"], ["all four down", "", "[5/6, 1)"]],
            [40, 40, 60], caption="Creep step order.")
    W.section("Foot paths")
    W.p("Let the body move with velocity $(v_x, v_y)$ mm/s and turn at $\\omega_z$ rad/s about its origin. A foot "
        "fixed on the ground at the nominal point $\\mathbf{N}$ then moves relative to the body with velocity "
        "$-(v_x - \\omega_z N_y,\\ v_y + \\omega_z N_x)$ (to first order in the turn angle). Over the stance phase "
        "(duration $\\cG{\\beta T}$) it travels the stroke $\\mathbf{d}$:")
    W.result("Creep foot trajectory", [
        r"\res{\mathbf{d} = \bigl(v_x - \omega_z N_y,\ \ v_y + \omega_z N_x\bigr)\,\cG{\beta}\cG{T}}",
        r"\res{\text{stance: }\ \pp = \mathbf{N} + \mathbf{d}\,\bigl(\tfrac12 - \cG{\rho}\bigr)}",
        r"\res{\text{swing: }\ \pp = \mathbf{N} - \tfrac{\mathbf{d}}{2} + \mathbf{d}\,c(\cG{\sigma}) + \hat{\mathbf"
        r"{z}}\,h\,\frac{1-\cos 2\pi\cG{\sigma}}{2},\qquad c(\cG{\sigma}) = \cG{\sigma} - \frac{\sin 2\pi\cG{\sigma}}"
        r"{2\pi}}"], label=["stroke", "stance", "swing"])
    W.p("$c(\\cG{\\sigma})$ is a cycloid: it goes from 0 to 1 with zero slope at both ends, so the swing foot lifts "
        "off and touches down with zero velocity relative to the ground; the cosine lift also starts and ends "
        "with zero vertical speed. No jerk at touch-down, no slipping at lift-off.")
    W.figure(MF.fig_swing_profile(), 150, "Swing profile: horizontal progress $c(\\sigma)$ and lift.")
    W.section("Body sway")
    W.p("With one leg up the support is a triangle. For the creep order above, the centre of the body lies exactly "
        "on the diagonal of that triangle - margin zero. So the body shifts sideways, away from the side whose "
        "legs swing, and moves across during the two four-foot phases with a smoothstep $S(x) = x^2(3-2x)$:")
    W.result("Body sway", [r"\res{y_s(\cG{\phi}) = \begin{cases}-A & 0\le\cG{\phi}<\frac26\ \ \text{(left legs "
                           r"swing)}\\ -A + 2A\,S(6\cG{\phi}-2) & \frac26\le\cG{\phi}<\frac36\\ +A & \frac36\le"
                           r"\cG{\phi}<\frac56\ \ \text{(right legs swing)}\\ A - 2A\,S(6\cG{\phi}-5) & \frac56\le"
                           r"\cG{\phi}<1\end{cases}\qquad p_y \leftarrow p_y - y_s(\cG{\phi})}"], label="sway",
             text="The feet stay on the ground and the body moves, so every foot target in the body frame shifts "
                  "by $-y_s$.")
    W.figure(MF.fig_sway(), 150, "Body sway over one creep cycle and the leg in the air.")
    W.figure(os.path.join(FIGS, "whole_dog_margin_gait.png"), 165, "Stability margin over two cycles (MATLAB) and "
                                                                   "the gait diagram.")
    W.section("Checking every walking case")
    W.p("`gait.py` (and `dragondog_gait_check.m`) runs one cycle of each case in 600 steps and computes the IK of "
        "all feet, the margin " + W.ref("margin") + ", the foot forces " + W.ref("ffsol") + ", the static torques "
        + W.ref("tau") + " and the joint speeds.")
    hdr = ["Case", "min margin (mm)", "peak $\\tau$ (N m)", "% of 6 V stall", "peak speed $\\ta/\\tb/\\tc$ "
           "(deg/s)", "peak $\\cF{f}$ (N)", "limits ok"]
    W.table([hdr] + case_rows(None), [40, 19, 19, 20, 37, 20, 22], caption="WALK stance (the gait in the firmware).")
    W.table([hdr] + case_rows({lg: K.fk(lg, *G.STAND_T) for lg in G.LEGS}), [40, 19, 19, 20, 37, 20, 22],
            caption="The same gait from the STAND pose, for comparison.")
    wm, wt = CASE_STATS["walk"]
    W.box("result", "What the check says", [
        f"In the WALK stance the creep peaks at {wt:.2f} N m, about **half** of the MG996R stall torque at 6 V "
        f"({100 * wt / G.STALL[0]:.0f} % at 4.8 V), with at least {wm:.1f} mm of stability margin in every case. From STAND the same gait needs 75-85 %: "
        "**do not walk in STAND**. Peak joint speeds (about 250 deg/s at the knee) stay below the MG996R no-load "
        "speed of 353 deg/s at 4.8 V."])
    W.section("Turning")
    beta, Tg = 1 - g["s"], g["T"]
    rad_ = math.hypot(*NW["FL"][:2])
    wz = [v[2] for n_, v in G.CASES if "turn left" in n_][0]
    dpsi = r(wz) * beta * Tg
    sag = rad_ * (1 - math.cos(dpsi / 2))
    W.p("The stroke " + W.ref("stroke") + " treats the turn as a straight line. During one stance phase at "
        "%g deg/s the body turns $\\Delta\\psi = %.1f^\\circ$, and a foot at radius $r = %.1f$ mm really moves on an "
        "arc relative to the body. The largest difference between arc and chord is the sagitta" % (
            wz, math.degrees(dpsi), rad_))
    W.eq(r"e = r\Bigl(1 - \cos\frac{\Delta\psi}{2}\Bigr) = %.1f\Bigl(1-\cos %.2f^\circ\Bigr) = %.2f\ \mathrm{mm}"
         % (rad_, math.degrees(dpsi / 2), sag), number=False)
    W.p("which the rubber foot and the servo dead band absorb. Keep turns at or below 5 deg/s: at 6 deg/s "
        "$\\ta$ comes within 1 deg of its limit.")
    W.section("Start, stop and stand-up")
    W.steps([("Start (SWAY_IN).", "Speed 0, gait clock held at 0, all feet down. The sway fades in over 1 s, so "
                                  "the centre of mass moves over the first support triangle before RL lifts."),
             ("Walk (WALKING).", "The clock runs. The speed ramps up over 2.5 s (chapter 10 derives the minimum "
                                 "ramp time from the gait)."),
             ("Stop.", "The speed ramps to zero, every leg steps once at zero speed onto its point $\\mathbf{N}$, "
                       "then the cycle runs to its end."),
             ("Sway out (SWAY_OUT).", "The sway fades out over 1 s; the robot stands in WALK."),
             ("Stand-up from HOME (the video).", "Lower the feet to an intermediate height (foot $z = -117$ mm), "
                                                 "step in to the WALK $x, y$ with one creep cycle in place (sway "
                                                 "20 mm), then rise to the WALK height. Going straight from HOME to "
                                                 "WALK would drag the feet sideways.")])
    W.p("The firmware does not evaluate these equations as pure functions of time: its controller keeps every "
        "stance foot where it landed (chapter 10). At a constant speed both give the same foot paths to 8e-13 mm; "
        "while the speed changes the stateful version does not drag the stance feet.")
    W.section("Trot (not for this robot)")
    t = G.TROT
    W.box("caution", "Trot", [
        f"The trot moves diagonal pairs together (FL + RR, then FR + RL; $\\cG{{T}} = {t['T']}$ s, "
        f"$\\cG{{s}} = {t['s']}$, $h = {t['h']:g}$ mm). With only two feet down the support is a line, so the "
        "trot is dynamically stable only, and each stance foot carries about $W/2$ plus the dynamic load. At "
        "2.98 kg that exceeds the MG996R stall torque. The trot stays in `gait.py` and `P.trot` for a lighter or "
        "stronger build; the firmware does not use it."])
    W.code(read(os.path.join(MATLAB, "dragondog_gait_feet.m")), "matlab", "dragondog_gait_feet.m",
           run=">> [pf, swing] = dragondog_gait_feet(t, [30 0 0], P.creep, N)")
    W.code(cpp_func("gaitFeet"), "cpp", "DragonDogKinematics.h")


def ch_crawl():
    o = CC.load()
    res = CC.check(o)
    spans = CC.sections(o)
    sweep = CC.stance_sweep()
    env = CC.pose_envelope()
    W.chapter("Crawl mode and body rotation",
              "a lower, wider stance for crawling, how the firmware changes stance and speed without dragging the "
              "feet, and body rotation with the feet planted - with the limits that keep the MG996R safe.",
              uses=["dd::Controller", "crawl_sim.cpp", "crawl_check.py", "animate_crawl.py"])
    W.section("How low can it crawl?")
    W.p("Lowering the body bends the knees further, which lengthens the lever arms of the foot force about the hip "
        "and knee; with one leg in the air the diagonal pair carries about half the weight (chapter 5). The same "
        "creep was checked in every walking case for lower stances. Below the WALK height the speeds are reduced "
        "to 2/3, and the feet are moved outward so that the abduction joint stays inside its limit during the "
        "body sway:")
    rows = [["Stance", "feet $|y|$ (mm)", "foot $z$ (mm)", "lower (mm)", "peak $\\tau$ (N m)", "% of 6 V stall",
             "min margin (mm)", "limits"]]
    for name, yo, z, low, tau, pct, m, ok in sweep:
        col = "green" if pct < 60 else ("orange" if pct <= 75 else "red")
        rows.append([kw(name, "navy") if name else "-", f"{yo:g}", f"{z:g}", f"{low:g}", f(tau), kw(f"{pct:.0f} %", col),
                     f(m, 1), kw("ok", "green") if ok else kw("OUT", "red")])
    W.table(rows, [20, 20, 20, 18, 24, 26, 26, 23], caption="Creep in lower stances (all seven walking cases, speeds "
                                                           "x 2/3 below WALK).")
    W.box("def", "CRAWL stance (PROV)", [
        "Feet 20 mm further out and the body 20 mm lower: in the level frame (the body frame of an unrotated body at "
        "WALK height) the feet stand at",
        W.eq_flow(r"\mathbf{N}_{\mathrm{crawl}} = \bigl(\pm\cL{X_H},\ \pm(\cL{Y_A} + 40),\ \cL{Z_A} - 155\bigr) = "
                  r"(\pm 132,\ \pm 73,\ -135)\ \mathrm{mm},\qquad z_b = -20\ \mathrm{mm}", label="ncrawl", width=BW),
        "so the body sees them at $z = -115$ mm. Crawl speeds are 2/3 of the walk speeds: 20 mm/s forward and "
        "back, 6.7 mm/s sideways, 3.3 deg/s turning. The peak static torque is 73 % of the 6 V stall torque, the "
        "practical ceiling for a hobby servo: 30 mm lower would need 81 %, 40 mm lower 83 %."])
    W.box("caution", "Crawl is the limit of the MG996R", [
        "At 73 % of stall the servos run warm: crawl in short runs, at 6 V, and stop if a servo gets hot. A "
        "belly-low crawl (40 mm and more) needs stronger servos (about 20 kg cm) or a lighter robot."])
    W.section("Stateful feet: changing speed without slipping")
    W.p("The gait of chapter 9 is a pure function of time. With it, the stance stroke " + W.ref("stroke")
        + " changes as soon as the speed changes, and every stance foot moves with it: on the ground that is a "
        "slip (the controller simulation found up to 15 mm). The firmware therefore keeps the feet as state:")
    W.result("Stateful creep (dd::Controller::feet)", [
        r"\res{\text{stance:}\quad \dot{\pp} = -\bigl(v_x - \omega_z p_y,\ \ v_y + \omega_z p_x\bigr),\qquad \pp "
        r"\leftarrow \pp + \dot{\pp}\,\Delta t}",
        r"\res{\text{swing:}\quad \pp = \mathbf{S} + (\mathbf{e} - \mathbf{S})\,c(\cG{\sigma}) + \hat{\mathbf{z}}\,h\,"
        r"\frac{1-\cos 2\pi\cG{\sigma}}{2},\qquad \mathbf{e} = \mathbf{N} + \tfrac{\mathbf{d}}{2}}"],
        label=["stst", "stsw"],
        text="$\\mathbf{S}$ = where the foot lifted off, $\\mathbf{e}$ = touch-down point. A stance foot moves only "
             "against the body motion, so it stays put on the ground.")
    W.p("At a constant speed the foot lifts off at $\\mathbf{S} = \\mathbf{N} - \\mathbf{d}/2$, and " + W.ref("stst")
        + "-" + W.ref("stsw") + " become exactly " + W.ref("stance") + "-" + W.ref("swing") + ". The host test runs "
        "the controller for 30 s at 30 mm/s and compares it with the stateless `gaitFeetN()`: 8e-13 mm in double. "
        "To get there, the controller accounts for the part of a 20 ms tick before lift-off and after touch-down:")
    W.eq(r"\mathbf{S} = \pp + \dot{\pp}\,\bigl(\Delta t - \cG{\psi}\cG{T}\bigr),\qquad \pp_{\mathrm{td}} = \mathbf{e} + "
         r"\dot{\pp}\,(\cG{\psi} - \cG{s})\,\cG{T}", label="tick")
    W.section("How fast may the speed ramp?")
    W.p("A foot that has not stepped since the start keeps sliding backward under the body. In a normal stride it "
        "never goes further than $\\mathbf{d}/2 = v\\cG{\\beta}\\cG{T}/2$ behind $\\mathbf{N}$. The last leg to lift, "
        "FR, stands for $t_L = \\tfrac46\\cG{T} = 2$ s after the start. With a linear ramp to $v$ over $T_r$ "
        "($T_r \\ge t_L$) it travels")
    W.eq(r"\int_0^{t_L}\frac{v\,t}{T_r}\,dt = \frac{v\,t_L^2}{2T_r}\ \le\ \frac{v\,\cG{\beta}\cG{T}}{2}\quad"
         r"\Longrightarrow\quad T_r \ge \frac{t_L^2}{\cG{\beta}\cG{T}} = \frac{2^2}{2.5} = 1.6\ \mathrm{s}",
         label="ramp")
    W.p("The firmware ramps the walk speeds in 2.5 s (12 mm/s$^2$, 4 mm/s$^2$, 2 deg/s$^2$); the crawl speeds reach "
        "2/3 of that in 1.67 s, still above 1.6 s. With the earlier 20 mm/s$^2$ ramp a quick turn start drove the "
        "RR abduction 1 deg past its limit.")
    W.section("Changing stance and stopping")
    W.steps([("Stop ('x').", "The speed ramps to zero. Each leg that touches down at zero speed lands exactly on "
                             "$\\mathbf{N}$ (its stroke is zero) and is marked home. When all four are home the gait "
                             "runs to the end of the cycle and the sway fades out."),
             ("Crawl on ('c', standing only).", "The stance target becomes $\\mathbf{N}_{\\mathrm{crawl}}$ at once, "
              "so every swing now ends there " + W.ref("stsw") + ". One creep cycle in place moves each foot out "
              "20 mm in its own swing, with the normal body sway; then the body lowers 20 mm at 10 mm/s with all "
              "four feet planted (body pose $z$, " + W.ref("pose") + ")."),
             ("Crawl off ('c').", "The reverse order: the body rises first, then one cycle in place moves the feet "
                                  "back to the WALK points."),
             ("Walking from crawl.", "'w s q e a d' are accepted at any time, but the robot starts only when the "
                                     "stance is complete and the body is level.")])
    W.section("Body rotation with the feet planted")
    W.p("Keys i/k (pitch), j/l (roll) and u/o (yaw) change the commanded pose by 2 deg; the pose ramps at "
        "15 deg/s and the feet are seen from the rotated body through " + W.ref("pose") + ". The controller "
        "accepts a new pose only standing, and only if it passes three checks for every leg: reachable, inside the "
        "joint limits, and below 75 % of the stall torque. With the four feet planted symmetrically and the centre "
        "of mass over the body origin, each foot still carries $W/4$ when the body turns - but the force is now "
        "tilted in the body frame:")
    W.result("Pose check (dd::Controller::poseOk)", r"\res{\FF_B = R^{T}\begin{pmatrix}0\\0\\-W/4\end{pmatrix},\qquad "
                                                    r"\tauv = J_B^{T}\,\FF_B\,/\,1000,\qquad \max_j |\tau_j| \le 0.75\,"
                                                    r"\tau_{\mathrm{stall}} = 0.81\ \mathrm{N\,m}}", label="posechk")
    W.table([["Stance", "roll", "pitch", "yaw", "firmware caps (roll / pitch / yaw)"]] +
            [[kw(k, "navy"), f"+-{v[0]:.1f}", f"+-{v[2]:.1f}", f"+-{v[4]:.1f}",
              "15 / 7 / 12 deg" if k == "WALK" else "20 / 12 / 12 deg"] for k, v in env.items()],
            [25, 25, 25, 25, 77], caption="Largest single-axis body rotation inside the joint limits (deg); the "
                                          "torque stays below 75 % in all of them. Combined rotations are checked by "
                                          "poseOk().")
    W.box("caution", "Rotation is for standing only", [
        "While walking even 5 deg of rotation drives the abduction joints out of their limits during the sway "
        "(17 % of the samples in WALK), so the controller levels the body before it starts walking.",
        "The torque check assumes the centre of mass is over the body origin (PROV). A high centre of mass moves "
        "sideways when the body rolls: measure it before using the full range."])
    W.section("The controller in code")
    W.p("The whole state machine is `dd::Controller` in `DragonDogKinematics.h`; the sketch only reads the serial "
        "commands and writes the servos. That is what makes the PC simulation below the real firmware.")
    W.code(hdr_method("void feet(real dt) {"), "cpp", "DragonDogKinematics.h - Controller::feet")
    W.code(hdr_method("bool poseOk(const Pose &b) const {"), "cpp", "DragonDogKinematics.h - Controller::poseOk")
    W.section("Simulation of the firmware controller")
    W.p("`test/crawl_sim.cpp` compiles the controller on a PC (in float, like the AVR), feeds it the command script "
        "`test/crawl_script.txt` at 50 Hz and writes every tick. `crawl_check.py` rebuilds the world motion "
        "(odometry of the commanded speed, sway, pose) and checks it; `animate_crawl.py` renders the same ticks on "
        "the CAD model (chapter 16).")
    W.terminal(read(os.path.join(MAN, "crawl_sim.txt")).split("\nStance sweep")[0], "$ python3 crawl_check.py")
    W.figure(os.path.join(MAN, "crawl_timeline.png"), 172, "The controller over the demo: body height, FL foot, body "
                                                           "pose, FL joints, peak torque and stability margin.")
    W.box("result", "What the simulation shows", [
        f"Over {len(o['t'])} ticks: no unreachable target, no joint-limit clamp, stance-foot slip "
        f"{res['slip']:.2f} mm, stability margin at least {res['margin']:.1f} mm, peak static torque "
        f"{res['tau']:.2f} N m = {100 * res['tau'] / G.STALL[1]:.0f} % of stall (at {res['tau_t']:.1f} s: "
        f"{next((n for n, a, b in spans if a <= res['tau_t'] <= b), '')}), peak joint speed "
        f"{max(res['wmax']):.0f} deg/s. Kinematic and static only: no servo lag, backlash or dynamics."])
    W.section("Commands")
    W.table([["Key", "Action", "Key", "Action"],
             ["w / s", "forward / back 30 mm/s (crawl 20)", "c", "crawl on / off (standing)"],
             ["q / e", "sideways 10 mm/s (crawl 6.7)", "i / k", "pitch nose up / down 2 deg"],
             ["a / d", "turn 5 deg/s (crawl 3.3)", "j / l", "roll left side up / right side up 2 deg"],
             ["x", "stop", "u / o", "yaw left / right 2 deg"],
             ["h", "stop; level the body", "b", "level the body"],
             ["?", "print the state", "", "refused commands print 'refused'"]], [14, 74, 14, 75],
            caption="HC-05 / Serial commands, one character.")



# ====================================================================================================== PART III
def servo_row(q, name):
    s = K.joint_to_servo(q)
    us = [500 + a / 180 * 2000 for a in s]
    cnt = [round(u * 4096 / 20000) for u in us]
    return [kw(name, "navy"), vec(q), vec(s), " ".join(f"{u:.0f}" for u in us), " ".join(str(c) for c in cnt)]


def ch_servo():
    W.part("III", "From equations to servos", "Servo commands, pulse widths, calibration, and the Arduino firmware "
                                              "that runs the gait fifty times a second.")
    W.chapter("Servo mapping and calibration",
              "turn the logical joint angles into servo angles, pulse widths and PCA9685 register counts, and "
              "calibrate every servo before the first walk.",
              uses=["jointsToServo()", "servoToCounts()", "dragondog_servo.m", "dragondog_pwm.m"])
    W.section("Servo angles")
    W.p("Each servo takes an angle $s \\in [0^\\circ, 180^\\circ]$, $90^\\circ$ = centre. With a calibration "
        "direction $d = \\pm 1$ and offset $o$ per servo:")
    W.result("Joint angles to servo angles", [
        r"\res{s_1 = 90^\circ + d_1\ta + o_1,\qquad s_2 = 90^\circ + d_2(\tb - 40^\circ) + o_2,\qquad s_3 = "
        r"90^\circ + d_3(\tc + \cL{\beta} - 90^\circ) + o_3}"], label="servo",
        text="$\\tb = 40^\\circ$ (HOME) is the hip servo centre; the knee servo is centred when the parallelogram "
             "crank is at $90^\\circ$ to the thigh.")
    W.section("The knee parallelogram")
    W.p("The knee servo rides on the thigh close to the hip and drives the knee through a parallelogram (servo "
        "crank, coupler rod, knee horn). A parallelogram copies the crank angle, measured relative to the thigh, to "
        "the shank: the crank angle is $\\psi_k = \\tc + \\cL{\\beta}$. Because the servo body turns with the "
        "thigh, $s_3$ depends on $\\tc$ only. Keep $\\psi_k$ inside $25^\\circ..155^\\circ$, away from the dead "
        "points at $0^\\circ$ and $180^\\circ$; the knee limits give $\\psi_k = %g^\\circ..%g^\\circ$." % (
            LIM["theta3"][0] + BETA, LIM["theta3"][1] + BETA))
    W.section("Pulse width and PCA9685 counts")
    W.result("Pulse width and register value", r"\res{t_{\mathrm{pulse}} = 500 + \frac{s}{180^\circ}\,2000\ \mu s\ "
                                               r"(\mathrm{PROV}),\qquad n = \mathrm{round}\Bigl(t_{\mathrm{pulse}}"
                                               r"\cdot\frac{4096}{20000\ \mu s}\Bigr)}", label="pwm",
             text="The PCA9685 runs at 50 Hz: 4096 counts per 20 ms frame.")
    W.table([["Pose", "$\\tth$ (deg)", "servo $s$ (deg)", "pulse ($\\mu$s)", "counts $n$"],
             servo_row(HOME, "HOME"), servo_row(QW, "WALK"), servo_row(G.STAND_T, "STAND")],
            [22, 40, 40, 40, 35], caption="Left leg, $d = +1$, $o = 0$.")
    W.box("caution", "PROV values", [
        "500-2500 $\\mu$s is the usual full MG996R range, but servos differ: measure two known angles for every "
        "servo. The PCA9685 oscillator differs per board too (`setOscillatorFrequency()`): measure the frame and "
        "trim it to 20.0 ms."])
    W.section("Channel map (PROV)")
    W.table([["Channels", "Servos", "Channels", "Servos"],
             ["0, 1, 2", "FL abduction, hip, knee", "9, 10, 11", "RR abduction, hip, knee"],
             ["3, 4, 5", "FR abduction, hip, knee", "12, 13", "head yaw, head pitch (SG90)"],
             ["6, 7, 8", "RL abduction, hip, knee", "14, 15", "tail up/down, tail left/right"]], [25, 63, 25, 64])
    W.section("Calibration procedure")
    W.steps([("Lift the robot.", "No foot may touch anything. Servo rail from the XL4015 at 5.0 V for the first "
                                 "test (6.0 V later), logic from USB."),
             ("Centre at HOME.", "For each servo: abduction leg plane vertical, thigh $40^\\circ$ back, knee "
                                 "$80^\\circ$ flexed. Adjust the offset $o$ until it matches a printed angle gauge."),
             ("Check directions.", "Command $+10^\\circ$ per joint. Wrong way: set $d = -1$ (normally on the "
                                   "right-hand legs; the firmware ships with that, PROV)."),
             ("Sweep the limits.", "Move each joint slowly (1 deg per tick) to both limits and look for "
                                   "collisions."),
             ("Store and repeat.", "Enter the offsets in the `CAL` table in `DragonDog.ino` and repeat step 2."),
             ("Only then", "put the robot on the ground: command `h` (stand), then `w` (walk).")])


def ch_firmware():
    W.chapter("The Arduino firmware",
              "the 50 Hz control loop, the C++ API, the controller state machine, the sketch, the measured compute "
              "time and the safety rules.",
              uses=["DragonDog.ino", "DragonDogKinematics.h", "dd::Controller", "ik()"])
    W.section("The control loop")
    W.figure(MF.fig_loop(), 155, "Every 20 ms (50 Hz, the PCA9685 frame rate).")
    W.section("API reference (DragonDogKinematics.h, namespace dd)")
    api = [("Vec3 fk(int leg, const Joints &q);", "Foot position in the body frame.", W.ref("fk")),
           ("bool ik(int leg, const Vec3 &p, Joints &q);", "Joint angles for a foot target; false if unreachable.",
            W.ref("ik1") + "-" + W.ref("ik2")),
           ("bool   withinLimits(const Joints &q);\nJoints clampJoints(const Joints &q);",
            "Joint-limit check and clamp.", "Table 1.2"),
           ("void jointsToServo(const Joints &q, const Cal &c, real s[3]);", "Servo angles with calibration.",
            W.ref("servo")),
           ("unsigned int servoToCounts(real s);", "PCA9685 counts (PULSE0, PULSE180 PROV).", W.ref("pwm")),
           ("Vec3 walkFoot(int leg);", "WALK stance foot N.", "chapter 1"),
           ("real sway(real phi, const Gait &g);", "Body sway at a gait phase.", W.ref("sway")),
           ("void gaitFeet(real t, real vx, real vy, real wzDeg, const Gait &g,\n              Vec3 out[4], "
            "unsigned char &swingMask, real swayGain = 1);",
            "The four foot targets at gait time t. Bit i of swingMask = leg i in the air; swayGain fades the "
            "sway in and out (stateless, the reference of chapter 9).", W.ref("phase") + ", " + W.ref("stroke") + "-"
            + W.ref("sway")),
           ("Vec3 stanceFoot(int leg, real yOut);\nvoid gaitFeetN(..., const Vec3 nom[4], Vec3 out[4], ...);",
            "Stance point for a foot offset yOut (WALK 20, CRAWL 40 mm); gaitFeet for any stance.", W.ref("ncrawl")),
           ("Vec3 poseFoot(const Vec3 &p, const Pose &b);\nvoid legTorque(int leg, const Joints &q, const Vec3 &F, "
            "real tau[3]);", "Level-frame point seen from the posed body; static joint torques for a foot force.",
            W.ref("pose") + ", " + W.ref("tau")),
           ("struct Controller {\n  void begin();  bool command(char c);  void tick(real dt);\n  Joints q[4];  "
            "Mode mode;  bool crawl;  Pose pose;  ...\n};",
            "The whole firmware state machine: commands, stance changes, stateful gait, body pose, IK and limits. "
            "After tick(), q[] holds the 12 joint angles to send.", W.ref("stst") + "-" + W.ref("posechk"))]
    for sig, desc, ref in api:
        W.code(sig, "cpp", None, numbers=False)
        W.add(Paragraph(md(f"{desc} <font color='{HEX['grey']}'>Equations: {ref}</font>"), ST["small"]),
              Spacer(1, 4))
    W.section("The start / stop state machine")
    W.figure(fig_states(), 165, "Firmware modes. Commands: w s (forward / back 30 mm/s), q e (sideways 10 mm/s), "
                                "a d (turn 5 deg/s), x h (stop), ? (print state).")
    W.section("The sketch")
    W.p("The sketch is short because `dd::Controller` does all the work: every 20 ms it reads the commands, calls "
        "`tick()` and writes the twelve joint angles through the calibration and the PCA9685.")
    W.code(read(os.path.join(FW, "DragonDog", "DragonDog.ino")).split("// ===", 2)[2].split("\n", 1)[1].lstrip(),
           "cpp", "DragonDog.ino")
    W.sub("Inside Controller::tick")
    W.code(hdr_method("void tick(real dt) {"), "cpp", "DragonDogKinematics.h - Controller::tick")
    W.box("tip", None, [
        "`nextTick += TICK_MS` (not `nextTick = millis() + TICK_MS`) keeps the average rate exactly 50 Hz even when "
        "one tick runs late.",
        "The tests `v[0] == 0` and `pose.z == -CRAWL_DROP` are exact: `approach()` and the clamped ramp land on the "
        "target value exactly.",
        "To debug, replay a command script on a PC with `test/crawl_sim.cpp` (chapter 10): it runs this exact "
        "controller."])
    W.section("Build size and timing")
    W.terminal(read(os.path.join(MAN, "arduino_compile.txt")), "$ arduino-cli compile --fqbn arduino:avr:nano "
                                                               "DragonDog")
    W.terminal(read(os.path.join(MAN, "avr_timing.txt")), "$ simavr -m atmega328p -f 16000000 avr_timing.ino.elf")
    W.p("The ATmega328P has no floating-point unit, so the four IK solutions (`sqrt`, `atan2`, `acos`) take most of "
        "the time. A full controller tick (crawl, walking, body pose, servo mapping) takes 11.9 ms of the 20 ms "
        "budget, measured on simavr's cycle-accurate model at 16 MHz. "
        "**Estimate, not measured:** the 12 PCA9685 writes take about 0.15 ms each at 400 kHz I2C (the sketch sets "
        "`Wire.setClock(400000)`), 1.8 ms together; at the default 100 kHz they would take about 6.5 ms. One tick "
        "uses about 13.7 ms. For more work per tick move to a 32-bit board (ESP32, RP2040) or run the gait at "
        "25 Hz.")
    W.section("Testing the C++ port on a PC")
    W.terminal(read(os.path.join(MAN, "host_test.txt")), "$ cd firmware/DragonDog/test")
    W.box("caution", "First power-up", [
        "Robot lifted, servo rail current-limited (XL4015 CC setting).",
        "Twelve MG996R can draw several amperes at stall: size the wires and the fuse for it.",
        "Never remove `clampJoints()` from the loop. A servo that buzzes at standstill is near its limit or "
        "fighting a calibration error: stop and check.",
        "Watch the servo temperatures during the first walks: three legs are loaded at all times."])


# ======================================================================================================= PART IV
def ch_examples():
    W.part("IV", "Simulation in MATLAB", "Four short worked examples, a one-leg simulation and a whole-robot "
                                         "simulation - code, console output and screenshots.")
    W.chapter("Worked MATLAB examples",
              "four short scripts, each solving one problem from Parts I-III with the DragonDog MATLAB functions. "
              "Copy them as the starting point for your own code.",
              uses=["example_01_leg_ik.m", "example_02_jacobian.m", "example_03_control_tick.m",
                    "example_04_head_tail.m"])
    items = [("example_01_leg_ik", "Inverse kinematics of all four legs",
              "IK for every WALK foot, proven by FK, then servo angles and PCA9685 counts. The right legs get "
              "$d = -1$, so their counts mirror the left legs around 307 (= 1500 $\\mu$s)."),
             ("example_02_jacobian", "Jacobian, joint speeds and torques",
              "Solves $J\\thd = \\pd$ for the stance stroke, checks the determinant formula " + W.ref("det")
              + " and computes the torques for half the robot weight on one foot - the worst case of the creep."),
             ("example_03_control_tick", "The firmware tick in MATLAB",
              "The same operations the firmware controller performs at a constant speed (gait, IK, servo mapping, "
              "counts), printed every 10th tick over one cycle. "
              "Watch FL: lifted between 0.5 and 1.0 s, then its joints sweep back through the stance."),
             ("example_04_head_tail", "Head look-at and tail cables",
              "Points the head at a target with " + W.ref("look") + " and drives the tail servos through "
              + W.ref("drum") + "-" + W.ref("rod") + ".")]
    for name, title, text in items:
        W.section(title)
        W.p(text)
        W.code(read(os.path.join(MATLAB, name + ".m")), "matlab", name + ".m", run=">> " + name)
        W.terminal(read(os.path.join(MAN, f"octave_{name}.txt")), ">> " + name)


def ch_one_leg():
    W.chapter("Simulation of one leg",
              "one leg (FL) through one creep cycle at 30 mm/s: IK at every step, FK check, joint limits, joint "
              "speeds, static torques with the real foot force, servo commands.", uses=["sim_one_leg.m"])
    W.section("Run it")
    W.code(""">> cd cad/dragondog/matlab
>> sim_one_leg                                % prints the summary, writes figs/one_leg_*.png
>> P = dragondog_params();                     % every parameter in one struct
>> [q, ok] = dragondog_ik(1, [140 53 -135], P) % try your own target""", "matlab", "command window",
           numbers=False)
    W.terminal(read(os.path.join(MAN, "octave_sim_one_leg.txt")), ">> sim_one_leg")
    W.section("Screenshots")
    W.figure(os.path.join(FIGS, "one_leg_workspace.png"), 160, "Reachable workspace of FL with the joint limits "
                                                               "and the gait path.")
    W.figure(os.path.join(FIGS, "one_leg_trajectory.png"), 170, "Stick figure over one cycle (left) and the foot "
                                                                "target relative to the WALK foot (right).")
    W.figure(os.path.join(FIGS, "one_leg_joints.png"), 170, "Joint angles, speeds and static torques.")
    W.figure(os.path.join(FIGS, "one_leg_servo.png"), 170, "Servo command angles and PCA9685 pulse widths.")
    W.section("The code")
    W.code_file(os.path.join(MATLAB, "sim_one_leg.m"), run=">> sim_one_leg")


def ch_whole_dog():
    W.chapter("Simulation of the whole robot",
              "all four legs and the body over two creep cycles: no stance-foot slip in the world frame, the "
              "support margin, foot forces and torques of every joint, and all walking cases in WALK and STAND.",
              uses=["sim_whole_dog.m"])
    W.terminal(read(os.path.join(MAN, "octave_sim_whole_dog.txt")), ">> sim_whole_dog")
    W.box("tip", None, ["Set `ANIMATE = true` at the top of the script for a live 3-D animation. The stance-slip "
                        "check (6e-14 mm) is the strongest test in this book: it only passes if the gait equations, "
                        "the sway and the IK are all consistent."])
    W.section("Screenshots")
    W.figure(os.path.join(FIGS, "whole_dog_snapshots.png"), 175, "3-D snapshots over one cycle (red: foot in the "
                                                                 "air, blue: support polygon, x: centre of mass).")
    W.figure(os.path.join(FIGS, "whole_dog_topview.png"), 150, "Top view of the feet in the world frame.")
    W.figure(os.path.join(FIGS, "whole_dog_joints_torques.png"), 175, "Joint angles and static torques, all legs.")
    W.figure(os.path.join(FIGS, "whole_dog_cases.png"), 160, "All walking cases: peak torque, WALK vs STAND.")
    W.section("The code")
    W.code_file(os.path.join(MATLAB, "sim_whole_dog.m"), run=">> sim_whole_dog")


STILLS = [("assembly", 20.0, "assembly (stage 9 parts, MAS MAX lettering, servo leads)"),
          ("orbit", 40.5, "orbit of the finished robot"), ("restance", 48.0, "stepping in to the WALK stance"),
          ("walk", 62.0, "creep forward at 30 mm/s"), ("turn", 80.0, "turn in place at 5 deg/s"),
          ("side", 93.0, "side step at 10 mm/s"), ("pose", 104.5, "body pose, feet planted"),
          ("head", 118.0, "head yaw and pitch"), ("tail", 130.0, "tail bend"),
          ("cutaway", 142.0, "cutaway"), ("final", 156.0, "walk + turn, 20 mm/s and 4 deg/s")]


def ch_video():
    W.chapter("The simulation video",
              "the rendered assembly and walking video and how its motion comes from the same equations.",
              uses=["animate.py"])
    W.p("`out/video/DragonDog_assembly_and_maneuvers.mp4` (1280 x 720, 30 fps, 2 min 44 s) is rendered from the "
        "CAD meshes. Its legs follow `gait.py` and the IK of chapter 3 in every frame: 0 joint-limit clamps and "
        "0 mm foot error over 4918 frames.")
    W.table([["Time (s)", "Section"], ["0 - 38.8", "assembly, part by part"], ["38.8 - 42.8", "orbit"],
             ["43.8 - 53.0", "stand up: lower, step in, rise"], ["54.4 - 72.4", "creep forward, 6 cycles"],
             ["73.8 - 85.8", "turn in place, 4 cycles"], ["87.2 - 99.2", "side steps, 4 cycles"],
             ["100.0 - 112.0", "body pose: pitch, roll, height, yaw"], ["112.5 - 123.5", "head"],
             ["124.0 - 135.0", "tail"], ["135.5 - 148.5", "cutaway"], ["149.0 - 163.9", "walk + turn"]],
            [35, 142], caption="Video timeline.")
    rows, row = [], []
    for key, t, cap in STILLS:
        pth = os.path.join(MAN, f"still_{key}.png")
        if not os.path.exists(pth):
            continue
        row.append([Image(pth, width=86 * mm, height=86 * mm * 9 / 16),
                    Paragraph(md(f"<b>{t:g} s</b>  {cap}"), ST["small"])])
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row + [""])
    W.add(Table(rows, colWidths=[TEXT_W / 2] * 2, style=[("VALIGN", (0, 0), (-1, -1), "TOP"),
                                                         ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    W.section("Crawl mode and body rotation video")
    o = CC.load()
    dur = o["t"][-1]
    W.p("`out/video/DragonDog_crawl_and_body_rotation.mp4` (1280 x 720, 30 fps, %.0f s) is driven by the firmware "
        "itself: `animate_crawl.py` runs `dd::Controller` through `test/crawl_sim.cpp` on the command script and "
        "shows, in every frame, the joint angles the Arduino would send at that tick. The body is placed by the "
        "odometry of the commanded speed, the sway and the pose; the stance feet then stay on the ground "
        "(0.01 mm). It first walks in WALK for comparison, then switches to CRAWL, crawls forward and turns, "
        "rotates the body, and switches back." % dur)
    W.table([["Time (s)", "Controller state"]] + [[f"{a:.1f} - {b:.1f}", n] for n, a, b in CC.sections(o)],
            [35, 142], caption="Crawl video timeline (from the controller state).")
    rows, row = [], []
    for t, cap in CRAWL_STILLS:
        pth = os.path.join(MAN, f"crawl_still_{t:05.1f}.png")
        if not os.path.exists(pth):
            continue
        row.append([Image(pth, width=86 * mm, height=86 * mm * 9 / 16),
                    Paragraph(md(f"<b>{t:g} s</b>  {cap}"), ST["small"])])
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row + [""])
    if rows:
        W.add(Table(rows, colWidths=[TEXT_W / 2] * 2, style=[("VALIGN", (0, 0), (-1, -1), "TOP"),
                                                             ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))


CRAWL_STILLS = [(8.0, "WALK: creep forward 30 mm/s, body 145 mm high"),
                (21.0, "crawl on: feet step out 20 mm, one at a time"),
                (35.0, "CRAWL: creep forward 20 mm/s, body 125 mm high"),
                (55.0, "CRAWL: turn left 3.3 deg/s"),
                (67.1, "pitch +10 deg (nose up), feet planted"), (71.2, "roll +10 deg (left side up)"),
                (77.2, "yaw -10 deg (nose right)"), (84.0, "crawl off: feet step back in")]


def ch_verify():
    W.chapter("Verification and limitations",
              "how the equations, the three code ports and the video were checked against each other, and what "
              "the numbers in this book do not cover.", uses=["test_dragondog_kinematics.m", "host_test.cpp"])
    W.table([["Check", "Result"],
             ["FK -> IK round trip, 18 864 joint samples (MATLAB)", "max error 7.4e-13 deg"],
             ["Analytic vs numerical Jacobian (MATLAB)", "1.9e-8 mm/rad"],
             ["Determinant formula " + W.ref("det") + " vs cofactor expansion", "equal to 0.1 mm^3"],
             ["MATLAB gait vs Python gait.py (427 samples, 7 cases)", "feet 5e-8 mm, joints 5e-9 deg"],
             ["C++ double / float vs Python", "5e-8 mm / 5e-5 mm"],
             ["Stance-foot slip in the world frame (MATLAB)", "6e-14 mm"],
             ["FL foot at HOME vs CAD assembly", "(135.2, 119.4, -98.7) both"],
             ["Head and tail, MATLAB vs Python", "to 0.01 mm"],
             ["Video: IK clamps / foot error, 4918 frames", "0 / 0 mm"],
             ["Controller at 30 mm/s vs stateless gaitFeetN (double / float)", "8e-13 mm / 1e-3 mm"],
             ["Controller stops on the stance points", "0 mm"],
             ["Controller demo, 88 s (crawl_sim): clamps / slip / margin", "0 / 0.01 mm / >= 12 mm"],
             ["Crawl video: frames from the controller ticks", "same joint angles"]],
            [105, 72], caption="Cross-checks.")
    W.terminal(read(os.path.join(MAN, "octave_test_dragondog_kinematics.txt")), ">> test_dragondog_kinematics")
    W.section("Limitations")
    W.bullets(["**Static analysis.** No inertia, impacts, friction or gear losses. Keep at least 1.5-2x between "
               "the computed peak and the stall torque (the WALK creep has %.2fx at 6 V)." % (
                   G.STALL[1] / CASE_STATS["walk"][1]),
               "**Backlash.** The MG996R gears have a few degrees of play; a loaded foot sags several mm (about "
               "1.3 mm per degree at the knee, chapter 4). The commanded height is not the real height.",
               "**PROV values.** $\\Lc$, the pulse range, the channel map, the calibration and the centre of mass "
               "must be measured. A centre of mass 15 mm off in x reduces the forward margin to about 19 mm.",
               "**Four-foot load share** is an idealisation (minimum-norm).",
               "**Turning** uses a first-order model (scrub under 1 mm at 5 deg/s).",
               "**Tail** bend distribution is a stiffness model, not measured.",
               "**Trot** is not supported by the MG996R at 2.98 kg."])


# ===================================================================================================== appendices
def app_formulas():
    W.chapter("Formula sheet", "every boxed result of the book on a few pages - the equations you program.",
              appendix="A")
    last = None
    for chap, tag, src, kind in list(W.sheet):
        if chap != last:
            W.add(Paragraph(chap, ST["h3"]))
            last = chap
        fl = W.eq_flow(src, number=False, width=TEXT_W - 18 * mm)
        W.add(Table([[Paragraph(f"({tag})", ParagraphStyle("ft", fontName="DVB", fontSize=8.5,
                                                           textColor=C["orange"])), fl]],
                    colWidths=[18 * mm, TEXT_W - 18 * mm], style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                                                  ("LINEBELOW", (0, 0), (-1, -1), 0.3,
                                                                   colors.HexColor("#ECEFF1"))]))


def app_symbols():
    W.chapter("Symbols", "the notation used in the book.", appendix="B")
    rows = [["Symbol", "Meaning", "Unit"],
            ["$\\ta,\\ \\tb,\\ \\tc$", "abduction, hip pitch, knee angle", "deg (rad in maths)"],
            ["$\\La,\\ \\Lb,\\ \\Lc$", "abduction offset, thigh, shank", "mm"],
            ["$\\mathbf{H}$, $s_x$, $s_y$", "hip origin, leg signs", "mm, -"],
            ["$\\pp = (p_x, p_y, p_z)$", "foot position, body frame", "mm"],
            ["$\\uu,\\ \\vv$", "foot behind / below the hip-pitch axis, leg plane", "mm"],
            ["$\\yy,\\ \\zz$", "foot outward / above the hip origin", "mm"],
            ["$J_q,\\ J_B$", "Jacobian, leg plane / body frame", "mm/rad"],
            ["$\\FF,\\ \\cF{f_i},\\ \\tauv$", "foot force, vertical foot force, joint torques", "N, N, N m"],
            ["$W,\\ \\mathbf{c}$", "robot weight, centre of mass", "N, mm"],
            ["$m$", "stability margin", "mm"],
            ["$\\cG{T},\\ \\cG{s},\\ \\cG{\\beta}$", "gait period, swing fraction, duty factor", "s, -, -"],
            ["$\\cG{\\phi},\\ \\cG{\\lambda_i},\\ \\cG{\\psi_i}$", "gait phase, lift phase, leg phase", "-"],
            ["$\\cG{\\sigma},\\ \\cG{\\rho}$", "swing / stance progress (code: u, w)", "-"],
            ["$\\mathbf{N},\\ \\mathbf{d},\\ h,\\ A$", "nominal foot, stance stroke, step height, sway", "mm"],
            ["$\\psi,\\ \\vartheta,\\ \\varphi$", "body yaw, pitch, roll", "deg"],
            ["$\\psi_h,\\ \\vartheta_h$", "head yaw, pitch", "deg"],
            ["$d,\\ \\psi,\\ \\theta_k$", "tail cable travel, bend direction, joint bend", "mm, deg, deg"],
            ["$s,\\ d,\\ o$", "servo angle, calibration direction, offset", "deg, -, deg"],
            ["$t_{\\mathrm{pulse}},\\ n$", "pulse width, PCA9685 counts", "us, -"]]
    W.table(rows, [45, 100, 32], caption="Symbols.")


def app_listings():
    W.chapter("MATLAB / Octave function library", "every function in cad/dragondog/matlab, syntax coloured.",
              appendix="C")
    for p in sorted(glob.glob(os.path.join(MATLAB, "dragondog_*.m"))) + [
            os.path.join(MATLAB, "test_dragondog_kinematics.m")]:
        W.sub(os.path.basename(p))
        W.code_file(p)
    W.chapter("Arduino firmware", "the complete sketch, the kinematics header and the two tests.", appendix="D")
    for p in (os.path.join(FW, "DragonDog", "DragonDogKinematics.h"), os.path.join(FW, "DragonDog", "DragonDog.ino"),
              os.path.join(FW, "test", "host_test.cpp"), os.path.join(FW, "test", "avr_timing", "avr_timing.ino")):
        W.sub(os.path.relpath(p, os.path.dirname(FW)))
        W.code_file(p)
    W.chapter("Python reference: gait.py", "the gait generator and checker used for every table in chapter 9.",
              appendix="E")
    W.code_file(os.path.join(HERE, "gait.py"))


# ============================================================================================================ build
def build():
    os.makedirs(MAN, exist_ok=True)
    cover()
    how_to_read()
    ch_frames()
    ch_fk()
    ch_ik()
    ch_jac()
    ch_statics()
    ch_pose()
    ch_head()
    ch_tail()
    ch_gait()
    ch_crawl()
    ch_servo()
    ch_firmware()
    ch_examples()
    ch_one_leg()
    ch_whole_dog()
    ch_video()
    ch_verify()
    app_formulas()
    app_symbols()
    app_listings()
    doc = Book(PDF, TITLE, "Kinematics, gaits, MATLAB simulation and firmware for the DragonDog quadruped",
               "DragonDog Programming Manual")
    doc.multiBuild(W.story)
    print("wrote", PDF)


if __name__ == "__main__":
    build()
