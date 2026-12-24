"""DragonDog main board: single-layer (bottom copper) through-hole PCB, 105 x 70 mm (GIVEN, params.PCB_L/PCB_W).

One file holds the whole electrical design:
  * PARTS: footprints, placement and the pin -> net map (the netlist),
  * a small grid router (scipy Dijkstra) for the signal nets, with fixed hand-drawn power tracks,
  * a GND copper pour with thermal reliefs,
  * exact design-rule checks (clearance between nets, board edge, holes) and a connectivity check of every net.

Board frame (u, v) in mm: u along the robot X axis (u = 0 rear edge, u = 105 front edge), v along Y
(v = 0 right edge, v = 70 left edge). Robot coordinates: x = u + PCB_X0 (-52.5), y = v + PCB_Y0 (-35).
All copper is on the BOTTOM side; all parts are on the top side (THT). Top view = view from above the robot.

Outputs (pcb_outputs.py): Gerber RS-274X + Excellon drill, layout plots, BOM, netlist. Schematic: pcb_schematic.py.
3D: pcb_3d.py.
"""
import math
import os
import sys
import time

import numpy as np
from scipy import ndimage
from scipy import sparse
from scipy.sparse import csgraph

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import params as P  # noqa: E402

OUT = os.path.join(HERE, "out", "pcb")
BW, BH = P.PCB_L, P.PCB_W           # 105 x 70 GIVEN
CLR = 0.30                          # copper clearance between nets (mm), PROV (any hobby fab: >= 0.15)
CLR_POUR = 0.45                     # GND pour clearance to other nets
EDGE = 0.50                         # copper to board edge
G = 0.2                             # router grid (mm)
F = 0.05                            # pour / plot raster (mm)
W_T40 = 40 * 0.0254                 # "T40" track: 40 mil = 1.016 mm
W_SIG, W_5V = W_T40, W_T40          # signal and +5V tracks: T40 (wider power rails stay wider)
R_FILLET = 2.0                      # max corner radius of a track bend (mm): no sharp corners anywhere
LEDGE = 3.0                         # tray ledges under both long edges (v < 3, v > 67): no solder joints there
CLAMP = 2.5                         # clamp bars on both short edges (top side, |y| < 28.5): no part bodies


# ===================================================================== footprints
class Pad:
    def __init__(self, part, num, x, y, shape, sx, sy, drill, net):
        self.part, self.num, self.x, self.y = part, str(num), x, y
        self.shape, self.sx, self.sy, self.drill, self.net = shape, sx, sy, drill, net

    @property
    def name(self):
        return f"{self.part.ref}.{self.num}"


def _rot(dx, dy, rot):
    r = math.radians(rot)
    c, s = round(math.cos(r), 12), round(math.sin(r), 12)
    return dx * c - dy * s, dx * s + dy * c


class Part:
    """A part: footprint pads in local coordinates, placed at (x, y) and rotated by rot degrees."""

    def __init__(self, ref, value, kind, x, y, rot, pads, nets, body, desc="", prov="", h=5.0, offboard=False):
        self.ref, self.value, self.kind, self.x, self.y, self.rot = ref, value, kind, x, y, rot
        self.desc, self.prov, self.h, self.offboard = desc, prov, h, offboard
        self.body = body                       # local outline rectangle (x0, y0, x1, y1) of the part body (silk / 3D)
        self.pads = []
        for (num, dx, dy, shape, sx, sy, drill) in pads:
            rx, ry = _rot(dx, dy, rot)
            if rot % 180 == 90 and shape in ("oval", "rect"):
                sx, sy = sy, sx
            self.pads.append(Pad(self, num, x + rx, y + ry, shape, sx, sy, drill, nets.get(str(num))))

    def world(self, dx, dy):
        rx, ry = _rot(dx, dy, self.rot)
        return self.x + rx, self.y + ry

    def body_world(self):
        x0, y0, x1, y1 = self.body
        pts = [self.world(a, b) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)


def fp_dip(n, row, pad=1.7, drill=0.9, pitch=2.54):
    """DIP-n, pin 1 at (0, 0), pins 1..n/2 along +y, pins n/2+1..n at x = -row (counter-clockwise, top view)."""
    pads = []
    for k in range(1, n // 2 + 1):
        pads.append((k, 0.0, (k - 1) * pitch, "rect" if k == 1 else "circle", pad, pad, drill))
    for k in range(n // 2 + 1, n + 1):
        pads.append((k, -row, (n - k) * pitch, "circle", pad, pad, drill))
    body = (-row + 1.2, -1.6, -1.2, (n // 2 - 1) * pitch + 1.6)
    return pads, body


def fp_row(n, pitch=2.54, pad=1.7, drill=1.0, sq1=True):
    """1 x n pin header / socket along +x, pin 1 at (0, 0)."""
    pads = [(k, (k - 1) * pitch, 0.0, "rect" if (k == 1 and sq1) else "circle", pad, pad, drill) for k in range(1, n + 1)]
    return pads, (-1.27, -1.27, (n - 1) * pitch + 1.27, 1.27)


def fp_terminal(n, pitch=5.08):
    """Screw terminal, 5.08 mm, wire entry towards -y (body 7.6 deep)."""
    pads = [(k, (k - 1) * pitch, 0.0, "rect" if k == 1 else "circle", 2.4, 2.4, 1.3) for k in range(1, n + 1)]
    return pads, (-2.54, -4.1, (n - 1) * pitch + 2.54, 3.5)


def fp_axial(pitch=10.16, pad=1.8, drill=0.8):
    return [(1, 0.0, 0.0, "circle", pad, pad, drill), (2, pitch, 0.0, "circle", pad, pad, drill)], \
        (1.9, -1.2, pitch - 1.9, 1.2)


def fp_standing(pad=1.8, drill=0.8):
    """Axial resistor standing (hairpin), 2.54 mm: body over pin 1."""
    return [(1, 0.0, 0.0, "circle", pad, pad, drill), (2, 2.54, 0.0, "circle", pad, pad, drill)], (-1.3, -1.3, 1.3, 1.3)


def fp_cap(pitch=5.08, pad=1.6, drill=0.8):
    return [(1, 0.0, 0.0, "circle", pad, pad, drill), (2, pitch, 0.0, "circle", pad, pad, drill)], \
        (-1.0, -1.4, pitch + 1.0, 1.4)


def fp_elco(pitch, dia, pad=1.8, drill=0.8):
    c = pitch / 2
    return [(1, 0.0, 0.0, "rect", pad, pad, drill), (2, pitch, 0.0, "circle", pad, pad, drill)], \
        (c - dia / 2, -dia / 2, c + dia / 2, dia / 2)


def fp_to220_flat():
    """TO-220 lying flat (tab down), leads towards -y, body towards +y; M3 tab hole (pad 'H', NPTH)."""
    pads = [(k, (k - 1) * 2.54, 0.0, "oval", 1.8, 2.6, 1.1) for k in (1, 2, 3)]
    pads.append(("H", 2.54, 16.6, "hole", 3.3, 3.3, 3.3))
    return pads, (2.54 - 5.1, 3.8, 2.54 + 5.1, 19.4)


def fp_ipak():
    """I-PAK (TO-251) standing, leads 1 G / 2 D / 3 S at 2.29 mm along +x, body 6.6 x 2.3 (tab = drain, not soldered)."""
    pads = [(k, (k - 1) * 2.29, 0.0, "oval", 1.5, 2.2, 1.0) for k in (1, 2, 3)]
    return pads, (-1.01, -1.0, 5.59, 1.3)


def fp_link(pitch):
    """Wire link (0 ohm jumper wire on the top side)."""
    return [(1, 0.0, 0.0, "circle", 2.0, 2.0, 0.8), (2, pitch, 0.0, "circle", 2.0, 2.0, 0.8)], (0.0, -0.3, pitch, 0.3)


# ===================================================================== placement + netlist
VSTRIP0 = 32.52                     # PCA9685 pin 1 / servo strip index 0 (v)


def vi(i):
    """v of strip index i (2.54 mm pitch): PCA9685 rows, resistor networks and servo header columns share it."""
    return VSTRIP0 + 2.54 * i


# servo channel functions (firmware CH map, PROV: see doc 12)
CH_FUNC = {0: "FR abd", 1: "FR hip", 2: "FR knee", 3: "head yaw", 4: "head pitch", 5: "FL abd", 6: "FL hip",
           7: "FL knee", 8: "RL abd", 9: "RL hip", 10: "RL knee", 11: "tail U/D", 12: "tail L/R", 13: "RR abd",
           14: "RR hip", 15: "RR knee"}

U_PCA_A, U_PCA_B = 48.26, 48.26 - 15.24      # PCA9685 east column (pins 1-14), west column (15-28)
U_RN1, U_RN2 = 81.28, 25.40                  # resistor network column facing the PCA
U_FS, U_FV, U_FG = 94.92, 97.46, 100.00      # front headers: signal, V+, GND rows
U_RS, U_RV, U_RG = 10.08, 7.54, 5.00         # rear headers
NANO_U1, NANO_V1 = 60.44, 12.50              # Arduino Nano pin 1 (D1/TX); pins 1-15 along +u, 16-30 at v + 15.24
V_PWR = 6.5                                  # power terminal row


def build_parts():
    parts = []

    def add(ref, value, kind, x, y, rot, fp, nets, **kw):
        pads, body = fp
        parts.append(Part(ref, value, kind, x, y, rot, pads, {str(k): v for k, v in nets.items()}, body, **kw))

    # --- U1 Arduino Nano on 2 x 15 female headers. DIP-30 numbering = Nano pin numbering.
    # pins 1..15: D1/TX D0/RX RST GND D2 D3 D4 D5 D6 D7 D8 D9 D10 D11 D12 ; 16..30: D13 3V3 AREF A0..A7 5V RST GND VIN
    nano = {1: "TX", 2: "RX", 4: "GND", 8: "EYE_L_PWM", 9: "EYE_R_PWM", 19: "VSENSE", 20: "PUMP_PWM", 23: "SDA",
            24: "SCL", 27: "+5V"}                      # pin 29 (2nd GND) is joined to pin 4 on the Nano itself; not used here
    pads, body = fp_dip(30, 15.24, pad=1.8, drill=1.0)
    add("U1", "Arduino Nano (ATmega328P)", "nano", NANO_U1, NANO_V1, 270, (pads, (-16.84, -3.8, 1.6, 39.36)),
        nano, desc="Arduino Nano V3 on 2 x 15 female headers (USB to the front)", h=8.5 + 1.6 + 4.0)
    # rotation 270: local +y (pins 1..15) -> +u, local -x (pins 16..30) -> +v ... checked in self_test()

    # --- U2 PCA9685 on a TSSOP-28 -> DIP-28 adapter (600 mil). Address 0x40 (A0..A5 = GND), OE = GND.
    pca = {k: "GND" for k in (1, 2, 3, 4, 5, 14, 23, 24, 25)}
    pca.update({5 + c + 1: f"PWM{c}" for c in range(8)})              # LED0..7 = pins 6..13
    pca.update({15 + c: f"PWM{8 + c}" for c in range(8)})             # LED8..15 = pins 15..22
    pca.update({26: "SCL", 27: "SDA2", 28: "+5V"})
    add("U2", "PCA9685PW on DIP-28 adapter", "pca", U_PCA_A, vi(0), 0, fp_dip(28, 15.24, pad=1.7, drill=0.9), pca,
        desc="PCA9685PW (TSSOP-28) soldered on a TSSOP-28 to DIP-28 600 mil adapter, in a DIP-28 socket",
        prov="SMD chip on an adapter: the only 16-ch PWM driver; adapter = THT part", h=12.0)

    # --- RN1 / RN2: 8 x 220 ohm isolated network DIP-16 (resistor k between pin k and 17-k)
    rn1 = {}
    for j in range(1, 9):                       # pin j at strip index 13-j (pins going -v), west column u=U_RN1
        ch = (13 - j) - 5
        rn1[j], rn1[17 - j] = f"PWM{ch}", f"S{ch}"
    pads, body = fp_dip(16, 7.62)
    add("RN1", "8 x 220R isolated (4116R-2-221)", "dip16", U_RN1, vi(12), 180, (pads, body), rn1,
        desc="Bourns 4116R-2-221 or equal, DIP-16 isolated; or 8 discrete 220R", prov="series resistors PROV", h=5.0)
    rn2 = {}
    for j in range(1, 9):                       # pin j at strip index 5+j (pins going +v), east column u=U_RN2
        ch = 16 - j
        rn2[j], rn2[17 - j] = f"PWM{ch}", f"S{ch}"
    add("RN2", "8 x 220R isolated (4116R-2-221)", "dip16", U_RN2, vi(6), 0, fp_dip(16, 7.62), rn2,
        desc="Bourns 4116R-2-221 or equal, DIP-16 isolated; or 8 discrete 220R", prov="series resistors PROV", h=5.0)

    # --- 16 servo headers, 1 x 3 male 2.54 (S, V+, GND) along u
    for c in range(16):
        if c < 8:
            v, u0, rot, rail = vi(5 + c), U_FS, 0, "V6A"
        else:
            v, u0, rot, rail = vi(21 - c), U_RS, 180, "V6B"
        add(f"J{10 + c}", f"SERVO {c}", "servo_hdr", u0, v, rot, fp_row(3, pad=1.7, drill=1.0), {1: f"S{c}", 2: rail, 3: "GND"},
            desc=f"1 x 3 pin header, servo ch {c} ({CH_FUNC[c]})", h=8.5)

    # --- power
    add("J1", "BAT 2S", "term2", 27.0, V_PWR, 0, fp_terminal(2), {1: "VBAT", 2: "GND"},
        desc="2-pole screw terminal 5.08: battery after main switch DD-B31 (+ inline fuse F1)", h=10.0)
    add("J2", "BUCK IN A/B", "term4", 6.0, V_PWR, 0, fp_terminal(4), {1: "VBAT", 2: "GND", 3: "VBAT", 4: "GND"},
        desc="4-pole screw terminal 5.08: inputs of both XL4015 bucks", h=10.0)
    add("J3", "BUCK A OUT 6V", "term2", 93.0, 38.0, 0, fp_terminal(2), {1: "V6A", 2: "GND"},
        desc="2-pole screw terminal 5.08: buck A output, front servo rail", h=10.0)
    add("J4", "BUCK B OUT 6V", "term2", 12.08, 38.0, 180, fp_terminal(2), {1: "V6B", 2: "GND"},
        desc="2-pole screw terminal 5.08: buck B output, rear servo rail", h=10.0)
    add("U3", "LM2940CT-5.0", "to220", 40.5, V_PWR, 0, fp_to220_flat(), {1: "VBAT", 2: "GND", 3: "+5V", "H": None},
        desc="5 V 1 A low-dropout regulator, TO-220 lying flat, M3 x 8 + nut", prov="logic supply added (PROV)", h=4.6)
    add("C1", "470n", "cap", 36.3, V_PWR, 90, (fp_cap()[0], (-1.0, -1.2, 6.08, 1.2)), {1: "VBAT", 2: "GND"}, desc="ceramic 470 nF 50 V, 5.08", h=6.0)
    add("C2", "47u 16V", "elco", 51.5, 20.5, 270, fp_elco(2.5, 6.3), {1: "+5V", 2: "GND"},
        desc="electrolytic 47 uF 16 V, D6.3 (LM2940 output, ESR 0.1-1 ohm)", h=11.0)
    add("C5", "1000u 10V", "elco", 87.5, 38.0, 180, fp_elco(5.0, 10.0, pad=2.0, drill=1.0), {1: "V6A", 2: "GND"},
        desc="electrolytic 1000 uF 10 V low ESR, D10 x 12.5 (front rail)", h=12.5)
    add("C6", "1000u 10V", "elco", 17.5, 38.0, 0, fp_elco(5.0, 10.0, pad=2.0, drill=1.0), {1: "V6B", 2: "GND"},
        desc="electrolytic 1000 uF 10 V low ESR, D10 x 12.5 (rear rail)", h=12.5)

    # --- PCA decoupling + I2C pull-ups
    add("C3", "100n", "cap", 27.94, 30.48, 180, fp_cap(), {1: "+5V", 2: "GND"}, desc="ceramic 100 nF, 5.08", h=6.0)
    add("R7", "4k7", "res_v", 30.48, vi(1), 180, fp_standing(), {1: "SDA2", 2: "+5V"}, desc="I2C SDA pull-up 1/4 W", h=10.0)
    add("R8", "4k7", "res_v", 30.48, vi(2), 180, fp_standing(), {1: "SCL", 2: "+5V"}, desc="I2C SCL pull-up 1/4 W", h=10.0)
    add("W1", "link", "link", 72.0, 30.0, 90, fp_link(5.08), {1: "SDA2", 2: "SDA"},
        desc="wire link (tinned copper 0.6 mm) on the top side: SDA over SCL", prov="single layer: wire link", h=1.0)

    # --- HC-05 (on the shelf, cable) + upload jumpers + 5 V -> 3.3 V divider on the module RXD
    add("J5", "HC-05", "hdr4", 47.5, 5.5, 0, fp_row(4), {1: "+5V", 2: "GND", 3: "BT_RXD", 4: "BT_TXD"},
        desc="1 x 4 header to HC-05 (VCC GND RXD TXD), Dupont cable", h=8.5)
    add("JP1", "BT/USB", "jp2x2", 62.98, 9.0, 0, ([(1, 0, 0, "rect", 1.7, 1.7, 1.0), (2, 0, -2.54, "circle", 1.7, 1.7, 1.0),
                                                   (3, -2.54, 0, "circle", 1.7, 1.7, 1.0), (4, -2.54, -2.54, "circle", 1.7, 1.7, 1.0)],
                                                  (-3.81, -3.81, 1.27, 1.27)),
        {1: "RX", 2: "BT_TXD", 3: "TX", 4: "TX_J"},
        desc="2 x 2 header + 2 shunts: HC-05 on D0/D1; pull both shunts for USB upload", h=8.5)
    add("R1", "1k", "res_v", 57.5, 9.3, 270, fp_standing(), {1: "TX_J", 2: "BT_RXD"}, desc="divider top 1/4 W", h=10.0)
    add("R2", "2k2", "res_v", 55.0, 11.04, 270, fp_standing(), {1: "GND", 2: "BT_RXD"}, desc="divider bottom 1/4 W", h=10.0)

    # --- eyes: two red 5 mm LEDs in the head eye sockets, PWM D5 / D6 through 330 ohm (9 mA)
    add("R5", "330R", "res_v", 78.22, 9.5, 270, fp_standing(), {1: "EYE_L_PWM", 2: "EYE_L"}, desc="left eye LED resistor 1/4 W", h=10.0)
    add("R6", "330R", "res_v", 80.76, 9.5, 270, fp_standing(), {1: "EYE_R_PWM", 2: "EYE_R"}, desc="right eye LED resistor 1/4 W", h=10.0)
    add("J6", "EYES", "hdr3", 84.0, 5.5, 0, fp_row(3), {1: "EYE_R", 2: "EYE_L", 3: "GND"},
        desc="1 x 3 header to the eye LEDs (EYE_R, EYE_L, GND), 3 cores of the head cable", h=8.5)

    # --- battery voltage sense: VBAT / 3 -> A0 (8.4 V -> 2.8 V)
    add("R3", "20k", "res_v", 92.0, 4.8, 90, fp_standing(), {1: "VBAT", 2: "VSENSE"}, desc="battery sense divider top 1/4 W", h=10.0)
    add("R4", "10k", "res_v", 94.54, 4.8, 90, fp_standing(), {1: "GND", 2: "VSENSE"}, desc="battery sense divider bottom 1/4 W", h=10.0)
    add("C4", "100n", "cap", 97.08, 4.8, 90, fp_cap(), {1: "GND", 2: "VSENSE"}, desc="ceramic 100 nF, 5.08", h=6.0)

    # --- pump driver (PROV): low-side logic-level N-MOSFET on the buck A 6 V rail, gate from A1 (software PWM,
    # Timer2). A1 is the only free Nano pin that reaches this area on one copper layer (doc 12).
    add("Q1", "IRLU024N", "ipak", 76.0, 37.0, 90, fp_ipak(), {1: "PUMP_G", 2: "PUMP_N", 3: "GND"},
        desc="N-MOSFET logic level, I-PAK standing: 55 V, 17 A, 0.080 ohm at VGS 5 V (pump low-side switch)",
        prov="pump driver PROV: any logic-level I-PAK N-FET, Rds(on) < 0.1 ohm at 4.5 V", h=9.5)
    add("R9", "100R", "res_v", 85.04, 31.4, 180, fp_standing(), {1: "PUMP_PWM", 2: "PUMP_G"},
        desc="MOSFET gate series resistor 1/4 W", prov="pump driver PROV", h=10.0)
    add("R10", "100k", "res_v", 72.9, 37.3, 180, fp_standing(), {1: "PUMP_G", 2: "GND"},
        desc="MOSFET gate pull-down 1/4 W (pump off while the Nano resets)", prov="pump driver PROV", h=10.0)
    add("D3", "1N5819", "diode_v", 67.0, 41.6, 270, fp_standing(pad=1.8, drill=1.0), {1: "V6A", 2: "PUMP_N"},
        desc="Schottky 40 V 1 A, DO-41 standing: pump flyback diode (cathode = pad 1 = V6A)", prov="pump driver PROV", h=9.0)
    add("J7", "PUMP", "hdr2", 64.0, 41.6, 270, fp_row(2), {1: "V6A", 2: "PUMP_N"},
        desc="1 x 2 header (or JST-XH 2) to the 6 V diaphragm pump: 1 = PUMP+ (6 V), 2 = PUMP- (switched)",
        prov="pump driver PROV", h=8.5)

    # --- off-board parts (schematic + BOM only)
    for ref, val, net, desc in (("D1", "LED red 5 mm", "EYE_L", "left eye, head socket (42, +20.5, 6.5)"),
                                ("D2", "LED red 5 mm", "EYE_R", "right eye, head socket (42, -20.5, 6.5)")):
        prt = Part(ref, val, "led", 0, 0, 0, [], {}, (0, 0, 0, 0), desc=desc, offboard=True)
        prt.pads = [Pad(prt, "A", 0, 0, "none", 0, 0, 0, net), Pad(prt, "K", 0, 0, "none", 0, 0, 0, "GND")]
        parts.append(prt)
    return parts


PARTS = build_parts()
BY_REF = {p.ref: p for p in PARTS}
ONBOARD = [p for p in PARTS if not p.offboard]
PADS = [pd for p in ONBOARD for pd in p.pads]
for pd in PADS:                                     # unconnected pins get their own private net
    if pd.net is None and pd.shape != "hole":
        pd.net = f"nc:{pd.name}"
SAME = {"SDA2": "SDA"}                              # router sub-nets joined by a wire link (W1)


def electrical(net):
    return SAME.get(net, net)


# ===================================================================== geometry (exact signed distances)
def sdf_circle(X, Y, x, y, r):
    return np.hypot(X - x, Y - y) - r


def sdf_seg(X, Y, x1, y1, x2, y2, w):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = np.zeros_like(X) if L2 == 0 else np.clip(((X - x1) * dx + (Y - y1) * dy) / L2, 0, 1)
    return np.hypot(X - (x1 + t * dx), Y - (y1 + t * dy)) - w / 2


def sdf_rect(X, Y, x, y, hx, hy):
    qx, qy = np.abs(X - x) - hx, np.abs(Y - y) - hy
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)


class Shape:
    """Copper primitive: ('circle', x, y, r), ('rect', x, y, hx, hy), ('seg', x1, y1, x2, y2, w)."""

    def __init__(self, net, kind, *a, pad=None):
        self.net, self.kind, self.a, self.pad = net, kind, a, pad

    def bbox(self):
        k, a = self.kind, self.a
        if k == "circle":
            return a[0] - a[2], a[1] - a[2], a[0] + a[2], a[1] + a[2]
        if k == "rect":
            return a[0] - a[2], a[1] - a[3], a[0] + a[2], a[1] + a[3]
        x1, y1, x2, y2, w = a
        return min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2

    def sdf(self, X, Y):
        k, a = self.kind, self.a
        if k == "circle":
            return sdf_circle(X, Y, *a)
        if k == "rect":
            return sdf_rect(X, Y, *a)
        return sdf_seg(X, Y, *a)


def pad_shapes(pd):
    if pd.shape == "circle":
        return [Shape(pd.net, "circle", pd.x, pd.y, pd.sx / 2, pad=pd)]
    if pd.shape == "rect":
        return [Shape(pd.net, "rect", pd.x, pd.y, pd.sx / 2, pd.sy / 2, pad=pd)]
    if pd.shape == "oval":
        w = min(pd.sx, pd.sy)
        if pd.sx >= pd.sy:
            d = (pd.sx - w) / 2
            return [Shape(pd.net, "seg", pd.x - d, pd.y, pd.x + d, pd.y, w, pad=pd)]
        d = (pd.sy - w) / 2
        return [Shape(pd.net, "seg", pd.x, pd.y - d, pd.x, pd.y + d, w, pad=pd)]
    return []


def holes():
    return [(pd.x, pd.y, pd.drill / 2) for pd in PADS if pd.shape == "hole"]


# ===================================================================== rounded corners
def fillet(pts, rmax=R_FILLET, check=None):
    """Replace every bend of a polyline by a circular arc (tangent to both legs).
    Tangent length <= 45 % of each leg, so neighbouring arcs never overlap. `check(a, b)` -> bool may veto an
    arc piece (router clearance); then the radius is halved, down to 0.15 mm, else the corner is kept sharp."""
    pts = [tuple(map(float, p)) for p in pts]
    clean = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    pts = clean
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        a, b, c = pts[k - 1], pts[k], pts[k + 1]
        l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1])
        u1 = ((b[0] - a[0]) / l1, (b[1] - a[1]) / l1)
        u2 = ((c[0] - b[0]) / l2, (c[1] - b[1]) / l2)
        cr = u1[0] * u2[1] - u1[1] * u2[0]
        th = math.atan2(cr, u1[0] * u2[0] + u1[1] * u2[1])       # signed turn angle
        if abs(th) < 1e-3:
            out.append(b)
            continue
        R = rmax
        done = False
        while R >= 0.15 and not done:
            t = min(R * math.tan(abs(th) / 2), 0.45 * l1, 0.45 * l2)
            r = t / math.tan(abs(th) / 2)
            p1 = (b[0] - u1[0] * t, b[1] - u1[1] * t)
            nrm = (-u1[1], u1[0]) if th > 0 else (u1[1], -u1[0])
            cx, cy = p1[0] + nrm[0] * r, p1[1] + nrm[1] * r
            a0 = math.atan2(p1[1] - cy, p1[0] - cx)
            n = max(2, int(math.ceil(abs(th) / math.radians(12))))
            arc = [(cx + r * math.cos(a0 + th * i / n), cy + r * math.sin(a0 + th * i / n)) for i in range(n + 1)]
            seq = [out[-1]] + arc
            if check is None or all(check(seq[i], seq[i + 1]) for i in range(len(seq) - 1)):
                out.extend(arc)
                done = True
            R *= 0.5
        if not done:
            out.append(b)
    out.append(pts[-1])
    return out


# ===================================================================== fixed power tracks (hand drawn)
def fixed_tracks():
    T = []
    assert BY_REF["U1"].pads[22].num == "23" and BY_REF["U1"].pads[23].num == "24"

    def path(net, w, *pts):
        pts = fillet(pts, max(R_FILLET, 1.5 * w))
        for a, b in zip(pts[:-1], pts[1:]):
            T.append(Shape(net, "seg", a[0], a[1], b[0], b[1], w))

    # servo rails: V+ and GND rows of the header groups
    path("V6A", 1.8, (U_FV, vi(5)), (U_FV, vi(12)))
    path("GND", 1.8, (U_FG, vi(5)), (U_FG, vi(12)))
    path("V6B", 1.8, (U_RV, vi(6)), (U_RV, vi(13)))
    path("GND", 1.8, (U_RG, vi(6)), (U_RG, vi(13)))
    # buck A output -> front rail (+ bulk C5), GND return to the GND row
    path("V6A", 2.0, (87.5, 38.0), (93.0, 38.0))
    path("V6A", 2.0, (93.0, 38.0), (93.0, 42.0), (U_FV, 42.0), (U_FV, vi(5)))
    path("GND", 2.0, (98.08, 38.0), (101.6, 38.0), (101.6, vi(5)), (U_FG, vi(5)))
    # buck B output -> rear rail (+ bulk C6)
    path("V6B", 2.0, (17.5, 38.0), (12.08, 38.0))
    path("V6B", 2.0, (12.08, 38.0), (12.08, 42.0), (U_RV, 42.0), (U_RV, vi(6)))
    path("GND", 2.0, (7.0, 38.0), (3.4, 38.0), (3.4, vi(6)), (U_RG, vi(6)))
    # I2C (hand routed): both lines enter the PCA9685 between its pin rows from below; SDA crosses SCL on link W1
    a4, a5 = BY_REF["U1"].pads[22], BY_REF["U1"].pads[23]          # pins 23 (A4/SDA), 24 (A5/SCL)
    w1a, w1b = BY_REF["W1"].pads[0], BY_REF["W1"].pads[1]
    path("SDA", W_SIG, (a4.x, a4.y), (a4.x, w1b.y), (w1b.x, w1b.y))
    # T40: SDA2 hugs the Nano pin row at v 29.65, drops to v 29.0 west of the Nano; SCL at v 30.7 passes
    # between SDA2 and PCA pin 1 (clearances 0.68 / 0.46 mm)
    path("SDA2", W_SIG, (w1a.x, w1a.y), (w1a.x - 1.0, 29.65), (59.0, 29.65), (57.6, 29.0), (36.2, 29.0),
         (36.2, vi(1)), (U_PCA_B, vi(1)))
    path("SDA2", W_SIG, (30.48, vi(1)), (U_PCA_B, vi(1)))
    path("SCL", W_SIG, (a5.x, a5.y), (a5.x, 32.5), (56.0, 32.5), (54.2, 30.7), (39.2, 30.7), (39.2, vi(2)),
         (U_PCA_B, vi(2)))
    path("SCL", W_SIG, (30.48, vi(2)), (U_PCA_B, vi(2)))
    # battery rail along the right edge (outer side of the terminal row), stubs up to the VBAT pads
    vr = 2.6
    path("VBAT", 2.4, (6.0, V_PWR), (6.0, vr), (38.6, vr))          # rounded corner at J2.1
    path("VBAT", 1.2, (38.0, vr), (40.5, vr), (40.5, V_PWR))       # rounded corner into U3 IN
    for u in (16.16, 27.0):
        path("VBAT", 2.4, (u, vr), (u, V_PWR))
    path("VBAT", 1.2, (36.3, V_PWR), (36.3, vr))
    # thin VBAT branch to the battery-sense divider (R3) along the edge, under the strip parts
    path("VBAT", W_T40, (40.5, 2.1), (92.0, 2.1), (92.0, 4.8))
    # battery sense, hand routed round the east end of the Nano so the GND pour reaches J6.3 (eye GND)
    path("VSENSE", W_SIG, (92.0, 7.34), (94.54, 7.34), (97.08, 9.88), (100.6, 9.88), (100.6, 30.2), (88.38, 30.2),
         (88.38, 27.74))
    # pump driver (PROV): 6 V branch from C5.1 round the north of the driver, MOSFET source straight to C5.2,
    # gate A1 -> R9 -> round the SDA corner -> Q1.G
    path("V6A", W_T40, (87.5, 38.0), (87.5, 43.45), (67.0, 43.45), (67.0, 41.6))
    path("V6A", 1.2, (64.0, 41.6), (67.0, 41.6))
    path("PUMP_N", 1.2, (76.0, 39.29), (70.0, 39.29), (67.0, 39.06))
    path("PUMP_N", 1.2, (64.0, 39.06), (67.0, 39.06))
    path("GND", 1.5, (76.0, 41.58), (80.4, 41.58), (82.5, 39.4), (82.5, 38.0))
    path("PUMP_PWM", W_SIG, (85.84, 27.74), (85.04, 31.4))
    path("PUMP_G", W_SIG, (82.5, 31.4), (80.3, 33.6), (80.3, 35.6), (78.9, 37.0), (76.0, 37.0))
    path("PUMP_G", W_SIG, (76.0, 37.0), (72.9, 37.3))
    # Bluetooth TX link: straight diagonal between R1.2 and JP1.3 (0.42 / 0.47 mm clearance)
    path("TX_J", W_SIG, (57.5, 9.3), (60.44, 6.46))
    return T


# ===================================================================== router
GX, GY = int(round(BW / G)) + 1, int(round(BH / G)) + 1
GXS, GYS = np.meshgrid(np.arange(GX) * G, np.arange(GY) * G, indexing="ij")


def dist_field(shapes, X, Y, exclude_net=None, reach=3.0):
    """Min signed distance to the shapes (other nets only), evaluated in windows (far = reach)."""
    D = np.full(X.shape, reach)
    h = X[1, 0] - X[0, 0]
    for s in shapes:
        if exclude_net is not None and electrical(s.net) == electrical(exclude_net):
            continue
        x0, y0, x1, y1 = s.bbox()
        i0, i1 = max(0, int((x0 - reach) / h)), min(X.shape[0], int((x1 + reach) / h) + 2)
        j0, j1 = max(0, int((y0 - reach) / h)), min(X.shape[1], int((y1 + reach) / h) + 2)
        if i0 >= i1 or j0 >= j1:
            continue
        sub = s.sdf(X[i0:i1, j0:j1], Y[i0:i1, j0:j1])
        np.minimum(D[i0:i1, j0:j1], sub, out=D[i0:i1, j0:j1])
    return D


def board_dist(X, Y):
    return np.minimum.reduce([X, BW - X, Y, BH - Y])


def keepout_dist(X, Y, net):
    """Distance to holes (+ the nut of the U3 tab screw under the board, which only GND may touch)."""
    D = np.full(X.shape, 10.0)
    for (x, y, r) in holes():
        D = np.minimum(D, np.hypot(X - x, Y - y) - (r if net == "GND" else 3.6))
    return D


class Router:
    def __init__(self):
        self.shapes = [s for pd in PADS for s in pad_shapes(pd)] + fixed_tracks()
        self.tracks = [s for s in self.shapes if s.pad is None]
        self.failed = []

    def route_net(self, net, w, order=None):
        """Connect every pad of the router net `net` (a Steiner tree grown pad by pad)."""
        pads = [pd for pd in PADS if pd.net == net]
        if order:
            pads.sort(key=lambda pd: order.index(pd.name) if pd.name in order else 99)
        if len(pads) < 2:
            return
        Dother = dist_field(self.shapes, GXS, GYS, exclude_net=net)
        Dk = keepout_dist(GXS, GYS, net)
        thr = w / 2 + CLR + 0.5 * G * 1.42
        ok = (Dother >= thr) & (board_dist(GXS, GYS) >= w / 2 + EDGE + 0.1) & (Dk >= w / 2 + CLR)
        cost = 1.0 + 1.5 * np.clip((thr + 0.6 - Dother) / 0.6, 0, 1)
        tree = [pads[0]]
        todo = pads[1:]
        while todo:
            own = [s for s in self.shapes if s.net == net]
            Down = dist_field(own, GXS, GYS, reach=1.0)
            # nearest remaining pad to the tree
            todo.sort(key=lambda pd: min(math.hypot(pd.x - t.x, pd.y - t.y) for t in tree))
            if order:
                todo.sort(key=lambda pd: order.index(pd.name) if pd.name in order else 99)
            pd = todo.pop(0)
            lab, _ = ndimage.label(Down <= 0)
            lp = lab[int(round(pd.x / G)), int(round(pd.y / G))]
            if lp and any(lab[int(round(t.x / G)), int(round(t.y / G))] == lp for t in tree):
                tree.append(pd)
                continue
            src_shape = pad_shapes(pd)
            Dsrc = dist_field(src_shape, GXS, GYS, reach=1.0)
            src_mask = Dsrc <= -w / 2 + 1e-9
            if not src_mask.any():
                src_mask[int(round(pd.x / G)), int(round(pd.y / G))] = True
            tl = [lab[int(round(t.x / G)), int(round(t.y / G))] for t in tree]
            tgt_mask = (Down <= -w / 2 + 1e-9) & np.isin(lab, [l for l in tl if l]) & ~src_mask
            allowed = ok | src_mask | tgt_mask
            pts = self._dijkstra(allowed, cost, src_mask, tgt_mask)
            if pts is None:
                self.failed.append((net, pd.name))
                print(f"  ROUTE FAILED: {net} {pd.name}")
                continue
            pts = [(pd.x, pd.y)] + pts[1:]
            pts = self._simplify(pts, allowed)
            pts = fillet(pts, R_FILLET, check=lambda a, b: self._los(a, b, allowed))
            for a, b in zip(pts[:-1], pts[1:]):
                s = Shape(net, "seg", a[0], a[1], b[0], b[1], w)
                self.shapes.append(s)
                self.tracks.append(s)
            tree.append(pd)

    def _dijkstra(self, allowed, cost, src_mask, tgt_mask):
        idx = -np.ones(allowed.shape, np.int64)
        n = int(allowed.sum())
        idx[allowed] = np.arange(n)
        rows, cols, wts = [], [], []
        for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
            a = allowed[max(0, -di):allowed.shape[0] - max(0, di), max(0, -dj):allowed.shape[1] - max(0, dj)]
            b = allowed[max(0, di):, max(0, dj):][:a.shape[0], :a.shape[1]] if dj >= 0 else \
                allowed[max(0, di):, :allowed.shape[1] + dj][:a.shape[0], :a.shape[1]]
            ia = idx[max(0, -di):allowed.shape[0] - max(0, di), max(0, -dj):allowed.shape[1] - max(0, dj)]
            ib = idx[max(0, di):, max(0, dj):][:a.shape[0], :a.shape[1]] if dj >= 0 else \
                idx[max(0, di):, :allowed.shape[1] + dj][:a.shape[0], :a.shape[1]]
            ca = cost[max(0, -di):allowed.shape[0] - max(0, di), max(0, -dj):allowed.shape[1] - max(0, dj)]
            cb = cost[max(0, di):, max(0, dj):][:a.shape[0], :a.shape[1]] if dj >= 0 else \
                cost[max(0, di):, :allowed.shape[1] + dj][:a.shape[0], :a.shape[1]]
            m = a & b
            L = G * (math.sqrt(2) if di and dj else 1.0)
            rows.append(ia[m]); cols.append(ib[m]); wts.append(L * 0.5 * (ca[m] + cb[m]))
        A = sparse.csr_matrix((np.concatenate(wts), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
        src = idx[src_mask & allowed]
        tgt = idx[tgt_mask & allowed]
        if len(src) == 0 or len(tgt) == 0:
            return None
        dist, pred, _ = csgraph.dijkstra(A, directed=False, indices=src, min_only=True, return_predecessors=True)
        t = tgt[np.argmin(dist[tgt])]
        if not np.isfinite(dist[t]):
            return None
        inv = np.argwhere(allowed)
        path = []
        while t >= 0:
            i, j = inv[t]
            path.append((i * G, j * G))
            t = pred[t]
        return path[::-1]

    @staticmethod
    def _los(a, b, allowed):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(L / (G * 0.4)))
        for k in range(n + 1):
            x = a[0] + (b[0] - a[0]) * k / n
            y = a[1] + (b[1] - a[1]) * k / n
            i, j = int(round(x / G)), int(round(y / G))
            if not (0 <= i < GX and 0 <= j < GY) or not allowed[i, j]:
                return False
        return True

    def _simplify(self, pts, allowed):
        def ok(a, b):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(2, int(L / (G * 0.4)))
            for k in range(n + 1):
                x = a[0] + (b[0] - a[0]) * k / n
                y = a[1] + (b[1] - a[1]) * k / n
                if not allowed[min(GX - 1, int(round(x / G))), min(GY - 1, int(round(y / G)))]:
                    return False
            return True
        out = [pts[0]]
        i = 0
        while i < len(pts) - 1:
            j = i + 1
            best = j
            while j < len(pts):
                if ok(pts[i], pts[j]):
                    best = j
                elif j - best > 25:
                    break
                j += 1
            out.append(pts[best])
            i = best
        return out


# routing plan: (router net, width); order matters (the first nets get the straight lines)
ROUTE_PLAN = [(f"PWM{c}", W_SIG) for c in range(16)] + [(f"S{c}", W_SIG) for c in range(16)] + [
    ("+5V", W_5V), ("SDA2", W_SIG), ("SCL", W_SIG), ("SDA", W_SIG), ("VSENSE", W_SIG), ("VBAT", W_T40),
    ("TX", W_SIG), ("RX", W_SIG), ("TX_J", W_SIG), ("BT_TXD", W_SIG), ("BT_RXD", W_SIG),
    ("EYE_L_PWM", W_SIG), ("EYE_R_PWM", W_SIG), ("EYE_R", W_SIG), ("EYE_L", W_SIG),
    ("V6A", 1.5), ("V6B", 1.5), ("PUMP_PWM", W_SIG), ("PUMP_G", W_SIG), ("PUMP_N", 1.2),
]
NET_ORDER = {"+5V": ["U3.3", "J5.1", "C2.1", "U1.27", "U2.28", "C3.1", "R7.2", "R8.2"],
             "VBAT": ["U3.1", "R3.1"]}


# ===================================================================== GND pour + checks
FXS, FYS = None, None


def fine_grid():
    global FXS, FYS
    if FXS is None:
        nx, ny = int(round(BW / F)), int(round(BH / F))
        FXS, FYS = np.meshgrid((np.arange(nx) + 0.5) * F, (np.arange(ny) + 0.5) * F, indexing="ij")
    return FXS, FYS


THERMAL_SKIP = ("J1", "J2", "J3", "J4", "C5", "C6")     # power pads: solid connection


def gnd_pour(shapes):
    X, Y = fine_grid()
    Dother = dist_field(shapes, X, Y, exclude_net="GND", reach=2.0)
    Dk = keepout_dist(X, Y, "GND")
    pour = (Dother >= CLR_POUR + F * 0.71) & (board_dist(X, Y) >= 0.6) & (Dk >= 0.3)
    # thermal reliefs on GND pads of small parts: 0.5 mm gap ring, 4 spokes 0.6 mm wide
    for pd in PADS:
        if pd.net != "GND" or pd.part.ref in THERMAL_SKIP or pd.part.kind == "servo_hdr":
            continue
        for s in pad_shapes(pd):
            x0, y0, x1, y1 = s.bbox()
            i0, i1 = int((x0 - 1) / F), int((x1 + 1) / F) + 1
            j0, j1 = int((y0 - 1) / F), int((y1 + 1) / F) + 1
            d = s.sdf(X[i0:i1, j0:j1], Y[i0:i1, j0:j1])
            spoke = (np.abs(X[i0:i1, j0:j1] - pd.x) < 0.3) | (np.abs(Y[i0:i1, j0:j1] - pd.y) < 0.3)
            ring = (d > 0) & (d < 0.5) & ~spoke
            pour[i0:i1, j0:j1] &= ~ring
    gnd_shapes = [s for s in shapes if s.net == "GND"]
    Dg = dist_field(gnd_shapes, X, Y, reach=0.5)
    copper = pour | (Dg <= 0)
    lab, n = ndimage.label(copper)
    keep = set()
    for pd in PADS:
        if pd.net == "GND":
            l = lab[min(X.shape[0] - 1, int(pd.x / F)), min(X.shape[1] - 1, int(pd.y / F))]
            if l:
                keep.add(l)
    pour &= np.isin(lab, list(keep))
    return pour, lab, keep


def drc(shapes, pour):
    """Exact clearance between copper primitives of different nets; edge; holes. Returns list of violations."""
    errs = []
    X, Y = fine_grid()
    for i, s in enumerate(shapes):
        x0, y0, x1, y1 = s.bbox()
        if min(x0, y0) < EDGE - 1e-6 or x1 > BW - EDGE + 1e-6 or y1 > BH - EDGE + 1e-6:
            errs.append(f"edge: {s.net} {s.kind} {np.round(s.a, 2)}")
    # sampled exact distance: evaluate every shape's SDF field at fine resolution near the others
    nets = sorted(set(electrical(s.net) for s in shapes))
    minclr = {}
    for net in nets:
        mine = [s for s in shapes if electrical(s.net) == net]
        Dm = dist_field(mine, X, Y, reach=1.0)
        inside = Dm <= 0
        if not inside.any():
            continue
        Do = dist_field(shapes, X, Y, exclude_net=net, reach=1.0)
        # a pixel inside my copper has true clearance >= Do(pixel) ... evaluated on the boundary band
        band = inside & (Dm > -F * 1.5)
        c = float(Do[band].min()) if band.any() else 9.0
        minclr[net] = c
        if c < CLR - F:
            k = np.argwhere(band & (Do < CLR - F))[0]
            errs.append(f"clearance {net}: {c:.3f} mm at ({X[k[0], k[1]]:.2f}, {Y[k[0], k[1]]:.2f})")
    # pour vs other copper
    Dn = dist_field(shapes, X, Y, exclude_net="GND", reach=1.0)
    if pour.any():
        pc = float(Dn[pour].min()) + 0.0
        minclr["GND pour"] = pc
        if pc < CLR:
            errs.append(f"pour clearance {pc:.3f}")
    # holes vs copper of other nets
    for (hx, hy, r) in holes():
        for s in shapes:
            if s.net == "GND":
                continue
            d = float(s.sdf(np.array([[hx]]), np.array([[hy]]))[0, 0]) - (3.6 if True else r)
            if d < CLR - 1e-6:
                errs.append(f"hole keep-out ({hx:.1f},{hy:.1f}) vs {s.net}: {d:.2f}")
    return errs, minclr


def connectivity(shapes, pour):
    """Every electrical net: all its pads in one connected copper body (wire links join SDA2 to SDA)."""
    X, Y = fine_grid()
    errs = []
    nets = sorted(set(pd.net for pd in PADS if pd.net and not pd.net.startswith("nc:")))
    groups = {}
    for net in nets:
        mine = [s for s in shapes if s.net == net]
        D = dist_field(mine, X, Y, reach=0.3)
        cu = D <= 0
        if net == "GND":
            cu |= pour
        lab, n = ndimage.label(cu)
        ids = set()
        for pd in PADS:
            if pd.net == net:
                ids.add(int(lab[min(X.shape[0] - 1, int(pd.x / F)), min(X.shape[1] - 1, int(pd.y / F))]))
        groups[net] = ids
        if len(ids) != 1 or 0 in ids:
            bad = [pd.name for pd in PADS if pd.net == net]
            errs.append(f"net {net}: {len(ids)} islands, pads {bad}")
    return errs


def self_test():
    n = BY_REF["U1"]
    p = {pd.num: (round(pd.x, 2), round(pd.y, 2)) for pd in n.pads}
    assert p["1"] == (NANO_U1, NANO_V1), p["1"]
    assert p["15"] == (round(NANO_U1 + 14 * 2.54, 2), NANO_V1), p["15"]
    assert p["16"] == (round(NANO_U1 + 14 * 2.54, 2), round(NANO_V1 + 15.24, 2)), p["16"]
    assert p["30"] == (NANO_U1, round(NANO_V1 + 15.24, 2)), p["30"]
    u2 = {pd.num: (round(pd.x, 2), round(pd.y, 2)) for pd in BY_REF["U2"].pads}
    assert u2["1"] == (U_PCA_A, vi(0)) and u2["28"] == (round(U_PCA_B, 2), vi(0)) and u2["15"] == (round(U_PCA_B, 2), round(vi(13), 2))
    for rn, ucol in (("RN1", U_RN1), ("RN2", U_RN2)):
        for pd in BY_REF[rn].pads:
            if pd.net.startswith("PWM"):
                assert abs(pd.x - ucol) < 1e-6, (rn, pd.num, pd.x)
                c = int(pd.net[3:])
                pca = [q for q in BY_REF["U2"].pads if q.net == pd.net][0]
                assert abs(pca.y - pd.y) < 1e-6, (rn, pd.num, pd.y, pca.y)
            else:
                c = int(pd.net[1:])
                hdr = [q for q in BY_REF[f"J{10 + c}"].pads if q.num == "1"][0]
                assert abs(hdr.y - pd.y) < 1e-6, (rn, pd.num)
    for pd in PADS:                                         # tray ledges: no solder joint on the ledge
        if pd.shape != "hole":
            assert LEDGE + 0.3 <= pd.y - pd.sy / 2 and pd.y + pd.sy / 2 <= BH - LEDGE - 0.3, ("ledge", pd.name, pd.y)
    print("self test OK")


def run(verbose=True):
    t0 = time.time()
    self_test()
    R = Router()
    for net, w in ROUTE_PLAN:
        R.route_net(net, w, NET_ORDER.get(net))
    pour, lab, keep = gnd_pour(R.shapes)
    errs, minclr = drc(R.shapes, pour)
    cerrs = connectivity(R.shapes, pour)
    if verbose:
        print(f"routed in {time.time() - t0:.1f} s; tracks {len(R.tracks)}; failed {R.failed}")
        print("DRC:", "OK" if not errs else errs[:20])
        print("connectivity:", "OK" if not cerrs else cerrs)
        print("min clearance per net:", {k: round(v, 3) for k, v in sorted(minclr.items(), key=lambda kv: kv[1])[:8]})
    return R, pour, errs, cerrs, minclr


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    R, pour, errs, cerrs, minclr = run()
    import pickle
    with open(os.path.join(OUT, "route.pkl"), "wb") as f:
        pickle.dump({"tracks": [(s.net, s.kind, s.a) for s in R.tracks], "pour": pour, "failed": R.failed,
                     "errs": errs, "cerrs": cerrs, "minclr": minclr}, f)
