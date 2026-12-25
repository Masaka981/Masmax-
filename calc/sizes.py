"""Bag size calculator. All constants live in config.json.

Usage: python3 -m calc.sizes W G H [--unit cm|mm] [--gsm 80]
       python3 -m calc.sizes 14 7 27
"""
import argparse
import json
import math
from pathlib import Path

HERE = Path(__file__).parent
UNIT_TO_MM = {"mm": 1.0, "cm": 10.0}


def load_config(path=HERE / "config.json"):
    return json.loads(Path(path).read_text())


def load_presets(path=HERE / "presets.json"):
    return json.loads(Path(path).read_text())


def feed_steps_per_mm(cfg=None):
    f = (cfg or load_config())["feed"]
    steps_per_roller_rev = (
        f["motor_steps_per_rev"] * f["microsteps"] * f["motor_revs_per_roller_rev"]
    )
    return steps_per_roller_rev / (math.pi * f["roller_diameter_mm"])


def calculate(W, G, H, gsm=80, unit="cm", steps_per_mm=None, cfg=None):
    """Return blank size, paper use, feed steps and output for one bag size.

    unit is explicit ("cm" or "mm"), never guessed. steps_per_mm overrides the
    theoretical value with a calibrated one from a preset. Raises ValueError
    for sizes outside the machine's range.
    """
    cfg = cfg or load_config()
    if unit not in UNIT_TO_MM:
        raise ValueError(f"unit must be 'cm' or 'mm', got {unit!r}")
    if not gsm > 0:
        raise ValueError("gsm must be positive")
    W, G, H = (v * UNIT_TO_MM[unit] for v in (W, G, H))
    for name, value in (("W", W), ("G", G), ("H", H)):
        low, high = cfg["range_mm"][name]
        if not low <= value <= high:
            raise ValueError(
                f"{name} = {value:g} mm is outside the machine range {low}-{high} mm"
            )

    geo, out = cfg["geometry"], cfg["output"]
    blank_width = 2 * (W + G) + geo["glue_flap_mm"]
    blank_length = H + G + geo["top_fold_mm"]
    area = blank_width * blank_length / 1e6
    if steps_per_mm is None:
        steps_per_mm = feed_steps_per_mm(cfg)
    is_long = H > out["long_bag_above_H_mm"]
    rate = out["bags_per_min_long"] if is_long else out["bags_per_min"]
    return {
        "blank_width_mm": blank_width,
        "blank_length_mm": blank_length,
        "paper_area_m2": area,
        "paper_g": area * gsm * geo["waste_factor"],
        "feed_steps_per_cut": round(blank_length * steps_per_mm),
        "cycle_time_s": 60 / rate,
        "bags_per_shift": round(rate * 60 * out["shift_hours"] * out["efficiency"]),
    }


def main():
    p = argparse.ArgumentParser(description="Paper bag size calculator")
    for name in ("W", "G", "H"):
        p.add_argument(name, type=float)
    p.add_argument("--unit", choices=sorted(UNIT_TO_MM), default="cm")
    p.add_argument("--gsm", type=float, default=80)
    a = p.parse_args()
    try:
        result = calculate(a.W, a.G, a.H, a.gsm, a.unit)
    except ValueError as e:
        p.error(str(e))
    for key, value in result.items():
        print(f"{key:20} {value:g}")


if __name__ == "__main__":
    main()
