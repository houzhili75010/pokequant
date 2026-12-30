"""Materialize human-readable tables and complete inputs for the study."""

import json
from itertools import product

import numpy as np

from pokequant.io import table
from pokequant.rules import STATS, first, speed

from .protocol import AXES, B32, LINES, ORIGINAL, PROBES, ZARD, scene
from .search import distance, evaluate, neighbors, speed_units


def label(sp):
    return "/".join(map(str, sp))


def transfers(sp):
    src = next(i for i in range(6) if sp[i] < ORIGINAL[i])
    dst = next(i for i in range(6) if sp[i] > ORIGINAL[i])
    return STATS[src] + "→" + STATS[dst]


def actions(survived, accuracy=95, flinch=20):
    """A faster foe uses Rock Slide. Only miss or survive + no flinch permits action."""
    return (100 - accuracy) / 100 + accuracy / 100 * survived / 16 * (100 - flinch) / 100


def detail(engine, out, front, thresholds, chosen, improvements):
    builds = {
        "B32": B32,
        "原配": ORIGINAL,
        **{transfers(sp): sp for sp in neighbors()},
        **{"最低d·" + k: v for k, v in thresholds.items()},
        **{"约束·" + k: v for k, v in chosen.items()},
    }
    builds.update(improvements)
    for row in front:
        sp = row["sp"]
        if sp not in builds.values():
            builds["前沿·" + label(sp)] = sp
    result = {}
    records = []
    with (out / "rolls.jsonl").open("w", encoding="utf8") as f:
        for name, sp in builds.items():
            all_rows = []
            for j, probe in enumerate(PROBES):
                r = scene(engine, sp, probe)
                all_rows.append(r)
                print(json.dumps(dict(build=name, sp=sp, **r), ensure_ascii=False), file=f)
                ref = result["B32"][j]["success"] if result else r["success"]
                records.append(
                    dict(
                        build=name,
                        sp=label(sp),
                        scenario=r["name"],
                        role=r["direction"],
                        hp=r["hp"],
                        low=min(r["rolls"]),
                        high=max(r["rolls"]),
                        ko16=r["ko"],
                        success16=r["success"],
                        delta_pp=(r["success"] - ref) * 6.25,
                        accuracy=r["accuracy"],
                        success_with_accuracy=r["unconditional"],
                        chip_to_lose=r["chipToLoseGuarantee"],
                        remaining=r["remaining"],
                        rolls=r["rolls"],
                    )
                )
            result[name] = all_rows
    table(out / "scenes.csv", records)
    # Confirm every exported Pareto representative with full engine inputs.
    by_sp = {sp: result[name] for name, sp in builds.items()}
    for row in front:
        for probe, r in zip(PROBES, by_sp[row["sp"]]):
            if probe[-1] and row[probe[0]] != r["success"]:
                raise ValueError(("projection mismatch", row, probe))
    changes = []
    for p in neighbors():
        key = transfers(p)
        edits = [
            f"{a['name']} {a['success']}→{b['success']}"
            for a, b in zip(result["原配"], result[key])
            if a["success"] != b["success"]
        ]
        for line, v in LINES.items():
            old, new = first(133, v), first(120 + p[-1], v)
            if old != new:
                edits.append(f"{line}先手 {old:g}→{new:g}")
        changes.append(dict(move=key, sp=label(p), d=distance(p), changes="，".join(edits) or "无"))
    table(out / "neighbors.csv", changes)
    return result, changes, by_sp


def curves(engine, out):
    rows = []
    for i in range(33):
        p = [0] * 6
        p[3] = p[5] = i
        panel = engine(dict(ZARD, sp=p))["stats"]
        v = panel["spe"]
        rows.append(
            dict(
                sp=i,
                spa=panel["spa"],
                speed=v,
                wind=speed(v, wind=True),
                minus1=speed(v, -1),
                wind_minus1=speed(v, -1, True),
                F=speed_units(i) / (2 * len(LINES)),
                delta_pp=(speed_units(i) - speed_units(max(i - 1, 0))) * 50 / len(LINES),
                **{q[0]: scene(engine, p, q)["success"] for q in PROBES if q[1] == 3},
            )
        )
    table(out / "curves.csv", rows)


def heatmap(out, tables):
    sp = np.array(
        [
            (h, 0, b, 11, 42 - h - b, 13)
            for h, b in product(range(33), repeat=2)
            if 0 <= 42 - h - b <= 32
        ],
        dtype=np.int16,
    )
    values = evaluate(sp, tables)
    table(out / "bulk.csv", (dict(sp=label(p), **dict(zip(AXES, v))) for p, v in zip(sp, values)))
    text = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 460">',
        '<rect width="100%" height="100%" fill="#fafbf8"/>',
        '<g font-family="system-ui,sans-serif" fill="#183b40" text-anchor="middle">',
        '<text x="570" y="26" font-size="18">固定特攻 11、速度 13　·　横轴 HP，纵轴物防，余点特防</text>',
    ]
    for col, j in enumerate([1, 3, 4]):
        left = col * 380 + 36
        text.append(f'<text x="{left + 165}" y="55">{AXES[j]}</text>')
        for i in range(0, 33, 4):
            text.append(f'<text x="{left + i * 10 + 5}" y="417" font-size="11">{i}</text>')
            text.append(f'<text x="{left - 14}" y="{395 - i * 10}" font-size="11">{i}</text>')
        for (h, _, b, _, d, _), v in zip(sp, values):
            k = int(v[j])
            color = f"rgb({233 - 14 * k},{238 - 8 * k},{230 - 7 * k})"
            edge = ' stroke="#fa680b" stroke-width="2"' if (h, b) == (22, 20) else ""
            text.append(
                f'<rect x="{left + h * 10}" y="{386 - b * 10}" width="9.6" height="9.6" '
                f'fill="{color}"{edge}><title>HP {h} 防 {b} 特防 {d} · {k}/16</title></rect>'
            )
    text.append(
        '<text x="570" y="446" font-size="14">浅灰绿 0/16 → 深绿 16/16 存活　·　橙框为原配　·　留白为非法</text></g></svg>'
    )
    (out / "bulk.svg").write_text("\n".join(text), encoding="utf8")
    ref = values[(sp == ORIGINAL).all(axis=1)][0]
    better = (values >= ref).all(axis=1) & (values > ref).any(axis=1)
    upgrades = {"耐久·" + label(p): tuple(map(int, p)) for p in sp[better]}
    return len(sp), upgrades
