"""PHASES 2-4 - FreeCAD solid builders for every gearbox component.

Run inside FreeCAD (freecadcmd).  Every builder takes the derived parameter set G
(gb_params.load()) and returns a Part.Shape.

Frames
  * 'assembly frame' parts (built where they sit in the gearbox): sun gear, ring gear,
    carrier, carrier cap, input adapter, motor plate, housing, cover, output shaft,
    output bushing.
  * 'local frame' parts (axis = Z, bottom face at z = 0, built once and placed N times):
    planet gear, planet pin, planet bushing.  planet_placements() gives their placements.
"""
import math

import FreeCAD as App
import Part

import gb_params
import gear_geometry as gg

V = App.Vector


# ------------------------------------------------------------------ helpers
def face_from_segments(segs):
    edges = []
    for s in segs:
        if s[0] == "line":
            edges.append(Part.LineSegment(V(*s[1], 0), V(*s[2], 0)).toShape())
        elif s[0] == "arc":
            edges.append(Part.Arc(V(*s[1], 0), V(*s[2], 0), V(*s[3], 0)).toShape())
        else:
            bs = Part.BSplineCurve()
            bs.interpolate([V(x, y, 0) for x, y in s[1]])
            edges.append(bs.toShape())
    w = Part.Wire(edges)
    if not w.isClosed():
        raise RuntimeError("gear outline not closed")
    return Part.Face(w)


def prism(face, z0, z1):
    f = face.copy()
    f.translate(V(0, 0, z0))
    return f.extrude(V(0, 0, z1 - z0))


def cyl(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def tube(ro, ri, z0, z1):
    return cyl(ro, z0, z1).cut(cyl(ri, z0 - 1, z1 + 1))


def polygon_face(pts, z=0.0):
    w = Part.makePolygon([V(x, y, z) for x, y in pts] + [V(pts[0][0], pts[0][1], z)])
    return Part.Face(w)


def hexagon(af, z0, z1, rot_deg=0.0, x=0.0, y=0.0):
    r = af / math.sqrt(3)
    pts = [(x + r * math.cos(math.radians(rot_deg + 60 * i)), y + r * math.sin(math.radians(rot_deg + 60 * i)))
           for i in range(6)]
    return prism(polygon_face(pts), z0, z1)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def revolve_profile(rz):
    """Solid of revolution about Z from a closed (r, z) polygon in the XZ plane."""
    w = Part.makePolygon([V(r, 0, z) for r, z in rz] + [V(rz[0][0], 0, rz[0][1])])
    return Part.Face(w).revolve(V(0, 0, 0), V(0, 0, 1), 360)


def double_d(dia, flats, z0, z1):
    c = cyl(dia / 2, z0, z1)
    return c.common(box(-dia, dia, -flats / 2, flats / 2, z0 - 1, z1 + 1))


def outline_with_lobes(G, z0, z1):
    s = cyl(G.D.housing_od / 2, z0, z1)
    for a in G.tie_angles:
        x, y = G.tie_r * math.cos(math.radians(a)), G.tie_r * math.sin(math.radians(a))
        s = s.fuse(cyl(G.P.housing.lobe_radius, z0, z1, x, y))
        # web the lobe smoothly to the cylinder
        s = s.fuse(_lobe_bridge(G, a, z0, z1))
    return s.removeSplitter()


def _lobe_bridge(G, ang, z0, z1):
    lr = G.P.housing.lobe_radius
    a = math.radians(ang)
    t = V(-math.sin(a), math.cos(a), 0)
    rdir = V(math.cos(a), math.sin(a), 0)
    c = rdir * G.tie_r
    r_in = G.D.housing_od / 2 - 2.0
    p = [c + t * lr, c - t * lr, rdir * r_in - t * (lr + 1.5), rdir * r_in + t * (lr + 1.5)]
    return prism(polygon_face([(q.x, q.y) for q in p]), z0, z1)


def tie_points(G):
    return [(G.tie_r * math.cos(math.radians(a)), G.tie_r * math.sin(math.radians(a))) for a in G.tie_angles]


def chamfer_edges_at_z(shape, z, size, rmin=0.0, rmax=1e9):
    """Chamfer circular edges lying in plane z with radius in [rmin, rmax]."""
    edges = []
    for e in shape.Edges:
        if hasattr(e.Curve, "Radius") and abs(e.BoundBox.ZMin - z) < 1e-6 and abs(e.BoundBox.ZMax - z) < 1e-6:
            if rmin <= e.Curve.Radius <= rmax:
                edges.append(e)
    if not edges:
        return shape
    try:
        return shape.makeChamfer(size, edges)
    except Exception:
        return shape


# ------------------------------------------------------------------ gears
def sun_gear(G):
    Z = G.Z
    s = prism(face_from_segments(gg.sun_outline(G)[0]), Z.sun0, Z.sun1)
    s = s.cut(hexagon(G.D.sun_hex_hole, Z.sun0 - 1, Z.sun1 + 1, 30))
    return s.removeSplitter()


def planet_gear(G):
    b = G.P.gears.face_width
    s = prism(face_from_segments(gg.planet_outline(G, 0.0)[0]), 0.0, b)
    s = s.cut(cyl(G.D.planet_bore / 2, -1, b + 1))
    s = chamfer_edges_at_z(s, 0.0, 0.3, rmax=G.D.planet_bore / 2 + 0.01)
    s = chamfer_edges_at_z(s, b, 0.3, rmax=G.D.planet_bore / 2 + 0.01)
    return s


def ring_gear(G):
    Z, D = G.Z, G.D
    ro = D.ring_od / 2
    c = G.ring_chamfer
    body = revolve_profile([(30.0, Z.ring0), (ro, Z.ring0), (ro, Z.ring1 - c), (ro - c, Z.ring1), (30.0, Z.ring1)])
    former = prism(face_from_segments(gg.ring_former_outline(G)[0]), Z.ring0 - 1, Z.ring1 + 1)
    s = body.cut(former)
    for a in G.key_angles:
        x, y = ro * math.cos(math.radians(a)), ro * math.sin(math.radians(a))
        s = s.fuse(cyl(D.key_r, Z.ring0, Z.ring1 - c, x, y))
    return s.removeSplitter()


# ------------------------------------------------------------------ carrier
def planet_xy(G, k, extra_deg=0.0):
    a = math.radians(G.planet_angles[k] + extra_deg)
    return G.center_distance * math.cos(a), G.center_distance * math.sin(a)


def web_region_face(G):
    C = G.P.carrier
    ann = Part.Face(Part.Wire(Part.makeCircle(C.outer_radius))).cut(
        Part.Face(Part.Wire(Part.makeCircle(C.web_inner_radius))))
    for k in range(G.N):
        x, y = planet_xy(G, k)
        ann = ann.cut(Part.Face(Part.Wire(Part.makeCircle(G.web_clear_r, V(x, y, 0)))))
    return ann


def web_screw_xy(G):
    return [(G.web_screw_r * math.cos(math.radians(a)), G.web_screw_r * math.sin(math.radians(a)))
            for a in G.web_angles]


def carrier(G):
    """Main carrier: output plate + three webs + drive socket (output side)."""
    Z, D, C = G.Z, G.D, G.P.carrier
    plate = cyl(C.outer_radius, Z.plate0, Z.plate1)
    webs = web_region_face(G).extrude(V(0, 0, Z.plate0 - Z.cap1))
    webs.translate(V(0, 0, Z.cap1))
    s = plate.fuse(webs)
    s = s.removeSplitter()
    for k in range(G.N):
        x, y = planet_xy(G, k)
        s = s.cut(cyl(D.pin_hole_plate / 2, Z.plate0 - 0.01, Z.plate0 + G.P.pins_and_bushings.pin_plate_engagement + 0.2, x, y))
    for x, y in web_screw_xy(G):
        s = s.cut(cyl(D.m3_tap / 2, Z.cap1 - 1, Z.cap1 + 10.0, x, y))
    s = s.cut(double_d(D.socket, D.socket_flats, Z.socket0, Z.plate1 + 1))
    s = s.cut(cyl(C.motor_shaft_relief_dia / 2, Z.plate0 - 1, Z.socket0 + 0.01))
    # outer edge chamfers (print elephant-foot & handling)
    s = chamfer_edges_at_z(s, Z.plate1, 0.6, rmin=C.outer_radius - 0.01, rmax=C.outer_radius + 0.01)
    return s


def carrier_cap(G):
    Z, D, C = G.Z, G.D, G.P.carrier
    PB, pr = G.P.pins_and_bushings, G.P.printing
    s = tube(C.outer_radius, D.cap_bore / 2, Z.cap0, Z.cap1)
    head_depth = PB.pin_head_thickness + 0.1
    flat = PB.pin_dia / 2 - pr.pin_print_flat + (pr.slip_clear + pr.hole_comp) / 2
    for k in range(G.N):
        x, y = planet_xy(G, k)
        s = s.cut(cyl(D.pin_hole_cap / 2, Z.cap0 - 1, Z.cap1 + 1, x, y))
        # D-shaped head pocket, flat facing the gearbox axis (fixes pin orientation)
        hd = cyl(D.pin_head_hole / 2, Z.cap0 - 1, Z.cap0 + head_depth)
        hd = hd.common(box(-10, 10, -flat, 10, Z.cap0 - 2, Z.cap0 + head_depth + 1))
        hd.rotate(V(0, 0, 0), V(0, 0, 1), G.planet_angles[k] - 90.0)
        hd.translate(V(x, y, 0))
        s = s.cut(hd)
    csk_d = pr.m3_csk_head_dia + 0.3
    for x, y in web_screw_xy(G):
        s = s.cut(cyl(D.m3_clear / 2, Z.cap0 - 1, Z.cap1 + 1, x, y))
        cone = Part.makeCone(csk_d / 2, 0.0, csk_d / 2, V(x, y, Z.cap0 - 0.001))
        s = s.cut(cone)
    return s.removeSplitter()


def planet_pin(G):
    """Local frame: head at z=0..h, shank to the tip. Print flat on -Y (lies on the bed)."""
    PB, pr, Z = G.P.pins_and_bushings, G.P.printing, G.Z
    L = Z.pin1 - Z.pin0
    h = PB.pin_head_thickness
    r = PB.pin_dia / 2
    head = cyl(PB.pin_head_dia / 2, 0, h)
    shank = cyl(r, h - 0.01, L)
    s = head.fuse(shank)
    s = chamfer_edges_at_z(s, L, 0.4, rmax=r + 0.01)
    flat_y = -(r - pr.pin_print_flat)
    s = s.cut(box(-10, 10, -10, flat_y, -1, L + 1))
    return s.removeSplitter()


def planet_bushing(G):
    b = G.P.gears.face_width
    PB = G.P.pins_and_bushings
    L = b + 2 * PB.planet_bushing_protrusion
    ri = G.D.pin_hole_bushing / 2
    s = tube(PB.planet_bushing_od / 2, ri, 0, L)
    # two axial grease grooves in the bore
    for a in (0, 180):
        g = box(ri - 0.1, ri + 0.4, -0.35, 0.35, -1, L + 1)
        g.rotate(V(0, 0, 0), V(0, 0, 1), a)
        s = s.cut(g)
    s = chamfer_edges_at_z(s, 0.0, 0.3, rmax=ri + 0.01)
    s = chamfer_edges_at_z(s, L, 0.3, rmax=ri + 0.01)
    return s


def planet_placements(G, sun_deg=0.0, explode=None):
    """Placements for planet k (gear, bushing, pin) at the given sun angle."""
    Z = G.Z
    car, pl = gb_params.kinematics(G, sun_deg)
    out = []
    for k in range(G.N):
        x, y = planet_xy(G, k, car)
        gear = App.Placement(V(x, y, Z.planet0), App.Rotation(V(0, 0, 1), pl[k]))
        bush = App.Placement(V(x, y, Z.pbush0), App.Rotation(V(0, 0, 1), pl[k]))
        pin = App.Placement(V(x, y, Z.pin0), App.Rotation(V(0, 0, 1), G.planet_angles[k] + car - 90.0))
        out.append(dict(gear=gear, bush=bush, pin=pin))
    return out


# ------------------------------------------------------------------ shafts
def input_adapter(G):
    Z, D = G.Z, G.D
    SA, pr = G.P.sun_and_adapter, G.P.printing
    collar = cyl(SA.adapter_collar_dia / 2, Z.adapter0, Z.adapter_collar1)
    hexa = hexagon(SA.adapter_hex_af, Z.adapter_collar1 - 0.01, Z.adapter1, 30)
    s = collar.fuse(hexa)
    # bore: round, plus D-flat (material on +Y) where the motor shaft has its flat
    bore = cyl(D.adapter_bore / 2, Z.adapter0 - 1, Z.adapter1 + 1)
    z_flat0 = max(Z.adapter0, Z.motor_flat_start + 0.5)   # start past the shaft flat run-out
    fill = box(-5, 5, D.adapter_flat_from_axis, 5, z_flat0, Z.adapter1 + 2)
    bore_lo = cyl(D.adapter_bore / 2, Z.adapter0 - 1, z_flat0)
    bore_hi = cyl(D.adapter_bore / 2, z_flat0 - 0.01, Z.adapter1 + 1).cut(fill)
    s = s.cut(bore_lo).cut(bore_hi)
    # M3 set screw (along +Y), tapped M3 directly in the collar wall (pilot = tap drill)
    zs = Z.set_screw
    s = s.cut(Part.makeCylinder(pr.m3_tap_hole / 2, 20, V(0, 0, zs), V(0, 1, 0)))
    s = chamfer_edges_at_z(s, Z.adapter0, 0.4, rmin=SA.adapter_collar_dia / 2 - 0.01)
    return s.removeSplitter()


def output_shaft(G):
    Z, D, OS, pr = G.Z, G.D, G.P.output_shaft, G.P.printing
    r = OS.dia / 2
    drive = double_d(OS.drive_dia, OS.drive_flats, Z.shaft0, Z.plate1)
    journal = cyl(r, Z.plate1 - 0.01, Z.shaft1)
    s = drive.fuse(journal)
    s = s.cut(cyl(OS.relief_hole_dia / 2, Z.shaft0 - 1, Z.shaft0 + OS.relief_hole_depth))
    # print flat along the whole length (bed side, -Y) coplanar with the drive flat
    s = s.cut(box(-10, 10, -20, -(r - pr.shaft_print_flat), Z.shaft0 - 1, Z.shaft1 + 1))
    zc = Z.shaft1 - OS.dflat_length
    if OS.coupling == "dflat":
        s = s.cut(box(-10, 10, r - OS.dflat_depth, 10, zc, Z.shaft1 + 1))
    elif OS.coupling == "double_d":
        s = s.cut(box(-10, 10, r - OS.dflat_depth, 10, zc, Z.shaft1 + 1))
        s = s.cut(box(-10, 10, -10, -(r - OS.dflat_depth), zc, Z.shaft1 + 1))
    elif OS.coupling == "keyway":
        s = s.cut(box(-OS.keyway_width / 2, OS.keyway_width / 2, r - OS.keyway_depth, 10, zc, Z.shaft1 + 1))
    s = chamfer_edges_at_z(s, Z.shaft1, 0.5, rmax=r + 0.01)
    return s.removeSplitter()


def output_bushing(G):
    Z, D, PB = G.Z, G.D, G.P.pins_and_bushings
    ri = D.obush_id / 2
    fl = tube(PB.output_bushing_flange_dia / 2, ri, Z.flange0, Z.flange0 + PB.output_bushing_flange_thickness)
    sl = tube(PB.output_bushing_od / 2, ri, Z.flange0, Z.boss1)
    s = fl.fuse(sl)
    for a in (90, 270):
        g = box(ri - 0.1, ri + 0.45, -0.4, 0.4, Z.flange0 - 1, Z.boss1 + 1)
        g.rotate(V(0, 0, 0), V(0, 0, 1), a)
        s = s.cut(g)
    s = chamfer_edges_at_z(s, Z.flange0, 0.4, rmax=ri + 0.01)
    s = chamfer_edges_at_z(s, Z.boss1, 0.4, rmax=ri + 0.01)
    return s.removeSplitter()


# ------------------------------------------------------------------ housing group
def motor_plate(G):
    Z, D, M, MP, pr = G.Z, G.D, G.P.motor, G.P.motor_plate, G.P.printing
    s = outline_with_lobes(G, Z.mp0, Z.mp1)
    s = s.fuse(tube(D.spigot_od / 2, D.ledge / 2, Z.mp1 - 0.01, Z.spigot1))
    s = s.fuse(tube(D.lip_od / 2, D.lip_id / 2, Z.mp1 - 0.01, Z.lip1))
    s = s.removeSplitter()
    s = s.cut(cyl(D.pilot_recess / 2, Z.mp0 - 1, M.pilot_height + MP.pilot_clear / 2))
    s = s.cut(cyl(D.mp_center_hole / 2, Z.mp0 - 1, Z.mp1 + 1))
    s = s.cut(cyl(D.lip_id / 2, Z.mp1 - 1, Z.lip1 + 1))
    h = M.hole_spacing / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            s = s.cut(cyl(D.m3_clear / 2, Z.mp0 - 1, Z.mp1 + 1, sx * h, sy * h))
            s = s.cut(cyl((pr.m3_head_dia + 0.5 + pr.hole_comp) / 2, Z.mp1 - 3.2, Z.mp1 + 1, sx * h, sy * h))
    for (x, y), a in zip(tie_points(G), G.tie_angles):
        s = s.cut(cyl(D.m3_clear / 2, Z.mp0 - 1, Z.mp1 + 1, x, y))
        s = s.cut(hexagon(D.nut_trap_af, Z.mp0 - 1, Z.mp0 + G.P.housing.nut_trap_depth, a, x, y))
    # set-screw access channel (+Y, horizontal)
    ch = Part.makeCylinder(MP.set_screw_access_hole_dia / 2 + pr.hole_comp / 2, 60, V(0, 0, Z.set_screw), V(0, 1, 0))
    s = s.cut(ch)
    return s


def housing(G):
    Z, D, H = G.Z, G.D, G.P.housing
    s = outline_with_lobes(G, Z.housing0, Z.housing1)
    s = s.fuse(tube(G.hspig_ro, G.hspig_ri, Z.housing1 - 0.01, Z.housing1 + G.hspig_h))
    s = s.removeSplitter()
    rb = D.housing_bore / 2
    k = (D.ring_od / 2 - G.ring_chamfer) + Z.ring1 + G.cone_axial_gap   # cone: r + z = k
    zk = k - rb
    zl = k - D.ledge / 2
    void = revolve_profile([(0, Z.housing0 - 1), (rb, Z.housing0 - 1), (rb, zk), (D.ledge / 2, zl),
                            (D.ledge / 2, Z.housing1 + G.hspig_h + 1), (0, Z.housing1 + G.hspig_h + 1)])
    s = s.cut(void)
    for a in G.key_angles:
        x, y = D.ring_od / 2 * math.cos(math.radians(a)), D.ring_od / 2 * math.sin(math.radians(a))
        s = s.cut(cyl(D.key_groove_r, Z.housing0 - 1, Z.ring1 - G.ring_chamfer + 0.1, x, y))
    for x, y in tie_points(G):
        s = s.cut(cyl(D.m3_clear / 2, Z.housing0 - 1, Z.housing1 + 5, x, y))
    s = chamfer_edges_at_z(s, Z.housing0, 0.5, rmin=D.housing_bore / 2 - 0.01, rmax=D.housing_bore / 2 + 0.01)
    return s


def cover(G):
    Z, D, CV = G.Z, G.D, G.P.cover
    s = outline_with_lobes(G, Z.cover0, Z.cover1)
    s = s.fuse(cyl(CV.boss_dia / 2, Z.cover1 - 0.01, Z.boss1))
    s = s.removeSplitter()
    s = s.cut(cyl(D.cover_bush_bore / 2, Z.cover0 - 1, Z.boss1 + 1))
    s = s.cut(cyl(D.cover_flange_recess / 2, Z.cover0 - 1, Z.cover0 + (G.P.pins_and_bushings.output_bushing_flange_thickness
                                                                       - G.P.pins_and_bushings.output_bushing_flange_protrusion)))
    s = s.cut(tube(G.cgroove_ro, G.cgroove_ri, Z.cover0 - 1, Z.cover0 + G.cgroove_d))
    for x, y in tie_points(G):
        s = s.cut(cyl(D.m3_clear / 2, Z.cover0 - 1, Z.cover1 + 1, x, y))
    for i in range(CV.mount_hole_count):
        a = math.radians(360.0 * i / CV.mount_hole_count)
        r = CV.mount_hole_circle_dia / 2
        s = s.cut(cyl(D.m3_tap / 2, Z.cover1 - CV.mount_hole_depth, Z.cover1 + 1, r * math.cos(a), r * math.sin(a)))
    s = chamfer_edges_at_z(s, Z.boss1, 0.6, rmin=CV.boss_dia / 2 - 0.01, rmax=CV.boss_dia / 2 + 0.01)
    return s


# ------------------------------------------------------------------ reference (not printed)
def nema17_dummy(G):
    """Reference motor body + pilot (static, not a printed part)."""
    M = G.P.motor
    f = M.frame_size
    body = box(-f / 2, f / 2, -f / 2, f / 2, -M.body_length, 0)
    try:
        body = body.makeChamfer(4.0, [e for e in body.Edges if abs(e.BoundBox.XLength) < 1e-6 and abs(e.BoundBox.YLength) < 1e-6])
    except Exception:
        pass
    h = M.hole_spacing / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = body.cut(cyl(1.25, -4.5, 0.1, sx * h, sy * h))
    return body.fuse(cyl(M.pilot_dia / 2, 0, M.pilot_height))


def nema17_shaft(G):
    """Reference motor shaft (rotates with the input), 5 mm D-shaft."""
    M = G.P.motor
    shaft = cyl(M.shaft_dia / 2, M.pilot_height, M.shaft_length)
    return shaft.cut(box(-5, 5, M.shaft_dia / 2 - M.shaft_flat_depth, 5, M.shaft_length - M.shaft_flat_length, M.shaft_length + 1))


def hardware(G):
    """Simplified fasteners for the assembly: list of (name, shape)."""
    out = []
    Z, pr = G.Z, G.P.printing
    # tie bolts M3x35 SHCS, head on cover
    for i, (x, y) in enumerate(tie_points(G)):
        sh = cyl(1.5, Z.cover1 - 35.0, Z.cover1, x, y).fuse(cyl(2.75, Z.cover1, Z.cover1 + 3.0, x, y))
        out.append((f"TieBolt_M3x35_{i + 1}", sh))
        nut = hexagon(5.5, Z.mp0 + G.P.housing.nut_trap_depth - 2.4, Z.mp0 + G.P.housing.nut_trap_depth,
                      G.tie_angles[i], x, y).cut(cyl(1.5, -5, 50, x, y))
        out.append((f"Nut_M3_{i + 1}", nut))
    # motor screws M3x8 SHCS, head in counterbore
    h = G.P.motor.hole_spacing / 2
    i = 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            i += 1
            z_head = Z.mp1 - 3.2
            sh = cyl(1.5, z_head - 8.0, z_head, sx * h, sy * h).fuse(cyl(2.75, z_head, z_head + 3.0, sx * h, sy * h))
            out.append((f"MotorScrew_M3x8_{i}", sh))
    return out


# ------------------------------------------------------------------ calibration kit
CAL_STEPS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]


def cal_coupon(G):
    """Three rows of holes: 5 mm (pin), 8 mm (shaft), 12 mm (bushing OD) at nominal + step.
    Step index i is marked by i+1 small dots beside each hole. Holes are CAD sizes, i.e. they
    deliberately do NOT include hole_comp: the best-fitting hole tells you hole_comp + clearance."""
    W, Hh, T = 100.0, 50.0, 5.0
    s = box(0, W, 0, Hh, 0, T)
    rows = [(5.0, 9.0), (8.0, 23.0), (12.0, 40.0)]
    for nom, y in rows:
        for i, st in enumerate(CAL_STEPS):
            x = 10.0 + i * 16.0
            s = s.cut(cyl((nom + st) / 2, -1, T + 1, x, y))
            for j in range(i + 1):
                s = s.cut(cyl(0.5, T - 0.6, T + 1, x - 4.5 + j * 1.8, y + nom / 2 + 1.6 if nom < 12 else y - nom / 2 - 1.6))
    return s


def cal_mesh_jig(G):
    Z, D, PB, pr = G.Z, G.D, G.P.pins_and_bushings, G.P.printing
    T = 6.0
    a = G.center_distance
    plate = cyl(11.0, 0, T).fuse(cyl(9.0, 0, T, a, 0)).fuse(box(0, a, -8.0, 8.0, 0, T))
    peg = hexagon(G.P.sun_and_adapter.adapter_hex_af, T - 0.01, T + G.P.gears.face_width + G.P.gears.sun_extra_width, 30)
    s = plate.fuse(peg).removeSplitter()
    # planet pin: press hole through + D head pocket underneath, flat towards the sun peg
    s = s.cut(cyl(D.pin_hole_plate / 2, -1, T + 1, a, 0))
    flat = PB.pin_dia / 2 - pr.pin_print_flat + (pr.slip_clear + pr.hole_comp) / 2
    hd = cyl(D.pin_head_hole / 2, -1, PB.pin_head_thickness + 0.1).common(
        box(-10, 10, -flat, 10, -2, PB.pin_head_thickness + 1))
    hd.rotate(V(0, 0, 0), V(0, 0, 1), -90.0)
    hd.translate(V(a, 0, 0))
    return s.cut(hd)


def cal_ring_segment(G):
    T0, T1 = 0.0, G.P.gears.face_width + 2 * G.P.gears.planet_axial_gap
    ro = G.D.ring_od / 2
    body = tube(ro + 3.0, 30.0, T0, T1)
    former = prism(face_from_segments(gg.ring_former_outline(G)[0]), T0 - 1, T1 + 1)
    s = body.cut(former)
    half = 45.0
    wedge = prism(polygon_face([(0, 0), (60 * math.cos(math.radians(-half)), 60 * math.sin(math.radians(-half))),
                                (60, 0), (60 * math.cos(math.radians(half)), 60 * math.sin(math.radians(half)))]), T0 - 1, T1 + 1)
    s = s.common(wedge)
    s.translate(V(-30.0, 0, 0))   # keep near the origin for printing
    return s.removeSplitter()
