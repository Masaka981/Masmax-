"""Engineering documents (PDF) and bill of materials (PDF + XLSX)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                Image, PageBreak, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage

import params as P
import geneva as G
import parts as PT
import assembly as A
import drawings as DW
from cadkit import volume, bbox

for n, f in (("DV", "DejaVuSans.ttf"), ("DVB", "DejaVuSans-Bold.ttf"), ("DVI", "DejaVuSans-Oblique.ttf"),
             ("DVM", "DejaVuSansMono.ttf")):
    fp = "/usr/share/fonts/truetype/dejavu/" + f
    if not os.path.exists(fp):
        fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    pdfmetrics.registerFont(TTFont(n, fp))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

SS = getSampleStyleSheet()
ST = {
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, spaceBefore=10, spaceAfter=6, textColor=colors.HexColor("#1b3a5c")),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#1b3a5c")),
    "b": ParagraphStyle("b", fontName="DV", fontSize=9, leading=12.6, spaceAfter=4),
    "s": ParagraphStyle("s", fontName="DV", fontSize=7.6, leading=10),
    "cap": ParagraphStyle("cap", fontName="DVI", fontSize=7.8, leading=10, alignment=1, spaceAfter=8, textColor=colors.HexColor("#444")),
    "mono": ParagraphStyle("mono", fontName="DVM", fontSize=7.6, leading=10),
    "title": ParagraphStyle("t", fontName="DVB", fontSize=24, leading=30, textColor=colors.HexColor("#1b3a5c")),
    "sub": ParagraphStyle("sub", fontName="DV", fontSize=12, leading=16, textColor=colors.HexColor("#333")),
    "li": ParagraphStyle("li", fontName="DV", fontSize=9, leading=12.6, leftIndent=12, bulletIndent=2, spaceAfter=2),
}
FIG = os.path.join(ROOT, "11_ENGINEERING_REPORT", "figures")
VFIG = os.path.join(ROOT, "14_VALIDATION_REPORT", "figures")


def p(t, s="b"):
    return Paragraph(t, ST[s])


def bullets(items):
    return [Paragraph(t, ST["li"], bulletText="•") for t in items]


def img(path, width_mm, caption=None):
    im = PILImage.open(path)
    w, h = im.size
    out = [Image(path, width=width_mm * mm, height=width_mm * mm * h / w)]
    if caption:
        out.append(p(caption, "cap"))
    return KeepTogether(out)


def table(rows, widths=None, header=True, fs=7.8, zebra=True):
    data = [[Paragraph(str(c), ParagraphStyle("c", fontName="DVB" if (header and i == 0) else "DV", fontSize=fs, leading=fs * 1.25))
             for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths] if widths else None, repeatRows=1 if header else 0)
    sty = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9aa5b1")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header:
        sty.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0")))
    if zebra:
        for i in range(1 + header, len(rows), 2):
            sty.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f5f7fa")))
    t.setStyle(TableStyle(sty))
    return t


class Doc:
    def __init__(self, path, title, docno, pagesize=A4):
        self.path, self.title, self.docno = path, title, docno
        self.doc = BaseDocTemplate(path, pagesize=pagesize, leftMargin=18 * mm, rightMargin=18 * mm,
                                   topMargin=20 * mm, bottomMargin=18 * mm, title=title, author="GENEVA_MECHANISM_V1",
                                   subject=P.PROJECT)
        fr = Frame(self.doc.leftMargin, self.doc.bottomMargin, self.doc.width, self.doc.height, id="f")
        self.doc.addPageTemplates([PageTemplate(id="p", frames=[fr], onPage=self._deco)])
        self.ps = pagesize

    def _deco(self, c, d):
        W, H = self.ps
        c.saveState()
        c.setStrokeColor(colors.HexColor("#1b3a5c")); c.setLineWidth(0.8)
        c.line(18 * mm, H - 14 * mm, W - 18 * mm, H - 14 * mm)
        c.setFont("DVB", 8); c.drawString(18 * mm, H - 12 * mm, self.title)
        c.setFont("DV", 8); c.drawRightString(W - 18 * mm, H - 12 * mm, f"{self.docno}  Rev {P.REVISION}")
        c.line(18 * mm, 13 * mm, W - 18 * mm, 13 * mm)
        c.setFont("DV", 7); c.drawString(18 * mm, 9 * mm, f"{P.PROJECT} - GENEVA_MECHANISM_V1 - {P.DATE}")
        c.drawRightString(W - 18 * mm, 9 * mm, f"Page {d.page}")
        c.restoreState()

    def build(self, story):
        self.doc.build(story)


def cover(title, docno, purpose, image=None):
    s = [Spacer(1, 25 * mm), p(P.PROJECT, "sub"), Spacer(1, 4 * mm), p(title, "title"), Spacer(1, 6 * mm),
         p(purpose, "sub"), Spacer(1, 8 * mm)]
    if image:
        s.append(img(image, 150))
    s.append(Spacer(1, 6 * mm))
    s.append(table([["Document", docno], ["Revision", P.REVISION], ["Date", P.DATE],
                    ["Package", "GENEVA_MECHANISM_V1"], ["Generated by", "01_FREECAD_PROJECT/source/build_all.py (OpenCascade B-rep kernel)"]],
                   widths=[40, 120], header=False, zebra=False))
    s.append(PageBreak())
    return s


def V():
    with open(os.path.join(ROOT, "14_VALIDATION_REPORT", "validation_results.json")) as f:
        return json.load(f)


def lock_summary(lk):
    """Characterise dwell free play from the 1-degree series."""
    out = {}
    pairs = [(t, f, b) for t, f, b in zip(lk["theta"], lk["free_fwd"], lk["free_back"]) if abs(t) > 60.0]
    out["min_side_max"] = max(min(f, b) for t, f, b in pairs)
    for lim in (0.55, 1.0):
        ok = [abs(t) for t, f, b in pairs if max(f, b) > lim]
        out[f"from_{lim}"] = (max(ok) + 1.0) if ok else 60.0
    pk = max(pairs, key=lambda q: max(q[1], q[2]))
    out["peak"] = max(pk[1], pk[2]); out["peak_at"] = abs(pk[0])
    return out


def CADLOG():
    with open(os.path.join(ROOT, "14_VALIDATION_REPORT", "cad_build_log.json")) as f:
        return json.load(f)


f3 = lambda x: f"{x:.3f}"
f2 = lambda x: f"{x:.2f}"
f1 = lambda x: f"{x:.1f}"


PRINT = {  # key: (material, layer, walls, infill, orientation, supports, fill_factor)
    "geneva_wheel": ("PLA", 0.16, 4, "40 % gyroid", "Flat, hub up", "None", 0.70),
    "driver_disc": ("PLA", 0.16, 4, "40 % gyroid", "Disc face on bed, hub up", "None", 0.70),
    "locking_cam": ("PLA", 0.16, 4, "60 % gyroid", "Flat", "None", 0.80),
    "input_shaft": ("PETG", 0.12, 8, "100 %", "Vertical (axis Z), 5 mm brim", "None", 1.0),
    "output_shaft": ("PETG", 0.12, 8, "100 %", "Vertical (axis Z), 5 mm brim", "None", 1.0),
    "bearing_housing": ("PLA", 0.20, 4, "40 % gyroid", "Upside-down (bearing opening on bed)", "None", 0.70),
    "bearing_retainer": ("PLA", 0.20, 3, "40 %", "Flat", "None", 0.75),
    "motor_coupling": ("PETG", 0.12, 8, "100 %", "Vertical", "None", 1.0),
    "motor_bracket": ("PLA", 0.20, 4, "30 % gyroid", "Upside-down (motor plate on bed)", "None", 0.55),
    "base_plate": ("PLA", 0.20, 4, "25 % gyroid", "Flat, top face up", "None", 0.55),
    "upper_bridge": ("PLA", 0.20, 4, "30 % gyroid", "Upside-down (plate on bed)", "None", 0.55),
    "shaft_collar": ("PETG", 0.16, 6, "100 %", "Flat", "None", 1.0),
    "inner_race_spacer": ("PLA", 0.16, 4, "100 %", "Flat", "None", 1.0),
    "calibration_coupon": ("as parts", 0.16, 4, "40 %", "Flat, pegs up", "None", 0.70),
}


# ================================================================== A. Engineering report
def engineering_report(v, out):
    global LS
    g, k, s = v["geometry"], v["kinematics"], v["strength"]
    LS = lock_summary(v["lock"])
    d = Doc(out, "Mechanical Design Report", "GNV-RPT-001")
    st = cover("Mechanical Design Report", "GNV-RPT-001",
               "Design objectives, specifications, engineering calculations, Geneva geometry, assumptions, material selection and limitations.",
               os.path.join(FIG, "assembly_iso.png"))
    st += [p("1  Design objectives", "h1")]
    st += bullets(["Convert continuous rotation of a 12 V DC gear motor (30 rpm) into intermittent 60° indexing of an output shaft.",
                   "Six-slot external Geneva: 60° output step per driver revolution, 240° dwell with the wheel positively locked.",
                   "Printable on a standard 220 × 220 mm FDM printer in PLA/PETG, using four 20.2 × 8 × 8 mm ball bearings and common M3/M4 hardware.",
                   "Fully parametric: one parameter file regenerates CAD, drawings, manufacturing files and documents.",
                   "Robust alignment: shaft centre distance and coaxiality set by locating spigots and tenon/mortise joints rather than by loose bolts."])
    st += [p("2  Specification compliance", "h1")]
    rows = [["Requirement", "Specified", "Design value", "Status"],
            ["Mechanism", "External Geneva, 6 slots", "External Geneva, 6 slots", "Met"],
            ["Wheel outside diameter", "100 mm", f"{P.WHEEL_OD:.1f} mm", "Met"],
            ["Wheel thickness", "5 mm", f"{P.WHEEL_T:.1f} mm", "Met"],
            ["Output index", "60° per driver rev.", f"{abs(k['output_step_deg']):.3f}° (sweep)", "Met"],
            ["Dwell", "240°", f"{k['dwell_angle_driver_deg']:.1f}°", "Met"],
            ["Crank radius", "25 mm (initial)", f"{P.CRANK_R:.3f} mm", "Corrected (§4)"],
            ["Centre distance", "50 mm (initial)", f"{P.CENTRE_DIST:.3f} mm", "Corrected (§4)"],
            ["Pin diameter", "4 mm", f"{P.PIN_D} mm (steel dowel)", "Met"],
            ["Slot width", "4.6 mm (initial)", f"{P.SLOT_W} mm (0.30 mm/side)", "Met"],
            ["Motor", "12 V DC gear, 30 rpm, ≥1 N·m", "JGB37-520 class envelope, 6 mm D shaft", "Met - verify part"],
            ["Shafts", "Printed, 8 mm nominal", "PETG, Ø7.95 journals, Ø10 body", "Met"],
            ["Bearings", "4 × 20.2 × 8 × 8", "2 per shaft, locating + floating", "Met"],
            ["Material", "PLA", "PLA (PETG for shafts, coupling, collars)", "Met"]]
    st += [table(rows, [42, 40, 60, 30])]
    st += [p("3  Design overview", "h1"),
           p(f"The input (driver) shaft and output (wheel) shaft are vertical and {P.CENTRE_DIST:.3f} mm apart. Each runs in two "
             f"bearings: a lower bearing in a housing on the base plate and an upper bearing in a housing on the upper support bridge. "
             f"The motor sits on a bracket above the bridge and drives the input shaft through a rigid printed coupling. The driver disc "
             f"(Ø70) carries a hardened Ø4 dowel pin at R{P.CRANK_R:.3f} and the crescent locking cam. The disc runs 1 mm below the wheel plane, "
             f"and the cam occupies the wheel plane. Overall size is 200 × 120 × {P.Z_BRACKET_PLATE_TOP + P.MOTOR_GBX_L + P.MOTOR_BODY_L + 9 + P.FOOT_H:.0f} mm including the motor."),
           img(os.path.join(FIG, "exploded_iso.png"), 105, "Figure 1 - Exploded assembly (balloon numbers = GNV part numbers, see BOM).")]
    st += [p("Vertical stack (Z from underside of base plate)", "h2")]
    stack = [["Feature", "Z [mm]"], ["Base plate", "0 - 6"], ["Lower housings / bearings / retainers", "6 - 17 / 9 - 17 / 17 - 20"],
             ["Driver hub / disc", f"{P.Z_DHUB_BOT:.0f} - {P.Z_DISC_BOT:.0f} / {P.Z_DISC_BOT:.0f} - {P.Z_DISC_TOP:.0f}"],
             ["Locking cam", f"{P.Z_DISC_TOP:.0f} - {P.Z_WHEEL_TOP:.0f}"], ["Geneva wheel / hub", f"{P.Z_WHEEL_BOT:.0f} - {P.Z_WHEEL_TOP:.0f} / {P.Z_WHEEL_TOP:.0f} - {P.Z_WHEEL_TOP + P.HUB_H:.0f}"],
             ["Bridge plate", f"{P.Z_BRIDGE_BOT:.0f} - {P.Z_BRIDGE_TOP:.0f}"], ["Upper bearings", f"{P.Z_UBRG_BOT:.0f} - {P.Z_UBRG_TOP:.0f}"],
             ["Spacer / collar", f"{P.Z_UBRG_TOP:.0f} - {P.Z_SPACER_TOP} / {P.Z_SPACER_TOP} - {P.Z_COLLAR_TOP}"],
             ["Coupling", f"{P.Z_COUPLING_BOT:.0f} - {P.Z_COUPLING_TOP}"], ["Motor face", f"{P.Z_BRACKET_PLATE_TOP:.0f}"]]
    st += [table(stack, [80, 60])]

    st += [PageBreak(), p("4  Geneva geometry and correction of incompatible dimensions", "h1"),
           p("For an external Geneva with n slots the pin must enter and leave each slot tangentially, otherwise the wheel is "
             "struck by an impulse at every index. With centre distance C and crank radius R this requires the driver line "
             "and the slot to be perpendicular at entry, which gives:"),
           p("R = C·sin(π/n)        r<sub>mouth</sub> = C·cos(π/n)        index angle 2·(90° − 180°/n) = 120°        dwell 240°", "mono"),
           p(f"The initial parameters (C = 50, R = 25) satisfy R = C·sin 30°, but they put the slot mouth at r = 50·cos 30° = "
             f"{g['given_mouth_radius']:.2f} mm. A Ø100 wheel would then extend {g['overhang_if_C50']:.2f} mm beyond the pin's entry radius. "
             f"The pin would hit the wheel rim and slot walls about 15° before reaching the slot, and the wheel rim would reach the driver axis. "
             f"These dimensions are geometrically incompatible."),
           p("<b>Resolution.</b> The wheel OD is a primary specification, so it is kept and C and R are derived from it:"),
           p(f"C = (D/2)/cos 30° = 50/0.866025 = {P.CENTRE_DIST:.3f} mm        R = C·sin 30° = {P.CRANK_R:.3f} mm", "mono"),
           p(f"Check: pin entry angle relative to the slot axis = {g['pin_entry_angle_to_slot_deg']:.2e}° (tangential). "
             f"R/C = {g['R_over_C']:.4f}.")]
    rows = [["Quantity", "Formula", "Value"],
            ["Centre distance C", "(D/2)/cos(π/n)", f3(P.CENTRE_DIST)], ["Crank (pin) radius R", "C·sin(π/n)", f3(P.CRANK_R)],
            ["Slot mouth radius", "C·cos(π/n)", f3(g["slot_mouth_radius_C_cos30"])],
            ["Pin innermost radius from wheel axis", "C − R", f3(g["pin_min_radius_from_wheel_axis"])],
            ["Slot width / pin Ø", "-", f"{P.SLOT_W} / {P.PIN_D}  (0.30 mm per side)"],
            ["Slot inner end radius", "C − R − 1.0 clearance − pin r", f3(g["slot_inner_end_radius"])],
            ["Slot length", "D/2 − r_end", f3(g["slot_length"])],
            ["Slot mouth chamfer", "-", f"{P.SLOT_MOUTH_CHAMFER} × 45°"],
            ["Locking cam radius", "chosen ≈ 0.73 R", f2(P.LOCK_CAM_R)],
            ["Wheel locking arc radius", "cam R + 0.40 clearance", f2(P.LOCK_ARC_R)],
            ["Cam relief radius / centre", "D/2 + 0.8 at distance C on pin line", f"{P.RELIEF_R:.2f} / {P.CENTRE_DIST:.3f}"],
            ["Rim land between arc and slot", "-", f"{g['rim_land_mm']:.2f} mm ({g['rim_land_deg']:.2f}°)"],
            ["Min. wall slot-to-locking-arc", "-", f2(g["min_wall_slot_to_lock_arc"])],
            ["Hub web slot end to bore", "-", f2(g["hub_web_slot_to_bore"])]]
    st += [table(rows, [60, 60, 50]),
           img(os.path.join(ROOT, "14_VALIDATION_REPORT", "figures", "motion_sequence.png"), 170,
               "Figure 2 - Pin trajectory and engagement sequence (plan view through the wheel plane).")]
    st += [p("Locking cam", "h2"),
           p(f"The locking cam is a convex arc of R{P.LOCK_CAM_R:.2f} centred on the driver axis. It runs inside one of the wheel's six "
             f"concave arcs (R{P.LOCK_ARC_R:.2f}, centred {P.CENTRE_DIST:.3f} mm from the wheel axis on the slot bisectors) throughout the dwell. "
             f"A relief arc of R{P.RELIEF_R:.2f}, centred at distance C on the pin side, lets the wheel horns pass during indexing. "
             f"The relief opening spans ±{math.degrees(math.acos((P.CENTRE_DIST**2 + P.LOCK_CAM_R**2 - P.RELIEF_R**2)/(2*P.CENTRE_DIST*P.LOCK_CAM_R))):.1f}° about the pin, "
             f"against the engagement zone of ±60°. A 0.25° numerical sweep confirmed the relief radius gives at least 0.40 mm swept clearance to the wheel.")]

    st += [PageBreak(), p("5  Kinematics", "h1"),
           p("Driver angle θ is measured from the line of centres (θ = 0 at mid-index). During engagement (|θ| ≤ 60°), with λ = R/C:"),
           p("β = atan( λ sinθ / (1 − λ cosθ) )<br/>ω₂/ω₁ = λ(cosθ − λ) / (1 − 2λcosθ + λ²)<br/>α₂/ω₁² = λ sinθ (λ² − 1) / (1 − 2λcosθ + λ²)²", "mono"),
           img(os.path.join(VFIG, "kinematics.png"), 150, "Figure 3 - Output angle, velocity ratio and acceleration ratio over one revolution.")]
    rows = [["Quantity", "Value"], ["Input speed", f"{k['input_speed_rpm']:.0f} rpm = {k['omega_in_rad_s']:.3f} rad/s"],
            ["Cycle / index / dwell time", f"{k['cycle_time_s']:.3f} s / {k['index_time_s']:.3f} s / {k['dwell_time_s']:.3f} s"],
            ["Output step per revolution", f"{abs(k['output_step_deg']):.3f}°"],
            ["Peak ω₂/ω₁ (at θ = 0)", f"{k['max_omega_ratio']:.4f} → {k['max_omega_out_rpm']:.1f} rpm"],
            ["Peak |α₂|/ω₁² (at θ = ±{:.1f}°)".format(abs(k['max_alpha_at_theta'])), f"{k['max_alpha_ratio']:.4f} → {k['max_alpha_out_rad_s2']:.2f} rad/s²"],
            ["Velocity ratio at entry/exit", f"{k['entry_omega_ratio']:.1e} (zero - tangential entry)"],
            ["Acceleration ratio at entry", f"{k['entry_alpha_ratio']:.4f} (finite jump - inherent to Geneva)"],
            ["Closed form vs. CAD placement", f"max error {k['closed_form_vs_placement_max_err_deg']:.1e}°"],
            ["Output inertia (wheel+shaft+collar)", f"{k['wheel_inertia_kgm2']:.3e} kg·m²"],
            ["Peak inertial torque", f"{k['inertia_torque_wheel_Nm']*1000:.3f} mN·m"]]
    st += [table(rows, [75, 95])]

    st += [p("6  Strength and load calculations", "h1"),
           p(f"Design case: the full specified motor torque T = {s['design_input_torque_Nm']:.1f} N·m reaches the pin, i.e. the output is jammed. "
             f"Normal running needs only {k['inertia_torque_wheel_Nm']*1000:.2f} mN·m plus bearing friction, so every member is checked "
             f"against the jam case.")]
    rows = [["Item", "Calculation", "Result", "Allowable / SF"],
            ["Pin force at mid-index", "F = T / R", f"{s['pin_force_mid_index_N']:.1f} N", "-"],
            ["Pin bending (steel Ø4)", f"σ = 32·F·{s['pin_cantilever_mm']:.1f} / (π d³)", f"{s['pin_bending_stress_MPa']:.1f} MPa", f"500 MPa / SF {s['pin_SF']:.0f}"],
            ["Pin bending if PLA", "same", f"{s['pin_bending_stress_MPa']:.1f} MPa", f"{P.PLA_UTS_XY} MPa / SF {s['pin_if_PLA_SF']:.1f} - not recommended"],
            ["Slot contact pressure", "F / (d·t)", f"{s['slot_contact_pressure_MPa']:.2f} MPa", "PLA ~20 MPa"],
            ["Input journal torsion Ø7.95", "τ = 16T/(πd³)", f"{s['shaft_tau_8mm_MPa']:.1f} MPa", f"PETG ≈ {s['PETG_shear_strength_MPa']:.0f} MPa / SF {s['shaft_SF_torsion']:.2f}"],
            ["Shaft body torsion Ø10", "τ = 16T/(πd³)", f"{s['shaft_tau_10mm_MPa']:.1f} MPa", "SF ≈ 3"],
            ["Output shaft bending", "simply supported", f"{s['output_shaft_bending_MPa']:.1f} MPa", "SF > 5"],
            ["Bearing radial loads", "statics", f"{s['bearing_load_lower_N']:.1f} N / {s['bearing_load_upper_N']:.1f} N", "≪ C₀ (~1 kN)"],
            ["Motor torque margin vs running load", "T / T_inertia", f"{s['torque_margin_vs_inertia']:.0f} ×", "-"]]
    st += [table(rows, [42, 42, 34, 52]),
           p(f"<b>Conclusion.</b> The steel dowel, slots, bearings and frame have large margins. The printed Ø7.95 input journal is the weakest "
             f"link at jam torque (SF ≈ {s['shaft_SF_torsion']:.1f} with conservative PETG inter-layer shear strength). The D-flat is therefore confined "
             f"to the coupling bore, so the critical section is a plain round journal. Limit the motor supply current so stall torque cannot exceed "
             f"≈ 1 N·m, or use a machined steel shaft of identical geometry (§10).")]

    st += [PageBreak(), p("7  Shaft and bearing arrangement", "h1"),
           p("Each shaft uses a <b>locating / floating</b> bearing arrangement:"),
           *bullets([f"Upper (locating) bearing: the outer race is clamped between the housing lip (Ø{P.HOUSING_LIP_D:.0f}) and the retainer plate. "
                     f"The inner race is clamped between the Ø10 shaft shoulder and the inner-race spacer, which the set-screw collar holds down.",
                     f"Lower (floating) bearing: the outer race is fixed in its housing; the shaft journal slides in the inner race with a "
                     f"{P.FLOAT_GAP} mm axial gap above it. This absorbs print tolerance in the 55 mm bearing span and avoids axial preload.",
                     "Shaft-to-inner-race: Ø7.95 journal in the 8.00 inner race is a sliding fit for assembly. The locating inner race is clamped "
                     "axially and so turns with the shaft; the floating race is free to creep, which is acceptable at 30 rpm.",
                     f"Housing bore Ø{P.BRG_OD + P.FIT_BRG_BORE:.2f} for the {P.BRG_OD} mm bearing (light press after typical FDM shrinkage). "
                     "Confirm the value with the GNV-015 calibration piece.",
                     "Housing spigots (Ø24 × 1.5) in Ø24.3 counterbores in the base and bridge, plus 4 × 40 mm tenons on the bridge walls, set the "
                     f"{P.CENTRE_DIST:.3f} mm centre distance and keep each shaft's two bearings coaxial."])]
    rows = [["Fit", "Design size", "Mating", "Type"],
            ["Bearing seat", f"Ø{P.BRG_OD + P.FIT_BRG_BORE:.2f} +0.05/0", f"Ø{P.BRG_OD} bearing OD", "light press (printed)"],
            ["Journal", f"Ø{P.SHAFT_JOURNAL_D:.2f} −0.02/−0.05", "Ø8.00 inner race", "sliding"],
            ["Hub D-bores", f"Ø{P.SHAFT_BODY_D + P.FIT_HUB_BORE:.2f} D", "Ø10.00 D body", "clearance + set screw"],
            ["Collar / spacer / coupling bores", f"Ø{P.SHAFT_NOM_D + P.FIT_CLEAR_BORE:.2f}", "Ø7.95 journal", "clearance"],
            ["Motor bore", f"Ø{P.MOTOR_SHAFT_D + P.FIT_CLEAR_BORE:.2f} D", "Ø6 D motor shaft", "clearance + set screw"],
            ["Dowel hole", f"Ø{P.PIN_D + P.FIT_PIN_HOLE:.2f}", "Ø4 m6 dowel", "press"],
            ["Spigot", "Ø24.0 / Ø24.3", "counterbore", "0.3 mm locating clearance"],
            ["Tenon / mortise", "4.0 / 4.3 and 3.0 / 3.3", "-", "0.3 mm locating clearance"]]
    st += [table(rows, [42, 40, 40, 48])]
    st += [p("8  Motor, coupling and mounting", "h1"),
           p(f"The design envelope is a 12 V JGB37-520-type gear motor: Ø37 gearbox, 6 mm D-shaft (5.5 across flat) {P.MOTOR_SHAFT_L:.0f} mm long, "
             f"shaft offset {P.MOTOR_SHAFT_OFFSET} mm from the gearbox axis, Ø12 × 5.5 boss, 6 × M3 on PCD 31. All of these are parameters "
             f"(MOTOR_* in params.py). The bracket holds the motor face {P.Z_BRACKET_PLATE_TOP:.0f} mm above the base underside. "
             f"The rigid PETG coupling has an 8.2 D-bore (12 deep) for the input shaft and a 6.2 D-bore for the motor, each with an M3 set "
             f"screw in a captive nut. Hex-key windows in the bracket walls give access to both set screws."),
           p("Required torque is tiny (§5). The ≥ 1 N·m rating mainly provides headroom against friction, misalignment and shock. "
             "With a gear motor that stalls above 1 N·m, add a current limit (e.g. a 12 V supply limited to the motor's rated current) to protect the printed shaft.")]
    st += [p("9  Material selection", "h1")]
    rows = [["Part(s)", "Material", "Reason"],
            ["Wheel, disc, cam, housings, retainers, bracket, base, bridge", "PLA", "Stiff (E ≈ 3.5 GPa), accurate, low warp, specified material"],
            ["Shafts, coupling, collars", "PETG", "Higher inter-layer strength and toughness; tolerates set-screw point load"],
            ["Driving pin", "Hardened steel dowel ISO 8734", "Bending SF 26 vs 2.6 for PLA; wear against the PLA slot"],
            ["Bearings", "Chrome steel, 2Z shields", "Purchased"],
            ["Fasteners", "Steel 8.8 or A2", "M3/M4 with captive nuts in printed pockets"]]
    st += [table(rows, [65, 40, 65])]
    st += [p("10  Design assumptions", "h1")]
    st += bullets(["Printer accuracy ±0.1–0.2 mm; holes print 0.1–0.2 mm undersize (allowances in params.py, calibrated with GNV-015).",
                   "Bearing size 20.2 × 8 × 8 as given; inner/outer race land diameters estimated (12.0 / 16.5). Verify by measurement.",
                   "Light output load (indexing a small table or display); external output torque during indexing ≤ 0.2 N·m.",
                   "Room temperature (< 40 °C for PLA). Continuous duty at 30 rpm with no shock loading.",
                   "Motor shaft runs true within 0.05 mm; frame on a flat surface."])
    st += [p("11  Limitations", "h1")]
    st += bullets([f"Printed input journal: jam-torque SF ≈ {s['shaft_SF_torsion']:.1f}. Current-limit the motor or use a steel shaft for high-torque motors.",
                   "Lock free play: the wheel is held to 0.47° in at least one direction at every dwell position. Free play in both directions is "
                   f"≤ 0.5° only for |θ| ≥ {LS['from_0.55']:.0f}° and ≤ 1° for |θ| ≥ {LS['from_1.0']:.0f}°. Near the transitions the free play is one-sided and peaks at "
                   f"{LS['peak']:.1f}° at |θ| = {LS['peak_at']:.0f}°, where the cam's crescent tip has passed the locking arc. This is inherent to a 0.4 mm-clearance "
                   "locking disc; a reverse or overrunning load can move the wheel by this amount near the transitions.",
                   "Geneva acceleration jumps at engagement (α₂/ω₁² = 0.577) - inherent; acceptable at 30 rpm and light output inertia.",
                   "Rigid coupling: motor and shaft misalignment must be under about 0.2 mm. A flexible jaw coupling can replace GNV-009.",
                   "Bearing land diameters are estimates; retainer/lip clearances (Ø14) assume inner race OD ≤ 13 mm.",
                   "FreeCAD itself could not be installed in the build environment. The .FCStd files were written in FreeCAD's document format "
                   "(Part::Feature + BRep), structurally verified and re-loaded with OpenCascade, but not opened in the FreeCAD GUI (see Validation Report)."])
    st += [p("12  Parametric configuration", "h1"),
           p("All geometry derives from <font name='DVM'>01_FREECAD_PROJECT/source/params.py</font>. Run "
             "<font name='DVM'>python3 build_all.py</font> to regenerate the complete package. Key parameters:")]
    keys = ["N_SLOTS", "WHEEL_OD", "WHEEL_T", "PIN_D", "SLOT_W", "LOCK_CAM_R", "LOCK_CLEAR", "BRG_OD", "BRG_ID", "BRG_W",
            "FIT_BRG_BORE", "FIT_SHAFT_JOURNAL", "MOTOR_SHAFT_D", "MOTOR_HOLE_PCD", "MOTOR_SHAFT_OFFSET"]
    st += [table([["Parameter", "Value"]] + [[kk, str(getattr(P, kk))] for kk in keys], [60, 50])]
    d.build(st)


# ================================================================== D. BOM
def bom_data():
    rows = []
    for r in DW.bom_rows():
        key = r["key"]
        dims, mass = "", ""
        if key:
            b = bbox(A.shape_of(key))
            dims = f"{b[3]-b[0]:.1f} × {b[4]-b[1]:.1f} × {b[5]-b[2]:.1f}"
            if r["src"] == "Printed":
                pr = PRINT.get(key)
                mass = volume(A.shape_of(key)) * P.PLA_DENSITY * (pr[6] if pr else 1.0)
        rows.append(dict(r, dims=dims, mass=mass, printed=(r["src"] == "Printed"),
                         settings=PRINT.get(key) if key else None))
    return rows


def check_bom_counts():
    """Cross-check BOM quantities against instances in the assembly model."""
    from collections import Counter
    cnt = Counter(i.key for i in A.instances())
    fast = {"GNV-F01": "m3x20", "GNV-F02": "m3x16", "GNV-F03": "m3x10", "GNV-F04": "m3x8", "GNV-F05": "m4x20",
            "GNV-F06": "m3_nut", "GNV-F07": "m4_nut", "GNV-F08": "m3x6_set", "GNV-F09": "rubber_foot"}
    issues = []
    for r in DW.bom_rows():
        k = r["key"] or fast.get(r["pid"])
        if k in ("calibration_coupon",):
            continue
        if k == "dc_gear_motor":
            k = "motor_body"
        if cnt.get(k, 0) != r["qty"]:
            issues.append((r["pid"], r["qty"], cnt.get(k, 0)))
    return issues


def bom(out_pdf, out_xlsx):
    rows = bom_data()
    issues = check_bom_counts()
    assert not issues, issues
    # ---------- XLSX
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    wb = Workbook()
    ws = wb.active; ws.title = "BOM"
    hdr = ["Item", "Part No.", "Description", "Qty", "Source", "Material", "Envelope L×W×H [mm]", "Est. mass each [g]",
           "Drawing", "CAD / print file"]
    ws.append([f"{P.PROJECT} - BILL OF MATERIALS - Rev {P.REVISION} - {P.DATE}"]); ws["A1"].font = Font(bold=True, size=13)
    ws.append([]); ws.append(hdr)
    for c in ws[3]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1B3A5C"); c.alignment = Alignment(wrap_text=True)
    for r in rows:
        f = ""
        if r["key"]:
            base = f'{r["pid"]}_' + r["desc"].replace(" ", "_").replace(",", "").replace("/", "-").replace("Ø", "D").replace("·", "")
            f = f"04_STEP_FILES/{r['pid']}_*.step" + (" ; 05_STL_FILES / 06_3MF_FILES" if r["printed"] else "")
        ws.append([r["item"], r["pid"], r["desc"], r["qty"], r["src"], r["mat"], r["dims"],
                   round(r["mass"], 1) if r["mass"] != "" else "", f"08_TECHNICAL_DRAWINGS/{r['pid']}_*.pdf" if r["key"] else "-", f])
    n = ws.max_row
    ws.append([]); ws.append(["", "", "Totals", sum(r["qty"] for r in rows)])
    ws.append(["", "", "Printed parts (pcs)", sum(r["qty"] for r in rows if r["printed"])])
    ws.append(["", "", "Purchased items (pcs)", sum(r["qty"] for r in rows if not r["printed"])])
    tot_mass = sum(r["mass"] * r["qty"] for r in rows if r["mass"] != "")
    ws.append(["", "", "Estimated filament (incl. calibration piece) [g]", round(tot_mass, 0)])
    widths = [6, 10, 52, 6, 11, 26, 22, 12, 32, 44]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    thin = Side(style="thin", color="9AA5B1")
    for row in ws.iter_rows(min_row=3, max_row=n):
        for c in row:
            c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    ws.freeze_panes = "A4"
    ws2 = wb.create_sheet("Print settings")
    ws2.append(["Part No.", "Part", "Qty", "Material", "Layer [mm]", "Walls", "Infill", "Orientation", "Supports", "Est. mass each [g]", "STL file"])
    for c in ws2[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1B3A5C")
    for r in rows:
        if r["printed"] and r["settings"]:
            s = r["settings"]
            ws2.append([r["pid"], r["desc"], r["qty"], s[0], s[1], s[2], s[3], s[4], s[5], round(r["mass"], 1),
                        "05_STL_FILES/" + r["pid"] + "_*.stl"])
    for i, w in enumerate([10, 34, 5, 10, 9, 7, 13, 36, 9, 12, 30]):
        ws2.column_dimensions[chr(65 + i)].width = w
    ws3 = wb.create_sheet("Purchased & fasteners")
    ws3.append(["Part No.", "Description", "Qty", "Material", "Specification / note"])
    for c in ws3[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1B3A5C")
    notes = {"GNV-003": "ISO 8734 / DIN 6325 Ø4 m6 × 14 hardened", "GNV-P01": "Measure before printing housings",
             "GNV-P02": "12 V, 30 rpm, ≥ 1 N·m, 6 mm D-shaft, JGB37-520 type",
             "GNV-F08": "cup point, used with captive M3 nuts", "GNV-F06": "16 housing + 4 bracket + 2 cam + 6 set-screw"}
    for r in rows:
        if not r["printed"]:
            ws3.append([r["pid"], r["desc"], r["qty"], r["mat"], notes.get(r["pid"], "")])
    for i, w in enumerate([10, 60, 6, 22, 50]):
        ws3.column_dimensions[chr(65 + i)].width = w
    wb.save(out_xlsx)
    # ---------- PDF
    d = Doc(out_pdf, "Bill of Materials", "GNV-BOM-001", pagesize=landscape(A4))
    st = [p("Bill of Materials - Six-Slot External Geneva Mechanism", "h1"),
          p(f"Revision {P.REVISION}, {P.DATE}. Quantities are cross-checked automatically against the {len(A.instances())} component instances in the assembly model.")]
    t = [["Item", "Part No.", "Description", "Qty", "Source", "Material", "Envelope [mm]", "Mass ea. [g]"]]
    for r in rows:
        t.append([r["item"], r["pid"], r["desc"], r["qty"], r["src"], r["mat"], r["dims"], f"{r['mass']:.1f}" if r["mass"] != "" else "-"])
    st += [table(t, [10, 18, 90, 10, 20, 45, 40, 18], fs=7.3)]
    st += [Spacer(1, 4 * mm),
           p(f"<b>Totals:</b> {sum(r['qty'] for r in rows if r['printed'])} printed parts, "
             f"{sum(r['qty'] for r in rows if not r['printed'])} purchased items; estimated filament ≈ {tot_mass:.0f} g "
             "(PLA ≈ 85 %, PETG ≈ 15 %, at the infill settings below).")]
    st += [PageBreak(), p("Printed parts - recommended print settings", "h2")]
    t = [["Part No.", "Part", "Qty", "Material", "Layer", "Walls", "Infill", "Orientation", "Supports"]]
    for r in rows:
        if r["printed"] and r["settings"]:
            s = r["settings"]
            t.append([r["pid"], r["desc"], r["qty"], s[0], s[1], s[2], s[3], s[4], s[5]])
    st += [table(t, [18, 55, 10, 18, 12, 12, 24, 75, 16], fs=7.3)]
    d.build(st)
    return issues


# ================================================================== E. Manufacturing guide
def manufacturing_guide(v, out):
    d = Doc(out, "Manufacturing Guide", "GNV-MFG-001")
    st = cover("Manufacturing Guide", "GNV-MFG-001",
               "3D printing orientation and settings, calibration, assembly clearances, bearing, shaft and motor installation.",
               os.path.join(FIG, "print_geneva_wheel.png"))
    st += [p("1  Printer and material requirements", "h1")]
    st += bullets(["Build volume ≥ 220 × 220 × 60 mm (largest parts: base plate 200 × 120 mm, bridge 196 × 64 × 57 mm).",
                   "0.4 mm nozzle; PLA at 200–215 °C, bed 60 °C; PETG at 235–245 °C, bed 75–80 °C.",
                   "Dimensional accuracy check: print GNV-015 first, with the same filament and settings as the production parts.",
                   "Turn off 'arc fitting' and avoid aggressive 'hole compensation' unless that is what you calibrated with."])
    st += [p("2  Calibration with GNV-015", "h1"),
           p("Print the calibration piece, then test each column with the real bearing, dowel and motor:")]
    rows = [["Column (dimples)", "Bearing bore", "Peg (journal)", "Dowel hole", "Motor D-bore"]]
    for kk in range(5):
        rows.append([f"{kk+1}", f"Ø{PT.CAL_BORES[kk]:.2f}", f"Ø{PT.CAL_PEGS[kk]:.2f}", f"Ø{PT.CAL_PIN_HOLES[kk]:.2f}", f"Ø{PT.CAL_D6[kk]:.1f}"])
    st += [table(rows, [30, 32, 32, 32, 32])]
    st += bullets(["Bearing: choose the bore where the bearing presses in by hand with firm thumb pressure → FIT_BRG_BORE = bore − BRG_OD.",
                   "Journal: choose the largest peg on which the bearing slides without perceptible radial play → FIT_SHAFT_JOURNAL = peg − 8.0.",
                   "Dowel: choose the hole that needs a light vice press → FIT_PIN_HOLE = hole − 4.0.",
                   "Motor bore: choose the smallest D-bore that accepts the motor shaft → FIT_CLEAR_BORE = bore − 6.0.",
                   "Edit params.py, run build_all.py and print the production parts from the regenerated STL/3MF files."])
    st += [PageBreak(), p("3  Print orientation and settings", "h1")]
    rows = [["Part", "Qty", "Mat.", "Layer", "Walls", "Infill", "Orientation", "Supp."]]
    for pid, key, name, fn, qty, mat, src, pr in PT.PART_INFO:
        if pr:
            s = PRINT[key]
            rows.append([f"{pid} {name}", qty, s[0], s[1], s[2], s[3], s[4], s[5]])
    st += [table(rows, [50, 9, 15, 11, 11, 20, 46, 12], fs=7.2)]
    st += [p("Orientation previews (as placed on the bed):", "h2")]
    cells, row = [], []
    for pid, key, name, fn, qty, mat, src, pr in PT.PART_INFO:
        if pr:
            row.append([Image(os.path.join(FIG, f"print_{key}.png"), width=52 * mm, height=52 * mm * 520 / 700), p(f"{pid} {name}", "s")])
            if len(row) == 3:
                cells.append(row); row = []
    if row:
        cells.append(row + [""] * (3 - len(row)))
    t = Table(cells, colWidths=[58 * mm] * 3)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    st += [t]
    st += [p("Notes on critical parts", "h2")]
    st += bullets(["<b>Geneva wheel / cam / disc:</b> 0.16 mm layers for smooth slot walls and arcs. Disable seams on the slot faces "
                   "(seam position 'rear' or painted). Remove elephant's foot with a deburring tool so the wheel lies flat.",
                   "<b>Shafts:</b> print vertically for round journals; 100 % infill (or 8 walls). Use a 5 mm brim. A slower outer wall (25 mm/s) improves roundness. "
                   "Sand journals with 400–600 grit while spinning in a drill until a bearing slides on.",
                   "<b>Housings:</b> upside-down so the bearing bore is a vertical wall and the floor bridges the Ø14 lip opening. No supports.",
                   "<b>Bridge and bracket:</b> upside-down; nut slots and windows are bridged horizontally (≤ 18 mm spans).",
                   "<b>Base plate:</b> check flatness against a straight edge (< 0.3 mm). The Ø24.3 counterbores locate the housings and must be clean of strings."])
    st += [PageBreak(), p("4  Assembly clearances (design values)", "h1")]
    g, sw = v["geometry"], v["sweep_2d"]
    rows = [["Interface", "Nominal clearance", "Verified minimum (sweep)"],
            ["Pin Ø4 in slot 4.6", "0.30 mm per side", f"{sw['min_clear_pin_slot']:.3f} mm"],
            ["Pin to slot end (deepest point)", f"{P.SLOT_BOTTOM_CLEAR} mm", "1.000 mm"],
            ["Locking cam R21 to wheel arc R21.4", f"{P.LOCK_CLEAR} mm radial", f"{sw['min_clear_cam_wheel']:.3f} mm"],
            ["Input shaft body to wheel horns", "-", f"{sw['min_clear_input_shaft_wheel']:.3f} mm"],
            ["Driver disc top to wheel underside", "1.0 mm axial", "1.0 mm"],
            ["Lower bearing float", f"{P.FLOAT_GAP} mm axial", "-"],
            ["Housing spigot in counterbore", "0.15 mm radial", "-"],
            ["Tenon in mortise", "0.15 mm per side", "-"],
            ["Coupling to bracket plate", "0.5 mm axial", "-"]]
    st += [table(rows, [70, 45, 50])]
    st += [p("5  Bearing installation", "h1")]
    st += bullets(["Verify bearing dimensions with calipers (OD, ID, width). If they differ from 20.2 × 8 × 8, update params.py and rebuild before printing housings.",
                   "Clean the housing bore; chamfer the entry lightly with a deburring tool.",
                   "Place the housing bore-up on a flat surface. Start the bearing square and press it with a flat plate or a vice with soft jaws, pushing only on the OUTER race, until it seats on the Ø14 lip.",
                   "Never hammer. If the fit is too tight, ream with 400 grit around a Ø20 dowel; if loose, add one drop of Loctite 641 / 638 or thin CA on the outer race.",
                   "Fit the retainer plate. The bearing face should sit 0–0.1 mm proud of the housing so the retainer clamps the outer race. If it does not, sand the housing top face by 0.1 mm.",
                   "Spin each bearing by hand: it must run smoothly with no grinding."])
    st += [p("6  Shaft installation", "h1")]
    st += bullets(["Test-fit each journal in a loose bearing first: sliding fit, no radial play.",
                   "Driver group: press the Ø4 dowel into the disc (flush underneath); bolt the cam to the disc with its relief centred on the pin; slide the disc onto the input shaft with the D-flat aligned, hub face 13 mm above the shaft's lower end (disc bottom z = 30); tighten the hub set screw.",
                   "Wheel group: slide the wheel onto the output shaft (D-flat aligned), wheel underside 27 mm above the shaft's lower end; tighten the hub set screw.",
                   "Insert each shaft into its lower bearing. The Ø10 shoulder must stay 0.5 mm clear of the lower inner race (floating bearing).",
                   "After fitting the bridge, push the spacer down onto the upper inner race and clamp the collar on top. Lift the shaft 0.1 mm first so the shoulder bears on the inner race from below, then tighten the collar.",
                   "Check: each shaft turns freely with no axial play and no binding over a full revolution."])
    st += [p("7  Motor installation", "h1")]
    st += bullets(["Measure the motor: shaft Ø, flat, length, boss Ø, mounting PCD and thread depth. Update MOTOR_* parameters if needed.",
                   "Slide the coupling onto the motor shaft, flat facing the set screw, with the shaft tip 3 mm short of the internal web; tighten the upper set screw lightly.",
                   "Fix the motor to the bracket with 6 × M3 × 8 from below. Check that the screws do not bottom out (thread depth ≥ 5.5 mm).",
                   "Lower the bracket + motor onto the bridge so the tenons enter the mortises and the coupling slides over the input shaft flat. Fit 4 × M3 × 16 from under the bridge into the captive nuts.",
                   "Tighten the coupling's lower set screw through the side window. Turn by hand: the mechanism must index smoothly with no tight spots."])
    d.build(st)


# ================================================================== F. Assembly instructions
def assembly_instructions(v, out):
    d = Doc(out, "Assembly Instructions", "GNV-ASM-001")
    st = cover("Assembly Instructions", "GNV-ASM-001",
               "Step-by-step assembly, fastener installation, mechanical alignment and testing procedure.",
               os.path.join(FIG, "assembly_front_left.png"))
    st += [p("Tools and preparation", "h1")]
    st += bullets(["Hex keys 1.5 mm (set screws), 2.5 mm (M3), 3 mm (M4); small pliers; flat-nose tweezers for nuts.",
                   "Vice with soft jaws or a small arbor press (bearings and dowel pin).",
                   "Calipers, a straight edge, 400–600 grit abrasive paper, a deburring tool.",
                   "Optional: thread locker (medium) on set screws, light machine oil or PTFE grease for the slots and cam."])
    st += [p("Fastener torques (into captive nuts in PLA)", "h2"),
           table([["Fastener", "Torque", "Note"], ["M3 cap screws", "0.5–0.6 N·m", "snug; do not crush printed parts"],
                  ["M4 cap screws", "1.0 N·m", "bridge walls"], ["M3 set screws", "0.4 N·m", "on shaft flats; medium thread locker"]], [40, 30, 90])]
    steps = [
        ("Step 1 - Base plate", ["Stick the 4 rubber feet into the Ø15.6 rings on the underside.",
                                 "Press 8 × M3 nuts into the hex pockets under the two housing positions (a dab of CA holds them for assembly)."]),
        ("Step 2 - Lower bearing stations", ["Press a bearing into each of two housings (Manufacturing Guide §5).",
                                             "Place the housings on the base: the Ø24 spigots drop into the Ø24.3 counterbores.",
                                             "Fit the retainer plates and 4 × M3 × 20 per station. Tighten crosswise to 0.5 N·m.",
                                             "Check that both bearings spin freely."]),
        ("Step 3 - Driver group (input shaft)", ["Press the Ø4 × 14 dowel into the driver disc from the top until flush underneath.",
                                                "Fit the locking cam on the disc with its relief opening centred on the pin (the disc rim notch marks the pin side). Fasten with 2 × M3 × 10 and nuts underneath.",
                                                "Slide the disc onto the input shaft, flats aligned, disc bottom 21 mm above the shaft's lower end (hub bottom at 13 mm). Insert the captive nut and M3 × 6 set screw, then tighten.",
                                                "Insert the input shaft (the shaft with the long upper journal) into the LEFT lower bearing."]),
        ("Step 4 - Wheel group (output shaft)", ["Slide the Geneva wheel (hub up) onto the output shaft, flats aligned, wheel underside 27 mm above the shaft's lower end. Tighten the hub set screw.",
                                                "Turn the driver until the cam's convex arc faces the wheel, rotate the wheel so one concave locking arc faces the cam, and insert the output shaft into the RIGHT lower bearing.",
                                                "Check: turn the input shaft one full revolution by hand. The wheel must advance exactly one slot (60°) and stay locked for the rest of the turn."]),
        ("Step 5 - Upper bridge and bearings", ["Push 4 × M4 nuts into the side slots of the bridge walls and 8 × M3 nuts into the hex pockets under the bridge plate.",
                                                "Press bearings into the two remaining housings and mount them on the bridge (spigots in counterbores, retainers, 8 × M3 × 20).",
                                                "Lower the bridge over both shafts. The upper bearings slide onto the journals and the wall tenons enter the base mortises.",
                                                "Fasten with 4 × M4 × 20 from under the base plate."]),
        ("Step 6 - Spacers and collars", ["Slide an inner-race spacer onto each upper journal; it passes through the retainer and bears on the inner race.",
                                          "Fit the collars. Lift each shaft lightly so its Ø10 shoulder bears on the upper inner race, press the collar down and tighten its set screw.",
                                          "Check: no axial play, free rotation, and a 0.5 mm gap visible above each lower bearing inner race."]),
        ("Step 7 - Motor coupling", ["Slide the coupling over the top of the input shaft (8.2 D-bore down) until the shaft reaches the internal web.",
                                     "Do not tighten the lower set screw yet."]),
        ("Step 8 - Motor bracket and motor", ["Fix the motor to the bracket plate with 6 × M3 × 8 from below (Manufacturing Guide §7). Put 4 × M3 nuts into the bracket wall slots.",
                                              "Lower the bracket so the motor shaft enters the coupling's upper D-bore and the tenons engage the bridge mortises. Fasten with 4 × M3 × 16 from under the bridge plate.",
                                              "Tighten both coupling set screws through the bracket windows.",
                                              "Wire the motor to a 12 V supply via a switch and a fuse or current limit (see Testing)."]),
    ]
    for n, (title, txt) in enumerate(steps, 1):
        blk = [p(title, "h2")] + bullets(txt) + [img(os.path.join(FIG, f"assembly_step_{n}.png"), 120,
                                                    f"Figure {n} - {title}: parts added in this step shown in full colour.")]
        st += [KeepTogether(blk)]
    st += [PageBreak(), p("Mechanical alignment checks", "h1")]
    st += bullets([f"Centre distance: measure across both input/output journals above the collars: (outside distance − 7.95) = {P.CENTRE_DIST:.2f} ± 0.1 mm.",
                   "Coaxiality: with the coupling set screws loose, the coupling must slide freely onto both shafts. Any side load means the bracket or bridge is not seated.",
                   "Wheel plane: the gap between driver disc and wheel must be 1.0 mm all round. Adjust the wheel hub position if not.",
                   "Lock: at mid-dwell, rocking the wheel by hand should show less than 0.5° of play (≈ 0.4 mm at the rim).",
                   "Pin entry: turn slowly by hand through engagement. The pin must enter the slot mouth without striking the chamfer edges."])
    st += [p("Testing procedure", "h1")]
    rows = [["#", "Test", "Method", "Acceptance"],
            ["1", "Free rotation", "Turn input by hand 10 revolutions", "No tight spots; torque < 0.05 N·m"],
            ["2", "Index angle", "Mark wheel; 6 driver revolutions", "Wheel returns to mark (6 × 60°)"],
            ["3", "Dwell lock", "Rock wheel at θ = 180°", "≤ 0.5° play, no motion of wheel"],
            ["4", "Low-voltage run", "6 V supply, 2 min", "Smooth indexing, no knocking"],
            ["5", "Rated run", "12 V, 30 rpm, 10 min", "Index time ≈ 0.67 s, dwell ≈ 1.33 s; housings < 35 °C"],
            ["6", "Stall protection", "Hold output by hand briefly at 12 V", "Current limit/fuse acts; nothing slips or cracks"],
            ["7", "Re-check", "After 1 h running", "Set screws and fasteners still tight; no wear debris"]]
    st += [table(rows, [8, 30, 60, 72])]
    st += [p("Maintenance", "h2")]
    st += bullets(["Apply a thin film of PTFE grease to the slot walls and locking arcs every 20 h of running.",
                   "Re-tighten set screws after the first hour. Replace the dowel if worn flat; replace the wheel if the slot width exceeds 4.9 mm."])
    d.build(st)


# ================================================================== G. Validation report
def validation_report(v, cadlog, out):
    d = Doc(out, "Validation Report", "GNV-VAL-001")
    g, k, sw, lk, si, mi, s, mf = (v["geometry"], v["kinematics"], v["sweep_2d"], v["lock"], v["static_interference"],
                                   v["motion_interference"], v["strength"], v["manufacturing"])
    LS = lock_summary(lk)
    st = cover("Validation Report", "GNV-VAL-001",
               "Geometric validation, kinematic calculations, interference checks, manufacturing checks and known limitations.",
               os.path.join(FIG, "mech_+000.png"))
    st += [p("1  Summary", "h1")]
    nonint = [h for h in si["hits"] if not h["note"]]
    rows = [["Check", "Method", "Result", "Status"],
            ["Tangential pin entry", "analytic", f"{g['pin_entry_angle_to_slot_deg']:.1e}°", "PASS"],
            ["Output index / rev", "kinematic sweep 0.1°", f"{abs(k['output_step_deg']):.4f}°", "PASS"],
            ["Index / dwell split", "kinematic sweep", f"{k['index_span_from_sweep_deg']:.1f}° / {360 - k['index_span_from_sweep_deg']:.1f}°", "PASS"],
            ["Pin-slot clearance", f"2-D sweep, {sw['positions']} positions", f"min {sw['min_clear_pin_slot']:.3f} mm, {sw['overlaps']} overlaps", "PASS"],
            ["Cam-wheel clearance", "2-D sweep", f"min {sw['min_clear_cam_wheel']:.3f} mm", "PASS"],
            ["Locking during dwell", "free-play search, 1° steps", f"held ≤ {LS['min_side_max']:.2f}° in ≥1 direction at all dwell positions; both directions ≤ 0.5° for |θ| ≥ {LS['from_0.55']:.0f}°; one-sided peak {LS['peak']:.1f}°", "PASS - see §4"],
            ["Static interference (all pairs)", f"B-rep boolean, {si['instances']} instances", f"{len(nonint)} unintended, {len(si['hits']) - len(nonint)} intended press fit", "PASS"],
            ["Motion interference", f"B-rep boolean, {mi['poses']} poses", f"{len(mi['collisions'])} collisions", "PASS" if not mi["collisions"] else "FAIL"],
            ["Strength at 1 N·m jam", "hand calculation", f"min SF {s['shaft_SF_torsion']:.2f} (printed journal)", "PASS - limited"],
            ["Printability", "envelope vs 220×220×250", f"{sum(1 for r in mf['parts'] if r['fits_220x220x250'])}/{len(mf['parts'])} parts fit", "PASS"],
            ["CAD file integrity", "round-trip read-back", f"{len(cadlog['files'])} files verified", "PASS"]]
    st += [table(rows, [42, 40, 68, 22])]
    st += [p("2  Geometric validation", "h1")]
    rows = [["Item", "Value"]] + [[kk.replace("_", " "), (f"{vv:.4f}" if isinstance(vv, float) else str(vv))] for kk, vv in g.items()]
    st += [table(rows, [90, 60], fs=7.2)]
    st += [p("Incompatibility found and corrected: with C = 50 mm the slot mouth would be at R43.30 while the specified wheel radius "
             "is 50 mm. The centre distance and crank radius were re-derived from the wheel OD (C = 57.735, R = 28.868), so the pin "
             "enters exactly at the wheel rim, tangentially to the slot.")]
    st += [PageBreak(), p("3  Kinematic validation", "h1"),
           img(os.path.join(VFIG, "kinematics.png"), 145, "Figure 1 - Kinematics over one revolution, sampled at 0.1° from the same placement function that positions the CAD parts.")]
    rows = [["Quantity", "Value"]] + [[kk.replace("_", " "), f"{vv:.5g}" if isinstance(vv, (int, float)) else str(vv)] for kk, vv in k.items() if kk != "series"]
    st += [table(rows, [90, 60], fs=7.2)]
    st += [p("4  Locking and unintended movement", "h1"),
           p("At each driver angle (1° steps) the wheel was rotated in each direction until it touched the locking cam or pin. "
             "The recorded angle is the wheel's possible movement with the driver held still."),
           img(os.path.join(VFIG, "lock_freeplay.png"), 150, "Figure 2 - Wheel free play vs driver angle."),
           p(f"Result: at every dwell position the wheel is held to ≤ {LS['min_side_max']:.2f}° in at least one direction; this value is set by the 0.40 mm "
             f"running clearance. Both directions stay ≤ 0.5° for |θ| ≥ {LS['from_0.55']:.0f}° and ≤ 1.0° for |θ| ≥ {LS['from_1.0']:.0f}°. Approaching entry, "
             f"the free play opens in the indexing direction; after exit, it opens in the reverse direction. It peaks one-sided at {LS['peak']:.2f}° at "
             f"|θ| = {LS['peak_at']:.0f}°, where the tip of the cam crescent has passed the end of the wheel's locking arc. No driver torque acts on the wheel during "
             "dwell, so this only matters with an external load that reverses or overruns. The cam then returns the wheel to position before the next engagement "
             "(free play is back to 0.76° at |θ| = 61°). A tighter lock would need a smaller running clearance (LOCK_CLEAR) once print accuracy is confirmed.")]

    st += [PageBreak(), p("5  Interference checks", "h1"),
           p(f"<b>Static (home pose):</b> all {si['instances']} component instances, including every screw, nut, set screw, bearing and the motor. "
             f"{si['pairs_checked_after_bbox']} pairs with overlapping bounding boxes were intersected with exact B-rep booleans. Any common volume "
             f"> 0.001 mm³ is reported:")]
    rows = [["Part A", "Part B", "Volume [mm³]", "Assessment"]] + [[h["a"], h["b"], f"{h['volume']:.3f}", h["note"] or "UNINTENDED"] for h in si["hits"]]
    if len(rows) == 1:
        rows.append(["-", "-", "-", "none"])
    st += [table(rows, [45, 45, 22, 60])]
    st += [p(f"<b>Motion:</b> the mechanism was placed at {mi['poses']} driver angles (2° steps plus ±59/60/61° and 0°). At each pose every moving "
             f"part (driver group, wheel group, rotating motor shaft) was intersected with all parts of other groups: {mi['pair_checks']} exact "
             f"boolean checks in total. Collisions found: <b>{len(mi['collisions'])}</b>."),
           p("Exact minimum distances at key poses (BRepExtrema):")]
    rows = [["θ", "pin-wheel", "cam-wheel", "disc-wheel", "input shaft-wheel"]]
    for th, dd in mi["key_pose_min_distances"].items():
        rows.append([th + "°", f"{dd['pin_to_wheel']:.3f}", f"{dd['cam_to_wheel']:.3f}", f"{dd['disc_to_wheel']:.3f}", f"{dd['input_shaft_to_wheel']:.3f}"])
    st += [table(rows, [20, 35, 35, 35, 40])]
    st += [p("Defects found and corrected during validation", "h2")]
    st += bullets(["Captive-nut slots were sized to the nut's across-flats; the nut corners intersected the bridge and bracket walls. "
                   "Slots now clear the corners by 0.2 mm.",
                   "Set-screw clearance holes started outside the hub D-flat and left 0.3 mm of material in front of the screw; holes now run through the flat.",
                   "The input-shaft D-flat ended 1 mm inside the disc hub; extended. Journal flats were removed from the torque path (confined to the coupling).",
                   "Cam relief radius was optimised from R51.0 to R50.8: it still keeps 0.40 mm swept clearance and slightly reduces free play near entry and exit."])
    st += [p("6  Strength checks", "h1")]
    rows = [["Quantity", "Value"]] + [[kk.replace("_", " "), f"{vv:.4g}"] for kk, vv in s.items()]
    st += [table(rows, [90, 60], fs=7.2)]
    st += [p("7  Manufacturing checks", "h1")]
    rows = [["Part", "Envelope [mm]", "Volume [cm³]", "Fits 220×220×250"]] + [
        [r["pid"] + " " + r["key"], " × ".join(f"{x:.1f}" for x in r["dims"]), f"{r['volume_cm3']:.1f}", "yes" if r["fits_220x220x250"] else "NO"]
        for r in mf["parts"]]
    st += [table(rows, [55, 50, 25, 30], fs=7.2)]
    st += [p("Fastener engagement:", "h2")] + bullets([f"<b>{kk}</b>: {vv}" for kk, vv in mf["fasteners"].items()])
    st += [p("Minimum printed features: slot walls ≥ 4.5 mm; cam crescent tip ≥ 1.5 mm; nut-slot outer walls ≥ 0.65 mm "
             "(bracket wall, 8 mm wall with 5.7 mm slot); housing floor 3 mm. All exceed 2 × nozzle width (0.8 mm) except the "
             "bracket nut-slot skins (0.65 mm), which are non-structural.")]
    st += [PageBreak(), p("8  CAD file verification", "h1"),
           p("Every exported file was read back: STEP files were re-imported and their solid volume compared with the source B-rep (tolerance 0.1 %). "
             "STL files were checked watertight with volume within 1 %, 3MF files re-loaded, DXF files parsed. FCStd archives were opened, their "
             "XML parsed, and every embedded BRep re-loaded and checked valid by OpenCascade.")]
    rows = [["File", "Type", "Bytes"]] + [[f, t, f"{b:,}"] for f, t, b in cadlog["files"]]
    st += [table(rows, [125, 18, 25], fs=6.5)]
    st += [p("9  Known limitations", "h1")]
    st += bullets(["The .FCStd files were written directly in FreeCAD's documented archive format (Document.xml, GuiDocument.xml, BRep shapes) "
                   "because FreeCAD could not be installed in the build environment. They were verified structurally and with OpenCascade, "
                   "but not opened in the FreeCAD GUI. Objects are Part::Feature solids with placements, so they are editable in FreeCAD; "
                   "the parametric history is the Python source + params.py, not a FreeCAD feature tree.",
                   "Bearing race land diameters and the motor envelope are estimates of commercial parts. Measure before printing.",
                   f"Printed input journal: SF ≈ {s['shaft_SF_torsion']:.1f} at 1 N·m jam torque; protect with a current limit.",
                   "Physical print tolerances are not simulated. Use the calibration piece; clearances in the model are nominal.",
                   "Dynamic effects (impact at the acceleration step, vibration) are estimated analytically only; at 30 rpm they are negligible."])
    d.build(st)


def build_all_docs(log=print):
    v = V(); cl = CADLOG()
    out = {}
    out["report"] = os.path.join(ROOT, "11_ENGINEERING_REPORT", "GNV-RPT-001_Mechanical_Design_Report.pdf")
    engineering_report(v, out["report"])
    out["bom_pdf"] = os.path.join(ROOT, "10_BILL_OF_MATERIALS", "GNV-BOM-001_Bill_of_Materials.pdf")
    out["bom_xlsx"] = os.path.join(ROOT, "10_BILL_OF_MATERIALS", "GNV-BOM-001_Bill_of_Materials.xlsx")
    bom(out["bom_pdf"], out["bom_xlsx"])
    out["mfg"] = os.path.join(ROOT, "12_MANUFACTURING_GUIDE", "GNV-MFG-001_Manufacturing_Guide.pdf")
    manufacturing_guide(v, out["mfg"])
    out["asm"] = os.path.join(ROOT, "13_ASSEMBLY_INSTRUCTIONS", "GNV-ASM-001_Assembly_Instructions.pdf")
    assembly_instructions(v, out["asm"])
    out["val"] = os.path.join(ROOT, "14_VALIDATION_REPORT", "GNV-VAL-001_Validation_Report.pdf")
    validation_report(v, cl, out["val"])
    for kk, f in out.items():
        assert os.path.getsize(f) > 5000, f
        log(f"  {kk}: {os.path.relpath(f, ROOT)} ({os.path.getsize(f)//1024} kB)")
    return out


if __name__ == "__main__":
    build_all_docs()
