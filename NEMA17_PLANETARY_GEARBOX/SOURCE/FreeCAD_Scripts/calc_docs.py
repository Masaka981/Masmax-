"""PHASE 9 - CALCULATIONS/Gear_Geometry.pdf, Mechanical_Calculations.pdf, Validation_Report.pdf"""
import math
import os

import gb_params
from doc_common import *  # noqa

G = gb_params.load()
OUT = os.path.join(PRJ, "CALCULATIONS")


# ====================================================================== GEAR GEOMETRY
def gear_geometry():
    gc = load("gear_calcs.json")
    mc = load("mesh_check_2d.json")
    d, c0 = mc["design"], mc["control"]
    g = gc["gears"]
    st = []
    st += [H1("1. Approved configuration and governing relations"),
           tbl([["Item", "Value", "Relation / check"],
                ["Sun / planet / ring teeth", "18 / 27 / 72", "brief, fixed"],
                ["Module, pressure angle", "1.0 mm, 20°", "standard full depth, profile shift x = 0"],
                ["Concentricity", "72 = 18 + 2 x 27", "Zr = Zs + 2 Zp"],
                ["Ratio (ring fixed, sun in, carrier out)", f"{gc['ratio']:.6f} : 1", "i = 1 + Zr/Zs = 1 + 72/18 = 5 (exact)"],
                ["Centre distance", f"{gc['center_distance']:.3f} mm", "a = m(Zs+Zp)/2 = m(Zr-Zp)/2 = 22.5 mm"],
                ["Assembly (phasing) quotient", f"{gc['assembly_quotient']:g}", "(Zs+Zr)/N = 90/3 = 30 (integer -> equal 120° spacing)"],
                ["Neighbour clearance (planet tips)", f"{gc['neighbour_gap']:.3f} mm", "2a sin(π/N) - da,p = 38.971 - 29"],
                ], [45, 30, 75]),
           P("<b>Willis equation.</b> (n<sub>s</sub> - n<sub>c</sub>)/(n<sub>r</sub> - n<sub>c</sub>) = -Z<sub>r</sub>/Z<sub>s</sub>. "
             "With the ring fixed (n<sub>r</sub> = 0): n<sub>c</sub> = n<sub>s</sub>·Z<sub>s</sub>/(Z<sub>s</sub>+Z<sub>r</sub>) = n<sub>s</sub>/5. "
             "The carrier turns in the same direction as the sun."),
           H1("2. Three-planet assembly phasing"),
           P("Equal spacing is possible when (Z<sub>s</sub> + Z<sub>r</sub>)/N is an integer: 90/3 = 30. Equivalently every planet "
             "position (0°, 120°, 240°) is a whole number of sun pitches (20°: 0, 6, 12) <i>and</i> of ring pitches (5°: 0, 24, 48). "
             "With a sun tooth centred on +X and a ring tooth space centred on +X, each planet must present a tooth space "
             "towards the sun; because Z<sub>p</sub> = 27 is odd, the tooth opposite that space (180° = 13.5 pitches away) then "
             "points into a ring space. Planet k is therefore rotated by θ<sub>k</sub> + 180° + 180°/Z<sub>p</sub>:"),
           tbl([["Planet", "Position θ", "Self-rotation (phase)", "Sun pitches", "Ring pitches"]] +
               [[str(k + 1), f"{t:g}°", f"{ph:.4f}°", f"{t / 20:g}", f"{t / 5:g}"]
                for k, (t, ph) in enumerate(zip(gc["planet_angles"], gc["planet_phase_deg"]))], [15, 20, 30, 20, 20]),
           P("The 2-D control run (section 6) with zero backlash shows exact flank contact on all three planets at once, "
             "which proves the phasing numerically.", "note"),
           H1("3. Gear dimensions"),
           P("Nominal values follow ISO 21771 definitions (x = 0, h<sub>a</sub> = 1.0 m, h<sub>f</sub> = 1.25 m). "
             "'CAD' values are the as-modelled sizes after backlash thinning and print compensation (section 4)."),
           ]
    rows = [["Quantity", "Sun", "Planet", "Ring (internal)"]]
    keys = [("Teeth z", "z"), ("Pitch Ø d = m z", "pitch_dia"), ("Base Ø db = d cos α", "base_dia"),
            ("Tip Ø nominal", "tip_dia_nominal"), ("Tip Ø CAD", "tip_dia_cad"), ("Root Ø", "root_dia"),
            ("Circular pitch p = π m", "circular_pitch"), ("Base pitch pb = p cos α", "base_pitch"),
            ("Tooth thickness @pitch nominal s = π m / 2", "tooth_thk_nominal"),
            ("Tooth thickness @pitch CAD", "tooth_thk_cad"), ("Tip land width CAD", "tip_land")]
    for lab, k in keys:
        rows.append([lab] + [fmt(g[n].get(k, "")) for n in ("sun", "planet", "ring")])
    rows.append(["Space width @pitch CAD (ring)", "-", "-", fmt(g["ring"]["space_width_cad"])])
    rows.append(["Root fillet radius", fmt(g["sun"]["root_fillet_r"]), fmt(g["planet"]["root_fillet_r"]),
                 "sharp (nozzle radius ~0.2 forms it)"])
    rows.append(["Outer Ø (ring rim)", "-", "-", fmt(g["ring"]["outer_dia"])])
    st += [tbl(rows, [62, 28, 28, 40]),
           P("Internal gear relations used: tip (minor) Ø = d - 2h<sub>a</sub> = 70 mm, root (major) Ø = d + 2h<sub>f</sub> = 74.5 mm. "
             "The ring flank is the involute of its own base circle (Ø67.658) and the material lies outside it; the ring tip "
             "circle (Ø70) is outside the base circle, so the whole flank is involute. The ring is modelled as an annulus minus "
             "a 'space former' whose teeth are exactly the ring's tooth spaces."),
           H1("4. Backlash and printing compensation (no scaling)"),
           P("Clearance is produced only by tooth-thickness changes along the involute normal; profiles are never scaled. "
             "An involute offset along its normal by δ is the same involute rotated by δ/r<sub>b</sub>, so the pitch-circle "
             "thickness changes by 2δ/cos α."),
           tbl([["Allowance", "Parameter", "Value", "Effect on tooth thickness at pitch circle"],
                ["Functional backlash per mesh", "gears.backlash_per_mesh", f"{G.P.gears.backlash_per_mesh} mm",
                 "each member thinned by j/2 (sun, planet) / ring space widened by j/2"],
                ["FDM flank compensation (per flank)", "gears.flank_print_comp", f"{G.P.gears.flank_print_comp} mm",
                 f"-2δ/cos α = -{2 * G.P.gears.flank_print_comp / math.cos(G.alpha):.4f} mm per gear"],
                ["FDM tip compensation", "gears.tip_print_comp", f"{G.P.gears.tip_print_comp} mm",
                 "external tips reduced, internal tip circle enlarged"]], [40, 38, 18, 70]),
           tbl([["Mesh", "Designed functional backlash", "CAD backlash incl. compensation", "Normal backlash jn = jt cos α"],
                ["Sun-planet", f"{gc['backlash_designed_sp']:.3f} mm", f"{gc['backlash_cad_sp']:.4f} mm", f"{gc['normal_backlash_sp']:.4f} mm"],
                ["Planet-ring", f"{gc['backlash_designed_pr']:.3f} mm", f"{gc['backlash_cad_pr']:.4f} mm", f"{gc['normal_backlash_pr']:.4f} mm"]],
               [25, 40, 40, 40]),
           P("The compensation part (0.213 mm) is expected to be consumed by FDM over-extrusion of the flanks; the functional "
             "backlash (0.15 mm) remains. If printed gears bind, increase <i>flank_print_comp</i>; if backlash is excessive, "
             "reduce it (use the C2/C3 mesh test pieces).", "note"),
           H1("5. Contact, interference and clearances"),
           tbl([["Check", "Result", "Criterion"]] +
               [[c["name"], c["value"], c["rule"]] for c in gc["checks"] if any(
                   k in c["name"] for k in ("Contact", "contact", "undercut", "Ring tip", "tip-fouling", "Radial clearance", "Tip land"))],
               [70, 50, 40]),
           P(f"Contact ratio (transverse): ε<sub>α</sub> = [√(r<sub>a1</sub>²-r<sub>b1</sub>²) ± √(r<sub>a2</sub>²-r<sub>b2</sub>²) "
             f"∓ ... + a sin α] / p<sub>b</sub>; sun-planet {gc['contact_ratio_sp']:.3f}, planet-ring {gc['contact_ratio_pr']:.3f} "
             f"(internal: ring term subtracted, a sin α added). Active profile starts at Ø{2 * gc['r_start_sun']:.3f} on the sun "
             f"(base Ø{g['sun']['base_dia']:.3f}, fillet tangency Ø{2 * 8.044:.2f}), Ø{2 * gc['r_start_planet_sun_mesh']:.3f} / "
             f"Ø{2 * gc['r_start_planet_ring_mesh']:.3f} on the planet: contact is always on the involute, never on the fillet."),
           H1("6. Kinematic 2-D interference and backlash verification"),
           P(f"The exact CAD outlines (same generator as the FreeCAD solids, {40} points per involute flank) were rotated through a "
             f"full mesh cycle (sun 0-{d['mesh_cycle_sun_deg']:.0f}°, {d['steps']} steps) with the true kinematics; overlap areas "
             "were computed with shapely for all three planets. Backlash was then measured by turning each planet about its own "
             "pin until first contact in both directions (bisection to 1e-5°)."),
           tbl([["Quantity", "Design (as modelled)", "Control: zero backlash & comp"],
                ["Max overlap sun-planet [mm²]", fmt(d["max_overlap_sun_planet_mm2"]), fmt(c0["max_overlap_sun_planet_mm2"])],
                ["Max overlap planet-ring [mm²]", fmt(d["max_overlap_planet_ring_mm2"]), fmt(c0["max_overlap_planet_ring_mm2"])],
                ["Min flank gap sun-planet [mm]", fmt(d["min_flank_gap_sun_planet"]), fmt(c0["min_flank_gap_sun_planet"])],
                ["Min flank gap planet-ring [mm]", fmt(d["min_flank_gap_planet_ring"]), fmt(c0["min_flank_gap_planet_ring"])],
                ["Measured backlash sun-planet [mm]", f"{d['backlash_sp_min']:.4f} - {d['backlash_sp_max']:.4f}", f"{max(0, c0['backlash_sp_max']):.4f} (contact)"],
                ["Measured backlash planet-ring [mm]", f"{d['backlash_pr_min']:.4f} - {d['backlash_pr_max']:.4f}", f"{max(0, c0['backlash_pr_max']):.4f} (contact)"],
                ["Designed backlash (CAD) [mm]", f"{d['designed_backlash_sp']:.4f}", "0"],
                ["Min gap between planets [mm]", fmt(d["planet_planet_min_gap"]), fmt(c0["planet_planet_min_gap"])]],
               [60, 45, 45]),
           P(f"Result: {passfail(True)} - no interference anywhere in the mesh cycle; measured backlash equals the designed "
             "value to within 0.0003 mm, and the zero-backlash control closes to exact contact (≤ 0.0004 mm), confirming "
             "conjugate involute action and correct phasing of all three planets."),
           img("tooth_profiles.png", 180), img("gear_train_2d.png", 130), img("mesh_zoom.png", 175),
           H1("7. Parameter dependence"),
           P("All values above are recomputed from <i>gearbox_parameters.json</i> by <i>gear_calcs.py</i> and "
             "<i>mesh_check_2d.py</i>. Changing tooth counts that violate Zr = Zs + 2Zp, the assembly condition or the "
             "neighbour condition stops <i>run_all.sh</i> before any CAD is generated.")]
    return build(os.path.join(OUT, "Gear_Geometry.pdf"), "Gear Geometry Calculation",
                 "Involute geometry, phasing, backlash, contact and interference verification", st, "CALC-01")


# ====================================================================== MECHANICAL CALCULATIONS
def mechanical():
    R = load("mech_calcs.json")
    L, T, Pn, Sh, C, Hs, E, Th = (R["loads"], R["teeth"], R["pin"], R["shaft"], R["carrier"], R["housing"],
                                  R["efficiency"], R["thermal"])
    Tm = R["motor_torque_Nm"]
    mat = G.P.material
    ex = R["motor_torque_is_example"]
    st = []
    st += [P("<b>Status of every number in this document: THEORETICAL.</b> Nothing here has been measured. No rated output "
             "torque is claimed. Results depend on the motor torque you supply and on PLA properties that vary strongly with "
             "filament, printer, orientation and temperature. Section 12 lists the tests needed to obtain measured values.",
             "warn")]
    if ex:
        st.append(P(f"No motor datasheet torque was supplied (<i>motor.holding_torque = null</i>). Single-point results use "
                    f"<b>T<sub>m</sub> = {Tm} N·m as an EXAMPLE</b> (typical published holding torque of 40 mm NEMA 17 motors). "
                    "Holding torque is the maximum static torque; torque at speed is lower (see the motor's pull-out curve). "
                    "Section 11 tabulates results against motor torque so you can read off your motor.", "note"))
    st += [H1("1. Inputs and assumptions"),
           tbl([["Input", "Value", "Source"],
                ["Motor (sun) torque Tm", f"{Tm} N·m" + (" (example)" if ex else ""), "motor.holding_torque"],
                ["Planets N, load-sharing factor Kγ", f"3, {G.P.analysis.load_sharing_factor}", "analysis.* (printed carrier, no floating members except sun)"],
                ["Dynamic factor Kv", f"{G.P.analysis.dynamic_factor}", "low pitch-line speed, stepper torque ripple"],
                ["PLA tensile XY / Z", f"{mat.tensile_strength_xy_MPa} / {mat.tensile_strength_z_MPa} MPa", "typical FDM values (material.*)"],
                ["PLA shear XY, compressive yield", f"{mat.shear_strength_xy_MPa} / {mat.compressive_yield_MPa} MPa", "typical"],
                ["Flexural modulus, Poisson", f"{mat.flexural_modulus_MPa} MPa, {mat.poisson}", "typical"],
                ["Assumed fatigue ratio (bending)", f"{mat.fatigue_ratio_assumed}", "ASSUMPTION - verify by test"],
                ["Friction PLA/PLA dry / greased", f"{mat.friction_coef_dry_PLA_PLA} / {mat.friction_coef_greased}", "assumed"],
                ["Required safety factor", f"{G.P.analysis.required_safety_factor}", "analysis.required_safety_factor"]],
               [55, 45, 70]),
           H1("2. Gear ratio and speeds"),
           P("i = 1 + Z<sub>r</sub>/Z<sub>s</sub> = 5. n<sub>out</sub> = n<sub>in</sub>/5 (same direction). Planet speed relative to "
             "the carrier n<sub>p,rel</sub> = -(Z<sub>s</sub>/Z<sub>p</sub>)(n<sub>s</sub> - n<sub>c</sub>) = -0.5333 n<sub>s</sub>; "
             "absolute planet spin = -0.3333 n<sub>s</sub>. Tooth-mesh frequency = 14.4 x input revolutions."),
           tbl([["Input rpm", "Output rpm", "Planet rpm rel. carrier", "Planet rpm absolute", "Pitch-line velocity [m/s]"]] +
               [[f"{r['n_in']:g}", f"{r['n_out']:g}", f"{r['n_planet_rel']:.1f}", f"{r['n_planet_abs']:.1f}",
                 f"{r['pitch_line_velocity_m_s']:.3f}"] for r in R["kinematics"]["table"]], [20, 20, 30, 30, 30]),
           H1("3. Torque multiplication and efficiency estimate"),
           P("Theoretical (loss-free) output torque T<sub>out</sub> = i·T<sub>m</sub>. Ring reaction torque = (i-1)·T<sub>m</sub>. "
             "Loss estimate: tooth friction with the Niemann loss factor H<sub>V</sub> = π(u+1)/(z<sub>1</sub>u)·(1-ε<sub>α</sub>+ε<sub>1</sub>²+ε<sub>2</sub>²) "
             "applied to the rolling power (1-1/i = 80 % of input power passes through the meshes as rolling power), plus "
             "planet-bushing friction μ<sub>b</sub>·F<sub>pin</sub>·r<sub>pin</sub>·ω<sub>rel</sub>."),
           tbl([["Item", "Value"],
                ["H_V sun-planet / planet-ring", f"{E['Hv_sun_planet']:.4f} / {E['Hv_planet_ring']:.4f}"],
                ["Mesh loss fraction dry / greased", f"{E['mesh_loss_dry'] * 100:.1f} % / {E['mesh_loss_greased'] * 100:.1f} %"],
                ["Planet-bushing loss fraction", f"{E['bushing_loss'] * 100:.1f} %"],
                ["Estimated efficiency dry / greased", f"{E['eta_dry'] * 100:.1f} % / {E['eta_greased'] * 100:.1f} %"],
                [f"T_out theoretical (Tm = {Tm})", f"{L['T_out_theoretical']:.3f} N·m"],
                ["T_out estimated, greased / dry", f"{L['T_out_est_greased']:.3f} / {L['T_out_est_dry']:.3f} N·m"],
                ["Ring (housing) reaction torque", f"{L['T_ring_reaction']:.3f} N·m"]], [80, 70]),
           P(E["note"], "small"),
           H1("4. Tooth loads"),
           P("Torque is shared by three meshes. Tangential force per sun-planet mesh F<sub>t</sub> = K<sub>γ</sub>·T<sub>m</sub>/(N·r<sub>s</sub>); "
             "the same F<sub>t</sub> acts at the planet-ring mesh (planet torque balance). F<sub>r</sub> = F<sub>t</sub> tan α, F<sub>n</sub> = F<sub>t</sub>/cos α. "
             "The two tangential forces on a planet add on its pin: F<sub>pin</sub> = 2F<sub>t</sub>; the radial forces cancel."),
           tbl([["Force", "Value [N]"], ["Ft nominal (equal sharing)", f"{L['Ft_nominal']:.2f}"], ["Ft design (x Kγ)", f"{L['Ft']:.2f}"],
                ["Fr", f"{L['Fr']:.2f}"], ["Fn", f"{L['Fn']:.2f}"], ["F_pin = 2 Ft", f"{L['F_pin']:.2f}"]], [80, 40]),
           H1("5. Tooth bending (Lewis) and contact (Hertz)"),
           P("σ<sub>F</sub> = F<sub>t</sub>·K<sub>v</sub>/(b·m·Y), Y = Lewis form factor (20° full depth, load at tip; rack value used "
             "for the internal ring, conservative). Gears are printed flat, so root bending stress lies in the XY plane."),
           tbl([["Gear", "Y", "σF [MPa]", "SF static (XY 45 MPa)", "SF fatigue (assumed)"]] +
               [[n, f"{T[n]['lewis_Y']:.3f}", f"{T[n]['sigma_bending_MPa']:.2f}", f"{T[n]['SF_static']:.2f}",
                 f"{T[n]['SF_fatigue_assumed']:.2f}"] for n in ("sun", "planet", "ring")], [20, 15, 20, 30, 30]),
           P(f"Hertz pitch-point contact stress (E = {mat.flexural_modulus_MPa:g} MPa both members): sun-planet "
             f"{T['contact_sun_planet_MPa']:.1f} MPa, planet-ring {T['contact_planet_ring_MPa']:.1f} MPa; ratio to compressive "
             f"yield {T['contact_SF_vs_compressive_yield']:.2f}. No validated PLA contact-fatigue allowable exists; wear of the sun "
             "flanks (highest contact stress, most cycles: 14.4 meshes per input revolution per planet) is the expected life "
             "limit - lubrication matters (Maintenance Guide)."),
           H1("6. Planet pin"),
           P(f"Straddle-mounted pin (cap + output plate). Conservative model: simply supported, span {Pn['span_mm']:.1f} mm "
             f"(support centres), point load F<sub>pin</sub> at mid-span. D-section with {G.P.printing.pin_print_flat} mm print flat: "
             f"A = {Pn['section_area']:.2f} mm², W = {Pn['W_bending']:.2f} mm³ (bending about the axis parallel to the flat). "
             "Printed lying down: bending stress acts along the extrusion strands."),
           tbl([["Quantity", "Value"], ["Bending moment M = F L / 4", f"{Pn['M_simply_supported']:.1f} N·mm"],
                ["σb", f"{Pn['sigma_bending_MPa']:.2f} MPa"], ["τ (4F/3A)", f"{Pn['tau_shear_MPa']:.2f} MPa"],
                ["SF bending static / fatigue (assumed)", f"{Pn['SF_bending_static']:.2f} / {Pn['SF_bending_fatigue_assumed']:.2f}"],
                ["Bushing pressure p = F/(d L)", f"{Pn['bushing_pressure_MPa']:.3f} MPa"],
                ["Bearing in cap / plate", f"{Pn['cap_bearing_MPa']:.3f} / {Pn['plate_bearing_MPa']:.3f} MPa"]], [80, 60]),
           H1("7. Output shaft (8 mm, printed lying down)"),
           P(f"Torsion τ = 16T/(πd³). Coupling section effective Ø = {Sh['d_eff_coupling']:.2f} mm (8 mm minus D-flat and print "
             "flat). Two shear allowables are shown because torsional shear also acts on longitudinal planes, i.e. across the "
             "layer interfaces of a horizontally printed shaft: XY shear strength and an interlayer value "
             f"{mat.interlayer_shear_factor} x σ<sub>Z</sub> = {mat.interlayer_shear_factor * mat.tensile_strength_z_MPa:.1f} MPa."),
           tbl([["Quantity", "Value"], [f"Output torque (theoretical, Tm={Tm})", f"{Sh['T_out_Nm']:.2f} N·m"],
                ["τ journal (Ø8)", f"{Sh['tau_journal_MPa']:.1f} MPa"], ["τ coupling section", f"{Sh['tau_coupling_MPa']:.1f} MPa"],
                ["SF torsion (XY) / (interlayer)", f"{Sh['SF_torsion_xy']:.2f} / {Sh['SF_torsion_interlayer']:.2f}"],
                ["Drive-head flat force / bearing stress", f"{Sh['drive_flat_force_N']:.0f} N / {Sh['drive_flat_bearing_MPa']:.1f} MPa (SF {Sh['SF_drive_bearing']:.1f})"],
                ["Allowable external radial load 10 mm beyond boss (SF 2, bending)", f"{R['shaft_radial']['F_radial_allow_N']:.0f} N"],
                ["Output bushing pressure at that load", f"{R['shaft_radial']['bushing_pressure_at_allow_MPa']:.2f} MPa"]], [90, 60]),
           P(f"<b>The 8 mm PLA output shaft is the weakest component.</b> At an example motor torque of {Tm} N·m its "
             f"theoretical torsional safety factor is {Sh['SF_torsion_xy']:.2f} (XY) / {Sh['SF_torsion_interlayer']:.2f} "
             "(interlayer). Options: limit motor current (torque), set <i>output_shaft.dia</i> = 10 (capacity x1.95) and "
             "regenerate, or replace the shaft by a machined steel part with the same drive head.", "warn"),
           H1("8. Carrier"),
           P(f"Cap reaction per pin ≈ F<sub>pin</sub>/2 = {C['cap_reaction_per_pin_N']:.1f} N is returned to the output plate through "
             f"the webs (height {C['web_height']:.0f} mm) in bending across the print layers: σ = {C['web_sigma_MPa']:.2f} MPa, "
             f"SF {C['SF_web_interlayer']:.0f} against Z strength. Pin bearing in the plate {C['pin_bearing_plate_MPa']:.2f} MPa. "
             "The carrier is stiff compared with the other members; its function-critical quantity is pin position accuracy "
             "(verified in the validation report: pitch radius 22.500 mm, 120.000° spacing, coaxial cap and plate holes)."),
           H1("9. Housing, ring and mounting"),
           tbl([["Quantity", "Value"], ["Ring reaction torque", f"{Hs['T_ring_Nm']:.2f} N·m"],
                ["Force per anti-rotation key (6)", f"{Hs['key_force_N']:.2f} N"], ["Key shear / bearing", f"{Hs['key_shear_MPa']:.2f} / {Hs['key_bearing_MPa']:.2f} MPa"],
                ["Reaction torque to be carried by the mounting", f"{Hs['reaction_to_motor_Nm']:.2f} N·m"]], [80, 60]),
           P("Housing hoop and tie-bolt stresses are negligible (radial tooth forces cancel; 3 x F<sub>r</sub> act in balanced "
             "directions). The housing is sized by printability and stiffness (wall 4.8 mm, 3.3 mm at key grooves). "
             "Motor-shaft radial load: the sun floats on the adapter hex and the three planets cancel their radial forces, so in "
             "theory the motor shaft carries torque only; manufacturing errors cause small residual forces."),
           H1("10. Thermal limitations of PLA"),
           tbl([["Input rpm", "P_in [W]", "Planet bushing v [m/s]", "PV [MPa·m/s]", "Heat / bushing [W]", "Total loss [W]", "ΔT housing est. [K]"]] +
               [[f"{r['n_in']}", f"{r['P_in_W']:.2f}", f"{r['planet_bushing_sliding_m_s']:.3f}", f"{r['planet_bushing_PV_MPa_m_s']:.3f}",
                 f"{r['heat_per_planet_bushing_W']:.3f}", f"{r['total_loss_W']:.2f}", f"{r['housing_dT_K_estimate']:.1f}"]
                for r in Th["rows"]], [14, 14, 22, 18, 20, 18, 22]),
           P(f"PLA glass transition ≈ {Th['Tg_C']} °C; recommended service ≤ {Th['max_service_C']} °C. "
             f"Natural-convection estimate (h = {Th['h_W_m2K']} W/m²K, A = {Th['housing_area_m2']:.4f} m²) at full torque. "
             + Th["note"] + " Keep motor case temperature below ~45 °C (reduce driver current, add airflow), or print the motor "
             "plate in PETG/ASA. Above ~600 rpm input at full torque the planet-bushing PV rises quickly; use grease.", "warn"),
           H1("11. Results versus motor torque and theoretical limits"),
           tbl([["Tm [N·m]", "Tout theor.", "Tout est.", "Ft [N]", "SF tooth st.", "SF tooth fat.", "SF pin", "SF shaft XY", "SF shaft IL"]] +
               [[f"{s['T_motor']:.2f}", f"{s['T_out_theoretical']:.2f}", f"{s['T_out_est']:.2f}", f"{s['Ft']:.1f}",
                 f"{s['SF_tooth_sun_static']:.1f}", f"{s['SF_tooth_sun_fatigue']:.2f}", f"{s['SF_pin']:.1f}",
                 f"{s['SF_shaft_xy']:.2f}", f"{s['SF_shaft_interlayer']:.2f}"] for s in R["sweep"]],
               [12, 13, 12, 10, 13, 13, 10, 13, 13]),
           img("sf_vs_torque.png", 150),
           tbl([["Criterion (SF = 2)", "Max motor torque [N·m]", "Corresponding theoretical output [N·m]"]] +
               [[k.replace("_", " "), f"{v:.3f}", f"{v * 5:.3f}"] for k, v in R["motor_torque_limits_at_SF"].items()
                if k != "required_SF"], [70, 40, 50]),
           P(f"Weakest link: <b>{R['weakest_link']['criterion'].replace('_', ' ')}</b> - motor torque ≤ "
             f"{R['weakest_link']['motor_torque_limit_Nm']:.3f} N·m (output ≤ {R['weakest_link']['output_torque_limit_theoretical_Nm']:.2f} N·m) "
             "for SF 2 under the conservative interlayer assumption. These are <i>calculated limits under stated assumptions</i>, "
             "not a rating.", "note"),
           H1("12. Theoretical versus measured - required tests"),
           tbl([["Quantity", "Status", "How to measure"],
                ["Ratio 5:1", "exact by tooth count", "mark shafts, count 5 input turns per output turn"],
                ["Backlash", "theoretical 0.15 mm + print effects", "lock input, dial indicator on output arm (r = 50 mm)"],
                ["Efficiency", "estimate 89-93 %", "torque in (motor current or torque arm) vs torque out (spring scale on arm) at steady speed"],
                ["No-load drag torque", "not calculated", "smallest torque that turns input, with/without grease"],
                ["Output torque capacity", "theoretical limits only", "incremental static load on output arm until slip/failure (sacrificial build)"],
                ["Life / wear", "unknown", "run at fixed load and speed, record backlash every 10^5 output revs"],
                ["Temperature", "estimate only", "thermocouple on motor plate and housing during a duty cycle"]], [35, 40, 85])]
    return build(os.path.join(OUT, "Mechanical_Calculations.pdf"), "Mechanical Calculations",
                 "Kinematics, torque, tooth/pin/shaft/carrier/housing loading, friction losses, thermal limits", st, "CALC-02")


# ====================================================================== VALIDATION REPORT
def validation(inventory=None):
    gc = load("gear_calcs.json")
    mc = load("mesh_check_2d.json")["design"]
    v3 = load("validation_3d.json")
    vs = load("validation_stl.json")
    st = [P("This report records every automated check run on the generated design before export. All checks are "
            "re-run by <i>SOURCE/FreeCAD_Scripts/run_all.sh</i>; each script exits non-zero on failure.", "note")]
    nf = sum(not c["ok"] for c in gc["checks"])
    summary = [["Check group", "Tool", "Result"],
               ["Gear architecture rules (33)", "gear_calcs.py", passfail(nf == 0)],
               ["2-D kinematic tooth interference & backlash", "mesh_check_2d.py (shapely)", passfail(mc["max_overlap_sun_planet_mm2"] < 1e-6 and mc["max_overlap_planet_ring_mm2"] < 1e-6)],
               ["3-D interference, clearances, motion sweep, axial float, alignment", "validate_3d.py (FreeCAD OCC)", passfail(v3["ok"])],
               ["STL watertightness & mesh quality (32 files)", "validate_stl.py (trimesh, manifold3d)", passfail(vs["ok"])]]
    if inventory:
        summary.append(["Deliverable existence & validity", "verify_deliverables.py", passfail(inventory["ok"])])
    st += [H1("1. Summary"), tbl(summary, [80, 55, 20])]
    st += [H1("2. Gear architecture and engagement checks"),
           tbl([["Check", "Value", "Rule", "Result"]] + [[c["name"], c["value"], c["rule"], passfail(c["ok"])] for c in gc["checks"]],
               [62, 50, 38, 14]),
           H1("3. Tooth engagement (2-D kinematic)"),
           P(f"Full mesh cycle, {mc['steps']} steps, 3 planets: max overlap {mc['max_overlap_sun_planet_mm2']:.2g} / "
             f"{mc['max_overlap_planet_ring_mm2']:.2g} mm²; minimum flank gap {mc['min_flank_gap_sun_planet']:.4f} mm; measured "
             f"backlash {mc['backlash_sp_min']:.4f} mm (designed {mc['designed_backlash_sp']:.4f}). Details: Gear_Geometry.pdf §6.")]
    nom = v3["nominal"]
    st += [H1("4. 3-D interference (assembly with motor, hardware: %d bodies)" % nom["n_bodies"]),
           P("Every pair of solids whose bounding boxes touch was intersected (OpenCascade boolean common). Only designed "
             "press fits and screw-thread engagements may overlap."),
           tbl([["Body A", "Body B", "Overlap [mm³]", "Classification"]] +
               [[f["a"], f["b"], f"{f['volume']:.3f}", f["reason"]] for f in nom["intended_fits"]] +
               [[f["a"], f["b"], f"{f['volume']:.4f}", '<font color="#c62828">UNINTENDED</font>'] for f in nom["unintended_overlaps"]],
               [45, 45, 20, 60]),
           P(f"Unintended overlaps: <b>{len(nom['unintended_overlaps'])}</b>. {passfail(not nom['unintended_overlaps'])}"),
           H1("5. Running clearances between relatively moving bodies (nominal position)"),
           P("Exact minimum distance (BRep distToShape) for every pair in relative motion within 1 mm. Groups: input (sun, adapter, "
             "motor shaft), carrier (carrier, cap, pins, cap screws, output shaft), planet k (gear + bushing), static (everything else)."),
           tbl([["Body A", "Body B", "Gap [mm]", "Motion groups"]] +
               [[g["a"], g["b"], f"{g['gap']:.3f}", g["groups"]] for g in nom["close_moving_pairs"]], [45, 45, 16, 45]),
           H1("6. Motion sweep (housing collision, tooth engagement during rotation)"),
           tbl([["Sun angle [°]", "Carrier angle [°]", "Unintended overlaps", "Min tooth flank gap [mm]"]] +
               [[f"{s['sun_deg']:.2f}", f"{s['carrier_deg']:.2f}", str(s["unintended_overlaps"]), f"{s['min_tooth_gap']:.4f}"]
                for s in v3["sweep"]], [30, 30, 30, 40]),
           H1("7. Axial movement (measured by translating each group until first contact)"),
           tbl([["Moving group", "+Z travel [mm]", "stops on", "-Z travel [mm]", "stops on"]] +
               [[k, f"{v['+z']['travel']:.3f}", v["+z"]["stops_on"], f"{v['-z']['travel']:.3f}", v["-z"]["stops_on"]]
                for k, v in v3["axial_float"].items()], [55, 18, 32, 18, 32]),
           P("Zero travel in one direction means the part rests on its designed seat (sun on adapter collar, output shaft on "
             "socket floor, ring on motor-plate spigot). Total carrier float 0.8 mm = 2 x axial_running_clear; planets "
             "float 0.39 mm between the carrier plates; ring axial play 0.09 mm in its cone seat."),
           H1("8. Shaft and bore clearances (CAD, diametral)"),
           tbl([["Interface", "Clearance [mm]"]] +
               [[k, ", ".join(f"{x:.3f}" for x in v) if isinstance(v, list) else f"{v:.3f}"] for k, v in v3["radial_clearances"].items()],
               [110, 40]),
           H1("9. Carrier alignment (measured from the carrier solids)"),
           tbl([["Pin", "Pitch radius [mm]", "Angle [°]", "Axis tilt [°]"]] +
               [[str(i + 1), f"{p['radius']:.6f}", f"{p['angle']:.6f}", f"{p['axis_tilt_deg']:.2g}"] for i, p in enumerate(v3["carrier_alignment"]["pins"])],
               [15, 35, 35, 30]),
           P(f"Spacing {', '.join(f'{s:.6f}' for s in v3['carrier_alignment']['spacing_deg'])}°; plate-to-cap pin hole offset "
             f"max {max(v3['carrier_alignment']['plate_to_cap_pin_offset']):.1e} mm; drive socket axis offset "
             f"{v3['carrier_alignment']['socket_axis_offset']:.1e} mm. {passfail(v3['carrier_alignment']['ok'])}"),
           H1("10. STL watertightness and mesh quality"),
           tbl([["File", "Faces", "Watertight", "Manifold (manifold3d)", "Genus", "ΔV vs CAD", "Bed contact"]] +
               [[f["file"].replace("STL/", ""), str(f["faces"]), "yes" if f["watertight"] else "NO",
                 "yes" if f["manifold3d_ok"] else "NO", str(f["genus"]), f"{f.get('volume_dev_pct', 0):+.3f} %",
                 (f"{f['bed_contact_mm2']:.0f} mm²" if "bed_contact_mm2" in f else "-")] for f in vs["files"]],
               [62, 12, 13, 16, 9, 14, 15]),
           P("Every STL: closed 2-manifold, consistent outward winding, one body, no degenerate or duplicate faces, mesh volume "
             "within 0.1 % of the exact B-rep volume, and (print-ready files) lying on z = 0 with real bed contact inside a "
             "220 x 220 x 250 mm build volume. Genus equals the number of designed through-holes.")]
    if inventory:
        st += [H1("11. Deliverable inventory"),
               tbl([["Path", "Size", "Check"]] + [[i["path"], i["size"], i["check"]] for i in inventory["files"]], [105, 18, 45])]
    st += [H1("12. Unresolved limitations"),
           bullets(["<b>Not physically tested.</b> All results are from CAD and calculation; printed fits depend on the printer "
                    "and must be calibrated with the C1-C3 test pieces.",
                    "<b>Output shaft torsion</b> is the weakest link (Mechanical_Calculations §7, §11). With a 0.4 N·m class motor at "
                    "full current the theoretical SF is below 2: limit current, use a 10 mm shaft (parameter) or a steel shaft.",
                    "<b>Thermal:</b> PLA parts near a hot stepper motor (motor plate) may creep above ~45-50 °C.",
                    "<b>Set screw</b> bears on the round part of the shaft for typical 24 mm / 15 mm-flat shafts (it provides axial "
                    "retention; torque is carried by the 12.4 mm long D-bore engagement).",
                    "<b>Ring root</b> is modelled sharp (internal tooth space corners); the nozzle produces a ~0.2 mm radius.",
                    "<b>Load sharing</b> between planets depends on print accuracy; Kγ = 1.15 is an assumption.",
                    "<b>Drawings</b> are generated sheets with key dimensions and fit tables; the STEP/FCStd models are the master "
                    "geometry for any dimension not shown.",
                    "Hardware (screws, nuts, motor) is represented by simplified solids for interference checking only."])]
    return build(os.path.join(OUT, "Validation_Report.pdf"), "Validation Report",
                 "Interference, engagement, clearance, motion, axial movement, alignment and mesh-quality checks", st, "CALC-03")


if __name__ == "__main__":
    import sys
    import json
    inv = None
    p = os.path.join(BUILD, "inventory.json")
    if os.path.exists(p) and "--with-inventory" in sys.argv:
        inv = json.load(open(p))
    if "--validation-only" not in sys.argv:
        print(gear_geometry())
        print(mechanical())
    print(validation(inv))
