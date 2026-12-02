"""Geometric, kinematic, interference, strength and manufacturing validation.
Writes 14_VALIDATION_REPORT/validation_results.json plus plot images."""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "14_VALIDATION_REPORT")
FIG = os.path.join(HERE, "..", "..", "14_VALIDATION_REPORT", "figures")

import numpy as np
import params as P
import geneva as G
import parts as PT
import assembly as A
from cadkit import volume, bbox, common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

C, R, LAM = P.CENTRE_DIST, P.CRANK_R, G.LAM


def geometry():
    a = math.radians(180.0 / P.N_SLOTS)
    th_e = -G.ENGAGE_HALF
    px, py = G.pin_xy(th_e)
    # pin velocity direction at entry (CCW) and slot direction at entry
    t = math.radians(th_e)
    v = np.array([-math.sin(t), math.cos(t)])
    s = np.array([P.X_WHEEL - px, -py]); s /= np.linalg.norm(s)
    entry_angle = math.degrees(math.acos(abs(float(v @ s))))
    wheel, cam, pin, shaft = G.shapely_models(512)
    from shapely.geometry import Point, Polygon
    from shapely import affinity
    from shapely.ops import unary_union
    # rim land between locking arc and slot mouth chamfer
    x = (P.WHEEL_R ** 2 + C ** 2 - P.LOCK_ARC_R ** 2) / (2 * C)
    a_lock = math.degrees(math.acos(x / P.WHEEL_R))
    a_wall = 30.0 - math.degrees(math.asin((G.SLOT_HALF + P.SLOT_MOUTH_CHAMFER) / P.WHEEL_R))
    land = math.radians(a_wall - a_lock) * P.WHEEL_R
    # minimum wall between slot and locking arc
    slot = affinity.rotate(unary_union([Polygon(G.slot_polygon_local()),
                                        Point(G.R_SLOT_END_CENTRE, 0).buffer(G.SLOT_HALF, 256)]), 30, origin=(0, 0))
    arc = Point(C, 0).buffer(P.LOCK_ARC_R, 512)
    min_wall = slot.distance(arc)
    hub_web = G.R_SLOT_END - (P.SHAFT_BODY_D + P.FIT_HUB_BORE) / 2.0
    return {
        "n_slots": P.N_SLOTS, "wheel_od": P.WHEEL_OD, "centre_distance": C, "crank_radius": R,
        "R_over_C": LAM, "R_check_C_sin30": C * math.sin(a), "slot_mouth_radius_C_cos30": C * math.cos(a),
        "given_C": 50.0, "given_R": 25.0, "given_mouth_radius": 50.0 * math.cos(a),
        "overhang_if_C50": P.WHEEL_R - 50.0 * math.cos(a),
        "pin_entry_angle_to_slot_deg": entry_angle,
        "slot_width": P.SLOT_W, "pin_d": P.PIN_D, "slot_clearance_per_side": (P.SLOT_W - P.PIN_D) / 2,
        "slot_inner_end_radius": G.R_SLOT_END, "pin_min_radius_from_wheel_axis": C - R,
        "slot_bottom_clearance": P.SLOT_BOTTOM_CLEAR, "slot_length": P.WHEEL_R - G.R_SLOT_END,
        "lock_cam_r": P.LOCK_CAM_R, "lock_arc_r": P.LOCK_ARC_R, "relief_r": P.RELIEF_R,
        "rim_land_mm": land, "rim_land_deg": a_wall - a_lock, "min_wall_slot_to_lock_arc": min_wall,
        "hub_web_slot_to_bore": hub_web, "wheel_area_mm2": wheel.area, "cam_area_mm2": cam.area,
    }


def kinematic_tables():
    rpm = P.MOTOR_SPEED_RPM
    w_in = rpm * 2 * math.pi / 60.0
    th = np.linspace(-60, 60, 2401)
    rows = np.array([G.kinematics(t) for t in th])
    beta, wr, ar = rows[:, 0], rows[:, 1], rows[:, 2]
    i_wmax = int(np.argmax(np.abs(wr))); i_amax = int(np.argmax(np.abs(ar)))
    # numerical cross-check of the closed form against the placement function
    num = [abs((G.wheel_angle(t) - G.wheel_angle(-60.0)) + (beta[i] + 30.0)) for i, t in enumerate(th)]
    full = np.linspace(-180, 180, 3601)
    psi = np.array([G.wheel_angle(t) for t in full])
    moving = np.abs(np.gradient(psi)) > 1e-9
    index_span = float(full[moving].max() - full[moving].min()) if moving.any() else 0.0
    T_cyc = 60.0 / rpm
    wheel_I = wheel_inertia()
    return {
        "input_speed_rpm": rpm, "omega_in_rad_s": w_in, "cycle_time_s": T_cyc,
        "index_angle_driver_deg": 2 * G.ENGAGE_HALF, "dwell_angle_driver_deg": 360 - 2 * G.ENGAGE_HALF,
        "index_time_s": T_cyc * (2 * G.ENGAGE_HALF) / 360, "dwell_time_s": T_cyc * (360 - 2 * G.ENGAGE_HALF) / 360,
        "output_step_deg": float(psi[-1] - psi[0]), "output_step_from_sweep_deg": float(psi[-1] - psi[0]),
        "index_span_from_sweep_deg": index_span,
        "max_omega_ratio": float(wr[i_wmax]), "max_omega_at_theta": float(th[i_wmax]),
        "max_omega_out_rad_s": float(wr[i_wmax] * w_in), "max_omega_out_rpm": float(wr[i_wmax] * rpm),
        "max_alpha_ratio": float(abs(ar[i_amax])), "max_alpha_at_theta": float(th[i_amax]),
        "max_alpha_out_rad_s2": float(abs(ar[i_amax]) * w_in ** 2),
        "closed_form_vs_placement_max_err_deg": float(max(num)),
        "entry_omega_ratio": float(G.kinematics(-60)[1]), "entry_alpha_ratio": float(G.kinematics(-60)[2]),
        "wheel_inertia_kgm2": wheel_I,
        "inertia_torque_wheel_Nm": wheel_I * abs(ar[i_amax]) * w_in ** 2,
        "series": {"theta": th[::20].tolist(), "beta": beta[::20].tolist(), "w": wr[::20].tolist(), "a": ar[::20].tolist()},
    }


def wheel_inertia():
    """Mass moment of inertia of wheel + output shaft + collar about the output axis (PLA)."""
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    from OCP.gp import gp_Ax1, gp_Pnt, gp_Dir
    tot = 0.0
    for key in ("geneva_wheel", "output_shaft", "shaft_collar", "inner_race_spacer"):
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(A.shape_of(key), g)
        I = g.MomentOfInertia(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)))  # mm^5 (density 1)
        tot += I * P.PLA_DENSITY * 1e-3 * 1e-6   # g->kg, mm^2->m^2
    return tot


def sweep_2d(step=0.1):
    m = G.shapely_models(512)
    res = {"pin": (9e9, None), "cam": (9e9, None), "shaft": (9e9, None)}
    overlaps = 0
    ths = np.arange(-180.0, 180.0, step)
    for th in ths:
        w, c, p, s = G.place(m, th, G.wheel_angle(th))
        for k, o in (("pin", p), ("cam", c), ("shaft", s)):
            if w.intersects(o) and w.intersection(o).area > 1e-9:
                overlaps += 1; d = -w.intersection(o).area
            else:
                d = w.distance(o)
            if d < res[k][0]:
                res[k] = (d, float(th))
    return {"step_deg": step, "positions": len(ths), "overlaps": overlaps,
            "min_clear_pin_slot": res["pin"][0], "at_pin": res["pin"][1],
            "min_clear_cam_wheel": res["cam"][0], "at_cam": res["cam"][1],
            "min_clear_input_shaft_wheel": res["shaft"][0], "at_shaft": res["shaft"][1]}


def lock_freeplay(step=1.0):
    m = G.shapely_models(512)

    def free(th, sign):
        psi0 = G.wheel_angle(th)
        lo, hi = 0.0, 30.0
        w, c, p, s = G.place(m, th, psi0 + sign * hi)
        if not (w.intersects(c) or w.intersects(p)):
            return 30.0
        for _ in range(22):
            mid = (lo + hi) / 2.0
            w, c, p, s = G.place(m, th, psi0 + sign * mid)
            if w.intersects(c) or w.intersects(p):
                hi = mid
            else:
                lo = mid
        return lo
    ths = np.arange(-180.0, 180.0 + 1e-9, step)
    fwd = [free(t, -1) for t in ths]   # in indexing direction (clockwise)
    back = [free(t, +1) for t in ths]
    dwell = [i for i, t in enumerate(ths) if abs(G.wrap180(t)) > G.ENGAGE_HALF + 1e-9]
    core = [i for i in dwell if abs(G.wrap180(ths[i])) >= 75.0]
    return {"theta": ths.tolist(), "free_fwd": fwd, "free_back": back,
            "dwell_max_back_deg": max(back[i] for i in dwell),
            "dwell_max_fwd_deg": max(fwd[i] for i in dwell),
            "core_dwell_max_deg": max(max(fwd[i], back[i]) for i in core),
            "core_dwell_range": "|theta| >= 75 deg (210 deg of the 240 deg dwell)"}


def min_dist(a, b):
    d = BRepExtrema_DistShapeShape(a, b); d.Perform()
    return d.Value()


def sweep_3d(step=2.0):
    angles = sorted(set(list(np.arange(-180.0, 180.0, step)) + [-61.0, -60.0, -59.0, 0.0, 59.0, 60.0, 61.0]))
    bad = []
    pairs = 0
    t0 = time.time()
    for th in angles:
        h, c, n = A.interference(float(th), only_moving=True)
        pairs += c
        for x in h:
            if not x[3]:
                bad.append((float(th),) + x)
    key = {}
    for th in (-60.0, -30.0, 0.0, 30.0, 60.0, 120.0, 180.0):
        ins = {i.name: i for i in A.instances(th)}
        w = ins["Geneva wheel"].shape()
        key[f"{th:+.0f}"] = {"pin_to_wheel": min_dist(ins["Driving pin"].shape(), w),
                             "cam_to_wheel": min_dist(ins["Locking cam"].shape(), w),
                             "disc_to_wheel": min_dist(ins["Driver disc"].shape(), w),
                             "input_shaft_to_wheel": min_dist(ins["Input shaft"].shape(), w)}
    return {"poses": len(angles), "pair_checks": pairs, "collisions": bad, "seconds": time.time() - t0,
            "key_pose_min_distances": key}


def static_full():
    h, c, n = A.interference(A.HOME_THETA)
    return {"instances": n, "pairs_checked_after_bbox": c,
            "hits": [dict(a=x[0], b=x[1], volume=x[2], note=x[3]) for x in h]}


def strength():
    T = P.MOTOR_TORQUE_NM * 1000.0            # N.mm (design = 1 N.m, also used as stall/jam case)
    F_pin_mid = T / R                         # pin force at mid-index (moment arm = R)
    L_arm = (P.Z_WHEEL_BOT + P.WHEEL_T / 2.0) - P.Z_DISC_TOP     # load point above disc face
    M_pin = F_pin_mid * L_arm
    sig_pin = 32 * M_pin / (math.pi * P.PIN_D ** 3)
    tau_pin = 4 / 3 * F_pin_mid / (math.pi * P.PIN_D ** 2 / 4)
    # shaft torsion: smallest section carrying torque (input journal under coupling with D-flat)
    d = P.SHAFT_JOURNAL_D
    tau_8 = 16 * T / (math.pi * d ** 3)
    tau_10 = 16 * T / (math.pi * P.SHAFT_BODY_D ** 3)
    kt_flat = 1.0   # D-flat confined to the coupling bore (torque enters there); critical section is the round journal
    # slot contact bearing pressure on PLA (projected area pin d x wheel t)
    p_slot = F_pin_mid / (P.PIN_D * P.WHEEL_T)
    # output shaft bending (simply supported between bearings, load at wheel plane)
    z1, z2 = (P.Z_LBRG_BOT + P.Z_LBRG_TOP) / 2, (P.Z_UBRG_BOT + P.Z_UBRG_TOP) / 2
    a = (P.Z_WHEEL_BOT + P.WHEEL_T / 2) - z1; b = z2 - (P.Z_WHEEL_BOT + P.WHEEL_T / 2); L = z2 - z1
    M_out = F_pin_mid * a * b / L
    sig_out = 32 * M_out / (math.pi * P.SHAFT_BODY_D ** 3)
    # bearing loads
    Rb1, Rb2 = F_pin_mid * b / L, F_pin_mid * a / L
    # torque needed to accelerate the wheel at 30 rpm
    kin = kinematic_tables()
    # output torque available at mid-index with 1 N.m input
    return {
        "design_input_torque_Nm": P.MOTOR_TORQUE_NM, "pin_force_mid_index_N": F_pin_mid,
        "pin_cantilever_mm": L_arm, "pin_bending_stress_MPa": sig_pin, "pin_shear_MPa": tau_pin,
        "pin_steel_yield_MPa": 500.0, "pin_SF": 500.0 / sig_pin,
        "pin_if_PLA_SF": P.PLA_UTS_XY / sig_pin,
        "shaft_tau_8mm_MPa": tau_8, "shaft_tau_8mm_with_flat_MPa": tau_8 * kt_flat,
        "shaft_tau_10mm_MPa": tau_10, "PETG_shear_strength_MPa": 0.5 * P.PETG_UTS_Z,
        "shaft_SF_torsion": 0.5 * P.PETG_UTS_Z / (tau_8 * kt_flat),
        "slot_contact_pressure_MPa": p_slot, "PLA_bearing_allow_MPa": 20.0,
        "output_shaft_bending_MPa": sig_out, "bearing_load_lower_N": Rb1, "bearing_load_upper_N": Rb2,
        "inertia_torque_Nm": kin["inertia_torque_wheel_Nm"],
        "torque_margin_vs_inertia": P.MOTOR_TORQUE_NM / max(kin["inertia_torque_wheel_Nm"], 1e-9),
    }


def manufacturing():
    bed = (220.0, 220.0, 250.0)
    rows = []
    for pid, key, name, fn, qty, mat, src, printable in PT.PART_INFO:
        if not printable:
            continue
        bb = bbox(A.shape_of(key))
        dims = sorted([bb[3] - bb[0], bb[4] - bb[1]], reverse=True) + [bb[5] - bb[2]]
        fits = dims[0] <= bed[0] and dims[1] <= bed[1] and dims[2] <= bed[2]
        rows.append(dict(pid=pid, key=key, dims=[round(x, 2) for x in dims], fits_220x220x250=fits,
                         volume_cm3=volume(A.shape_of(key)) / 1000.0))
    # fastener engagement
    fast = {
        "housing_M3x20": "retainer 3 + housing 11 + plate 6 = 20 mm grip; nut in 2.6 mm pocket - full nut engagement",
        "bridge_M4x20": "base 6 mm + 14 mm into wall; captive nut at 8-11.4 mm above base -> 3.2 mm nut fully engaged, 2.6 mm protrusion inside hole",
        "bracket_M3x16": "bridge 6 mm + 10 mm into wall; captive nut at 6-8.6 mm -> full engagement",
        "motor_M3x8": "head counterbored 3.2 mm in 6 mm plate -> 2.8 mm plate + 5.2 mm thread into motor (verify motor thread depth >= 5.5 mm)",
        "cam_M3x10": "cam 3 mm under head + disc 5 mm + nut 2.4 -> 2 mm protrusion below disc (clear of hub and retainer)",
    }
    return {"bed": bed, "parts": rows, "fasteners": fast}


def figures(kin, lock):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(FIG, exist_ok=True)
    th = np.linspace(-180, 180, 3601)
    psi = [G.wheel_angle(t) for t in th]
    full = []
    for t in th:
        tt = G.wrap180(t)
        if abs(tt) <= G.ENGAGE_HALF:
            _, w, a = G.kinematics(tt)
        else:
            w = a = 0.0
        full.append((w, a))
    full = np.array(full)
    fig, ax = plt.subplots(3, 1, figsize=(8, 8.4), sharex=True)
    ax[0].plot(th, psi, color="#1f5fa8"); ax[0].set_ylabel("Wheel angle ψ [deg]")
    ax[0].axvspan(-60, 60, color="#f3c623", alpha=0.25, label="Indexing (120°)")
    ax[0].legend(loc="lower left"); ax[0].set_title("Output motion over one driver revolution (θ = pin angle; 0° = mid-index)")
    ax[1].plot(th, -full[:, 0], color="#d9480f"); ax[1].set_ylabel("ω_out / ω_in [-]")
    ax[2].plot(th, -full[:, 1], color="#2b8a3e"); ax[2].set_ylabel("α_out / ω_in² [-]")
    ax[2].set_xlabel("Driver angle θ [deg]")
    for a in ax:
        a.grid(alpha=0.3); a.axvline(-60, color="k", lw=0.6, ls="--"); a.axvline(60, color="k", lw=0.6, ls="--")
        a.set_xlim(-180, 180); a.set_xticks(range(-180, 181, 30))
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "kinematics.png"), dpi=160); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(lock["theta"], lock["free_back"], label="Free play against indexing direction (CCW)", color="#1f5fa8")
    ax.plot(lock["theta"], lock["free_fwd"], label="Free play in indexing direction (CW)", color="#d9480f")
    ax.axvspan(-60, 60, color="#f3c623", alpha=0.25, label="Indexing - wheel driven by pin")
    ax.set_ylim(0, 4); ax.set_xlim(-180, 180); ax.set_xticks(range(-180, 181, 30))
    ax.set_xlabel("Driver angle θ [deg]"); ax.set_ylabel("Wheel free rotation [deg]")
    ax.set_title("Locking check: wheel rotation possible before contact with cam/pin")
    ax.grid(alpha=0.3); ax.legend(fontsize=7, loc="upper center")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "lock_freeplay.png"), dpi=160); plt.close(fig)


def motion_frames():
    """Top-view engineering frames at key positions + animated GIF."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    from shapely.geometry import Point
    from shapely import affinity
    os.makedirs(FIG, exist_ok=True)
    m = G.shapely_models(256)
    disc = Point(0, 0).buffer(35.0, 128)

    def patch(geom, **kw):
        polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
        verts, codes = [], []
        for pg in polys:
            for ring in [pg.exterior] + list(pg.interiors):
                xy = list(ring.coords)
                verts += xy; codes += [MPath.MOVETO] + [MPath.LINETO] * (len(xy) - 2) + [MPath.CLOSEPOLY]
        return PathPatch(MPath(verts, codes), **kw)

    def draw(ax, th, title):
        psi = G.wheel_angle(th)
        w, c, p, s = G.place(m, th, psi)
        d = affinity.translate(disc, P.X_DRIVER, 0)
        ax.add_patch(patch(d, fc="#f8d7b5", ec="#d9480f", lw=0.6, zorder=1))
        ax.add_patch(patch(w, fc="#a9c8ec", ec="#1f5fa8", lw=0.8, zorder=2, alpha=0.95))
        ax.add_patch(patch(c, fc="#f6d55c", ec="#9c7a00", lw=0.8, zorder=3))
        ax.add_patch(patch(p, fc="#555", ec="k", lw=0.6, zorder=4))
        ax.add_patch(patch(s, fc="#7bc47f", ec="#2b8a3e", lw=0.6, zorder=3))
        ax.add_patch(patch(affinity.translate(Point(0, 0).buffer(5, 64), P.X_WHEEL, 0), fc="#7bc47f", ec="#2b8a3e", lw=0.6, zorder=3))
        ax.add_patch(plt.Circle((P.X_DRIVER, 0), R, fill=False, ls="--", lw=0.5, color="#666", zorder=5))
        # wheel reference mark on slot 0 (30 deg)
        a = math.radians(30 + psi)
        ax.plot([P.X_WHEEL, P.X_WHEEL + 38 * math.cos(a)], [0, 38 * math.sin(a)], color="#c92a2a", lw=1.2, zorder=6)
        ax.set_xlim(-72, 86); ax.set_ylim(-55, 55); ax.set_aspect("equal"); ax.axis("off")
        state = "INDEXING" if abs(G.wrap180(th)) < G.ENGAGE_HALF else ("ENGAGE / DISENGAGE" if abs(abs(G.wrap180(th)) - 60) < 1e-6 else "DWELL - LOCKED")
        ax.set_title(f"{title}\nθ = {th:+.0f}°   ψ = {psi:+.2f}°   {state}", fontsize=8)

    keys = [(-180.0, "1  Home, mid-dwell"), (-90.0, "2  Dwell, approaching"), (-60.0, "3  Pin entry (tangential)"),
            (-30.0, "4  Indexing"), (0.0, "5  Mid-index (max speed)"), (30.0, "6  Indexing"),
            (60.0, "7  Pin exit (tangential)"), (90.0, "8  Dwell, locked"), (179.0, "9  End of revolution")]
    fig, axs = plt.subplots(3, 3, figsize=(11.5, 8.6))
    for ax, (th, t) in zip(axs.ravel(), keys):
        draw(ax, th, t)
    fig.suptitle("Motion sequence - plan view in wheel plane (driver CCW, wheel CW, red line = slot-0 reference)", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "motion_sequence.png"), dpi=170); plt.close(fig)
    from PIL import Image
    frames = []
    for th in np.arange(-180, 180, 5.0):
        fig, ax = plt.subplots(figsize=(5.2, 3.7))
        draw(ax, float(th), "Six-slot Geneva - motion simulation")
        fig.tight_layout(); fig.canvas.draw()
        frames.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:, :, :3]).convert("P", palette=Image.ADAPTIVE))
        plt.close(fig)
    frames[0].save(os.path.join(OUT, "GNV_motion_simulation.gif"), save_all=True, append_images=frames[1:], duration=60, loop=0)


def run():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    res = {"geometry": geometry()}
    print("geometry ok"); res["kinematics"] = kinematic_tables(); print("kinematics ok")
    res["sweep_2d"] = sweep_2d(0.1); print("2d sweep ok", res["sweep_2d"])
    res["lock"] = lock_freeplay(1.0); print("lock ok")
    res["static_interference"] = static_full(); print("static ok", len(res["static_interference"]["hits"]))
    res["motion_interference"] = sweep_3d(2.0); print("3d sweep ok", len(res["motion_interference"]["collisions"]))
    res["strength"] = strength(); res["manufacturing"] = manufacturing()
    figures(res["kinematics"], res["lock"]); motion_frames()
    res["runtime_s"] = time.time() - t0
    with open(os.path.join(OUT, "validation_results.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)
    return res


if __name__ == "__main__":
    r = run()
    print(json.dumps({k: v for k, v in r["geometry"].items()}, indent=1))
    print({k: v for k, v in r["kinematics"].items() if k != "series"})
    print(r["strength"])
