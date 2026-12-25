import csv
import math
import re
import unittest
from pathlib import Path

from calc.sizes import feed_steps_per_mm, load_presets
from costing.unit_cost import bag_cost, build_cost, load_bom, load_costs
from mechanical import build

ROOT = Path(__file__).parent.parent


class MechanicalTest(unittest.TestCase):
    def setUp(self):
        self.p = build.load_params()
        self.rows = build.cut_list(self.p)

    def test_design_checks_pass(self):
        for name, value, limit, ok in build.checks(self.p):
            with self.subTest(name):
                self.assertTrue(ok, f"{value}, limit {limit}")

    def test_generated_files_are_current(self):
        d, box = build.mandrel_drawing(self.p)
        for name, text in (("mandrel_large.dxf", d.dxf()), ("mandrel_large.svg", d.svg(*box)),
                           ("layout.svg", build.layout_svg(self.p))):
            self.assertEqual((ROOT / "mechanical" / name).read_text(), text, name)
        with open(ROOT / "mechanical/cut_list.csv", newline="") as fh:
            self.assertEqual(list(csv.reader(fh))[1:], [[str(v) for v in r] for r in self.rows])

    def test_bom_covers_stock(self):
        qty = {r["part"]: r["quantity"] for r in load_bom()}
        self.assertEqual(next(v for k, v in qty.items() if k.startswith("RHS")), build.bars_needed(self.p, self.rows)[0])
        self.assertEqual(next(v for k, v in qty.items() if k.startswith("Aluminium")), build.sheets_needed(self.p, self.rows)[0])


class ElectronicsTest(unittest.TestCase):
    def test_grbl_matches_calculator(self):
        text = (ROOT / "electronics/grbl_settings.txt").read_text()
        s = {int(k): float(v) for k, v in re.findall(r"^\$(\d+)=([\d.]+)$", text, re.M)}
        feed = build.load_params()["feed"]
        self.assertAlmostEqual(s[100], feed_steps_per_mm(), places=3)
        self.assertEqual(s[110], feed["max_speed_mm_s"] * 60)
        self.assertEqual(s[120], feed["accel_mm_s2"])

    def test_firmware_matches_presets(self):
        text = (ROOT / "electronics/feed_sync/feed_sync.ino").read_text()
        got = [(int(a), float(b)) for a, b in re.findall(r"\{(\d+), ([\d.]+)\},", text)][:3]
        want = [(p["H_mm"] + p["G_mm"] + 30, p["feed_steps_per_mm"]) for p in load_presets()["presets"].values()]
        self.assertEqual(got, want)


class CostTest(unittest.TestCase):
    def test_bom_totals(self):
        bom = load_bom()
        for r in bom:
            self.assertEqual(r["total_tzs"], r["quantity"] * r["unit_cost_tzs"], r["part"])
            self.assertIn(r["source"], {"Kariakoo", "lathe-made", "CNC-made", "3D printed"})
        parts, total = build_cost()
        self.assertTrue(math.isclose(total, parts * 1.15))

    def test_bag_cost(self):
        c = {**load_costs(), "paper_tzs_per_kg": 1000}
        cost = bag_cost(100, 40, 200, c, machine_tzs=0)
        self.assertAlmostEqual(cost["paper"], 7.128)
        self.assertAlmostEqual(cost["labour"], 30000 / 4032)
        self.assertEqual(cost["machine"], 0)
        self.assertAlmostEqual(cost["total"], sum(v for k, v in cost.items() if k != "total"))


if __name__ == "__main__":
    unittest.main()
