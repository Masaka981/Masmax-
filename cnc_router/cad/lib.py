"""Shared geometry helpers: stock shapes, purchased-part envelopes, sheet-metal generator.
All functions return cadquery.Workplane objects in a local frame described in the docstring."""
import math
import cadquery as cq
import numpy as np
from shapely.geometry import Polygon, box as sbox, Point
from shapely.ops import unary_union
import params as P

# ------------------------------------------------------------------ basic solids
def box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(abs(x1-x0), abs(y1-y0), abs(z1-z0), centered=False).translate((min(x0, x1), min(y0, y1), min(z0, z1)))

def cyl_z(r, z0, z1, x=0, y=0):
    return cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((x, y, z0))

def tube_x(L, b=P.TUBE, t=P.TUBE_T):
    """Square tube along +X from x=0..L, centred on the X axis."""
    return cq.Workplane("YZ").rect(b, b).rect(b-2*t, b-2*t).extrude(L)

def orient_x_to(shape, axis):
    """Rotate a shape built along +X so that it runs along +Y or +Z."""
    if axis == "x": return shape
    if axis == "y": return shape.rotate((0, 0, 0), (0, 0, 1), 90)
    if axis == "z": return shape.rotate((0, 0, 0), (0, 1, 0), -90)
    raise ValueError(axis)

def flatbar_x(L, w=P.FB_W, t=P.FB_T):
    """Flat bar along +X, width in Y (centred), thickness in +Z from 0..t."""
    return box(0, -w/2, 0, L, w/2, t)

def angle_x(L, leg=P.AL_LEG, t=P.AL_T):
    """Aluminium equal angle along +X, legs in +Y and +Z, heel on the X axis."""
    return cq.Workplane("YZ").polyline([(0, 0), (leg, 0), (leg, t), (t, t), (t, leg), (0, leg)]).close().extrude(L)

def angle_notched(L, xs, w, d, leg=P.AL_LEG, t=P.AL_T):
    """Angle as angle_x with rectangular notches (width w, depth d) cut into the free edge of the +Z leg at positions xs."""
    a = angle_x(L, leg, t)
    for x in xs:
        a = a.cut(box(x - w/2, -1, leg - d, x + w/2, t + 1, leg + 1))
    return a

# ------------------------------------------------------------------ purchased-part envelopes
def rail_x(L, spec):
    """Profile rail along +X, centred in Y, base at z=0, with bolt counterbores at pitch P."""
    W, H = spec["W"], spec["H"]
    r = cq.Workplane("YZ").polyline([(-W/2, 0), (W/2, 0), (W/2, H*0.55), (W/2-2.5, H*0.65), (W/2-2.5, H*0.8),
                                     (W/2, H*0.9), (W/2, H), (-W/2, H), (-W/2, H*0.9), (-W/2+2.5, H*0.8),
                                     (-W/2+2.5, H*0.65), (-W/2, H*0.55)]).close().extrude(L)
    n = int((L - 2*spec["E"]) // spec["P"]) + 1
    pts = [(spec["E"] + i*spec["P"], 0) for i in range(n)]
    r = r.faces(">Z").workplane(centerOption="ProjectedOrigin", origin=(0, 0, 0)).pushPoints(pts).cboreHole(spec["hole"], spec["cb_d"], H*0.45)
    return r

def block(spec):
    """Flanged carriage block on a rail along X, centred at origin, rail base at z=0."""
    W, L, H, H1 = spec["W"], spec["L"], spec["H"], spec["H1"]
    body = box(-L/2 + 12, -W/2, H1 + (H-H1)*0.55, L/2 - 12, W/2, H)            # flange
    body = body.union(box(-L/2 + 12, -W*0.35, H1, L/2 - 12, W*0.35, H))        # lower body
    body = body.union(box(-L/2, -W*0.33, H1 + 2, -L/2 + 12, W*0.33, H - 2)).union(box(L/2 - 12, -W*0.33, H1 + 2, L/2, W*0.33, H - 2))
    rail_h = P.RAIL35["H"] if spec is P.BLK35 else P.RAIL20["H"]
    body = body.cut(box(-L, -spec_w(spec)/2 - 0.5, 0, L, spec_w(spec)/2 + 0.5, rail_h + 0.5))
    holes = [(sx*spec["C"]/2, sy*spec["B"]/2) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y in holes:
        body = body.cut(cyl_z(spec_bolt(spec)/2, H - 12, H + 1, x, y))
    return body

def spec_w(spec): return P.RAIL35["W"] if spec is P.BLK35 else P.RAIL20["W"]
def spec_bolt(spec): return 10.0 if spec is P.BLK35 else 6.0

def nema(spec):
    """Stepper motor, flange face on z=0, body in -Z, shaft along +Z (keyed shaft: 0.5 mm key flat shown)."""
    s, L = spec["sq"], spec["L"]
    m = cq.Workplane("XY").rect(s, s).extrude(-L).edges("|Z").chamfer(s*0.08)
    fl = 10.0 if s > 60 else 6.0                                     # flange thickness; body steps in below it
    m = m.cut(box(-s/2 - 1, -s/2 - 1, -L + 12, s/2 + 1, s/2 + 1, -fl).cut(cq.Workplane("XY").rect(s - 3, s - 3).extrude(-(L - 12 - fl)).translate((0, 0, -fl)).edges("|Z").chamfer(s*0.08)))
    m = m.union(cyl_z(spec["pilot"]/2, 0, spec.get("pilot_h", 2.0)))
    sh = cyl_z(spec["shaft"]/2, 0, spec["shaft_L"])
    if spec.get("key"): sh = sh.cut(box(-spec["key"]/2, spec["shaft"]/2 - 1.0, 5, spec["key"]/2, spec["shaft"]/2 + 1, spec["shaft_L"] - 3))
    m = m.union(sh)
    bs = spec["bolt_sq"]/2
    for x in (-bs, bs):
        for y in (-bs, bs):
            m = m.cut(cyl_z(spec.get("hole", 5.5)/2, -fl - 1, 1, x, y))
    return m

def rect_tube_x(L, b=None, h=None, t=None, r=None):
    """Rectangular hollow section along +X from x=0..L, centred on the X axis, width b along Y, height h along Z."""
    b = b or P.RT["b"]; h = h or P.RT["h"]; t = t or P.RT["t"]; r = P.RT["r_out"] if r is None else r
    o = cq.Workplane("YZ").rect(b, h).extrude(L)
    if r: o = o.edges("|X").fillet(r)
    i = cq.Workplane("YZ").rect(b - 2*t, h - 2*t).extrude(L + 2).translate((-1, 0, 0))
    if r and r > t: i = i.edges("|X").fillet(r - t)
    return o.cut(i)

def ball_bearing_z(spec=P.BRG):
    """Deep-groove ball bearing, axis Z, centred at the origin (z -B/2..B/2), rubber seals shown as shallow recesses."""
    D, d, B = spec["D"], spec["d"], spec["B"]
    b = cyl_z(D/2, -B/2, B/2).cut(cyl_z(d/2, -B/2 - 1, B/2 + 1))
    seal = cyl_z(D/2 - 2.2, -B/2 - 1, -B/2 + 0.6).cut(cyl_z(d/2 + 2.2, -B/2 - 2, B/2))
    return b.cut(seal).cut(seal.mirror("XY"))

def hex_bolt_z(d, L, head_h=None, nut=True, grip=None, button=False):
    """Bolt along +Z: head under z=0 (hex, or ISO 7380 button head if button=True), shank z 0..L, optional nut at z grip..grip+0.8d."""
    s = {8: 13.0, 10: 16.0, 12: 18.0}.get(int(d), 1.6*d); k = head_h or 0.7*d
    hexa = lambda z0, z1: cq.Workplane("XY").polygon(6, s/math.cos(math.pi/6)).extrude(z1 - z0).translate((0, 0, z0))
    head = cyl_z(0.875*d, -0.55*d, 0) if button else hexa(-k, 0)
    b = head.union(cyl_z(d/2, 0, L))
    if nut and grip is not None:
        b = b.union(hexa(grip, grip + 0.8*d).cut(cyl_z(d/2 - 0.01, grip - 1, grip + d)))
    return b

def ballscrew_z(L, d=16.0):
    return cyl_z(d/2, 0, L)

def ballnut_z(spec=P.NUT16):
    """Flanged ball nut, axis Z, flange face at z=0, body in +Z; flange has a flat at +Y (toward carriage)."""
    n = cyl_z(spec["D"]/2, 0, spec["L"])
    f = cyl_z(spec["flange"]/2, -spec["L_flange"], 0).cut(box(-30, 20, -20, 30, 40, 5))
    return n.union(f).cut(cyl_z(8.2, -20, 60))

def bearing_block(spec, axis_len):
    """BK/BF support block. Mount face on y=0 (block in -Y? no: block occupies y in [-H, 0]); screw axis along Z at y=-h, x=0.
    axis_len = block length along the screw axis (Z)."""
    W, H, h = spec["W"], spec["H"], spec["h"]
    b = box(-W/2, -H, 0, W/2, 0, axis_len)
    b = b.cut(cyl_z(6.5, -1, axis_len+1, 0, -h))
    return b

def spindle_z(spec=P.SPINDLE):
    """Spindle, axis Z, body bottom at z=0, nose and tool below."""
    s = cyl_z(spec["D"]/2, 0, spec["L"])
    s = s.union(cyl_z(spec["D"]/2 - 8, spec["L"], spec["L"] + 25))           # cap / connector
    s = s.union(cyl_z(11, -spec["nose_L"], 0))                                 # collet nut
    s = s.union(cyl_z(3, -spec["nose_L"] - spec["stickout"], -spec["nose_L"]))  # 6 mm bit
    return s

def clamp_z(spec=P.CLAMP, d=P.SPINDLE["D"]):
    """Cast spindle clamp: back face on y=0, clamp in -Y, bore axis Z at y=-(10+d/2), bottom z=0."""
    c = box(-spec["W"]/2, -10, 0, spec["W"]/2, 0, spec["H"])
    c = c.union(cyl_z(d/2 + 10, 0, spec["H"], 0, -(10 + d/2)))
    c = c.union(box(-12, -(10 + d + 30), 0, 12, -(10 + d/2), spec["H"]))
    return c.cut(cyl_z(d/2, -1, spec["H"]+1, 0, -(10 + d/2))).cut(box(-1.5, -(10+d+31), -1, 1.5, -(10+d/2), spec["H"]+1))

def rack_y(L, spec=P.RACK):
    """Rack along +Y, back face on x=0, teeth toward -X, bottom z=0."""
    r = box(-spec["W"] + 4.5, 0, 0, 0, L, spec["H"])
    m = P.PINION["mn"]; p = math.pi*m/math.cos(math.radians(P.PINION["helix_deg"]))
    n = int(L // p)
    tooth = cq.Workplane("XY").polyline([(-spec["W"]+4.5, -p*0.25), (-spec["W"], -p*0.12), (-spec["W"], p*0.12), (-spec["W"]+4.5, p*0.25)]).close().extrude(spec["H"])
    for i in range(n):
        r = r.union(tooth.translate((0, (i + 0.5)*p, 0)))
    return r

def pinion_z(spec=P.PINION):
    """Pinion, axis Z, centred, bottom z=0 (simplified toothed disc, two halves = split pinion)."""
    pd = P.PINION_PD; ra = pd/2 + spec["mn"]; rf = pd/2 - 1.25*spec["mn"]
    pts = []
    z = spec["z"]
    for i in range(z):
        a0 = 2*math.pi*i/z
        for da, r in ((-0.30, rf), (-0.14, ra), (0.14, ra), (0.30, rf)):
            a = a0 + da*2*math.pi/z
            pts.append((r*math.cos(a), r*math.sin(a)))
    half = cq.Workplane("XY").polyline(pts).close().extrude(spec["face"]/2 - 0.5)
    g = half.union(half.translate((0, 0, spec["face"]/2 + 0.5)))
    return g.cut(cyl_z(spec["bore"]/2, -1, spec["face"]+1))

def gearbox_z(G=P.GBOX):
    """Inline planetary gearbox: output face on z=0, centring spigot + output shaft along +Z, body (round) and motor adapter
    (square) in -Z; 4 tapped holes on the PCD at 45°."""
    g = cyl_z(G["D"] / 2, -G["L"], 0)
    ad = cq.Workplane("XY").rect(G["ad_sq"], G["ad_sq"]).extrude(G["ad_L"]).edges("|Z").chamfer(G["ad_sq"] * 0.08).translate((0, 0, -G["L"] - G["ad_L"]))
    g = g.union(ad).union(cyl_z(G["cen"] / 2, 0, G["cen_h"]))
    sh = cyl_z(G["shaft"] / 2, 0, G["shaft_L"]).cut(box(-G["key"] / 2, G["shaft"] / 2 - 1.0, 6, G["key"] / 2, G["shaft"] / 2 + 1, G["shaft_L"] - 3))
    g = g.union(sh)
    r = G["pcd"] / 2 / math.sqrt(2)
    for x in (-r, r):
        for y in (-r, r): g = g.cut(cyl_z(G["bolt"] / 2 * 0.85, -12, 0.1, x, y))
    return g

def coupler_z(d=25.0, L=40.0):
    return cyl_z(d/2, 0, L).cut(cyl_z(4, -1, L+1))


def pulley_z(spec):
    """HTD 5M timing pulley, axis Z, bottom flange at z=0 (simplified: toothed body as a cylinder of the OD, two flanges)."""
    od = spec["pd"] - 1.14; w = spec["w"]
    p = cyl_z(od / 2, 0, w).union(cyl_z(od / 2 + 3, 0, 1.5)).union(cyl_z(od / 2 + 3, w - 1.5, w))
    return p.cut(cyl_z(spec["bore"] / 2, -1, w + 1))

def flange_bearing_z(spec=P.FL15, bore=15.0):
    """2-bolt flange bearing (KFL002 / UCFL202 type). Mounting face on z=0, housing boss in -Z, bolts along +-X at J/2, axis Z."""
    A, J, W, T, H = spec["A"], spec["J"], spec["W"], spec["T"], spec["H"]
    fl = cq.Workplane("XY").rect(A - W, W).extrude(-T).union(cyl_z(W / 2, -T, 0, -(A - W) / 2, 0)).union(cyl_z(W / 2, -T, 0, (A - W) / 2, 0))
    b = fl.union(cyl_z(spec["boss"] / 2 + 6, -H, -T))
    for x in (-J / 2, J / 2):
        b = b.cut(cyl_z(spec["bolt"] / 2, -T - 1, 1, x, 0))
    return b.cut(cyl_z(bore / 2, -H - 1, 1))

def belt_z(d1, d2, C, w=15.0, t=3.8):
    """Closed timing belt around two pulleys (pitch diameters d1 at origin, d2 at y=C), axis Z, z 0..w."""
    def hull(r1, r2):
        pts = []
        for a in np.linspace(0, 2 * math.pi, 72, endpoint=False):
            pts.append((r1 * math.cos(a), r1 * math.sin(a))); pts.append((r2 * math.cos(a), C + r2 * math.sin(a)))
        from shapely.geometry import MultiPoint
        return list(MultiPoint(pts).convex_hull.exterior.coords)[:-1]
    o = cq.Workplane("XY").polyline(hull(d1 / 2 + t / 2, d2 / 2 + t / 2)).close().extrude(w)
    i = cq.Workplane("XY").polyline(hull(d1 / 2 - t / 2, d2 / 2 - t / 2)).close().extrude(w + 2).translate((0, 0, -1))
    return o.cut(i)

# ------------------------------------------------------------------ sheet metal
class SheetMetal:
    """Flat plate (local XY, thickness +Z from 0..t) with up to four 90° edge flanges.
    flanges: list of dict(edge='+x'|'-x'|'+y'|'-y', h=outer height, a=, b= extent along edge (local coord),
             dir='up'|'down', holes=[(s, z, d)] with s along edge and z = height from the outer base face).
    holes: list of (x, y, d) round holes, or ('slot', x, y, length, width, angle_deg), or ('rect', x0, y0, x1, y1).
    outline: optional list of (x, y) points replacing the W x L rectangle (only for parts without flanges)."""
    def __init__(self, pn, title, W, L, t=P.SM_T, flanges=(), holes=(), outline=None, qty=1, note=""):
        self.pn, self.title, self.W, self.L, self.t = pn, title, W, L, t
        self.flanges, self.holes, self.outline, self.qty, self.note = list(flanges), list(holes), outline, qty, note
        self.R = t if t >= 3 else 2.0              # inside bend radius = t (R = 3 for 3 mm, 4 for 4 mm, 6 for 6 mm)
        self.K = P.SM_K
        self.OSSB = self.R + t
        self.BA = math.pi/2*(self.R + self.K*t)
        self.BD = 2*self.OSSB - self.BA

    # ----- 3D
    def _hole_solid(self, h, z0, z1):
        if h[0] == "slot":
            _, x, y, ln, w, ang = h
            s = cq.Workplane("XY").slot2D(ln, w, ang).extrude(z1 - z0).translate((x, y, z0))
            return s
        if h[0] == "rect":
            _, x0, y0, x1, y1 = h
            return box(x0, y0, z0, x1, y1, z1)
        x, y, d = h
        return cyl_z(d/2, z0, z1, x, y)

    def solid(self):
        t = self.t
        if self.outline:
            s = cq.Workplane("XY").polyline(self.outline).close().extrude(t)
        else:
            s = box(0, 0, 0, self.W, self.L, t)
        for h in self.holes:
            s = s.cut(self._hole_solid(h, -1, t + 1))
        for fl in self.flanges:
            e, hh, a, b = fl["edge"], fl["h"], fl["a"], fl["b"]
            up = fl.get("dir", "up") == "up"
            z0, z1 = (0, hh) if up else (t - hh, t)
            if e == "+x": f = box(self.W - t, a, z0, self.W, b, z1)
            elif e == "-x": f = box(0, a, z0, t, b, z1)
            elif e == "+y": f = box(a, self.L - t, z0, b, self.L, z1)
            else: f = box(a, 0, z0, b, t, z1)
            for hh_ in fl.get("holes", []):
                sv, zh, d = hh_[:3]; sl = hh_[3] if len(hh_) > 3 else 0.0
                zz = zh if up else t - zh
                if e in ("+x", "-x"):
                    x0 = self.W - t - 1 if e == "+x" else -1
                    prof = cq.Workplane("YZ").slot2D(d + sl, d, 90) if sl else cq.Workplane("YZ").circle(d/2)
                    f = f.cut(prof.extrude(t + 2).translate((x0, sv, zz)))
                else:
                    y0 = self.L - t - 1 if e == "+y" else -1
                    prof = cq.Workplane("XZ").slot2D(d + sl, d, 90) if sl else cq.Workplane("XZ").circle(d/2)
                    f = f.cut(prof.extrude(-(t + 2)).translate((sv, y0, zz)))
            s = s.union(f)
        return s

    # ----- flat pattern
    def flat(self):
        """Returns (shapely polygon with holes, bend lines [(x0,y0,x1,y1,'UP 90°' ...)], extents)."""
        t, O, BA = self.t, self.OSSB, self.BA
        if self.outline:
            poly = Polygon(self.outline); bends = []
        else:
            has = {fl["edge"] for fl in self.flanges}
            x_lo = O if "-x" in has else 0.0
            x_hi = self.W - O if "+x" in has else self.W
            y_lo = O if "-y" in has else 0.0
            y_hi = self.L - O if "+y" in has else self.L
            parts = [sbox(x_lo, y_lo, x_hi, y_hi)]
            bends = []
            for fl in self.flanges:
                e, hh, a, b = fl["edge"], fl["h"], fl["a"], fl["b"]
                ext = BA + (hh - O)
                lab = ("UP" if fl.get("dir", "up") == "up" else "DOWN") + f" 90° R{self.R:g}"
                if e == "+x": parts.append(sbox(x_hi, a, x_hi + ext, b)); bends.append((x_hi + BA/2, a, x_hi + BA/2, b, lab))
                if e == "-x": parts.append(sbox(x_lo - ext, a, x_lo, b)); bends.append((x_lo - BA/2, a, x_lo - BA/2, b, lab))
                if e == "+y": parts.append(sbox(a, y_hi, b, y_hi + ext)); bends.append((a, y_hi + BA/2, b, y_hi + BA/2, lab))
                if e == "-y": parts.append(sbox(a, y_lo - ext, b, y_lo)); bends.append((a, y_lo - BA/2, b, y_lo - BA/2, lab))
            poly = unary_union(parts)
        cuts = []
        for h in self.holes:
            cuts.append(self._hole_2d(h))
        for fl in self.flanges:
            e = fl["edge"]
            for hh_ in fl.get("holes", []):
                sv, zh, d = hh_[:3]; sl = hh_[3] if len(hh_) > 3 else 0.0
                dist = BA + (zh - O)
                if e == "+x": c = (self.W - O + dist, sv); ang = 0
                elif e == "-x": c = (O - dist, sv); ang = 0
                elif e == "+y": c = (sv, self.L - O + dist); ang = 90
                else: c = (sv, O - dist); ang = 90
                cuts.append(self._hole_2d(("slot", c[0], c[1], d + sl, d, ang)) if sl else Point(c).buffer(d/2, 64))
        if cuts:
            poly = poly.difference(unary_union(cuts))
        return poly, bends

    def _hole_2d(self, h):
        if h[0] == "slot":
            _, x, y, ln, w, ang = h
            from shapely.geometry import LineString
            a = math.radians(ang); dx, dy = (ln - w)/2*math.cos(a), (ln - w)/2*math.sin(a)
            return LineString([(x - dx, y - dy), (x + dx, y + dy)]).buffer(w/2, 32)
        if h[0] == "rect":
            _, x0, y0, x1, y1 = h
            return sbox(x0, y0, x1, y1)
        x, y, d = h
        return Point(x, y).buffer(d/2, 64)

    def flat_hole_list(self):
        """Round holes in flat-pattern coordinates: [(x, y, d)]."""
        res = []
        t, O, BA = self.t, self.OSSB, self.BA
        for h in self.holes:
            if h[0] not in ("slot", "rect"): res.append(h)
        for fl in self.flanges:
            e = fl["edge"]
            for hh_ in fl.get("holes", []):
                sv, zh, d = hh_[:3]
                if len(hh_) > 3 and hh_[3]: continue          # slots are dimensioned on the flat pattern, not in the hole table
                dist = BA + (zh - O)
                if e == "+x": res.append((self.W - O + dist, sv, d))
                elif e == "-x": res.append((O - dist, sv, d))
                elif e == "+y": res.append((sv, self.L - O + dist, d))
                else: res.append((sv, O - dist, d))
        return res

    def write_dxf(self, path):
        import ezdxf
        poly, bends = self.flat()
        doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.MM
        for name, col in (("CUT", 7), ("BEND", 1), ("ANNOT", 3)):
            doc.layers.add(name, color=col)
        doc.layers.get("BEND").dxf.linetype = "DASHED"
        msp = doc.modelspace()
        def ring(coords, layer="CUT"):
            pts = list(coords)
            if len(pts) > 60 and Polygon(pts).area < 2000:   # circle -> true CIRCLE entity for plasma/laser
                pg = Polygon(pts); c = pg.centroid; r = math.sqrt(pg.area/math.pi)
                msp.add_circle((c.x, c.y), r, dxfattribs={"layer": layer}); return
            msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
        geoms = getattr(poly, "geoms", [poly])
        for g in geoms:
            ring(g.exterior.coords[:-1])
            for i in g.interiors: ring(i.coords[:-1])
        for (x0, y0, x1, y1, lab) in bends:
            msp.add_line((x0, y0), (x1, y1), dxfattribs={"layer": "BEND", "linetype": "DASHED"})
            msp.add_text(lab, height=3.5, dxfattribs={"layer": "ANNOT"}).set_placement(((x0+x1)/2 + 2, (y0+y1)/2 + 2))
        minx, miny, maxx, maxy = poly.bounds
        msp.add_text(f"{self.pn} {self.title} | {self.t:g} mm S235 | qty {self.qty} | K={self.K} R={self.R:g} BA={self.BA:.2f} BD={self.BD:.2f}",
                     height=4, dxfattribs={"layer": "ANNOT"}).set_placement((minx, miny - 10))
        doc.saveas(path)
        return (maxx - minx, maxy - miny)


def ru_holes(cx, cy, along="x", d=9.0):
    """Two M8 clearance holes for one roller-unit clevis base centred at (cx, cy); 'along' = plate axis parallel to the travel."""
    b = P.RU["bolt_dy"]
    return [(cx - b, cy, d), (cx + b, cy, d)] if along == "x" else [(cx, cy - b, d), (cx, cy + b, d)]
