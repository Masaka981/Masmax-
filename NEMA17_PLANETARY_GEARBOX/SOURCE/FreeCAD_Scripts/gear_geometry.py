"""Exact involute gear outlines (pure Python).

An outline is a closed, counter-clockwise list of segments:
    ("line",   p0, p1)
    ("arc",    p0, pm, p1)          three-point circular arc
    ("spline", [p0, ..., pn])       points lying exactly on an involute
Points are (x, y) tuples in mm. Consecutive segments share end points exactly.

External gears (sun, planets): involute flank from the base circle (or the start of
the active profile) to the tip, radial flank below the base circle, tangent root
fillet, root circle.  Internal gear (ring): built from a 'space former' — an
external-gear-like outline whose teeth are the ring's tooth spaces (involute flanks
of the ring's own base circle).  ring = disc(outer) - former.
"""
import math

from gb_params import inv


def _pol(r, t):
    return (r * math.cos(t), r * math.sin(t))


def _inv_pts(rb, r0, r1, sign, phi_c, psi_b, n):
    """Points of one involute flank between radii r0 < r1 (roll-angle spacing).
    sign=-1 : flank on the clockwise side of the tooth centre phi_c, +1 : CCW side."""
    t0 = math.sqrt(max((r0 / rb) ** 2 - 1.0, 0.0))
    t1 = math.sqrt((r1 / rb) ** 2 - 1.0)
    pts = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        r = rb * math.sqrt(1 + t * t)
        ar = math.acos(min(1.0, rb / r))
        ang = phi_c + sign * (psi_b - inv(ar))
        pts.append(_pol(r, ang))
    return pts


def external_outline(z, rb, ra, rf, psi_b, rfil, n_pts=14, phase=0.0):
    """Return (segments, info) for an external involute gear.
    psi_b = half tooth angle at the base circle (thinning already included)."""
    pitch = 2 * math.pi / z
    a_tip = math.acos(rb / ra)
    half_tip = psi_b - inv(a_tip)
    if half_tip <= 0:
        raise ValueError("pointed teeth: tip thickness <= 0")
    r_inv0 = max(rb, rf)
    radial = rf < rb
    fillet = None
    if radial and rfil > 0:
        # fillet tangent to the radial flank line and the root circle
        rho = rf + rfil
        d = math.asin(rfil / rho)
        r_tan_line = rho * math.cos(d)
        if r_tan_line > rb:  # keep the fillet below the base circle
            rfil = max(0.0, (rb ** 2 - rf ** 2) / (2 * rf)) * 0.95
            rho = rf + rfil
            d = math.asin(rfil / rho) if rfil > 0 else 0.0
            r_tan_line = rho * math.cos(d)
        fillet = (rho, d, r_tan_line, rfil)
    segs = []
    for k in range(z):
        c = phase + k * pitch
        b_r = c - psi_b      # radial flank angle (CW side)
        b_l = c + psi_b
        start = c - pitch / 2
        end = c + pitch / 2
        # --- CW side: root arc, fillet, radial line, involute
        if fillet and fillet[3] > 0:
            rho, d, rtl, rr = fillet
            p_root = _pol(rf, b_r - d)
            p_line = _pol(rtl, b_r)
            cen = _pol(rho, b_r - d)
            mid_dir = math.atan2((p_root[1] + p_line[1]) / 2 - cen[1], (p_root[0] + p_line[0]) / 2 - cen[0])
            p_mid = (cen[0] + rr * math.cos(mid_dir), cen[1] + rr * math.sin(mid_dir))
            segs.append(("arc", _pol(rf, start), _pol(rf, (start + b_r - d) / 2), p_root))
            segs.append(("arc", p_root, p_mid, p_line))
            segs.append(("line", p_line, _pol(rb, b_r)))
        elif radial:
            segs.append(("arc", _pol(rf, start), _pol(rf, (start + b_r) / 2), _pol(rf, b_r)))
            segs.append(("line", _pol(rf, b_r), _pol(rb, b_r)))
        else:
            a0 = c - (psi_b - inv(math.acos(rb / r_inv0)))
            segs.append(("arc", _pol(rf, start), _pol(rf, (start + a0) / 2), _pol(rf, a0)))
        segs.append(("spline", _inv_pts(rb, r_inv0, ra, -1, c, psi_b, n_pts)))
        # --- tip
        segs.append(("arc", _pol(ra, c - half_tip), _pol(ra, c), _pol(ra, c + half_tip)))
        # --- CCW side
        segs.append(("spline", list(reversed(_inv_pts(rb, r_inv0, ra, +1, c, psi_b, n_pts)))))
        if fillet and fillet[3] > 0:
            rho, d, rtl, rr = fillet
            p_line = _pol(rtl, b_l)
            p_root = _pol(rf, b_l + d)
            cen = _pol(rho, b_l + d)
            mid_dir = math.atan2((p_root[1] + p_line[1]) / 2 - cen[1], (p_root[0] + p_line[0]) / 2 - cen[0])
            p_mid = (cen[0] + rr * math.cos(mid_dir), cen[1] + rr * math.sin(mid_dir))
            segs.append(("line", _pol(rb, b_l), p_line))
            segs.append(("arc", p_line, p_mid, p_root))
            segs.append(("arc", p_root, _pol(rf, (end + b_l + d) / 2), _pol(rf, end)))
        elif radial:
            segs.append(("line", _pol(rb, b_l), _pol(rf, b_l)))
            segs.append(("arc", _pol(rf, b_l), _pol(rf, (end + b_l) / 2), _pol(rf, end)))
        else:
            a0 = c + (psi_b - inv(math.acos(rb / r_inv0)))
            segs.append(("arc", _pol(rf, a0), _pol(rf, (end + a0) / 2), _pol(rf, end)))
    info = dict(tip_thickness=2 * ra * half_tip,
                fillet_radius=(fillet[3] if fillet else 0.0),
                fillet_tangent_r=(fillet[2] if fillet else None),
                involute_start_r=r_inv0)
    return segs, info


def sun_outline(G):
    s = G.sun
    return external_outline(s.z, s.rb, s.ra, s.rf, s.psi_b, s.rfillet, G.P.gears.spline_points_per_flank)


def planet_outline(G, phase_deg=0.0):
    s = G.planet
    return external_outline(s.z, s.rb, s.ra, s.rf, s.psi_b, s.rfillet,
                            G.P.gears.spline_points_per_flank, math.radians(phase_deg))


def ring_former_outline(G):
    """Teeth of this outline are the ring's tooth spaces. Its 'root' circle is the ring
    tip (minor) circle, its 'tip' circle is the ring root circle."""
    R = G.ring
    return external_outline(R.z, R.rb, R.r_root, R.r_tip, R.psi_b_space, 0.0,
                            G.P.gears.spline_points_per_flank)


# ---------------------------------------------------------------- polylines
def arc_points(p0, pm, p1, n):
    """n+1 points along the circle through p0, pm, p1 (from p0 to p1 via pm)."""
    ax, ay = p0
    bx, by = pm
    cx, cy = p1
    dd = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(dd) < 1e-12:
        return [p0, p1]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / dd
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / dd
    r = math.hypot(ax - ux, ay - uy)
    t0 = math.atan2(ay - uy, ax - ux)
    tm = math.atan2(by - uy, bx - ux)
    t1 = math.atan2(cy - uy, cx - ux)

    def norm(t):
        while t < t0:
            t += 2 * math.pi
        while t >= t0 + 2 * math.pi:
            t -= 2 * math.pi
        return t
    tm_, t1_ = norm(tm), norm(t1)
    if tm_ > t1_:          # go clockwise
        t1_ -= 2 * math.pi
    return [(ux + r * math.cos(t0 + (t1_ - t0) * i / n), uy + r * math.sin(t0 + (t1_ - t0) * i / n))
            for i in range(n + 1)]


def to_polyline(segs, arc_n=6):
    pts = []
    for s in segs:
        if s[0] == "line":
            p = [s[1], s[2]]
        elif s[0] == "arc":
            p = arc_points(s[1], s[2], s[3], arc_n)
        else:
            p = s[1]
        if pts:
            p = p[1:]
        pts.extend(p)
    return pts[:-1]


def transform(pts, rot_deg=0.0, dx=0.0, dy=0.0):
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    return [(c * x - s * y + dx, s * x + c * y + dy) for x, y in pts]
