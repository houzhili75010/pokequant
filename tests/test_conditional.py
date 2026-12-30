import json
import unittest
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from math import floor
from pathlib import Path
from tempfile import TemporaryDirectory

from pokequant.api import query
from pokequant.engine import Engine
from pokequant.survival import Curve, comparisons, crossover
from studies.beat_the_32.chart import plot
from studies.beat_the_32.checks import baseline
from studies.beat_the_32.conditional import ATTACKS, BUILDS, export, metrics, sample


class Conditional(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Engine() as engine:
            cls.cs, cls.ev = sample(engine)
        cls.rows, cls.q = metrics(cls.cs)

    def test_p0_regression(self):
        with Engine() as e:
            audit = baseline(e)
        self.assertEqual(audit["space"], 586680)
        self.assertEqual(audit["爽朗双岩崩"], dict(d=22, count_at_minimum=40))
        self.assertEqual(audit["固执双岩崩"]["d"], 33)

    def test_three_points(self):
        self.assertEqual(len(self.ev), 9)
        for i, b in enumerate(BUILDS):
            c = [self.cs[b, a] for a in ATTACKS]
            self.assertEqual([x.count(x.hp) for x in c], [[0, 0, 2], [16, 11, 14], [16, 11, 16]][i])
            self.assertEqual(
                [x.count(x.hp - 1) for x in c], [[0, 0, 2], [16, 11, 12], [15, 9, 15]][i]
            )
            self.assertEqual([x.at(F(9, 10)) for x in c], [[0, 0, 0], [9, 2, 4], [6, 1, 7]][i])
            panel = self.ev[3 * i]["def"]
            self.assertEqual(
                [panel[k] for k in ("hp", "def", "spd")],
                [[155, 98, 135], [175, 118, 135], [177, 115, 136]][i],
            )

    def test_staircase(self):
        for c in self.cs.values():
            self.assertEqual(c.count(0), 0)
            for k in range(max(c.rolls) + 1):
                self.assertLessEqual(c.count(k), 16)
                self.assertEqual(c.count(k + 1) - c.count(k), c.rolls.count(k))

    def test_integrals(self):
        for c in self.cs.values():
            m = c.models()
            for lo in (F(9, 10), F(3, 4)):
                self.assertEqual(sum(w for _, w in c.grid(lo)), 1)
                self.assertTrue(all(k < c.hp and w >= 0 for k, w in c.grid(lo)))
            self.assertEqual(m["M3"], (m["M0"] + m["M2"]) / 2)
            self.assertTrue(all(0 <= v <= 1 for v in m.values()))
        endpoint = Curve(100, (99,) * 16)
        self.assertEqual(endpoint.models(), dict(M0=1, M1=0, M2=0, M3=F(1, 2)))

    def test_discrete(self):
        rows = [x for x in self.rows if x["model"] == "M4"]
        self.assertEqual(len(rows), 24)
        row = next(x for x in rows if x["scenario"] == "floor(H/8)")
        self.assertEqual(row["jaylun_k"], 154)
        self.assertEqual(floor(F(7, 8) * 175), 153)
        self.assertEqual(row["tweak_k"], 155)

    def test_intervals(self):
        for a in ATTACKS:
            left, right = self.cs["tweak", a], self.cs["jaylun", a]
            for mode in ("ratio", "chip"):
                groups = comparisons(left, right, mode)
                xs = (
                    {F(k, c.hp) for c in (left, right) for k in range(c.hp + 1)}
                    if mode == "ratio"
                    else range(178)
                )
                for x in xs:
                    matches = [
                        s for s, i, j, end in groups if i <= x and (x < j or (end and x == j))
                    ]
                    delta = (
                        left.at(x) - right.at(x)
                        if mode == "ratio"
                        else left.count(left.hp - x) - right.count(right.hp - x)
                    )
                    self.assertEqual(matches, [(delta > 0) - (delta < 0)])
            if a == "岩石封锁":
                self.assertEqual([(i, j) for s, i, j, end in groups if s > 0], [(15, 16), (19, 20)])

    def test_weights(self):
        for row in self.q:
            q = row["q"]
            self.assertEqual((1 - q) * row["physical"] + q * row["electric"], 0)
        self.assertEqual(self.q[0]["q"], 0)
        self.assertEqual(crossover(F(1), F(1)), ("全程占优", None))
        self.assertEqual(crossover(F(0), F(0)), ("恒等", None))
        self.assertEqual(crossover(F(-1), F(-2)), ("全程不利", None))

    def test_outputs(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            export(out, self.cs, self.ev)
            plot(self.cs, out / "plot.svg")
            ET.parse(out / "plot.svg")
            self.assertEqual(
                len((out / "curves.csv").read_text("utf8").splitlines()), 1 + 3 * (155 + 175 + 177)
            )

    def test_batch(self):
        damage = dict(
            op="damage", member="Charizard", form="mega", build="tweak", scenario=ATTACKS[0], hp=176
        )
        data = query(
            [
                damage,
                dict(damage, hp=178),
                dict(op="stats", member="リザードン"),
                dict(op="speed", member="Regidrago", wind=True),
                dict(damage, critical=True),
            ]
        )
        self.assertEqual([x["ok"] for x in data], [True, False, True, True, False])
        self.assertEqual(data[0]["result"]["hit"]["survival"], 15 / 16)
        self.assertAlmostEqual(data[0]["result"]["including_miss"]["ko"], 0.95 / 16)
        self.assertEqual(data[2]["result"]["ability"], "Blaze")
        self.assertEqual(data[3]["result"]["speed"], 264)
        self.assertEqual(len(json.loads(json.dumps(data))[0]["result"]["rolls"]), 16)
