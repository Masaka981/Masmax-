"""Build cost against budget, and cost per bag for each preset.

Run from the repository root: python3 -m costing.unit_cost
"""
import csv
import json
from pathlib import Path

from calc.sizes import calculate, load_config, load_presets

HERE = Path(__file__).parent


def load_costs():
    return json.loads((HERE / "cost_config.json").read_text())


def load_bom():
    with open(HERE / "bom.csv", newline="") as fh:
        return [{**r, "quantity": int(r["quantity"]), "unit_cost_tzs": float(r["unit_cost_tzs"]),
                 "total_tzs": float(r["total_tzs"])} for r in csv.DictReader(fh)]


def build_cost(c=None, bom=None):
    """Parts total and total with contingency, computed from quantity x price."""
    c, bom = c or load_costs(), bom or load_bom()
    parts = sum(r["quantity"] * r["unit_cost_tzs"] for r in bom)
    return parts, parts * (1 + c["contingency"])


def bag_cost(W, G, H, c=None, machine_tzs=None):
    """Cost items per bag in TZS. W, G, H in mm."""
    c = c or load_costs()
    if machine_tzs is None:
        machine_tzs = build_cost(c)[1]
    cfg = load_config()
    s = calculate(W, G, H, c["gsm"], "mm")
    bags = s["bags_per_shift"]
    seam = cfg["geometry"]["glue_flap_mm"] * s["blank_length_mm"]
    glue_g = (seam + W * G) / 1e6 * c["wet_glue_g_per_m2"]
    per_day = machine_tzs / c["working_days_per_year"]
    items = {
        "paper": s["paper_g"] / 1000 * c["paper_tzs_per_kg"],
        "labour": c["operators"] * c["wage_tzs_per_day"] / bags,
        "electricity": c["average_power_kw"] * cfg["output"]["shift_hours"] * c["electricity_tzs_per_kwh"] / bags,
        "glue": glue_g / 1000 * c["glue_tzs_per_kg"],
        "machine": per_day / c["machine_life_years"] / bags,
        "maintenance": per_day * c["maintenance_per_year"] / bags,
    }
    items["total"] = sum(items.values())
    return items


def main():
    c, rate = load_costs(), load_config()["tzs_per_usd"]
    parts, total = build_cost(c)
    gap = c["budget_tzs"] - total
    print(f"Parts                 TZS {parts:>12,.0f}")
    print(f"With contingency      TZS {total:>12,.0f}  (USD {total / rate:,.0f})")
    print(f"Budget                TZS {c['budget_tzs']:>12,.0f}  ({'under' if gap >= 0 else 'OVER'} by {abs(gap):,.0f})")
    unverified = sum(r["price_status"] != "quoted" for r in load_bom())
    print(f"Prices not yet quoted: {unverified} of {len(load_bom())}\n")
    costs = {n: bag_cost(p["W_mm"], p["G_mm"], p["H_mm"], c) for n, p in load_presets()["presets"].items()}
    print(f"{'TZS per bag':12}" + "".join(f"{n:>9}" for n in costs))
    for key in next(iter(costs.values())):
        print(f"{key:12}" + "".join(f"{v[key]:9.2f}" for v in costs.values()))


if __name__ == "__main__":
    main()
