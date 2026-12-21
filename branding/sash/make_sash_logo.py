#!/usr/bin/env python3
"""Gold mas-max logo for the graduation sash, plus a mock-up on the sash photo.

Outputs (in ./out):
  masmax_logo_gold.svg   - vector logo in metallic gold, transparent background (for the designer)
  masmax_logo_gold.png   - the same, 2400 px tall, transparent background (300 dpi at about 20 cm)
  sash_mockup.png        - the sash photo with the top star of the right panel replaced by the logo

Usage: python3 make_sash_logo.py SASH_PHOTO.jpg
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cnc-logo"))
from generate_logo import build, polys, svg_path, to_mm  # noqa: E402
from shapely import affinity  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

OUT = HERE / "out"
PNG_HEIGHT = 2400
SASH_PARTS = ("TITLE", "EMBLEM")   # the "BOOLEAN ROBOTICS" tagline is left off the sash
BOLDER = 0.0018      # stroke thickening, as a fraction of the logo height

# Right panel of the sash in the photo (pixel corners, clockwise from top-left), the star to
# replace, and where the logo goes. Measured on the 1440 x 2560 photo.
PANEL = np.float32([(890, 100), (1436, 142), (1344, 1872), (880, 1890)])
FLAT_W, FLAT_H = 500.0, 1700.0      # the panel as a flat rectangle (same proportions)
STAR_BOX = (1062, 232, 1290, 458)   # x0, y0, x1, y1 around the star and its glow
CLEAN_X = (905, 1055)               # empty background strip on the same panel, used to cover it
LOGO_CENTRE = (1172, 325)           # photo pixel where the logo is centred (near the star's centre)
LOGO_PHOTO_H = 345                  # logo height in photo pixels (name text starts at y ~ 527)


def gold_svg():
    groups, _, _ = to_mm(build())
    groups = {k: g for k, g in groups.items() if k in SASH_PARTS}
    x0, y0, x1, y1 = unary_union(list(groups.values())).bounds
    groups = {k: affinity.translate(g, -x0, -y0) for k, g in groups.items()}
    w, h = x1 - x0, y1 - y0
    # thicken every stroke a little so the logo stays bold at sash size (print only, not CNC)
    groups = {k: g.buffer(BOLDER * h, join_style="mitre") for k, g in groups.items()}
    pad = 0.04 * h
    d = " ".join(svg_path(g) for g in groups.values())
    W, H = w + 2 * pad, h + 2 * pad
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" viewBox="{-pad:.2f} {-pad:.2f} {W:.2f} {H:.2f}">
  <defs>
    <linearGradient id="gold" x1="0" y1="0" x2="0.35" y2="1">
      <stop offset="0" stop-color="#FFF6B8"/>
      <stop offset="0.2" stop-color="#FFD84A"/>
      <stop offset="0.45" stop-color="#E8A91C"/>
      <stop offset="0.62" stop-color="#FFE680"/>
      <stop offset="0.82" stop-color="#F0B82A"/>
      <stop offset="1" stop-color="#C98E12"/>
    </linearGradient>
    <filter id="emboss" x="-5%" y="-5%" width="110%" height="110%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="{0.004 * h:.2f}" result="blur"/>
      <feSpecularLighting in="blur" surfaceScale="4" specularConstant="0.9" specularExponent="22"
                          lighting-color="#FFF8DC" result="spec">
        <feDistantLight azimuth="235" elevation="48"/>
      </feSpecularLighting>
      <feComposite in="spec" in2="SourceAlpha" operator="in" result="specIn"/>
      <feComposite in="SourceGraphic" in2="specIn" operator="arithmetic" k1="0" k2="1" k3="0.55" k4="0"/>
      <feDropShadow dx="{0.004 * h:.2f}" dy="{0.006 * h:.2f}" stdDeviation="{0.004 * h:.2f}" flood-color="#000" flood-opacity="0.6"/>
    </filter>
  </defs>
  <path d="{d}" fill="url(#gold)" fill-rule="evenodd" stroke="#8A6200" stroke-width="{0.001 * h:.2f}" filter="url(#emboss)"/>
</svg>
'''


def render_png(svg_path_, png_path, height):
    js = f"""
const {{chromium}} = require('playwright');
(async () => {{
  const fs = require('fs');
  let svg = fs.readFileSync({str(svg_path_)!r}, 'utf8');
  const vb = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
  const H = {height}, W = Math.round(H * vb[2] / vb[3]);
  svg = svg.replace(/width="[^"]+mm" height="[^"]+mm"/, `width="${{W}}" height="${{H}}"`);
  const b = await chromium.launch();
  const p = await b.newPage({{viewport: {{width: W, height: H}}}});
  await p.setContent(`<html><body style="margin:0;background:transparent">${{svg}}</body></html>`);
  await p.screenshot({{path: {str(png_path)!r}, omitBackground: true}});
  await b.close();
}})();
"""
    subprocess.run(["node", "-e", js], check=True, cwd=HERE)


def remove_star(photo):
    """Cover the star with plain background from the same panel (mirror-tiled), feathered in."""
    x0, y0, x1, y1 = STAR_BOX
    src = photo[y0:y1, CLEAN_X[0]:CLEAN_X[1]]
    tiles = [src if i % 2 == 0 else src[:, ::-1] for i in range((x1 - x0) // src.shape[1] + 2)]
    patch = np.concatenate(tiles, axis=1)[:, :x1 - x0].astype(np.float32)
    mask = np.zeros((y1 - y0, x1 - x0), np.float32)
    f = 12
    mask[f:-f, f:-f] = 1
    mask = cv2.GaussianBlur(mask, (0, 0), f / 2)[..., None]
    out = photo.copy().astype(np.float32)
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - mask) + patch * mask
    return out.clip(0, 255).astype(np.uint8)


def place_logo(photo, logo_rgba):
    """Warp the flat logo onto the right panel with the photo's perspective and blend it in."""
    flat = np.float32([(0, 0), (FLAT_W, 0), (FLAT_W, FLAT_H), (0, FLAT_H)])
    to_photo = cv2.getPerspectiveTransform(flat, PANEL)
    to_flat = np.linalg.inv(to_photo)
    c = cv2.perspectiveTransform(np.float32([[LOGO_CENTRE]]), to_flat)[0, 0]
    # logo size in flat units: photo height measured along the panel near the centre
    top = cv2.perspectiveTransform(np.float32([[[c[0], c[1] - 50]]]), to_photo)[0, 0]
    bot = cv2.perspectiveTransform(np.float32([[[c[0], c[1] + 50]]]), to_photo)[0, 0]
    h_flat = LOGO_PHOTO_H * 100 / np.linalg.norm(bot - top)
    lh, lw = logo_rgba.shape[:2]
    w_flat = h_flat * lw / lh
    # logo image -> flat -> photo
    sx, sy = w_flat / lw, h_flat / lh
    logo_to_flat = np.float32([[sx, 0, c[0] - w_flat / 2], [0, sy, c[1] - h_flat / 2], [0, 0, 1]])
    M = to_photo @ logo_to_flat
    size = (photo.shape[1], photo.shape[0])
    warped = cv2.warpPerspective(logo_rgba, M, size, flags=cv2.INTER_AREA, borderValue=(0, 0, 0, 0))
    warped = cv2.GaussianBlur(warped, (0, 0), 0.9)   # match the photo's softness
    a = warped[..., 3:4].astype(np.float32) / 255
    out = photo.astype(np.float32) * (1 - a) + warped[..., :3].astype(np.float32) * a
    return out.clip(0, 255).astype(np.uint8)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    OUT.mkdir(exist_ok=True)
    svg = OUT / "masmax_logo_gold.svg"
    svg.write_text(gold_svg())
    png = OUT / "masmax_logo_gold.png"
    render_png(svg, png, PNG_HEIGHT)

    photo = cv2.imread(sys.argv[1])
    logo = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
    mock = place_logo(remove_star(photo), logo)
    cv2.imwrite(str(OUT / "sash_mockup.png"), mock)
    print("wrote", svg, png, OUT / "sash_mockup.png")


if __name__ == "__main__":
    main()
