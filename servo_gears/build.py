#!/usr/bin/env python3
"""Build the servo replacement gear set from a parameter file.

    python3 build.py                         # params_mg996r.json, process from the file
    python3 build.py my_measured.json --process fdm02

Writes to out/<process>/:
    step/<gear>.step, stl/<gear>.stl         one file per gear, in print orientation
    step/assembly.step                       gear train positioned and meshed
    drawings.pdf                             dimensioned drawing of every gear + assembly sheet
    REPORT.md                                mesh, interference, fit and strength checks
Exit code 1 if a check FAILS (so you notice before printing).
"""
import argparse, json, math, os, sys, datetime
import numpy as np
import cadquery as cq
from shapely import affinity
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gearlib import (gear_profile, basic_dims, contact_ratio, span_measurement, lewis_Y,
                     undercut_free_x, tip_thickness)

HERE = os.path.dirname(os.path.abspath(__file__))

# Bending stress allowables for small gears, MPa (conservative, ~1e6 cycles, 25 C, dry).
MATERIALS = [
    # name, allowable MPa, process, note
    ("Tough resin (ABS-like / engineering resin), MSLA", 15, "resin", "printable in a workshop resin printer"),
    ("PA12 nylon, SLS/MJF (order online)", 20, "service", "best printed option for gear wear"),
    ("PA6-CF / PA12-CF nylon, FDM 0.2-0.4 mm nozzle (hardened)", 22, "fdm", "dry filament, enclosure"),
    ("PA6 / PA12 nylon, FDM", 16, "fdm", "dry filament, enclosure"),
    ("PETG, FDM", 12, "fdm", "easy to print, creeps under steady load"),
    ("ABS / ASA, FDM", 11, "fdm", "weakest; not recommended for load stages"),
    ("POM acetal (what plastic servo gears are made of)", 25, "reference", "machined/moulded"),
    ("Zinc alloy (typical clone 'metal' gear)", 60, "metal", "buy as spare gear set"),
    ("Brass CuZn39Pb3 (machined)", 90, "metal", "lathe + gear cutter or buy"),
    ("Hardened steel", 250, "metal", "buy"),
]


def load(path):
    with open(path) as f:
        return json.load(f)


# ----------------------------------------------------------------------------- geometry
class Section:
    def __init__(self, gid, kind, spec, alpha, backlash):
        self.gid, self.kind = gid, kind
        self.z, self.m, self.x = spec["z"], spec["m"], spec.get("x", 0.0)
        self.face, self.z0 = spec["face"], spec["z0"]
        self.est = spec.get("_EST", False)
        self.alpha = alpha
        self.poly, self.dims = gear_profile(self.z, self.m, self.x, alpha, backlash)
        self.tip_s = tip_thickness(self.z, self.m, self.x, alpha, backlash)
        self.s_pitch = self.dims["s"] - backlash / 2

    @property
    def ref(self):
        return f"{self.gid}.{self.kind}"


def poly_solid(poly, z0, h):
    pts = list(poly.exterior.coords)[:-1]
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(h).val()


def cyl(d, z0, h):
    return cq.Workplane("XY").workplane(offset=z0).circle(d / 2).extrude(h).val()


def build_gear_solid(g, secs, tol):
    """Return the gear solid in its own frame (axis = Z, z as in the assembly)."""
    parts = [poly_solid(s.poly, s.z0, s.face) for s in secs]
    zs = [s.z0 for s in secs] + [s.z0 + s.face for s in secs]
    zlo, zhi = min(zs), max(zs)
    bore = g.get("bore", {})
    if g["id"] != "G0" and "hub_d" in g:
        hb = g.get("hub_bottom", zlo)
        if hb < zlo:
            parts.append(cyl(g["hub_d"], hb, zlo - hb + 0.01))
            zlo = hb
    solid = parts[0]
    for p in parts[1:]:
        solid = solid.fuse(p)
    if bore.get("type") == "output":
        o = g["output"]
        wz0 = secs[0].z0
        wz1 = wz0 + secs[0].face
        # upper boss, spline, lower journal
        solid = solid.fuse(cyl(o["boss_d"], wz1 - 0.01, o["boss_len"] + 0.01))
        sp, _ = gear_profile(o["spline_teeth"], o["spline_od_EST"] / (o["spline_teeth"] + 2.0), 0.0, 30.0, 0.0, 40, 0.002)
        sz = wz1 + o["boss_len"]
        solid = solid.fuse(poly_solid(sp, sz - 0.01, o["spline_len"] + 0.01))
        jz = wz0 - o["lower_journal_len"]
        solid = solid.fuse(cyl(o["lower_journal_d"] - tol["bore_clearance"], jz, o["lower_journal_len"] + 0.01))
        top = sz + o["spline_len"]
        # horn screw hole from top (stops 1 mm above the pot slot)
        hole_depth = top - (jz + o["pot_slot_depth"] + 1.0)
        solid = solid.cut(cyl(o["horn_screw_hole"], top - hole_depth, hole_depth + 0.1))
        slot = (cq.Workplane("XY").workplane(offset=jz - 0.1)
                .rect(o["pot_slot_w"] + tol["bore_clearance"], o["pot_slot_d"] + tol["bore_clearance"])
                .extrude(o["pot_slot_depth"] + 0.1).val())
        solid = solid.cut(slot)
        zlo, zhi = jz, top
    elif bore.get("d"):
        clr = tol["bore_clearance"] if bore.get("type") == "pin" else -0.02
        solid = solid.cut(cyl(bore["d"] + clr, zlo - 1, zhi - zlo + 2))
    return solid, zlo, zhi


def rot(poly, ang, at=(0, 0)):
    p = affinity.rotate(poly, ang, origin=(0, 0), use_radians=True)
    return affinity.translate(p, at[0], at[1])


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params", nargs="?", default=os.path.join(HERE, "params_mg996r.json"))
    ap.add_argument("--process", choices=["resin", "fdm02", "fdm04"])
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    args = ap.parse_args()
    P = load(args.params)
    proc = args.process or P.get("print_process", "resin")
    tol = P["process_tolerances"][proc]
    alpha = P.get("pressure_angle_deg", 20.0)
    out = os.path.join(args.out, proc)
    for d in ("step", "stl"):
        os.makedirs(os.path.join(out, d), exist_ok=True)

    gears = {g["id"]: g for g in P["gears"]}
    secs = {}
    for gid, g in gears.items():
        secs[gid] = [Section(gid, k, g[k], alpha, tol["backlash"]) for k in ("wheel", "pinion") if k in g]
    sec_by_ref = {s.ref: s for L in secs.values() for s in L}

    # ---- axis layout from meshes
    axes = P["axes_EST"]
    pos, meshes = {}, []
    pending = [k for k in axes if not k.startswith("_")]
    while pending:
        for k in list(pending):
            a = axes[k]
            if "at" in a:
                pos[k] = tuple(a["at"]); pending.remove(k)
            elif a["from"] in pos:
                s1, s2 = sec_by_ref[a["mesh"][0]], sec_by_ref[a["mesh"][1]]
                eps, cd, aw = contact_ratio(s1.z, s2.z, s1.m, s1.x, s2.x, alpha)
                th = a["angle_deg"] * math.pi / 180
                f = pos[a["from"]]
                pos[k] = (f[0] + cd * math.cos(th), f[1] + cd * math.sin(th)); pending.remove(k)
    axis_of = {gid: g["axis"] for gid, g in gears.items()}

    # meshing chain in power-flow order (driver, driven)
    chain = [("G0.wheel", "G1.wheel"), ("G1.pinion", "G2.wheel"), ("G2.pinion", "G3.wheel"), ("G3.pinion", "G4.wheel")]
    phase = {"G0": 0.0}
    report, fails, warns = [], [], []
    mesh_rows = []
    for drv, drn in chain:
        s1, s2 = sec_by_ref[drv], sec_by_ref[drn]
        if s1.m != s2.m:
            fails.append(f"{drv} and {drn} have different modules ({s1.m} vs {s2.m})")
        p1, p2 = pos[axis_of[s1.gid]], pos[axis_of[s2.gid]]
        th = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        cd = math.dist(p1, p2)
        eps, cd_th, aw = contact_ratio(s1.z, s2.z, s1.m, s1.x, s2.x, alpha)
        pitch1 = 2 * math.pi / s1.z
        e1 = ((phase[s1.gid] - th + pitch1 / 2) % pitch1) - pitch1 / 2
        phase[s2.gid] = th + math.pi + math.pi / s2.z - e1 * s1.z / s2.z
        # 2D sweep over one tooth pitch: overlap must be zero; record min gap (backlash proxy)
        overlap, gap = 0.0, 9.0
        for k in range(48):
            d1 = phase[s1.gid] + k / 48 * pitch1
            d2 = phase[s2.gid] - k / 48 * pitch1 * s1.z / s2.z
            A, B = rot(s1.poly, d1, p1), rot(s2.poly, d2, p2)
            overlap = max(overlap, A.intersection(B).area)
            gap = min(gap, A.distance(B))
        tipclr1 = cd - s1.dims["da"] / 2 - s2.dims["df"] / 2
        tipclr2 = cd - s2.dims["da"] / 2 - s1.dims["df"] / 2
        zlo, zhi = max(s1.z0, s2.z0), min(s1.z0 + s1.face, s2.z0 + s2.face)
        engaged = zhi - zlo
        row = dict(pair=f"{drv} -> {drn}", m=s1.m, z=f"{s1.z}:{s2.z}", ratio=s2.z / s1.z, cd=cd, eps=eps,
                   overlap=overlap, gap=gap, tipclr=min(tipclr1, tipclr2), engaged=engaged)
        mesh_rows.append(row)
        if overlap > 1e-6: fails.append(f"{row['pair']}: teeth interfere (overlap {overlap:.5f} mm^2)")
        if eps < 1.2: fails.append(f"{row['pair']}: contact ratio {eps:.2f} < 1.2")
        if min(tipclr1, tipclr2) < 0.1 * s1.m: fails.append(f"{row['pair']}: tip/root clearance too small")
        if engaged < 0.8 * min(s1.face, s2.face): warns.append(f"{row['pair']}: only {engaged:.2f} mm of face width engaged")
        if engaged <= 0: fails.append(f"{row['pair']}: gears are not at the same height (no engagement)")
    i_total = np.prod([r["ratio"] for r in mesh_rows])

    # ---- per-section printability
    sec_rows = []
    for gid in gears:
        for s in secs[gid]:
            xmin = undercut_free_x(s.z, alpha)
            k, W = span_measurement(s.z, s.m, s.x, alpha)
            ok = {p: (s.tip_s >= 0.5 * v["min_tooth_thickness"] and s.s_pitch >= v["min_tooth_thickness"])
                  for p, v in P["process_tolerances"].items() if not p.startswith("_")}
            sec_rows.append(dict(ref=s.ref, z=s.z, m=s.m, x=s.x, d=s.dims["d"], da=s.dims["da"], df=s.dims["df"],
                                 db=s.dims["db"], s=s.s_pitch, sa=s.tip_s, face=s.face, k=k, W=W, ok=ok, est=s.est))
            if s.x < xmin - 0.02 and not gears[gid].get("keep_original"):
                warns.append(f"{s.ref}: {s.z} teeth with x={s.x} is undercut (x >= {xmin:.2f} avoids it)")
            if s.tip_s < 0.25 * s.m and not gears[gid].get("keep_original"):
                warns.append(f"{s.ref}: pointed tooth (tip land {s.tip_s:.3f} mm)")

    # ---- strength
    L = P["loads"]
    eta = L["stage_efficiency"]
    T_out_peak = L["stall_torque_Nm_at_6V"]
    T_out_design = T_out_peak * L["design_torque_fraction"]
    strength_rows = []
    unit_stress = {}
    T = {"G4": 1.0}
    for drv, drn in reversed(chain):
        s1, s2 = sec_by_ref[drv], sec_by_ref[drn]
        T[s1.gid] = T[s2.gid] * s1.z / s2.z / eta
    for drv, drn in chain:
        s1, s2 = sec_by_ref[drv], sec_by_ref[drn]
        Ft_unit = T[s2.gid] / (s2.dims["d"] / 2 / 1000)  # N per 1 N.m output
        b = min(s1.face, s2.face)
        for s in (s1, s2):
            Y = lewis_Y(s.z)
            sig_unit = Ft_unit / (b * s.m * Y)
            sd, sp = sig_unit * T_out_design, sig_unit * T_out_peak
            mats = [mm for mm in MATERIALS if mm[1] >= 1.5 * sd]
            printable = [mm for mm in mats if mm[2] in ("resin", "service", "fdm")]
            rec = printable[0][0] if printable else (mats[0][0] if mats else "none - redesign (wider face / larger module)")
            unit_stress[s.gid] = max(unit_stress.get(s.gid, 0.0), sig_unit)
            strength_rows.append(dict(ref=s.ref, Ft=Ft_unit * T_out_design, sd=sd, sp=sp, rec=rec,
                                      printable=bool(printable), stall_ok=bool(printable) and printable[0][1] >= sp))

    # ---- torque capacity: output torque each gear can carry at SF 1.5, per material
    cap_mats = [m for m in MATERIALS if m[2] in ("resin", "service", "fdm", "metal")][:4] + [m for m in MATERIALS if m[2] == "metal"][:2]
    seen = set(); cap_mats = [m for m in cap_mats if not (m[0] in seen or seen.add(m[0]))]
    capacity = {gid: {m[0]: m[1] / 1.5 / unit_stress[gid] for m in cap_mats} for gid in unit_stress}
    need = L.get("crane_required_torque_Nm", T_out_design)
    plan = {}
    for gid in capacity:
        if gears[gid].get("keep_original"):
            plan[gid] = "keep original"; continue
        ok = [m for m in cap_mats if m[2] != "metal" and capacity[gid][m[0]] >= need]
        plan[gid] = ("print: " + ok[0][0]) if ok else "keep original metal / buy spare"

    # ---- CAD
    solids, zr = {}, {}
    for gid, g in gears.items():
        solid, zlo, zhi = build_gear_solid(g, secs[gid], tol)
        solids[gid], zr[gid] = solid, (zlo, zhi)
        if not solid.isValid():
            fails.append(f"{gid}: CAD solid is not valid (would give a broken STL)")
    asm = cq.Assembly(name="servo_gear_train")
    placed = {}
    colors = {"G0": (0.85, 0.65, 0.13), "G1": (0.69, 0.77, 0.87), "G2": (0.27, 0.51, 0.71), "G3": (0.37, 0.62, 0.63), "G4": (0.75, 0.75, 0.75)}
    for gid, solid in solids.items():
        p = pos[axis_of[gid]]
        ps = solid.rotate((0, 0, 0), (0, 0, 1), phase[gid] * 180 / math.pi).translate((p[0], p[1], 0))
        placed[gid] = ps
        asm.add(ps, name=f"{gid}_{gears[gid]['name'].split('(')[0].strip().replace(' ', '_')}", color=cq.Color(*colors[gid]))
    asm.export(os.path.join(out, "step", "assembly.step"))
    file_names = {}
    for gid, solid in solids.items():
        nm = f"{gid}_{gears[gid]['name'].split('(')[0].strip().replace(' ', '_').lower()}"
        file_names[gid] = nm
        local = solid.translate((0, 0, -zr[gid][0]))  # print orientation: sits on the bed at z=0
        cq.exporters.export(cq.Workplane().add(local), os.path.join(out, "step", nm + ".step"))
        if not gears[gid].get("keep_original"):
            cq.exporters.export(cq.Workplane().add(local), os.path.join(out, "stl", nm + ".stl"),
                                tolerance=0.002, angularTolerance=0.05)

    # ---- 3D interference between every pair of parts (includes non-meshing neighbours)
    inter_rows = []
    ids = list(placed)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            v = placed[ids[i]].intersect(placed[ids[j]]).Volume()
            inter_rows.append((ids[i], ids[j], v))
            if v > 1e-5:
                fails.append(f"3D interference {ids[i]} / {ids[j]}: {v:.5f} mm^3")
    # shared pin: G1 and G3 on pin B must not overlap in z
    # ---- housing envelope
    H = P.get("housing_inner_EST")
    fit_rows = []
    if H:
        for gid in gears:
            for s in secs[gid]:
                p = pos[axis_of[gid]]; r = s.dims["da"] / 2
                margin = min(p[0] - r - H["x_min"], H["x_max"] - p[0] - r, p[1] - r - H["y_min"], H["y_max"] - p[1] - r)
                fit_rows.append((s.ref, margin))
                if margin < 0.2:
                    fails.append(f"{s.ref} is {-margin + 0.2:.2f} mm too close to / outside the housing wall")
            lo, hi = zr[gid]
            if gid != "G4" and (lo < H["floor_z"] - 1e-6 or hi > H["cover_z"] + 1e-6) and not gears[gid].get("keep_original"):
                fails.append(f"{gid} height {lo:.2f}..{hi:.2f} is outside the cavity {H['floor_z']}..{H['cover_z']}")

    # ---- drawings
    draw(out, P, gears, secs, sec_rows, solids, zr, pos, axis_of, phase, placed, mesh_rows, file_names, proc, tol, H)

    # ---- report
    write_report(out, P, proc, tol, gears, pos, mesh_rows, sec_rows, strength_rows, inter_rows, fit_rows,
                 fails, warns, i_total, T_out_design, T_out_peak, file_names, args.params, capacity, cap_mats, plan, need)
    print(f"Output: {out}")
    print(f"Total ratio {i_total:.1f}:1   FAILS {len(fails)}   WARNINGS {len(warns)}")
    for f in fails: print("FAIL:", f)
    for w in warns: print("WARN:", w)
    return 1 if fails else 0


# ----------------------------------------------------------------------------- drawings
def dimline(ax, x0, y0, x1, y1, txt, off=0.0):
    ax.annotate("", (x0, y0), (x1, y1), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2 + off, txt, ha="center", va="bottom", fontsize=6.5)


def draw(out, P, gears, secs, sec_rows, solids, zr, pos, axis_of, phase, placed, mesh_rows, file_names, proc, tol, H):
    rows_by_ref = {r["ref"]: r for r in sec_rows}
    with PdfPages(os.path.join(out, "drawings.pdf")) as pdf:
        # assembly sheet
        fig = plt.figure(figsize=(11.69, 8.27))
        fig.suptitle(f"{P['name']} - replacement gear train - ASSEMBLY  (process: {proc})", fontsize=11)
        ax = fig.add_axes([0.04, 0.32, 0.6, 0.6])
        cols = {"G0": "#b8860b", "G1": "#6a8caf", "G2": "#2f5f8f", "G3": "#3f8f8f", "G4": "#777777"}
        for gid in gears:
            p = pos[axis_of[gid]]
            for s in secs[gid]:
                poly = rot(s.poly, phase[gid], p)
                xs, ys = poly.exterior.xy
                ax.fill(xs, ys, alpha=0.18, color=cols[gid]); ax.plot(xs, ys, lw=0.35, color=cols[gid])
            ax.plot(*p, "k+", ms=6)
            ax.text(p[0], p[1] + 0.6, gid, fontsize=8, ha="center", weight="bold")
        if H:
            ax.add_patch(plt.Rectangle((H["x_min"], H["y_min"]), H["x_max"] - H["x_min"], H["y_max"] - H["y_min"],
                                       fill=False, ls="--", lw=0.8, color="k"))
            ax.text(H["x_min"], H["y_max"] + 0.4, "housing inner wall (EST)", fontsize=7)
        for a, b, yy in (("output", "pin_B", -10.6), ("pin_B", "pin_A", -10.6)):
            pa, pb = pos[a], pos[b]
            dimline(ax, pa[0], yy, pb[0], yy, f"{math.dist(pa, pb):.3f}")
        pm, pB = pos["motor"], pos["pin_B"]
        ax.plot([pm[0], pB[0]], [pm[1], pB[1]], "k:", lw=0.6)
        ax.text((pm[0] + pB[0]) / 2 + 0.3, (pm[1] + pB[1]) / 2, f"{math.dist(pm, pB):.3f}", fontsize=6.5)
        for k, p in pos.items():
            ax.text(p[0] + 0.3, p[1] - 0.9, f"{k} ({p[0]:.2f}, {p[1]:.2f})", fontsize=5.5, ha="center", va="top",
                    bbox=dict(fc="w", ec="none", alpha=0.7, pad=0.5))
        ax.set_aspect("equal"); ax.set_title("Top view (cover removed), output shaft = origin, mm", fontsize=8)
        ax.grid(lw=0.2)
        # stack-up side view
        ax2 = fig.add_axes([0.68, 0.32, 0.3, 0.6])
        order = {"motor": 0, "pin_A": 1, "pin_B": 2, "output": 3}
        for gid in gears:
            col = order[axis_of[gid]]
            for s in secs[gid]:
                w = s.dims["da"] / 2
                ax2.add_patch(plt.Rectangle((col * 4 - w / 6, s.z0), w / 3, s.face, color=cols[gid], alpha=0.6))
                ax2.text(col * 4 + w / 6 + 0.1, s.z0 + s.face / 2, f"{s.ref} {s.z}T", fontsize=5.5, va="center")
        if H:
            ax2.axhline(H["floor_z"], color="k", lw=0.6); ax2.axhline(H["cover_z"], color="k", lw=0.6)
        ax2.set_xticks([0, 4, 8, 12]); ax2.set_xticklabels(["motor", "pin A", "pin B", "output"], fontsize=7)
        ax2.set_ylabel("height above case top face, mm", fontsize=7); ax2.set_xlim(-2, 16)
        ax2.set_title("Stack-up (schematic, not to scale in X)", fontsize=8)
        ax3 = fig.add_axes([0.04, 0.03, 0.92, 0.24]); ax3.axis("off")
        cells = [[r["pair"], f"{r['m']}", r["z"], f"{r['ratio']:.3f}", f"{r['cd']:.3f}", f"{r['eps']:.2f}",
                  f"{r['gap']:.3f}", f"{r['tipclr']:.3f}", f"{r['engaged']:.2f}"] for r in mesh_rows]
        t = ax3.table(cellText=cells, colLabels=["mesh (driver -> driven)", "module", "teeth", "ratio", "centre dist",
                                                "contact ratio", "min flank gap", "tip-root clr", "face engaged"],
                      loc="upper center", cellLoc="center")
        t.auto_set_font_size(False); t.set_fontsize(7); t.scale(1, 1.25)
        pdf.savefig(fig); plt.close(fig)

        # one sheet per gear
        for gid, g in gears.items():
            fig = plt.figure(figsize=(11.69, 8.27))
            tag = "  [KEEP ORIGINAL - reference only]" if g.get("keep_original") else ""
            fig.suptitle(f"{gid}  {g['name']}{tag}   file: {file_names[gid]}.step/.stl", fontsize=11)
            ax = fig.add_axes([0.03, 0.30, 0.45, 0.62])
            big = max(secs[gid], key=lambda s: s.dims["da"])
            for s in secs[gid]:
                xs, ys = s.poly.exterior.xy
                ax.plot(xs, ys, lw=0.5, color="k" if s is big else "C0")
            if bore.get("type") == "output" if (bore := g.get("bore", {})) else False:
                o = g["output"]
                sp, _ = gear_profile(o["spline_teeth"], o["spline_od_EST"] / (o["spline_teeth"] + 2.0), 0.0, 30.0, 0.0, 40, 0.002)
                xs, ys = sp.exterior.xy; ax.plot(xs, ys, lw=0.5, color="C1")
                ax.add_patch(plt.Circle((0, 0), o["horn_screw_hole"] / 2, fill=False, lw=0.5, color="C1"))
                ax.add_patch(plt.Rectangle((-o["pot_slot_w"] / 2, -o["pot_slot_d"] / 2), o["pot_slot_w"], o["pot_slot_d"],
                                           fill=False, lw=0.5, ls="--", color="C2"))
                ax.text(0, o["spline_od_EST"] / 2 + 0.3, f"{o['spline_teeth']}T spline OD {o['spline_od_EST']} (EST)", fontsize=6, ha="center", color="C1")
            R = big.dims["da"] / 2
            for key, ls in (("d", "-."), ("df", ":"), ("db", "--")):
                ax.add_patch(plt.Circle((0, 0), big.dims[key] / 2, fill=False, ls=ls, lw=0.4, color="r"))
            bore = g.get("bore", {})
            if bore.get("d"):
                dd = bore["d"] + (tol["bore_clearance"] if bore.get("type") == "pin" else -0.02)
                ax.add_patch(plt.Circle((0, 0), dd / 2, fill=False, lw=0.6))
                ax.text(0, -dd / 2 - 0.25, f"bore {dd:.2f} {'(rides on pin)' if bore.get('type') == 'pin' else '(press fit)'}",
                        fontsize=6.5, ha="center", va="top")
            dimline(ax, -R, R + 0.6, R, R + 0.6, f"da {big.dims['da']:.3f}")
            dimline(ax, -big.dims["d"] / 2, R + 1.6, big.dims["d"] / 2, R + 1.6, f"d {big.dims['d']:.3f} (pitch)")
            ax.set_xlim(-R - 1, R + 1); ax.set_ylim(-R - 1, R + 2.6); ax.set_aspect("equal"); ax.axis("off")
            ax.set_title("Top view, 1 tooth at +X.  red: -. pitch, -- base, : root", fontsize=7)
            # side section
            ax2 = fig.add_axes([0.52, 0.30, 0.45, 0.62])
            zlo = zr[gid][0]
            for s in secs[gid]:
                r1 = s.dims["da"] / 2
                ax2.add_patch(plt.Rectangle((-r1, s.z0 - zlo), 2 * r1, s.face, fill=True, alpha=0.25, ec="k", lw=0.6))
                ax2.text(r1 + 0.3, s.z0 - zlo + s.face / 2, f"{s.kind}: {s.z}T, face {s.face:.2f}\nz {s.z0 - zlo:.2f}..{s.z0 - zlo + s.face:.2f}",
                         fontsize=6, va="center")
            if "hub_d" in g and g.get("hub_bottom", 99) < min(s.z0 for s in secs[gid]):
                hb = g["hub_bottom"]
                h = min(s.z0 for s in secs[gid]) - hb
                ax2.add_patch(plt.Rectangle((-g["hub_d"] / 2, hb - zlo), g["hub_d"], h, alpha=0.25, ec="k", lw=0.6))
                ax2.text(-g["hub_d"] / 2 - 0.3, hb - zlo + h / 2, f"hub d{g['hub_d']}", fontsize=6, ha="right", va="center")
            if bore.get("type") == "output":
                o = g["output"]; w0 = secs[gid][0].z0 - zlo; w1 = w0 + secs[gid][0].face
                for (dd, a, b, lab) in ((o["lower_journal_d"] - tol["bore_clearance"], 0, w0, "journal"),
                                        (o["boss_d"], w1, w1 + o["boss_len"], "boss"),
                                        (o["spline_od_EST"], w1 + o["boss_len"], w1 + o["boss_len"] + o["spline_len"],
                                         f"{o['spline_teeth']}T spline")):
                    ax2.add_patch(plt.Rectangle((-dd / 2, a), dd, b - a, alpha=0.25, ec="k", lw=0.6))
                    ax2.text(dd / 2 + 0.3, (a + b) / 2, f"{lab} d{dd:.2f}, L{b - a:.2f}", fontsize=6, va="center")
                ax2.add_patch(plt.Rectangle((-o["horn_screw_hole"] / 2, o["pot_slot_depth"] + 1), o["horn_screw_hole"],
                                            zr[gid][1] - zlo - o["pot_slot_depth"] - 1, fc="w", ec="k", lw=0.5, ls="--"))
                ax2.add_patch(plt.Rectangle((-o["pot_slot_w"] / 2, 0), o["pot_slot_w"], o["pot_slot_depth"], fc="w", ec="k", lw=0.5, ls="--"))
                ax2.text(0, -0.5, f"pot slot {o['pot_slot_w']}x{o['pot_slot_d']} deep {o['pot_slot_depth']} | horn screw hole d{o['horn_screw_hole']}",
                         fontsize=6, ha="center", va="top")
            elif bore.get("d"):
                dd = bore["d"]
                ax2.add_patch(plt.Rectangle((-dd / 2, 0), dd, zr[gid][1] - zlo, fc="w", ec="k", lw=0.5, ls="--"))
            H_ = zr[gid][1] - zlo
            ax2.annotate("", (-R - 0.8, 0), (-R - 0.8, H_), arrowprops=dict(arrowstyle="<->", lw=0.6))
            ax2.text(-R - 1.0, H_ / 2, f"{H_:.2f}", rotation=90, fontsize=7, ha="right", va="center")
            ax2.set_xlim(-R - 2.5, R + 6); ax2.set_ylim(-1.5, H_ + 1.5); ax2.set_aspect("equal"); ax2.axis("off")
            ax2.set_title("Side elevation (print orientation, bed at z=0)", fontsize=7)
            ax3 = fig.add_axes([0.03, 0.02, 0.94, 0.25]); ax3.axis("off")
            cells = []
            for s in secs[gid]:
                r = rows_by_ref[s.ref]
                cells.append([s.kind + (" *EST*" if r["est"] else ""), r["z"], f"{r['m']}", f"{P['pressure_angle_deg']:.0f}",
                              f"{r['x']:+.2f}", f"{r['d']:.3f}", f"{r['da']:.3f}", f"{r['df']:.3f}", f"{r['db']:.3f}",
                              f"{r['s']:.3f}", f"{r['sa']:.3f}", f"W{r['k']} = {r['W']:.3f}", f"{r['face']:.2f}"])
            t = ax3.table(cellText=cells, colLabels=["section", "teeth z", "module m", "PA deg", "shift x", "pitch d", "tip da",
                                                    "root df", "base db", "tooth s @d", "tip land sa", "span over k teeth",
                                                    "face"], loc="upper center", cellLoc="center")
            t.auto_set_font_size(False); t.set_fontsize(7); t.scale(1, 1.3)
            ax3.text(0, 0.05, f"Tolerances ({proc}): backlash {tol['backlash']} mm total per mesh (already removed from tooth s), "
                              f"bore clearance {tol['bore_clearance']} mm.  General tolerance +/-0.05.  "
                              f"Inspect: measure span W over k teeth with calipers; must be within -0.06/-0.00 of the value shown.",
                     fontsize=6.5, transform=ax3.transAxes)
            pdf.savefig(fig); plt.close(fig)


# ----------------------------------------------------------------------------- report
def write_report(out, P, proc, tol, gears, pos, mesh_rows, sec_rows, strength_rows, inter_rows, fit_rows,
                 fails, warns, i_total, Td, Tp, file_names, params_path, capacity, cap_mats, plan, need):
    L = []
    w = L.append
    w(f"# Build report: {P['name']}")
    w("")
    w(f"Generated {datetime.date.today()} from `{os.path.basename(params_path)}`, process **{proc}** "
      f"(backlash {tol['backlash']} mm, bore clearance {tol['bore_clearance']} mm).")
    w("")
    est = any(r["est"] for r in sec_rows)
    if est:
        w("> **The tooth counts, modules and layout in this build are ESTIMATES from photographs.** "
          "The checks below prove the set is self-consistent (it meshes, does not collide and fits the estimated "
          "housing). They cannot prove it matches your servo. Measure the original gears (MEASURING.md), "
          "put the numbers in the parameter file and rebuild before printing.")
        w("")
    w(f"**Result: {'PASS' if not fails else 'FAIL'}** - {len(fails)} failures, {len(warns)} warnings. "
      f"Total reduction **{i_total:.1f} : 1**.")
    w("")
    for f in fails: w(f"- FAIL: {f}")
    for x in warns: w(f"- WARN: {x}")
    w("")
    w("## Shaft layout (mm, output shaft = origin)")
    w("")
    w("| axis | X | Y |"); w("|---|---|---|")
    for k, p in pos.items(): w(f"| {k} | {p[0]:.3f} | {p[1]:.3f} |")
    w("")
    w("## Meshes")
    w("")
    w("| mesh | m | teeth | ratio | centre dist | contact ratio | tooth overlap (sweep) | min flank gap | tip-root clearance | face engaged |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for r in mesh_rows:
        w(f"| {r['pair']} | {r['m']} | {r['z']} | {r['ratio']:.3f} | {r['cd']:.3f} | {r['eps']:.2f} | "
          f"{r['overlap']:.6f} mm² | {r['gap']:.3f} | {r['tipclr']:.3f} | {r['engaged']:.2f} |")
    w("")
    w("Tooth overlap is measured by rotating each pair through one full tooth pitch in 48 steps. Zero means no interference anywhere in the mesh cycle.")
    w("")
    w("## Gear data and printability")
    w("")
    w("| section | z | m | x | pitch d | tip da | root df | tooth s | tip land | span W (k) | resin | FDM 0.2 | FDM 0.4 |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    yn = lambda b: "yes" if b else "**no**"
    for r in sec_rows:
        w(f"| {r['ref']}{' (EST)' if r['est'] else ''} | {r['z']} | {r['m']} | {r['x']:+.2f} | {r['d']:.3f} | {r['da']:.3f} | "
          f"{r['df']:.3f} | {r['s']:.3f} | {r['sa']:.3f} | {r['W']:.3f} ({r['k']}) | {yn(r['ok']['resin'])} | "
          f"{yn(r['ok']['fdm02'])} | {yn(r['ok']['fdm04'])} |")
    w("")
    w("Printable means the tooth is at least as thick as the process can form (tooth at pitch circle >= min, tip land >= min/2).")
    w("")
    w("## Strength (Lewis bending)")
    w("")
    w(f"Design load {Td:.2f} N·m at the output ({P['loads']['design_torque_fraction'] * 100:.0f} % of stall), "
      f"peak {Tp:.2f} N·m (stall at 6 V). Stage efficiency {P['loads']['stage_efficiency']}. "
      "Required safety factor 1.5 at the design load. The Lewis model puts the whole load on one tooth tip, "
      "so absolute values are conservative (real capacity is roughly 1.5-2x higher with a contact ratio near 1.5). "
      "The comparison between materials is what matters: with identical geometry the capacity scales directly "
      "with the allowable stress, so a printed nylon gear carries about 1/3 of a zinc gear and 1/4 of a brass gear.")
    w("")
    w("| tooth set | tangential force @ design | stress @ design | stress @ stall | lightest adequate material | printable? | survives stall? |")
    w("|---|---|---|---|---|---|---|")
    for r in strength_rows:
        w(f"| {r['ref']} | {r['Ft']:.1f} N | {r['sd']:.1f} MPa | {r['sp']:.1f} MPa | {r['rec']} | "
          f"{'yes' if r['printable'] else '**no**'} | {'yes' if r['stall_ok'] else '**no**'} |")
    w("")
    w("Allowable bending stress used (MPa): " + ", ".join(f"{m[0]} {m[1]}" for m in MATERIALS) + ".")
    w("")
    w("## Torque capacity and hybrid plan")
    w("")
    w("Highest continuous output torque each gear can carry (safety factor 1.5) if made from each material. "
      "1 N·m = 10.2 kg·cm. Compare with what your crane needs: load (kg) x drum or arm radius (cm) = kg·cm at the servo output.")
    w("")
    w("| gear | " + " | ".join(m[0] for m in cap_mats) + " | plan for " + f"{need:.2f} N·m ({need * 10.197:.1f} kg·cm) |")
    w("|---|" + "---|" * (len(cap_mats) + 1))
    for gid, c in capacity.items():
        w(f"| {gid} | " + " | ".join(f"{c[m[0]]:.3f} N·m ({c[m[0]] * 10.197:.1f} kg·cm)" for m in cap_mats) + f" | {plan[gid]} |")
    w("")
    printed = [g for g in plan if plan[g].startswith("print")]
    lim_all = min(min(capacity[g][m[0]] for m in cap_mats if m[2] != "metal") for g in capacity if g != "G0")
    best_print = min(max(capacity[g][m[0]] for m in cap_mats if m[2] != "metal") for g in capacity if g != "G0")
    w(f"- Fully printed set, best printable material in every position: limited to **{best_print:.3f} N·m "
      f"({best_print * 10.197:.1f} kg·cm)** continuous at the output.")
    w(f"- Gears that can be printed for the required {need:.2f} N·m: **{', '.join(printed) if printed else 'none'}**. "
      "Every other position needs the original metal gear or a bought spare.")
    w("")
    w("## 3D interference (every pair of parts, assembled and meshed)")
    w("")
    w("| parts | intersection volume |"); w("|---|---|")
    for a, b, v in inter_rows: w(f"| {a} / {b} | {v:.6f} mm³ |")
    w("")
    if fit_rows:
        w("## Housing fit (estimated cavity)")
        w("")
        w("| section | wall margin |"); w("|---|---|")
        for ref, mgn in fit_rows: w(f"| {ref} | {mgn:.2f} mm |")
        w("")
    w("## Files")
    w("")
    for gid, nm in file_names.items():
        keep = gears[gid].get("keep_original")
        w(f"- {gid} {gears[gid]['name']}: `step/{nm}.step`" + ("" if keep else f", `stl/{nm}.stl`") +
          (" (reference only: keep the original part)" if keep else ""))
    w("- `step/assembly.step`: the whole train, positioned and meshed")
    w("- `drawings.pdf`: assembly sheet + one dimensioned sheet per gear")
    with open(os.path.join(out, "REPORT.md"), "w") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
