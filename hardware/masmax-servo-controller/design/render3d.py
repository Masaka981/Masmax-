#!/usr/bin/env python3
"""
3D visualisation of the MASMAX servo controller.

KiCad 7's command line cannot render its 3D viewer, so this script builds
the views itself:
  * the board surface is textured from the real fabrication layers
    (F.Cu, F.Mask, F.Silkscreen, holes) exported by kicad-cli;
  * components are drawn as dimensioned envelopes placed from the real
    footprint positions/courtyards.  Heights are typical catalogue values
    and are ENVELOPES ONLY - check the actual parts for enclosure design.
For exact MCAD work use outputs/3d/masmax_servo_controller.step (KiCad
STEP export; the Nano, XT60PW-M and fuse holder have no KiCad 3D model and
are missing from it).

usage: render3d.py <board.kicad_pcb> <parts.json> <outdir>
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import cairosvg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402
from PIL import Image  # noqa: E402

PCB, PARTS, OUTDIR = sys.argv[1:4]
BW, BH, T = 110.0, 81.0, 1.2
PXMM = 10
os.makedirs(OUTDIR, exist_ok=True)
tmp = tempfile.mkdtemp()


def layer_mask(layers, mirror=False):
    svg = os.path.join(tmp, "l.svg")
    cmd = ["kicad-cli", "pcb", "export", "svg", "-l", layers + ",Edge.Cuts",
           "--black-and-white", "--page-size-mode", "2",
           "--exclude-drawing-sheet", "-o", svg, PCB]
    if mirror:
        cmd.insert(4, "--mirror")
    subprocess.run(cmd, check=True, capture_output=True)
    png = os.path.join(tmp, "l.png")
    cairosvg.svg2png(url=svg, write_to=png, output_width=int(BW * PXMM),
                     output_height=int(BH * PXMM), background_color="white")
    a = np.asarray(Image.open(png).convert("L"), dtype=np.float32) / 255.0
    return a < 0.5


def texture(side):
    m = side == "B"
    cu = layer_mask("%s.Cu" % side, m)
    mask_open = layer_mask("%s.Mask" % side, m)
    silk = layer_mask("%s.Silkscreen" % side, m)
    edge = layer_mask("Edge.Cuts", m)
    h, w = cu.shape
    img = np.zeros((h, w, 4), dtype=np.float32)
    img[..., :3] = (0.07, 0.33, 0.18)            # FR4 under solder mask
    img[..., 3] = 1.0
    img[cu] = (0.13, 0.47, 0.25, 1)               # copper under mask
    pads = mask_open & cu
    img[pads] = (0.80, 0.80, 0.78, 1)             # HAL lead-free pads
    holes = mask_open & ~cu & ~edge
    img[holes] = (0.05, 0.05, 0.05, 1)
    img[silk & ~mask_open] = (0.97, 0.97, 0.95, 1)
    # rounded corners (R = 3 mm) -> transparent
    yy, xx = np.mgrid[0:h, 0:w] / PXMM
    r = 3.0
    for cx, cy in ((r, r), (BW - r, r), (r, BH - r), (BW - r, BH - r)):
        corner = ((np.abs(xx - cx) > 0) & ((xx - cx) * np.sign(cx - BW / 2) > 0)
                  & ((yy - cy) * np.sign(cy - BH / 2) > 0)
                  & ((xx - cx) ** 2 + (yy - cy) ** 2 > r * r))
        img[corner] = (1, 1, 1, 0)
    return img


top = texture("F")
bot = texture("B")
Image.fromarray((top * 255).astype(np.uint8)).save(
    os.path.join(OUTDIR, "board_top_render.png"))
Image.fromarray((bot * 255).astype(np.uint8)).save(
    os.path.join(OUTDIR, "board_bottom_render.png"))

# ------------------------------------------------------------- 3D model
polys, cols = [], []


def quad(p, c):
    polys.append(p)
    cols.append(c)


def box(x0, y0, x1, y1, z0, z1, c, shade=True):
    def sh(k):
        if not shade:
            return c
        return tuple(min(1, v * k) for v in c[:3]) + tuple(c[3:])
    quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], sh(1.0))
    quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], sh(0.75))
    quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], sh(0.6))
    quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], sh(0.65))
    quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], sh(0.85))


def cyl(cx, cy, r, z0, z1, c, ctop, n=20):
    pts = [(cx + r * math.cos(2 * math.pi * i / n),
            cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
        k = 0.55 + 0.45 * abs(math.cos(2 * math.pi * (i + 0.5) / n - 0.8))
        quad([(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)],
             tuple(v * k for v in c))
    quad([(x, y, z1) for x, y in pts], ctop)


# board top as textured tiles (same collection -> correct depth sorting)
S = 0.5  # mm per tile
small = top[::int(S * PXMM), ::int(S * PXMM)]
for iy in range(small.shape[0]):
    for ix in range(small.shape[1]):
        c = small[iy, ix]
        if c[3] < 0.5:
            continue
        x0, y0 = ix * S, iy * S
        quad([(x0, y0, T), (x0 + S, y0, T), (x0 + S, y0 + S, T),
              (x0, y0 + S, T)], tuple(c[:3]))
edge_c = (0.05, 0.25, 0.13)
quad([(0, BH, 0), (BW, BH, 0), (BW, BH, T), (0, BH, T)], edge_c)
quad([(BW, 0, 0), (BW, BH, 0), (BW, BH, T), (BW, 0, T)], edge_c)

BLACK = (0.12, 0.12, 0.12)
Z = T
parts = {p["ref"]: p for p in json.load(open(PARTS))}
for ref, p in parts.items():
    x0, y0, x1, y1 = p["bbox"]
    fid = p["fpid"]
    if ref.startswith("H"):
        continue
    if ref == "A1":
        for col in (40.0, 55.24):          # 2 x 1x15 female sockets
            box(col - 1.27, 38 - 1.27, col + 1.27, 73.56 + 1.27, Z, Z + 8.5,
                BLACK)
        nz = Z + 8.5
        box(38.62, 34.06, 56.62, 80.04, nz, nz + 1.6, (0.1, 0.3, 0.7))
        box(44.1, 46.0, 51.1, 53.0, nz + 1.6, nz + 2.6, BLACK)      # MCU
        box(43.6, 73.0, 51.6, 81.3, nz + 1.6, nz + 5.6, (0.75, 0.75, 0.78))
        continue
    if ref == "J1":                                     # XT60PW-M
        box(x0 + 0.2, y0 + 1.5, x1 - 3.0, y1 - 1.5, Z, Z + 8.2,
            (0.95, 0.80, 0.10))
        continue
    if ref == "F1":                                     # holder + ATO fuse
        box(x0 + 3.5, y0 + 1.6, x1 - 3.5, y1 - 1.6, Z, Z + 6.0, BLACK)
        cx = (x0 + x1) / 2
        cy = (y0 + y1) / 2
        box(cx - 9.5, cy - 2.5, cx + 9.5, cy + 2.5, Z + 6.0, Z + 19.0,
            (0.95, 0.85, 0.15, 1))
        continue
    if "CP_Radial_D10" in fid or "CP_Radial_D8" in fid:
        d = 10.0 if "D10" in fid else 8.0
        h = 16.0 if d == 10 else 11.5
        cx = (x0 + x1) / 2
        cy = (y0 + y1) / 2
        cyl(cx, cy, d / 2, Z, Z + h, (0.10, 0.15, 0.35), (0.70, 0.70, 0.72))
        continue
    if "PinHeader_1x03" in fid:
        xs = [q[0] for q in p["pads"]]
        ys = [q[1] for q in p["pads"]]
        box(min(xs) - 1.27, min(ys) - 1.27, max(xs) + 1.27, max(ys) + 1.27,
            Z, Z + 2.5, BLACK)
        for (px, py) in p["pads"]:
            box(px - 0.32, py - 0.32, px + 0.32, py + 0.32, Z + 2.5, Z + 8.5,
                (0.85, 0.70, 0.25))
        continue
    if "PinSocket_1x06" in fid:
        xs = [q[0] for q in p["pads"]]
        ys = [q[1] for q in p["pads"]]
        box(min(xs) - 1.27, min(ys) - 1.27, max(xs) + 1.27, max(ys) + 1.27,
            Z, Z + 8.5, BLACK)
        # HC-05 module standing upright in the socket (envelope)
        mx = (min(xs) + max(xs)) / 2
        box(mx - 7.8, min(ys) - 0.8, mx + 7.8, min(ys) + 0.8, Z + 8.5,
            Z + 8.5 + 36.5, (0.15, 0.35, 0.75))
        continue
    if "TestPoint" in fid:
        cx, cy = p["pads"][0]
        cyl(cx, cy, 1.0, Z, Z + 0.3, (0.8, 0.8, 0.8), (0.8, 0.8, 0.8), 10)
        continue
    # SMD parts: body over the pads
    xs = [q[0] for q in p["pads"]]
    ys = [q[1] for q in p["pads"]]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    horiz = (max(xs) - min(xs)) >= (max(ys) - min(ys))
    if "SOIC" in fid:
        box(cx - 2.45, cy - 1.95, cx + 2.45, cy + 1.95, Z, Z + 1.6, BLACK)
        continue
    if "D_SMA" in fid or "D_SMB" in fid:
        L, W = (4.3, 2.7) if "SMA" in fid else (4.6, 3.6)
    elif "1206" in fid:
        L, W = 3.2, 1.6
    else:
        L, W = 2.0, 1.25
    if not horiz:
        L, W = W, L
    col = BLACK if ref.startswith(("R", "D", "U")) else (0.72, 0.6, 0.42)
    if ref in ("D3",):
        col = (0.9, 0.15, 0.1)
    if ref in ("D4",):
        col = (0.2, 0.85, 0.3)
    box(cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2, Z, Z + 1.0, col)


def render(name, elev, azim, title):
    fig = plt.figure(figsize=(14, 10), dpi=110)
    ax = fig.add_subplot(111, projection="3d")
    pc = Poly3DCollection([[(x, BH - y, z) for x, y, z in p] for p in polys],
                          facecolors=cols, edgecolors="none", linewidths=0)
    ax.add_collection3d(pc, autolim=False)
    ax.set_xlim(0, BW)
    ax.set_ylim(-10, BH + 10)
    ax.set_zlim(-5, 45)
    ax.set_box_aspect((BW, BH + 20, 50), zoom=1.1)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title, fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTDIR, name), facecolor="white",
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


render("masmax_3d_front_left.png", 32, -62,
       "MASMAX servo controller rev A - 3D view (component envelopes)")
render("masmax_3d_rear_right.png", 38, 120,
       "MASMAX servo controller rev A - 3D view from the servo side")
render("masmax_3d_top.png", 89, -90, "MASMAX servo controller rev A - top")
print("3D renders written to", OUTDIR)
