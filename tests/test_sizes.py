"""Run from the repository root: python3 -m unittest discover -s tests -t ."""
import unittest

from calc.sizes import calculate, feed_steps_per_mm, load_presets

# name: (W, G, H cm), blank width, blank length, g at 80 gsm, cycle s, bags/shift
EXPECTED = {
    "small": ((10, 4, 20), 300, 270, 7.1, 5, 4032),
    "medium": ((14, 7, 27), 440, 370, 14.3, 5, 4032),
    "large": ((20, 8, 40), 580, 510, 26.0, 6, 3360),
}


class SizesTest(unittest.TestCase):
    def test_expected_values(self):
        for name, (dims, width, length, grams, cycle, shift) in EXPECTED.items():
            with self.subTest(name):
                r = calculate(*dims, gsm=80)
                self.assertAlmostEqual(r["blank_width_mm"], width)
                self.assertAlmostEqual(r["blank_length_mm"], length)
                self.assertAlmostEqual(r["paper_g"], grams, delta=0.05)
                self.assertAlmostEqual(r["cycle_time_s"], cycle)
                self.assertEqual(r["bags_per_shift"], shift)

    def test_cm_and_mm_agree(self):
        self.assertEqual(
            calculate(14, 7, 27), calculate(140, 70, 270, unit="mm")
        )

    def test_feed_steps(self):
        # 200 x 8 steps over a 188.496 mm circumference
        self.assertAlmostEqual(feed_steps_per_mm(), 8.4883, places=4)
        steps = [calculate(*e[0])["feed_steps_per_cut"] for e in EXPECTED.values()]
        self.assertEqual(steps, [2292, 3141, 4329])
        self.assertEqual(
            calculate(10, 4, 20, steps_per_mm=10)["feed_steps_per_cut"], 2700
        )

    def test_bad_input_rejected(self):
        for args, kw in (
            ((21, 8, 40), {}),
            ((10, 3, 20), {}),
            ((100, 40, 200), {}),  # mm passed as cm
            ((10, 4, 20), {"gsm": 0}),
            ((10, 4, 20), {"unit": "in"}),
        ):
            with self.subTest(args=args, kw=kw), self.assertRaises(ValueError):
                calculate(*args, **kw)

    def test_presets_match_sizes(self):
        data = load_presets()
        self.assertEqual(set(data["presets"]), set(EXPECTED))
        for name, p in data["presets"].items():
            with self.subTest(name):
                W, G, H = p["W_mm"], p["G_mm"], p["H_mm"]
                self.assertEqual((W, G, H), tuple(10 * d for d in EXPECTED[name][0]))
                self.assertEqual((p["dro_width_mm"], p["dro_gusset_mm"]), (W, G / 2))
                self.assertEqual(p["mandrel_mm"], {"width": W - 2, "depth": G - 2})
                self.assertEqual(p["jaw_position_mm"], H + G + 30)
                self.assertEqual(p["tube_advance_mm"], 200 - G)
                self.assertEqual(p["seam_glue_centre_mm"], -(G + 40))
                self.assertEqual((p["upper_arm_reach_mm"], p["lower_arm_reach_mm"]), (G - 2, G / 2 - 12))
                self.assertEqual(p["glue_pad_mm"], {"width": W - G - 20, "distance_from_cut": G / 2})
                self.assertGreater(p["feed_steps_per_mm"], 0)
                self.assertEqual(set(p), set(data["template"]))


if __name__ == "__main__":
    unittest.main()
