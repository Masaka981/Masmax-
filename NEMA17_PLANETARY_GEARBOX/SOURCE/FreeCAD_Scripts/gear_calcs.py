"""PHASE 1 - gear architecture calculation and validation (pure Python).

Writes build/gear_calcs.json and prints a summary. Raises SystemExit(1) if any
architecture rule fails, so run_all.sh stops before any CAD is produced.
"""
import json
import math
import os
import sys

import gb_params
from gb_params import inv

OUT = os.path.join(gb_params.PROJECT, "SOURCE", "build")


def contact_ratio_external(r1a, r1b, r2a, r2b, a, alpha, pb):
    L = math.sqrt(r1a ** 2 - r1b ** 2) + math.sqrt(r2a ** 2 - r2b ** 2) - a * math.sin(alpha)
    return L / pb, L


def contact_ratio_internal(rpa, rpb, rra, rrb, a, alpha, pb):
    # rra = internal gear tip (minor) radius
    L = math.sqrt(rpa ** 2 - rpb ** 2) - math.sqrt(rra ** 2 - rrb ** 2) + a * math.sin(alpha)
    return L / pb, L


def run(G=None):
    G = G or gb_params.load()
    m, a = G.m, G.alpha
    zs, zp, zr, N = G.zs, G.zp, G.zr, G.N
    S, Pl, R = G.sun, G.planet, G.ring
    cd = G.center_distance
    pb = math.pi * m * math.cos(a)
    checks = []

    def chk(name, ok, value, rule):
        checks.append(dict(name=name, ok=bool(ok), value=value, rule=rule))

    chk("Concentricity Zr = Zs + 2Zp", zr == zs + 2 * zp, f"{zr} = {zs} + 2x{zp} = {zs + 2 * zp}", "equality")
    chk("Ratio i = 1 + Zr/Zs = 5", abs(G.ratio - 5.0) < 1e-12, f"{G.ratio:.6f}", "exactly 5:1")
    chk("Assembly (Zs+Zr)/N integer", (zs + zr) % N == 0, f"({zs}+{zr})/{N} = {(zs + zr) / N:g}", "integer")
    # equal spacing: planet angles in units of sun pitch & ring pitch
    sun_pitch = 360.0 / zs
    ring_pitch = 360.0 / zr
    sp_ok = all(abs((t / sun_pitch) - round(t / sun_pitch)) < 1e-9 and
                abs((t / ring_pitch) - round(t / ring_pitch)) < 1e-9 for t in G.planet_angles)
    chk("120 deg positions are whole sun & ring pitches", sp_ok,
        ", ".join(f"{t:g}deg={t / sun_pitch:g}ps/{t / ring_pitch:g}pr" for t in G.planet_angles), "integers")
    # neighbour condition
    planet_spacing = 2 * cd * math.sin(math.pi / N)
    neigh_gap = planet_spacing - 2 * Pl.ra_nominal
    chk("Neighbour (adjacent planet tips) clearance", neigh_gap > 2.0, f"{neigh_gap:.3f} mm",
        "> 2 mm (for carrier webs)")
    # undercut
    zmin = 2 * G.P.gears.addendum_coef / math.sin(a) ** 2
    chk("No undercut on sun (Z >= Zmin)", zs >= zmin, f"Zs={zs}, Zmin={zmin:.2f}", "Zs >= Zmin")
    # involute interference (contact must start on involute, above base circle)
    sa = math.sqrt(S.ra_nominal ** 2 - S.rb ** 2)
    pa = math.sqrt(Pl.ra_nominal ** 2 - Pl.rb ** 2)
    ra_ = math.sqrt(R.r_tip_nominal ** 2 - R.rb ** 2)
    sinT = cd * math.sin(a)
    start_sun = sinT - pa
    start_pl_s = sinT - sa
    start_pl_r = ra_ - sinT       # internal: planet's lowest contact point from its tangency point
    chk("Sun: contact starts above base circle", start_sun >= 0, f"T1A = {start_sun:.3f} mm", ">= 0")
    chk("Planet (sun mesh): contact above base circle", start_pl_s >= 0, f"T2A = {start_pl_s:.3f} mm", ">= 0")
    chk("Planet (ring mesh): contact above base circle", start_pl_r >= 0, f"T2E = {start_pl_r:.3f} mm", ">= 0")
    r_start_sun = math.hypot(S.rb, start_sun)
    r_start_pl_s = math.hypot(Pl.rb, start_pl_s)
    r_start_pl_r = math.hypot(Pl.rb, start_pl_r)
    chk("Ring tip outside its base circle", R.r_tip_nominal > R.rb, f"{R.r_tip_nominal:.3f} > {R.rb:.3f}", "involute exists")
    chk("Internal tip-fouling margin Zr - Zp", zr - zp >= 10, f"{zr - zp}", ">= 10 (20 deg full depth)")
    eps_sp, L_sp = contact_ratio_external(S.ra_nominal, S.rb, Pl.ra_nominal, Pl.rb, cd, a, pb)
    eps_pr, L_pr = contact_ratio_internal(Pl.ra_nominal, Pl.rb, R.r_tip_nominal, R.rb, cd, a, pb)
    chk("Contact ratio sun-planet", eps_sp >= 1.2, f"{eps_sp:.3f}", ">= 1.2")
    chk("Contact ratio planet-ring", eps_pr >= 1.2, f"{eps_pr:.3f}", ">= 1.2")
    # tip thickness (as modelled)
    def tip_thk(rb, ra, psi_b):
        return 2 * ra * (psi_b - inv(math.acos(rb / ra)))
    st_s = tip_thk(S.rb, S.ra, S.psi_b)
    st_p = tip_thk(Pl.rb, Pl.ra, Pl.psi_b)
    # ring tooth thickness at its tip radius = pitch arc - space arc
    ar = math.acos(R.rb / R.r_tip)
    st_r = R.r_tip * (2 * math.pi / zr - 2 * (R.psi_b_space - inv(ar)))
    for nm, v in (("sun", st_s), ("planet", st_p), ("ring", st_r)):
        chk(f"Tip land width {nm} (as modelled)", v >= 0.25 * m, f"{v:.3f} mm", ">= 0.25 m")
    # radial tip clearances in mesh
    c_sp = cd - S.ra - Pl.rf
    c_ps = cd - Pl.ra - S.rf
    c_pr = R.r_root - (cd + Pl.ra)
    c_rp = R.r_tip - (cd + Pl.rf)
    for nm, v in (("sun tip / planet root", c_sp), ("planet tip / sun root", c_ps),
                  ("planet tip / ring root", c_pr), ("ring tip / planet root", c_rp)):
        chk(f"Radial clearance {nm}", v >= 0.2 * m, f"{v:.3f} mm", ">= 0.2 m")
    # carrier / web geometry
    w_in = G.P.carrier.web_inner_radius
    chk("Carrier web clears sun tip", w_in - S.ra_nominal >= 1.0, f"{w_in - S.ra_nominal:.2f} mm", ">= 1 mm")
    chk("Carrier web clears ring tip", R.r_tip_nominal - G.P.carrier.outer_radius >= 1.0,
        f"{R.r_tip_nominal - G.P.carrier.outer_radius:.2f} mm", ">= 1 mm")
    # web width at pitch radius of the web screw
    rw = G.web_screw_r
    # numeric: angular extent at radius rw that is >= web_clear_r from both neighbouring pins
    def dist_to_pin(r, ang_deg, pin_deg):
        t = math.radians(ang_deg - pin_deg)
        return math.sqrt(r * r + cd * cd - 2 * r * cd * math.cos(t))
    wa = G.web_angles[0]
    lo = wa
    while dist_to_pin(rw, lo, G.planet_angles[0]) > G.web_clear_r:
        lo -= 0.01
    web_width_deg = 2 * (wa - lo)
    web_width = math.radians(web_width_deg) * rw
    chk("Carrier web width at screw radius", web_width >= 3 * G.D.m3_tap, f"{web_width:.2f} mm",
        ">= 3 x screw pilot")
    # pin / bushing / planet hub walls
    wall_hub = Pl.rf - G.D.planet_bore / 2
    chk("Planet hub wall (root - bushing bore)", wall_hub >= 2.0, f"{wall_hub:.2f} mm", ">= 2 mm")
    wall_bush = (G.D.pbush_od - G.D.pin_hole_bushing) / 2
    chk("Planet bushing wall", wall_bush >= 1.2, f"{wall_bush:.2f} mm", ">= 3 perimeters (1.2 mm)")
    wall_sun = S.rf - G.D.sun_hex_hole / 2 / math.cos(math.radians(30))
    chk("Sun wall (root - hex corner)", wall_sun >= 1.6, f"{wall_sun:.2f} mm", ">= 4 perimeters (1.6 mm)")
    wall_adapter = (G.D.adapter_hex - G.D.adapter_bore) / 2
    chk("Adapter wall at hex flat", wall_adapter >= 1.6, f"{wall_adapter:.2f} mm", ">= 1.6 mm")
    ring_rim = (G.D.ring_od / 2) - R.r_root
    chk("Ring rim thickness under teeth", ring_rim >= 2.5 * m, f"{ring_rim:.2f} mm", ">= 2.5 m")
    hw = (G.D.housing_od - G.D.housing_bore) / 2
    chk("Housing wall", hw >= 3.0, f"{hw:.2f} mm", "3-4 mm minimum (brief)")
    hwg = G.D.housing_od / 2 - (G.D.ring_od / 2 + G.D.key_groove_r)
    chk("Housing wall at key groove", hwg >= 3.0, f"{hwg:.2f} mm", ">= 3 mm")
    # motor shaft length vs relief
    Z = G.Z
    allowed = Z.socket0 + G.P.output_shaft.relief_hole_depth - 0.5
    chk("Motor shaft end clears output shaft", Z.motor_shaft_end <= allowed,
        f"shaft end z={Z.motor_shaft_end:.1f}, allowed <= {allowed:.1f}", "trim shaft if exceeded")
    chk("Motor D-flat engages adapter", Z.motor_flat_start < Z.adapter1 - 5.0,
        f"flat from z={Z.motor_flat_start:.1f}, adapter top z={Z.adapter1:.1f}", ">= 5 mm of D engagement")
    body_len = Z.cover1 - Z.mp0
    chk("Body length (motor face to cover face)", 35.0 <= body_len <= 45.0, f"{body_len:.2f} mm", "35-45 mm target")

    gears = {}
    for nm, g_, internal in (("sun", S, False), ("planet", Pl, False), ("ring", R, True)):
        d = dict(z=g_.z, module=m, pressure_angle_deg=math.degrees(a),
                 pitch_dia=2 * g_.rp, base_dia=2 * g_.rb,
                 circular_pitch=math.pi * m, base_pitch=pb)
        if internal:
            d.update(tip_dia_nominal=2 * R.r_tip_nominal, tip_dia_cad=2 * R.r_tip,
                     root_dia=2 * R.r_root, tooth_thk_nominal=R.s_nominal,
                     space_width_cad=R.e, tooth_thk_cad=R.s, tip_land=st_r,
                     outer_dia=G.D.ring_od)
        else:
            d.update(tip_dia_nominal=2 * g_.ra_nominal, tip_dia_cad=2 * g_.ra,
                     root_dia=2 * g_.rf, tooth_thk_nominal=g_.s_nominal,
                     tooth_thk_cad=g_.s, thinning_backlash=g_.thinning,
                     tip_land=(st_s if nm == "sun" else st_p), root_fillet_r=g_.rfillet)
        gears[nm] = d
    res = dict(
        ratio=G.ratio, center_distance=cd, center_distance_ring=G.center_distance_ring,
        assembly_quotient=G.assembly_quotient, planet_angles=G.planet_angles,
        planet_phase_deg=[gb_params.planet_phase_deg(G, k) for k in range(N)],
        planet_spacing=planet_spacing, neighbour_gap=neigh_gap,
        contact_ratio_sp=eps_sp, contact_ratio_pr=eps_pr, path_contact_sp=L_sp, path_contact_pr=L_pr,
        r_start_sun=r_start_sun, r_start_planet_sun_mesh=r_start_pl_s, r_start_planet_ring_mesh=r_start_pl_r,
        z_min_undercut=zmin,
        backlash_designed_sp=G.backlash_designed_sp, backlash_designed_pr=G.backlash_designed_pr,
        backlash_cad_sp=G.backlash_with_comp_sp, backlash_cad_pr=G.backlash_with_comp_pr,
        normal_backlash_sp=G.backlash_designed_sp * math.cos(a),
        normal_backlash_pr=G.backlash_designed_pr * math.cos(a),
        radial_clearances=dict(sun_tip_planet_root=c_sp, planet_tip_sun_root=c_ps,
                               planet_tip_ring_root=c_pr, ring_tip_planet_root=c_rp),
        web_width=web_width, body_length=body_len,
        z_stack={k: v for k, v in G.Z.items()},
        diameters={k: v for k, v in G.D.items()},
        gears=gears, checks=checks)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "gear_calcs.json"), "w") as f:
        json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    r = run()
    for k in ("ratio", "center_distance", "contact_ratio_sp", "contact_ratio_pr", "neighbour_gap"):
        print(f"{k:22s} {r[k]:.4f}")
    for nm, d in r["gears"].items():
        print(nm, {k: round(v, 4) if isinstance(v, float) else v for k, v in d.items()})
    bad = 0
    for c in r["checks"]:
        print(("PASS " if c["ok"] else "FAIL ") + f"{c['name']:48s} {c['value']}  [{c['rule']}]")
        bad += not c["ok"]
    print(f"{len(r['checks']) - bad}/{len(r['checks'])} architecture checks passed")
    sys.exit(1 if bad else 0)
