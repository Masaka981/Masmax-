import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from kp import common as C, scene as S, vehicle as V
out = [a for a in sys.argv if a.endswith('.jpg')][0]
view = sys.argv[-1]
S.reset(); S.render_settings(samples=24); bpy.context.scene.render.resolution_percentage = 50
S.sky_and_sun(40, 60)
M = C.M()
C.plane("studio_floor", (40, 40), (0, 0, 0), C.mat("studio", (0.6, 0.6, 0.6), rough=0.6))
stage = {"f34":"boxvan","front":"boxvan","side":"boxvan","rear":"boxvan","chassis":"powertrain"}[view]
V.build_vehicle("kp", stage, "sand", M=M)
views = {"f34": ((4.6, -3.4, 1.5), (0, 0, 0.95), 50), "front": ((6, 0, 1.1), (0, 0, 1.0), 70),
         "side": ((0, -6.5, 1.1), (0, 0, 1.0), 50), "rear": ((-4.5, 3.2, 1.8), (0, 0, 1.0), 50),
         "chassis": ((3.2, -2.6, 1.8), (0, 0, 0.4), 45)}
loc, tgt, lens = views[view]
cam = S.camera("cam", lens=lens, loc=loc); S.look_at(cam, tgt); bpy.context.scene.camera = cam
bpy.context.scene.render.filepath = out
t=time.time(); bpy.ops.render.render(write_still=True); print("RT", time.time()-t)
