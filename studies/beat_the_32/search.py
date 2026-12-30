"""Exhaustive five-dimensional search. Group equal objective vectors, then skyline."""

from itertools import product
from time import perf_counter

import numpy as np

from pokequant.rules import first

from .protocol import AXES, B32, LINES, ORIGINAL, PROBES, scene


def distance(sp, base=B32):
    if sum(sp) != sum(base):
        raise ValueError("Unequal point totals")
    return sum(abs(int(x) - y) for x, y in zip(sp, base)) // 2


def neighbors(sp=ORIGINAL):
    for i, j in product(range(6), repeat=2):
        if i != j and sp[i] and sp[j] < 32:
            p = list(sp)
            p[i] -= 1
            p[j] += 1
            yield tuple(p)


def speed_units(s):
    return sum(int(2 * first(120 + s, x)) for x in LINES.values())


def candidates():
    # Four independent coordinates, fifth forced by total.
    for h, b, c in product(range(33), repeat=3):
        rest = 66 - h - b - c
        for d in range(max(0, rest - 32), min(32, rest) + 1):
            yield (h, 0, b, c, d, rest - d)


def lookup(engine):
    # On these fixed probes only defense (or SpD) affects incoming rolls.
    # All defenders lack HP-triggered damage modifiers. Test against uncached full builds.
    tables = []
    for probe in PROBES:
        if not probe[-1]:
            continue
        i = probe[1]
        rows = []
        for v in range(33):
            sp = [0] * 6
            sp[i] = v
            r = scene(engine, sp, probe)
            rows.append(
                [
                    r["success"] if i == 3 else sum(x < 153 + h for x in r["rolls"])
                    for h in range(33)
                ]
            )
        tables.append((i, np.array(rows, dtype=np.int16)))
    return tables


def evaluate(points, tables):
    speed = np.array([speed_units(s) for s in range(33)], dtype=np.int16)
    return np.column_stack(
        [t[points[:, i], points[:, 0]] for i, t in tables] + [speed[points[:, 5]]]
    )


def frontier(vectors, dist):
    # Sorting by d first preserves the least expensive representative of each tie.
    order = np.argsort(dist, kind="stable")
    unique, idx, count = np.unique(vectors[order], axis=0, return_index=True, return_counts=True)
    # A strict dominator must have a larger sum. No scalar score used for selection.
    kept = []
    for k in np.argsort(-unique.sum(axis=1)):
        if kept and (unique[kept] >= unique[k]).all(axis=1).any():
            continue
        kept.append(k)
    return [(int(order[idx[k]]), int(count[k])) for k in kept], len(idx)


def solve(engine, budgets):
    start = perf_counter()
    tables = lookup(engine)
    points = np.array(list(candidates()), dtype=np.int16)
    dist = np.abs(points - np.array(B32)).sum(axis=1) // 2
    values = evaluate(points, tables)
    rows, summary, chosen = [], [], {}
    for budget in budgets:
        t = perf_counter()
        mask = dist <= (66 if budget == "free" else int(budget))
        p, d, v = points[mask], dist[mask], values[mask]
        front, n = frontier(v, d)
        valid = []
        for j, count in front:
            sp = tuple(map(int, p[j]))
            rows.append(
                dict(
                    budget=budget,
                    sp=sp,
                    d=int(d[j]),
                    equivalent=count,
                    **dict(zip(AXES, map(int, v[j]))),
                )
            )
            if p[j, 5] >= 13 and v[j, 0] == 16:
                valid.append(j)
        if valid:
            j = min(valid, key=lambda j: (-v[j, 1], -v[j, 4], -v[j, 10], -v[j, -1], d[j], *p[j]))
            chosen[budget] = tuple(map(int, p[j]))
        summary.append(
            dict(
                budget=budget,
                legal=len(p),
                vectors=n,
                front=len(front),
                chosen=chosen.get(budget),
                seconds=round(perf_counter() - t, 4),
            )
        )
    thresholds = {}
    for i in (0, 1, 3, 4):
        ok = (values[:, i] == 16) & (points[:, 5] >= 13)
        if ok.any():
            best = dist[ok].min()
            ids = np.flatnonzero(ok & (dist == best))
            j = max(ids, key=lambda j: (points[j, 3], points[j, 5]))
            thresholds[AXES[i]] = tuple(map(int, points[j]))
    return (
        rows,
        chosen,
        thresholds,
        dict(space=len(points), budgets=summary, seconds=round(perf_counter() - start, 4)),
    )
