import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from kp import common as C, scene as S, people as P
out = sys.argv[-1]
S.reset(); S.render_settings(samples=24); bpy.context.scene.render.resolution_percentage = 50
S.sky_and_sun(40, 60)
M = C.M()
C.plane("floor", (40, 40), (0, 0, 0), C.mat_concrete_floor())
specs = [("coverall","white",True,"stand"),("shopcoat","none",False,"work_bench"),("whitecoat","none",True,"tablet"),
         ("office","cap",False,"hand_chin"),("welder","welding",False,"crouch"),("painter","hood",False,"spray"),
         ("coverall","yellow",True,"point"),("tshirt","cap",False,"arms_crossed")]
for i,(o,h,v,ps) in enumerate(specs):
    J = P.person(f"p{i}", (0, (i-3.5)*0.9, 0), rot_z=math.radians(200), outfit=o, skin=i, helmet=h, vest=v, glasses=(i%2==0), M=M, seed=i)
    P.apply_pose(J, ps)
    if ps=="tablet": P.add_prop_tablet(J, M)
cam = S.camera("cam", lens=40, loc=(-7.5, -2.0, 1.5)); S.look_at(cam, (0, 0, 0.95)); bpy.context.scene.camera = cam
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
