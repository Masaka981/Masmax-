"""Short preview MP4: the opening frames rendered so far, then one captioned still per stage.

python3 preview.py --clip 150   # uses renders/frames/f00001..f00150 + renders/preview_stills/
"""
import os, sys, argparse, subprocess
from PIL import Image
import post

ROOT = post.ROOT
STILLS = os.path.join(ROOT, "renders", "preview_stills")
W, H, FPS = post.W, post.H, post.FPS

# still frame -> index into post.build_overlays() (0 title, 1 motto, 2..10 stages, 11 end card)
PLAN = [(1250, 1), (1800, 2), (2000, 3), (2600, 4), (2820, 5), (3350, 6), (3750, 7),
        (4000, 8), (4300, 8), (4660, 9), (4900, 10), (5100, 10), (5250, 11)]
HOLD = 75  # frames per still (2.5 s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", type=int, default=150)
    ap.add_argument("--out", default=os.path.join(ROOT, "renders", "KP_MOTORS_preview.mp4"))
    a = ap.parse_args()
    O = post.build_overlays()
    seq = []  # (image, overlay, alpha)
    for f in range(1, a.clip + 1):
        im = Image.open(os.path.join(post.FRAMES, f"f{f:05d}.jpg")).convert("RGB").resize((W, H), Image.LANCZOS)
        al = min(1.0, max(0.0, (f - 20) / 12), max(0.0, (a.clip - 8 - f) / 12))
        seq.append((im, O[0][2], al))
    for fr, oi in PLAN:
        src = Image.open(os.path.join(STILLS, f"f{fr:05d}.jpg")).convert("RGB")
        for k in range(HOLD):
            z = 1.0 + 0.05 * k / HOLD          # slow push-in
            cw, ch = src.width / z, src.height / z
            x0, y0 = (src.width - cw) / 2, (src.height - ch) / 2
            im = src.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
            al = min(1.0, k / 10, (HOLD - 1 - k) / 10)
            seq.append((im, O[oi][2], al))
    n = len(seq)
    wav = os.path.splitext(a.out)[0] + ".wav"
    post.soundtrack(wav, n)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, (im, ov, al) in enumerate(seq):
        im = im.convert("RGBA")
        if al > 0:
            o = ov.copy(); o.putalpha(o.getchannel("A").point(lambda v: int(v * al)))
            im.alpha_composite(o)
        # dip to black between stills and at both ends
        if i >= a.clip:
            k = (i - a.clip) % HOLD
            d = min(1.0, k / 6, (HOLD - 1 - k) / 6)
        else:
            d = min(1.0, i / 20, (a.clip - 1 - i) / 6)
        if d < 1:
            im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, max(0.0, d))
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed")
    os.remove(wav)
    print("wrote", a.out, n, "frames")


if __name__ == "__main__":
    main()
