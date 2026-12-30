"""Render views of the validated tables, without implementing speed rules in JS."""

import json

from .map import HERE, NATURES, applicable


def explorer(ours, grid, settings, labels, rows):
    data = {key: {} for key in settings}
    speeds = {}
    for key, (_, _, b, _) in settings.items():
        speeds[key] = {
            name: {p: list(map(b.effective, vs)) for p, vs in profiles.items()}
            for name, profiles in grid.items()
            if applicable(name, b)
        }
    for row in rows:
        pair = data[row["scene"]].setdefault(row["member"], {}).setdefault(row["opponent"], {})
        parts = pair.setdefault(row["nature"], [row["speed"]])
        parts.append([row["sp_from"], row["sp_to"], ["后手", "同速", "先手"].index(row["order"])])
    payload = dict(
        team=list(ours),
        names=labels,
        profiles=list(NATURES),
        speeds=speeds,
        scenes={k: s[0] for k, s in settings.items()},
        data=data,
    )
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (HERE / "explorer.html").read_text("utf8").replace("__DATA__", text)


def chart(ours, grid, settings):
    """Each column is an actual attainable allocation. Avoid interpolating across ties."""
    points = [0, 18, 19, 20, 21, 22, 23, 24, 32]
    fast = grid["Regieleki"]["加速"]
    wind = settings["wind"][1]
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 390" width="1000" height="390">',
        "<title>顺风已生效时，我方相对胆小电柱的出手顺序</title>",
        '<rect width="1000" height="390" fill="#f5f8f8" rx="18"/>',
        '<g font-family="system-ui,Microsoft YaHei,sans-serif" fill="#163447">',
        '<text x="38" y="42" font-size="15" letter-spacing="2">POKÉQUANT   /   SPEED MAP   •   M-D</text>',
        '<text x="38" y="87" font-size="30" font-weight="700">顺风已开，谁能抢在胆小电柱前面？</text>',
    ]
    for y, label in [(135, "电柱速度点"), (165, "电柱实数")]:
        lines.append(f'<text x="38" y="{y}" font-size="17">{label}</text>')
    for i, sp in enumerate(points):
        x = 244 + 84 * i
        for y, val in [(135, sp), (165, fast[sp])]:
            lines.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="18">{val}</text>')
    for j, (name, label) in enumerate([("Regidrago", "龙柱"), ("Charizard-Mega-Y", "喷火龙 Y")]):
        y = 184 + j * 66
        speed = wind.effective(ours[name])
        lines.append(f'<text x="38" y="{y + 35}" font-size="19">{label} · {speed}</text>')
        for i, sp in enumerate(points):
            x = 244 + 84 * i
            fill, text = ("#076960", "先手") if speed > fast[sp] else ("#933c45", "后手")
            if speed == fast[sp]:
                fill, text = "#ffda86", "同速"
            ink = "#563600" if text == "同速" else "white"
            lines += [
                f'<rect x="{x - 40}" y="{y}" width="80" height="57" fill="{fill}" rx="6"/>',
                f'<text x="{x}" y="{y + 35}" fill="{ink}" text-anchor="middle" font-size="18">{text}</text>',
            ]
    lines += [
        '<text x="38" y="354" font-size="16">我方视角 · 同优先度 · 对方无顺风 · 仅列关键投入，列距不代表点数差</text>',
        "</g></svg>",
    ]
    return "\n".join(lines)


def report(ours, grid, settings, labels, checks, run):
    body = []
    for name, value in ours.items():
        speeds = [
            settings[k][1].effective(value) for k in ("base", "wind", "drop", "web", "paralysis")
        ]
        body.append("| " + " | ".join([labels[name], *map(str, speeds)]) + " |")
    panels = "\n".join(body)
    fast = grid["Regieleki"]["加速"]
    return f"""# Speed Map · 顺风能保住哪一步

**先看对方性格是否已知，再决定能否依赖顺风。** 对[案例 001](../../docs/case_studies/001_jaylun_vs_kike.md) 队表中的内敛电柱，单边顺风一旦生效，原配龙柱与喷 Y 都先于它行动。若性格未知，胆小只需 23 点就能同时反超。两种判断都假设同优先度且无其他修正。

![顺风与电柱关键速度点](speed.svg)

[交互查询，下载后离线打开](explorer.html) · [速度点明细](speeds.csv) · [行动顺序区间](intervals.csv) · [场景](../../studies/speed_map/scenarios.json) · [验证清单](manifest.json)

## 一次电网会改变两件事

假定电柱先手电网命中，顺风仍在，龙柱与喷 Y 的速度都变成 **176**。分别先向下取整到 88，再乘 2。喷 Y 原有的两点优势消失。龙柱还会因失血而降低巨龙威能，本研究只算顺序。

举例，电柱 277 和加速满速 Mega 雪妖女 {grid["Froslass-Mega"]["加速"][-1]} 对上顺风龙柱 264。若龙柱仍可行动，电网落空时它在雪妖女之前，命中并成功降速时则在之后。只重排尚未行动的成员。这个反例使用假设的高速电柱，不能归给已知内敛的选手。

| Jaylun 原配 | 裸速 | 顺风 | 降一级 | 顺风且降一级 | 麻痹 |
| --- | ---: | ---: | ---: | ---: | ---: |
{panels}

表中均为状态已经生效时的实数。两种 Mega 分开看。巨金怪进化前的恒净之躯会影响降速能否生效，强制设定负档只描述条件结果。未检查麻痹能否出招。空间只反转同优先度下的快慢，同速仍保留并列。

## 事前怎么用

| 问题 | 可核对的边界 | 会推翻判断的条件 |
| --- | --- | --- |
| 对方已知内敛 | 电柱上限 {grid["Regieleki"]["中性"][-1]}，低于 264 和 266 | 对方也开顺风、我方顺风没开成或已经降速 |
| 性格未知 | 胆小 20 点同龙柱，21 点夹在两者之间，22 点同喷 Y，23 点快过两者 | 一次先动可能只是同速，不能直接识别极速 |
| 要覆盖胆小 32 点 | 裸速至少 {fast[-1] // 2 + 1}，顺风 278 才严格超过 {fast[-1]}。内敛喷 Y 需从 13 点改为 19 点，另挪 6 点。内敛龙柱已满速 132，保持性格无法达成 | 点数挪用会改变其他能力，未验证代价。顺风后再降速也无法沿用此保证 |
| 保留其他先动手段 | 原配大狃拉顺风 344，消耗白草触发轻装且无速度降级时也为 344。两种状态都能超过 277 | 未消耗、换下后失去轻装、对手守住或有披带。先动不保证阻止对手 |
| 改用降速 | 极速电柱降一级后为 184，恰与裸速风妖精同速 | 岩石封锁需要先命中，不能追溯改变已发生的行动。击掌奇袭属于替换招式的变体，还要核对先制阻断 |

**怎样看常见配置。** 单支队表不能给出流行程度。已有 [M-9 快照说明](../../data/README.md)仅支持分开看性格与点数的边际。可用本地快照选项查两项及其交集界。没有联合分布时，不给上表各情景分配频率。若未知速度会翻转首轮先手，就保留不靠龙柱抢先的路线，并核对动用大狃拉后是否仍能处理火钢。

**怎样更新。** 在不同次交锋中，同一只无额外修正的电柱先于顺风龙柱、后于顺风喷 Y，两条证据交集是 264–266，含两端。限定为表内速度性格时只剩加速 20–22 点。若对手换形态、换道具或速度档变化，先更新状态再求交集。交集为空时复查假设。不能把相容配置数当成概率。

## 复核范围

固定 [Jaylun 队表](../../data/teams/jaylun.json)，M-D 双打 50 级。{len(ours)} 个我方面板、{len(grid)} 个对手形态、3 类速度性格、每类 33 个速度点、{len(settings)} 种条件。轻装仅列大狃拉。性格按速度倍率归类，其他能力点未指定。区间含两端，方向均为我方视角。全部形态在中性与加减速性格下均已核对裸速及指定修正。共 {checks:,} 次面板与有效速度对照，{run["tests"]} 项专用测试通过。

固定引擎与本地公式共用种族值，交叉验证覆盖取整和速度修正，独立数值锚点见[测试](../../tests/test_speed_map.py)。不等同实机复核。未建模天气加速、强制改序、招式合法性、换人阶段或真实玩家分布。结果只回答具备行动资格后的顺序。

运行 `python -m pokequant speed-map --offline`。研究范围见[协议](../../docs/speed_map.md)。本次止于 Speed Map，Pick Four 等待确认。
"""
