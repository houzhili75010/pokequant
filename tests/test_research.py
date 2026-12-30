import json
import os
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pokequant.coverage import after_hit, attack
from pokequant.engine import ROOT, Engine
from pokequant.pokedb import intersection, normalize, parse_sp
from pokequant.rules import first, mega, score, speed, validate_sp
from studies.beat_the_32.analysis import actions, heatmap
from studies.beat_the_32.matrix import matrix
from studies.beat_the_32.protocol import (
    ADAMANT,
    B32,
    BASELINES,
    BULKY,
    CAT,
    ELEKI,
    JOLLY,
    MEMBERS,
    ORIGINAL,
    PRIMA,
    PROBES,
    TEAM,
    ZARD,
    scene,
    validate,
)
from studies.beat_the_32.search import (
    distance,
    evaluate,
    frontier,
    lookup,
    neighbors,
    solve,
    speed_units,
)


class Inputs(unittest.TestCase):
    def test_team(self):
        original = ROOT / "Beat_the_32.md"
        if original.exists():
            text = original.read_text(encoding="utf8")
            self.assertEqual(TEAM, json.loads(re.search(r"```json(.*?)```", text, re.S)[1]))
        self.assertEqual(TEAM["id"], "jaylun_9n8hv7ldy6")
        self.assertEqual(
            [p["species"] for p in MEMBERS],
            ["Whimsicott", "Regidrago", "Charizard", "Sneasler", "Metagross", "Farigiraf"],
        )
        self.assertEqual(
            [distance(p["sp"], b) for p, b in zip(MEMBERS, BASELINES)], [0, 0, 40, 0, 0, 13]
        )
        self.assertEqual(len(set(neighbors())), 20)
        for p in neighbors():
            validate_sp(p)
            self.assertEqual(distance(p, ORIGINAL), 1)

    def test_illegal(self):
        for bad in [[0] * 5, [33, 0, 0, 0, 0, 0], [-1] * 6, [1.2] * 6, [12] * 6, [False] * 6]:
            with self.assertRaises(ValueError):
                validate_sp(bad)
        for bad in ["S1 S1", "S33", "A32 C32 S32", "X1"]:
            with self.assertRaises(ValueError):
                parse_sp(bad)
        with self.assertRaises(KeyError):
            mega(MEMBERS[0])

    @unittest.skipUnless((ROOT / "data/raw/sources.json").exists(), "Local P1 snapshot required")
    def test_snapshot(self):
        ranking, details, sources = normalize(ROOT / "data")
        self.assertEqual(
            (len(ranking), ranking[4]["key"], ranking[10]["key"]), (50, "0730-00", "0894-00")
        )
        self.assertEqual(sources["list"]["as_of"], "2026-12-30 08:29")
        for key, kind, label, rate in [
            ("0894-00", "nature", "おくびょう", 58.1),
            ("0894-00", "move", "エレキネット", 89.4),
            ("0730-00", "ability", "うるおいボイス", 97.9),
            ("0730-00", "sp", "H32 B25 C8 S1", 2.1),
        ]:
            self.assertEqual(
                next(
                    x["percent"]
                    for x in details
                    if x["key"] == key and x["kind"] == kind and x["label"].startswith(label)
                ),
                rate,
            )
        visible = sum(
            x["percent"]
            for x in details
            if x["key"] == "0894-00" and x["sp"] and x["sp"][3] == x["sp"][5] == 32
        )
        self.assertAlmostEqual(visible, 79.2)
        self.assertAlmostEqual(intersection(58.1, visible)[0], 37.3)

    def test_order(self):
        self.assertEqual(first(132, 132), 0.5)
        self.assertEqual(first(133, 132, room=True), 0)
        self.assertEqual(first(184, 277, priority=1, room=True), 1)
        self.assertEqual(first(266, 264), first(133, 132))
        self.assertEqual(score(133, [(132, 2), (133, 1), (134, 1)]), 0.625)
        self.assertEqual(first(133, 132), 1)
        self.assertEqual(first(speed(133, -1), 132), 0)
        self.assertEqual(speed(133, -1, True), 176)

    def test_items(self):
        self.assertEqual(after_hit(135, 150, 135, "Focus Sash"), 1)
        self.assertEqual(after_hit(134, 150, 135, "Focus Sash"), 0)
        self.assertEqual(after_hit(226, 113, 226, "Sitrus Berry"), 169)
        self.assertEqual(after_hit(226, 113, 226, "Sitrus Berry", True), 113)
        self.assertEqual(after_hit(226, 226, 226, "Sitrus Berry"), 0)


class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Engine().__enter__()
        cls.addClassCleanup(cls.e.__exit__)

    def test_stats(self):
        panels = validate(self.e)
        self.assertEqual(
            [x["speed"] for x in panels.values()], [184, 132, 133, 172, 134, 80, 133, 178]
        )
        self.assertEqual(list(self.e(ZARD)["stats"].values()), [175, 111, 118, 209, 135, 133])
        self.assertEqual(
            list(self.e(dict(ZARD, sp=B32))["stats"].values()), [155, 111, 98, 232, 135, 152]
        )
        self.assertEqual(self.e(dict(ZARD, sp=[22, 0, 20, 10, 0, 13]))["stats"]["spa"], 207)
        self.assertEqual(panels["Charizard"]["ability"], "Blaze")
        self.assertEqual(panels["Metagross-Mega"]["ability"], "Tough Claws")
        self.assertEqual(panels["Charizard-Mega-Y"]["gen"], 0)
        with self.assertRaises(ValueError):
            self.e(dict(ZARD, curHP=176))

    def test_modifiers(self):
        for p, expected in [
            (ZARD, 266),
            (MEMBERS[1], 264),
            (dict(MEMBERS[1], nature="Timid"), 290),
        ]:
            self.assertEqual(
                self.e(p, field={"attackerSide": {"isTailwind": True}})["speed"], expected
            )
        self.assertEqual(self.e(ELEKI)["speed"], 277)
        self.assertEqual(self.e(dict(CAT, abilityOn=True))["speed"], 344)
        self.assertEqual(self.e(dict(ZARD, boosts={"spe": -1}))["speed"], 88)
        self.assertEqual(
            self.e(dict(ZARD, boosts={"spe": -1}), field={"attackerSide": {"isTailwind": True}})[
                "speed"
            ],
            176,
        )
        for p, a in [(JOLLY, 182), (ADAMANT, 200), (CAT, 200)]:
            self.assertEqual(self.e(p)["stats"]["atk"], a)

    def test_independent_rock_formula(self):
        # Only for these non-STAB physical hits against a 4x weakness.
        for sp in (ORIGINAL, B32, *neighbors()):
            for i, (atk, bp) in enumerate([(182, 75), (200, 75), (182, 75), (200, 60)]):
                raw = 22 * bp * atk // (98 + sp[2]) // 50 + 2
                if i < 2:
                    raw = (3 * raw + 1) // 4  # nearest integer, exact halves go down
                self.assertEqual(
                    scene(self.e, sp, PROBES[i])["rolls"],
                    [4 * (raw * r // 100) for r in range(85, 101)],
                )

    def test_coverage(self):
        for sp, expected in [
            (ORIGINAL, [16, 16, 0, 11, 14, 16, 16, 0, 0, 16, 0, 15, 6, 0, 0, 5, 0, 2, 0]),
            (B32, [0, 0, 0, 0, 2, 16, 16, 0, 0, 16, 4, 0, 0, 0, 0, 0, 0, 11, 0]),
        ]:
            rows = [scene(self.e, sp, q) for q in PROBES]
            self.assertEqual([r["success"] for r in rows], expected)
            self.assertEqual(rows[5]["type"], "Water")
            self.assertEqual(rows[4]["modifiers"]["attackerAbility"], "Transistor")
            self.assertEqual(rows[7]["rolls"], rows[8]["rolls"])
        self.assertEqual(scene(self.e, ORIGINAL, PROBES[1])["chipToLoseGuarantee"], 3)
        self.assertAlmostEqual(actions(16), 0.81)
        self.assertAlmostEqual(actions(0), 0.05)
        self.assertGreater(min(self.e(CAT, PRIMA, "Dire Claw")["rolls"]), 186)
        self.assertLess(max(self.e(CAT, BULKY, "Dire Claw")["rolls"]), 187)

    def test_two_hits(self):
        for h, bp in [(275, 150), (206, 112), (137, 74)]:
            r = attack(self.e, dict(MEMBERS[1], curHP=h), ELEKI, "Dragon Energy", {})
            self.assertEqual(r["power"], bp)
        r = attack(self.e, MEMBERS[1], MEMBERS[5], "Draco Meteor", {})
        self.assertLess(max(r["second"]), min(r["rolls"]))
        self.assertEqual(r["ko2"], sum(y >= h for h in r["remaining"] for y in r["second"]))

    def test_projection_and_skyline(self):
        points = np.array([B32, ORIGINAL, *neighbors(), (32, 0, 32, 0, 2, 0), (0, 0, 2, 0, 32, 32)])
        v = evaluate(points, lookup(self.e))
        for sp, row in zip(points, v):
            p = tuple(map(int, sp))
            self.assertEqual(
                list(row),
                [scene(self.e, p, q)["success"] for q in PROBES if q[-1]] + [speed_units(p[-1])],
            )
        d = np.array([distance(p) for p in points])
        front, _ = frontier(v, d)
        expected = {tuple(a) for a in v if not any(all(b >= a) and any(b > a) for b in v)}
        self.assertEqual({tuple(v[k]) for k, _ in front}, expected)
        for k, n in front:
            mask = (v == v[k]).all(axis=1)
            self.assertEqual(n, mask.sum())
            self.assertEqual(d[k], min(d[mask]))

    @unittest.skipIf(os.environ.get("POKEQUANT_SKIP_SEARCH") == "1", "Full P0 search disabled")
    def test_global(self):
        front, chosen, t, run = solve(self.e, ["0", "4", "8", "16", "free"])
        self.assertEqual(run["space"], 586680)
        self.assertEqual([x["legal"] for x in run["budgets"]], [1, 206, 1591, 15709, 586680])
        self.assertEqual(set(chosen), {"free"})
        self.assertEqual([distance(v) for v in t.values()], [22, 33, 45, 20])
        for x in front:
            if x["budget"] != "free":
                self.assertLessEqual(x["d"], int(x["budget"]))
        with TemporaryDirectory() as tmp:
            n, up = heatmap(Path(tmp), lookup(self.e))
            self.assertEqual((n, len(up)), (781, 3))
            self.assertIn((24, 0, 17, 11, 1, 13), up.values())

    @unittest.skipUnless((ROOT / "data/raw/sources.json").exists(), "Local P1 snapshot required")
    def test_full_matrix(self):
        with TemporaryDirectory() as tmp:
            rows = matrix(self.e, normalize(ROOT / "data")[0], Path(tmp))
        self.assertEqual(len(rows), 1000)
        for a, b in zip(rows[:300], rows[300:600]):
            if a["member"] not in ("喷火龙Y", "奇麒麟"):
                self.assertEqual(a | {"group": "B32"}, b)
        for x in rows:
            self.assertGreaterEqual(x["two"], 16 * x["ohko"])
            self.assertLessEqual(x["survive2"], 16 * x["survive"])
