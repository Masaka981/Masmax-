"""PHASE 9 - DOCUMENTATION/*.pdf and Bill_of_Materials.xlsx"""
import math
import os

import gb_params
import components
from doc_common import *  # noqa

G = gb_params.load()
Z, D, Pp = G.Z, G.D, G.P
OUT = os.path.join(PRJ, "DOCUMENTATION")
META = load("parts_meta.json")
MC = load("mech_calcs.json")
GC = load("gear_calcs.json")


def mass(key, infill=None):
    """Rough printed mass: shell (walls + top/bottom) solid, interior at infill."""
    m = META[key]
    c = next(x for x in components.all_printed() if x["key"] == key)
    inf = (c["infill"] if infill is None else infill) / 100.0
    shell = min(1.0, m["area_mm2"] * c["walls"] * 0.42 / max(m["volume_mm3"], 1e-9))
    frac = shell + (1 - shell) * inf
    return m["volume_mm3"] * frac * Pp.material.density_g_cm3 / 1000.0


# ====================================================================== ENGINEERING DESIGN REPORT
def design_report():
    vs, v3, mc2 = load("validation_stl.json"), load("validation_3d.json"), load("mesh_check_2d.json")["design"]
    W = MC["weakest_link"]
    st = []
    st += [H1("1. Summary"),
           P("A complete, parametric, fully printable single-stage planetary gearbox for a NEMA 17 stepper motor: sun input "
             "(18T), three 27T planets at 120°, fixed 72T internal ring, planet-carrier output on an 8 mm shaft, exact 5:1. "
             "All parts are PLA (FDM) including pins and bushings; only standard M3 fasteners are bought in. The entire "
             "project - parts, assemblies, STEP/STL, drawings, calculations and these documents - is regenerated from one "
             "parameter file by FreeCAD Python scripts."),
           img("assembly_iso.png", 120),
           tbl([["Key figure", "Value"],
                ["Ratio", "5.000 : 1 (1 + 72/18), output same direction as input"],
                ["Gears", "m = 1.0 mm, α = 20°, involute, x = 0; 18 / 27 / 72 teeth; face width 10 mm"],
                ["Envelope", f"Ø{D.housing_od:g} housing (Ø{2 * (G.tie_r + Pp.housing.lobe_radius):g} over bolt lobes), "
                             f"{Z.cover1:.1f} mm from motor face to cover face, output shaft end at {Z.shaft1:.1f} mm"],
                ["Printed parts", f"{sum(c['qty'] for c in components.COMPONENTS)} parts of {len(components.COMPONENTS)} types + 3 calibration pieces"],
                ["Bought-in", "4 x M3x8, 4 x M3x35, 4 x M3 nut, 3 x M3x12 countersunk, 1 x M3x4 set screw, grease"],
                ["Designed backlash", "0.15 mm per mesh (plus 0.21 mm print allowance in CAD)"],
                ["Verification", f"33/33 architecture rules, 2-D mesh {mc2['steps']}-step sweep, 3-D interference "
                                 f"({v3['nominal']['n_bodies']} bodies, {len(v3['sweep'])} rotated positions), "
                                 f"{vs['n_files']} STL files watertight/manifold"],
                ["Theoretical weakest link", f"{W['criterion'].replace('_', ' ')} - see §8"]], [35, 115]),
           H1("2. Requirements and approved configuration"),
           tbl([["Requirement (brief)", "Implementation", "Status"],
                ["NEMA 17, 42 x 42, Ø5 D-shaft, 31 x 31 M3", "Motor plate 08 + input adapter 07, all values parametric", "met"],
                ["Single stage 5:1, 3 planets at 120°", "18/27/72, assembly quotient 30", "met (exact)"],
                ["Sun input, ring fixed, carrier output", "as specified", "met"],
                ["Involute geometry, no triangles, no scaling for clearance", "exact involute + fillet; normal-offset thinning", "met"],
                ["Assembly phasing validated", "analytic + 2-D/3-D numerical", "met"],
                ["Rigid three-arm carrier, replaceable printed Ø5 pins", "two-plate carrier 04 + 04B, D-head pins 05", "met (see deviation D1)"],
                ["Printed bushings: output, input, planets", "11 output bushing, motor-plate journal lip, 12 planet bushings", "met"],
                ["Ø8 output shaft, separate, coupling interface", "06, double-D drive head, D-flat/double-D/keyway/plain", "met; torque-limited (§8)"],
                ["Housing Ø85-90, 35-45 long, wall ≥3-4", f"Ø90, {Z.cover1 - Z.mp0:.1f} mm, wall 4.8 (3.3 at keys)", "met"],
                ["Removable cover, mounting points, maintainable", "10 cover, 4 x M3 tie bolts, 4 x M3 mounting holes", "met"],
                ["FreeCAD Python, central parameter file", "FreeCAD 1.0.2, gearbox_parameters.json", "met"],
                ["Calibration test before printing", "C1 coupon, C2 mesh jig, C3 ring segment", "met"]], [55, 75, 25]),
           H1("3. Architecture and load path"),
           img("section_front.png", 150),
           P("Motor torque enters through the D-shaft into the input adapter (07), whose 9 mm hex drives the sun (01). The sun "
             "floats radially on the hex and centres itself between the three planets, so the motor shaft carries torque but, "
             "ideally, no mesh radial load. Each planet (02) runs on a press-in printed bushing (12) on a fixed printed pin (05). "
             "Pins are straddle-mounted: located in the carrier cap (04B) and pressed into the output plate of the carrier (04); "
             "three webs between the planets join the two plates and carry three countersunk screws. The carrier is supported "
             "at the input end by a journal lip on the motor plate (08) and at the output end through the output shaft (06) in "
             "the flanged bushing (11) of the cover (10). The ring (03) is keyed into the housing (09) by six half-round keys "
             "and clamped axially between the motor-plate spigot and a 45° cone seat in the housing. Four M3x35 tie bolts "
             "clamp cover, housing and motor plate; the motor plate is screwed to the motor with four M3x8 screws whose heads "
             "are counterbored flush under the carrier."),
           tbl([["Axial stack (z from motor face)", "z [mm]"]] + [[k, f"{v:.2f}"] for k, v in Z.items()], [90, 30]),
           H1("4. Gear design"),
           P(f"Standard full-depth involute gears with zero profile shift; centre distance 22.5 mm for both meshes. "
             f"Contact ratios {GC['contact_ratio_sp']:.2f} (sun-planet) and {GC['contact_ratio_pr']:.2f} (planet-ring); the 18T "
             "sun is above the undercut limit (17.1). Tooth thickness is reduced along the involute normal for backlash (0.15 mm "
             "per mesh) and FDM flank growth (0.05 mm per flank). Full derivation: CALCULATIONS/Gear_Geometry.pdf."),
           img("gear_train_top.png", 95),
           H1("5. Carrier, pins and bushings"),
           bullets(["<b>Straddle mounting</b> roughly quarters pin bending stress versus a cantilever pin and keeps the planets square "
                    "to the sun and ring (the cantilever alternative gave σ ≈ 23 MPa vs 11 MPa here at 0.4 N·m).",
                    "<b>Replaceable pins</b>: press fit (Ø5.05 CAD hole) in the plate, locating fit (Ø5.25) in the cap; a D-shaped head "
                    "in a matching pocket fixes the pin's orientation so its 0.3 mm print flat faces the gearbox axis, i.e. away "
                    "from the tangential load. Pins are pushed out from the output side with a 4 mm rod after removing the cap.",
                    "<b>Planet bushings</b> (Ø9/Ø5.40, 10.6 long) are pressed into the planets and run on the stationary pins with "
                    "0.25 mm diametral running clearance (plus hole compensation). They protrude 0.3 mm from each planet face and "
                    "act as small-radius thrust washers; grease grooves hold lubricant.",
                    "<b>Input-side support</b>: the cap bore (Ø26.40) runs on the motor-plate journal lip (Ø26.00).",
                    "<b>Output support</b>: flanged bushing (Ø12 OD, Ø8.40 ID, 14.5 long) pressed into the cover boss; its flange "
                    "is the thrust face for the carrier and the shaft drive head.",
                    "The carrier webs fill the space between the planets (r 13-33 mm, ≥ 1.2 mm from planet tips), giving 15.8 mm wide "
                    "webs at the screw radius."]),
           img("carrier_subassembly.png", 100),
           H1("6. Housing and motor interface"),
           bullets(["Motor plate: Ø22.55 pilot recess centres the plate on the motor boss; the motor's 31 mm pattern is "
                    "counterbored so screw heads sit flush under the rotating carrier cap (0.4 mm gap).",
                    "Ring location: Ø80.00 spigot of the motor plate in the Ø80.35 housing bore (concentricity) and the ring's "
                    "2 x 45° chamfer in the housing's 45° cone (self-centring, 0.1 mm axial gap, printable without supports).",
                    "Cover location: Ø74/Ø78 spigot on the housing in a groove in the cover; bushing therefore concentric to the ring.",
                    f"Set screw access: a Ø{Pp.motor_plate.set_screw_access_hole_dia + Pp.printing.hole_comp:.2f} radial channel in the "
                    "motor plate lets the adapter set screw be re-tightened without dismantling.",
                    f"Motor shaft length check: the shaft tip may reach z = {Z.socket0 + Pp.output_shaft.relief_hole_depth - 0.5:.1f} mm "
                    "(relief holes in carrier floor and output shaft). Longer shafts must be shortened."]),
           H1("7. Output shaft and coupling"),
           P("Separate shaft (brief preference): the integrated alternative would have to be printed vertically with the carrier, "
             "putting the layer planes across the torsional shear, so a separate, horizontally printed shaft is mechanically "
             "superior. Torque enters through a Ø12 x 7.5 double-D head in the carrier socket; the head's flat sides are coplanar "
             "with the shaft's 0.25 mm print flat so the shaft prints on its side without supports. Coupling end options "
             "(<i>output_shaft.coupling</i>): dflat (default, 0.75 deep x 15 long), double_d, keyway (2 x 1.2), plain."),
           H1("8. Strength summary and weakest link (theoretical)"),
           tbl([["Criterion", "Max motor torque for SF 2 [N·m]"]] +
               [[k.replace("_", " "), f"{v:.3f}"] for k, v in MC["motor_torque_limits_at_SF"].items() if k != "required_SF"],
               [90, 50]),
           P(f"The brief's 8 mm PLA output shaft limits the gearbox: SF 2 is reached at a motor torque of about "
             f"{MC['motor_torque_limits_at_SF']['output_shaft_torsion_xy']:.2f} N·m (XY strength) or "
             f"{MC['motor_torque_limits_at_SF']['output_shaft_torsion_interlayer']:.2f} N·m (conservative interlayer strength). "
             "Gear teeth tolerate about 0.39 N·m under the assumed fatigue ratio. With a typical 0.4 N·m motor at full current "
             "the shaft is the part that would fail first. Recommended: limit driver current, set output_shaft.dia = 10, or "
             "use a steel shaft. No rated output torque is claimed - see Mechanical_Calculations.pdf.", "warn"),
           H1("9. Clearance and fit strategy"),
           tbl([["Fit", "Parameter", "Diametral value", "Used for"],
                ["Hole compensation", "printing.hole_comp", f"+{Pp.printing.hole_comp}", "added to every printed hole/bore"],
                ["Running", "printing.running_clear", f"+{Pp.printing.running_clear}", "pin/bushing, shaft/bushing, cap/journal"],
                ["Locating", "printing.locating_clear", f"+{Pp.printing.locating_clear}", "pin in cap, hexes, double-D socket"],
                ["Slip", "printing.slip_clear", f"+{Pp.printing.slip_clear}", "ring in housing, pin head, nut traps, spigots"],
                ["Press", "printing.press_interference", f"-{Pp.printing.press_interference}", "pins in plate, bushings in planets/cover"],
                ["Axial running", "printing.axial_running_clear", f"{Pp.printing.axial_running_clear}", "carrier, sun, output shaft"],
                ["Gear backlash", "gears.backlash_per_mesh", f"{Pp.gears.backlash_per_mesh}", "tooth thinning per mesh"],
                ["Flank growth", "gears.flank_print_comp", f"{Pp.gears.flank_print_comp} / flank", "normal offset of involutes"]],
               [25, 45, 25, 60]),
           H1("10. Design deviations and decisions"),
           tbl([["#", "Topic", "Decision and reason"],
                ["D1", "Carrier in two printed parts (04 + 04B)",
                 "A one-piece double-plate carrier cannot be assembled around the planets, and a single-plate carrier would leave "
                 "5 mm PLA pins cantilevered (2x bending stress, planet tilt). The cap is located by the pins and held by 3 screws."],
                ["D2", "Bolt lobes outside Ø90", "M3 tie bolts cannot pass through a 4.8 mm wall without breaking into the ring bore; "
                 f"four lobes increase the envelope locally to Ø{2 * (G.tie_r + Pp.housing.lobe_radius):g}."],
                ["D3", "Set screw on round shaft section", "With the common 24 mm shaft / 15 mm flat, the flat starts 9 mm from the motor "
                 "face, above the set-screw plane; torque is carried by 12.4 mm of D-bore engagement, the set screw holds axial "
                 "position. Shafts with longer flats are gripped on the flat."],
                ["D4", "Assembly direction", "Planet tips (r 36.95) cannot pass the housing ledge (r 36.5) from the cover side: carrier and "
                 "ring enter the housing from the motor end (Assembly Manual)."],
                ["D5", "Calibration kit added", "Coupon + mesh jig + ring segment, to set the clearance parameters before the full print."],
                ["D6", "Renders / animation", "FreeCAD GUI is not available on the build machine; images and the GIF/MP4 are "
                 "rendered from the exported meshes with OpenSCAD. A FreeCAD GUI macro animates the real assembly file."]],
               [8, 40, 110]),
           H1("11. Limitations and recommendations"),
           bullets(["Prototype status: geometry and calculations are verified, physical performance is not. Print C1-C3 first.",
                    "m = 1 teeth are small for a 0.4 mm nozzle (tooth ≈ 1.4 mm thick at pitch); use 0.12 mm layers and slow outer walls.",
                    "Keep the motor cool (< 45 °C case) or print the motor plate in PETG/ASA.",
                    "Lubricate with plastic-compatible grease; dry PLA-on-PLA wears quickly.",
                    "For higher torque: 10 mm or steel output shaft, PETG/Nylon gears, wider face width (parameter)."]),
           H1("12. File index"),
           tbl([["Folder", "Content"],
                ["CAD/Individual_Parts", "FreeCAD .FCStd per part (shape + parameter spreadsheet)"],
                ["CAD/Complete_Assembly", "Gearbox_Complete_Assembly.FCStd, Gearbox_Motor_Mounted_Assembly.FCStd"],
                ["CAD/Exploded_Assembly, CAD/Sectional_Assembly", "FCStd + STEP of the exploded and half-section assemblies"],
                ["STEP/Individual_Components, STEP/Complete_Assembly", "STEP AP214 per part and assemblies"],
                ["STL/Individual_Components", "STL in design orientation"], ["STL/Print_Ready", "STL in print orientation on z = 0; _xN = quantity"],
                ["DRAWINGS", "Component, assembly and exploded drawing sheets (PDF, A3)"],
                ["DOCUMENTATION", "this report, specifications, manuals, BOM, motion demonstration"],
                ["CALCULATIONS", "gear geometry, mechanical calculations, validation report"],
                ["SOURCE", "FreeCAD/Python scripts, parameter file, README"]], [60, 95])]
    return build(os.path.join(OUT, "Engineering_Design_Report.pdf"), "Engineering Design Report",
                 "NEMA 17 single-stage 5:1 planetary gearbox - fully 3D-printable PLA prototype", st, "DOC-01")


# ====================================================================== TECHNICAL SPECIFICATIONS
def tech_specs():
    E = MC["efficiency"]
    total_mass = sum(mass(c["key"]) * c["qty"] for c in components.COMPONENTS)
    st = [H1("1. General"),
          tbl([["Parameter", "Value"],
               ["Type", "Single-stage planetary, sun input, ring fixed, carrier output"],
               ["Ratio", "5 : 1 exact, output rotates in the input direction"],
               ["Planets", "3 at 120°"], ["Drive motor", "NEMA 17 stepper (not supplied)"],
               ["Material", "PLA (all printed parts incl. pins and bushings)"],
               ["Printed mass (estimate at the recommended infill)", f"{total_mass:.0f} g"],
               ["Overall envelope", f"Ø{D.housing_od:g} (Ø{2 * (G.tie_r + Pp.housing.lobe_radius):g} over lobes) x {Z.cover1:.1f} mm body; "
                                    f"shaft end {Z.shaft1:.1f} mm from motor face"]], [70, 100]),
          H1("2. Gear data"),
          tbl([["", "Sun", "Planet (x3)", "Ring"],
               ["Teeth", "18", "27", "72 (internal)"], ["Module / α", "1.0 / 20°", "1.0 / 20°", "1.0 / 20°"],
               ["Pitch Ø", "18.000", "27.000", "72.000"], ["Tip Ø (nominal)", "20.000", "29.000", "70.000"],
               ["Root Ø", "15.500", "24.500", "74.500"], ["Face width", f"{Z.sun1 - Z.sun0:g}", f"{Pp.gears.face_width:g}", f"{Z.ring1 - Z.ring0:g}"],
               ["Contact ratio", f"{GC['contact_ratio_sp']:.2f} (s-p)", "", f"{GC['contact_ratio_pr']:.2f} (p-r)"],
               ["Backlash (designed)", "0.15 mm circ.", "", "0.15 mm circ."]], [40, 40, 40, 40]),
          H1("3. Interfaces"),
          tbl([["Interface", "Specification"],
               ["Motor flange", f"NEMA 17, Ø{Pp.motor.pilot_dia:g} pilot, 4 x M3 on {Pp.motor.hole_spacing:g} x {Pp.motor.hole_spacing:g}"],
               ["Motor shaft", f"Ø{Pp.motor.shaft_dia:g} D-cut {Pp.motor.shaft_flat_depth:g}, length ≤ {Z.socket0 + Pp.output_shaft.relief_hole_depth - 0.5:.1f} mm from face"],
               ["Output shaft", f"Ø{D.shaft:g}, {Pp.output_shaft.coupling} {Pp.output_shaft.dflat_depth:g} x {Pp.output_shaft.dflat_length:g}, "
                                f"protrudes {Z.shaft1 - Z.boss1:g} mm beyond Ø{Pp.cover.boss_dia:g} boss"],
               ["Gearbox mounting", f"4 x M3 (self-tap Ø2.5 x {Pp.cover.mount_hole_depth:g}) on PCD {Pp.cover.mount_hole_circle_dia:g} in cover face; or 4 x M3 tie bolts PCD {2 * G.tie_r:g}"]],
              [40, 130]),
          H1("4. Performance (theoretical - no measured values yet)"),
          tbl([["Quantity", "Value", "Basis"],
               ["Output speed", "n_in / 5", "kinematics (exact)"],
               ["Output torque, loss-free", "5 x motor torque", "theoretical"],
               ["Efficiency estimate", f"{E['eta_dry'] * 100:.0f} % dry / {E['eta_greased'] * 100:.0f} % greased", "calculation, excludes drag"],
               ["Motor torque for SF 2, output shaft (XY / interlayer)",
                f"{MC['motor_torque_limits_at_SF']['output_shaft_torsion_xy']:.2f} / {MC['motor_torque_limits_at_SF']['output_shaft_torsion_interlayer']:.2f} N·m",
                "calculation - weakest link"],
               ["Motor torque for SF 2, tooth bending (assumed fatigue)", f"{MC['motor_torque_limits_at_SF']['tooth_bending_fatigue_assumed']:.2f} N·m", "calculation"],
               ["External radial load on shaft (10 mm from boss, SF 2)", f"{MC['shaft_radial']['F_radial_allow_N']:.0f} N", "calculation"],
               ["Rated output torque", "NOT RATED", "requires testing (Mechanical_Calculations §12)"]], [65, 50, 55]),
          H1("5. Theoretical output torque by motor torque"),
          tbl([["Motor torque [N·m]", "Output, loss-free [N·m]", "Output est. greased [N·m]", "Within SF 2 (all criteria)?"]] +
              [[f"{s['T_motor']:.2f}", f"{s['T_out_theoretical']:.2f}", f"{s['T_out_est']:.2f}",
                "yes" if min(s["SF_tooth_sun_fatigue"], s["SF_pin"], s["SF_shaft_xy"]) >= 2 else "no"]
               for s in MC["sweep"][::2]], [35, 35, 35, 45]),
          P("'Within SF 2' uses XY shaft strength and the assumed tooth fatigue ratio; the interlayer shaft criterion is stricter.", "small"),
          H1("6. Clearances (CAD)"),
          tbl([["Interface", "Value"]] + [[k, ", ".join(f"{x:.3f}" for x in v) if isinstance(v, list) else f"{v:.3f}"]
                                          for k, v in load("validation_3d.json")["radial_clearances"].items()] +
              [["Axial float carrier / planets / sun", "±0.40 / ±0.195 / 0.5 mm (measured in CAD)"]], [110, 60]),
          H1("7. Operating limits"),
          tbl([["Limit", "Value"], ["Ambient / part temperature", f"≤ {Pp.material.recommended_max_service_C:g} °C (PLA Tg ≈ {Pp.material.glass_transition_C:g} °C)"],
               ["Motor case temperature", "≤ 45 °C recommended (motor plate is PLA)"],
               ["Input speed", "≤ 600 rpm continuous recommended with grease (bushing heating); higher intermittently"],
               ["Lubrication", "required: PTFE or lithium grease safe for plastics"],
               ["Duty", "prototype / light duty; establish life by test"]], [60, 110])]
    return build(os.path.join(OUT, "Technical_Specifications.pdf"), "Technical Specifications",
                 "NEMA 17 single-stage 5:1 planetary gearbox", st, "DOC-02")


# ====================================================================== ASSEMBLY MANUAL
def assembly_manual():
    st = [P("Read the whole manual first. Part numbers refer to the drawings (GBX-xx). Do not force parts: a press fit should "
            "need firm hand pressure or a vice with soft jaws, never a hammer.", "note"),
          H1("1. Parts, hardware and tools"),
          tbl([["Item", "Part", "Qty"]] + [[c["id"], c["name"].replace("_", " "), str(c["qty"])] for c in components.COMPONENTS] +
              [[f"H{i + 1}", h["item"], str(h["qty"])] for i, h in enumerate(components.HARDWARE)], [12, 120, 12]),
          P("Tools: 2.5 mm and 1.5 mm hex keys, M3 tap (recommended), 5.0 mm and 8.0 mm drills or reamers (hand-held, for "
            "clean-up only), small vice or clamp with soft jaws, deburring knife, flat file, caliper, grease."),
          H1("2. Before assembly"),
          steps(["Print and evaluate the calibration kit (3D_Printing_Guide.pdf §3). Adjust the parameter file and regenerate if needed.",
                 "Remove brims and elephant foot from all gear faces, bushings and spigots (light chamfer with a knife).",
                 "Check bores with the mating printed part (pin in bushing, shaft in output bushing): they must turn freely without "
                 "visible play. If tight, ream lightly by hand; do not drill under power (PLA melts).",
                 "Tap the Ø2.5 set-screw hole in the input adapter (07) M3, and pre-thread the three cap-screw pilots in the carrier webs "
                 "with an M3 screw.",
                 "Check every gear for stringing between teeth; clean tooth spaces with a knife."]),
          H1("3. Sub-assembly A - planets"),
          steps(["Grease the bore of each planet bushing (12).",
                 "Press one bushing into each planet gear (02) until it protrudes 0.3 mm on both faces (centre it: lay the planet on a "
                 "flat surface on a 0.3 mm shim ring, press flush with the shim). A vice with two flat plates works well."]),
          H1("4. Sub-assembly B - carrier"),
          img("carrier_subassembly.png", 95),
          steps(["Lay the carrier (04) output face down, webs up.",
                 "Place the three planets (with bushings) in the pockets between the webs, gear teeth free of the webs.",
                 "Put the carrier cap (04B) on the webs, D-shaped pockets facing up (away from the planets).",
                 "Insert the three pins (05) from the cap side through cap and bushing into the carrier plate; turn each pin so its "
                 "D-head drops into its pocket (flat towards the centre). Press home: the head ends ~0.1 mm below the cap surface.",
                 "Fit the three M3x12 countersunk screws through the cap into the webs. Tighten gently - snug only.",
                 "Check: every planet turns freely and has a small axial play; nothing protrudes from the cap underside.",
                 "Insert the output shaft (06) double-D head into the carrier socket from the output side."]),
          H1("5. Sub-assembly C - housing, ring and carrier"),
          steps(["Lay the housing (09) cover-end down. Grease the planet teeth lightly.",
                 "Insert the carrier sub-assembly from the motor end, output shaft first, until the carrier face rests on the housing "
                 "ledge region (the output shaft passes through the housing).",
                 "Slide the ring gear (03) in from the motor end, chamfer first, keys in the grooves; rotate the carrier slightly so the "
                 "planets mesh with the ring. The ring seats in the 45° cone.",
                 "Note: the planets cannot pass the housing ledge from the cover side - always assemble from the motor end."]),
          H1("6. Motor side"),
          steps(["Slide the input adapter (07) onto the motor shaft, collar towards the motor. Set a 0.5 mm gap between collar and "
                 "motor boss (a folded sheet of 80 g paper is ~0.1 mm; use a 0.5 mm feeler or printed 0.5 mm shim).",
                 "Point the set screw at the shaft (rotate the shaft so the D-flat is under the screw if your shaft's flat reaches it) "
                 "and tighten the M3x4 set screw.",
                 "Place the four M3 nuts in the hexagonal traps on the underside of the motor plate (08) (a drop of glue holds them).",
                 "Fit the motor plate over the adapter onto the motor pilot; fix with four M3x8 screws (heads in the counterbores). "
                 "Check that the set-screw access channel lines up with the adapter screw for later adjustment.",
                 "Slide the sun gear (01) onto the adapter hex."]),
          H1("7. Final assembly"),
          img("exploded_iso.png", 90),
          steps(["Lower the housing sub-assembly (C) onto the motor plate: the carrier cap bore slides over the journal lip and the "
                 "planets engage the sun. Turn the output shaft slowly back and forth while lowering; never force the mesh.",
                 "The housing bore slides over the motor-plate spigot; align the four lobes with the plate lobes.",
                 "Press the flanged output bushing (11) into the cover (10) from the inside (flange in the recess). Grease the bore.",
                 "Put the cover over the output shaft; the housing spigot enters the cover groove.",
                 "Insert the four M3x35 tie bolts from the cover side and tighten crosswise in two passes, gently (PLA creeps; just "
                 "firm).",
                 "Turn the output shaft by hand: it must rotate smoothly over several turns with even resistance. Five input "
                 "revolutions give one output revolution."]),
          H1("8. Commissioning and run-in"),
          steps(["Run the motor at low current (≈ 50 %) and 60-120 rpm for 10 minutes in each direction.",
                 "Check temperature of the motor plate by hand (must stay barely warm) and listen for periodic knocking (one knock per "
                 "output revolution = a damaged tooth or a tight spot).",
                 "Measure backlash at the output (lock the motor, dial indicator on an arm). Record it as the reference for maintenance.",
                 "Re-grease after run-in (Maintenance_Guide.pdf)."]),
          H1("9. Disassembly"),
          P("Reverse order: tie bolts, cover (bushing stays in it), lift the housing with ring and carrier off the motor plate, "
            "push the ring and carrier out towards the motor end. To change a pin: remove the cap screws, lift the cap, push the "
            "pin out of the carrier plate from the output side with a 4 mm rod.")]
    return build(os.path.join(OUT, "Assembly_Manual.pdf"), "Assembly Manual",
                 "Step-by-step assembly, commissioning and disassembly", st, "DOC-03")


# ====================================================================== PRINTING GUIDE
def printing_guide():
    rows = [["Part", "Qty", "Orientation", "Walls", "Infill", "Layer", "Est. mass [g]", "Print bbox [mm]"]]
    for c in components.all_printed():
        m = META[c["key"]]
        rows.append([f"{c['id']} {c['name'].replace('_', ' ')}", str(c["qty"]), c["orient_text"], str(c["walls"]),
                     f"{c['infill']} %", f"{c['layer']}", f"{mass(c['key']):.1f}",
                     " x ".join(f"{x:.0f}" for x in m["print_bbox"])])
    st = [H1("1. Machine and material"),
          tbl([["Setting", "Recommendation"],
               ["Printer", "Any calibrated FDM printer, ≥ 100 x 100 x 50 mm build volume"],
               ["Nozzle", f"{Pp.printing.nozzle} mm (0.25-0.3 mm improves m = 1 teeth)"],
               ["Layer height", "0.12 mm for gears, pins, bushings, shafts; 0.2 mm for housing parts"],
               ["Material", "PLA (PLA+ / tough PLA preferred for gears and pins); dry filament"],
               ["Temperatures", "nozzle per filament (typ. 205-215 °C), bed 55-60 °C"],
               ["Cooling", "100 % after layer 3; slow outer walls (≤ 30 mm/s) for teeth and bores"],
               ["Supports", "none required for any part"],
               ["Seam", "'random' or 'back' for gears, aligned away from bearing surfaces elsewhere"],
               ["Elephant foot", "enable slicer compensation (~0.15 mm) or chamfer by hand"],
               ["Flow / XY", "calibrate extrusion multiplier first - flank allowance assumes ≈ 0.05 mm bulge per wall"]], [40, 130]),
          H1("2. Parts, orientation and settings"),
          P("All Print_Ready STL files are already oriented and placed on z = 0. The file suffix _xN is the quantity to print. "
            "Mass is estimated from walls + infill and is approximate."),
          tbl(rows, [42, 8, 52, 9, 11, 9, 14, 22]),
          P("Gear tooth strength: teeth are printed with their bending stress in the XY plane (strongest). Pins and the output "
            "shaft lie on their print flats so that strands run along the axis; never print them upright. Carrier: output face on "
            "the bed gives a flat, accurate reference face; webs are vertical and lightly loaded across the layers (high SF).", "note"),
          H1("3. Clearance calibration (do this first)"),
          H2("C1 Clearance coupon"),
          P("Rows of holes at Ø5, Ø8 and Ø12 + 0.0 ... +0.5 mm (step number = dots). These holes contain NO hole compensation. "
            "Print one planet pin (05), the output shaft (06) and one planet bushing (12) as gauges, then find:"),
          tbl([["Gauge", "Find the hole where it...", "Set parameter so that"],
               ["Pin (05) in Ø5 row", "turns freely with barely perceptible play", "hole_comp + running_clear = that step"],
               ["Pin (05) in Ø5 row", "slides in by hand without play", "hole_comp + locating_clear = that step"],
               ["Pin (05) in Ø5 row", "needs firm pressing (vice)", "hole_comp - press_interference = that step"],
               ["Shaft (06) in Ø8 row", "turns freely", "check running fit at Ø8 (same rule)"],
               ["Bushing (12, Ø9) / output bushing (Ø12)", "press fit in Ø12 row", "confirm press_interference"]], [45, 55, 70]),
          H2("C2 Sun-planet mesh jig and C3 ring segment"),
          P("Print one sun (01), one planet (02) with bushing (12) and one pin (05). Mount sun on the hex peg, planet on the pin. "
            "Turn the sun through several revolutions: it should run smoothly with a small, even backlash at every tooth. Roll "
            "the C3 ring segment around the planet the same way. If the mesh binds, raise gears.flank_print_comp by 0.02 and "
            "regenerate; if backlash is excessive, lower it. Do not change module or tooth counts."),
          H2("Regenerate after changing parameters"),
          P("SOURCE/FreeCAD_Scripts/run_all.sh  (needs FreeCAD 1.0 freecadcmd; see README).", "mono"),
          H1("4. Quality checks after printing"),
          bullets(["Gear faces flat (no warping) - check on glass; planets of equal thickness ±0.05 mm.",
                   "No stringing in tooth spaces; teeth free of blobs at the seam.",
                   "Pins straight (roll on glass), Ø within ±0.05 mm.",
                   "Housing bore round: ring slides in by hand with the keys engaged.",
                   "Weigh the three planets: a difference > 3 % indicates under-extrusion."])]
    return build(os.path.join(OUT, "3D_Printing_Guide.pdf"), "3D Printing Guide",
                 "Settings, orientation, clearance calibration and quality checks for FDM PLA", st, "DOC-04")


# ====================================================================== MAINTENANCE
def maintenance():
    st = [H1("1. Lubrication"),
          tbl([["Point", "Lubricant", "Interval"],
               ["Gear teeth (sun, planets, ring)", "PTFE grease or lithium grease safe for plastics (no petroleum solvents)", "assembly, after run-in, then every 50 operating hours"],
               ["Planet bushings / pins", "same, fill the two grease grooves", "same"],
               ["Output bushing / shaft", "same", "same"],
               ["Carrier journal (cap bore / lip)", "thin film", "same"]], [45, 70, 55]),
          P("Avoid oils and greases containing solvents or aggressive esters; test any new lubricant on a calibration piece first.", "warn"),
          H1("2. Inspection schedule"),
          tbl([["Interval", "Check", "Limit / action"],
               ["Every use", "noise, smooth rotation, motor plate temperature", "stop if knocking or > 45 °C"],
               ["50 h", "output backlash (dial indicator)", "replace planet bushings or gears if > 2 x commissioning value"],
               ["50 h", "tie bolt tension, set screw", "re-tighten gently (PLA creeps)"],
               ["100 h", "tooth wear on the sun (most loaded)", "replace sun if flanks show steps or the tip land is gone"],
               ["100 h", "pins: grooves where the bushings run", "replace pins with visible wear > 0.1 mm"],
               ["After any overload", "output shaft for twist marks/white stress lines", "replace the shaft"]], [25, 70, 75]),
          H1("3. Replacement procedures"),
          tbl([["Part", "Procedure"],
               ["Output bushing (11)", "remove cover; press the bushing out towards the inside; press in a new one"],
               ["Output shaft (06)", "remove cover; pull shaft out of the carrier socket"],
               ["Planet pin (05) / planet bushing (12) / planet (02)",
                "remove cover, lift housing assembly off the motor plate, push carrier out towards the motor end, remove cap screws "
                "and cap, push the pin out from the output side with a Ø4 rod; press the bushing out of the planet"],
               ["Sun (01)", "lift housing assembly; pull the sun off the adapter hex"],
               ["Input adapter (07)", "loosen the set screw through the access channel (1.5 mm key) or after removing the motor plate"],
               ["Ring (03)", "push carrier and ring out of the housing from the motor end"]], [45, 125]),
          P("All replacement parts are printed from STL/Print_Ready with the same settings. Keep a spare sun, pins, bushings and "
            "an output shaft - they are the wear and overload parts."),
          H1("4. Troubleshooting"),
          tbl([["Symptom", "Likely cause", "Remedy"],
               ["Binding once per output revolution", "planet pin not seated / carrier cap not flat", "re-seat pins, check cap screws"],
               ["Binding once per input revolution", "sun out of round or adapter tilted", "check adapter height and set screw; reprint sun"],
               ["Uniformly stiff", "flank compensation too small / no grease", "grease; regenerate with larger flank_print_comp"],
               ["Large backlash", "worn bushings, compensation too big", "replace bushings; reduce flank_print_comp"],
               ["Output shaft slips", "drive head rounded or shaft twisted", "replace shaft; reduce motor current"],
               ["Motor plate soft / gearbox misaligned", "motor too hot", "reduce current, airflow, PETG/ASA motor plate"],
               ["Squeaking", "dry bushing", "lubricate"]], [45, 60, 65]),
          H1("5. Storage"),
          P("Store below 40 °C, out of direct sun (a car interior can deform PLA). Do not leave the gearbox loaded when idle (creep).")]
    return build(os.path.join(OUT, "Maintenance_Guide.pdf"), "Maintenance Guide",
                 "Lubrication, inspection, replacement and troubleshooting", st, "DOC-05")


# ====================================================================== BOM
def bom():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Printed Parts"
    hdr = ["Item", "Part No.", "Name", "Qty", "Material", "Volume solid [cm3]", "Infill [%]", "Walls", "Layer [mm]",
           "Est. mass each [g]", "Est. mass total [g]", "Print orientation", "STL (print ready)", "STEP", "Drawing", "Description"]
    ws.append(hdr)
    for c in components.COMPONENTS:
        m = META[c["key"]]
        r = ws.max_row + 1
        base = f"{c['id']}_{c['name']}"
        ws.append([c["id"], f"GBX-{c['id']}", c["name"].replace("_", " "), c["qty"], "PLA", round(m["volume_mm3"] / 1000, 3),
                   c["infill"], c["walls"], c["layer"], round(mass(c["key"]), 2), f"=D{r}*J{r}", c["orient_text"],
                   f"STL/Print_Ready/{base}_x{c['qty']}.stl", f"STEP/Individual_Components/{base}.step",
                   f"DRAWINGS/Component_Drawings/{base}.pdf", c["desc"]])
    n = ws.max_row
    ws.append(["", "", "TOTAL", f"=SUM(D2:D{n})", "", f"=SUM(F2:F{n})", "", "", "", "", f"=SUM(K2:K{n})"])
    ws2 = wb.create_sheet("Hardware")
    ws2.append(["Item", "Description", "Qty", "Use", "Note"])
    for i, h in enumerate(components.HARDWARE):
        ws2.append([f"H{i + 1}", h["item"], h["qty"], h["use"], "standard part, not printed"])
    ws3 = wb.create_sheet("Calibration Kit")
    ws3.append(["Item", "Name", "Qty", "Purpose", "STL"])
    for c in components.CALIBRATION:
        ws3.append([c["id"], c["name"].replace("_", " "), c["qty"], c["desc"], f"STL/Print_Ready/{c['id']}_{c['name']}_x1.stl"])
    ws4 = wb.create_sheet("Spares (recommended)")
    ws4.append(["Part No.", "Name", "Qty", "Reason"])
    for pid, nm, q, why in (("GBX-01", "Sun Gear", 1, "highest contact stress / most load cycles"),
                            ("GBX-05", "Planet Pin", 3, "replaceable wear part"),
                            ("GBX-12", "Planet Bushing", 3, "replaceable wear part"),
                            ("GBX-11", "Output Shaft Bushing", 1, "wear part"),
                            ("GBX-06", "Output Shaft", 1, "weakest part under overload")):
        ws4.append([pid, nm, q, why])
    for w in (ws, ws2, ws3, ws4):
        for cell in w[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="DFE7F0")
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for col in w.columns:
            L = max(len(str(c.value or "")) for c in col)
            w.column_dimensions[col[0].column_letter].width = min(max(10, L + 2), 60)
        w.freeze_panes = "A2"
    p = os.path.join(OUT, "Bill_of_Materials.xlsx")
    wb.save(p)
    return p


if __name__ == "__main__":
    for f in (design_report, tech_specs, assembly_manual, printing_guide, maintenance, bom):
        print(f())
