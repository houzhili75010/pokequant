"""Render the frozen Jaylun experiment, keeping computed numbers next to their assumptions."""

from pokequant.engine import COMMIT
from pokequant.pokedb import SOURCE, intersection

from .analysis import actions, label
from .protocol import AXES, B32, BULKY, LINES, MEMBERS, ORIGINAL, POLICY, PRIMA, PROBES
from .search import distance, speed_units


def grid(headers, rows):
    def line(row):
        return "| " + " | ".join(map(str, row)) + " |"

    return "\n".join([line(headers), line(["---"] * len(headers)), *map(line, rows)]) + "\n"


def interval(r):
    return f"{min(r['rolls'])}–{max(r['rolls'])}"


def meta_report(engine, cells, summary, details, sources):
    ranks = sources["list"]

    def link(key, title):
        return f"[{title}]({sources[key]['url']})"

    def spreads(key):
        return [r for r in details if r["key"] == key and r["kind"] == "sp"]

    e, p = spreads("0894-00"), spreads("0730-00")
    timid = next(
        x["percent"]
        for x in details
        if x["label"].startswith("おくびょう") and x["key"] == "0894-00"
    )
    visible = sum(x["percent"] for x in e if x["sp"][3] == x["sp"][5] == 32)
    lo, hi = intersection(timid, visible)

    def coverage(rows):
        return sum(r["percent"] for r in rows)

    def block(size):
        return grid(
            [
                "成员",
                "方案",
                "先手 F",
                "我方顺风",
                "对面加速性格",
                "1/名次 F",
                "确一",
                "两击内必杀",
                "确耐一击",
                "确耐两击",
            ],
            (
                [
                    x["member"],
                    x["group"],
                    *[f"{x[k]:.1%}" for k in ("F", "windF", "fastF", "decayF")],
                    *[x[k] for k in ("ohko", "two", "survive", "survive2")],
                ]
                for x in summary
                if x["n"] == size and (size == 50 or x["group"] in ("原配", "B32"))
            ),
        )

    z = [x for x in cells if x["member"] == "喷火龙Y" and x["group"] == "原配"]
    b = [x for x in cells if x["member"] == "喷火龙Y" and x["group"] == "B32"]
    losses = []
    for x, y in zip(z, b):
        for m, n in zip(x["outgoing"], y["outgoing"]):
            if y["ohko"] == 16 and x["ohko"] < 16 and n["ko"] == 16:
                losses.append(f"{x['foe']}（{m['move']}，16→{m['ko']}）")
    slower = "、".join(
        f"{x['foe']} {x['opSpeed']}" for x, y in zip(z, b) if x["first"] < y["first"]
    )
    physical = []
    for x in cells:
        if not x["group"].startswith("耐久·"):
            continue
        orig = z[x["rank"] - 1]
        if x["survive2"] < orig["survive2"]:
            physical.append(
                (
                    orig["survive2"] - x["survive2"],
                    x["group"],
                    x["foe"],
                    orig["survive2"],
                    x["survive2"],
                )
            )
    risk = ""
    if physical:
        _, title, foe, before, after = max(physical)
        risk = (
            f"耐久微调也有反例。{title} 对 {foe} 连续两击的存活从 {before}/256 降至 {after}/256。"
        )
    dragon = []
    for x in cells:
        if (
            x["member"] == "雷吉铎拉戈"
            and x["key"] == "0894-00"
            and x["group"] in ("原配", "75%血", "50%血")
        ):
            m = x["outgoing"][0]
            dragon.append([x["build"].get("curHP", 275), m["power"], interval(m), m["ko"]])
    claws = [engine(MEMBERS[3], d, "Dire Claw") for d in (PRIMA, BULKY)]
    return f"""
## P1　从两页实测到全队

来源为 {SOURCE} 的 M-9 双打{link("list", "榜单")}、{link("0894-00", "雷吉艾勒奇")}和{link("0730-00", "西狮海壬")}，页面更新于 {ranks["as_of"]}（原站显示时间）。排名没有使用占比，样本人数未披露。采用率的分母是使用该物种的训练家。原始页和来源哈希在 [data/raw](../../../data/raw/sources.json)。

- 电柱第 11。胆小 {timid:.1f}%，前十 SP 合计 {coverage(e):.1f}%，其中可见的满特攻满速行合计 {visible:.1f}%。按显示数值，胆小与这些行的交集只能界定在 {lo:.1f}%–{hi:.1f}%，独立假设给出 {timid * visible / 100:.1f}%。未列长尾仍可能含其他满攻速配点。文档示例的 80.0% 不能直接套入这页，胆小也不等于极速。
- 海壬第 5。前十 SP 仅覆盖 {coverage(p):.1f}%。A、B 对应的配点行分别为 {p[0]["percent"]}%、{p[4]["percent"]}%，没有绑定性格或道具。大狃拉克命爪打 A 为 {interval(claws[0])}，打 B 为 {interval(claws[1])}，187 HP 下从确一降至零。两种海壬的物防差异对日光束无影响。

### 如何读矩阵

[打开可点击矩阵](matrix.html) · [汇总表](coverage.csv) · [逐格数据](matrix.csv) · [对手假设](../../../data/opponents.tsv)

只用排名选物种，十个核心样本均在前 20。对手均取表中基础形态、无道具，指定一个合法攻击招式并固定一种特性，物理用固执、特殊用内敛，主攻 32、速度 32、HP 2。避免推断未公开的主流联合配置。例如电柱在此为内敛 252，P0 为胆小 277。加速性格列只改对手速度计算。F 等权，另列按 1/名次 归一的敏感性。

每格为独立对局，喷 Y 自带晴天，其余无天气、无场地。两只 Mega 分开上场。出招取各自攻击招式中的最高概率，承伤仅看指定的一招。后四列为命中条件下达到 100% 的物种数。两次同招独立伤害卷积，含首击已击杀，处理气腰、文柚果与紧张感、流星群降特攻、持久力、多重鳞片。攻击者期间不受反击，巨龙威能按该行当前 HP 发动两次。假设无替补、不交换、无控制、无随机追加效果，结果仅衡量伤害覆盖。试验不含队友联动、击掌奇袭、保护读招或实时换位。

### 前 20
{block(20)}
### 前 50 与单因素变化
{block(50)}
从 B32 换回原配，喷 Y 丢掉的确一为{"、".join(losses)}。先手概率下降的测试对象为{slower}。这些阈值依赖人为指定的 HP、速度和道具。四只原配等于 B32 的成员在所有格子上完全一致。

{risk}

龙柱对本表电柱的双目标巨龙威能如下。以 275 HP 向下取整，名义 50% 实为 137/275，所以威力为 74。
{grid(["当前 HP", "威力", "伤害", "击杀档 /16"], dragon)}
风妖精的变化招式可凭恶作剧之心在通常攻击前行动，月亮之力仍按普通优先度。大狃拉白色香草消耗后轻装速度 344。巨金怪爽朗进化前后 134→178，固执 Mega 为 162。奇麒麟的尾甲、封印空间、帮助价值未计入伤害覆盖。不能据此排名辅助位。
"""


def render(engine, out, run, front, chosen, thresholds, results, changes, by_sp, meta):
    base, orig = results["B32"], results["原配"]

    def compare(name, p):
        r = by_sp[p]
        ok = [x["success"] for x in r]
        worst = min(
            [100 * (speed_units(p[-1]) - speed_units(32)) / (2 * len(LINES))]
            + [(x["success"] - y["success"]) * 6.25 for x, y, q in zip(r, base, PROBES) if q[-1]]
        )
        return [
            name,
            label(p),
            distance(p),
            120 + p[-1],
            f"{speed_units(p[-1]) / (2 * len(LINES)):.0%}",
            *[ok[j] for j in (0, 1, 3, 4, 9, 10)],
            f"{worst:g}",
        ]

    def fmt(x):
        return f"{interval(x)} · {x['success']}/16 · {x['unconditional']:.2%}"

    budget = []
    for info in run["search"]["budgets"]:
        k = info["budget"]
        group = [x for x in front if x["budget"] == k]
        # Show ceiling only for infeasible budgets, never call it a feasible pick.
        best = max(x[AXES[0]] for x in group)
        budget.append(
            [
                k,
                info["legal"],
                info["vectors"],
                info["front"],
                best,
                label(chosen[k]) if k in chosen else "无解",
                info["seconds"],
            ]
        )
    lines = "、".join(f"{name} {v}" for name, v in LINES.items())
    report = f"""# Beat the 32　01 · 喷火龙 Y

**只在指定对局微调。** 如果队伍要靠喷 Y 吃下固执烈咬陆鲨的双目标岩崩后出手，保留原配有明确理由。若常需在无顺风时抢先，或要求晴天确一更多目标，B32 仍有优势。未观察到实战胜率。

{
        grid(
            [
                "方案",
                "SP",
                "d",
                "速度",
                "F",
                "爽朗岩崩",
                "固执岩崩",
                "岩封",
                "十万",
                "热风猩猩",
                "热风大狃拉",
                "最坏Δ pp",
            ],
            [
                compare("B32", B32),
                compare("原配", ORIGINAL),
                compare("最低d保爽朗", thresholds[AXES[0]]),
                compare("最低d保固执", thresholds[AXES[1]]),
            ]
            + [compare("耐久微调", v) for v in run["bulk_upgrades"].values()]
            + [compare("约束 " + k, v) for k, v in chosen.items()],
        )
    }
SP 按 HP / 攻 / 防 / 特攻 / 特防 / 速。岩崩与热风为双目标，数字是命中后存活或击杀的档数，16 即确定。最坏变化取主情景与 F 对 B32 的最小百分点差，不含压力变体。所有方案都确耐晴天及无天气巨声，都无法一击击杀满血 A、B 海壬。先看[帕累托前沿](candidates.csv)，再按目标选方案。下方另列敏感性和全队矩阵。

## 42 点换来什么

原配 175 HP / 118 防 / 209 特攻 / 135 特防 / 133 速。B32 为 155 / 98 / 232 / 135 / 152。耐久总投入 42，B32 已有 2 HP，所以偏离 d 是 40。以下均为 50 级、喷火龙已 Mega、满血起步、无暴击、无威吓、无墙，无额外道具修正，除非行内另注。敌方攻击者主攻项投满，海壬 B 为 32/0/25/8/0/1，A 为 32/0/2/32/0/0。猩猩 HP 32、特防 0、中性特防。电柱胆小、晶体管生效。场地为空，默认晴天。

每格依次为伤害范围、命中后成功档数、计入命中后的成功率。承伤成功指存活，出招成功指击杀。每档等权，命中独立。最后一列为原配相对 B32 的条件概率变化。前 11 行参与优化，后续只测稳健性。

{
        grid(
            ["方向", "场景", "B32", "原配", "Δ pp"],
            (
                [
                    x["direction"],
                    x["name"],
                    fmt(y),
                    fmt(x),
                    f"{(x['success'] - y['success']) * 6.25:+g}",
                ]
                for x, y in zip(orig, base)
            ),
        )
    }
**算术复核。** 四组物理参考范围均与 Champions 一致。固执地龙 200 攻的双岩崩打原配，基础伤害 57，经范围修正后取 43，再按 85–100 随机取整，最后乘 4。最差剩 3 HP，削 3 后最高档恰好击杀，先削 1/8 即 21 点后只剩 {
        orig[12]["success"]
    }/16。爽朗单目标最低 176，原配满血也倒。岩封命中后若存活，速度 133 降为 88，己方顺风下为 176。

**回合解释。** 假定固执地龙 154 先于两种喷 Y 行动，双目标均在，无其他干扰。按 [Champions 岩崩](https://serebii.net/attackdex-champions/rockslide.shtml) 的 95% 命中和 20% 畏缩，能执行本次招式的概率为 5% 落空分支加 95% × 存活档/16 × 80%。原配 {
        actions(orig[1]["success"]):.1%}，B32 {actions(base[1]["success"]):.1%}，原配削 1/8 后 {
        actions(
            orig[12]["success"]
        ):.1%}。这是本回合出手机会，无法保证下回合仍活着。换成单目标、命玉或改变先后手需重建分支。

**攻击代价。** 两种满血海壬均为 187 HP，B32 日光束最高 184。削 1/8 后变为 164 HP，原配与 B32 的击杀档数为 {
        orig[17]["success"]
    } 和 {
        base[17]["success"]
    }。雨天日光束还须蓄力，表中只算成功释放后的伤害。晴天热风打大狃拉是额外的输出探针，未用其出现率加权。

## 最少改几点

固定内敛、队友、道具与招式。总点数 66，物攻为 0，各项 0–32。d 为相对 B32 的 L1 距离除二。穷举 {
        run["search"]["space"]:,} 个合法整数解，耗时 {
        run["search"][
            "seconds"
        ]:.3f} 秒（含预计算与各预算前沿）。同结果保留最小 d 的代表，记录并列数。每个主情景分别最大化命中后成功档数，再把 F 作为独立维度，不做加权汇总。

**示范约束**　{
        POLICY
    } 这是人为指定的偏好，未强制特攻下限，可能选出零特攻的极端解。该解牺牲削血海壬的击杀机会，不能直接作为上分推荐。各预算耗时只含筛选与前沿计算。

{grid(["预算", "合法数", "不同结果", "前沿", "爽朗双岩崩上限 /16", "约束解", "秒"], budget)}
单独要求速度至少 133 并确耐指定一击，最小 d 如下。各行独立，并列先保留特攻，再保留速度。
{grid(["目标", "最小 d", "一例"], ([k, distance(v), label(v)] for k, v in thresholds.items()))}
**一行建议**　若只防爽朗双岩崩，从 B32 拿 19 速、3 特攻，补 2 HP、20 防。保住 133 和热风打大狃拉的 4 档，怕固执、削血和抢速。若还要保固执，至少挪 {
        distance(thresholds[AXES[1]])
    } 点。

## 原配附近

固定 11 特攻、13 速，HP、物防、特防共 {
        run["bulk"]
    } 种合法分法。[悬停看每格数值](bulk.svg) · [完整数据](bulk.csv)

![三条承伤线](bulk.svg)

**从原配只挪 2–3 点。** 在固定输出和速度的分配中，有 {
        len(run["bulk_upgrades"])
    } 组在所有主情景上不差于原配且至少一项更好。把 3 防拆给 2 HP 和 1 特防，满血可同时确耐固执双岩崩和胆小电柱十万，最坏都只剩 1 HP。先吃一点伤害即可丢掉这两条保证。若担心削血，把 2 防改投 HP 能将固执双岩崩的安全余量从 3 提到 5，但十万仍有一档击杀。

{
        grid(
            [
                "SP",
                "相对原配移动",
                "固执双岩崩余量",
                "十万余量",
                "岩封存活 /16",
                "削1/8 固执双岩崩存活 /16",
                "雨天巨声存活 /16",
            ],
            (
                [
                    label(p),
                    distance(p, ORIGINAL),
                    r[1]["hp"] - max(r[1]["rolls"]),
                    r[4]["hp"] - max(r[4]["rolls"]),
                    r[3]["success"],
                    r[12]["success"],
                    r[15]["success"],
                ]
                for p in [ORIGINAL, *run["bulk_upgrades"].values()]
                for r in [by_sp[p]]
            ),
        )
    }
余量为当前 HP 减最大伤害，非正数表示存在击杀档。

单点邻域以原配为中心，含移入物攻的对照。下表仅列成功档数或单条先手概率的变化，伤害范围与剩余 HP 见 [scenes.csv](scenes.csv)。特攻 10→11 实数 207→209，削血海壬从 1→2 档，继续到 14 才有 3 档。双热风打大狃拉从 20 特攻起才有击杀机会。少 1 速会与龙柱和中性满速 80 族同速，多 1 速则达到 134。这些断点只能作为可能解释。

{grid(["转移", "新 SP", "相对原配的变化"], ([x["move"], x["sp"], x["changes"]] for x in changes))}
先手 F 对以下十个压力点等权，同速半分，常规同优先度。{
        lines
    }。原配顺风 266 和内敛龙柱 264 都慢于极速电柱 277，胆小龙柱顺风 290 可超过。双方顺风时一起翻倍，空间只反转同优先度速度比较。电网命中后立刻以降速后的速度重排尚未行动者。[逐点曲线](curves.csv) 分别看速度和特攻的边际变化，未额外拟定补点方案。
"""
    if meta:
        report += meta_report(engine, *meta)
    report += f"""
## 证据边界与复跑

[Smogon Champions 固定源码](https://github.com/smogon/damage-calc/blob/{COMMIT}/calc/src/mechanics/champions.ts) · [运行清单](manifest.json) · [完整输入和 16 档](rolls.jsonl) · [单点明细](neighbors.csv)。使用世代编号 0 和 calculateChampions，手算只作独立核对。引擎复现未经过实机逐档验证。项目根目录运行 `python -m pokequant compare --offline{" --p0" if not meta else ""}`。本机 PowerShell 命令见 [README](../../../README.md)。

无法据此推断作者动机、选出率或最佳实战配点。没有不重叠的后续窗口。下一步冻结本次场景、约束和源哈希，在同规则的独立后续样本复测。跨规则只做迁移检验，累计快照不可当作独立对局。
"""
    (out / "report.md").write_text(report, encoding="utf8")
