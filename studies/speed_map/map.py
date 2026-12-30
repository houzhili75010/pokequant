"""Speed panels for a resolved roster and a resolved opponent pool."""

from dataclasses import replace

from pokequant.io import read
from pokequant.order import State, bands
from pokequant.rules import stats

from .inputs import HERE

CONFIG = HERE / "scenarios.json"
NATURES = {"减速": "Quiet", "中性": "Modest", "加速": "Timid"}


class Panels(dict):
    """Mapping of species to raw speeds with eligibility for conditional modifiers."""

    def __init__(self, unburden, scarf=()):
        super().__init__()
        self.unburden = set(unburden)
        self.scarf = set(scarf)

    def eligible(self, name, state):
        return not state.unburden or name in self.unburden

    def state(self, name, state):
        if name in self.scarf and not state.unburden:
            return replace(state, scarf=True)
        return state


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


def build(engine, study):
    forms = study.members
    settings = {
        k: (title, State(**a), State(**b), room) for k, (title, a, b, room) in read(CONFIG).items()
    }
    labels = study.pool
    ours = Panels(
        (m["species"] for m in forms if m["ability"] == "Unburden"),
        (m["species"] for m in forms if m["item"] == "Choice Scarf"),
    )
    grid = Panels(study.rules.unburden)
    checks = 0
    for m in forms:
        name = m["species"]
        v = stats(engine(m)["base"], m["sp"], m["nature"])["spe"]
        ours[name] = v
        for state in {s[1] for s in settings.values()}:
            if ours.eligible(name, state):
                check(engine, m, ours.state(name, state), v)
                checks += 1

    for name in labels:
        grid[name] = {}
        for profile, nature in NATURES.items():
            mon = dict(species=name, nature=nature, sp=[0] * 6)
            if name in grid.unburden:
                mon["ability"] = "Unburden"
            try:
                base = engine(mon)["base"]
            except ValueError as exc:
                raise ValueError(
                    f"Unsupported form or ability: {name}. Review engine and rules."
                ) from exc
            values = []
            for points in range(33):
                mon["sp"] = [0] * 5 + [points]
                v = stats(base, mon["sp"], nature)["spe"]
                values.append(v)
                for state in {s[2] for s in settings.values()}:
                    if grid.eligible(name, state):
                        check(engine, mon, state, v)
                        checks += 1
            grid[name][profile] = values
    return ours, grid, settings, labels, checks


def intervals(ours, grid, settings):
    for key, (_, effect, b, room) in settings.items():
        for name, raw in ours.items():
            a = ours.state(name, effect)
            if not ours.eligible(name, a):
                continue
            for foe, profiles in grid.items():
                if not grid.eligible(foe, b):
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
