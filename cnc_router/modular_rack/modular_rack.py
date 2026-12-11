"""Modular 3D-printed helical rack m2 (same tooth form as BP-09 / the test rack): pieces of at most 300 mm that line up
end to end to any length, with continuous pitch across every joint.

How it works
- Every piece is a whole number of transverse pitches long (pt = pi*mn/cos(beta) = 6.6868 mm). The helical tooth
  pattern repeats every pt, so pieces placed shoulder to shoulder continue the pitch exactly.
- Joint: dovetail tongue on the +X end, dovetail socket in the -X end of the next piece, below the tooth roots
  (teeth are not cut). The dovetail profile lies in the side face (X-Y) and runs across the face width (Z), so the
  piece prints on its side with no overhang. Slide the next piece on sideways (along Z) until the end wall of its
  socket stops on the tongue: faces flush. The dovetail fixes height and stops the pieces pulling apart; along X the
  joint can open 0..~0.7 mm, so you set the exact pitch with the joint gauge, then tighten the bolts.
- Print orientation: on the side face (z = 0 down), teeth horizontal -> tooth profile in the layer plane.
- Piece types: S = start (plain left end, tongue), M = middle (socket, tongue), E = end (socket, plain right end),
  X = single piece (both ends plain). Max 300 mm including the tongue -> S/M up to 43 teeth, E/X up to 44 teeth.
- Mounting: M5 heat-set inserts in the back face, and D5.5 through holes across the face width (counterbored) for
  bolting to the side of a bar - use either.

Usage (from cnc_router/modular_rack):
  python3 modular_rack.py                      -> standard set (S43, M43, E43, gauge) RH + LH, example plans, renders
  python3 modular_rack.py --length 2500        -> plan + STL for a 2500 mm rack (RH), in plans/L2500_RH/
  python3 modular_rack.py --length 1800 --hand LH --max 250
"""
import os, sys, math, argparse, json
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad")); sys.path.insert(0, os.path.join(HERE, "..", "test_gearbox"))
import params as P

# ------------------------------------------------------------------ tooth / section parameters (match BP-09)
MN, BETA = P.PINION["mn"], math.radians(P.PINION["helix_deg"])
ALPHA_T = math.degrees(math.atan(math.tan(math.radians(20)) / math.cos(BETA)))
PT = math.pi * MN / math.cos(BETA)               # 6.6868 transverse pitch
W, RPL = P.RACK["W"], P.RACK["pitch_from_back"]   # 24 x 24 section, pitch line 22 from the back face
Y_ROOT, Y_TIP = RPL - 1.25 * MN, RPL + MN          # 19.5 / 24
BL = 0.12                                           # tooth thinning for print tolerance (mm)
# joint: dovetail profile in the X-Y plane (centred at Y_DT, below the roots), prismatic along Z from 0 to Z_STOP
TL = 10.0                                           # tongue length beyond the shoulder
Y_DT = 8.5                                          # dovetail centre height above the back face (root at 19.5)
W_ROOT, W_TIP = 4.0, 6.0                            # tongue half-height at the shoulder / at the tip (11.3 deg flanks): y 2.5..14.5 at the tip
CLR = 0.15                                          # clearance per flank; tip clearance 0.3
Z_STOP = W - 2.0                                    # socket closed for the last 2 mm of the face width = slide stop
MAX_LEN = 300.0

def box(x0, y0, z0, x1, y1, z1): return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def profile(n, extra=6):
    t = math.tan(math.radians(ALPHA_T)); w0 = (PT / 2 - BL) / 2
    pts = [(-extra * PT, 0)]
    for k in range(-extra, n + extra):
        xc = (k + 0.5) * PT
        pts += [(xc - w0 - (RPL - Y_ROOT) * t, Y_ROOT), (xc - w0 + (Y_TIP - RPL) * t, Y_TIP),
                (xc + w0 - (Y_TIP - RPL) * t, Y_TIP), (xc + w0 + (RPL - Y_ROOT) * t, Y_ROOT)]
    pts.append(((n + extra) * PT, 0))
    return pts

def toothed_bar(n, hand):
    """Rack along X from 0 to n*PT, back face y = 0, teeth +Y, face width z 0..W. hand +1 = RH."""
    pr = profile(n); sh = hand * W * math.tan(BETA)
    w0 = cq.Workplane("XY").polyline(pr).close()
    w1 = cq.Workplane("XY").workplane(offset=W).polyline([(x + sh, y) for x, y in pr]).close()
    s = cq.Workplane("XY").add(cq.Solid.makeLoft([w0.wires().val(), w1.wires().val()], True))
    return s.intersect(box(0, -1, 0, n * PT, Y_TIP + 1, W))

def dovetail(x_shoulder, grow=0.0, extra_len=0.0, z0=0.0, z1=Z_STOP):
    """Tongue (or socket with grow/extra_len): profile in X-Y from the shoulder to the tip, extruded along Z z0..z1."""
    k = (W_TIP - W_ROOT) / TL
    pts = [(x_shoulder - 0.01, Y_DT - W_ROOT - grow), (x_shoulder + TL + extra_len, Y_DT - W_TIP - grow - k * extra_len),
           (x_shoulder + TL + extra_len, Y_DT + W_TIP + grow + k * extra_len), (x_shoulder - 0.01, Y_DT + W_ROOT + grow)]
    return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0))

def holes_x(L):
    """Insert positions along the piece: 20 mm from each end, spacing <= 90."""
    k = max(1, math.ceil((L - 40) / 90))
    return [20 + i * (L - 40) / k for i in range(k + 1)]

def piece(n, kind, hand=+1):
    """kind: 'S', 'M', 'E' or 'X'. Returns the solid (left shoulder at x = 0)."""
    L = n * PT
    r = toothed_bar(n, hand)
    if kind in ("S", "M"):
        r = r.union(dovetail(L))
    if kind in ("M", "E"):
        r = r.cut(dovetail(0.0, grow=CLR, extra_len=0.3, z0=-1.0, z1=Z_STOP))
    hx = holes_x(L)
    for x in hx:                                                    # M5 heat-set inserts in the back face, D6.4 x 10
        r = r.cut(cq.Workplane("XZ").circle(3.2).extrude(-10.0).translate((x, 0, W / 2)))
    for a, b in zip(hx[:-1], hx[1:]):                               # D5.5 through holes across the face, c'bore D9.5 x 5
        x = (a + b) / 2
        r = r.cut(cq.Workplane("XY").circle(2.75).extrude(W + 2).translate((x, 9.0, -1)))
        r = r.cut(cq.Workplane("XY").circle(4.75).extrude(6).translate((x, 9.0, W - 5)))
    return r

def gauge(hand=+1, n=8):
    """Joint gauge: short inverted rack, teeth into the rack spaces; push it across each joint before tightening."""
    pr = profile(n, 0); sh = hand * W * math.tan(BETA)
    base = [(x + PT / 2, 2 * RPL - y) for x, y in pr if -PT / 2 <= x + PT / 2 <= n * PT + 1e-6]
    poly = [(0, 2 * RPL + 8)] + base + [(n * PT, 2 * RPL + 8)]
    w0 = cq.Workplane("XY").polyline(poly).close()
    w1 = cq.Workplane("XY").workplane(offset=W).polyline([(x + sh, y) for x, y in poly]).close()
    g = cq.Workplane("XY").add(cq.Solid.makeLoft([w0.wires().val(), w1.wires().val()], True))
    return g.intersect(box(PT * 0.5, 0, 0, n * PT - PT * 0.5, 2 * RPL + 9, W))

def max_teeth(kind, max_len=MAX_LEN):
    return int((max_len - (TL if kind in ("S", "M") else 0)) // PT)

def plan(length, max_len=MAX_LEN):
    """List of (kind, teeth) for a rack of at least `length` mm, using full-size middle pieces."""
    nt = math.ceil(length / PT - 1e-9)
    if nt <= max_teeth("X", max_len): return [("X", nt)]
    nS, nM, nE = max_teeth("S", max_len), max_teeth("M", max_len), max_teeth("E", max_len)
    if nt <= nS + nE:                                   # two pieces, split evenly
        a = min(nS, (nt + 1) // 2); return [("S", a), ("E", nt - a)]
    rest = nt - nS
    k = math.ceil((rest - nE) / nM) if rest > nE else 0
    mids = [nM] * k; e = rest - nM * k
    if e < 10 and mids:                                 # avoid a tiny end piece: share with the last middle piece
        tot = mids.pop() + e; mids.append(tot - tot // 2); e = tot // 2
    return [("S", nS)] + [("M", m) for m in mids] + [("E", e)]

def name(kind, n, hand): return f"RK-{kind}{n}_{'RH' if hand > 0 else 'LH'}"

def write_plan(length, hand, max_len, outdir):
    os.makedirs(outdir, exist_ok=True)
    pl = plan(length, max_len)
    counts = {}
    for k, n in pl: counts[(k, n)] = counts.get((k, n), 0) + 1
    for (k, n), q in counts.items():
        cq.exporters.export(piece(n, k, hand), os.path.join(outdir, name(k, n, hand) + ".stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(gauge(hand), os.path.join(outdir, f"RK-G8_joint_gauge_{'RH' if hand > 0 else 'LH'}.stl"), tolerance=0.02, angularTolerance=0.1)
    tot = sum(n for _, n in pl) * PT
    lines = [f"# Rack plan: {length:.0f} mm requested, {'RH' if hand > 0 else 'LH'}, max piece {max_len:.0f} mm", "",
             f"Total {sum(n for _, n in pl)} teeth = **{tot:.2f} mm** (cut the plain end of the last piece if you need exactly {length:.0f} mm).", "",
             "| Order | Piece | Teeth | Shoulder length (mm) | Printed length incl. tongue (mm) | Starts at x (mm) |", "|---|---|---|---|---|---|"]
    x = 0.0
    for i, (k, n) in enumerate(pl):
        lines.append(f"| {i+1} | {name(k, n, hand)} | {n} | {n*PT:.2f} | {n*PT + (TL if k in 'SM' else 0):.2f} | {x:.2f} |"); x += n * PT
    lines += ["", "| STL to print | Qty |", "|---|---|"] + [f"| {name(k, n, hand)}.stl | {q} |" for (k, n), q in counts.items()]
    lines += [f"| RK-G8_joint_gauge_{'RH' if hand > 0 else 'LH'}.stl | 1 |", ""]
    open(os.path.join(outdir, "plan.md"), "w").write("\n".join(lines) + "\n")
    return pl, tot

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--length", type=float); ap.add_argument("--hand", default="RH", choices=["RH", "LH"])
    ap.add_argument("--max", type=float, default=MAX_LEN)
    a = ap.parse_args()
    hand = 1 if a.hand == "RH" else -1
    if a.length:
        out = os.path.join(HERE, "plans", f"L{a.length:.0f}_{a.hand}")
        pl, tot = write_plan(a.length, hand, a.max, out)
        print(open(os.path.join(out, "plan.md")).read()); sys.exit()
    os.makedirs(os.path.join(HERE, "stl"), exist_ok=True); os.makedirs(os.path.join(HERE, "step"), exist_ok=True)
    std = []
    for h in (1, -1):
        for k in ("S", "M", "E"):
            n = max_teeth(k)
            s = piece(n, k, h); nm = name(k, n, h); std.append(nm)
            cq.exporters.export(s, os.path.join(HERE, "stl", nm + ".stl"), tolerance=0.02, angularTolerance=0.1)
            cq.exporters.export(s, os.path.join(HERE, "step", nm + ".step"))
            bb = s.val().BoundingBox(); print(nm, s.val().isValid(), round(bb.xlen, 2), "mm long", flush=True)
        g = gauge(h); gn = f"RK-G8_joint_gauge_{'RH' if h > 0 else 'LH'}"
        cq.exporters.export(g, os.path.join(HERE, "stl", gn + ".stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(g, os.path.join(HERE, "step", gn + ".step"))
    ex = {}
    for L in (500, 1000, 2000, 3000):
        pl, tot = write_plan(L, 1, MAX_LEN, os.path.join(HERE, "plans", f"L{L}_RH")); ex[L] = (pl, tot)
        print(L, pl, round(tot, 2))
    json.dump({"PT": PT, "max_teeth": {k: max_teeth(k) for k in "SMEX"}, "examples": {L: [list(p) for p in v[0]] for L, v in ex.items()}},
              open(os.path.join(HERE, "rack_info.json"), "w"), indent=1)
