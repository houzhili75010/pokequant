"""Fixed Jaylun probes. No usage weights and no inferred opponent builds."""

import csv
from pathlib import Path

from pokequant.engine import ROOT
from pokequant.io import read
from pokequant.order import State, bands
from pokequant.rules import mega, stats

HERE = Path(__file__).parent
TEAM = ROOT / "data/teams/jaylun.json"
POOL = ROOT / "data/opponents.tsv"
CONFIG = HERE / "scenarios.json"
NATURES = {"减速": "Quiet", "中性": "Modest", "加速": "Timid"}
EXTRA = {
    "Charizard-Mega-Y": "喷火龙 Y",
    "Metagross-Mega": "Mega 巨金怪",
    "Froslass-Mega": "Mega 雪妖女",
}
BASE = {
    "Whimsicott": 184,
    "Regidrago": 132,
    "Charizard": 133,
    "Sneasler": 172,
    "Metagross": 134,
    "Farigiraf": 80,
    "Charizard-Mega-Y": 133,
    "Metagross-Mega": 178,
}


def names():
    with POOL.open(encoding="utf8") as f:
        labels = {r["en"]: r["zh"] for r in csv.DictReader(f, delimiter="\t")}
    if len(labels) != 50 or labels.keys() & EXTRA.keys():
        raise ValueError("Review opponent pool")
    return dict(sorted((labels | EXTRA).items()))


def check(engine, mon, state, expected):
    probe = dict(
        mon,
        boosts={"spe": state.stage},
        abilityOn=state.unburden,
        status="par" if state.paralysis else "",
    )
    if state.unburden:
        if mon.get("ability") != "Unburden":
            raise ValueError("Missing Unburden")
        probe.pop("item", None)
    response = engine(probe, field={"attackerSide": {"isTailwind": state.wind}})
    if (response["gen"], response["stats"]["spe"], response["speed"]) != (
        0,
        expected,
        state.effective(expected),
    ):
        raise ValueError((mon, state, expected, response))


def applicable(name, state):
    return not state.unburden or name == "Sneasler"


def build(engine):
    team = read(TEAM)
    if (team["level"], team["regulation"]) != (50, "M-D"):
        raise ValueError("Unexpected format")
    members = team["team"]
    forms = members + [mega(m) for m in members if m["species"] in ("Metagross", "Charizard")]
    settings = {
        k: (title, State(**a), State(**b), room) for k, (title, a, b, room) in read(CONFIG).items()
    }
    labels = names()
    ours, grid, checks = {}, {}, 0
    for m in forms:
        name = m["species"]
        v = stats(engine(m)["base"], m["sp"], m["nature"])["spe"]
        ours[name] = v
        for state in {s[1] for s in settings.values()}:
            if applicable(name, state):
                check(engine, m, state, v)
                checks += 1
    if ours != BASE or len(forms) != len(BASE):
        raise ValueError("Team changed, recheck anchors")

    for name in labels:
        grid[name] = {}
        for profile, nature in NATURES.items():
            mon = dict(species=name, nature=nature, sp=[0] * 6)
            if name == "Sneasler":
                mon["ability"] = "Unburden"
            base = engine(mon)["base"]
            values = []
            for points in range(33):
                mon["sp"] = [0] * 5 + [points]
                v = stats(base, mon["sp"], nature)["spe"]
                values.append(v)
                for state in {s[2] for s in settings.values()}:
                    if applicable(name, state):
                        check(engine, mon, state, v)
                        checks += 1
            grid[name][profile] = values
    return ours, grid, settings, labels, checks


def intervals(ours, grid, settings):
    for key, (_, a, b, room) in settings.items():
        for name, raw in ours.items():
            if not applicable(name, a):
                continue
            for foe, profiles in grid.items():
                if not applicable(foe, b):
                    continue
                for profile, values in profiles.items():
                    spans = list(bands(raw, values, a, b, room))
                    if sum(j - i + 1 for i, j, _ in spans) != 33:
                        raise ValueError("Incomplete intervals")
                    for i, j, outcome in spans:
                        yield dict(
                            scene=key,
                            member=name,
                            speed=a.effective(raw),
                            opponent=foe,
                            nature=profile,
                            sp_from=i,
                            sp_to=j,
                            foe_from=b.effective(values[i]),
                            foe_to=b.effective(values[j]),
                            order={1: "先手", 0: "同速", -1: "后手"}[outcome],
                        )
