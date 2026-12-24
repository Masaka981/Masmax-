"""DragonDog main board schematic (A3, PDF + PNG), drawn from the netlist in pcb.py.

Every pin of every symbol gets its net from pcb.PARTS: the label / power symbol at the pin end IS the connection,
so the schematic cannot disagree with the PCB. check() re-reads every drawn label against the netlist.
Off-board parts (eye LEDs D1/D2, HC-05, XL4015 bucks, battery, fuse, switch) are drawn with real wires to
their connectors.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                     # noqa: E402
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch  # noqa: E402

import pcb                                                          # noqa: E402

OUT = pcb.OUT
W, H = 420.0, 297.0
LW = 0.8
BLUE, RED, GREEN, GREY, DARK = "#1d3f8c", "#b3261e", "#1b6e3a", "#777777", "#222222"
DRAWN = []                                                          # (ref, pin, net drawn)
POWER = {"GND", "+5V", "VBAT", "V6A", "V6B"}

fig = ax = None


def T(x, y, s, size=6.5, ha="center", va="center", color=DARK, rot=0, weight="normal", style="normal"):
    ax.text(x, y, s, fontsize=size, ha=ha, va=va, color=color, rotation=rot, weight=weight, style=style,
            family="DejaVu Sans")


def line(pts, color=DARK, lw=LW, ls="-"):
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=lw, ls=ls, solid_capstyle="round")


def dot(x, y):
    ax.add_patch(Circle((x, y), 0.7, color=DARK, zorder=5))


DIRS = {"L": (-1, 0), "R": (1, 0), "U": (0, 1), "D": (0, -1)}


def net_of(ref, pin):
    pd = [q for q in pcb.BY_REF[ref].pads if q.num == str(pin)][0]
    n = pd.net
    if n is None or n.startswith("nc:"):
        return None
    return pcb.electrical(n)


def power_sym(x, y, d, net):
    dx, dy = DIRS[d]
    if net == "GND":
        # ground bars pointing down (or along d)
        if d in ("D", "U", "L", "R"):
            line([(x, y), (x, y - 2.0)])
            line([(x - 2.2, y - 2.0), (x + 2.2, y - 2.0)], lw=1.0)
            line([(x - 1.4, y - 2.8), (x + 1.4, y - 2.8)], lw=1.0)
            line([(x - 0.6, y - 3.6), (x + 0.6, y - 3.6)], lw=1.0)
        return
    col = {"+5V": RED, "VBAT": "#a0522d", "V6A": "#7b1fa2", "V6B": "#7b1fa2"}[net]
    line([(x, y), (x, y + 2.0)], color=col)
    line([(x - 2.0, y + 2.0), (x + 2.0, y + 2.0)], color=col, lw=1.2)
    T(x, y + 3.6, net, 6, color=col, weight="bold")


def label(x, y, d, net, stub=5.0):
    """Wire stub from the pin end in direction d, then a net label (signal) or power symbol."""
    dx, dy = DIRS[d]
    x2, y2 = x + dx * stub, y + dy * stub
    line([(x, y), (x2, y2)])
    if net is None:
        line([(x2 - 1, y2 - 1), (x2 + 1, y2 + 1)], color=GREY)
        line([(x2 - 1, y2 + 1), (x2 + 1, y2 - 1)], color=GREY)
        return
    if net in POWER:
        if net == "GND":
            power_sym(x2, y2, "D", net)
        else:
            power_sym(x2, y2, "U", net)
        return
    ha = "left" if dx > 0 else ("right" if dx < 0 else "center")
    w = 1.55 * len(net) + 2.5
    if dx != 0:
        x0 = x2 if dx > 0 else x2 - w
        ax.add_patch(FancyBboxPatch((x0, y2 - 1.5), w, 3.0, boxstyle="round,pad=0,rounding_size=0.6",
                                    fc="#eef3fb", ec=BLUE, lw=0.6))
        T(x2 + dx * 1.2, y2, net, 6, ha=ha, color=BLUE, weight="bold")
    else:
        ax.add_patch(FancyBboxPatch((x2 - w / 2, y2 + (0 if dy > 0 else -3.0)), w, 3.0,
                                    boxstyle="round,pad=0,rounding_size=0.6", fc="#eef3fb", ec=BLUE, lw=0.6))
        T(x2, y2 + (1.5 if dy > 0 else -1.5), net, 6, color=BLUE, weight="bold")


def pin(ref, num, x, y, d, stub=5.0, name=None, auto=True):
    """Pin end at (x, y); attach the netlist label."""
    net = net_of(ref, num)
    DRAWN.append((ref, str(num), net))
    if auto:
        label(x, y, d, net, stub)
    return net


# ===================================================================== symbols
def ic(ref, value, x, y, w, left, right, pitch=4.0, title=None, top=None, bottom=None):
    """Box with pins: left/right = lists of (num, name) top to bottom (None = gap)."""
    n = max(len(left), len(right))
    h = (n + 1) * pitch
    ax.add_patch(Rectangle((x, y - h), w, h, fc="#fffbe6", ec=DARK, lw=1.0))
    T(x + w / 2, y + 2.2, ref, 7.5, weight="bold")
    T(x + w / 2, y - h - 2.4, value, 6.2, style="italic")
    for k, it in enumerate(left):
        if it is None:
            continue
        num, name = it
        yy = y - (k + 1) * pitch
        line([(x - 4, yy), (x, yy)])
        T(x + 1.0, yy, name, 5.8, ha="left")
        T(x - 2.0, yy + 1.1, str(num), 4.8, color=GREY)
        pin(ref, num, x - 4, yy, "L")
    for k, it in enumerate(right):
        if it is None:
            continue
        num, name = it
        yy = y - (k + 1) * pitch
        line([(x + w, yy), (x + w + 4, yy)])
        T(x + w - 1.0, yy, name, 5.8, ha="right")
        T(x + w + 2.0, yy + 1.1, str(num), 4.8, color=GREY)
        pin(ref, num, x + w + 4, yy, "R")
    return h


def resistor(ref, value, x, y, vertical=True, pins=(1, 2), labels=True, d1=None, d2=None):
    """IEC resistor centred at (x, y); pin pins[0] at top/left."""
    if vertical:
        ax.add_patch(Rectangle((x - 1.3, y - 3.5), 2.6, 7.0, fc="white", ec=DARK, lw=1.0))
        line([(x, y + 3.5), (x, y + 6)])
        line([(x, y - 3.5), (x, y - 6)])
        T(x + 2.4, y + 1.2, ref, 6.2, ha="left", weight="bold")
        T(x + 2.4, y - 1.4, value, 5.8, ha="left")
        if labels:
            pin(ref, pins[0], x, y + 6, d1 or "U")
            pin(ref, pins[1], x, y - 6, d2 or "D")
        return (x, y + 6), (x, y - 6)
    ax.add_patch(Rectangle((x - 3.5, y - 1.3), 7.0, 2.6, fc="white", ec=DARK, lw=1.0))
    line([(x - 3.5, y), (x - 6, y)])
    line([(x + 3.5, y), (x + 6, y)])
    T(x, y + 2.6, f"{ref} {value}", 5.8)
    if labels:
        pin(ref, pins[0], x - 6, y, d1 or "L")
        pin(ref, pins[1], x + 6, y, d2 or "R")
    return (x - 6, y), (x + 6, y)


def capacitor(ref, value, x, y, polar=False, pins=(1, 2), labels=True):
    """Vertical capacitor, pin pins[0] on top (+ for electrolytics)."""
    line([(x, y + 6), (x, y + 1.0)])
    line([(x, y - 6), (x, y - 1.0)])
    line([(x - 3, y + 1.0), (x + 3, y + 1.0)], lw=1.4)
    if polar:
        ax.add_patch(Rectangle((x - 3, y - 1.6), 6, 0.6, fc=DARK, ec=DARK))
        T(x - 3.8, y + 2.6, "+", 7)
    else:
        line([(x - 3, y - 1.0), (x + 3, y - 1.0)], lw=1.4)
    T(x + 4, y + 1.2, ref, 6.2, ha="left", weight="bold")
    T(x + 4, y - 1.4, value, 5.6, ha="left")
    if labels:
        pin(ref, pins[0], x, y + 6, "U")
        pin(ref, pins[1], x, y - 6, "D")
    return (x, y + 6), (x, y - 6)


def connector(ref, value, x, y, pins, side="L", pitch=4.0, labels=True, names=None):
    """Connector box; pins listed top to bottom; wires leave on `side`."""
    n = len(pins)
    h = n * pitch + 2
    ax.add_patch(Rectangle((x - 3, y - h + 1), 6, h, fc="#eef7ee", ec=DARK, lw=1.0))
    T(x, y + 3.0, ref, 7, weight="bold")
    T(x, y - h - 1.0, value, 5.6, style="italic")
    ends = {}
    for k, num in enumerate(pins):
        yy = y - k * pitch - 1
        ax.add_patch(Circle((x, yy), 0.8, fc="white", ec=DARK, lw=0.8))
        xe = x - 7 if side == "L" else x + 7
        line([(x - 3 if side == "L" else x + 3, yy), (xe, yy)])
        T(x + (4.0 if side == "L" else -4.0), yy + (1.3 if names else 0), str(num) if not names else f"{num} {names[k]}", 5.0, color=GREY,
          ha="left" if side == "L" else "right")
        ends[num] = (xe, yy)
        if labels:
            pin(ref, num, xe, yy, side)
    return ends


def block(x0, y0, x1, y1, title):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#8aa0c8", lw=0.8, ls=(0, (4, 2))))
    T(x0 + 2, y1 - 3.2, title, 8, ha="left", color="#2b4a8b", weight="bold")


def led(x, y, ref, value, color="#e0201b"):
    """Vertical LED, anode up."""
    line([(x, y + 6), (x, y + 2)])
    line([(x, y - 6), (x, y - 2)])
    ax.add_patch(Polygon([(x - 2.4, y + 2), (x + 2.4, y + 2), (x, y - 2)], closed=True, fc=color, ec=DARK, lw=0.9))
    line([(x - 2.4, y - 2), (x + 2.4, y - 2)], lw=1.2)
    for k in (0, 1.6):
        line([(x + 2.4, y + 0.4 - k), (x + 4.6, y + 2.2 - k)], lw=0.7, color=color)
        ax.add_patch(Polygon([(x + 4.6, y + 2.2 - k), (x + 3.6, y + 2.0 - k), (x + 4.3, y + 1.3 - k)], closed=True, fc=color, ec=color))
    T(x + 5.5, y - 0.4, ref, 6.2, ha="left", weight="bold")
    T(x + 5.5, y - 2.8, value, 5.6, ha="left")
    return (x, y + 6), (x, y - 6)


# ===================================================================== sheet
def draw():
    global fig, ax
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.add_patch(Rectangle((3, 3), W - 6, H - 6, fill=False, ec=DARK, lw=1.2))

    # ------------------------------------------------------------- A: power
    block(6, 172, 205, 292, "A  POWER: 2S Li-ion -> 2 x XL4015 6 V servo rails + LM2940 5 V logic")
    # battery + BMS + fuse + switch (off-board), wired to J1
    bx, by = 16, 255
    ax.add_patch(Rectangle((bx - 6, by - 14), 16, 26, fc="#f6efe6", ec=DARK, lw=1.0, ls="--"))
    for k in range(2):
        yy = by + 6 - k * 10
        line([(bx - 3, yy), (bx + 7, yy)], lw=1.4)
        line([(bx - 1.2, yy - 2), (bx + 5.2, yy - 2)], lw=2.6)
    T(bx + 2, by + 15, "BT1 2S1P 18650", 5.6, weight="bold")
    T(bx + 2, by - 17, "+ BMS (off-board)", 5.4, style="italic")
    j1 = connector("J1", "BAT 2S, 5.08 screw", 75, 262, [1, 2], side="L", labels=False)
    line([(bx + 2, by + 12), (bx + 2, by + 20), (40, by + 20)])
    ax.add_patch(Rectangle((40, by + 18.6), 8, 2.8, fc="white", ec=DARK, lw=0.9))
    line([(40, by + 20), (48, by + 20)], lw=0.6)
    T(44, by + 24, "F1 15 A", 5.6, weight="bold")
    line([(48, by + 20), (53, by + 20)])
    line([(53, by + 20), (58, by + 22.5)], lw=1.1)
    dot(53, by + 20)
    ax.add_patch(Circle((58.5, by + 20), 0.6, fc="white", ec=DARK))
    T(56, by + 26, "SW DD-B31 >=15 A", 5.4, weight="bold")
    line([(59, by + 20), (64, by + 20), (64, j1[1][1]), (j1[1][0], j1[1][1])])
    line([(bx + 2, by - 14), (bx + 2, by - 18), (62, by - 18), (62, j1[2][1]), (j1[2][0], j1[2][1])])
    DRAWN.append(("J1", "1", "VBAT")); DRAWN.append(("J1", "2", "GND"))
    T(64.5, j1[1][1] + 1.6, "VBAT", 5.6, color="#a0522d", weight="bold", ha="left")
    T(46, 250, "6.0-8.4 V", 5.4, color=GREY)
    T(30, by - 22, "DC jack -> BMS charge input (doc 08)", 5.2, color=GREY)
    # J1 board side
    line([(78, j1[1][1]), (86, j1[1][1])]); line([(78, j1[2][1]), (86, j1[2][1])])
    label(86, j1[1][1], "R", "VBAT", 2)
    label(86, j1[2][1], "R", "GND", 2)
    # J2 -> bucks -> J3/J4
    j2 = connector("J2", "BUCK IN, 5.08 screw", 108, 279, [1, 2, 3, 4], side="L")
    for k, nm in enumerate(("A", "B")):
        xb, yb = 130, 270 - k * 34
        ax.add_patch(Rectangle((xb, yb - 13), 30, 18, fc="#f2f2f8", ec=DARK, lw=1.0, ls="--"))
        T(xb + 15, yb + 1.5, f"XL4015 buck {nm}", 6.2, weight="bold")
        T(xb + 15, yb - 3.0, "set 6.0 V (PROV)", 5.6)
        T(xb + 15, yb - 7.5, "off-board, shelf", 5.2, style="italic", color=GREY)
        T(xb + 15, yb - 11.0, "IN+  IN-   OUT+  OUT-", 4.8, color=GREY)
        line([(111, j2[1 + 2 * k][1]), (118 + 3 * k, j2[1 + 2 * k][1]), (118 + 3 * k, yb - 15), (xb + 2.5, yb - 15), (xb + 2.5, yb - 13)], color=GREY)
    T(118, 284, "cable", 5, color=GREY)
    # J3 / J4 + bulk caps
    for k, (ref, cref, rail) in enumerate((("J3", "C5", "V6A"), ("J4", "C6", "V6B"))):
        xj, yj = 182, 272 - k * 34
        e = connector(ref, f"BUCK {'AB'[k]} OUT 6V", xj, yj, [1, 2], side="R", labels=False)
        line([(165, yj - 1), (xj - 3, yj - 1)], color=GREY)
        line([(165, yj - 5), (xj - 3, yj - 5)], color=GREY)
        T(163, yj - 3, "OUT", 5, color=GREY, ha="right")
        for num in (1, 2):
            pin(ref, num, e[num][0], e[num][1], "R", stub=4)
        capacitor(cref, "1000u 10V", 199, yj - 10, polar=True)
    T(182, 210, "front rail V6A: servo ch 0-7\nrear rail V6B: servo ch 8-15", 5.4, color=GREY)
    # LM2940
    xr, yr = 60, 214
    ax.add_patch(Rectangle((xr, yr - 8), 22, 14, fc="#fffbe6", ec=DARK, lw=1.0))
    T(xr + 11, yr + 8.3, "U3", 7.5, weight="bold")
    T(xr + 11, yr - 11, "LM2940CT-5.0 (LDO, PROV)", 5.6, style="italic")
    T(xr + 3, yr, "IN", 5.8, ha="left"); T(xr + 19, yr, "OUT", 5.8, ha="right"); T(xr + 11, yr - 5.6, "GND", 5.8)
    line([(xr - 4, yr), (xr, yr)]); pin("U3", 1, xr - 4, yr, "L", stub=12)
    line([(xr + 22, yr), (xr + 26, yr)]); pin("U3", 3, xr + 26, yr, "R", stub=14)
    line([(xr + 11, yr - 8), (xr + 11, yr - 12)]); pin("U3", 2, xr + 11, yr - 12, "D", stub=3)
    capacitor("C1", "470n", 36, 200)
    capacitor("C2", "47u 16V", 112, 200, polar=True)
    T(60, 184, "5 V logic: Nano (5V pin), PCA9685, HC-05, pull-ups, eye LEDs.  Dropout 0.5 V: 5.0 V down to a 5.5 V pack.", 5.2, color=GREY, ha="left")

    # ------------------------------------------------------------- B: MCU
    left = [(2, "D0/RX"), (1, "D1/TX"), (5, "D2"), (6, "D3"), (7, "D4"), (8, "D5 ~"), (9, "D6 ~"), (10, "D7"),
            (11, "D8"), (12, "D9"), (13, "D10"), (14, "D11"), (15, "D12"), (16, "D13")]
    right = [(19, "A0"), (20, "A1"), (21, "A2"), (22, "A3"), (23, "A4/SDA"), (24, "A5/SCL"), (25, "A6"), (26, "A7"),
             None, (27, "5V"), (17, "3V3"), (30, "VIN"), (18, "AREF"), (3, "RST"), (28, "RST"), (4, "GND"), (29, "GND")]
    block(210, 172, 330, 292, "B  CONTROLLER")
    ic("U1", "Arduino Nano V3 (on 2 x 15 sockets)", 248, 282, 34, left, right, pitch=5.6)
    T(270, 176.5, "pin 29 GND is joined to pin 4 on the Nano (not used on the PCB)", 5.0, color=GREY)

    # ------------------------------------------------------------- C: battery sense + Bluetooth + eyes (left column)
    block(6, 96, 205, 168, "C  BLUETOOTH HC-05 (on the shelf) + BATTERY SENSE")
    jx, jy = 40, 152
    jp = [(1, "RX"), (2, "BT_TXD"), (3, "TX"), (4, "TX_J")]
    ax.add_patch(Rectangle((jx - 6, jy - 18), 16, 22, fc="#eef7ee", ec=DARK, lw=1.0))
    T(jx + 2, jy + 6.5, "JP1", 7, weight="bold")
    T(jx + 2, jy - 21, "2 x 2 header + 2 shunts", 5.4, style="italic")
    for k, (a, b) in enumerate(((1, 2), (3, 4))):
        yy = jy - 4 - k * 10
        ax.add_patch(Circle((jx - 2, yy), 0.8, fc="white", ec=DARK)); ax.add_patch(Circle((jx + 6, yy), 0.8, fc="white", ec=DARK))
        ax.add_patch(Rectangle((jx - 3.2, yy - 1.6), 10.4, 3.2, fill=False, ec=RED, lw=0.9))
        line([(jx - 6, yy), (jx - 2.8, yy)]); line([(jx + 6.8, yy), (jx + 10, yy)])
        pin("JP1", a, jx - 6, yy, "L", stub=4)
        if b == 2:
            pin("JP1", b, jx + 10, yy, "R", stub=4)
        else:
            DRAWN.append(("JP1", "4", net_of("JP1", 4)))
            line([(jx + 10, yy), (64, yy)])
            e1, e2 = resistor("R1", "1k", 70, yy, vertical=False, labels=False)
            DRAWN.append(("R1", "1", net_of("R1", 1))); DRAWN.append(("R1", "2", net_of("R1", 2)))
            line([(76, yy), (84, yy)]); dot(84, yy)
            resistor("R2", "2k2", 84, yy - 10, pins=(2, 1), labels=False)
            line([(84, yy - 4), (84, yy)])
            DRAWN.append(("R2", "2", net_of("R2", 2)))
            pin("R2", 1, 84, yy - 16, "D", stub=2)
            line([(84, yy), (94, yy)])
            label(94, yy, "R", "BT_RXD", 1.5)
            T(77, yy - 22, "5 V -> 3.4 V on the HC-05 RXD", 5.0, color=GREY)
    T(jx + 2, jy - 26, "fitted: HC-05 on D0/D1\nremove both for USB upload", 5.2, color=GREY)
    e = connector("J5", "1 x 4 header", 122, 160, [1, 2, 3, 4], side="L", labels=False, names=["5V", "GND", "RXD", "TXD"], pitch=6.0)
    pin("J5", 1, e[1][0], e[1][1], "L", stub=3)
    pin("J5", 2, e[2][0], e[2][1], "L", stub=3)
    pin("J5", 3, e[3][0], e[3][1], "L", stub=3)
    pin("J5", 4, e[4][0], e[4][1], "L", stub=3)
    # HC-05 module (off-board)
    ax.add_patch(Rectangle((140, 118), 26, 44, fc="#e8eefc", ec=DARK, lw=1.0, ls="--"))
    T(153, 164.5, "HC-05 (ZS-040)", 6.4, weight="bold")
    T(153, 115, "off-board, shelf cradle", 5.2, style="italic", color=GREY)
    for k, nm in enumerate(("VCC", "GND", "RXD", "TXD")):
        yy = e[k + 1][1]
        line([(125, yy), (140, yy)], color=GREY)
        T(142, yy, nm, 5.6, ha="left")
    T(131, 154, "4-way cable", 5, color=GREY)
    # battery sense
    sx, sy = 186, 150
    e1, e2 = resistor("R3", "20k", sx, sy, labels=False)
    pin("R3", 1, sx, sy + 6, "U", stub=2)
    DRAWN.append(("R3", "2", net_of("R3", 2)))
    line([(sx, sy - 6), (sx, sy - 10)]); dot(sx, sy - 10)
    resistor("R4", "10k", sx, sy - 18, pins=(2, 1), labels=False)
    DRAWN.append(("R4", "2", net_of("R4", 2)))
    line([(sx, sy - 10), (sx, sy - 12)])
    pin("R4", 1, sx, sy - 24, "D", stub=2)
    line([(sx, sy - 10), (sx - 10, sy - 10)]); dot(sx - 10, sy - 10)
    capacitor("C4", "100n", sx - 10, sy - 18, pins=(2, 1), labels=False)
    DRAWN.append(("C4", "2", net_of("C4", 2)))
    line([(sx - 10, sy - 12), (sx - 10, sy - 10)])
    pin("C4", 1, sx - 10, sy - 24, "D", stub=2)
    line([(sx - 10, sy - 10), (sx - 16, sy - 10)])
    label(sx - 16, sy - 10, "L", "VSENSE", 2)
    T(sx - 6, 104, "A0 = VBAT / 3\n(8.4 V -> 2.80 V)", 5.2, color=GREY)

    block(6, 34, 205, 92, "D  EYES: two red 5 mm LEDs in the head eye sockets (PWM D5 / D6)")
    for k, (rref, lref, side, pwm) in enumerate((("R5", "D1", "LEFT eye", "D5"), ("R6", "D2", "RIGHT eye", "D6"))):
        ey = 78 - k * 22
        resistor(rref, "330R", 40, ey, vertical=False, labels=False)
        pin(rref, 1, 34, ey, "L", stub=4)
        DRAWN.append((rref, "2", net_of(rref, 2)))
        line([(46, ey), (70 if k == 0 else 60, ey)])
        T(58, ey + 2.2, net_of(rref, 2), 5.6, color=BLUE, weight="bold")
    e = connector("J6", "1 x 3 header", 74, 79, [2, 1, 3], side="L", labels=False, names=["EYE_L", "EYE_R", "GND"])
    # wires from R5/R6 into J6 pins 2 (EYE_L) and 1 (EYE_R)
    line([(46, 56), (60, 56), (60, e[1][1]), (e[1][0], e[1][1])])
    line([(70, 78), (70, e[2][1]), (e[2][0], e[2][1])]) if abs(e[2][1] - 78) > 0.1 else None
    pin("J6", 3, e[3][0], e[3][1], "L", stub=3)
    DRAWN.append(("J6", "1", net_of("J6", 1))); DRAWN.append(("J6", "2", net_of("J6", 2)))
    # head cable + LEDs
    ax.add_patch(Rectangle((120, 40), 70, 44, fc="#fff1f0", ec=RED, lw=1.0, ls="--"))
    T(155, 87, "HEAD (off-board): eye sockets, 5 mm LED holes", 6.0, color=RED, weight="bold")
    T(155, 43, "3 cores of the head cable through the yoke + left-cheek slot", 5.2, color=GREY)
    for k, (ref, nm) in enumerate((("D1", "LEFT eye"), ("D2", "RIGHT eye"))):
        xl = 170 - k * 30
        a, c = led(xl, 64, ref, "LED red 5 mm")
        T(xl, 76.5, nm, 5.6, color=RED)
        DRAWN.append((ref, "A", pcb.electrical([q for q in pcb.BY_REF[ref].pads if q.num == "A"][0].net)))
        DRAWN.append((ref, "K", "GND"))
        line([(xl, 50), (xl, c[1]), ])
    line([(77, e[2][1]), (170, e[2][1]), (170, 70)], color=DARK)
    line([(77, e[1][1]), (140, e[1][1]), (140, 70)], color=DARK)
    line([(77, e[3][1]), (100, e[3][1]), (100, 50), (170, 50)], color=DARK)
    dot(140, 50)
    T(104, e[2][1] + 1.6, "EYE_L", 5.2, color=BLUE)
    T(104, e[1][1] + 1.6, "EYE_R", 5.2, color=BLUE)
    T(110, 51.6, "GND", 5.2, color=GREY)
    T(155, 47, "I = (5.0 - 2.0 V) / 330 = 9 mA per eye; PWM brightness", 5.2, color=GREY)

    # ------------------------------------------------------------- E: PCA9685
    block(335, 150, 416, 292, "E  SERVO DRIVER")
    pl = [(28, "VDD"), (27, "SDA"), (26, "SCL"), (23, "/OE"), (25, "EXTCLK"), (1, "A0"), (2, "A1"), (3, "A2"),
          (4, "A3"), (5, "A4"), (24, "A5"), (14, "VSS")]
    pr = [(6 + c if c < 8 else 7 + c, f"LED{c}") for c in range(16)]
    ic("U2", "PCA9685PW on DIP-28 adapter, addr 0x40", 362, 282, 26, pl, pr, pitch=5.0)
    capacitor("C3", "100n", 350, 186)
    resistor("R7", "4k7", 342, 168, pins=(2, 1), d1="U", d2="D")
    resistor("R8", "4k7", 360, 168, pins=(2, 1), d1="U", d2="D")
    T(375, 158, "W1 wire link joins the two SDA tracks\n(single layer: SDA crosses SCL)", 5.0, color=GREY)
    DRAWN.append(("W1", "1", net_of("W1", 1))); DRAWN.append(("W1", "2", net_of("W1", 2)))

    # ------------------------------------------------------------- F: servo outputs
    block(210, 6, 416, 117, "F  SERVO OUTPUTS: 2 x 8 x 220R series + 16 headers (S, V+, GND)")
    for g, (rn, chans, x0) in enumerate((("RN1", range(0, 8), 222), ("RN2", range(8, 16), 318))):
        ax.add_patch(Rectangle((x0 + 8, 14), 20, 94.5, fc="#fffbe6", ec=DARK, lw=1.0, ls="-"))
        T(x0 + 18, 110.5, rn, 7.5, weight="bold")
        T(x0 + 18, 11.0, "4116R-2-221 (8 x 220R)", 5.4, style="italic")
        for k, c in enumerate(chans):
            yy = 106 - k * 11.5
            pw = [q for q in pcb.BY_REF[rn].pads if q.net == f"PWM{c}"][0]
            sp = [q for q in pcb.BY_REF[rn].pads if q.net == f"S{c}"][0]
            ax.add_patch(Rectangle((x0 + 14.5, yy - 1.1), 7, 2.2, fc="white", ec=DARK, lw=0.9))
            line([(x0 + 4, yy), (x0 + 14.5, yy)]); line([(x0 + 21.5, yy), (x0 + 36, yy)])
            T(x0 + 10, yy + 1.2, pw.num, 4.8, color=GREY); T(x0 + 26, yy + 1.2, sp.num, 4.8, color=GREY)
            pin(rn, pw.num, x0 + 4, yy, "L", stub=3)
            DRAWN.append((rn, sp.num, f"S{c}"))
            # header
            hx = x0 + 52
            ref = f"J{10 + c}"
            ax.add_patch(Rectangle((hx - 3, yy - 9), 6, 11, fc="#eef7ee", ec=DARK, lw=0.9))
            for m, num in enumerate((1, 2, 3)):
                ym = yy - m * 3.5
                ax.add_patch(Circle((hx, ym), 0.7, fc="white", ec=DARK, lw=0.7))
                T(hx - 1.6, ym, "S+-"[m], 4.8, color=GREY, ha="right")
            line([(x0 + 36, yy), (hx - 0.7, yy)])
            DRAWN.append((ref, "1", f"S{c}"))
            T(x0 + 41, yy + 1.4, f"S{c}", 5, color=BLUE)
            line([(hx + 0.7, yy - 3.5), (hx + 8, yy - 3.5)])
            pin(ref, 2, hx + 8, yy - 3.5, "R", stub=0.01)
            line([(hx + 0.7, yy - 7.0), (hx + 6, yy - 7.0)])
            DRAWN.append((ref, "3", "GND"))
            if k == 7 or True:
                line([(hx + 6, yy - 7.0), (hx + 6, yy - 8.2)])
                line([(hx + 4.6, yy - 8.2), (hx + 7.4, yy - 8.2)], lw=1.0)
                line([(hx + 5.2, yy - 8.9), (hx + 6.8, yy - 8.9)], lw=1.0)
            T(hx + 16, yy + 0.4, f"{ref}  ch {c}", 5.6, ha="left", weight="bold")
            T(hx + 16, yy - 3.6, pcb.CH_FUNC[c], 5.4, ha="left", color=GREY)

    # ------------------------------------------------------------- G: pump driver (PROV)
    block(210, 120, 330, 170, "G  PUMP DRIVER (PROV): low-side N-MOSFET, gate from A1")
    by = 140
    resistor("R9", "100R", 236, by, vertical=False, labels=False)
    pin("R9", 1, 230, by, "L", stub=3)
    DRAWN.append(("R9", "2", net_of("R9", 2)))
    line([(242, by), (258, by)]); dot(248, by)
    T(252, by + 1.6, "PUMP_G", 5.0, color=BLUE)
    resistor("R10", "100k", 248, by - 8, labels=False)
    DRAWN.append(("R10", "1", net_of("R10", 1)))
    pin("R10", 2, 248, by - 14, "D", stub=1.5)
    # Q1 N-channel enhancement MOSFET (gate bar, broken channel, arrow in, source tied to body)
    gx, cx, lx = 258, 260, 262.5
    line([(gx, by - 4), (gx, by + 4)], lw=1.2)
    for y0 in (by + 2.5, by, by - 2.5):
        line([(cx, y0 - 1.0), (cx, y0 + 1.0)], lw=1.4)
    line([(cx, by + 2.5), (lx, by + 2.5), (lx, by + 12)])
    line([(cx, by - 2.5), (lx, by - 2.5), (lx, by - 10)])
    line([(cx, by), (lx, by), (lx, by - 2.5)])
    ax.add_patch(Polygon([(cx + 0.2, by), (cx + 1.6, by + 0.8), (cx + 1.6, by - 0.8)], closed=True, fc=DARK, ec=DARK))
    T(lx + 2.5, by + 2.2, "Q1", 6.4, ha="left", weight="bold")
    T(lx + 2.5, by - 0.4, "IRLU024N", 5.6, ha="left")
    T(lx + 2.5, by - 2.9, "I-PAK, logic level", 5.0, ha="left", color=GREY)
    T(gx - 1.0, by + 5.2, "G", 4.8, color=GREY); T(lx + 1.2, by + 9.5, "D", 4.8, color=GREY); T(lx + 1.2, by - 8.0, "S", 4.8, color=GREY)
    DRAWN.append(("Q1", "1", net_of("Q1", 1))); DRAWN.append(("Q1", "2", net_of("Q1", 2)))
    pin("Q1", 3, lx, by - 10, "D", stub=1.5)
    # drain -> J7.2 (PUMP-), flyback diode D3 to V6A, J7.1 = PUMP+
    e = connector("J7", "1 x 2 header", 305, 161, [1, 2], side="L", pitch=8, labels=False, names=["PUMP+", "PUMP-"])
    line([(lx, by + 12), (e[2][0], e[2][1])])
    dot(282, e[2][1])
    T(270, e[2][1] + 1.6, "PUMP_N", 5.0, color=BLUE)
    line([(e[1][0], e[1][1]), (276, e[1][1])])
    dot(282, e[1][1])
    power_sym(276, e[1][1], "U", "V6A")
    DRAWN.append(("J7", "1", net_of("J7", 1))); DRAWN.append(("J7", "2", net_of("J7", 2)))
    dy0 = (e[1][1] + e[2][1]) / 2
    line([(282, e[2][1]), (282, dy0 - 1.6)]); line([(282, dy0 + 1.6), (282, e[1][1])])
    ax.add_patch(Polygon([(280, dy0 - 1.6), (284, dy0 - 1.6), (282, dy0 + 1.6)], closed=True, fc="white", ec=DARK, lw=0.9))
    line([(280, dy0 + 1.6), (284, dy0 + 1.6)], lw=1.2)
    T(285, dy0 + 0.6, "D3", 6.2, ha="left", weight="bold"); T(285, dy0 - 1.8, "1N5819", 5.4, ha="left")
    DRAWN.append(("D3", "1", net_of("D3", 1))); DRAWN.append(("D3", "2", net_of("D3", 2)))
    # pump motor (off-board)
    line([(308, e[1][1]), (319, e[1][1]), (319, dy0 + 3.2)], color=GREY)
    line([(308, e[2][1]), (319, e[2][1]), (319, dy0 - 3.2)], color=GREY)
    ax.add_patch(Circle((319, dy0), 3.2, fc="#e8f3fc", ec=DARK, lw=1.0, ls="--"))
    T(319, dy0, "M", 6.5, weight="bold")
    T(319, e[2][1] - 4.2, "6 V pump\n(off-board)", 5.0, color=GREY)
    T(268, 129, "A1 = software PWM 977 Hz (Timer2 ISR)\nsoft start, run-time limit, off at VBAT low\npump current <= 1 A (PROV)", 5.0,
      color=GREY, ha="left")

    # ------------------------------------------------------------- notes + title block
    ax.add_patch(Rectangle((6, 6), 199, 25, fill=False, ec=DARK, lw=1.0))
    T(9, 27, "NOTES", 6.5, ha="left", weight="bold")
    notes = ["1. Single-layer PCB (bottom copper), all parts THT on top. 105 x 70 mm (GIVEN). Net labels with the same name are connected.",
             "2. Servo channel map changed for the PCB (front header row = ch 0-7, rear = ch 8-15): firmware CH table updated.",
             "3. PROV: LM2940 logic LDO, PCA9685 on a DIP-28 adapter, 220R networks, 1000 uF rail caps, F1 15 A, pin choices D5/D6/A0/A1, pump driver (G).",
             "4. Servo current returns through J3/J4 GND straight to the bucks; logic GND joins at the board pour.",
             "5. No zero-backlash claim applies here; servo supply 6.0 V set on each XL4015 before connecting servos."]
    for k, s in enumerate(notes):
        T(9, 23 - k * 4.0, s, 5.0, ha="left")
    ax.add_patch(Rectangle((6, 6), 199, 25, fill=False, ec=DARK, lw=1.0))
    # title block (bottom of column B area is used by F) -> put it at the right bottom of block A? use free area top of F
    tb = (210, 150 - 0)
    return fig


def title_block():
    x0, y0 = 6, 6
    ax.add_patch(Rectangle((W - 120, H - 1), 1, 1, fill=False, ec="white"))


def check():
    """Every drawn pin label must match the netlist; every on-board pad must have been drawn."""
    errs = []
    drawn = {}
    for ref, num, net in DRAWN:
        drawn[(ref, num)] = net
        pd = [q for q in pcb.BY_REF[ref].pads if q.num == num]
        if not pd:
            errs.append(f"{ref}.{num}: no such pin")
            continue
        n = pd[0].net
        n = None if (n is None or n.startswith("nc:")) else pcb.electrical(n)
        if n != net:
            errs.append(f"{ref}.{num}: drawn {net}, netlist {n}")
    for p in pcb.PARTS:
        for pd in p.pads:
            if pd.shape == "hole":
                continue
            if (p.ref, pd.num) not in drawn:
                errs.append(f"{p.ref}.{pd.num} ({pd.net}) not on the schematic")
    return errs


def main():
    os.makedirs(OUT, exist_ok=True)
    f = draw()
    # title block in the free strip at the bottom right of block B
    ax.add_patch(Rectangle((6, 6), 1, 1, fill=False, ec="white", lw=0))
    x0, y0 = 210, 150
    errs = check()
    ax.add_patch(Rectangle((332, 3.5), 0, 0))
    T(203, 27, "DragonDog main board rev 2 - schematic (A3)", 8, ha="right", weight="bold")
    T(203, 6.8 + 0.0, f"DragonDog project | sheet 1/1 | from the PCB netlist (pcb.py) | netlist check: {'OK' if not errs else str(len(errs)) + ' errors'}",
      4.6, ha="right", color=GREY, va="bottom")
    f.savefig(os.path.join(OUT, "DragonDog_MainBoard_schematic.pdf"))
    f.savefig(os.path.join(OUT, "DragonDog_MainBoard_schematic.png"), dpi=170)
    plt.close(f)
    print("schematic check:", "OK" if not errs else errs)
    return errs


if __name__ == "__main__":
    main()
