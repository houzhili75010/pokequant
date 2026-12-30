"""Frozen P0 probes. All rates conditional on the named build and field."""

from pokequant.engine import ROOT
from pokequant.io import read
from pokequant.rules import STATS, mega, stats, validate_sp

TEAM = read(ROOT / "data/teams/jaylun.json")
MEMBERS = TEAM["team"]
ZARD = mega(MEMBERS[2])
ORIGINAL = tuple(ZARD["sp"])
SPECIAL = (0, 0, 1, 32, 1, 32)
PHYSICAL = (2, 32, 0, 0, 0, 32)
B32 = (2, 0, 0, 32, 0, 32)
BASELINES = [SPECIAL, SPECIAL, B32, PHYSICAL, PHYSICAL, (32, 0, 2, 0, 32, 0)]
DEFENSIVE = (32, 0, 32, 0, 2, 0)
# Unweighted speed probes: one named build per entry, no frequency interpretation.
LINES = {
    "中性满速80族": 132,
    "原配喷Y": 133,
    "爽朗巨金怪": 134,
    "极速龙柱": 145,
    "中性满速100族": 152,
    "固执地龙": 154,
    "爽朗地龙": 169,
    "固执大狃拉": 172,
    "胆小风妖精": 184,
    "胆小电柱": 277,
}
POLICY = (
    "先要求速度≥133、确耐爽朗双岩崩，再依次最大化固执双岩崩存活、"
    "十万伏特存活、双热风击杀大狃拉、先手分。并列优先最小 d，其次按 SP 字典序。"
)


def validate(engine):
    if (TEAM["level"], TEAM["sp_order"], TEAM["regulation"], TEAM["format"]) != (
        50,
        STATS,
        "M-D",
        "champions_doubles_6pick4",
    ) or len(MEMBERS) != 6:
        raise ValueError("Unexpected team schema")
    for key in ("species", "item"):
        if len({p[key] for p in MEMBERS}) != 6:
            raise ValueError(key)
    panels = {}
    for p in MEMBERS + [ZARD, mega(MEMBERS[4])]:
        validate_sp(p["sp"])
        r = engine(p)
        if (
            len(set(p["moves"])) != 4
            or r["gen"] != 0
            or r["stats"] != stats(r["base"], p["sp"], p["nature"])
        ):
            raise ValueError(p)
        panels[p["species"]] = r
    return panels


def mon(name, nature, ability, sp, item=""):
    return dict(species=name, nature=nature, ability=ability, sp=sp, item=item)


JOLLY = mon("Garchomp", "Jolly", "Rough Skin", PHYSICAL)
ADAMANT = dict(JOLLY, nature="Adamant")
CAT = mon("Sneasler", "Adamant", "Unburden", PHYSICAL)
ELEKI = mon("Regieleki", "Timid", "Transistor", B32)
PRIMA = mon("Primarina", "Modest", "Liquid Voice", (32, 0, 2, 32, 0, 0))
BULKY = dict(PRIMA, sp=(32, 0, 25, 8, 0, 1))
BOOM = mon("Rillaboom", "Adamant", "Grassy Surge", (32, 32, 2, 0, 0, 0))
# name, variable SP index (2/4 incoming, 3 outgoing), opponent, move, targets,
# weather, accuracy %, chip on defender (negative = denominator), Pareto objective?
PROBES = [
    ("爽朗双岩崩", 2, JOLLY, "Rock Slide", 2, "Sun", 95, 0, True),
    ("固执双岩崩", 2, ADAMANT, "Rock Slide", 2, "Sun", 95, 0, True),
    ("爽朗单岩崩", 2, JOLLY, "Rock Slide", 1, "Sun", 95, 0, True),
    ("岩石封锁", 2, CAT, "Rock Tomb", 1, "Sun", 95, 0, True),
    ("十万伏特", 4, ELEKI, "Thunderbolt", 1, "Sun", 100, 0, True),
    ("晴天巨声", 4, PRIMA, "Hyper Voice", 2, "Sun", 100, 0, True),
    ("无天气巨声", 4, PRIMA, "Hyper Voice", 2, None, 100, 0, True),
    ("日光束·海壬A", 3, PRIMA, "Solar Beam", 1, "Sun", 100, 0, True),
    ("日光束·海壬B", 3, BULKY, "Solar Beam", 1, "Sun", 100, 0, True),
    ("双热风·猩猩", 3, BOOM, "Heat Wave", 2, "Sun", 90, 0, True),
    ("双热风·大狃拉", 3, CAT, "Heat Wave", 2, "Sun", 90, 0, True),
    ("固执双岩崩·削3", 2, ADAMANT, "Rock Slide", 2, "Sun", 95, 3, False),
    ("固执双岩崩·削1/8", 2, ADAMANT, "Rock Slide", 2, "Sun", 95, -8, False),
    ("固执双岩崩·命玉", 2, dict(ADAMANT, item="Life Orb"), "Rock Slide", 2, "Sun", 95, 0, False),
    ("十万伏特·磁铁", 4, dict(ELEKI, item="Magnet"), "Thunderbolt", 1, "Sun", 100, 0, False),
    ("雨天巨声", 4, PRIMA, "Hyper Voice", 2, "Rain", 100, 0, False),
    ("雨天双热风·猩猩", 3, BOOM, "Heat Wave", 2, "Rain", 90, 0, False),
    ("日光束·海壬A削1/8", 3, PRIMA, "Solar Beam", 1, "Sun", 100, -8, False),
    ("雨天日光束·蓄力后", 3, PRIMA, "Solar Beam", 1, "Rain", 100, 0, False),
]
AXES = [p[0] for p in PROBES if p[-1]] + ["先手"]


def scene(engine, sp, probe):
    name, i, foe, move, n, weather, accuracy, chip, _ = probe
    z = dict(ZARD, sp=sp)
    a, d = (z, foe) if i == 3 else (foe, z)
    start = engine(d)["stats"]["hp"]
    damage = start // (-chip) if chip < 0 else chip
    q = dict(
        a=a,
        d=dict(d, curHP=start - damage),
        move=move,
        targets=n,
        field={"weather": weather} if weather else {},
    )
    result = engine(**q)
    hp, rolls = result["hp"], result["rolls"]
    survive = sum(x < hp for x in rolls)
    good = 16 - survive if i == 3 else survive
    return dict(
        name=name,
        direction="出招" if i == 3 else "承伤",
        input=q,
        **result,
        accuracy=accuracy,
        success=good,
        ko=16 - survive,
        unconditional=(good / 16 * accuracy + (0 if i == 3 else 100 - accuracy)) / 100,
        remaining=[max(0, hp - x) for x in rolls],
        chipToLoseGuarantee=max(0, start - max(rolls)),
    )
