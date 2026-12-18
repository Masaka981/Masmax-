"""Render frames of the KP MOTORS film.

python render.py --frames 1-5280 [--step 1] [--pct 100] [--samples 24] [--out ../renders/frames]
python render.py --frames 100,900,1500 --pct 50 --out ../renders/checks
python render.py --frames 3121-3300 --camera CAM_SAW_wide --out ../renders/ins_saw   # inserted shot
python render.py --frames 1-5280 --budget 6900     # stop cleanly before ~1 h 55 min; rerun to continue

Existing frames are skipped, so an interrupted render can simply be restarted.
"""
import sys, os, argparse, time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def parse_frames(spec, step):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1, step))
        else:
            out.append(int(part))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "blender", "kp_motors_film.blend"))
    ap.add_argument("--frames", required=True)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--pct", type=int, default=100)
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(ROOT, "renders", "frames"))
    ap.add_argument("--res", default="", help="WxH override, e.g. 1280x720")
    ap.add_argument("--fast", action="store_true", help="fewer light bounces")
    ap.add_argument("--camera", default="", help="render through this camera (ignores the shot markers), e.g. CAM_SAW_wide")
    ap.add_argument("--budget", type=float, default=0, help="stop cleanly before this many seconds (resume later)")
    a = ap.parse_args([x for x in sys.argv[1:] if x != "--"])
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    sc = bpy.context.scene
    sc.render.resolution_percentage = a.pct
    if a.samples:
        sc.cycles.samples = a.samples
    if a.threads:
        sc.render.threads_mode = "FIXED"; sc.render.threads = a.threads
    if a.res:
        w, h = a.res.lower().split("x")
        sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
    if a.fast:
        sc.cycles.diffuse_bounces = 1
        sc.cycles.glossy_bounces = 1
        sc.cycles.max_bounces = 4
        sc.cycles.adaptive_threshold = 0.08
    if a.camera:
        for mk in list(sc.timeline_markers):
            sc.timeline_markers.remove(mk)
        sc.camera = bpy.data.objects[a.camera]
    os.makedirs(a.out, exist_ok=True)
    t0, last = time.time(), 0.0
    for f in parse_frames(a.frames, a.step):
        path = os.path.join(a.out, f"f{f:05d}.jpg")
        if os.path.exists(path):
            continue
        if a.budget and time.time() - t0 + 1.5 * last > a.budget:
            print(f"BUDGET reached before frame {f}", flush=True)
            break
        t = time.time()
        sc.frame_set(f)
        tmp = os.path.join(a.out, f"_tmp_f{f:05d}.jpg")      # written whole, then renamed: no half frames
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, path)
        last = time.time() - t
        print(f"FRAME {f} {last:.1f}s", flush=True)


if __name__ == "__main__":
    main()
