from .chart import plot
from .conditional import ATTACKS, BUILDS, NAMES, displays, intervals
from .report import grid


def pct(x):
    return f"{float(x):.2%}"


def diff(x):
    return f"{float(100 * x):+.2f}"


def render(out, run, curves, rows, thresholds):
    plot(curves, out / "survival.svg")
    full = []
    for b in BUILDS:
        for a in ATTACKS:
            c = curves[b, a]
            margin = c.hp - max(c.rolls) - 1
            full.append(
                [
                    NAMES[b],
                    a,
                    c.hp,
                    f"{min(c.rolls)}–{max(c.rolls)}",
                    c.count(c.hp),
                    margin if margin >= 0 else "满血不确耐",
                ]
            )
    columns = ["模型", "攻击", "B32", "原配", "微调", "微调−原配", "原配−B32", "微调−B32"]
    summary = []
    discrete = {}
    for r in rows:
        v, w, t = [r[k] for k in BUILDS]
        if r["model"] == "M4":
            for b in BUILDS:
                discrete.setdefault(r["scenario"], {}).setdefault(b, [r[b + "_k"]]).append(
                    int(16 * r[b])
                )
        else:
            summary.append(
                [
                    r["model"],
                    r["attack"],
                    pct(v),
                    pct(w),
                    pct(t),
                    diff(t - w),
                    diff(w - v),
                    diff(t - v),
                ]
            )

    def triplet(nums):
        return f"{nums[0]} · " + "/".join(map(str, nums[1:]))

    examples = {}
    for r in displays(curves):
        examples.setdefault(r["h"], []).append(triplet([r["k"]] + [r[a] for a in ATTACKS]))
    ranges = []
    for a in ATTACKS:
        for mode in ("ratio", "chip"):
            parts = []
            for x in intervals(curves):
                if (
                    x["mode"] != mode
                    or x["attack"] != a
                    or x["left"] != "tweak"
                    or x["right"] != "jaylun"
                ):
                    continue
                a0, a1 = x["start"], x["end"]
                tag = {-1: "原", 0: "平", 1: "微"}[x["sign"]]
                if mode == "ratio":
                    interval = (
                        pct(a0)
                        if a0 == a1
                        else f"[{pct(a0)}, {pct(a1)}" + ("]" if x["end_inclusive"] else ")")
                    )
                else:
                    interval = str(a0) if a0 == a1 else f"{a0}–{a1}"
                parts.append(tag + " " + interval)
            ranges.append(
                f"**{a} · "
                + ("剩余比例" if mode == "ratio" else "固定削血")
                + "**　"
                + "，".join(parts)
                + "。"
            )
    text = f"""# 03A　喷火龙 Y 在受伤后还值得挪 3 点吗？

**默认保留 Jaylun 原配。** 若有把握满血迎击，或尤其需要接住无增伤的胆小电柱十万伏特，再把 3 防移给 2 HP、1 特防。

- **支持微调**　满血时十万由 14/16 变成 16/16。双岩崩同为 16/16，岩石封锁同为 11/16。
- **反例**　只损失 1 HP，双岩崩由 16 降到 15 档，岩封由 11 降到 9 档。剩余 90% 时，微调对两种岩招分别少 3 档和 1 档，对十万多 3 档。三者不能同时改善。
- **下一步**　若要决定实战是否换配点，最有价值的是核对目标对局中受击前仍满血的比例，并按攻击分别记录。本轮没有采样或拟合血量。

![三组配点在三种攻击下的精确阶梯曲线](survival.svg)

## 固定了什么

运行 `{run["id"]}`。沿用 [P0](../../studies/beat_the_32/p0/report.md) 的 Jaylun 队，M-D 双打 50 级，内敛喷火龙已 Mega，日照晴天，无墙、无威吓、无能力变化、无增伤道具。攻击依次是固执满攻烈咬陆鲨（200）双目标岩崩、固执满攻大狃拉（200）单目标岩石封锁、胆小满特攻雷吉艾勒奇（152）电晶体十万伏特。每次仅一次命中、无暴击，不计畏缩、降速或能否行动。

{grid(["方案", "HP/攻/防/特攻/特防/速 SP", "HP", "防", "特防", "特攻", "速"], ([NAMES[b], "/".join(map(str, p)), *[run["panels"][b][k] for k in ("hp", "def", "spd", "spa", "spe")]] for b, p in BUILDS.items()))}
两种耐久配点对 B32 的存活在三项上均不差，低血时有大量平局。相较 B32，特攻下降 23，速度下降 19。P0 的晴天日光束打已扣 1/8 的海壬 A，击杀从 11/16 降至 2/16。两种耐久配点之间没有这项差异。这里没有估计胜率或使用频率。

{grid(["方案", "攻击", "满血", "伤害", "满血存活 /16", "最多可先损 HP 仍确耐"], full)}
当前 HP 为 k，存活要求伤害严格小于 k，重复伤害按出现次数计数。安全削血量为 H−最大伤害−1。9 组输入、引擎版本和逐档结果均与 P0 记录对齐。[原始配置和 16 档](inputs.json) · [全血线长表](curves.csv)

## 血量假设改变了多少

M0 固定满血。M1 在 90%–100%、M2 在 75%–100% 之间连续均匀抽取剩余比例 h，再取 k=⌊hH⌋。M3 为一半满血、一半 M2。连续分布的满血端点权重为零。逐整数 HP 区间积分与逐档计算 h≥(D+1)/H 的概率以有理数互验。以下均为人工敏感性分析，差值单位为百分点。

{grid(columns, sorted(summary, key=lambda x: (x[0], ATTACKS.index(x[1]))))}
### 需要多重视十万伏特才值得换

设三种攻击中十万占决策权重 q，两种岩招各占 (1−q)/2。下表中微调的加权差为 (1−q) × 岩招平均差 + q × 十万差。临界值处打平。q 是使用者赋予这三种风险的相对权重，不能当作电柱使用率。

{grid(["模型", "岩招平均差 pp", "十万差 pp", "打平 q", "微调相对原配"], ([x["model"], diff(x["physical"]), diff(x["electric"]), pct(x["q"]) if x["q"] is not None else "—", x["case"]] for x in thresholds))}
[模型表与精确分数](models.csv) · [临界值](thresholds.csv)

## 相同剩余比例与相同削血量

每格为 **当前 HP · 双岩崩 / 岩封 / 十万存活档数**，分母均为 16。低于 1 HP 视作倒下。展示点不参与连续模型的数值平均。

{grid(["剩余 h", "B32", "原配", "微调"], ([pct(h), *values] for h, values in examples.items()))}
**M4 逐项压力测试**　先扣去损失，再求整数 HP，各行没有频率权重。原配扣 ⌊175/8⌋ 后为 154 HP，直接取 ⌊87.5% × 175⌋ 则是 153 HP，差 1 点。这是取整造成的差异。

{grid(["预损量", "B32", "原配", "微调"], ([loss, *[triplet(values[b]) for b in BUILDS]] for loss, values in discrete.items()))}
## 哪些差异会反转

同一攻击内，只有岩封出现严格优劣反转。微调在 [157/177, 157/175) 和 [161/177, 161/175) 两小段占优。前一段是 156 伤害的首个存活边界，后一段是 160 档的边界。相同固定削血时只有 15–16 或 19–20 HP 占优。岩崩从未因微调更好，十万从未因微调更差。后两项在连续模型中也有差异，不能仅归因于满血取整。

下列“原”“微”分别表示严格占优，“平”为相等。百分比边界显示两位，精确端点、与 B32 的对照及反转标志见 [区间表](intervals.csv)。区间左闭，右端依括号判断，整数削血两端均含。

{chr(10).join(chr(10) + s for s in ranges)}

## 复核入口

运行 `python -m pokequant survival --offline`。见 [试验配置](../../studies/beat_the_32/03a.json)、[运行清单](manifest.json) 和 [交接摘要](handoff.md)。旧搜索的独立组合校验得到 {run["audit"]["space"]:,} 组，速度至少 133 时爽朗双岩崩最低 d={run["audit"]["爽朗双岩崩"]["d"]}，恰有 {run["audit"]["爽朗双岩崩"]["count_at_minimum"]} 组达到该最低值，固执最低 d={run["audit"]["固执双岩崩"]["d"]}。没有重新搜索最优配点。
"""
    (out / "report.md").write_text(text, encoding="utf8")
