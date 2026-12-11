"""Quick still renders of the environment for checking against the references.
Usage: python test_still.py <view> <out.jpg> [samples] [scale%]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from kp import common as C, scene as S, factory as F

args = [a for a in sys.argv[1:] if not a.startswith("--")]
view, out = args[0], args[1]
samples = int(args[2]) if len(args) > 2 else 16
pct = int(args[3]) if len(args) > 3 else 50

S.reset()
S.render_settings(samples=samples)
bpy.context.scene.render.resolution_percentage = pct
S.sky_and_sun(32, 90)
M = C.M()
F.build_hall(M)
F.floor_markings(M)
F.build_reception(M)
F.build_paint_annex(M)
F.build_exterior(M)

views = {
    "hall_f3": ((22, 6, 1.7), (24, 25, 3.2), 24),
    "hall_long": ((2, 12, 2.0), (40, 13, 2.5), 20),
    "identity": ((18.6, -4.0, 1.7), (18.6, 0, 2.0), 28),
    "aerial": ((-120, -260, 120), (25, 0, 0), 28),
    "facade": ((10, -60, 12), (22, -3, 3), 30),
}
loc, tgt, lens = views[view]
cam = S.camera("cam", lens=lens, loc=loc)
S.look_at(cam, tgt)
bpy.context.scene.camera = cam
bpy.context.scene.render.filepath = out
t = time.time()
bpy.ops.render.render(write_still=True)
print("RENDER_TIME", view, round(time.time() - t, 1))
