"""Rank-based stress tests. Neither the profiles nor the chosen moves are usage rates."""

import json
from pathlib import Path

from pokequant.coverage import attack
from pokequant.io import table
from pokequant.rules import first, mega

from .protocol import B32, BASELINES, DEFENSIVE, MEMBERS, PHYSICAL, mon

STATUS = {"Tailwind", "Encore", "Protect", "Helping Hand", "Trick Room", "Imprison"}
NAMES = ["风妖精", "雷吉铎拉戈", "喷火龙Y", "大狃拉", "超级巨金怪", "奇麒麟"]


def variants():
    for label, baseline in [("原配", False), ("B32", True)]:
        for i, p in enumerate(MEMBERS):
            p = mega(p) if i in (2, 4) else p
            yield label, NAMES[i], dict(p, sp=list(BASELINES[i])) if baseline else p
    for label, i, changes in [
        ("物防", 5, dict(sp=DEFENSIVE)),
        ("胆小", 1, dict(nature="Timid")),
        ("75%血", 1, dict(curHP=206)),
        ("50%血", 1, dict(curHP=137)),
        ("气腰已破", 0, dict(curHP=134, item="")),
        ("轻装", 3, dict(item="", abilityOn=True)),
        ("进化前", 4, {}),
        ("固执Mega", 4, dict(nature="Adamant")),
    ]:
        p = mega(MEMBERS[i]) if label == "固执Mega" else MEMBERS[i]
        yield label, NAMES[i], dict(p, **changes)


def matrix(engine, ranking, out, improvements=None):
    cases = []
    for r in ranking:
        foe = mon(r["en"], "Modest", r["ability"], B32)
        if engine(foe, move=r["move"])["category"] == "Physical":
            foe.update(nature="Adamant", sp=PHYSICAL)
        cases.append((r, foe, engine(foe)))
    cells = []
    builds = list(variants())
    for title, sp in (improvements or {}).items():
        builds.append((title, NAMES[2], dict(mega(MEMBERS[2]), sp=sp)))
    for label, name, p in builds:
        panel = engine(p)
        field = {"weather": "Sun"} if p["species"] == "Charizard-Mega-Y" else {}
        for r, foe, op in cases:
            attacks = [attack(engine, p, foe, m, field) for m in p["moves"] if m not in STATUS]
            incoming = attack(engine, foe, p, r["move"], field)
            a, b = panel["speed"], op["speed"]
            cells.append(
                dict(
                    group=label,
                    member=name,
                    rank=r["rank"],
                    key=r["key"],
                    foe=r["zh"],
                    speed=a,
                    opSpeed=b,
                    first=first(a, b),
                    wind=first(a * 2, b),
                    fastFoe=first(a, b * 11 // 10),
                    ohko=max(x["ko"] for x in attacks),
                    two=max(x["ko2"] for x in attacks),
                    survive=16 - incoming["ko"],
                    survive2=256 - incoming["ko2"],
                    build=p,
                    opponent=foe,
                    field=field,
                    stats=panel["stats"],
                    opStats=op["stats"],
                    outgoing=attacks,
                    incoming=incoming,
                )
            )
    table(
        out / "matrix.csv",
        (
            {
                k: v
                for k, v in x.items()
                if k
                not in ("build", "opponent", "field", "stats", "opStats", "outgoing", "incoming")
            }
            for x in cells
        ),
    )
    template = Path(__file__).with_name("matrix.html").read_text("utf8")
    (out / "matrix.html").write_text(
        template.replace("/*CELLS*/", json.dumps(cells, ensure_ascii=False)), encoding="utf8"
    )
    return cells


def summarize(cells):
    for label, name in dict.fromkeys((x["group"], x["member"]) for x in cells):
        for size in (20, 50):
            part = [
                x
                for x in cells
                if x["group"] == label and x["member"] == name and x["rank"] <= size
            ]

            def mean(k, weights):
                return sum(x[k] * w for x, w in zip(part, weights)) / sum(weights)

            weights = [1 / x["rank"] for x in part]
            yield dict(
                group=label,
                member=name,
                n=size,
                F=mean("first", [1] * size),
                decayF=mean("first", weights),
                windF=mean("wind", [1] * size),
                fastF=mean("fastFoe", [1] * size),
                **{
                    k: sum(x[k] == total for x in part)
                    for k, total in [("ohko", 16), ("two", 256), ("survive", 16), ("survive2", 256)]
                },
            )
