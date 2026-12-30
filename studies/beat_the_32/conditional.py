"""03A. Frozen builds and attacks only. No search or environment data."""

import json
from fractions import Fraction as F
from math import floor
from pathlib import Path

from pokequant.engine import COMMIT, DIGEST
from pokequant.io import read, save, table
from pokequant.survival import Curve, comparisons, crossover

from .protocol import B32, ORIGINAL, PROBES, TEAM, ZARD, scene

HERE = Path(__file__).parent
CONFIG = read(HERE / "03a.json")
BUILDS = dict(B32=B32, jaylun=ORIGINAL, tweak=tuple(CONFIG["tweak"]))
ATTACKS = CONFIG["attacks"]
NAMES = dict(B32="B32", jaylun="原配", tweak="微调")
PAIRS = [("tweak", "jaylun"), ("jaylun", "B32"), ("tweak", "B32")]


def sample(engine):
    if (
        CONFIG["team"] != TEAM["id"]
        or CONFIG["builds"] != list(BUILDS)
        or ZARD["ability"] != "Drought"
    ):
        raise ValueError("Configuration mismatch")
    old = HERE / "p0"
    version = read(old / "manifest.json")["engine"]
    if (version["commit"], version["sha256"], version["generation"]) != (COMMIT, DIGEST, 0):
        raise ValueError("P0 engine mismatch")
    probes = {p[0]: p for p in PROBES}
    prior = {}
    with (old / "rolls.jsonl").open(encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            key = (tuple(row["sp"]), row["name"])
            if key[0] in BUILDS.values() and key[1] in ATTACKS:
                prior[key] = row
    curves = {}
    evidence = []
    for build, sp in BUILDS.items():
        for attack in ATTACKS:
            r = scene(engine, sp, probes[attack])
            ref = prior[sp, attack]
            for field in ("input", "rolls", "hp", "success", "atk", "def", "modifiers"):
                if json.loads(json.dumps(r[field])) != ref[field]:
                    raise ValueError(f"P0 mismatch {build} {attack} {field}")
            curves[build, attack] = Curve(r["hp"], tuple(r["rolls"]))
            evidence.append(dict(build=build, sp=sp, **r))
    return curves, evidence


def metrics(curves):
    models = {k: c.models() for k, c in curves.items()}
    rows = []
    for attack in ATTACKS:
        for m in ("M0", "M1", "M2", "M3"):
            row = dict(model=m, scenario="", attack=attack)
            for b in BUILDS:
                row[b] = models[b, attack][m]
            rows.append(row)
        for fixed, chip in [(True, n) for n in CONFIG["losses"]] + [
            (False, n) for n in CONFIG["loss_denominators"]
        ]:
            row = dict(
                model="M4", scenario=str(chip) if fixed else f"floor(H/{chip})", attack=attack
            )
            for b in BUILDS:
                c = curves[b, attack]
                k = c.hp - (chip if fixed else c.hp // chip)
                row[b] = F(c.count(k), 16)
                row[b + "_k"] = k
            rows.append(row)
    for row in rows:
        for b in BUILDS:
            row.setdefault(b + "_k", curves[b, row["attack"]].hp if row["model"] == "M0" else "")
            row[b + "_pct"] = round(float(100 * row[b]), 6)
        for a, b in PAIRS:
            row[a + "_minus_" + b + "_pp"] = round(float(100 * (row[a] - row[b])), 6)
    thresholds = []
    for m in ("M0", "M1", "M2", "M3"):
        diffs = [models["tweak", a][m] - models["jaylun", a][m] for a in ATTACKS]
        physical = sum(diffs[:2]) / 2
        case, q = crossover(physical, diffs[2])
        thresholds.append(dict(model=m, physical=physical, electric=diffs[2], q=q, case=case))
    return rows, thresholds


def displays(curves):
    for h in map(F, CONFIG["fractions"]):
        for b in BUILDS:
            c = curves[b, ATTACKS[0]]
            yield dict(h=h, build=b, k=floor(h * c.hp), **{a: curves[b, a].at(h) for a in ATTACKS})


def intervals(curves):
    for mode in ("ratio", "chip"):
        for attack in ATTACKS:
            for left, right in PAIRS:
                last = 0
                for sign, start, end, closed in comparisons(
                    curves[left, attack], curves[right, attack], mode
                ):
                    yield dict(
                        mode=mode,
                        attack=attack,
                        left=left,
                        right=right,
                        start=start,
                        end=end,
                        end_inclusive=closed,
                        sign=sign,
                        reversal=sign * last < 0,
                    )
                    if sign:
                        last = sign


def export(out, curves, evidence):
    save(out / "inputs.json", evidence)
    rows, thresholds = metrics(curves)
    table(out / "models.csv", rows)
    table(out / "thresholds.csv", thresholds)
    table(out / "intervals.csv", intervals(curves))
    table(out / "examples.csv", displays(curves))
    table(
        out / "curves.csv",
        (
            dict(
                build=b,
                attack=a,
                hp=c.hp,
                k=k,
                h=F(k, c.hp),
                chip=c.hp - k,
                survive16=c.count(k),
                survival=F(c.count(k), 16),
            )
            for (b, a), c in curves.items()
            for k in range(1, c.hp + 1)
        ),
    )
    return rows, thresholds
