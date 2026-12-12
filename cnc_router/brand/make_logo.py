"""MASMAX brand logo (wordmark) for the CNC router: PNG files for the video, renders, decals and documents.
Run:  python3 make_logo.py
  MASMAX_logo.png        transparent background, dark text   (documents, light backgrounds)
  MASMAX_logo_white.png  transparent background, white text  (dark backgrounds)
  MASMAX_badge.png       nameplate: dark plate, white/orange text, rounded corners (machine decals, video corner)
  MASMAX_badge_mirror.png the same, mirrored (decal texture seen from the back side of a plane)
  MASMAX_title_card.png  1920x1080 intro/outro card
Font: Inter Display Black Italic (SIL Open Font License)."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf"
FONT_T = "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf"
ORANGE, NAVY, WHITE, PLATE = (242, 128, 20, 255), (16, 30, 54, 255), (255, 255, 255, 255), (20, 24, 30, 255)
SS = 4                                            # supersampling

def wordmark(c1, c2, c_tag, h=300, tag="CNC MACHINES"):
    """Wordmark 'MAS' + 'MAX' (2 colours), orange cutter stripes in front, tagline under. Returns RGBA image of height ~h*1.45."""
    f = ImageFont.truetype(FONT, h * SS); ft = ImageFont.truetype(FONT_T, int(h * 0.24) * SS)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w1 = tmp.textlength("MAS", font=f); w2 = tmp.textlength("MAX", font=f)
    asc, desc = f.getmetrics()
    stripe_w = int(h * 0.62 * SS)
    W = int(stripe_w + w1 + w2 + h * 0.25 * SS); Ht = int(h * 1.55 * SS)
    im = Image.new("RGBA", (W, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cap = int(h * 0.73 * SS)                     # cap height of the font (approx.)
    y_top = int(h * 0.12 * SS); y_base = y_top + cap
    sk = int(cap * 0.21)                          # italic slant offset over the cap height
    for k, (x, wd) in enumerate([(0.00, 0.13), (0.19, 0.13), (0.38, 0.13)]):   # 3 slanted stripes = router bit flutes / speed lines
        x0 = int(x * h * SS); x1 = int((x + wd) * h * SS)
        top = y_top + int(k * cap * 0.0)
        d.polygon([(x0 + sk, y_top), (x1 + sk, y_top), (x1, y_base), (x0, y_base)], fill=ORANGE)
    xt = stripe_w
    bb = f.getbbox("M"); yoff = y_top - bb[1]
    d.text((xt, yoff), "MAS", font=f, fill=c1)
    d.text((xt + w1, yoff), "MAX", font=f, fill=c2)
    # tagline, letter-spaced, right-aligned under the word
    sp = int(h * 0.11 * SS); letters = list(tag)
    tw = sum(tmp.textlength(ch, font=ft) for ch in letters) + sp * (len(letters) - 1)
    x = xt + w1 + w2 - tw - h * 0.05 * SS; y = y_base + int(h * 0.16 * SS)
    d.rectangle([xt + int(h * 0.02 * SS), y + int(h * 0.11 * SS), x - h * 0.12 * SS, y + int(h * 0.15 * SS)], fill=c_tag)
    for ch in letters:
        d.text((x, y), ch, font=ft, fill=c_tag); x += tmp.textlength(ch, font=ft) + sp
    im = im.crop(im.getbbox())
    return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)

def badge(h=300):
    wm = wordmark(WHITE, ORANGE, (200, 205, 212, 255), h)
    pad = int(h * 0.32)
    W, H = wm.width + 2 * pad, wm.height + 2 * pad
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = int(h * 0.18 * SS)
    d.rounded_rectangle([0, 0, W * SS - 1, H * SS - 1], r, fill=(150, 155, 162, 255))                   # brushed-aluminium rim
    e = int(h * 0.05 * SS)
    d.rounded_rectangle([e, e, W * SS - 1 - e, H * SS - 1 - e], r - e, fill=PLATE)
    im = im.resize((W, H), Image.LANCZOS)
    im.alpha_composite(wm, (pad, pad))
    return im

if __name__ == "__main__":
    wordmark(NAVY, ORANGE, NAVY).save(os.path.join(HERE, "MASMAX_logo.png"))
    wordmark(WHITE, ORANGE, WHITE).save(os.path.join(HERE, "MASMAX_logo_white.png"))
    b = badge(); b.save(os.path.join(HERE, "MASMAX_badge.png")); b.transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(HERE, "MASMAX_badge_mirror.png"))
    # title card
    card = Image.new("RGBA", (1920, 1080), (14, 18, 26, 255)); d = ImageDraw.Draw(card)
    for y in range(1080):                                          # soft vertical gradient
        g = int(14 + 18 * (1 - abs(y - 540) / 540)); d.line([(0, y), (1919, y)], fill=(g, g + 4, g + 12, 255))
    wm = wordmark(WHITE, ORANGE, (190, 196, 206, 255), 230)
    card.alpha_composite(wm, ((1920 - wm.width) // 2, (1080 - wm.height) // 2 - 40))
    card.convert("RGB").save(os.path.join(HERE, "MASMAX_title_card.png"))
    print("logo files written")
