"""DOCUMENTATION/Assembly_Manual.pdf - detailed, illustrated step-by-step assembly instructions.

Figures: SOURCE/build/img/asm_*.png from render_assembly_steps.py (views of the real exported meshes).
All dimensions quoted here are read from the parameter file / derived geometry, so the manual follows
parameter changes.
"""
import os

from reportlab.lib import colors
from reportlab.platypus import CondPageBreak, Table, TableStyle

import gb_params
import components
from doc_common import *  # noqa

G = gb_params.load()
Z, D, Pp = G.Z, G.D, G.P
pr = Pp.printing
OUT = os.path.join(PRJ, "DOCUMENTATION")
V3 = load("validation_3d.json")
AXF = V3["axial_float"]
SHAFT_FLOAT = AXF["output_shaft (in carrier socket)"]["+z"]["travel"]
CARRIER_FLOAT = AXF["carrier_assembly (carrier+cap+pins+planets+output shaft)"]["+z"]["travel"]

from render_exploded_balloons import ITEMS  # noqa: E402

EXPLODED_STEP = {"01": "D4", "02": "A, B1", "03": "C2", "04": "B1", "04B": "B2", "05": "B3", "06": "E2", "07": "D1",
                 "08": "D2, D3", "09": "C1", "10": "E3, E4", "11": "E3", "12": "A", "H1": "D3", "H2": "E4", "H3": "D2",
                 "H4": "B4", "H6": "D1"}
BOX = "☐"  # ballot box for check lists


def f2(x):
    return f"{x:.2f}"


def fig(name, w=78):
    return img(f"asm_{name}.png", w)


def step_block(code, title, figure, parts, actions, check, caution=None, fit=None, tools=None, fig_w=74):
    """One assembly step: figure left; parts / tools / fit table right; numbered actions, check, caution below."""
    right = [["Parts in this step", ""]] + [[p, str(q)] for p, q in parts]
    if tools:
        right += [["Tools", ""], [tools, ""]]
    if fit:
        right += [["Fit", ""]] + [[a, b] for a, b in fit]
    rt = tbl(right, [66, 30], total_mm=172 - fig_w)
    # make section rows bold-shaded
    sty = []
    for i, r in enumerate(right):
        if r[0] in ("Parts in this step", "Tools", "Fit") and r[1] == "":
            sty += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#dfe7f0")), ("SPAN", (0, i), (-1, i))]
        if tools and r[0] == tools:
            sty += [("SPAN", (0, i), (-1, i))]
    rt.setStyle(TableStyle(sty))
    head = Table([[fig(figure, fig_w), rt]], colWidths=[(fig_w + 3) * mm, (177 - fig_w) * mm])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                              ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    blk = [CondPageBreak(80 * mm), H2(f"Step {code} - {title}"), head, Spacer(1, 2 * mm), steps(actions),
           P(f"<b>{BOX} Check:</b> {check}", "note")]
    if caution:
        blk.append(P(f"<b>Caution:</b> {caution}", "warn"))
    return blk


def manual():
    nut_af, tie_len = pr.m3_nut_af, 35.0
    bolt_end = Z.cover1 - tie_len
    nut0 = Z.mp0 + Pp.housing.nut_trap_depth - pr.m3_nut_thickness
    nut1 = Z.mp0 + Pp.housing.nut_trap_depth
    engage = nut1 - max(bolt_end, nut0)
    shaft_max = Z.socket0 + Pp.output_shaft.relief_hole_depth - 0.5
    rc = V3["radial_clearances"]

    st = []
    # ---------------------------------------------------------------- 0
    st += [P("This manual takes the gearbox from printed parts to a run-in, checked unit. Read it completely before you "
             "start. Part numbers (01-12, 04B) match the drawings GBX-xx, the STL file names and the Bill of Materials. "
             "Allow about 60-90 minutes for the first build.", "note"),
           H1("1. How to read the figures"),
           tbl([["In the step figures", "Meaning"],
                ["Light grey part", "already installed in an earlier step"],
                ["Coloured part", "added in this step (printed parts in their model colour)"],
                ["Magenta part", "added hardware or printed pin (pins, screws, nuts, bolts)"],
                ["Teal part", "added printed housing part (ring, motor plate, cover) whose model colour is grey"],
                ["Thin dark line", "insertion path: the coloured part moves along this line into its seat"],
                ["Semi-transparent", "housing drawn see-through so the parts inside stay visible"],
                ["'Upside down'", "steps B and C are built with the output side on the bench; figures show this "
                                  "orientation, i.e. exactly what you see on the bench"]], [40, 140]),
           P("All figures are views of the real exported CAD meshes in their assembled positions (only displaced along the "
             "insertion path), not artwork. Section view and dimensions: drawing A01; motor interface: A02; exploded "
             "view with item numbers: E01.", "small"),
           PageBreak(), H1("2. Exploded view and part numbers"),
           P("Balloon numbers are the part numbers used everywhere in this documentation (drawings GBX-xx, STL / STEP "
             "file names, Bill of Materials). H = bought-in hardware. Column A is the motor side, column B the carrier / "
             "output side; B sits on top of A on the same axis. Only one of several identical parts carries a balloon - "
             "the quantity is in the table."),
           img("exploded_numbered.png", 132),
           tbl([["No.", "Part", "Qty", "Material", "Fitted in step", "Print file (STL/Print_Ready)"]] +
               [[n, t, str(q), "PLA" if not n.startswith("H") else "bought-in",
                 EXPLODED_STEP.get(n, ""),
                 next((f"{c['id']}_{c['name']}_x{c['qty']}.stl" for c in components.COMPONENTS if c["id"] == n), "-")]
                for n, _, t, q in ITEMS] +
               [["H5", "Set screw M3x4 cup point (inside 07, not shown)", "1", "bought-in", "D1", "-"],
                ["H7", "PTFE or lithium grease, plastic-safe (not shown)", "-", "-", "A, C, E", "-"]],
               [9, 62, 8, 22, 18, 61]),
           CondPageBreak(120 * mm), H1("3. Assembly overview and sequence"),
           img("section_front.png", 120),
           tbl([["Group", "Steps", "Result", "Why this order"],
                ["A", "A", "3 planets with pressed-in bushings", "bushings must be in before the pins go through"],
                ["B", "B1-B4", "carrier sub-assembly (04 + 3 planets + 04B + 3 pins + 3 screws)",
                 "the carrier is closed around the planets; the pins lock the cap position"],
                ["C", "C1-C2", "housing sub-assembly (housing + carrier + ring)",
                 f"the planets (Ø{2 * (G.center_distance + G.planet.ra):.1f} over the tips) cannot pass the housing ledge (Ø{D.ledge:g}) from the cover side: "
                 "carrier and ring MUST enter from the motor end"],
                ["D", "D1-D4", "motor with adapter, motor plate, nuts and sun", "the adapter set screw is only reachable "
                 "before the motor plate is fitted (later via the access channel)"],
                ["E", "E1-E5", "complete gearbox", "output shaft is added after the housing is on the motor so it "
                 "cannot fall out of its socket while the carrier is upside down"]], [12, 14, 70, 84]),
           ]
    # ---------------------------------------------------------------- 3 parts
    hw_use = {"Socket head cap screw M3x8": "D3", "Socket head cap screw M3x35": "E4", "Hex nut M3": "D2",
              "Countersunk screw M3x12": "B4", "Set screw M3x4": "D1", "NEMA 17": "D1", "PTFE": "A, C, E"}
    part_step = {"01": "D4", "02": "A, B1", "03": "C2", "04": "B1", "04B": "B2", "05": "B3", "06": "E2", "07": "D1",
                 "08": "D2, D3", "09": "C1", "10": "E3, E4", "11": "E3", "12": "A"}
    rows = [[BOX, "Item", "Part / hardware", "Qty", "Used in step"]]
    rows += [[BOX, c["id"], c["name"].replace("_", " "), str(c["qty"]), part_step.get(c["id"], "")]
             for c in components.COMPONENTS]
    for i, h in enumerate(components.HARDWARE):
        rows.append([BOX, f"H{i + 1}", h["item"], str(h["qty"]),
                     next((v for k, v in hw_use.items() if h["item"].startswith(k) or k in h["item"]), "")])
    st += [H1("4. Parts and hardware check list"), tbl(rows, [6, 10, 110, 10, 24]),
           H1("5. Tools and consumables"),
           tbl([["Tool", "Used for"],
                ["Hex keys 2.5 mm (M3 socket head) and 2.0 mm (M3 countersunk)", "all M3 screws"],
                ["Hex key 1.5 mm", "M3x4 set screw (through the access channel later)"],
                ["M3 hand tap (recommended)", "set-screw hole in the input adapter 07"],
                ["Bench vice with soft jaws, or a small arbor press / two flat plates and a clamp", "all press fits"],
                ["Steel rod Ø4 x 50 mm", "pushing pins out during disassembly"],
                ["Caliper (0.01 mm)", "checking bores, pins, gaps"],
                ["Feeler gauges 0.3 and 0.5 mm (or printed 0.3/0.5 mm shims)", "bushing protrusion (A), adapter gap (D1)"],
                ["Deburring knife, small flat file, 5.0 / 8.0 mm drill bits turned by hand", "clean-up"],
                ["Plastic-safe grease (PTFE or lithium), cotton buds", "gear teeth and all running surfaces"],
                ["Optional: dial indicator on a magnetic base", "backlash measurement at commissioning"]], [100, 80]),
           ]
    # ---------------------------------------------------------------- 5 fits
    st += [H1("6. Fit reference - how each joint should feel"),
           P("CAD values include the printing hole compensation (+" + f"{pr.hole_comp:g}" + " mm on every hole). After a "
             "calibrated print the felt fit should match the right-hand column. If it does not, re-check the calibration "
             "coupon C1 before forcing anything (3D_Printing_Guide.pdf §3)."),
           tbl([["Joint", "Step", "CAD hole / shaft", "CAD clearance", "Intended fit", "Should feel like"],
                ["Planet bushing 12 in planet 02", "A", f"Ø{f2(D.planet_bore)} / Ø{f2(D.pbush_od)}",
                 f"{f2(D.planet_bore - D.pbush_od - pr.hole_comp)} after comp.", "press", "firm vice pressure, no wobble afterwards"],
                ["Pin 05 in carrier plate 04", "B3", f"Ø{f2(D.pin_hole_plate)} / Ø{f2(D.pin)}",
                 f"{f2(D.pin_hole_plate - D.pin - pr.hole_comp)} after comp.", "press", "firm push, pin does not fall out"],
                ["Pin 05 in carrier cap 04B", "B3", f"Ø{f2(D.pin_hole_cap)} / Ø{f2(D.pin)}",
                 f"{f2(rc['pin in carrier cap (diametral, CAD)'])}", "locating", "slides by hand, no visible play"],
                ["Pin 05 in planet bushing 12", "B3", f"Ø{f2(D.pin_hole_bushing)} / Ø{f2(D.pin)}",
                 f"{f2(rc['planet pin in planet bushing (diametral, CAD)'])}", "running", "planet spins freely, barely perceptible play"],
                ["Adapter 07 on motor shaft", "D1", f"Ø{f2(D.adapter_bore)} D / Ø{Pp.motor.shaft_dia:g} D",
                 f"{f2(rc['adapter bore on motor shaft (diametral, CAD)'])}", "locating", "slides on by hand"],
                ["Sun 01 hex on adapter hex", "D4", f"{f2(D.sun_hex_hole)} / {f2(D.adapter_hex)} AF",
                 f"{f2(rc['sun hex on adapter hex (across flats, CAD)'])}", "locating (floating)", "slides freely; small radial float is intended"],
                ["Motor plate 08 on motor pilot", "D3", f"Ø{f2(D.pilot_recess)} / Ø{Pp.motor.pilot_dia:g}",
                 f"{f2(D.pilot_recess - Pp.motor.pilot_dia)}", "slip", "drops on, centres on the boss"],
                ["Carrier cap bore on journal lip", "E1", f"Ø{f2(D.cap_bore)} / Ø{f2(D.lip_od)}",
                 f"{f2(rc['carrier cap bore on motor-plate journal (diametral, CAD)'])}", "running", "carrier turns freely"],
                ["Ring 03 in housing 09", "C2", f"Ø{f2(D.housing_bore)} / Ø{f2(D.ring_od)}",
                 f"{f2(rc['ring OD in housing bore (diametral, CAD)'])}", "slip + keys", "slides in by hand, keys engaged, no rotation"],
                ["Output shaft head in carrier socket", "E2", f"Ø{f2(D.socket)} x {f2(D.socket_flats)} / Ø{f2(D.shaft_drive)} x {f2(D.shaft_drive_flats)}",
                 "0.25 / 0.25", "locating", "drops in, very small rotational play"],
                ["Output bushing 11 in cover 10", "E3", f"Ø{f2(D.cover_bush_bore)} / Ø{f2(D.obush_od)}",
                 f"{f2(D.cover_bush_bore - D.obush_od - pr.hole_comp)} after comp.", "press", "firm vice pressure"],
                ["Output shaft 06 in bushing 11", "E4", f"Ø{f2(D.obush_id)} / Ø{f2(D.shaft)}",
                 f"{f2(rc['output shaft in bushing (diametral, CAD)'])}", "running", "turns freely, no knock when rocked"]],
               [38, 9, 33, 22, 22, 56]),
           ]
    # ---------------------------------------------------------------- 6 preparation
    st += [H1("7. Preparation and incoming inspection"),
           tbl([[BOX, "Part", "Inspect / prepare", "Accept if"],
                [BOX, "All parts", "remove brim, elephant foot (45° chamfer with a knife on bottom edges of bores and spigots), "
                                   "strings and blobs", "no ridges at bottom edges; bores round"],
                [BOX, "Gears 01, 02, 03", "clean every tooth space with a knife; check flatness on glass",
                 "no stringing; faces flat; three planets equal thickness ±0.05 mm"],
                [BOX, "Pins 05", "roll on glass; measure Ø on the round part", f"straight; Ø{Pp.pins_and_bushings.pin_dia:g} ±0.05"],
                [BOX, "Bushings 11, 12", "measure OD and bore; deburr both ends", "bore free of seam blob"],
                [BOX, "Adapter 07", f"tap the Ø{pr.m3_tap_hole:g} radial hole M3 (or pre-cut with the set screw); clear chips",
                 "set screw turns in by hand"],
                [BOX, "Carrier 04", f"pre-thread the three Ø{pr.m3_tap_hole:g} pilot holes in the webs with an M3 screw; blow out",
                 "screw enters by hand at least 2 turns"],
                [BOX, "Housing 09", "slide the ring 03 in dry as a trial (keys in grooves), then remove it",
                 "slides by hand over the full length"],
                [BOX, "Motor", f"measure shaft length above the mounting face",
                 f"≤ {shaft_max:.1f} mm - shorten the shaft (cut-off disc, deburr) if longer"],
                [BOX, "Fasteners", "count against §4", "complete"]], [6, 28, 96, 50]),
           P("Grease: use a thin film on teeth and running surfaces only. Do not grease press-fit surfaces (the bushing outside "
             "diameters, pins in the carrier plate) - grease there lets the parts creep out.", "warn")]

    # ---------------------------------------------------------------- 7 steps
    st += [H1("8. Step-by-step assembly")]
    st += [CondPageBreak(105 * mm), H2("Group A - Planet sub-assemblies (repeat 3 times)")]
    st += step_block("A", "Press the planet bushings into the planets", "A_planet_bushing",
                     [("02 Planet gear", 3), ("12 Planet bushing", 3)],
                     [f"Stand a bushing 12 upright on a flat steel plate.",
                      f"Lay a {Pp.pins_and_bushings.planet_bushing_protrusion:g} mm shim (feeler blade, or a printed 0.3 mm washer with "
                      "a ≥ 10 mm hole) on the plate around the bushing.",
                      "Put the planet over the bushing and press it down with a second flat plate in the vice until the planet sits "
                      "on the shim.",
                      f"Result: the bushing ({Pp.gears.face_width + 2 * Pp.pins_and_bushings.planet_bushing_protrusion:g} mm long) "
                      f"protrudes {Pp.pins_and_bushings.planet_bushing_protrusion:g} mm on BOTH faces of the {Pp.gears.face_width:g} mm "
                      "planet. These protrusions are the planet thrust faces.",
                      "Grease the bushing bore and fill its two grease grooves."],
                     f"bushing protrudes {Pp.pins_and_bushings.planet_bushing_protrusion:g} ±0.1 mm on each face; a loose pin "
                     "turns freely in it; bushing cannot be turned in the planet by hand.",
                     "Press straight. A tilted bushing makes the planet wobble and run with uneven backlash.",
                     fit=[("bushing in planet", "press"), ("bore for pin", "running")], tools="vice, two flat plates, 0.3 mm shim")
    st += [CondPageBreak(105 * mm), H2("Group B - Carrier sub-assembly (built output face down)")]
    st += step_block("B1", "Place the planets in the carrier", "B1_planets_in_carrier",
                     [("04 Planet carrier", 1), ("planet sub-assemblies from A", 3)],
                     ["Lay the carrier 04 on the bench with its flat output face down (webs pointing up). The double-D "
                      "socket is now underneath.",
                      "Place a planet in each of the three pockets between the webs, bushing hole over the pin hole. Planets have "
                      "no orientation - either face up.",
                      "Each planet rests on its bushing protrusion, not on the gear face."],
                     "all three planets lie flat and their holes line up with the press holes in the plate (look through).",
                     fit=[("planet / carrier web", "≥ 1.2 mm gap")])
    st += step_block("B2", "Fit the carrier cap", "B2_cap",
                     [("04B Carrier cap plate", 1)],
                     ["Put the cap 04B onto the web tops with the D-shaped pockets and the countersinks facing UP (away from "
                      "the planets).",
                      "Turn it until the three pin holes are over the planets and the three countersunk holes are over the webs."],
                     "cap lies flat on all three webs; you can see down through each pin hole into the planet bushing.",
                     fit=[("cap on webs", "flat contact")])
    st += step_block("B3", "Insert the planet pins", "B3_pins",
                     [("05 Planet pin", 3)],
                     ["Insert a pin through the cap, through the planet bushing and into the press hole in the carrier plate. "
                      "Wiggle the planet slightly so the pin finds the bushing.",
                      "Turn the pin until the flat side of its D-head faces the CENTRE of the carrier and drops into the D-pocket. "
                      f"This places the pin's {pr.pin_print_flat:g} mm print flat towards the axis, away from the load.",
                      "Press the pins home in the vice (soft jaws, a flat plate on the cap side). The heads end about 0.1 mm "
                      "below the cap surface."],
                     "heads flush or just below the cap; every planet spins freely by finger with slight axial play; a pin cannot "
                     "be pulled out by hand.",
                     "If a pin needs more than firm vice pressure, stop: ream the plate hole by hand with a 5.0 mm drill "
                     "(one pass) rather than forcing - a cracked carrier plate cannot be repaired.",
                     fit=[("pin in cap", "locating"), ("pin in bushing", "running"), ("pin in plate", f"press, {Pp.pins_and_bushings.pin_plate_engagement:g} mm")],
                     tools="vice with soft jaws")
    st += step_block("B4", "Screw the cap to the webs", "B4_cap_screws",
                     [("M3x12 countersunk screw", 3)],
                     ["Insert the three countersunk screws through the cap into the pre-threaded web pilots.",
                      "Tighten in a triangle pattern until the heads seat in the countersinks, then a further 1/8 turn - snug "
                      "only (guidance ≈ 0.3 N·m: hold the short arm of the key between thumb and finger)."],
                     "screw heads at or below the cap surface (the cap runs 0.4 mm above the motor-plate screw heads); "
                     "planets still spin freely after tightening.",
                     "Over-tightening strips the PLA pilot or bends the cap and pinches the planets.",
                     fit=[("thread", "self-tapping into Ø2.5 pilot")], tools="2.0 mm hex key")
    st += [CondPageBreak(105 * mm), H2("Group C - Housing sub-assembly (housing cover end down)")]
    st += step_block("C1", "Insert the carrier into the housing", "C1_carrier_into_housing",
                     [("09 Main housing", 1), ("carrier sub-assembly from B", 1)],
                     ["Lay the housing 09 on the bench with the cover end (the end with the spigot ring and the internal ledge) "
                      "DOWN. The open, wide end is the motor end.",
                      "Lightly grease the planet teeth.",
                      "Lower the carrier sub-assembly into the housing from the top, output plate first (cap with screw heads "
                      "facing up), until the output plate is near the ledge."],
                     "carrier is centred in the housing; the output socket is visible through the ledge opening from below.",
                     f"Never try to insert the carrier from the cover end: the planets (Ø{2 * (G.center_distance + G.planet.ra):.1f} over the tips) "
                     f"do not pass the ledge (Ø{D.ledge:g}).",
                     fit=[("carrier / housing", "no contact - carrier is positioned later by the ring and journal")])
    st += step_block("C2", "Slide in the ring gear", "C2_ring_into_housing",
                     [("03 Ring gear", 1)],
                     [f"Hold the ring 03 with its {G.ring_chamfer:g} mm outer chamfer DOWN (leading).",
                      "Line up the six half-round keys with the six grooves in the housing bore and slide the ring down.",
                      "When the ring reaches the planets, turn the carrier slightly back and forth by the cap so the planet teeth "
                      "find the ring teeth - never push the ring down by force.",
                      "Continue until the chamfer sits in the 45° cone seat at the bottom of the bore."],
                     f"ring face about {Z.ring0 - Z.housing0:.1f} mm below the motor-end rim of the "
                     "housing (it is clamped there later by the motor-plate spigot); carrier turns by hand and the planets "
                     "roll in the ring.",
                     fit=[("ring OD / housing bore", "slip"), ("keys / grooves", "slip"), ("chamfer / cone", "seat, 0.1 mm gap")])
    st += [CondPageBreak(105 * mm), H2("Group D - Motor side (normal orientation, motor standing on its back)")]
    st += step_block("D1", "Fit the input adapter to the motor shaft", "D1_adapter",
                     [("07 Input adapter", 1), ("M3x4 set screw", 1), ("NEMA 17 motor", 1)],
                     ["Stand the motor on its back, shaft up.",
                      "Screw the set screw into the adapter until it is just flush with the bore (not into it).",
                      "Slide the adapter onto the shaft with the round collar DOWN (towards the motor) and the hex UP; the D-bore "
                      "only goes on one way.",
                      f"Put a {Pp.sun_and_adapter.adapter_bottom_gap:g} mm shim between the collar and the motor boss, press the "
                      "adapter down onto the shim.",
                      "Tighten the set screw firmly with the 1.5 mm key, then remove the shim."],
                     f"collar {Pp.sun_and_adapter.adapter_bottom_gap:g} mm above the boss all round; adapter turns only with the "
                     "shaft; top of the hex runs true when the shaft is turned (no visible wobble).",
                     f"With the common {Pp.motor.shaft_length:g} mm shaft / {Pp.motor.shaft_flat_length:g} mm flat, the set screw "
                     "bears on the ROUND part of the shaft (the flat starts higher up). It holds the adapter axially; torque is "
                     "carried by the D-bore. Use thread-locker suitable for plastics or none - never cyanoacrylate on the threads.",
                     fit=[("bore / shaft", "locating, D-shape")], tools="1.5 mm hex key, 0.5 mm shim")
    st += step_block("D2", "Insert the tie-bolt nuts", "D2_nuts",
                     [("08 Motor mounting plate", 1), ("M3 hex nut", 4)],
                     ["Turn the motor plate 08 so its underside (the side with the pilot recess for the motor boss) faces up.",
                      f"Press an M3 nut into each of the four hexagonal traps in the lobes ({f2(D.nut_trap_af)} mm AF, "
                      f"{Pp.housing.nut_trap_depth:g} mm deep).",
                      "Optional: a small drop of glue or a strip of tape keeps the nuts in while you turn the plate over."],
                     "all four nuts sit flat and slightly below the surface; a bolt can be started from the other side by hand.",
                     fit=[("nut in trap", "slip")])
    st += step_block("D3", "Mount the motor plate on the motor", "D3_motor_plate",
                     [("08 Motor plate with nuts", 1), ("M3x8 socket head screw", 4)],
                     ["Lower the motor plate over the adapter onto the motor, pilot recess down; the plate centres on the motor "
                      "boss.",
                      "Turn the plate so the four motor screw counterbores line up with the motor's tapped holes.",
                      "Insert the four M3x8 screws, tighten crosswise, snug (guidance ≈ 0.5 N·m).",
                      "Turn the motor shaft until the adapter set screw lines up with the radial access channel in the plate; check "
                      "a 1.5 mm key reaches it. Note this shaft position."],
                     "screw heads fully inside their counterbores (below the plate top - the carrier cap runs only 0.4 mm "
                     "above); plate does not rock on the motor.",
                     f"M3x8 screws reach {abs(Z.mp1 - 3.2 - 8.0):.1f} mm into the motor. Most NEMA 17 motors have ≥ 4.5 mm thread "
                     "depth; check yours - a longer screw can touch the stator.",
                     fit=[("plate / motor pilot", "slip")], tools="2.5 mm hex key")
    st += step_block("D4", "Slide the sun gear onto the adapter", "D4_sun",
                     [("01 Sun gear", 1)],
                     ["Lightly grease the sun teeth.",
                      "Slide the sun onto the adapter hex (either face up) until it rests on the adapter collar shoulder."],
                     "sun slides freely on the hex and turns with the shaft without play you can feel; small radial float is "
                     "intended (the sun centres itself between the three planets).",
                     fit=[("sun hex / adapter hex", "locating, floating")])
    st += [CondPageBreak(105 * mm), H2("Group E - Final assembly")]
    st += step_block("E1", "Lower the housing sub-assembly onto the motor plate", "E1_housing_onto_plate",
                     [("housing sub-assembly from C", 1)],
                     ["Turn the housing sub-assembly over (motor end down). Hold the carrier from below with two fingers through "
                      "the motor end so it does not drop.",
                      "Lower it over the sun: align the four housing lobes with the motor-plate lobes.",
                      "As the planets reach the sun, turn the carrier slowly back and forth (through the ledge opening) until the "
                      "teeth engage; the carrier cap bore then drops over the motor-plate journal lip and the housing bore over "
                      "the plate spigot.",
                      "Press down by hand until the housing sits on the plate shoulder."],
                     "housing seated all round (no gap at the plate joint); output socket turns smoothly; 5 turns of the "
                     "motor shaft give one turn of the carrier.",
                     "If it will not seat, do NOT clamp it down with the bolts: lift off and check that the ring is fully in its "
                     "cone and that no planet tooth sits tip-on-tip with the sun.",
                     fit=[("cap bore / journal lip", "running"), ("housing / plate spigot", "slip"), ("ring / spigot", "axial clamp")])
    st += step_block("E2", "Insert the output shaft", "E2_output_shaft",
                     [("06 Output shaft", 1)],
                     ["Lightly grease the drive head.",
                      "Drop the output shaft, drive head first, through the ledge opening into the carrier socket; turn it until "
                      "the double-D flats slide in. It rests on the socket floor."],
                     f"shaft stands straight, rotational play in the socket barely perceptible; shaft tip ≈ {Z.shaft1 - Z.socket0:.0f} "
                     "mm above the socket floor.",
                     fit=[("drive head / socket", "locating, double-D")])
    st += step_block("E3", "Press the output bushing into the cover", "E3_output_bushing",
                     [("10 Gearbox cover", 1), ("11 Output shaft bushing", 1)],
                     ["Lay the cover outside face down (boss down) on a plate with a ≥ 13 mm hole under the boss bore.",
                      "Insert the bushing 11 from the INSIDE, flange up.",
                      f"Press it in until the flange sits in its Ø{f2(D.cover_flange_recess)} recess "
                      f"({Pp.pins_and_bushings.output_bushing_flange_protrusion:g} mm of flange stays proud - it is the thrust face).",
                      "Grease the bushing bore."],
                     "flange seated evenly; an 8 mm drill shank (or the shaft) turns freely in the bore.",
                     fit=[("bushing in cover", "press"), ("bore / shaft", "running")], tools="vice, plate with hole")
    st += step_block("E4", "Fit the cover and the tie bolts", "E4_cover_and_bolts",
                     [("cover with bushing (E3)", 1), ("M3x35 socket head screw", 4)],
                     ["Lower the cover over the output shaft; the housing spigot enters the cover groove and the lobes align.",
                      "Insert the four M3x35 tie bolts from the cover side and start them into the captive nuts by hand.",
                      "Tighten crosswise in two passes: first all just touching, then snug (guidance ≈ 0.4 N·m). PLA creeps "
                      "- tighter is not better.",
                      "Turn the output shaft by hand through at least two full turns."],
                     "cover seated on the housing all round; shaft turns smoothly with even resistance through every "
                     "position; axial play of the shaft can just be felt.",
                     f"Thread engagement: with M3x35 bolts the bolt end finishes {bolt_end:.1f} mm above the plate underside, "
                     f"i.e. {engage:.1f} mm inside the {pr.m3_nut_thickness:g} mm nut (≈ {engage / 0.5:.1f} threads). This is "
                     "stronger than the PLA lobes it clamps, but for full engagement M3x40 bolts may be used: they protrude "
                     f"{40 - Z.cover1:.1f} mm below the plate, clear of the motor body (bolt circle Ø{2 * G.tie_r:g}).",
                     fit=[("housing spigot / cover groove", "slip"), ("shaft / bushing", "running")], tools="2.5 mm hex key")
    st += step_block("E5", "Completed gearbox", "E5_complete",
                     [("complete gearbox on motor", 1)],
                     ["Mount the gearbox on your machine either by the four M3 holes in the cover face "
                      f"(PCD {Pp.cover.mount_hole_circle_dia:g}, self-tapping, {Pp.cover.mount_hole_depth:g} mm deep - use screws that "
                      f"reach ≤ {Pp.cover.mount_hole_depth - 0.5:g} mm into the cover) or with longer tie bolts through the lobes.",
                      "Connect the load with a flexible coupling where possible - it keeps bending loads off the PLA shaft."],
                     "proceed to §9 (final inspection) before applying power.")
    # ---------------------------------------------------------------- 8 final inspection
    st += [H1("9. Final inspection (before power)"),
           tbl([[BOX, "Check", "Method", "Acceptance"],
                [BOX, "Ratio", "mark shaft and output; turn the motor shaft 5 turns", "output turns exactly once, same direction"],
                [BOX, "Smoothness", "turn the output slowly by hand through 2 turns", "even resistance, no tight spot, no click"],
                [BOX, "Output axial play", "push / pull the shaft",
                 f"just perceptible (CAD: shaft {SHAFT_FLOAT:.2f} mm, carrier ±{CARRIER_FLOAT:.2f} mm)"],
                [BOX, "Output radial play", "rock the shaft tip", "small, no knock"],
                [BOX, "Fasteners", "visual", "all 15 screws/bolts present and snug, set screw tight"],
                [BOX, "Joints", "visual all round", "no gap between plate, housing and cover"],
                [BOX, "Motor plate", "rock the gearbox on the motor", "no movement"]], [6, 30, 70, 74]),
           H1("10. Commissioning and run-in"),
           steps(["Set the driver current to about 50 % of the motor rating for the run-in.",
                  "Run 60-120 rpm motor speed, 10 minutes in each direction, no load.",
                  "Feel the motor plate (should stay barely warm) and listen: one knock per OUTPUT revolution = a planet or "
                  "carrier problem; one per INPUT revolution = sun or adapter; continuous grinding = lack of grease or too "
                  "little backlash.",
                  "Lock the motor (energised, standstill), fit a 50 mm arm to the output and measure the backlash with a dial "
                  "indicator at the arm end. Record it in §14 as the reference for maintenance.",
                  "Remove cover and re-grease the teeth after run-in (wear particles out)."]),
           ]
    # ---------------------------------------------------------------- 10 troubleshooting
    st += [H1("11. Troubleshooting during assembly"),
           tbl([["Symptom", "Step", "Likely cause", "Remedy"],
                ["Bushing will not press in", "A, E3", "bore under-size, seam blob", "deburr; ream by hand with a 9.0 / 12.0 mm "
                 "drill turned by hand; recheck hole_comp with C1"],
                ["Planet tight on pin", "B3", "running clearance too small / bushing squeezed oval", "reprint bushing; raise "
                 "printing.running_clear by 0.05"],
                ["Pin falls out of carrier plate", "B3", "press interference lost", "reprint pin; lower printing.hole_comp or raise "
                 "press_interference"],
                ["Planets bind after B4", "B4", "cap screws over-tightened, cap bent", "loosen 1/4 turn; check webs are equal height"],
                ["Ring will not pass the planets", "C2", "teeth tip-on-tip", "turn the carrier while pushing gently"],
                ["Ring sticks in housing bore", "C2", "elephant foot / key burr", "chamfer the ring edge and the key ends"],
                ["Housing will not seat on plate", "E1", "sun not meshed; ring not fully in cone; cap not on journal",
                 "lift off; check each item"],
                ["Tight spot once per output rev.", "E4", "a pin not fully seated; cap not flat", "dismantle to B, re-seat"],
                ["Tight spot once per input rev.", "E4", "adapter tilted / set at wrong height", "redo D1 with the shim"],
                ["Uniformly stiff, all positions", "E4", "flank allowance too small; tie bolts too tight; no grease",
                 "release bolts; grease; regenerate with larger gears.flank_print_comp"],
                ["Output shaft turns but motor does not", "E5", "set screw loose; adapter slipping", "re-tighten through the "
                 "access channel"]], [40, 10, 55, 75]),
           ]
    # ---------------------------------------------------------------- 11 disassembly
    st += [H1("12. Disassembly and part replacement"),
           tbl([["To replace", "Remove in this order", "Notes"],
                ["Output shaft 06", "tie bolts, cover", "shaft lifts out of the socket"],
                ["Output bushing 11", "tie bolts, cover", "press out towards the inside of the cover"],
                ["Sun 01", "tie bolts, cover, lift housing sub-assembly off", "pull sun off the hex"],
                ["Input adapter 07", "set screw through the access channel (1.5 mm key), then as for the sun, then motor plate",
                 "set the 0.5 mm gap again on refit"],
                ["Ring 03, carrier, planets", "lift housing sub-assembly off; push carrier and ring out towards the MOTOR end",
                 "never towards the cover"],
                ["Pin 05 / bushing 12 / planet 02", "as above, then the 3 cap screws and the cap; push pins out from the output "
                 "side with the Ø4 rod", "fit a new pin rather than re-using one that was loose in the plate"]],
               [35, 95, 50]),
           ]
    # ---------------------------------------------------------------- 12 limitations
    st += [H1("13. Known assembly limitations (read before building)"),
           tbl([["#", "Limitation", "Effect", "What to do"],
                ["L1", "Carrier and ring can only enter from the motor end", "assembly order is fixed (C before E)",
                 "follow the sequence; disassemble the same way"],
                ["L2", f"Motor shaft length ≤ {shaft_max:.1f} mm above the mounting face", "longer shafts hit the output shaft",
                 "shorten the shaft or set motor.shaft_length and regenerate"],
                ["L3", "Set screw on the round part of standard 24 mm shafts", "set screw gives axial location only",
                 "torque is carried by the D-bore (12.4 mm engagement)"],
                ["L4", f"Tie-bolt engagement ≈ {engage:.1f} mm with M3x35", "adequate for PLA clamping",
                 "use M3x40 for full nut engagement"],
                ["L5", "Torque values are guidance for M3 in PLA, not tested", "over-tightening deforms parts",
                 "tighten to 'snug'; re-check after 24 h (creep)"],
                ["L6", "Press fits depend on the printer", "may be too tight or loose",
                 "print and use the calibration kit C1-C3 first"],
                ["L7", "Output shaft (Ø8 PLA) is the weakest part", "can twist off above ≈ 0.1-0.2 N·m motor torque at SF 2",
                 "limit driver current; see Mechanical_Calculations.pdf"],
                ["L8", "Not yet assembled physically", "this procedure is derived from the CAD model and its validation",
                 "record deviations in §14 and feed them back into the parameter file"]], [7, 55, 55, 63]),
           ]
    # ---------------------------------------------------------------- 13 record
    rec = [["Field", "Value"], ["Date / assembled by", ""], ["Printer / nozzle / filament", ""],
           ["Calibration result (C1 step for running / press fit)", ""], ["Adapter gap (D1) measured [mm]", ""],
           ["Bushing protrusion (A) measured [mm]", ""], ["Hand-turning torque at output, rough", ""],
           ["Output backlash after run-in [° or mm at 50 mm]", ""], ["Motor plate temperature after run-in", ""],
           ["Deviations / remarks", ""]]
    t = tbl(rec, [80, 100], zebra=False)
    t.setStyle(TableStyle([("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white]), ("TOPPADDING", (0, 1), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 1), (-1, -1), 7)]))
    st += [CondPageBreak(90 * mm), H1("14. Assembly record (fill in)"), t]
    return build(os.path.join(OUT, "Assembly_Manual.pdf"), "Assembly Manual",
                 "Illustrated step-by-step assembly, fits, checks, commissioning and disassembly", st, "DOC-03")


if __name__ == "__main__":
    print(manual())
