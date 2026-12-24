"""Step pictures for the MASMAX assembly guide: in every picture the parts fitted in THIS step are in colour,
the parts fitted before are light grey. Exploded views carry part-number labels.
Run from cnc_router/cad:  xvfb-run -a python3 assembly_guide_images.py   -> ../renders/assembly_guide/*.png + labels.json"""
import os, json
import numpy as np
import params as P, assembly as A
import render as RD

OUTD = os.path.join(RD.OUT, "assembly_guide"); os.makedirs(OUTD, exist_ok=True)
RD.OUT = OUTD                                                     # render() writes into OUT
STUDIO = ((1.0, 1.0, 1.0), (0.80, 0.83, 0.88))
S = (1800, 1200)
ALL = A.build()
LBL = {}

def ghost(new_ids):
    def f(it, a):
        if id(it) not in new_ids:
            pr = a.GetProperty(); pr.SetColor(0.80, 0.82, 0.86); pr.SetSpecular(0.0); pr.SetAmbient(0.45); pr.SetDiffuse(0.5); pr.SetOpacity(0.28)
    return f

def shot(fn, new, ctx=(), view=(1.0, -1.25, 0.75), zoom=1.0, explode=0.0, labels=False):
    new = list(new); insts = list(ctx) + new
    lab = RD.pn_labels(new, explode) if labels else None
    _, l2 = RD.render(insts, fn, view=view, size=S, zoom=zoom, explode=explode, floor=False, bg=STUDIO,
                      style=ghost({id(i) for i in new}) if ctx else None, labels=lab)
    LBL[fn] = l2; print("rendered", fn, len(new), "new +", len(ctx), "fitted", flush=True)

def sel(sa=None, pns=None, xneg=None, tag=None, src=ALL, exclude=()):
    out = []
    for i in src:
        if sa and i.sa not in (sa if isinstance(sa, tuple) else (sa,)): continue
        if pns and i.pn not in pns: continue
        if tag is not None and i.tag != tag: continue
        if xneg is True and i.t[0] > P.X_MID: continue
        if i.pn in exclude: continue
        out.append(i)
    return out

RAIL = ("FR-14", "FB-04", "BP-09", "PP-04", "PP-08", "BP-19", "AL-04")
frame_base = sel(A.SA_FRAME, exclude=RAIL)
rails = sel(A.SA_FRAME, pns=RAIL)
bed = sel(A.SA_BED)
BOX = ("SM-01", "SM-04", "SM-08", "SM-12", "SM-14", "SM-17", "AN-01", "AN-04")
BEAM = ("FR-10", "AN-05", "SM-23")
YDRV = ("SM-02", "SM-03", "BP-25", "BP-08", "PP-07")
g = sel(A.SA_GANTRY)
box_l = [i for i in g if i.pn in BOX and i.t[0] < P.X_MID]
box_all = [i for i in g if i.pn in BOX]
beam = [i for i in g if i.pn in BEAM]
ru_g = [i for i in g if i.tag == "RU"]
ydrv = [i for i in g if i.pn in YDRV or (i.pn in ("BP-06", "PP-02") and i.tag == "Y")]
xdrv = [i for i in g if i not in box_all + beam + ru_g + ydrv]
xc = sel(A.SA_XCAR)
z = sel(A.SA_Z)
zcol = [i for i in z if i.pn in ("FR-13", "FB-03")]
zrest = [i for i in z if i not in zcol]

# 1 frame, 2 rails + racks, 3 bed
shot("01_frame.png", frame_base)
shot("02_rails_racks.png", rails, frame_base)
shot("03_bed.png", bed, frame_base + rails)
# 4 roller unit (exploded along the axle)
one = A.roller((0, 0, 0), (0, 0, 1), (1, 0, 0), "RU")
for i in one:
    i.ex = np.zeros(3) if i.pn == "SM-18" else np.array([0.0, (110.0 if i.pn == "HW-12" else (-45.0 if i.t[1] < 0 else 45.0)), -35.0])
shot("04_roller_exploded.png", one, view=(1.0, -0.7, -0.45), zoom=0.9, explode=1.0, labels=True)
shot("04b_roller.png", one, view=(1.0, -0.7, -0.45), zoom=0.9)
# 5.1 side box (left), assembled + exploded
shot("05a_side_box.png", box_l, view=(1.0, -1.1, 0.7))
shot("05a_side_box_exploded.png", box_l, view=(1.0, -1.1, 0.7), explode=1.0, labels=True)
# 5.2 beam
shot("05b_beam.png", beam, frame_base + rails + bed + box_all)
# 5.3 Y roller units (left box, seen from below-front)
rl = [i for i in ru_g if i.t[0] < P.X_MID]
near_rail = [i for i in rails if i.pn == "FR-14" and i.t[0] < P.X_MID]
shot("05c_y_rollers.png", rl, box_l, view=(1.0, -0.7, -0.35), zoom=1.0)
# 5.4 Y drive (left)
yl_d = [i for i in ydrv if i.t[0] < P.X_MID]
rack_l = [i for i in rails if i.pn in ("BP-09", "FB-04") and i.t[0] < P.X_MID and abs(i.t[1] - (P.TRAVEL_Y / 2 + P.FOOT_C_FROM_TOOL)) < 700]
shot("05d_y_drive.png", yl_d, box_l + rl, view=(-1.0, -0.9, 0.35))
shot("05d_y_drive_exploded.png", yl_d, view=(-1.0, -0.9, 0.35), explode=0.6, labels=True)
# 5.5 X screw + motor
shot("05e_x_drive.png", xdrv, box_all + beam + ru_g + ydrv, view=(1.0, -1.25, 0.6))
# 6 X carriage (+ Z column on its spine)
shot("06_x_carriage.png", xc + zcol, box_all + beam + xdrv, view=(0.9, -1.3, 0.55))
shot("06_x_carriage_exploded.png", xc, view=(1.0, -1.4, 0.6), explode=0.6, labels=True, zoom=0.95)
# 7 Z axis
shot("07_z_axis.png", zrest, xc + zcol + beam, view=(0.9, -1.2, 0.45))
shot("07_z_axis_exploded.png", zrest, view=(-1.0, -1.3, 0.6), explode=0.5, labels=True, zoom=0.95)
# 8 complete
shot("08_complete.png", ALL, view=(1.0, -1.35, 0.75))
shot("08b_complete_rear.png", ALL, view=(-1.0, 1.2, 0.8))
json.dump({k: v for k, v in LBL.items()}, open(os.path.join(OUTD, "labels.json"), "w"))
print("done")
