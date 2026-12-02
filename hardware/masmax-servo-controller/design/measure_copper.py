#!/usr/bin/python3
"""
Measure the narrowest cross-section of the high-current copper pours on the
FILLED zones of the routed PCB (after clearances, pad knock-outs, holes).
Writes outputs/reports/copper_widths.json, used by calc.py.
"""
import json
import os

import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "kicad", "masmax_servo_controller.kicad_pcb")
OUT = os.path.join(HERE, "..", "outputs", "reports", "copper_widths.json")
OX, OY = 100.0, 50.0


def rings(board, net, layer):
    res = []
    for z in board.Zones():
        if z.GetNetname() != net or not z.IsOnLayer(layer):
            continue
        ps = z.GetFilledPolysList(layer)
        for i in range(ps.OutlineCount()):
            for ring in [ps.Outline(i)] + [ps.Hole(i, h) for h in
                                            range(ps.HoleCount(i))]:
                res.append([(P.ToMM(ring.CPoint(j).x) - OX,
                             P.ToMM(ring.CPoint(j).y) - OY)
                            for j in range(ring.PointCount())])
    return res


def cut(rs, a, b, vertical, c):
    """Copper length on the line x=c (vertical) or y=c between a and b."""
    xs = []
    for r in rs:
        for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
            if vertical:
                if (x1 <= c < x2) or (x2 <= c < x1):
                    xs.append(y1 + (c - x1) * (y2 - y1) / (x2 - x1))
            else:
                if (y1 <= c < y2) or (y2 <= c < y1):
                    xs.append(x1 + (c - y1) * (x2 - x1) / (y2 - y1))
    xs.sort()
    tot = 0.0
    for s, e in zip(xs[0::2], xs[1::2]):
        tot += max(0.0, min(e, b) - max(s, a))
    return tot


def scan(rs, a, b, vertical, c0, c1, step=0.05):
    best = None
    c = c0
    while c <= c1:
        w = cut(rs, a, b, vertical, c)
        if best is None or w < best[0]:
            best = (w, c)
        c += step
    return best


def main():
    b = P.LoadBoard(PCB)
    P.ZONE_FILLER(b).Fill(b.Zones())
    v6 = rings(b, "+6V", P.F_Cu)
    vin = rings(b, "VIN_RAW", P.F_Cu)
    gnd = rings(b, "GND", P.B_Cu)
    res = {
        # servo bus: vertical cuts through the band above the GND pins,
        # from the corridor to the last connector
        "bus_6v": scan(v6, 0.0, 12.6, True, 50.0, 100.0),
        # corridor F1 -> bus: horizontal cuts
        "corridor_6v": scan(v6, 29.0, 51.0, False, 16.6, 26.0),
        # VIN_RAW: vertical cuts between the XT60 pad and the fuse pads
        "vin_raw": scan(vin, 17.0, 28.0, True, 19.2, 22.6),
        # bottom GND plane: vertical cuts across the whole board
        "gnd_plane": scan(gnd, 0.0, 81.0, True, 5.0, 105.0, 0.25),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({k: {"width_mm": round(v[0], 2), "at_mm": round(v[1], 2)}
               for k, v in res.items()}, open(OUT, "w"), indent=2)
    for k, v in res.items():
        print("%-12s narrowest %.2f mm at %.2f mm" % (k, v[0], v[1]))


if __name__ == "__main__":
    main()
