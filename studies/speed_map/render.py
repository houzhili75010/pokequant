"""Render views of the validated tables, without implementing speed rules in JS."""

import json
from html import escape

from pokequant.engine import COMMIT

from .historical import baseline_chart
from .map import HERE, NATURES


def explorer(ours, grid, settings, labels, rows, study):
    data = {key: {} for key in settings}
    speeds = {}
    for key, (_, _, b, _) in settings.items():
        speeds[key] = {
            name: {p: list(map(b.effective, vs)) for p, vs in profiles.items()}
            for name, profiles in grid.items()
            if grid.eligible(name, b)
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
    template = (HERE / "explorer.html").read_text("utf8")
    if study.baseline:
        from .historical import VIEW

        view = VIEW
    else:
        payload["members"] = {name: study.names[name] for name in ours}
        view = dict(
            TITLE=escape(study.team),
            LABEL=escape(study.team),
            MEMBERS="db.members",
            OWN="db.team[0]",
            FOE="Object.keys(db.names)[0]",
            FORMAT=escape(
                f"{study.rules.regulation}　/　M-{study.season}　/　LV.{study.rules.level}"
            ),
        )
    for key, value in view.items():
        template = template.replace("__" + key + "__", value)
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("__DATA__", text)


def context(study):
    r = study.rules
    return f"{study.team} · {r.regulation} · M-{study.season} · {r.battle_format} · Lv.{r.level}"


def chart(ours, grid, settings, study):
    if study.baseline:
        return baseline_chart(ours, grid, settings)
    rows = sorted(
        (
            (name, ours.state(name, settings["wind"][1]).effective(raw))
            for name, raw in ours.items()
        ),
        key=lambda p: -p[1],
    )
    fastest = max(v["加速"][-1] for v in grid.values())
    scale = 500 / max(fastest, rows[0][1])
    x = 245 + scale * fastest
    height = 152 + len(rows) * 46
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" width="900" height="{height}">',
        '<rect width="100%" height="100%" fill="#f6f8f8" rx="15"/>',
        '<g font-family="system-ui,Microsoft YaHei,sans-serif" fill="#163447">',
        f'<text x="32" y="36" font-size="16">{escape(context(study))}</text>',
        '<text x="32" y="77" font-weight="700" font-size="24">单边顺风 · 我方有效速度</text>',
        f'<text x="850" y="76" font-size="16" text-anchor="end">对手池速度上限 {fastest}（无修正）</text>',
    ]
    for i, (name, v) in enumerate(rows):
        y = 104 + 46 * i
        color, result = ("#086c64", "超过") if v > fastest else ("#933c45", "低于")
        if v == fastest:
            color, result = "#d99121", "同速"
        parts.extend(
            [
                f'<text x="32" y="{y + 21}" font-size="16">{escape(study.names[name])}</text>',
                f'<rect x="245" y="{y}" width="{v * scale:.2f}" height="26" rx="4" fill="{color}"/>',
                f'<text x="770" y="{y + 21}" font-size="16">{v} · {result}</text>',
            ]
        )
    parts.append(
        f'<path d="M{x:.2f} 94 V{height - 45}" stroke="#153143" stroke-width="2" stroke-dasharray="4 4"/></g></svg>'
    )
    return "\n".join(parts)


def report(study, ours, grid, settings, checks, run):
    source = study.source
    if source["kind"] == "ranking":
        origin = f"[{source['source']} · {source['title']}]({source['url']})"
    elif source["kind"] == "custom":
        origin = "自定义形态表（按文件顺序，无排名含义）"
    else:
        origin = "归档研究的人工压力集"
    lines = [
        f"# Speed Map · {context(study)}",
        f"数据来源为{origin}，数据日期为 {source['as_of']}。选取 {study.top_n} 行，展开后为 {len(grid)} 个对手形态。",
        f"Champions 引擎 `{COMMIT}` · {study.rules.mechanics} · {study.rules.status}。规则由输入声明，赛季编号本身无法证明对战机制或合法名单未变。",
        "![速度对照](speed.svg)",
        "[离线查询](explorer.html) · [速度点](speeds.csv) · [顺序区间](intervals.csv) · [运行清单](manifest.json)",
        "## 单边顺风后的行动顺序",
        "按同优先度、对方无修正比较。最后一列统计严格快于对方加速性格 32 点的形态数。同速另计，形态数不代表对局概率。",
    ]
    table = [
        "| 我方形态 | 面板 | 顺风 | 降一级 | 顺风且降一级 | 麻痹 | 严格先手 / 同速 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    upper = {name: values["加速"][-1] for name, values in grid.items()}
    for name, v in ours.items():
        speeds = [
            ours.state(name, settings[k][1]).effective(v)
            for k in ("wind", "drop", "web", "paralysis")
        ]
        first = sum(speeds[0] > x for x in upper.values())
        ties = sum(speeds[0] == x for x in upper.values())
        table.append(
            "| "
            + " | ".join([study.names[name], str(v), *map(str, speeds), f"{first} / {ties}"])
            + " |"
        )
    lines.append("\n".join(table))
    limit = max(upper.values())
    leaders = "、".join(study.pool[k] for k, v in upper.items() if v == limit)
    lines.append(
        f"对手池无修正上限为 {leaders} 的 {limit}。仅靠顺风严格超过它，裸速至少为 **{limit // 2 + 1}**。面板列不计道具，情景列计入持有的讲究围巾。轻装只在对应生效情景计算。"
    )
    lines.append(
        f"共 {checks:,} 次引擎面板与速度修正核对，{run['intervals']:,} 个同优先度闭区间。场景假设效果已生效，只重排尚未行动的成员。未验证天气加速、其他改序机制、实机、完整队伍合法性或实战收益。"
    )
    return "\n\n".join(lines) + "\n"
