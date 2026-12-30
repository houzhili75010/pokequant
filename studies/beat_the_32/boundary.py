"""Final review: only the two previously evaluated bulky builds and three attacks."""

import csv
from fractions import Fraction as F

from pokequant.engine import COMMIT, DIGEST, ROOT
from pokequant.io import digest, read, table
from pokequant.survival import Curve, Surface, mix

from .conditional import ATTACKS, BUILDS, HERE

CONFIG = read(HERE / "boundary.json")
PRIOR = ROOT / "reports" / CONFIG["evidence"]
NAMES = ("jaylun", "tweak")
SPLIT = F(CONFIG["physical_split"])
EXAMPLE = F(CONFIG["example_q"])


def probabilities():
    """Reintegrate the locked rolls. Fail if any exact archived model differs."""
    manifest = read(PRIOR / "manifest.json")
    if manifest["engine"] != COMMIT or manifest["engine_sha256"] != DIGEST:
        raise ValueError("Different engine")
    for file in ("inputs.json", "models.csv"):
        if digest(PRIOR / file) != manifest["artifacts"][file]:
            raise ValueError(f"Changed input: {file}")
    values = {}
    for r in read(PRIOR / "inputs.json"):
        name, a = r["build"], r["name"]
        if name not in NAMES:
            continue
        if tuple(r["sp"]) != BUILDS[name] or a not in ATTACKS or r["hp"] != r["maxhp"]:
            raise ValueError("Unexpected build, HP or attack")
        values[name, a] = Curve(r["hp"], tuple(r["rolls"])).models()
    matched = 0
    with (PRIOR / "models.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["model"] == "M4":
                continue
            for name in NAMES:
                if F(r[name]) != values[name, r["attack"]][r["model"]]:
                    raise ArithmeticError("Archived survival disagrees with rolls")
                matched += 1
    if matched != 24:
        raise ValueError("Incomplete evidence")
    return values


def surfaces(values):
    full = CONFIG["full"]

    def endpoints(name, model):
        rock, tomb, bolt = [values[name, a][model] for a in ATTACKS]
        return mix(rock, tomb, SPLIT), bolt

    return {
        key: {name: Surface(*endpoints(name, m), *endpoints(name, full)) for name in NAMES}
        for key, m in CONFIG["models"].items()
    }


def differences(models):
    return {key: pair["tweak"] - pair["jaylun"] for key, pair in models.items()}


def thresholds(deltas, p):
    return tuple(deltas[key].solve_q(p)[1] for key in ("A", "B"))


def equal_rows(models):
    for model, key, p in [("M0", "A", 1), ("M1", "A", 0), ("M2", "B", 0), ("M3", "B", F(1, 2))]:
        x, y = [models[key][n].at(p, F(1, 3)) for n in NAMES]
        yield dict(model=model, jaylun=x, tweak=y, delta=y - x, delta_pp=float(100 * (y - x)))


def grid(deltas):
    steps = CONFIG["grid_steps"]
    for k in range(steps + 1):
        p = F(k, steps)
        a, b = thresholds(deltas, p)
        yield dict(p=float(p), q_A=float(a), q_B=float(b), p_exact=p, A_exact=a, B_exact=b)


def export(out, models):
    delta = differences(models)
    rows = list(grid(delta))
    table(out / "boundary.csv", rows)
    table(out / "equal.csv", equal_rows(models))
    table(
        out / "inverse.csv",
        (
            dict(
                model=k,
                q=EXAMPLE,
                p=d.solve_p(EXAMPLE)[1],
                p_pct=float(100 * d.solve_p(EXAMPLE)[1]),
            )
            for k, d in delta.items()
        ),
    )
    table(
        out / "corners.csv",
        (
            dict(model=k, build=name, **vars(s))
            for k, pair in models.items()
            for name, s in pair.items()
        ),
    )
    return rows
