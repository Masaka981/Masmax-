"""Engineering calculations (pure Python): kinematics, torque, tooth loads and stresses,
pin / shaft / carrier / housing loading, friction losses, thermal limits.

All results are THEORETICAL. Motor torque is an input: the parameter
motor.holding_torque (null = not supplied). When it is null the report uses
motor.example_holding_torque_for_tables, clearly labelled as an example, and also
tabulates every result against motor torque so the user can read off their own motor.
Writes SOURCE/build/mech_calcs.json.
"""
import json
import math
import os

import gb_params

BUILD = os.path.join(gb_params.PROJECT, "SOURCE", "build")

# Lewis form factor Y, 20 deg full-depth teeth, load at tip (classical table)
LEWIS = {12: 0.245, 13: 0.261, 14: 0.277, 15: 0.290, 16: 0.296, 17: 0.303, 18: 0.309, 19: 0.314, 20: 0.322,
         21: 0.328, 22: 0.331, 24: 0.337, 26: 0.346, 28: 0.353, 30: 0.359, 34: 0.371, 38: 0.384, 43: 0.397,
         50: 0.409, 60: 0.422, 75: 0.435, 100: 0.447, 150: 0.460, 300: 0.472, 10 ** 6: 0.485}


def lewis_y(z):
    ks = sorted(LEWIS)
    if z <= ks[0]:
        return LEWIS[ks[0]]
    for a, b in zip(ks, ks[1:]):
        if a <= z <= b:
            return LEWIS[a] + (LEWIS[b] - LEWIS[a]) * (z - a) / (b - a)
    return LEWIS[ks[-1]]


def section_props(poly):
    """Area, centroid and second moments of a simple polygon [(x,y)...]."""
    A = cx = cy = Ixx = Iyy = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        c = x0 * y1 - x1 * y0
        A += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
        Ixx += (y0 * y0 + y0 * y1 + y1 * y1) * c
        Iyy += (x0 * x0 + x0 * x1 + x1 * x1) * c
    A /= 2
    cx /= 6 * A
    cy /= 6 * A
    Ixx = Ixx / 12 - A * cy * cy
    Iyy = Iyy / 12 - A * cx * cx
    return A, cx, cy, abs(Ixx), abs(Iyy)


def d_section(r, flats_y, n=720):
    """Circle radius r clipped to y in [ymin, ymax]."""
    ymin, ymax = flats_y
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = r * math.cos(t), r * math.sin(t)
        y = min(max(y, ymin), ymax)
        pts.append((x, y))
    return pts


def run(G=None, motor_torque=None):
    G = G or gb_params.load()
    P = G.P
    mat, an = P.material, P.analysis
    supplied = P.motor.holding_torque is not None
    Tm = motor_torque if motor_torque is not None else (P.motor.holding_torque if supplied
                                                        else P.motor.example_holding_torque_for_tables)
    m, a = G.m, G.alpha
    N, zs, zp, zr = G.N, G.zs, G.zp, G.zr
    b = P.gears.face_width
    rs, rp_, rr = G.sun.rp, G.planet.rp, G.ring.rp
    i = G.ratio
    R = dict(motor_torque_Nm=Tm, motor_torque_is_example=not supplied)

    # ---------------- kinematics
    R["kinematics"] = dict(
        ratio=i,
        willis="(n_s - n_c)/(n_r - n_c) = -Zr/Zs ; n_r = 0  =>  n_c = n_s * Zs/(Zs+Zr) = n_s/5",
        planet_speed_rel_carrier_per_input=-(zs / zp) * (1 - 1 / i),
        planet_speed_abs_per_input=1 / i - (zs / zp) * (1 - 1 / i),
        mesh_frequency_per_input_rev=zs * (1 - 1 / i),
        table=[dict(n_in=n, n_out=n / i, n_planet_rel=n * (zs / zp) * (1 - 1 / i),
                    n_planet_abs=n * (1 / i - (zs / zp) * (1 - 1 / i)),
                    pitch_line_velocity_m_s=(n * (1 - 1 / i)) * 2 * math.pi / 60 * rs / 1000)
               for n in (60, 150, 300, 600, 1000)],
    )
    eff = efficiency(G)
    R["efficiency"] = eff

    def loads(T):
        Ts = T
        Ft = Ts / (N * rs / 1000.0) * an.load_sharing_factor           # N per mesh, heaviest planet
        Ft_nom = Ts / (N * rs / 1000.0)
        Fr = Ft * math.tan(a)
        Fn = Ft / math.cos(a)
        Fpin = 2 * Ft
        Tc_theor = i * Ts
        Tc_est = i * Ts * eff["eta_greased"]
        Tring = Tc_theor - Ts
        return dict(T_sun=Ts, Ft_nominal=Ft_nom, Ft=Ft, Fr=Fr, Fn=Fn, F_pin=Fpin,
                    T_out_theoretical=Tc_theor, T_out_est_greased=Tc_est,
                    T_out_est_dry=i * Ts * eff["eta_dry"], T_ring_reaction=Tring)

    L = loads(Tm)
    R["loads"] = L
    # ---------------- gear teeth
    Kv = an.dynamic_factor
    sig_allow_static = mat.tensile_strength_xy_MPa
    sig_endur = mat.fatigue_ratio_assumed * mat.tensile_strength_xy_MPa
    E = mat.flexural_modulus_MPa
    nu = mat.poisson

    def teeth(Lx):
        out = {}
        for nm, z, Y in (("sun", zs, lewis_y(zs)), ("planet", zp, lewis_y(zp)), ("ring", zr, LEWIS[10 ** 6])):
            sig = Lx["Ft"] * Kv / (b * m * Y)
            out[nm] = dict(z=z, lewis_Y=Y, sigma_bending_MPa=sig, SF_static=sig_allow_static / sig,
                           SF_fatigue_assumed=sig_endur / sig)
        # Hertz contact at pitch point (cylinders)
        k = (1 - nu ** 2) / E * 2
        rho_s, rho_p, rho_r = rs * math.sin(a), rp_ * math.sin(a), rr * math.sin(a)
        Fn = Lx["Fn"]
        sh_sp = math.sqrt(Fn * (1 / rho_s + 1 / rho_p) / (math.pi * b * k))
        sh_pr = math.sqrt(Fn * (1 / rho_p - 1 / rho_r) / (math.pi * b * k))
        out["contact_sun_planet_MPa"] = sh_sp
        out["contact_planet_ring_MPa"] = sh_pr
        out["contact_SF_vs_compressive_yield"] = mat.compressive_yield_MPa / max(sh_sp, sh_pr)
        return out
    R["teeth"] = teeth(L)
    # ---------------- planet pin (straddle mounted)
    Z = G.Z
    pin_d = P.pins_and_bushings.pin_dia
    flat = P.printing.pin_print_flat
    sec = d_section(pin_d / 2, (-(pin_d / 2 - flat), pin_d / 2))
    A, cx, cy, Ixx, Iyy = section_props(sec)
    # load is tangential (along local x); bending about local y axis (Iyy), extreme fibre |x| = r
    Wb = Iyy / (pin_d / 2)
    span = (Z.plate0 + P.pins_and_bushings.pin_plate_engagement / 2) - (Z.cap0 + P.carrier.cap_thickness / 2)

    def pin(Lx):
        F = Lx["F_pin"]
        M_ss = F * span / 4
        sig = M_ss / Wb
        tau = 4 * F / (3 * A)
        Lb = b + 2 * P.pins_and_bushings.planet_bushing_protrusion
        p_bush = F / (pin_d * Lb)
        p_cap = (F / 2) / (pin_d * P.carrier.cap_thickness)
        p_plate = (F / 2) / (pin_d * P.pins_and_bushings.pin_plate_engagement)
        return dict(F_pin=F, span_mm=span, section_area=A, W_bending=Wb, M_simply_supported=M_ss,
                    sigma_bending_MPa=sig, tau_shear_MPa=tau,
                    SF_bending_static=mat.tensile_strength_xy_MPa / sig,
                    SF_bending_fatigue_assumed=sig_endur / sig,
                    bushing_pressure_MPa=p_bush, cap_bearing_MPa=p_cap, plate_bearing_MPa=p_plate)
    R["pin"] = pin(L)
    # ---------------- output shaft
    OS = P.output_shaft
    r = OS.dia / 2
    t_min = (r - P.printing.shaft_print_flat) + (r - (OS.dflat_depth if OS.coupling in ("dflat", "double_d") else 0))
    if OS.coupling == "keyway":
        t_min = (r - P.printing.shaft_print_flat) + r
    d_eff = min(OS.dia, t_min)
    tau_xy = mat.shear_strength_xy_MPa
    tau_il = mat.interlayer_shear_factor * mat.tensile_strength_z_MPa

    def shaft(Lx, T_out):
        T = T_out * 1000.0
        tau_j = 16 * T / (math.pi * OS.dia ** 3)
        tau_c = 16 * T / (math.pi * d_eff ** 3)
        # drive head in socket: flats bearing
        half_chord = math.sqrt((OS.drive_dia / 2) ** 2 - (OS.drive_flats / 2) ** 2)
        arm = 2.0 / 3.0 * half_chord + 0.5 * OS.drive_flats / 2
        F_flat = T / (2 * arm)
        area = P.carrier.socket_depth * half_chord / 2
        return dict(T_out_Nm=T_out, tau_journal_MPa=tau_j, d_eff_coupling=d_eff, tau_coupling_MPa=tau_c,
                    SF_torsion_xy=tau_xy / tau_c, SF_torsion_interlayer=tau_il / tau_c,
                    drive_flat_force_N=F_flat, drive_flat_bearing_MPa=F_flat / area,
                    SF_drive_bearing=mat.compressive_yield_MPa / (F_flat / area))
    R["shaft"] = shaft(L, L["T_out_theoretical"])
    # allowable external radial load on the output shaft (load 10 mm beyond the boss)
    lever = 10.0
    W = math.pi * d_eff ** 3 / 32
    F_rad = (mat.tensile_strength_xy_MPa / an.required_safety_factor) * W / lever
    Lbush = Z.boss1 - Z.flange0
    R["shaft_radial"] = dict(lever_mm=lever, W_mm3=W, F_radial_allow_N=F_rad,
                             bushing_length=Lbush,
                             bushing_pressure_at_allow_MPa=F_rad * (1 + lever / Lbush) / (OS.dia * Lbush / 2))
    # ---------------- carrier
    def carrier(Lx):
        Rcap = Lx["F_pin"] / 2
        web_h = Z.plate0 - Z.cap1
        M = Rcap * web_h
        # web section ~ rectangle: tangential width x radial depth
        wt, wr = 15.0, P.carrier.outer_radius - P.carrier.web_inner_radius
        Wweb = wr * wt ** 2 / 6
        sig = M / Wweb
        return dict(cap_reaction_per_pin_N=Rcap, web_height=web_h, web_moment_Nmm=M, web_W=Wweb,
                    web_sigma_MPa=sig, SF_web_interlayer=mat.tensile_strength_z_MPa / sig,
                    pin_bearing_plate_MPa=Rcap / (pin_d * P.pins_and_bushings.pin_plate_engagement))
    R["carrier"] = carrier(L)
    # ---------------- housing / ring
    H = P.housing

    def housing(Lx):
        T = Lx["T_ring_reaction"] * 1000.0
        rk = G.D.ring_od / 2
        Fk = T / (H.ring_key_count * rk)
        key_h = (Z.ring1 - G.ring_chamfer) - Z.ring0
        tau_key = Fk / (key_h * 2 * H.ring_key_radius)
        p_key = Fk / (key_h * H.ring_key_radius)
        Fr_total = N * Lx["Fr"]
        return dict(T_ring_Nm=Lx["T_ring_reaction"], key_force_N=Fk, key_shear_MPa=tau_key,
                    key_bearing_MPa=p_key, SF_key=mat.compressive_yield_MPa / p_key,
                    tie_bolts=H.tie_bolt_count, reaction_to_motor_Nm=Lx["T_out_theoretical"],
                    note="Ring reaction torque = (i-1) x input torque; the whole output reaction torque is "
                         "carried by the mounting (motor plate + tie bolts + external mounting).")
    R["housing"] = housing(L)
    # ---------------- thermal
    R["thermal"] = thermal(G, L, eff)
    # ---------------- sweep: limit motor torque for each criterion (SF >= required)
    sf_req = an.required_safety_factor
    crit = []
    for Tx in [0.05 * k for k in range(1, 15)]:
        Lx = loads(Tx)
        tx = teeth(Lx)
        px = pin(Lx)
        sx = shaft(Lx, Lx["T_out_theoretical"])
        cx_ = carrier(Lx)
        crit.append(dict(T_motor=Tx, T_out_theoretical=Lx["T_out_theoretical"],
                         T_out_est=Lx["T_out_est_greased"], Ft=Lx["Ft"],
                         SF_tooth_sun_static=tx["sun"]["SF_static"], SF_tooth_sun_fatigue=tx["sun"]["SF_fatigue_assumed"],
                         contact_MPa=tx["contact_sun_planet_MPa"], SF_pin=px["SF_bending_static"],
                         SF_shaft_xy=sx["SF_torsion_xy"], SF_shaft_interlayer=sx["SF_torsion_interlayer"],
                         SF_web=cx_["SF_web_interlayer"]))
    R["sweep"] = crit

    def limit(key):
        # SF scales ~1/T for all criteria used (linear) except contact (sqrt) -> solve analytically
        base = R["sweep"][0]
        return base["T_motor"] * base[key] / sf_req
    R["motor_torque_limits_at_SF"] = dict(
        required_SF=sf_req,
        tooth_bending_static=limit("SF_tooth_sun_static"),
        tooth_bending_fatigue_assumed=limit("SF_tooth_sun_fatigue"),
        pin_bending_static=limit("SF_pin"),
        output_shaft_torsion_xy=limit("SF_shaft_xy"),
        output_shaft_torsion_interlayer=limit("SF_shaft_interlayer"),
        carrier_web=limit("SF_web"),
    )
    lims = {k: v for k, v in R["motor_torque_limits_at_SF"].items() if k != "required_SF"}
    w = min(lims, key=lims.get)
    R["weakest_link"] = dict(criterion=w, motor_torque_limit_Nm=lims[w], output_torque_limit_theoretical_Nm=lims[w] * i)
    os.makedirs(BUILD, exist_ok=True)
    json.dump(R, open(os.path.join(BUILD, "mech_calcs.json"), "w"), indent=1)
    return R


def efficiency(G):
    """Theoretical efficiency estimate: tooth friction (Niemann H_V), planet bushing friction.
    Rolling (relative) power through both meshes is (1 - 1/i) of input power."""
    P = G.P
    a = G.alpha
    m = G.m
    pb = math.pi * m * math.cos(a)
    cd = G.center_distance
    S, Pl, R = G.sun, G.planet, G.ring
    # addendum contact ratios (path from pitch point / base pitch)
    e1 = (math.sqrt(S.ra_nominal ** 2 - S.rb ** 2) - S.rp * math.sin(a)) / pb
    e2 = (math.sqrt(Pl.ra_nominal ** 2 - Pl.rb ** 2) - Pl.rp * math.sin(a)) / pb
    eps = e1 + e2
    u = G.zp / G.zs
    Hv_sp = math.pi * (u + 1) / (G.zs * u) * (1 - eps + e1 ** 2 + e2 ** 2)
    # internal mesh: planet is pinion, u negative
    e1i = e2
    e2i = (R.rp * math.sin(a) - math.sqrt(R.r_tip_nominal ** 2 - R.rb ** 2)) / pb
    epsi = e1i + e2i
    ui = G.zr / G.zp
    Hv_pr = math.pi * abs(1 - 1 / ui) / G.zp * (1 - epsi + e1i ** 2 + e2i ** 2)
    rolling = 1 - 1 / G.ratio
    mu_b = P.analysis.bushing_friction_coef
    r_pin = P.pins_and_bushings.pin_dia / 2
    # bushing loss fraction: N * mu_b * F_pin * r_pin * w_rel / (T_s * w_s), F_pin = 2 T_s/(N r_s)
    bush = 2 * mu_b * (r_pin / S.rp) * (G.zs / G.zp) * rolling
    out = {}
    for tag, mu in (("dry", P.material.friction_coef_dry_PLA_PLA), ("greased", P.material.friction_coef_greased)):
        loss_mesh = mu * (Hv_sp + Hv_pr) * rolling
        out[f"mesh_loss_{tag}"] = loss_mesh
        out[f"eta_{tag}"] = max(0.0, 1 - loss_mesh - bush)
    out.update(Hv_sun_planet=Hv_sp, Hv_planet_ring=Hv_pr, eps1=e1, eps2=e2, eps_ring=e2i, rolling_power_fraction=rolling,
               bushing_loss=bush, mu_bushing=mu_b,
               note="Excludes churning/drag, misalignment, printed-surface roughness and the output bushing under "
                    "external load. Real printed gearboxes are typically less efficient: measure it.")
    return out


def thermal(G, L, eff):
    P = G.P
    mat = P.material
    zs, zp, i = G.zs, G.zp, G.ratio
    r_pin = P.pins_and_bushings.pin_dia / 2 / 1000
    rows = []
    # housing outer area (cylinder + ends) for a natural-convection estimate
    D, Hh = G.D.housing_od / 1000, (G.Z.cover1 - G.Z.mp0) / 1000
    A = math.pi * D * Hh + 2 * math.pi * (D / 2) ** 2
    h = 10.0
    for n in (60, 150, 300, 600, 1000):
        w_in = n * 2 * math.pi / 60
        P_in = L["T_sun"] * w_in
        w_rel = w_in * (zs / zp) * (1 - 1 / i)
        v = w_rel * r_pin
        Qb = P.analysis.bushing_friction_coef * L["F_pin"] * v
        loss = P_in * (1 - eff["eta_greased"])
        rows.append(dict(n_in=n, P_in_W=P_in, planet_bushing_sliding_m_s=v,
                         planet_bushing_PV_MPa_m_s=(L["F_pin"] / (P.pins_and_bushings.pin_dia *
                                                                  (P.gears.face_width + 0.6))) * v,
                         heat_per_planet_bushing_W=Qb, total_loss_W=loss,
                         housing_dT_K_estimate=loss / (h * A)))
    return dict(Tg_C=mat.glass_transition_C, max_service_C=mat.recommended_max_service_C,
                housing_area_m2=A, h_W_m2K=h, rows=rows,
                note="Loss heat estimate uses full motor torque continuously (worst case). Stepper motor cases "
                     "commonly run 50-80 C at rated current, above PLA's safe service temperature: the motor "
                     "plate is the thermally critical part.")


if __name__ == "__main__":
    r = run()
    print(json.dumps({k: r[k] for k in ("motor_torque_Nm", "motor_torque_is_example", "loads", "weakest_link",
                                        "motor_torque_limits_at_SF")}, indent=1))
    print("eta dry/greased", r["efficiency"]["eta_dry"], r["efficiency"]["eta_greased"])
    for k in ("teeth", "pin", "shaft", "shaft_radial", "carrier", "housing"):
        print(k, json.dumps(r[k], indent=None)[:600])
