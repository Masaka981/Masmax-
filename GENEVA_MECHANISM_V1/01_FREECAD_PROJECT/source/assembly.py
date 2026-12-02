"""
Assembly definition: every component instance (printed, purchased, fasteners)
with its placement as a function of driver angle theta.

theta (deg) = angular position of the driving pin about the input axis,
measured from +X (pin pointing at the output axis = mid-index).  The home
pose theta = 180 deg is mid-dwell with the wheel locked.
"""
import math
from functools import lru_cache
import params as P
import geneva as G
import parts as PT
from cadkit import make_trsf, trsf_shape, bbox, common, volume, fuse
from OCP.gp import gp_Trsf

XD, XW, R = P.X_DRIVER, P.X_WHEEL, P.CRANK_R
HOME_THETA = 180.0


@lru_cache(maxsize=None)
def shape_of(key):
    builders = {row[1]: row[3] for row in PT.PART_INFO}
    builders.update({
        "bearing_20x8x8": PT.bearing_model, "motor_body": PT.motor_body, "motor_shaft": PT.motor_shaft,
        "dc_gear_motor": PT.motor_model,
        "m3x20": lambda: PT.socket_screw(3, 20), "m3x16": lambda: PT.socket_screw(3, 16),
        "m3x10": lambda: PT.socket_screw(3, 10), "m3x8": lambda: PT.socket_screw(3, 8),
        "m4x20": lambda: PT.socket_screw(4, 20), "m3_nut": lambda: PT.hex_nut(3),
        "m4_nut": lambda: PT.hex_nut(4), "m3x6_set": lambda: PT.set_screw(6.0),
        "rubber_foot": PT.rubber_foot,
    })
    return builders[key]()


COLORS = {
    "geneva_wheel": (0.10, 0.45, 0.85), "driver_disc": (0.90, 0.45, 0.10), "locking_cam": (0.95, 0.75, 0.10),
    "driving_pin": (0.75, 0.75, 0.78), "input_shaft": (0.20, 0.70, 0.30), "output_shaft": (0.20, 0.70, 0.30),
    "bearing_housing": (0.55, 0.55, 0.60), "bearing_retainer": (0.40, 0.40, 0.45),
    "motor_coupling": (0.80, 0.20, 0.20), "motor_bracket": (0.35, 0.35, 0.38), "base_plate": (0.25, 0.25, 0.28),
    "upper_bridge": (0.45, 0.50, 0.55), "shaft_collar": (0.85, 0.30, 0.55), "inner_race_spacer": (0.70, 0.60, 0.95),
    "bearing_20x8x8": (0.80, 0.80, 0.82), "motor_body": (0.12, 0.12, 0.12), "motor_shaft": (0.80, 0.80, 0.82),
    "rubber_foot": (0.05, 0.05, 0.05),
}
FASTENER_COLOR = (0.62, 0.62, 0.65)


class Inst:
    __slots__ = ("name", "key", "trsf", "group", "explode", "part_id")

    def __init__(self, name, key, trsf, group, explode=(0, 0, 0), part_id=""):
        self.name, self.key, self.trsf, self.group, self.explode, self.part_id = name, key, trsf, group, explode, part_id

    def color(self):
        return COLORS.get(self.key, FASTENER_COLOR)

    def shape(self, exploded=False):
        t = self.trsf
        if exploded and any(self.explode):
            e = make_trsf(*self.explode)
            t = e.Multiplied(t)
        return trsf_shape(shape_of(self.key), t)


def T(dx=0, dy=0, dz=0, rz=0, rx=0, about=(0, 0)):
    return make_trsf(dx, dy, dz, rz, rx, 0, about)


def compose(a, b):
    return a.Multiplied(b)


def instances(theta=HOME_THETA):
    psi = G.wheel_angle(theta)
    ins = []
    pid = {row[1]: row[0] for row in PT.PART_INFO}
    pid.update({"bearing_20x8x8": "GNV-P01", "motor_body": "GNV-P02", "motor_shaft": "GNV-P02"})

    def add(name, key, trsf, group, ex=(0, 0, 0)):
        ins.append(Inst(name, key, trsf, group, ex, pid.get(key, "")))

    # ----- frame
    add("Base plate", "base_plate", T(), "static")
    for i, (x, y) in enumerate(PT.FEET_XY):
        add(f"Rubber foot {i+1}", "rubber_foot", T(x, y, -P.FOOT_H), "static", (0, 0, -30))
    add("Upper support bridge", "upper_bridge", T(), "static", (0, 0, 120))

    # ----- bearing stations
    stations = [("Input lower", XD, P.Z_LH_BOT, P.Z_LBRG_BOT, 0.0), ("Output lower", XW, P.Z_LH_BOT, P.Z_LBRG_BOT, 0.0),
                ("Input upper", XD, P.Z_BRIDGE_TOP, P.Z_UBRG_BOT, 120.0), ("Output upper", XW, P.Z_BRIDGE_TOP, P.Z_UBRG_BOT, 120.0)]
    for label, x, zh, zb, ex in stations:
        add(f"Bearing housing ({label})", "bearing_housing", T(x, 0, zh), "static", (0, 0, ex + 12))
        add(f"Bearing ({label})", "bearing_20x8x8", T(x, 0, zb), "static", (0, 0, ex + 24))
        add(f"Bearing retainer ({label})", "bearing_retainer", T(x, 0, zh + P.HOUSING_H), "static", (0, 0, ex + 36))
        b = P.HOUSING_BOLT_SQ / 2.0
        z_top = zh + P.HOUSING_H + P.RETAINER_T
        z_plate_bot = zh - (P.BASE_T if zh == P.Z_LH_BOT else P.BRIDGE_T)
        for sx in (-1, 1):
            for sy in (-1, 1):
                add(f"Screw M3x20 ({label})", "m3x20", T(x + sx * b, sy * b, z_top), "static", (0, 0, ex + 50))
                add(f"Nut M3 ({label})", "m3_nut", T(x + sx * b, sy * b, z_plate_bot), "static", (0, 0, ex - 14))

    # ----- bridge to base screws (from below) and captive nuts in walls
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * PT.WALL_X, sy * PT.WALL_SCREW_Y
            add("Screw M4x20 (bridge)", "m4x20", T(x, y, 0.0, rx=180), "static", (0, 0, -40))
            add("Nut M4 (bridge wall)", "m4_nut", T(x, y, P.Z_BASE_TOP + 8.0 + 0.1), "static", (sx * 25, 0, 120))

    # ----- motor bracket, motor and screws
    zbt = P.Z_BRIDGE_TOP
    add("DC motor mounting bracket", "motor_bracket", T(XD, 0, zbt), "static", (0, 0, 190))
    for s in (-1, 1):
        for xb in PT.BRK_SCREW_X:
            add("Screw M3x16 (bracket)", "m3x16", T(XD + xb, s * PT.BRK_SCREW_Y, P.Z_BRIDGE_BOT, rx=180), "static", (0, 0, 100))
            add("Nut M3 (bracket wall)", "m3_nut", T(XD + xb, s * PT.BRK_SCREW_Y, zbt + 6.0 + 0.1, rz=30), "static", (0, s * 25, 190))
    zf = P.Z_BRACKET_PLATE_TOP
    add("DC gear motor (body)", "motor_body", T(XD, 0, zf), "static", (0, 0, 250))
    add("DC gear motor (output shaft)", "motor_shaft", T(XD, 0, zf, rz=theta - HOME_THETA), "driver", (0, 0, 250))
    for x, y in PT.motor_hole_xy():
        add("Screw M3x8 (motor)", "m3x8", T(XD + x, y, P.Z_BRACKET_PLATE_BOT + 3.2, rx=180), "static", (0, 0, 165))

    # ----- input (driver) shaft group
    rz_in = theta - HOME_THETA     # shaft flats on +X at home
    def rin(dz, extra=None):
        t = T(XD, 0, dz, rz=rz_in)
        return t if extra is None else compose(t, extra)
    add("Input shaft", "input_shaft", rin(P.SHAFT_BOTTOM), "driver", (0, 0, 60))
    add("Driver disc", "driver_disc", T(XD, 0, P.Z_DISC_BOT, rz=theta), "driver", (0, 0, 75))
    add("Driving pin", "driving_pin", compose(T(XD, 0, P.Z_DISC_BOT, rz=theta), T(R, 0, 0)), "driver", (0, 0, 100))
    add("Locking cam", "locking_cam", T(XD, 0, P.Z_DISC_TOP, rz=theta), "driver", (0, 0, 88))
    for a in PT.CAM_SCREW_ANG:
        cx, cy = PT.CAM_SCREW_R * math.cos(math.radians(a)), PT.CAM_SCREW_R * math.sin(math.radians(a))
        base = T(XD, 0, 0, rz=theta)
        add("Screw M3x10 (cam)", "m3x10", compose(base, T(cx, cy, P.Z_DISC_TOP + P.CAM_T - 3.0)), "driver", (0, 0, 110))
        add("Nut M3 (cam)", "m3_nut", compose(base, T(cx, cy, P.Z_DISC_BOT, rz=a)), "driver", (0, 0, 58))
    add("Inner-race spacer (input)", "inner_race_spacer", rin(P.Z_UBRG_TOP), "driver", (0, 0, 165))
    add("Shaft collar (input)", "shaft_collar", rin(P.Z_SPACER_TOP), "driver", (0, 0, 175))
    add("Motor coupling", "motor_coupling", rin(P.Z_COUPLING_BOT), "driver", (0, 0, 200))

    # ----- output (wheel) shaft group
    def rout(dz):
        return T(XW, 0, dz, rz=psi)
    add("Output shaft", "output_shaft", rout(P.SHAFT_BOTTOM), "wheel", (0, 0, 60))
    add("Geneva wheel", "geneva_wheel", rout(P.Z_WHEEL_BOT), "wheel", (0, 0, 95))
    add("Inner-race spacer (output)", "inner_race_spacer", rout(P.Z_UBRG_TOP), "wheel", (0, 0, 165))
    add("Shaft collar (output)", "shaft_collar", rout(P.Z_SPACER_TOP), "wheel", (0, 0, 175))

    # ----- set screws + captive nuts (radial, on each part's flat side)
    def set_screw(label, group, x0, rz, r_flat, z, r_bore, ex):
        t = T(x0, 0, 0, rz=rz)
        add(f"Set screw M3x6 ({label})", "m3x6_set", compose(t, T(r_flat, 0, z)), group, ex)
        nut = compose(T(r_bore + 0.9 + 0.1, 0, z), make_trsf(ry_deg=90.0))
        add(f"Nut M3 ({label})", "m3_nut", compose(t, nut), group, ex)
    hub_bore_r = (P.SHAFT_BODY_D + P.FIT_HUB_BORE) / 2.0
    clr_r = (P.SHAFT_NOM_D + P.FIT_CLEAR_BORE) / 2.0
    m_r = (P.MOTOR_SHAFT_D + P.FIT_CLEAR_BORE) / 2.0
    body_flat = P.SHAFT_BODY_D / 2.0 - P.SHAFT_FLAT
    jflat = P.SHAFT_JOURNAL_D / 2.0 - 0.5
    set_screw("driver hub", "driver", XD, rz_in, body_flat, P.Z_DISC_BOT - P.HUB_H / 2.0, hub_bore_r, (40, 0, 75))
    set_screw("wheel hub", "wheel", XW, psi, body_flat, P.Z_WHEEL_TOP + P.HUB_H / 2.0, hub_bore_r, (40, 0, 95))
    set_screw("input collar", "driver", XD, rz_in, P.SHAFT_JOURNAL_D / 2.0, P.Z_SPACER_TOP + P.COLLAR_H / 2.0, clr_r, (30, 0, 175))
    set_screw("output collar", "wheel", XW, psi, P.SHAFT_JOURNAL_D / 2.0, P.Z_SPACER_TOP + P.COLLAR_H / 2.0, clr_r, (30, 0, 175))
    set_screw("coupling lower", "driver", XD, rz_in, jflat, P.Z_COUPLING_BOT + P.COUPLING_LOWER_BORE / 2.0, clr_r, (30, 0, 200))
    zc = P.Z_COUPLING_BOT + (P.COUPLING_LOWER_BORE + P.COUPLING_WEB + P.COUPLING_L) / 2.0
    set_screw("coupling upper", "driver", XD, rz_in, P.MOTOR_SHAFT_D / 2.0 - P.MOTOR_SHAFT_FLAT, zc, m_r, (30, 0, 200))
    return ins


# ---------------------------------------------------------------- interference
def _bb_overlap(a, b, tol=0.01):
    return not (a[3] < b[0] - tol or b[3] < a[0] - tol or a[4] < b[1] - tol or b[4] < a[1] - tol
                or a[5] < b[2] - tol or b[5] < a[2] - tol)


# intended fits that are modelled with nominal overlap (documented, not defects)
INTENDED = {frozenset(("driving_pin", "driver_disc")): "Press fit: Ø4.00 steel dowel in Ø3.95 hole (0.05 mm diametral interference)"}


def interference(theta=HOME_THETA, only_moving=False, vol_tol=1e-3):
    ins = instances(theta)
    shapes = [i.shape() for i in ins]
    boxes = [bbox(s) for s in shapes]
    hits, checked = [], 0
    for a in range(len(ins)):
        for b in range(a + 1, len(ins)):
            ga, gb = ins[a].group, ins[b].group
            if only_moving and (ga == gb):
                continue
            if not _bb_overlap(boxes[a], boxes[b]):
                continue
            checked += 1
            v = volume(common(shapes[a], shapes[b]))
            if v > vol_tol:
                note = INTENDED.get(frozenset((ins[a].key, ins[b].key)), "")
                hits.append((ins[a].name, ins[b].name, v, note))
    return hits, checked, len(ins)
