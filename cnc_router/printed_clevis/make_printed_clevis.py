"""PC-18  3D-PRINTED roller clevis (test / stage-1 alternative to the steel clevis SM-18), Kobra 3 Max, PETG (or ASA).

Drop-in on the same mounting: 2x M8 base bolts at y = ±27, same rolling-face / axle / base frame as SM-18:
  rolling face z = 0, axle along x at z = 15, base outer face at z = 38 - SHORT, travel along y.
Changes for plastic (creep is the enemy, not strength):
  * box section: two 7 mm legs + two end walls + 5.5 mm base, all around the 2 bearings (SM-18 is an open U, 4 mm legs)
  * ROUND axle hole (no slot): preload is set with steel SHIMS between the base and the carrier plate.
    The part is printed SHORT = 1.5 mm low, so shims 0 ... 3.5 mm give -1.5 ... +2 mm, the same range as the SM-18 slots.
  * every clamp load goes through STEEL: axle sleeves (tube 14x2, ID 10, L 7.1) in both legs, base sleeves (tube 12x1.5, L 5.4)
    in both bolt holes. The plastic only locates them, so the bolts cannot relax by crushing plastic.
  * the axle head and the nut washer sit in 2.6 mm counterbores in the legs, so the SAME axle as SM-18 is used
    (HW-12 M10x40 button head, head at x = -15, washer + nut from x = +15) and nothing outside the unit moves.
Print: base face DOWN, no supports. Frame of the STL: base outer face on z = 0."""
import os, sys, json
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import params as P, lib

SHORT = 1.5                       # printed this much low; shims restore it (and add preload)
AX = P.RU["ax"]                   # 15 axle height above the rolling face
ZB = P.RU["h"] - SHORT            # 36.5 base outer face
BR = P.BRG["D"] / 2               # 15 bearing radius
ZI = AX + BR + 1.0                # 31.0 base inner face (1 mm over the bearings)
IW = 2 * P.BRG["B"] + 2 * 1.5 + 0.2   # 21.2 inside width: 2 bearings + 2 spacer washers 1.5 + 0.2
LT = 7.0                          # leg thickness
W = IW + 2 * LT                   # 35.2 overall width (SM-18: 30)
L = 76.0                          # base length along travel (same as SM-18)
YB = 19.0                         # box (legs + end walls) half-length; bolt heads at y = 27 clear it
YC = BR + 0.6                     # 15.6 cavity half-length around the bearings
Z0 = 4.0                          # legs end 4 mm above the rolling face (as SM-18)
XH = P.RU["w"] / 2                # 15: axle head face / nut washer face, same as SM-18
CB = dict(head=19.0, nut=21.0)    # counterbores (button head Ø17.5; washer DIN 125 M10 Ø20)
SLV_AX = dict(od=14.0, id=10.0, L=XH - IW / 2 + 0.1, hole=14.1)   # 4.5: axle sleeve, steel tube 14x2, press fit
SLV_B = dict(od=12.0, id=9.0, L=ZB - ZI + 0.1, hole=12.2)  # 5.6: base-bolt sleeve, steel tube 12x1.5, sticks out 0.1 on the bolt-head side

def clevis():
    """Unit frame (same as SM-18 in assembly.roller): rolling face z = 0, axle along x at z = 15, base outer face z = ZB."""
    base = lib.box(-W / 2, -L / 2, ZI, W / 2, L / 2, ZB)
    boxp = lib.box(-W / 2, -YB, Z0, W / 2, YB, ZI)
    s = base.union(boxp).cut(lib.box(-IW / 2, -YC, Z0 - 1, IW / 2, YC, ZI))
    s = s.cut(cq.Workplane("YZ").circle(SLV_AX["hole"] / 2).extrude(W + 2).translate((-W / 2 - 1, 0, AX)))
    s = s.cut(cq.Workplane("YZ").circle(CB["head"] / 2).extrude(W / 2 - XH + 1).translate((-W / 2 - 1, 0, AX)))
    s = s.cut(cq.Workplane("YZ").circle(CB["nut"] / 2).extrude(W / 2 - XH + 1).translate((XH, 0, AX)))
    for y in (-P.RU["bolt_dy"], P.RU["bolt_dy"]):
        s = s.cut(lib.cyl_z(SLV_B["hole"] / 2, ZI - 1, ZB + 1, 0, y))
    # 1 mm chamfer on the outer vertical box edges (no sharp corners to warp / lift)
    return s

def axle():
    """The standard SM-18 axle HW-12 (M10x40 button head, nut at grip 32), local frame as in assembly.roller."""
    return lib.hex_bolt_z(10.0, 40.0, grip=32.0, button=True)

def sleeves():
    out = []
    for sx in (-1, 1):
        x0 = -XH if sx < 0 else IW / 2 - 0.1
        out.append(cq.Workplane("YZ").circle(SLV_AX["od"] / 2).circle(SLV_AX["id"] / 2).extrude(SLV_AX["L"]).translate((x0, 0, AX)))
    for y in (-P.RU["bolt_dy"], P.RU["bolt_dy"]):
        out.append(lib.cyl_z(SLV_B["od"] / 2, ZB - SLV_B["L"], ZB, 0, y).cut(lib.cyl_z(SLV_B["id"] / 2, ZI - 1, ZB + 1, 0, y)))
    return out

def print_pose(s):
    """Base outer face down on the bed (z = 0), part centred."""
    return s.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, ZB))

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "stl"), exist_ok=True); os.makedirs(os.path.join(HERE, "step"), exist_ok=True)
    c = clevis()
    cq.exporters.export(print_pose(c), os.path.join(HERE, "stl", "PC-18_printed_clevis.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(c, os.path.join(HERE, "step", "PC-18_printed_clevis.step"))
    a = cq.Assembly(name="PC-18_unit")
    a.add(c, name="PC-18", color=cq.Color(0.95, 0.55, 0.1))
    for k, sl in enumerate(sleeves()): a.add(sl, name=f"sleeve{k}", color=cq.Color(0.6, 0.6, 0.65))
    for k, dx in enumerate((-P.BRG["B"] / 2 - 0.5, P.BRG["B"] / 2 + 0.5)):
        a.add(lib.ball_bearing_z().rotate((0, 0, 0), (0, 1, 0), 90).translate((dx, 0, AX)), name=f"brg{k}", color=cq.Color(0.2, 0.3, 0.7))
    a.add(axle().rotate((0, 0, 0), (0, 1, 0), 90).translate((-P.RU["w"] / 2, 0, AX)), name="axle", color=cq.Color(0.7, 0.7, 0.7))
    a.export(os.path.join(HERE, "step", "PC-18_roller_unit.step"))
    v = c.val().Volume()
    info = dict(W=W, L=L, ZB=ZB, ZI=ZI, IW=IW, LT=LT, SHORT=SHORT, volume_cm3=v / 1000, mass_petg_g=v / 1000 * 1.27, axle="HW-12 M10x40 (unchanged)",
                sleeve_axle=SLV_AX, sleeve_base=SLV_B)
    json.dump(info, open(os.path.join(HERE, "pc_info.json"), "w"), indent=1)
    print(json.dumps(info))
