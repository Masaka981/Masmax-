"""Generate 2D textures used by the 3D scene (run with any Python that has Pillow).

Outputs go to blender/textures/:
  logo_emblem.png      circular crop of the official KP emblem (reference B1)
  flag_tanzania.png    national flag, 2:3, official geometry
  portrait_*.png       placeholder cards for the official portraits (replace with the real photos)
  plaque_*.png         name plaques under the portraits
  sign_*.png           wall signs and safety signs
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "blender", "textures")
os.makedirs(OUT, exist_ok=True)
FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_S = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def logo():
    src = Image.open(os.path.join(ROOT, "references", "branding", "B1_chrome_emblem.jpg")).convert("RGB")
    cx, cy, r = 800, 360, 176
    crop = src.crop((cx - r, cy - r, cx + r, cy + r)).resize((1024, 1024), Image.LANCZOS)
    mask = Image.new("L", crop.size, 0)
    ImageDraw.Draw(mask).ellipse((6, 6, 1018, 1018), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    out = crop.copy()
    out.putalpha(mask)
    out.save(os.path.join(OUT, "logo_emblem.png"))


def flag():
    # United Republic of Tanzania: 2:3; green upper hoist triangle, blue lower fly triangle,
    # black diagonal band with yellow fimbriation from lower hoist to upper fly.
    W, H = 1500, 1000
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    green, blue, black, yellow = (30, 181, 58), (0, 163, 221), (0, 0, 0), (252, 209, 22)
    d.polygon([(0, 0), (W, 0), (0, H)], fill=green)
    d.polygon([(W, 0), (W, H), (0, H)], fill=blue)
    import math
    L = math.hypot(W, H)
    def band(half, col):
        # band perpendicular half-width 'half' (pixels) around the diagonal (0,H)-(W,0)
        nx, ny = H / L, W / L  # unit normal of the diagonal
        p = [(0 - nx * half, H - ny * half), (W - nx * half, 0 - ny * half),
             (W + nx * half, 0 + ny * half), (0 + nx * half, H + ny * half)]
        d.polygon(p, fill=col)
    band(H * 0.245, yellow)
    band(H * 0.18, black)
    im.save(os.path.join(OUT, "flag_tanzania.png"))


def portrait_placeholder(name, title_sw, fname):
    W, H = 800, 1000
    im = Image.new("RGB", (W, H), (38, 40, 44))
    d = ImageDraw.Draw(im)
    for y in range(H):  # soft studio gradient
        c = int(52 - 22 * abs(y - H * 0.4) / H)
        d.line([(0, y), (W, y)], fill=(c, c + 2, c + 6))
    d.rectangle((40, 40, W - 40, H - 40), outline=(120, 110, 80), width=3)
    f1, f2, f3 = font(FONT_S, 40), font(FONT_R, 30), font(FONT_R, 26)
    def centre(y, text, f, col):
        w = d.textlength(text, font=f)
        d.text(((W - w) / 2, y), text, font=f, fill=col)
    centre(380, "OFFICIAL PORTRAIT", f1, (215, 200, 150))
    centre(450, name, f2, (230, 230, 230))
    centre(500, title_sw, f3, (180, 180, 180))
    centre(860, "(official photograph to be inserted)", f3, (120, 120, 120))
    im.save(os.path.join(OUT, fname))


def portrait_photo(src, fname):
    """Official portrait supplied by the client: crop to the 4:5 frame, upscale, light sharpening, cream mat."""
    from PIL import ImageFilter
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if w / h > 0.8:                      # too wide: crop the sides around the centre
        nw = int(h * 0.8); x0 = (w - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h))
    else:                                # too tall: keep the top (head and shoulders)
        nh = int(w / 0.8)
        im = im.crop((0, 0, w, nh))
    W, H, b = 800, 1000, 34
    ph = im.resize((W - 2 * b, H - 2 * b), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    out = Image.new("RGB", (W, H), (236, 230, 214))
    out.paste(ph, (b, b))
    out.save(os.path.join(OUT, fname))


def number_plates():
    """Tanzanian-style registration plates (generic, fictitious number): white front, yellow rear."""
    for fname, bg in (("plate_front.png", (245, 245, 240)), ("plate_rear.png", (250, 205, 20))):
        W, H = 1040, 220
        im = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 6, W - 6, H - 6), radius=22, outline=(15, 15, 15), width=8)
        f = font(FONT_B, 150)
        t = "T 347 DKP"
        w = d.textlength(t, font=f)
        d.text(((W - w) / 2, 22), t, font=f, fill=(15, 15, 15))
        im.save(os.path.join(OUT, fname))


def vmc_hmi():
    """Machining-centre control screen: program listing, axis readout, spindle load and toolpath."""
    W, H = 800, 600
    im = Image.new("RGB", (W, H), (14, 20, 30))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 48), fill=(20, 70, 140))
    f1, f2, f3 = font(FONT_B, 28), font(FONT_R, 21), font(FONT_B, 34)
    d.text((16, 9), "KP-VMC 850   AUTO   O1024 BRACKET", font=f1, fill=(255, 255, 255))
    d.rectangle((W - 150, 8, W - 14, 40), fill=(40, 190, 90)); d.text((W - 136, 10), "RUNNING", font=f2, fill=(0, 0, 0))
    for i, (ax, v) in enumerate((("X", "-112.450"), ("Y", "  36.200"), ("Z", " -8.000"))):
        y = 66 + i * 52
        d.text((20, y), ax, font=f3, fill=(120, 200, 255)); d.text((70, y), v, font=f3, fill=(235, 240, 245))
    lines = ["N110 G01 X-112.45 Y36.2 F900", "N120 G02 X-96.0 Y52.6 R16.4", "N130 G01 Y88.0", "N140 G03 X-80.0 Y104.0 R16.0",
             "N150 G01 X40.0", "N160 G00 Z25.0", "N170 M09", "N180 M30"]
    for i, t in enumerate(lines):
        y = 236 + i * 32
        if i == 1:
            d.rectangle((14, y - 2, 390, y + 26), fill=(60, 80, 30))
        d.text((20, y), t, font=f2, fill=(230, 235, 240) if i != 1 else (255, 255, 160))
    d.text((20, 500), "SPINDLE 8500 rpm", font=f2, fill=(200, 210, 220))
    d.rectangle((20, 530, 380, 556), fill=(45, 58, 78)); d.rectangle((20, 530, 20 + 230, 556), fill=(40, 190, 90))
    d.text((20, 562), "LOAD 64 %   COOLANT ON", font=f2, fill=(200, 210, 220))
    # toolpath viewport
    d.rectangle((420, 66, W - 16, H - 16), fill=(8, 12, 18), outline=(60, 80, 110), width=2)
    d.rounded_rectangle((470, 140, W - 70, H - 90), radius=40, outline=(80, 90, 100), width=3)
    d.rounded_rectangle((495, 165, W - 95, H - 115), radius=28, outline=(40, 200, 255), width=4)
    d.line((495, 300, 560, 300, 560, 380), fill=(255, 200, 40), width=3)
    d.ellipse((553, 373, 567, 387), fill=(255, 80, 60))
    d.text((436, 76), "TOOLPATH  T03 D12 END MILL", font=f2, fill=(160, 180, 200))
    im.save(os.path.join(OUT, "vmc_hmi.png"))


def tablet_progress():
    """Supervisor tablet screen: assembly progress board."""
    W, H = 640, 440
    im = Image.new("RGB", (W, H), (18, 28, 44))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 54), fill=(20, 70, 140))
    f1, f2 = font(FONT_B, 30), font(FONT_R, 22)
    d.text((18, 10), "KP MOTORS  LINE STATUS", font=f1, fill=(255, 255, 255))
    rows = [("Chassis", 1.0), ("Wheels & hubs", 0.9), ("Powertrain", 0.75), ("Cab fit", 0.6), ("Paint", 0.82), ("QC", 0.4)]
    for i, (t, v) in enumerate(rows):
        y = 78 + i * 58
        d.text((18, y), t, font=f2, fill=(220, 225, 235))
        d.rectangle((250, y + 4, 600, y + 30), fill=(45, 58, 78))
        d.rectangle((250, y + 4, 250 + int(350 * v), y + 30), fill=(40, 190, 90) if v >= 0.75 else (240, 170, 30))
    im.save(os.path.join(OUT, "tablet_progress.png"))


def plaque(line1, line2, fname):
    W, H = 1200, 220
    im = Image.new("RGB", (W, H), (176, 141, 66))
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, W - 10, H - 10), outline=(110, 80, 30), width=6)
    f1, f2 = font(FONT_S, 50), font(FONT_R, 40)
    for y, t, f in ((40, line1, f1), (128, line2, f2)):
        w = d.textlength(t, font=f)
        d.text(((W - w) / 2, y), t, font=f, fill=(40, 28, 10))
    im.save(os.path.join(OUT, fname))


def sign(text_lines, fname, bg=(20, 60, 120), fg=(255, 255, 255), W=1600, H=400, size=120):
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    f = font(FONT_B, size)
    total = len(text_lines) * size * 1.15
    y = (H - total) / 2
    for t in text_lines:
        w = d.textlength(t, font=f)
        d.text(((W - w) / 2, y), t, font=f, fill=fg)
        y += size * 1.15
    im.save(os.path.join(OUT, fname))


def hv_sign():
    W, H = 800, 800
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.polygon([(400, 60), (760, 680), (40, 680)], fill=(250, 200, 0), outline=(0, 0, 0))
    d.polygon([(400, 120), (700, 650), (100, 650)], fill=(250, 200, 0), outline=(0, 0, 0), width=14)
    d.polygon([(420, 260), (330, 480), (400, 480), (360, 610), (480, 410), (410, 410), (470, 260)], fill=(0, 0, 0))
    f = font(FONT_B, 70)
    t = "HIGH VOLTAGE"
    d.text(((W - d.textlength(t, font=f)) / 2, 700), t, font=f, fill=(0, 0, 0))
    im.save(os.path.join(OUT, "sign_hv.png"))


def dash_screens():
    """Instrument cluster + centre touchscreen states for the QC interior shot (RHD KP van)."""
    W, H = 1080, 380
    im = Image.new("RGB", (W, H), (6, 9, 14)); d = ImageDraw.Draw(im)
    for r0, col in ((150, (30, 40, 55)), (146, (8, 12, 18))):
        d.ellipse((W / 2 - r0, H / 2 - r0 + 10, W / 2 + r0, H / 2 + r0 + 10), fill=col)
    d.arc((W / 2 - 140, H / 2 - 130, W / 2 + 140, H / 2 + 150), 140, 400, fill=(40, 160, 230), width=8)
    t = "0"; f = font(FONT_B, 120); w = d.textlength(t, font=f); d.text(((W - w) / 2, 105), t, font=f, fill=(240, 245, 250))
    t = "km/h"; f = font(FONT_R, 34); w = d.textlength(t, font=f); d.text(((W - w) / 2, 235), t, font=f, fill=(150, 170, 190))
    d.text((60, 60), "READY", font=font(FONT_B, 54), fill=(60, 220, 110))
    d.text((60, 140), "P", font=font(FONT_B, 90), fill=(240, 160, 40))
    d.text((60, 250), "ODO  12 km", font=font(FONT_R, 30), fill=(150, 170, 190))
    d.text((W - 330, 60), "BATTERY", font=font(FONT_R, 30), fill=(150, 170, 190))
    d.rounded_rectangle((W - 330, 110, W - 70, 160), 8, outline=(150, 170, 190), width=3)
    d.rectangle((W - 324, 116, W - 324 + int(248 * 0.98), 154), fill=(60, 220, 110))
    d.text((W - 330, 175), "98 %   180 km", font=font(FONT_B, 38), fill=(240, 245, 250))
    d.text((W - 330, 250), "MOTOR  28 \u00b0C", font=font(FONT_R, 30), fill=(150, 170, 190))
    im.save(os.path.join(OUT, "cluster.png"))
    items = ["High-voltage battery", "Drive motor & inverter", "Brake system", "Lights & indicators", "Steering", "12 V system"]
    for k, n_ok in enumerate((2, 4, 6)):
        W, H = 980, 600
        im = Image.new("RGB", (W, H), (10, 14, 20)); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 90), fill=(18, 52, 98))
        d.text((32, 18), "KP MOTORS", font=font(FONT_B, 48), fill=(255, 255, 255))
        d.text((W - 360, 30), "QC SYSTEM CHECK", font=font(FONT_B, 34), fill=(240, 160, 40))
        for i, it in enumerate(items):
            y = 120 + i * 62
            ok = i < n_ok
            d.text((60, y), it, font=font(FONT_R, 38), fill=(230, 235, 240))
            if ok:
                d.ellipse((W - 150, y - 2, W - 104, y + 44), fill=(40, 190, 90))
                d.line((W - 140, y + 22, W - 130, y + 34, W - 112, y + 8), fill=(255, 255, 255), width=6)
                d.text((W - 90, y + 2), "OK", font=font(FONT_B, 34), fill=(60, 220, 110))
            elif i == n_ok:
                d.arc((W - 150, y - 2, W - 104, y + 44), 0, 270, fill=(240, 160, 40), width=6)
            else:
                d.ellipse((W - 150, y - 2, W - 104, y + 44), outline=(70, 80, 90), width=4)
        if n_ok == len(items):
            d.rectangle((40, 510, W - 40, 580), fill=(30, 150, 70))
            t = "ALL SYSTEMS OK  \u2014  PASS"; f = font(FONT_B, 44); w = d.textlength(t, font=f)
            d.text(((W - w) / 2, 520), t, font=f, fill=(255, 255, 255))
        else:
            d.rectangle((40, 530, 40 + int((W - 80) * n_ok / len(items)), 560), fill=(40, 160, 230))
            d.rectangle((40, 530, W - 40, 560), outline=(70, 80, 90), width=3)
        im.save(os.path.join(OUT, f"syscheck_{k}.png"))


if __name__ == "__main__":
    logo()
    flag()
    SRC = os.path.join(OUT, "source")
    for fname, src, name, title in (("portrait_president.png", "portrait_president_src.webp", "H.E. Dr. Samia Suluhu Hassan",
                                     "Rais wa Jamhuri ya Muungano wa Tanzania"),
                                    ("portrait_nyerere.png", "portrait_nyerere_src.webp", "Mwalimu Julius K. Nyerere", "Baba wa Taifa")):
        if os.path.exists(os.path.join(SRC, src)):
            portrait_photo(os.path.join(SRC, src), fname)
        else:
            portrait_placeholder(name, title, fname)
    tablet_progress()
    vmc_hmi()
    number_plates()
    dash_screens()
    plaque("Mhe. Dkt. Samia Suluhu Hassan", "Rais wa Jamhuri ya Muungano wa Tanzania", "plaque_president.png")
    plaque("Mwalimu Julius Kambarage Nyerere", "Baba wa Taifa", "plaque_nyerere.png")
    sign(["KP MOTORS INDUSTRY"], "sign_facade.png", bg=(245, 245, 242), fg=(25, 25, 28), W=3000, H=400, size=230)
    sign(["KP MOTORS"], "sign_reception.png", bg=(28, 28, 30), fg=(235, 235, 235), W=2000, H=420, size=240)
    sign(["Built in Tanzania, by Tanzanians"], "sign_motto.png", bg=(28, 28, 30), fg=(210, 175, 90), W=2400, H=200, size=110)
    for name, txt in [("raw", "STAGE 1 · RAW MATERIALS"), ("cnc", "STAGE 2 · CNC MANUFACTURING"),
                      ("fab", "STAGE 3 · BODY FABRICATION"), ("weld", "STAGE 4 · ROBOTIC WELDING"),
                      ("mech", "STAGE 5 · MECHANICAL ASSEMBLY"), ("paint", "STAGE 6 · PAINT SHOP"),
                      ("final", "STAGE 7 · FINAL ASSEMBLY"), ("qc", "STAGE 8 · QUALITY CONTROL")]:
        sign([txt], f"sign_zone_{name}.png", bg=(18, 52, 98), W=2400, H=260, size=130)
    sign(["PPE REQUIRED", "Helmet · Glasses · Boots"], "sign_ppe.png", bg=(0, 110, 60), W=1200, H=600, size=110)
    hv_sign()
    print("textures written to", OUT)
