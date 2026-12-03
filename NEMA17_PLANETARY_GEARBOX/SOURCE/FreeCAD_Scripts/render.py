"""Assembly / part renders via OpenSCAD (OpenCSG preview, needs xvfb-run on headless Linux).

python3 render.py            -> SOURCE/build/img/*.png
Images are used in drawings and documentation; they are views of the real exported
meshes, not separate artwork.
"""
import json
import os
import subprocess
import sys

import gb_params

BUILD = os.path.join(gb_params.PROJECT, "SOURCE", "build")
IMG = os.path.join(BUILD, "img")


def scad_for(meta, extra_tf=None, only=None, exclude=()):
    lines = []
    for m in meta:
        if only and not any(m["name"].startswith(o) for o in only):
            continue
        if any(m["name"].startswith(e) for e in exclude):
            continue
        r, g, b = m["color"][:3]
        tf = extra_tf(m) if extra_tf else ""
        lines.append(f'{tf} color([{r:.3f},{g:.3f},{b:.3f}]) import("{m["file"]}", convexity=10);')
    return "\n".join(lines)


def render(scad_text, out, camera, size=(1600, 1200)):
    os.makedirs(IMG, exist_ok=True)
    sf = out.replace(".png", ".scad")
    with open(sf, "w") as f:
        f.write(scad_text)
    cmd = ["xvfb-run", "-a", "openscad", "-o", out, f"--imgsize={size[0]},{size[1]}",
           "--colorscheme=Tomorrow", "--projection=o", f"--camera={camera}", sf]
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    os.remove(sf)
    return out


def meta(tag):
    return json.load(open(os.path.join(BUILD, "render", tag, "meta.json")))


# camera: translate_x,y,z,rot_x,y,z,dist (gimbal)
ISO = "0,0,20,62,0,35,330"


def main():
    jobs = [
        ("assembly_iso.png", scad_for(meta("complete")), "0,0,22,62,0,35,260"),
        ("assembly_iso_back.png", scad_for(meta("complete")), "0,0,22,118,0,215,260"),
        ("motor_mounted_iso.png", scad_for(meta("motor")), "0,0,5,70,0,35,330"),
        ("exploded_iso.png", scad_for(meta("exploded")), "0,0,95,78,0,30,560"),
        ("section_iso.png", scad_for(meta("section")), "0,0,15,70,0,200,300"),
        ("section_front.png", scad_for(meta("section")), "0,0,22,90,0,180,190"),
        ("internals_iso.png", scad_for(meta("complete"), exclude=("Main_Housing", "Gearbox_Cover", "TieBolt",
                                                                    "Output_Shaft_Bushing")), "0,0,18,55,0,30,200"),
        ("gear_train_top.png", scad_for(meta("complete"), only=("Sun_Gear", "Planet_Gear", "Ring_Gear",
                                                                "Planet_Bushing", "Planet_Pin", "Input_Adapter")),
         "0,0,15,0,0,0,170"),
        ("carrier_subassembly.png", scad_for(meta("complete"), only=("Planet_Carrier", "Carrier_Cap", "Planet_",
                                                                     "Output_Shaft", "CapScrew")),
         "0,0,25,120,0,30,220"),
    ]
    sel = sys.argv[1:]
    for name, txt, cam in jobs:
        if sel and name not in sel:
            continue
        out = render(txt, os.path.join(IMG, name), cam)
        print("rendered", out)


if __name__ == "__main__":
    main()
