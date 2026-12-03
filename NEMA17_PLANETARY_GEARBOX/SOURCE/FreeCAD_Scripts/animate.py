"""Motion demonstration (GIF + MP4) rendered from the exported assembly meshes.

Kinematics from gb_params.kinematics(): ring fixed, carrier = sun / 5, planets spin on
their pins. Housing, cover and carrier plates are hidden so the gear train is visible;
red marker = sun / input, yellow marker = output shaft.  Each frame is a real render of
the CAD meshes moved by the kinematic placements (OpenSCAD + xvfb).

python3 render.py must have produced SOURCE/build/render/complete first (build_all.py does).
"""
import json
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

import gb_params

G = gb_params.load()
PRJ = gb_params.PROJECT
BUILD = os.path.join(PRJ, "SOURCE", "build")
META = json.load(open(os.path.join(BUILD, "render", "complete", "meta.json")))
FR = os.path.join(BUILD, "anim_frames")
OUTD = os.path.join(PRJ, "DOCUMENTATION", "Motion_Demonstration")
SHOW = ("Sun_Gear", "Input_Adapter", "Planet_Gear_", "Planet_Pin_", "Planet_Bushing_", "Ring_Gear",
        "Motor_Mounting_Plate")
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
FONT_S = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)


def scad(sun_deg):
    car, pl = gb_params.kinematics(G, sun_deg)
    lines = []
    for m in META:
        n = m["name"]
        if not n.startswith(SHOW) or n.startswith("Output_Shaft_Bushing"):
            continue
        r, g, b = m["color"]
        imp = f'color([{r:.3f},{g:.3f},{b:.3f}]) import("{m["file"]}", convexity=10);'
        if n.startswith(("Sun_Gear", "Input_Adapter")):
            lines.append(f"rotate([0,0,{sun_deg:.4f}]) {imp}")
        elif n.startswith("Output_Shaft") or n.startswith("Planet_Pin_"):
            lines.append(f"rotate([0,0,{car:.4f}]) {imp}")
        elif n.startswith(("Planet_Gear_", "Planet_Bushing_")):
            k = int(n[-1]) - 1
            th = math.radians(G.planet_angles[k])
            cx, cy = G.center_distance * math.cos(th), G.center_distance * math.sin(th)
            rel = pl[k] - gb_params.planet_phase_deg(G, k) - car     # own rotation relative to carrier
            lines.append(f"rotate([0,0,{car:.4f}]) translate([{cx:.4f},{cy:.4f},0]) rotate([0,0,{rel:.4f}]) "
                         f"translate([{-cx:.4f},{-cy:.4f},0]) {imp}")
        else:
            lines.append(imp)
    Z = G.Z
    # rotation markers
    lines.append(f"rotate([0,0,{sun_deg:.4f}]) color([0.9,0.05,0.05]) translate([0,-0.8,{Z.sun1}]) cube([8.5,1.6,0.6]);")
    # carrier arm trace (shows carrier angle without hiding the gears)
    lines.append(f"rotate([0,0,{car:.4f}]) color([1,0.85,0,0.9]) translate([0,-1.2,{Z.planet1 + 0.6}]) cube([{G.center_distance},2.4,0.6]);")
    return "\n".join(lines)


def main(n_frames=90, sun_total=360.0):
    shutil.rmtree(FR, ignore_errors=True)
    os.makedirs(FR)
    os.makedirs(OUTD, exist_ok=True)
    frames = []
    for i in range(n_frames):
        sd = sun_total * i / n_frames
        car, pl = gb_params.kinematics(G, sd)
        sf = os.path.join(FR, f"f{i:03d}.scad")
        png = os.path.join(FR, f"f{i:03d}.png")
        open(sf, "w").write(scad(sd))
        subprocess.run(["xvfb-run", "-a", "openscad", "-o", png, "--imgsize=760,640", "--colorscheme=Tomorrow",
                        "--projection=o", "--camera=0,0,14,30,0,0,235", sf], check=True, capture_output=True)
        im0 = Image.open(png).convert("RGB")
        im = Image.new("RGB", (im0.width, im0.height + 150), (255, 255, 255))
        im.paste(im0, (0, 140))
        d = ImageDraw.Draw(im)
        rel = pl[0] - gb_params.planet_phase_deg(G, 0) - car
        d.text((18, 14), "NEMA 17 planetary gearbox 5:1 - motion demonstration", fill=(20, 20, 20), font=FONT)
        d.text((18, 46), f"Sun (input, red bar):             {sd:7.1f} deg", fill=(180, 0, 0), font=FONT_S)
        d.text((18, 68), f"Carrier / output (yellow arm): {car:7.1f} deg  = sun / {G.ratio:g}", fill=(150, 110, 0), font=FONT_S)
        d.text((18, 90), f"Planet spin on its pin:      {rel:7.1f} deg  (relative to carrier)", fill=(20, 80, 160), font=FONT_S)
        d.text((18, 112), "Ring gear (grey): fixed, 0.0 deg", fill=(90, 90, 90), font=FONT_S)
        d.text((18, im.height - 30), "Housing, cover, carrier plates hidden. Rendered from the exported CAD meshes.",
               fill=(90, 90, 90), font=FONT_S)
        im.save(png)
        frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=96))
        print(f"frame {i + 1}/{n_frames}", end="\r", flush=True)
    gif = os.path.join(OUTD, "Gearbox_Motion_Demonstration.gif")
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=70, loop=0, optimize=True)
    mp4 = os.path.join(OUTD, "Gearbox_Motion_Demonstration.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-i", os.path.join(FR, "f%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-vf", "scale=760:790", mp4], check=True)
    # keep 4 stills for the reports
    for i in (0, n_frames // 4, n_frames // 2, 3 * n_frames // 4):
        shutil.copy(os.path.join(FR, f"f{i:03d}.png"), os.path.join(BUILD, "img", f"motion_{i:03d}.png"))
    print("\nwrote", gif, mp4)


if __name__ == "__main__":
    main()
