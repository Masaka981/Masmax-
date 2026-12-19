"""Involute spur-gear geometry made by simulating a rack cutter (the generating method).

Generating the profile this way, instead of drawing an ideal involute, gives the real tooth a hob
or shaper cutter would make: undercut on small pinions, the trochoidal root fillet, profile shift
and backlash thinning are all included automatically. Two gears made from the same rack always
mesh conjugately, which is what the interference check in build.py verifies.
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import affinity

DEG = math.pi / 180.0


def inv(a):
    return math.tan(a) - a


def basic_dims(z, m, x, alpha_deg=20.0):
    a = alpha_deg * DEG
    d = m * z
    return {
        "d": d,                                   # pitch (reference) diameter
        "db": d * math.cos(a),                    # base diameter
        "da": d + 2 * m * (1 + x),                # tip diameter
        "df": d - 2 * m * (1.25 - x),             # root diameter
        "p": math.pi * m,                         # circular pitch
        "s": m * (math.pi / 2 + 2 * x * math.tan(a)),  # tooth thickness at pitch circle (no backlash)
    }


def undercut_free_x(z, alpha_deg=20.0):
    a = alpha_deg * DEG
    zmin = 2 / math.sin(a) ** 2
    return (zmin - z) / zmin


def span_measurement(z, m, x, alpha_deg=20.0):
    """Base tangent length W over k teeth (check with calipers)."""
    a = alpha_deg * DEG
    k = max(2, int(round(z * alpha_deg / 180.0 + 0.5 + (2 * x / math.pi) * math.tan(a) * 0)))
    W = m * math.cos(a) * (math.pi * (k - 0.5) + z * inv(a)) + 2 * x * m * math.sin(a)
    return k, W


def rack_tooth(m, alpha_deg, x, backlash, width_up=1.25, width_dn=1.0, tip_r=0.38):
    """One rack cutter tooth (a space of the generated gear), pointing down (-y) into the blank.

    The rack reference line is at y=0 in the rack frame. Thinning the gear tooth by backlash/2
    is done by widening the cutter tooth.
    """
    a = alpha_deg * DEG
    h_cut = 1.25 * m           # cutter addendum cuts the gear root
    s_cut = math.pi * m / 2 + backlash / 2  # cutter tooth thickness at reference line
    half_tip = s_cut / 2 - h_cut * math.tan(a)
    half_top = s_cut / 2 + 1.0 * m * math.tan(a) + 0.6 * m
    pts = [(-half_top, 1.2 * m), (-s_cut / 2 - 1.0 * m * math.tan(a), 1.0 * m),
           (-half_tip, -h_cut), (half_tip, -h_cut),
           (s_cut / 2 + 1.0 * m * math.tan(a), 1.0 * m), (half_top, 1.2 * m)]
    poly = Polygon(pts)
    # rounded cutter tip -> root fillet
    r = min(tip_r * m, half_tip * 0.95) if half_tip > 0 else 0.0
    if r > 1e-4:
        poly = poly.buffer(-r, join_style=1).buffer(r, join_style=1)
    return poly


def gear_profile(z, m, x=0.0, alpha_deg=20.0, backlash=0.0, steps_per_tooth=72, res=0.004):
    """Return a shapely Polygon of the full gear (teeth only, no bore), centred at origin,
    with tooth 0 centred on the +X axis."""
    dims = basic_dims(z, m, x, alpha_deg)
    r = dims["d"] / 2
    ra = dims["da"] / 2
    blank = Point(0, 0).buffer(ra, resolution=max(64, z * 8))
    tooth = rack_tooth(m, alpha_deg, x, backlash)
    # Generate a single tooth space centred at angle pi/z (between tooth 0 and tooth 1), then pattern.
    cuts = []
    span = 2.6 * math.pi / z * max(1.0, 14.0 / max(z, 6))
    n = int(steps_per_tooth * span / (2 * math.pi / z))
    for i in range(-n, n + 1):
        phi = span * i / n                                   # gear rotation
        # rack frame: reference line tangent to (pitch circle + x*m) at top (+y), translating by r*phi
        c = affinity.translate(tooth, xoff=-r * phi, yoff=r + x * m)
        # rotate the rack-plus-gear system back by phi so the gear stays fixed
        c = affinity.rotate(c, -phi, origin=(0, 0), use_radians=True)
        cuts.append(c)
    space = unary_union(cuts)
    # align: rack tooth at phi=0 sits on +Y axis (gear space at 90 deg). Pattern z spaces.
    spaces = [affinity.rotate(space, 2 * math.pi * k / z, origin=(0, 0), use_radians=True) for k in range(z)]
    g = blank.difference(unary_union(spaces))
    # put a TOOTH centred on +X: space currently centred at +90 deg -> tooth at 90 + 180/z
    g = affinity.rotate(g, -(math.pi / 2 + math.pi / z), origin=(0, 0), use_radians=True)
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    g = g.simplify(res, preserve_topology=True)
    return g, dims


def contact_ratio(z1, z2, m, x1, x2, alpha_deg=20.0):
    a = alpha_deg * DEG
    d1, d2 = basic_dims(z1, m, x1, alpha_deg), basic_dims(z2, m, x2, alpha_deg)
    # working pressure angle for x1+x2 != 0
    inv_aw = inv(a) + 2 * (x1 + x2) * math.tan(a) / (z1 + z2)
    lo, hi = 0.0, 1.2
    for _ in range(60):
        mid = (lo + hi) / 2
        (lo, hi) = (mid, hi) if inv(mid) < inv_aw else (lo, mid)
    aw = (lo + hi) / 2
    aw_c = m * (z1 + z2) / 2 * math.cos(a) / math.cos(aw)
    ra1, ra2, rb1, rb2 = d1["da"] / 2, d2["da"] / 2, d1["db"] / 2, d2["db"] / 2
    eps = (math.sqrt(ra1 ** 2 - rb1 ** 2) + math.sqrt(ra2 ** 2 - rb2 ** 2) - aw_c * math.sin(aw)) / (math.pi * m * math.cos(a))
    return eps, aw_c, aw / DEG


# Lewis form factor Y (module basis, 20 deg full depth)
_LEWIS = [(12, .245), (13, .261), (14, .277), (15, .290), (16, .296), (17, .303), (18, .309), (19, .314),
          (20, .322), (22, .331), (24, .337), (26, .346), (28, .353), (30, .359), (34, .371), (38, .384),
          (43, .397), (50, .409), (60, .422), (75, .435), (100, .447), (150, .460), (300, .472)]


def lewis_Y(z):
    zs, ys = zip(*_LEWIS)
    return float(np.interp(z, zs, ys))


def tip_thickness(z, m, x, alpha_deg=20.0, backlash=0.0):
    """Arc tooth thickness at the tip circle (pointed-tooth / printability check)."""
    a = alpha_deg * DEG
    dm = basic_dims(z, m, x, alpha_deg)
    s = dm["s"] - backlash / 2
    aa = math.acos(dm["db"] / dm["da"])
    return dm["da"] * (s / dm["d"] + inv(a) - inv(aa))
