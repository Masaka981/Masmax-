"""DragonDog part-number register (single source for file names, BOM, exploded-view balloons and the PDF).

Numbering:
  DD-1xx-yy  body / chassis          DD-2xx-yy  legs (incl. abduction joint)
  DD-3xx-yy  head and neck           DD-4xx-yy  tail
  DD-9xx-yy  test / setup parts      DD-Bnn     bought (purchased) parts
A part number of a printed part equals the drawing number of the sheet that details it, plus the item suffix.
"""
import re

# ------------------------------------------------------------------ printed parts
# print-file key (as in build.py PRINT) -> (part number, description, sub-assembly)
PRINTED = {
    # stage 8: station, tray and cover print as pieces (each < 3 h), joined with M3 screws + nuts; the assembly
    # numbers DD-110-01/-02, DD-120-01, DD-121-01 remain (ASSEMBLED below)
    "abd_station_front_plate":  ("DD-110-11", "Station front: end plate (tray screws, cap screws)", "BODY"),
    "abd_station_front_half_L": ("DD-110-12", "Station front: left half (servo pocket + 2 x 608 seat)", "BODY"),
    "abd_station_front_half_R": ("DD-110-13", "Station front: right half (servo pocket + 2 x 608 seat)", "BODY"),
    "abd_station_rear_plate":   ("DD-110-21", "Station rear: end plate (tray screws, cap screws)", "BODY"),
    "abd_station_rear_half_L":  ("DD-110-22", "Station rear: left half (servo pocket + 2 x 608 seat)", "BODY"),
    "abd_station_rear_half_R":  ("DD-110-23", "Station rear: right half (servo pocket + 2 x 608 seat)", "BODY"),
    "abd_station_cap_front": ("DD-111-01", "Station cap, front (servo presser)", "BODY"),
    "abd_station_cap_rear":  ("DD-111-02", "Station cap, rear (servo presser)", "BODY"),
    "abd_ear_bar_x8":        ("DD-113-01", "Abduction servo ear bar (MG996R 4-hole mount, 2 x M3 nut)", "BODY"),
    "tray_rear":             ("DD-120-11", "Belly tray, rear piece (x < -30)", "BODY"),
    "tray_mid":              ("DD-120-12", "Belly tray, middle piece (PCB ledges)", "BODY"),
    "tray_front":            ("DD-120-13", "Belly tray, front piece (charging port)", "BODY"),
    "top_cover_rear":        ("DD-121-11", "Top cover, rear half (print standing on the seam face)", "BODY"),
    "top_cover_front":       ("DD-121-12", "Top cover, front half (print standing on the seam face)", "BODY"),
    "dorsal_ridge":          ("DD-122-01", "Dorsal ridge (spines)", "BODY"),
    "rump_fairing":          ("DD-123-01", "Rump fairing", "BODY"),
    "elec_shelf":            ("DD-124-01", "Electronics shelf (2 x XL4015, HC-05, battery bay)", "BODY"),
    "pcb_clamp_x2":          ("DD-125-01", "PCB clamp", "BODY"),
    "shoulder_pod_FL":       ("DD-210-01", "Shoulder pod, front left (hip-pitch MG996R)", "LEG"),
    "shoulder_pod_FR":       ("DD-210-02", "Shoulder pod, front right", "LEG"),
    "shoulder_pod_RL":       ("DD-210-03", "Shoulder pod, rear left (inboard beam)", "LEG"),
    "shoulder_pod_RR":       ("DD-210-04", "Shoulder pod, rear right (inboard beam)", "LEG"),
    "abd_coupler_x4":        ("DD-211-01", "Abduction coupler (horn to hub, through 2 x 608)", "LEG"),
    "abd_spacer_x4":         ("DD-211-02", "Abduction spacer", "LEG"),
    "hip_lead_key_x4":       ("DD-213-01", "Hip lead key (refills the boot channel, locks the rear ear nuts)", "LEG"),
    "hip_cheek_L_x2":        ("DD-212-01", "Hip cheek, left (outer 608 of hip pitch)", "LEG"),
    "hip_cheek_R_x2":        ("DD-212-02", "Hip cheek, right", "LEG"),
    "thigh_L_x2":            ("DD-220-01", "Thigh, left (knee MG996R frame)", "LEG"),
    "thigh_R_x2":            ("DD-220-02", "Thigh, right", "LEG"),
    "knee_crank_L_x2":       ("DD-221-01", "Knee crank, left (R16, parallelogram)", "LEG"),
    "knee_crank_R_x2":       ("DD-221-02", "Knee crank, right", "LEG"),
    "knee_link_x4":          ("DD-222-01", "Knee link (parallelogram coupler)", "LEG"),
    "shank_L_x2":            ("DD-230-01", "Shank, left (knee 608, foot boss)", "LEG"),
    "shank_R_x2":            ("DD-230-02", "Shank, right", "LEG"),
    "neck_mount":            ("DD-310-01", "Neck mount (yaw SG90)", "HEAD"),
    "yaw_yoke":              ("DD-310-02", "Yaw yoke (pitch SG90, pivot)", "HEAD"),
    "head_L":                ("DD-320-01", "Head half, left", "HEAD"),
    "head_R":                ("DD-320-02", "Head half, right", "HEAD"),
    "tail_mount":            ("DD-410-01", "Tail mount (on rear station end wall)", "TAIL"),
    "tail_cassette":         ("DD-430-01", "Tail drive cassette (2 x MG90S)", "TAIL"),
    "tail_drum_UD":          ("DD-430-02", "Tail cable drum A (UD servo), 12 mm, 2 grooves for 1.5 mm cord, 2 anchors", "TAIL"),
    "tail_drum_LR":          ("DD-430-03", "Tail cable drum B (LR servo), 12 mm, 2 grooves for 1.5 mm cord, 2 anchors", "TAIL"),
    "COUPON_print_first":    ("DD-900-10", "Tolerance coupon (print first)", "TEST"),
}
for _i in range(1, 11):
    PRINTED[f"tail_seg{_i:02d}{'_spade' if _i == 10 else ''}"] = (
        f"DD-420-{_i:02d}", f"Tail segment {_i}" + (" with spade tip" if _i == 10 else ""), "TAIL")

# ------------------------------------------------------------------ bought parts
# PN -> (description, total qty, where used)
BOUGHT = {
    "DD-B01": ("Servo MG996R (metal gear, 25T spline)", 12, "legs: abduction, hip pitch, knee"),
    "DD-B02": ("Micro servo SG90", 2, "head yaw + pitch"),
    "DD-B03": ("Micro servo MG90S (SG90 size, metal gear)", 2, "tail drive UD + LR"),
    "DD-B04": ("Ball bearing 608ZZ (8 x 22 x 7)", 16, "abduction 8, hip cheek 4, knee 4"),
    "DD-B05": ("Servo horn, 25T disc (MG996R) / SG90 horn", "12 + 4", "servo outputs"),
    "DD-B06": ("Hex bolt M6x30 ISO 4017", 4, "abduction stacks"),
    "DD-B07": ("Hex nut M6 ISO 4032", 4, "abduction stacks"),
    "DD-B08": ("Hex bolt M6x25 ISO 4017", 4, "hip-pitch pivots"),
    "DD-B09": ("Socket head M6x25 ISO 4762", 4, "knee pivots"),
    "DD-B10": ("Washer M6 DIN 433", 8, "hip + knee pivots"),
    "DD-B11": ("Nyloc nut M6 DIN 985", 8, "hip + knee pivots"),
    "DD-B12": ("Sleeve, 8 mm OD tube (ID >= 6.2), cut to length", "4 x 20.8 + 8 x 8.3 mm", "bearing inner races"),
    "DD-B13": ("Brass tube 4 x 3.1 mm bushing", "8 x 4.1 mm + 1 x 4.3 mm", "knee link, head pivot"),
    "DD-B14": ("M3 pin screw + captive nut", 8, "knee crank / link pins"),
    "DD-B15": ("Rubber foot cap, 20 mm", 4, "feet"),
    "DD-B16": ("M3 socket screws ISO 4762: 28 x M3x8, 21 x M3x10, 54 x M3x12, 14 x M3x14, 2 x M3x16 + 1 x M3x16 button",
               120, "servo ears (48), caps, tray, cheeks, PCB, shelf, bucks, head, tail mount; stage 8 split joints "
               "(24: station 2 x 7, tray 8, cover 2)"),
    "DD-B17": ("M3 hex nuts ISO 4032 (in printed nut traps; replaces the heat-set inserts)", 120,
               "one per M3 screw"),
    "DD-B18": ("M2 screws: servo-horn screws + SG90/MG90S ear screws (self-tapping)", "48 + 16",
               "horns (stock horn holes), SG90/MG90S ears"),
    "DD-B19": ("Tail cord 1.5 mm (low stretch: braided Dyneema/PE)", "4 x 0.5 m", "tail cables"),
    "DD-B20": ("PTFE tube 3 OD x 2 ID", "4 x 11.5 mm + 1 x 5 mm", "tail cable liners + eyelet"),
    "DD-B21": ("TPU 95A tapered core (printed)", 1, "tail spine return spring"),
    "DD-B22": ("PCA9685 16-ch servo driver (+1 recommended)", "1 (+1)", "PWM"),
    "DD-B23": ("Servo supply 15-20 A (e.g. 2 x 10 A UBEC)", 1, "servo power"),
    "DD-B24": ("Main PCB 105 x 70, 2 x XL4015, HC-05", 1, "existing electronics"),
    "DD-B25": ("Battery 2S1P 18650 Li-ion 7.4 V with 2S BMS (PROV, about 70 x 38 x 20; >= 15 A peak cells)", 1,
               "shelf battery bay"),
    "DD-B26": ("DC-022B panel jack 5.5 x 2.1 mm, M8 x 0.75 (charging port, 8 mm hole)", 1, "left tray flank"),
    "DD-B27": ("Charger 8.4 V CC/CV 1-2 A, 5.5 x 2.1 plug, centre +", 1, "charging (off-board)"),
    "DD-B28": ("Cable ties 2.5 mm x 100 mm (tie lugs and port slots)", 30, "lead routing"),
    "DD-B29": ("Servo extension lead 150 mm (male-female, 3-pin)", 1, "head pitch SG90 (check after M25)"),
    "DD-B30": ("Hook-and-loop strap 20 mm x 250 mm", 1, "battery bay"),
    "DD-B31": ("Main power switch, panel, >= 15 A (recommended, position open: M25)", 1, "battery + line"),
}

# ------------------------------------------------------------------ model component -> part number
# stage 8: assemblies of printed pieces (model components keep these numbers)
ASSEMBLED = {
    "DD-110-01": "Abduction station, front: DD-110-11 + -12 + -13, 7 x M3 (2 x MG996R, 4 x 608 seats)",
    "DD-110-02": "Abduction station, rear: DD-110-21 + -22 + -23, 7 x M3 (tail drive well)",
    "DD-120-01": "Belly tray: DD-120-11 + -12 + -13, 8 x M3 x 12",
    "DD-121-01": "Top cover: DD-121-11 + -12, 2 x M3 x 12 (vents, ridge slots)",
}

_COMP = [  # (substring in the component key, part number) - first match wins
    ("joint_screws", "DD-B16"),
    ("harness", "DD-B28"), ("battery", "DD-B25"), ("dc_jack", "DD-B26"), ("hc05", "DD-B24"),
    ("lead_key", "DD-213-01"), ("ear_bar", "DD-113-01"), ("ear_screws", "DD-B16"), ("cable", "DD-B19"), ("liner", "DD-B20"),
    ("eyelet", "DD-B20"),
    ("servo_UD", "DD-B03"), ("servo_LR", "DD-B03"), ("yaw_servo", "DD-B02"), ("pitch_servo", "DD-B02"),
    ("servo", "DD-B01"), ("608", "DD-B04"), ("horn", "DD-B05"), ("abd_bolt", "DD-B06"), ("abd_nut", "DD-B07"),
    ("hip_bolt", "DD-B08"), ("knee_bolt", "DD-B09"), ("washer", "DD-B10"), ("nyloc", "DD-B11"),
    ("sleeve", "DD-B12"), ("bush", "DD-B13"), ("pin_", "DD-B14"), ("foot", "DD-B15"), ("pivot_screw", "DD-B16"),
    ("abd_coupler", "DD-211-01"), ("abd_spacer", "DD-211-02"), ("crank", "DD-221-01"), ("link", "DD-222-01"),
    ("thigh", "DD-220-01"), ("shank", "DD-230-01"), ("hip_cheek", "DD-212-01"),
    ("neck_mount", "DD-310-01"), ("yaw_yoke", "DD-310-02"), ("head_L", "DD-320-01"), ("head_R", "DD-320-02"),
    ("cassette", "DD-430-01"), ("drum_LR", "DD-430-03"), ("drum", "DD-430-02"), ("tail_mount", "DD-410-01"), ("mount", "DD-410-01"),
    ("station_F", "DD-110-01"), ("F_station", "DD-110-01"), ("station_R", "DD-110-02"), ("R_station", "DD-110-02"),
    ("cap_F", "DD-111-01"), ("F_cap", "DD-111-01"), ("cap_R", "DD-111-02"), ("R_cap", "DD-111-02"),
    ("tray", "DD-120-01"), ("cover", "DD-121-01"), ("ridge", "DD-122-01"), ("rump", "DD-123-01"),
    ("shelf", "DD-124-01"), ("pcb_clamp", "DD-125-01"),
]


def pn_of(key, leg=None):
    """Part number of a model component. leg = 'FL'/'FR'/'RL'/'RR' selects pod and L/R parts."""
    k = key.split("_", 1)[1] if key[:3] in ("FL_", "FR_", "RL_", "RR_") else key
    m = re.search(r"seg(\d+)", k.lower())
    if m:
        return f"DD-420-{int(m.group(1)):02d}"
    if k == "bracket":
        return {"FL": "DD-210-01", "FR": "DD-210-02", "RL": "DD-210-03", "RR": "DD-210-04"}.get(leg, "DD-210-01")
    for sub, pn in _COMP:
        if sub in k:
            if leg in ("FR", "RR") and pn[-3:] == "-01" and pn[:6] in ("DD-212", "DD-220", "DD-221", "DD-230"):
                pn = pn[:-3] + "-02"
            return pn
    return None


def describe(pn):
    for k, (p, d, _) in PRINTED.items():
        if p == pn:
            return d
    if pn in ASSEMBLED:
        return ASSEMBLED[pn]
    return BOUGHT.get(pn, ("?",))[0]


def file_stem(key):
    """Release file stem: part number + readable name, e.g. DD-210-01_shoulder_pod_FL."""
    return f"{PRINTED[key][0]}_{key}"
