"""Central derived-geometry module for the NEMA 17 5:1 planetary gearbox.

Reads SOURCE/Parameter_Configuration/gearbox_parameters.json and derives every
dimension used by the CAD, the checks and the reports. Pure Python (math only),
so it runs both inside FreeCAD (freecadcmd) and in a normal Python interpreter.

Coordinate system (assembly):
    origin = centre of the NEMA 17 mounting face, +Z towards the gearbox output.
    planet 0 sits on +X; planets are spaced 360/N degrees counter-clockwise.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
PARAM_FILE = os.path.join(PROJECT, "SOURCE", "Parameter_Configuration", "gearbox_parameters.json")


def inv(a):
    """Involute function inv(a) = tan(a) - a (a in radians)."""
    return math.tan(a) - a


class NS(dict):
    """dict with attribute access."""
    __getattr__ = dict.__getitem__

    def __setattr__(self, k, v):
        self[k] = v


def _ns(d):
    return NS({k: (_ns(v) if isinstance(v, dict) else v) for k, v in d.items()})


def load(path=PARAM_FILE):
    with open(path) as f:
        raw = json.load(f)
    P = _ns(raw)
    G = NS()            # derived values
    G.P = P
    g, pr = P.gears, P.printing
    m = g.module
    a = math.radians(g.pressure_angle)
    G.m, G.alpha = m, a
    zs, zp, zr, N = g.z_sun, g.z_planet, g.z_ring, g.n_planets
    G.zs, G.zp, G.zr, G.N = zs, zp, zr, N

    # ---------------- gear train relations ----------------
    G.ratio = 1.0 + zr / zs                     # carrier output, ring fixed, sun input
    G.center_distance = m * (zs + zp) / 2.0     # sun-planet == ring-planet (x = 0)
    G.center_distance_ring = m * (zr - zp) / 2.0
    G.assembly_quotient = (zs + zr) / N
    G.planet_angles = [360.0 * k / N for k in range(N)]

    # ---------------- per-gear geometry ----------------
    jt = g.backlash_per_mesh
    d_fc = g.flank_print_comp
    ha, hf = g.addendum_coef * m, g.dedendum_coef * m
    # tooth thickness change at the pitch circle from a normal flank offset d_fc:
    # an involute offset along its normal by d is the same involute rotated by d/rb,
    # i.e. an arc-thickness change of 2*d/cos(alpha) at the pitch circle (per tooth).
    ds_comp = 2.0 * d_fc / math.cos(a)

    def ext_gear(z, thin):
        rp = m * z / 2.0
        d = NS(z=z, rp=rp, rb=rp * math.cos(a), ra=rp + ha - g.tip_print_comp,
               ra_nominal=rp + ha, rf=rp - hf, s_nominal=math.pi * m / 2.0)
        d.s = d.s_nominal - thin - ds_comp           # CAD tooth thickness at pitch circle
        d.thinning = thin
        d.psi_b = d.s / (2 * rp) + inv(a)            # half tooth angle at base circle
        d.rfillet = g.root_fillet_coef * m
        return d

    G.sun = ext_gear(zs, jt / 2.0)
    G.planet = ext_gear(zp, jt / 2.0)
    # ring: internal gear. Described by the 'space former' (an external-gear-like body whose
    # teeth are the ring's tooth spaces).  Space width = nominal + jt/2 + comp.
    rp = m * zr / 2.0
    R = NS(z=zr, rp=rp, rb=rp * math.cos(a), r_tip=rp - ha + g.tip_print_comp,
           r_tip_nominal=rp - ha, r_root=rp + hf, s_nominal=math.pi * m / 2.0)
    R.e = R.s_nominal + jt / 2.0 + ds_comp           # CAD space width at pitch circle
    R.s = math.pi * m - R.e                          # CAD tooth thickness at pitch circle
    R.psi_b_space = R.e / (2 * rp) + inv(a)          # half angle of the space at base circle
    G.ring = R
    G.backlash_designed_sp = G.sun.thinning + G.planet.thinning
    G.backlash_designed_pr = G.planet.thinning + jt / 2.0
    G.backlash_with_comp_sp = G.backlash_designed_sp + 2 * ds_comp
    G.backlash_with_comp_pr = G.backlash_designed_pr + 2 * ds_comp

    # ---------------- motor ----------------
    M = P.motor
    G.motor_hole_r = math.hypot(M.hole_spacing / 2.0, M.hole_spacing / 2.0)

    # ---------------- axial stack (Z positions) ----------------
    hc = pr.hole_comp
    ac = pr.axial_running_clear
    MP, C, PB, OS, H, CV, SA = (P.motor_plate, P.carrier, P.pins_and_bushings, P.output_shaft,
                                P.housing, P.cover, P.sun_and_adapter)
    b = g.face_width
    gp = g.planet_axial_gap
    Z = NS()
    Z.mp0, Z.mp1 = 0.0, MP.thickness
    Z.cap0 = Z.mp1 + ac
    Z.cap1 = Z.cap0 + C.cap_thickness
    Z.planet0 = Z.cap1 + gp
    Z.planet1 = Z.planet0 + b
    Z.pbush0 = Z.planet0 - PB.planet_bushing_protrusion
    Z.pbush1 = Z.planet1 + PB.planet_bushing_protrusion
    Z.plate0 = Z.planet1 + gp
    Z.plate1 = Z.plate0 + C.plate_thickness
    Z.ring0, Z.ring1 = Z.cap1, Z.plate0          # ring width = b + 2*gp
    Z.sun1 = Z.planet1
    Z.sun0 = Z.planet0 - g.sun_extra_width
    Z.spigot1 = Z.ring0                           # motor-plate spigot supports the ring
    Z.lip1 = Z.cap1 - ac                          # journal lip top (inside cap bore)
    Z.adapter0 = M.pilot_height + SA.adapter_bottom_gap
    Z.adapter_collar1 = Z.sun0
    Z.adapter1 = Z.sun1
    Z.socket0 = Z.plate1 - C.socket_depth
    Z.cover0 = Z.plate1 + ac + PB.output_bushing_flange_protrusion
    Z.flange0 = Z.plate1 + ac
    Z.cover1 = Z.cover0 + CV.thickness
    Z.boss1 = Z.cover1 + CV.boss_length
    Z.housing0, Z.housing1 = Z.mp1, Z.cover0
    Z.shaft0 = Z.socket0
    Z.shaft_journal0 = Z.plate1
    Z.shaft1 = Z.boss1 + OS.stub_length
    Z.pin0 = Z.cap0                                # pin head flush with cap bottom
    Z.pin1 = Z.plate0 + PB.pin_plate_engagement
    Z.set_screw = (M.pilot_height + MP.pilot_clear / 2 + Z.mp1) / 2.0
    Z.motor_shaft_end = M.shaft_length
    Z.motor_flat_start = M.shaft_length - M.shaft_flat_length
    G.Z = Z

    # ---------------- radial dims ----------------
    D = NS()
    D.pin = PB.pin_dia
    D.pin_hole_bushing = PB.pin_dia + pr.running_clear + hc       # planet bushing bore
    D.pin_hole_cap = PB.pin_dia + pr.locating_clear + hc          # carrier cap (locating)
    D.pin_hole_plate = PB.pin_dia - pr.press_interference + hc    # carrier plate (press)
    D.pin_head = PB.pin_head_dia
    D.pin_head_hole = PB.pin_head_dia + pr.slip_clear + hc
    D.pbush_od = PB.planet_bushing_od
    D.planet_bore = PB.planet_bushing_od - pr.press_interference + hc
    D.obush_od = PB.output_bushing_od
    D.obush_id = OS.dia + pr.running_clear + hc
    D.obush_flange = PB.output_bushing_flange_dia
    D.cover_bush_bore = PB.output_bushing_od - pr.press_interference + hc
    D.cover_flange_recess = PB.output_bushing_flange_dia + pr.slip_clear + hc
    D.shaft = OS.dia
    D.shaft_drive = OS.drive_dia
    D.shaft_drive_flats = OS.drive_flats
    D.socket = OS.drive_dia + pr.locating_clear + hc
    D.socket_flats = OS.drive_flats + pr.locating_clear + hc
    D.cap_bore = C.cap_bore_dia + pr.running_clear + hc
    D.lip_od = C.cap_bore_dia
    D.lip_id = MP.journal_lip_inner_dia
    D.adapter_bore = M.shaft_dia + SA.bore_fit_clear + hc
    D.adapter_flat_from_axis = (M.shaft_dia - M.shaft_flat_depth) - M.shaft_dia / 2.0 + \
        (SA.bore_fit_clear + hc) / 2.0
    D.adapter_hex = SA.adapter_hex_af
    D.sun_hex_hole = SA.adapter_hex_af + pr.locating_clear + hc
    D.collar = SA.adapter_collar_dia
    D.mp_center_hole = MP.center_hole_dia + hc
    D.pilot_recess = M.pilot_dia + MP.pilot_clear + hc
    D.ring_od = H.ring_outer_dia
    D.housing_bore = H.ring_outer_dia + pr.slip_clear + hc
    D.spigot_od = H.ring_outer_dia
    D.ledge = H.ledge_inner_dia
    D.housing_od = H.outer_dia
    D.key_r = H.ring_key_radius
    D.key_groove_r = H.ring_key_radius + (pr.slip_clear + hc) / 2.0
    D.m3_clear = pr.m3_clear_hole + hc
    D.m3_tap = pr.m3_tap_hole
    D.nut_trap_af = pr.m3_nut_af + pr.slip_clear + hc
    G.D = D

    # ring chamfer / housing cone seat
    G.ring_chamfer = 2.0
    G.cone_axial_gap = 0.10
    # housing top spigot / cover groove
    G.hspig_ri, G.hspig_ro, G.hspig_h = 37.0, 39.0, 1.5
    G.cgroove_ri = G.hspig_ri - (pr.slip_clear + hc) / 2.0
    G.cgroove_ro = G.hspig_ro + (pr.slip_clear + hc) / 2.0
    G.cgroove_d = G.hspig_h + 0.1

    # carrier web geometry
    G.web_angles = [a0 + 180.0 / N for a0 in G.planet_angles]
    G.web_clear_r = G.planet.ra_nominal + C.web_planet_clearance
    G.web_screw_r = G.center_distance + 0.5
    # tie bolts
    G.tie_angles = [H.tie_bolt_angle_offset + 360.0 * k / H.tie_bolt_count
                    for k in range(H.tie_bolt_count)]
    G.tie_r = H.tie_bolt_circle_dia / 2.0
    G.key_angles = [360.0 * k / H.ring_key_count for k in range(H.ring_key_count)]
    return G


def planet_phase_deg(G, k):
    """Rotation of planet k (about its own axis, global frame) at sun angle 0 so that every
    planet meshes: the sun has a tooth pointing at each planet (planet angles are integer
    multiples of the sun pitch when (Zs+Zr)/N is an integer), so the planet must present
    a tooth space towards the sun."""
    theta = G.planet_angles[k]
    return theta + 180.0 + 180.0 / G.zp


def kinematics(G, sun_deg):
    """Absolute angles (deg) for a given sun angle, ring fixed.
    returns carrier angle, list of planet self-rotation angles (absolute, global frame)."""
    car = sun_deg / G.ratio
    # relative to carrier: planet turns -(Zs/Zp) times the sun's relative rotation
    planets = []
    for k in range(G.N):
        rel = -(G.zs / G.zp) * (sun_deg - car)
        planets.append(planet_phase_deg(G, k) + car + rel)
    return car, planets


if __name__ == "__main__":
    G = load()
    print("ratio", G.ratio, "a", G.center_distance)
    for k, v in G.Z.items():
        print(f"  Z.{k:18s} {v:8.3f}")
