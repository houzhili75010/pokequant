"""Final-review regressions. Rounded review figures are test oracles only."""

import csv
import unittest
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory

from pokequant.survival import Surface
from studies.beat_the_32.boundary import (
    ATTACKS,
    EXAMPLE,
    differences,
    equal_rows,
    export,
    grid,
    probabilities,
    surfaces,
    thresholds,
)
from studies.beat_the_32.boundary_plot import explorer, plot


class Boundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values = probabilities()
        cls.models = surfaces(cls.values)
        cls.delta = differences(cls.models)

    def test_anchored_models(self):
        for family, p, m in [
            ("A", 0, "M1"),
            ("B", 0, "M2"),
            ("B", F(1, 2), "M3"),
            ("A", 1, "M0"),
            ("B", 1, "M0"),
        ]:
            for name, s in self.models[family].items():
                rock, tomb, bolt = [self.values[name, a][m] for a in ATTACKS]
                self.assertEqual(s.at(p, 0), (rock + tomb) / 2)
                self.assertEqual(s.at(p, 1), bolt)
                self.assertEqual(s.at(p, F(1, 3)), (rock + tomb + bolt) / 3)
        for a, expected in zip(ATTACKS, [0, 0, F(2, 16)]):
            self.assertEqual(
                self.values["tweak", a]["M0"] - self.values["jaylun", a]["M0"], expected
            )

    def test_independent_expansion(self):
        for family, m in [("A", "M1"), ("B", "M2")]:
            d = self.delta[family]
            for p in [0, F(1, 7), F(1, 2), F(4, 5), 1]:
                for q in [0, EXAMPLE, F(1, 3), 1]:

                    def direct(n):
                        return sum(
                            w * (p * self.values[n, a]["M0"] + (1 - p) * self.values[n, a][m])
                            for a, w in zip(ATTACKS, [(1 - q) * F(1, 2)] * 2 + [q])
                        )

                    self.assertEqual(d.at(p, q), direct("tweak") - direct("jaylun"))
                    self.assertEqual(
                        d.at(p, q), (1 - p) * (1 - q) * d.v00 + q * ((1 - p) * d.v01 + p * F(1, 8))
                    )

    def test_cross_agent_rounding(self):
        expected = {
            0: (27.39, 26.41),
            10: (25.86, 23.94),
            25: (23.26, 20.17),
            50: (17.87, 13.70),
            75: (10.54, 6.98),
            90: (4.73, 2.83),
            100: (0, 0),
        }
        for percent, pair in expected.items():
            self.assertEqual(
                tuple(round(float(x * 100), 2) for x in thresholds(self.delta, F(percent, 100))),
                pair,
            )
        self.assertEqual(
            [round(r["delta_pp"], 2) for r in equal_rows(self.models)], [4.17, 1.40, 0.93, 2.55]
        )

    def test_exact_boundaries(self):
        prev = F(1), F(1)
        for r in grid(self.delta):
            p = r["p_exact"]
            a, b = r["A_exact"], r["B_exact"]
            self.assertTrue(0 <= b <= a < F(1, 3))
            self.assertTrue(a < prev[0] and b < prev[1])
            if p < 1:
                self.assertGreater(a, b)
            prev = a, b
            for k, q in [("A", a), ("B", b)]:
                d = self.delta[k]
                self.assertEqual(d.at(p, q), 0)
                self.assertEqual(q, (-(1 - p) * d.v00) / ((1 - p) * (d.v01 - d.v00) + p * d.v11))
                self.assertEqual(d.solve_p(q)[1], p)
        self.assertEqual(prev, (0, 0))

    def test_inverse_and_disagreement(self):
        for k, x in [("A", 60.79), ("B", 45.06)]:
            d = self.delta[k]
            case, p = d.solve_p(EXAMPLE)
            self.assertEqual(case, "高于阈值占优")
            self.assertEqual(round(float(p * 100), 2), x)
            self.assertEqual(d.at(p, EXAMPLE), 0)
        self.assertLess(self.delta["A"].at(F(1, 2), EXAMPLE), 0)
        self.assertGreater(self.delta["B"].at(F(1, 2), EXAMPLE), 0)

    def test_degenerate_and_reversed(self):
        for a, b, label, root in [
            (0, 0, "恒等", None),
            (2, 1, "全程占优", None),
            (-2, -2, "全程不利", None),
            (0, 1, "端点平局，其余占优", 0),
            (-2, 0, "端点平局，其余不利", 1),
            (1, -3, "低于阈值占优", F(1, 4)),
        ]:
            self.assertEqual(Surface(a, b, a, b).solve_q(F(3, 7)), (label, root))
            self.assertEqual(Surface(a, a, b, b).solve_p(F(1, 5)), (label, root))
        with self.assertRaises(ValueError):
            self.delta["A"].at(2, 0)

    def test_files(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            rows = export(out, self.models)
            plot(out, self.models, rows)
            explorer(out, self.models)
            ET.parse(out / "boundary.svg")
            with (out / "boundary.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1001)
            self.assertNotIn("/*MODEL*/", (out / "explorer.html").read_text("utf8"))
