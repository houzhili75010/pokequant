import json
import unittest
from itertools import groupby
from xml.etree import ElementTree

from pokequant.engine import Engine
from pokequant.order import Observation, State, bands, compare, compatible, next_actors
from studies.speed_map.inputs import resolve
from studies.speed_map.map import build, intervals
from studies.speed_map.render import chart, explorer

WIND = State(wind=True)
WEB = State(wind=True, stage=-1)


class OrderTests(unittest.TestCase):
    def test_invalid(self):
        for args in (
            dict(stage=True),
            dict(stage=7),
            dict(wind=1),
            dict(scarf=True, unburden=True),
        ):
            with self.assertRaises(ValueError):
                State(**args)
        with self.assertRaises(ValueError):
            compare(0, 10)

    def test_rounding(self):
        self.assertEqual(WEB.effective(133), 176)
        self.assertEqual(WEB.effective(132), 176)
        self.assertEqual(State(paralysis=True).effective(133), 66)
        self.assertEqual(State(scarf=True).effective(133), 199)
        self.assertEqual(State(unburden=True).effective(172), 344)
        self.assertEqual(State(unburden=True, wind=True).effective(172), 688)

    def test_bands(self):
        self.assertEqual(list(bands(5, [4, 4, 5, 5, 6])), [(0, 1, 1), (2, 3, 0), (4, 4, -1)])
        self.assertEqual(list(bands(5, [4, 6], room=True)), [(0, 0, -1), (1, 1, 1)])
        self.assertEqual(list(bands(5, [5])), [(0, 0, 0)])

    def test_priority(self):
        self.assertEqual(compare(132, 277, State(priority=1)), 1)
        self.assertEqual(compare(132, 277, room=True), 1)
        self.assertEqual(compare(277, 132, State(priority=3), State(priority=1), True), 1)
        self.assertEqual(compare(132, 264, WIND, room=True), 0)

    def test_update_only_pending(self):
        pending = {"龙柱": (132, WIND), "电柱": (277, State()), "雪": (189, State())}
        self.assertEqual(next_actors(pending), ("电柱",))
        del pending["电柱"]
        self.assertEqual(next_actors(pending), ("龙柱",))
        pending["龙柱"] = (132, WEB)
        self.assertEqual(next_actors(pending), ("雪",))
        pending["雪"] = (176, State())
        self.assertEqual(next_actors(pending), ("龙柱", "雪"))
        self.assertEqual(next_actors({}), ())

    def test_same_hidden_speed(self):
        builds = dict(enumerate([252, 264, 265, 266, 277]))
        observations = [Observation(132, False, WIND), Observation(133, True, WIND)]
        self.assertEqual(compatible(builds, observations), {1: 264, 2: 265, 3: 266})
        self.assertEqual(compatible(builds, observations + [Observation(178, False, WIND)]), {})
        self.assertEqual(compatible(builds, [Observation(1, True, State(priority=1))]), builds)


class EngineMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Engine() as engine:
            cls.ours, cls.grid, cls.settings, cls.names, cls.checks = build(engine, resolve())

    def test_panels(self):
        self.assertEqual(len(self.names), 53)
        self.assertEqual(len(self.ours), 8)
        self.assertEqual(self.grid["Heatran"]["中性"][-1], 129)
        self.assertEqual(self.grid["Froslass-Mega"]["加速"][-1], 189)
        self.assertEqual(self.grid["Regidrago"]["中性"][-1], 132)
        self.assertEqual(self.grid["Charizard-Mega-Y"]["中性"][19], 139)
        self.assertEqual(self.grid["Charizard-Mega-Y"]["中性"][18], 138)

    def test_offline_views(self):
        args = self.ours, self.grid, self.settings
        svg = ElementTree.fromstring(chart(*args, resolve()))
        self.assertEqual(list(svg.itertext()).count("同速"), 2)
        html = explorer(*args, self.names, intervals(*args), resolve())
        data, _ = json.JSONDecoder().raw_decode(html.split("const db=", 1)[1])
        self.assertEqual(
            data["data"]["wind"]["Regidrago"]["Regieleki"]["加速"],
            [264, [0, 19, 2], [20, 20, 1], [21, 32, 0]],
        )
        self.assertEqual(data["speeds"]["tomb"]["Regieleki"]["加速"][-1], 184)
        self.assertNotIn("Regidrago", data["data"]["herb"])
        self.assertNotIn("https://", html)

    def test_electric_boundaries(self):
        fast = self.grid["Regieleki"]["加速"]
        self.assertEqual(fast, [int((220 + s) * 1.1) for s in range(33)])
        self.assertEqual(self.grid["Regieleki"]["中性"][-1], 252)
        self.assertEqual(fast[19:24], [262, 264, 265, 266, 267])
        self.assertEqual(list(bands(132, fast, WIND)), [(0, 19, 1), (20, 20, 0), (21, 32, -1)])
        self.assertEqual(list(bands(133, fast, WIND)), [(0, 21, 1), (22, 22, 0), (23, 32, -1)])
        self.assertEqual(compare(139, fast[-1], WIND), 1)
        self.assertEqual(compare(138, fast[-1], WIND), -1)
        self.assertEqual(compare(184, fast[-1], State(), State(stage=-1)), 0)

    def test_all_intervals(self):
        rows = intervals(self.ours, self.grid, self.settings)
        groups = set()
        for key, parts in groupby(
            rows, lambda r: tuple(r[k] for k in ("scene", "member", "opponent", "nature"))
        ):
            self.assertNotIn(key, groups)
            groups.add(key)
            scene, name, foe, profile = key
            _, a, b, room = self.settings[scene]
            if a.unburden:
                self.assertEqual(name, "Sneasler")
            if b.unburden:
                self.assertEqual(foe, "Sneasler")
            values = self.grid[foe][profile]
            point = 0
            for part in parts:
                self.assertEqual(part["sp_from"], point)
                for i in range(point, part["sp_to"] + 1):
                    delta = a.effective(self.ours[name]) - b.effective(values[i])
                    if room:
                        delta = -delta
                    expected = "同速" if not delta else ("先手" if delta > 0 else "后手")
                    if part["order"] != expected:
                        self.fail((key, i, part))
                point = part["sp_to"] + 1
            self.assertEqual(point, 33)
        self.assertEqual(len(groups), (10 * 8 * 53 + 53 + 8) * 3)
