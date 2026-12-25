#!/usr/bin/env python3
"""Animated Christmas greeting built from the mas-max logo.

Builds an HTML scene (SVG logo pieces, snow, Santa hat, greeting text) whose state is a pure
function of time, steps it frame by frame in headless Chromium, and encodes the frames with
ffmpeg.

Outputs (in ./out):
  masmax_christmas.mp4          - 1080 x 1920, 30 fps, H.264 + AAC music: for WhatsApp chats and Status
  masmax_christmas_square.mp4   - 1080 x 1080 version for feeds
  masmax_christmas_poster.png   - the last frame, as a still card
  christmas.html                - the scene itself (open in a browser to watch it play)
"""
import base64
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cnc-logo"))
from generate_logo import build, polys  # noqa: E402
import music  # noqa: E402

OUT = HERE / "out"
FONTS = HERE / "fonts"
FPS = 30
DURATION = 16.5  # seconds (matches the music)

GREETING = "Heri ya Krismasi"
LINE2 = "na Mwaka Mpya 2027"
LINE3 = "Asante kwa kuwa nasi mwaka huu"
SIGN = "— Timu ya mas-max —"
WHATSAPP = "0654 946 787"
WEBSITE = "masmaxs.com"


def ring_path(ring):
    pts = list(ring.coords)
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def pieces():
    """Every logo piece as an SVG path with its centre, in the logo's px grid."""
    out = []
    for group, g in build().items():
        for p in polys(g):
            d = " ".join(ring_path(r) for r in [p.exterior, *p.interiors])
            c = p.centroid
            out.append({"group": group, "d": d, "cx": round(c.x, 1), "cy": round(c.y, 1)})
    return out


def font_face(name, file):
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{data}) format('woff2');}}"


def html(width, height):
    fonts = "".join([font_face("Great Vibes", "GreatVibes-Regular.woff2"),
                     font_face("Montserrat", "Montserrat-Medium.woff2"),
                     font_face("MontserratBold", "Montserrat-Bold.woff2")])
    data = json.dumps(pieces())
    return (HERE / "scene.html").read_text() \
        .replace("/*FONTS*/", fonts) \
        .replace("/*PIECES*/[]", data) \
        .replace("/*W*/1080", str(width)).replace("/*H*/1920", str(height)) \
        .replace("{{GREETING}}", GREETING).replace("{{LINE2}}", LINE2) \
        .replace("{{LINE3}}", LINE3).replace("{{SIGN}}", SIGN) \
        .replace("{{WHATSAPP}}", WHATSAPP).replace("{{WEBSITE}}", WEBSITE)


def render(name, width, height):
    page = OUT / f"christmas_{width}x{height}.html"
    page.write_text(html(width, height))
    frames = OUT / f"frames_{width}x{height}"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    n = int(DURATION * FPS)
    js = f"""
const {{chromium}} = require('playwright');
(async () => {{
  const b = await chromium.launch();
  const p = await b.newPage({{viewport: {{width: {width}, height: {height}}}}});
  await p.goto('file://{page}');
  await p.evaluate(() => document.fonts.ready);
  for (let i = 0; i < {n}; i++) {{
    await p.evaluate(t => window.render(t), i / {FPS});
    await p.screenshot({{path: '{frames}/f' + String(i).padStart(4, '0') + '.png'}});
  }}
  await b.close();
}})();
"""
    subprocess.run(["node", "-e", js], check=True, cwd=HERE)
    video = OUT / name
    audio = OUT / "music.wav"
    if not audio.exists():
        music.make(audio)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "f%04d.png"),
                    "-i", str(audio), "-af", "loudnorm=I=-9:TP=-1:LRA=7,aresample=44100",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "slow",
                    "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(video)], check=True)
    last = sorted(frames.glob("*.png"))[-1]
    return video, last, frames


def main():
    OUT.mkdir(exist_ok=True)
    video, last, frames = render("masmax_christmas.mp4", 1080, 1920)
    shutil.copy(last, OUT / "masmax_christmas_poster.png")
    shutil.copy(OUT / "christmas_1080x1920.html", OUT / "christmas.html")
    shutil.rmtree(frames)
    if "--vertical-only" not in sys.argv:
        _, _, frames = render("masmax_christmas_square.mp4", 1080, 1080)
        shutil.rmtree(frames)
    (OUT / "music.wav").unlink(missing_ok=True)
    for f in OUT.glob("christmas_*x*.html"):
        f.unlink()
    print("wrote", ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
