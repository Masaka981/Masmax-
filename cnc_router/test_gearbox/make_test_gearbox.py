"""3D-printed TEST gearbox (4:1 planetary) for the 86HS78 Y motor + 300 mm helical test rack m2 + test pinion.
Same output interface as the bought gearbox BP-25 (face, 4x M6 on PCD 70 at 45 deg, spigot D52, output D20 key 6),
so it bolts into the Y drive shelf SM-02 on the machine, or onto a bench test board.
Run from cnc_router/test_gearbox:  python3 make_test_gearbox.py   -> step/, stl/, png/, TG_check.txt
Frame of the gearbox: z = 0 at the output face (top of the cover, under the spigot), +z = output side, motor below."""
import os, sys, math, json
import cadquery as cq
from shapely import affinity
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import gears2d as G2
import params as P

# ------------------------------------------------------------------ parameters
m, ALPHA, BL = 2.0, 20.0, 0.12             # module, pressure angle, backlash per gear (printed: 0.10-0.15)
ZS, ZP, ZR, NP = 15, 15, 45, 3             # sun, planet, ring, planets -> i = 1 + ZR/ZS = 4.0
assert (ZS + ZR) % NP == 0 and ZR == ZS + 2 * ZP
RATIO = 1 + ZR / ZS
A_C = m * (ZS + ZP) / 2                    # planet centre radius 30
R_BODY = 52.5                              # housing radius (D105)
FACE = 20.0                                # gear face width
# axial stack (z)
Z_SPIG = 3.0                               # spigot D52 x 3 above the face
Z_COVER = -14.0                            # cover bottom / housing top
Z_NECK = -10.0                             # cover neck (D74 + 4 bosses) from -10 to 0, flange D105 below
Z_TP = (-23.0, -15.0)                      # carrier top plate
Z_PL = (-44.0, -24.0)                      # planets
Z_RING = (-44.5, -23.5)                    # ring teeth
Z_BR = (-50.0, -45.0)                      # carrier bottom ring (with the 3 posts up to Z_TP[0])
Z_FLOOR = (-60.0, -51.0)                   # housing floor = motor adapter; motor flange face at -60
Z_SUN = (-50.5, -23.5)                     # sun incl. hub (teeth on Z_PL)
SHAFT_D, SHAFT_TOP, KEY_OUT = 20.0, 40.0, 6.0
BRG_OUT = dict(name="6004-2RS", d=20.0, D=42.0, B=12.0)
BRG_PL = dict(name="625ZZ", d=5.0, D=16.0, B=5.0)
PIN_D = 5.0
M = P.NEMA34
FIT = 0.15                                 # printed clearance for bores / pockets (tune to your printer)

def cyl(r, z0, z1, x=0.0, y=0.0): return cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((x, y, z0))
def boxc(x0, y0, z0, x1, y1, z1): return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def poly_extrude(poly, z0, z1, twist=0.0):
    ext, holes = G2.to_wires(poly)
    wp = cq.Workplane("XY").polyline(ext).close()
    s = wp.twistExtrude(z1 - z0, twist) if twist else wp.extrude(z1 - z0)
    for h in holes:
        hs = cq.Workplane("XY").polyline(h).close()
        s = s.cut(hs.twistExtrude(z1 - z0, twist) if twist else hs.extrude(z1 - z0))
    return s.translate((0, 0, z0))
def keyway(r_bore, w, depth_from_axis, z0, z1, ang=0.0):
    k = boxc(0, -w / 2, z0, depth_from_axis, w / 2, z1)
    return k.rotate((0, 0, 0), (0, 0, 1), ang)

# ------------------------------------------------------------------ 2D profiles
SUN2 = G2.external(ZS, m, ALPHA, bl=BL)
PL2 = G2.external(ZP, m, ALPHA, bl=BL)
RING2 = G2.ring(ZR, m, R_BODY, ALPHA, bl=BL)

# ------------------------------------------------------------------ parts
def tg01_housing():
    """Housing with the ring gear and the motor adapter floor. Print floor down, no supports."""
    body = cyl(R_BODY, Z_FLOOR[1], Z_COVER)
    sq = cq.Workplane("XY").rect(M["sq"], M["sq"]).extrude(Z_FLOOR[1] - Z_FLOOR[0]).edges("|Z").fillet(6).translate((0, 0, Z_FLOOR[0]))
    h = body.union(sq).union(cyl(R_BODY, Z_FLOOR[0] + 4, Z_FLOOR[1]))
    h = h.cut(cyl(43.0, Z_FLOOR[1], Z_RING[0]))                       # bottom cavity (carrier bottom ring)
    h = h.cut(poly_extrude(G2.internal_space(ZR, m, ALPHA, bl=BL), Z_RING[0], Z_RING[1]))
    h = h.cut(cyl(43.0, Z_RING[1], Z_COVER + 0.01))                   # top cavity (carrier top plate)
    h = h.cut(cyl(10.0, Z_FLOOR[0] - 1, Z_FLOOR[1] + 1))               # motor shaft hole D20
    h = h.cut(cyl(M["pilot"] / 2 + 0.3, Z_FLOOR[0] - 1, Z_FLOOR[0] + M["pilot_h"] + 0.5))   # pilot recess D73.6
    b = M["bolt_sq"] / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * b, sy * b
            h = h.cut(cyl(2.75 + 0.1, Z_FLOOR[0] - 1, Z_FLOOR[1] - 1.0, x, y))          # M5 from the motor side
            ang = math.degrees(math.atan2(y, x))
            slot = boxc(-4.15, -4.15, -56.5, 30, 4.15, -52.3).rotate((0, 0, 0), (0, 0, 1), ang).translate((x, y, 0))
            h = h.cut(slot)                                                               # M5 nut slot from outside
    for k in range(6):                                                   # M4 heat-set inserts for the cover
        a = math.radians(30 + 60 * k)
        h = h.cut(cyl(2.8, Z_COVER - 9, Z_COVER + 1, 48.5 * math.cos(a), 48.5 * math.sin(a)))
    return h

def tg02_cover():
    """Cover = output face. Bearing 6004 pressed up against the lip, 4x M6 heat-set inserts on PCD 70 (same as BP-25).
    Print inner side (flange) down."""
    c = cyl(R_BODY, Z_COVER, Z_NECK).union(cyl(37.0, Z_NECK, 0))
    rb = 35.0 / math.sqrt(2)
    for sx in (-1, 1):
        for sy in (-1, 1): c = c.union(cyl(5.5, Z_NECK, 0, sx * rb, sy * rb))
    c = c.union(cyl(26.0, 0, Z_SPIG))
    c = c.cut(cyl(BRG_OUT["D"] / 2 - 0.05, Z_COVER - 1, 0))             # bearing pocket (press fit, 0.1 under)
    c = c.cut(cyl(19.0, -1, Z_SPIG + 1))                                 # lip D38 holds the outer race
    for sx in (-1, 1):
        for sy in (-1, 1): c = c.cut(cyl(4.0, -12.0, 0.1, sx * rb, sy * rb))   # M6 insert D8 x 12
    for k in range(6):
        a = math.radians(30 + 60 * k); x, y = 48.5 * math.cos(a), 48.5 * math.sin(a)
        c = c.cut(cyl(2.2, Z_COVER - 1, Z_NECK + 1, x, y))               # M4 clearance
    return c

def tg03_sun():
    s = poly_extrude(SUN2, Z_PL[0], Z_PL[1]).union(cyl(15.0, Z_SUN[0], Z_PL[0] + 0.01)).union(cyl(12.0, Z_PL[1] - 0.01, Z_SUN[1]))
    s = s.cut(cyl(M["shaft"] / 2 + FIT / 2, Z_SUN[0] - 1, Z_SUN[1] + 1))
    return s.cut(keyway(7, M["key"] + 0.2, 7 + 2.3 + 0.2, Z_SUN[0] - 1, Z_SUN[1] + 1))   # 5 mm key, hub groove 2.3

def tg04_planet():
    """Planet, 2x 625ZZ pressed in from both ends, runs on a D5 steel pin. Origin at its axis, z from Z_PL[0]."""
    p = poly_extrude(PL2, Z_PL[0], Z_PL[1])
    p = p.cut(cyl(3.0, Z_PL[0] - 1, Z_PL[1] + 1))
    p = p.cut(cyl(BRG_PL["D"] / 2 - 0.05, Z_PL[0] - 1, Z_PL[0] + BRG_PL["B"]))
    return p.cut(cyl(BRG_PL["D"] / 2 - 0.05, Z_PL[1] - BRG_PL["B"], Z_PL[1] + 1))

PL_ANG = [2 * math.pi * k / NP for k in range(NP)]
POST_ANG = [a + math.pi / NP for a in PL_ANG]

def tg05_carrier_out():
    """Carrier top plate + output shaft D20 (key 6), M8 through-bolt preloads the printed layers. Print plate down."""
    c = cyl(40.0, Z_TP[0], Z_TP[1]).union(cyl(12.5, Z_TP[1] - 0.01, -12.0)).union(cyl(SHAFT_D / 2, -12.01, SHAFT_TOP))
    for a in PL_ANG:
        x, y = A_C * math.cos(a), A_C * math.sin(a)
        c = c.union(cyl(4.0, Z_TP[0] - 1.0, Z_TP[0] + 0.01, x, y))       # thrust boss on the bearing inner race
        c = c.cut(cyl(PIN_D / 2 - 0.05, Z_TP[0] - 1.1, Z_TP[0] + 6.0, x, y))   # pin blind hole (press)
    for a in POST_ANG:
        x, y = A_C * math.cos(a), A_C * math.sin(a)
        c = c.cut(cyl(1.7, Z_TP[0] - 1, Z_TP[1] + 1, x, y)).cut(cyl(3.0, Z_TP[1] - 3.2, Z_TP[1] + 1, x, y))  # M3 c'bore
    c = c.cut(cyl(4.2, Z_TP[0] - 1, SHAFT_TOP + 1))                      # M8 through
    c = c.cut(cyl(7.2, Z_TP[0] - 1, Z_TP[0] + 8.5))                     # M8 head counterbore from below
    c = c.cut(cq.Workplane("XY").polygon(6, 13.3 / math.cos(math.pi / 6)).extrude(7.0).translate((0, 0, SHAFT_TOP - 7.0)))  # nut
    return c.cut(boxc(SHAFT_D / 2 - 3.5, -KEY_OUT / 2 - 0.1, 12.0, SHAFT_D / 2 + 1, KEY_OUT / 2 + 0.1, 32.0))   # keyway 6 x 3.5

def tg06_carrier_ring():
    """Carrier bottom ring with the 3 posts (M3 heat-set inserts in the post tops). Print ring down."""
    r = cyl(42.0, Z_BR[0], Z_BR[1]).cut(cyl(18.0, Z_BR[0] - 1, Z_BR[1] + 1))
    for a in PL_ANG:
        x, y = A_C * math.cos(a), A_C * math.sin(a)
        r = r.union(cyl(4.0, Z_BR[1] - 0.01, Z_PL[0], x, y)).cut(cyl(PIN_D / 2 - 0.05, Z_BR[0] - 1, Z_PL[0] + 1, x, y))
    for a in POST_ANG:
        x, y = A_C * math.cos(a), A_C * math.sin(a)
        r = r.union(cyl(7.5, Z_BR[1] - 0.01, Z_TP[0], x, y)).cut(cyl(2.0, Z_TP[0] - 6.5, Z_TP[0] + 1, x, y))
    return r

# test pinion + rack (helical m2, beta 20 deg, same as BP-08 / BP-09)
MN, ZPIN, BETA = P.PINION["mn"], P.PINION["z"], math.radians(P.PINION["helix_deg"])
MT = MN / math.cos(BETA); ALPHA_T = math.degrees(math.atan(math.tan(math.radians(20)) / math.cos(BETA)))
RP = ZPIN * MT / 2
PFACE = P.PINION["face"]
TWIST = math.degrees(PFACE * math.tan(BETA) / RP)            # right hand: tooth advances CCW going up +z

def tg07_pinion(hand=+1):
    g = poly_extrude(G2.external(ZPIN, MT, ALPHA_T, ha=MN / MT, hf=1.25 * MN / MT, bl=BL), 0, PFACE, twist=hand * TWIST)
    g = g.cut(cyl(10.0 + FIT / 2, -1, PFACE + 1)).cut(boxc(0, -3.1, -1, 10 + 2.8 + 0.2, 3.1, PFACE + 1))
    hole = cq.Workplane("YZ").circle(1.65).extrude(30).translate((0, 0, PFACE / 2))   # M4 grub, tapped in the plastic
    return g.cut(hole)

RACK_N = 45
PT = math.pi * MN / math.cos(BETA)                            # transverse pitch 6.687 -> 45 teeth = 300.9 mm
RACK_L = RACK_N * PT
RW, RPL = P.RACK["W"], P.RACK["pitch_from_back"]             # 24 x 24, pitch line 22 from the back

def rack_profile(n_extra=6):
    """Transverse section in (x = length, y = height), back face y = 0, teeth toward +y."""
    t = math.tan(math.radians(ALPHA_T))
    w0 = (PT / 2 - BL) / 2
    yr, yt = RPL - 1.25 * MN, RPL + MN
    pts = [(-n_extra * PT, 0)]
    for k in range(-n_extra, RACK_N + n_extra):
        xc = (k + 0.5) * PT
        pts += [(xc - w0 - (RPL - yr) * t, yr), (xc - w0 + (yt - RPL) * t, yt), (xc + w0 - (yt - RPL) * t, yt), (xc + w0 + (RPL - yr) * t, yr)]
    pts.append(((RACK_N + n_extra) * PT, 0))
    return pts

def tg08_rack(hand=+1, x0=0.0, x1=None, inserts=True):
    """Helical rack, length along X, teeth +Y, face width along Z (0..24). Teeth lean so that they mesh with the
    pinion of the same hand. x0/x1 trim (for the 2-piece version). M5 heat-set inserts in the back face every 75 mm."""
    x1 = RACK_L if x1 is None else x1
    pr = rack_profile()
    sh = hand * RW * math.tan(BETA)
    w0 = cq.Workplane("XY").polyline(pr).close()
    w1 = cq.Workplane("XY").workplane(offset=RW).polyline([(x + sh, y) for x, y in pr]).close()
    solid = cq.Workplane("XY").add(cq.Solid.makeLoft([w0.wires().val(), w1.wires().val()], True))
    r = solid.intersect(boxc(x0, -1, 0, x1, RPL + MN + 1, RW))
    if inserts:
        for k in range(4):
            x = 37.6 + 75.2 * k
            if x0 + 8 < x < x1 - 8:
                r = r.cut(cq.Workplane("XZ").circle(3.2).extrude(-10.0).translate((x, 0, RW / 2)))   # M5 insert D6.4 x 10
    return r

def tg09_joint_gauge(hand=+1):
    """Short inverted rack (8 teeth) to line up the two rack halves across the joint (standard rack-fitting gauge)."""
    pr = rack_profile(0)
    n = 8
    sh = hand * RW * math.tan(BETA)
    base = [(x + PT / 2, 2 * RPL - y) for x, y in pr if -PT / 2 <= x + PT / 2 <= n * PT + 1e-6]   # teeth into the rack spaces
    poly = [(0, 2 * RPL + 8)] + [(x, y) for x, y in base] + [(n * PT, 2 * RPL + 8)]
    w0 = cq.Workplane("XY").polyline(poly).close()
    w1 = cq.Workplane("XY").workplane(offset=RW).polyline([(x + sh, y) for x, y in poly]).close()
    g = cq.Workplane("XY").add(cq.Solid.makeLoft([w0.wires().val(), w1.wires().val()], True))
    return g.intersect(boxc(PT * 0.5, 0, 0, n * PT - PT * 0.5, 2 * RPL + 9, RW))

def spacer():
    return cyl(12.5, 0, 10.0).cut(cyl(10.0 + FIT / 2, -1, 11)).cut(boxc(0, -3.1, -1, 13.0, 3.1, 11))

# ------------------------------------------------------------------ build + export
PARTS = {
    "TG-01_housing_ring": (tg01_housing, 1, "PETG / PA-CF / ASA", "as oriented (floor down), housing_fast: 0.28 mm, 3 walls, 20 % - 3h00"),
    "TG-02_cover_output_face": (tg02_cover, 1, "PETG / PA-CF / ASA", "as oriented (flange down), housing_fast - 1h13"),
    "TG-03_sun_15T": (tg03_sun, 1, "PA-CF / PETG", "as oriented (hub down), gear_strong: 0.16 mm, 100 % - 1h12"),
    "TG-04_planet_15T": (tg04_planet, 3, "PA-CF / PETG", "flat, gear_strong - 1h07 each (max 2 per plate for < 3.5 h)"),
    "TG-05_carrier_output_shaft": (tg05_carrier_out, 1, "PA-CF / PETG", "as oriented (plate down), gear_strong - 2h49"),
    "TG-06_carrier_ring_posts": (tg06_carrier_ring, 1, "PA-CF / PETG", "as oriented (ring down), gear_strong - 2h00"),
    "TG-07_test_pinion_m2_20T_RH": (lambda: tg07_pinion(+1), 1, "PA-CF / PETG", "flat, gear_strong - 1h23"),
    "TG-07L_test_pinion_m2_20T_LH": (lambda: tg07_pinion(-1), 0, "PA-CF / PETG", "only if your bought rack is LH"),
    "TG-08_rack_m2_300_RH": (lambda: tg08_rack(+1), 1, "PETG / PA-CF", "on its side as oriented, rack_fast - 2h38 (prefer the modular rack)"),
    "TG-08A_rack_half_A_RH": (lambda: tg08_rack(+1, 0, RACK_L / 2), 0, "PETG / PA-CF", "2-piece option for small printers"),
    "TG-08B_rack_half_B_RH": (lambda: tg08_rack(+1, RACK_L / 2, RACK_L), 0, "PETG / PA-CF", "2-piece option for small printers"),
    "TG-08L_rack_m2_300_LH": (lambda: tg08_rack(-1), 0, "PETG / PA-CF", "only if your bought pinion is LH"),
    "TG-09_rack_joint_gauge_RH": (lambda: tg09_joint_gauge(+1), 0, "PLA / PETG", "only with the 2-piece rack"),
    "TG-10_pinion_spacer": (spacer, 1, "PETG", "flat"),
}

def build_all():
    out = {}
    for name, (fn, q, mat, how) in PARTS.items():
        s = fn()
        out[name] = s
    return out

def placed(shapes):
    """Assembly in the gearbox frame: list of (name, shape)."""
    L = [("TG-01_housing_ring", shapes["TG-01_housing_ring"]), ("TG-02_cover_output_face", shapes["TG-02_cover_output_face"]),
         ("TG-03_sun_15T", shapes["TG-03_sun_15T"]), ("TG-05_carrier_output_shaft", shapes["TG-05_carrier_output_shaft"]),
         ("TG-06_carrier_ring_posts", shapes["TG-06_carrier_ring_posts"])]
    for k, a in enumerate(PL_ANG):
        L.append((f"TG-04_planet_15T#{k+1}", shapes["TG-04_planet_15T"].rotate((0, 0, 0), (0, 0, 1), PLANET_PHASE[k]).translate((A_C * math.cos(a), A_C * math.sin(a), 0))))
    L.append(("TG-10_pinion_spacer", shapes["TG-10_pinion_spacer"]))
    L.append(("TG-07_test_pinion_m2_20T_RH", shapes["TG-07_test_pinion_m2_20T_RH"].translate((0, 0, 10.0))))
    return L

def planet_phases():
    """Rotation of each planet (deg) that meshes with the sun and the ring (searched on the 2D profiles)."""
    out = []
    for a in PL_ANG:
        best = None
        for k in range(120):
            psi = k * 2 * math.pi / ZP / 120
            pl = affinity.translate(affinity.rotate(PL2, psi, origin=(0, 0), use_radians=True), A_C * math.cos(a), A_C * math.sin(a))
            ov = pl.intersection(SUN2).area + pl.intersection(RING2).area
            if best is None or ov < best[0]: best = (ov, psi)
        out.append((math.degrees(best[1]), best[0]))
    return out

if __name__ == "__main__":
    for d in ("step", "stl", "png"): os.makedirs(os.path.join(HERE, d), exist_ok=True)
    ph = planet_phases()
    PLANET_PHASE = [p for p, _ in ph]
    shapes = build_all()
    info = {}
    for name, s in shapes.items():
        cq.exporters.export(s, os.path.join(HERE, "stl", name + ".stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(s, os.path.join(HERE, "step", name + ".step"))
        v = s.val()
        bb = v.BoundingBox()
        info[name] = dict(qty=PARTS[name][1], material=PARTS[name][2], print=PARTS[name][3], valid=v.isValid(),
                          vol_cm3=round(v.Volume() / 1000, 1), mass_g_PETG=round(v.Volume() / 1000 * 1.27, 0),
                          size_mm=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)])
        print(name, info[name], flush=True)
    asm = cq.Assembly()
    for name, s in placed(shapes): asm.add(s, name=name.replace("#", "_"))
    asm.save(os.path.join(HERE, "step", "TG-00_test_gearbox_assembly.step"))
    json.dump(dict(parts=info, planet_phase_deg=ph, ratio=RATIO, rack_L=RACK_L, pinion_twist_deg=TWIST), open(os.path.join(HERE, "tg_info.json"), "w"), indent=1)
    print("done")
