"""Exploded view with part-number balloons (for the Assembly Manual and the drawing set).

python3 render_exploded_balloons.py  -> SOURCE/build/img/exploded_numbered.png

Uses the exploded-assembly meshes written by build_all.py (SOURCE/build/render/exploded). The tall
exploded stack is shown in two columns: A = motor side (assembled first), B = carrier / output side.
Balloon anchors are found automatically: the scene is rendered once per numbered part with that part
in pure red and everything else grey, and the anchor is placed in the most interior VISIBLE pixel of
the part, so a leader never points at a hidden part.
"""
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from render import BUILD, IMG

META = json.load(open(os.path.join(BUILD, "render", "exploded", "meta.json")))
SPLIT_Z = 185.0          # parts whose exploded zmin >= this go to column B
COL_X = 78.0             # column centres at -COL_X / +COL_X
SIZE = (2000, 2000)
CAM = "0,0,{zc},72,0,28,{dist}"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# balloon label, mesh to point at, legend text, qty
ITEMS = [
    ("01", "Sun_Gear", "Sun gear", 1),
    ("02", "Planet_Gear_1", "Planet gear", 3),
    ("03", "Ring_Gear", "Ring gear", 1),
    ("04", "Planet_Carrier", "Planet carrier", 1),
    ("04B", "Carrier_Cap_Plate", "Carrier cap plate", 1),
    ("05", "Planet_Pin_1", "Planet pin", 3),
    ("06", "Output_Shaft", "Output shaft", 1),
    ("07", "Input_Adapter", "Input adapter (with H5 set screw)", 1),
    ("08", "Motor_Mounting_Plate", "Motor mounting plate", 1),
    ("09", "Main_Housing", "Main housing", 1),
    ("10", "Gearbox_Cover", "Gearbox cover", 1),
    ("11", "Output_Shaft_Bushing", "Output shaft bushing", 1),
    ("12", "Planet_Bushing_1", "Planet bushing", 3),
    ("H1", "MotorScrew_M3x8_1", "Socket head cap screw M3x8", 4),
    ("H2", "TieBolt_M3x35_1", "Socket head cap screw M3x35 (tie bolt)", 4),
    ("H3", "Nut_M3_1", "Hex nut M3", 4),
    ("H4", "CapScrew_M3x12_CSK_1", "Countersunk screw M3x12", 3),
    ("H6", "NEMA17_Motor_reference", "NEMA 17 motor (not supplied)", 1),
]


def zmin(m):
    import trimesh
    return trimesh.load(m["file"]).bounds[0][2]


def layout():
    """per mesh: (dx, dz) placing it in column A or B; returns list of (meta, dx, dz) and the z range."""
    out, zlo, zhi = [], 1e9, -1e9
    import trimesh
    seen = set()
    for m in META:
        if m["file"] in seen:  # exploded meta lists the output bushing twice
            continue
        seen.add(m["file"])
        b = trimesh.load(m["file"]).bounds
        if b[0][2] >= SPLIT_Z:
            dx, dz = COL_X, -SPLIT_Z + (-40.0)
        else:
            dx, dz = -COL_X, 0.0
        out.append((m, dx, dz))
        zlo, zhi = min(zlo, b[0][2] + dz), max(zhi, b[1][2] + dz)
    return out, zlo, zhi


def scad(items, target=None, zlo=0, zhi=0):
    L = []
    for m, dx, dz in items:
        if target is None:
            c = m["color"][:3]
        elif m["name"] == target:
            c = (1.0, 0.0, 0.0)
        else:
            c = (0.85, 0.85, 0.85)
        L.append(f'translate([{dx},0,{dz}]) color([{c[0]},{c[1]},{c[2]}]) import("{m["file"]}", convexity=10);')
    if True:  # centre lines in every render, so --viewall frames all renders identically
        for x in (-COL_X, COL_X):
            z = zlo - 8
            while z < zhi + 8:
                L.append(f'color([0.35,0.35,0.35]) translate([{x},0,{z}]) cylinder(r=0.35, h=6, $fn=6);')
                L.append(f'color([0.35,0.35,0.35]) translate([{x},0,{z + 8}]) cylinder(r=0.35, h=1.2, $fn=6);')
                z += 11
    return "\n".join(L)


def run(txt, out, cam):
    sf = out.replace(".png", ".scad")
    open(sf, "w").write(txt)
    subprocess.run(["xvfb-run", "-a", "openscad", "-o", out, f"--imgsize={SIZE[0]},{SIZE[1]}", "--colorscheme=Tomorrow",
                    "--projection=o", "--viewall", "--autocenter", f"--camera={cam}", sf], check=True, capture_output=True, timeout=600)
    os.remove(sf)


def anchor(png, side):
    a = np.asarray(Image.open(png).convert("RGB")).astype(int)
    mask = (a[..., 0] - np.maximum(a[..., 1], a[..., 2])) > 70
    if mask.sum() < 20:
        return None
    lab, n = ndimage.label(mask)
    big = 1 + int(np.argmax(ndimage.sum(mask, lab, range(1, n + 1))))
    d = ndimage.distance_transform_edt(lab == big)
    # well inside the part (>= 45 % of the deepest point, min 4 px), as far towards the balloon side as possible
    ok = d >= max(4.0, 0.45 * d.max())
    yy, xx = np.where(ok)
    i = int(np.argmin(xx)) if side < 0 else int(np.argmax(xx))
    return int(xx[i]), int(yy[i])


def spread(ys, gap, lo, hi):
    """move label y positions apart (keep order) so they are at least `gap` apart and within [lo, hi]."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    pos = [ys[i] for i in order]
    for k in range(1, len(pos)):
        pos[k] = max(pos[k], pos[k - 1] + gap)
    over = pos[-1] - hi if pos else 0
    if over > 0:
        pos = [p - over for p in pos]
        for k in range(len(pos) - 2, -1, -1):
            pos[k] = min(pos[k], pos[k + 1] - gap)
    pos = [max(lo, p) for p in pos]
    out = [0] * len(ys)
    for k, i in enumerate(order):
        out[i] = pos[k]
    return out


def main():
    items, zlo, zhi = layout()
    zc = (zlo + zhi) / 2
    cam = CAM.format(zc=zc, dist=int((zhi - zlo) * 1.9))
    tmp = os.path.join(BUILD, "_balloon_tmp")
    os.makedirs(tmp, exist_ok=True)
    base = os.path.join(tmp, "base.png")
    run(scad(items, None, zlo, zhi), base, cam)
    anchors = {}
    for lab, name, _, _ in ITEMS:
        p = os.path.join(tmp, f"{lab}.png")
        run(scad(items, name, zlo, zhi), p, cam)
        col = next(dx for m, dx, dz in items if m["name"] == name)
        a = anchor(p, col)
        if a is None:
            print("WARNING: no visible pixels for", name)
            continue
        anchors[lab] = (a, col)
    # crop to content, keep margins for balloons
    im = Image.open(base).convert("RGB")
    arr = np.asarray(im).astype(int)
    bg = np.array([248, 248, 248]) if False else arr[2, SIZE[0] // 2]
    content = np.abs(arr - bg).sum(axis=2) > 25
    ys, xs = np.where(content)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    margin = 230
    W, H = (x1 - x0) + 2 * margin, (y1 - y0) + 120
    canvas = Image.new("RGB", (W, H), tuple(int(c) for c in bg))
    canvas.paste(im.crop((x0, y0, x1 + 1, y1 + 1)), (margin, 60))
    sx, sy = margin - x0, 60 - y0
    dr = ImageDraw.Draw(canvas)
    fb, fr = ImageFont.truetype(FONT, 34), ImageFont.truetype(FONT_R, 30)
    fb3 = ImageFont.truetype(FONT, 26)
    R = 36
    for side in (-COL_X, COL_X):
        labs = [l for l, (a, c) in anchors.items() if c == side]
        ay = [anchors[l][0][1] + sy for l in labs]
        by = spread(ay, 2 * R + 14, R + 10, H - R - 10)
        bx = R + 25 if side < 0 else W - R - 25
        for l, y in zip(labs, by):
            (axp, ayp), _ = anchors[l]
            axp, ayp = axp + sx, ayp + sy
            dr.line([(bx + (R if side < 0 else -R), y), (axp, ayp)], fill=(30, 30, 30), width=3)
            dr.ellipse([axp - 7, ayp - 7, axp + 7, ayp + 7], fill=(30, 30, 30))
            dr.ellipse([bx - R, y - R, bx + R, y + R], fill=(255, 255, 255), outline=(30, 30, 30), width=4)
            dr.text((bx, y), l, font=fb if len(l) < 3 else fb3, fill=(20, 20, 20), anchor="mm")
    # column captions
    cxA = int(margin + (x1 - x0) * 0.25)
    cxB = int(margin + (x1 - x0) * 0.75)
    dr.text((cxA, 22), "A  motor side", font=fr, fill=(60, 60, 60), anchor="mm")
    dr.text((cxB, 22), "B  carrier / output side", font=fr, fill=(60, 60, 60), anchor="mm")
    dr.text((W // 2, H - 30), "B mounts on top of A (axis continues)", font=fr, fill=(90, 90, 90), anchor="mm")
    out = os.path.join(IMG, "exploded_numbered.png")
    canvas.save(out)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    print("rendered", out, canvas.size, "balloons:", len(anchors), "/", len(ITEMS))


if __name__ == "__main__":
    main()
