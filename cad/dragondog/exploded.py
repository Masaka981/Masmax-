"""Exploded layouts of the DragonDog sub-assemblies (shared by the PDF exploded-view sheets and the release export).

Every function returns {component key: shape} in body coordinates (mm), components moved apart along their assembly
direction. Keys keep the model names, so partnumbers.pn_of(key, leg) gives the part number of each component.
"""
import cadquery as cq

import legs
import params as P
import tail as T


def _mv(s, d):
    return s.translate(cq.Vector(*d)) if any(d) else s


# ------------------------------------------------------------------ body / chassis
BODY_OFF = {"tray": (0, 0, 0), "pcb_clamp_R": (0, 0, 28), "pcb_clamp_F": (0, 0, 28), "shelf": (0, 0, 55),
            "cover": (0, 0, 105), "ridge": (0, 0, 150), "F_station": (75, 0, 0), "R_station": (-75, 0, 0),
            "F_cap": (75, 0, 70), "R_cap": (-75, 0, 70), "rump": (-75, 0, 110)}


BODY_OFF.update({"battery": (0, 0, 80), "hc05": (0, 0, 70), "dc_jack": (0, 45, 0)})   # stage 7


def body(BODY):
    return {k: _mv(v, BODY_OFF.get(k, (0, 0, 0))) for k, v in BODY.items() if not k.startswith("harness")}


# ------------------------------------------------------------------ one leg (leg frame of a left leg, zero pose)
LEG_GROUP_OFF = {"BODY": (0, 0, 0), "BRACKET": (0, 45, 0), "THIGH": (-40, 120, 0), "SHANK": (-40, 185, -35),
                 "CRANK": (-40, 225, 0), "LINK": (-40, 262, 0)}
LEG_PART_OFF = {"hip_cheek": (0, 85, 30), "hip_servo": (0, -60, 35), "knee_servo": (0, -75, 0),
                "abd_servo": (-75, 0, 0), "abd_ear_bar_lo": (-100, 0, 0), "abd_ear_bar_up": (-100, 0, 0),
                "abd_ear_screws": (-50, 0, 0), "hip_ear_screws": (0, 25, 35), "knee_ear_screws": (0, -105, 0),
                "abd_coupler": (-32, 0, 0), "abd_spacer": (-16, 0, 0),
                "608a_in": (-8, 0, 0), "608a_out": (8, 0, 0), "abd_bolt": (60, 0, 0), "abd_nut": (-55, 0, 0),
                "abd_sleeve": (30, 0, 0), "hip_bolt": (0, 120, 0), "knee_bolt": (0, 120, 0),
                "hip_nyloc": (0, -40, 0), "knee_nyloc": (0, -40, 0), "foot": (0, 0, -30),
                "hip_lead_key": (0, 60, 35)}


def leg(G, th=(0.0, 0.0, 0.0)):
    posed = legs.pose_leg(G, *th)
    out = {}
    for g, d in posed.items():
        for k, s in d.items():
            o = [a + b for a, b in zip(LEG_GROUP_OFF[g], LEG_PART_OFF.get(k, (0, 0, 0)))]
            out[k] = _mv(s, o)
    return out


# ------------------------------------------------------------------ head and neck
HEAD_OFF = {"neck_mount": (0, 0, 0), "yaw_servo": (0, 0, 32), "yaw_horn": (0, 0, 52), "yaw_yoke": (0, 0, 70),
            "pitch_servo": (0, 75, 70), "pivot_bush": (0, -45, 70), "pitch_horn": (0, 42, 70),
            "head_L": (45, 55, 110), "head_R": (45, -55, 110), "pivot_screw": (0, -65, 70)}


def head(HG):
    import head_tail as H
    return {k: _mv(v, HEAD_OFF.get(k, (0, 0, 0))) for d in H.pose_head(HG, 0, 0).values() for k, v in d.items()}


# ------------------------------------------------------------------ tail and tail drive
DRIVE_OFF = {"tail_cassette": (0, 0, 0), "tail_servo_UD": (0, 0, 45), "tail_servo_LR": (0, 0, 45),
             "tail_horn_UD": (0, 0, 72), "tail_horn_LR": (0, 0, 72), "tail_drum_UD": (0, 0, 88),
             "tail_drum_LR": (0, 0, 88), "tail_eyelet": (0, 0, 70), "tail_liner_up": (-20, 0, 0),
             "tail_liner_down": (-20, 0, 0), "tail_liner_left": (-20, 0, 0), "tail_liner_right": (-20, 0, 0)}


def tail(TL, DRIVE):
    out = {}
    for k, v in T.pose_tail(TL, [0.0] * P.TAIL_N, 0.0).items():
        i = int(k[8:]) if k.startswith("tail_seg") else 0
        out[k] = _mv(v, (-14.0 * i - 8.0, 0, 0) if i else (-8.0, 0, 0))
    for k, v in DRIVE.items():
        out[k] = _mv(v, DRIVE_OFF.get(k, (0, 0, 0)))
    return out


# ------------------------------------------------------------------ whole robot, sub-assemblies pulled apart
SUB_OFF = {"BODY": (0, 0, 0), "HEAD": (70, 0, 90), "TAIL": (-90, 0, 0)}


def leg_off(name):
    sx, sy = {"FL": (1, 1), "FR": (1, -1), "RL": (-1, 1), "RR": (-1, -1)}[name]
    return (40 * sx, 90 * sy, -20)
