"""Close 03A with a reproducible sensitivity analysis of its frozen evidence."""

import platform
import sys
import unittest
from datetime import datetime, timezone
from fractions import Fraction as F

from pokequant.engine import COMMIT, DIGEST, ROOT
from pokequant.io import digest, save

from .boundary import (
    CONFIG,
    EXAMPLE,
    PRIOR,
    differences,
    equal_rows,
    export,
    probabilities,
    surfaces,
    thresholds,
)
from .boundary_plot import explorer, plot
from .conditional import HERE
from .conditional_report import diff, pct
from .publish import revision
from .report import grid


def report(run, models):
    delta = differences(models)
    a, b = delta["A"], delta["B"]
    pa, pb = [d.solve_p(EXAMPLE)[1] for d in (a, b)]
    tab = grid(
        ["满血概率 p", "模型 A 的 q*", "模型 B 的 q*"],
        ([pct(p), *[pct(q) for q in thresholds(delta, p)]] for p in map(F, CONFIG["table_p"])),
    )
    equal = grid(
        ["血量分布", "原配存活率", "微调存活率", "微调增量（百分点）"],
        (
            [r["model"], pct(r["jaylun"]), pct(r["tweak"]), diff(r["delta"])]
            for r in equal_rows(models)
        ),
    )
    coef = grid(
        ["模型", "物理损失 a", "特殊收益 b", "满血特殊收益 c"],
        (
            [k, f"{-d.v00} ≈ {pct(-d.v00)}", f"{d.v01} ≈ {pct(d.v01)}", str(d.v11)]
            for k, d in delta.items()
        ),
    )
    return f"""# Beat the 32 · 03A 最终复核

**三招等权时，建议把喷火龙 Y 的 3 点物防改为 2 点 HP 和 1 点特防。** 无论受击前满血概率是多少，微调在两种模型里都提高了单次命中后的综合存活率。真实排位的攻击构成未知，仍可把 Jaylun 原配作为保守起点。

[初次报告](../{PRIOR.name}/report.md) · [精确曲线数据](boundary.csv) · [交互计算器](explorer.html) · [复核清单](manifest.json)

![两条满血概率与十万伏特临界权重曲线](boundary.svg)

横轴 p 是遭遇指定攻击前满血的概率。纵轴是打平时的十万伏特权重 q*，显示 0%–35%。给定自己的 q，点在两条线以上则微调占优，两线以下则原配占优。橙色带内仅 B 支持微调。落在某条线上时，该模型打平。高于 35% 的部分全在微调区。

**一个能改变选择的例子**　令 q={pct(EXAMPLE)}，则模型 A 需要 p 超过 {pct(pa)}，模型 B 只需超过 {pct(pb)}。若 p=50%，微调在 A 下变化 {diff(a.at(F(1, 2), EXAMPLE))} 个百分点，在 B 下变化 {diff(b.at(F(1, 2), EXAMPLE))} 个百分点。此时即使知道准确的 p，仍需判断非满血时通常剩下多少 HP。这里的 p 和 q 都是情景假设。

## 固定对照

50 级、内敛、已 Mega、晴天，按 HP / 攻 / 防 / 特攻 / 特防 / 速排列。Jaylun 为 22/0/20/11/0/13，微调为 24/0/17/11/1/13。两者特攻 209、速度 133。只比较固执满攻烈咬陆鲨的双目标岩崩、固执满攻大狃拉的单目标岩石封锁、胆小满特攻雷吉艾勒奇的电晶体十万伏特。无墙、无暴击、无能力变化、无增伤道具。以一次命中为条件。两岩招各权重 (1−q)/2，十万权重 q，三招共用 p。

保留[原始伤害档](../{PRIOR.name}/inputs.json)的重复值。k=⌊hH⌋，仅 D<k 存活。模型 A 非满血时 h 在 90%–100% 连续均匀，B 为 75%–100%。积分时满血点本身没有质量。对每个 D，存活的最低比例是 (D+1)/H。对区间长度和逐档阈值分别积分，24 个配点、攻击、模型组合与[上轮精确结果](../{PRIOR.name}/models.csv)均相同。未重搜配点，未估计真实分布。

## 从三次单独攻击推导决策线

设每招存活率之差为微调减原配。满血时，岩崩 16→16 档，岩封 11→11 档，十万 14→16 档，故满血物理平均差为 0，特殊差 c=2/16。非满血时两岩招平均差记作 −a，十万差记作 b。

{coef}
把配点各自在四个端点 (p,q) 的存活率分别做两次线性插值，再相减。等价地，固定 p 后，纯岩招一侧的差为 L=−(1−p)a，纯十万一侧的差为 R=(1−p)b+pc。因此

```text
ΔV(p,q) = (1−q)L + qR
        = −(1−p)(1−q)a + q[(1−p)b + pc]

q*(p)   = −L / (R−L)
        = (1−p)a / [(1−p)(a+b) + pc]
```

对任意 p<1，本例 L<0<R，超过边界才值得挪点。p=1 时 q=0 打平，其余 q 微调严格占优。一般情况下先检查端点，均为零则整段打平，同号则没有内部交点，只有一个为零时仅该端点打平。固定 q 反求 p 也使用同一算法。

{tab}
[反解 p 的精确分数](inverse.csv) · [四端点存活率](corners.csv)。p=0 分别还原 M1、M2。B 在 p=50% 还原 M3，p=1 都还原 M0。M4 只列固定削血情景，本轮没有给它添加权重。

## 何时不必估计 p

记分母为 Z。对 p 求导得 −ac/Z²，两条线均严格递减。对 p<1，A 与 B 的边界通分相减，分子的符号由 (1−p)(a_A b_B−a_B b_A) + pc(a_A−a_B) 决定。代入表中精确值，两项系数都为正，故 A 始终较高，直到 p=1 两线相遇。

两模型的最大临界值出现在 A 的 p=0，为 **{a.solve_q(0)[1]} ≈ {float(a.solve_q(0)[1]):.5%}**。若 q 严格高于这个上界，在本研究的两种模型及任意 p 下都选微调。若恰好等于上界，仅 A 在 p=0 打平。不存在一个正的 q 能保证对所有 p 都应选原配。

### 三招等权的核验

{equal}
q=1/3 高于整个边界。固定 q 时 ΔV 对 p 线性，因此端点已证明整个范围。最小增量在 B 且 p=0，仍约 +0.93 个百分点。[等权精确值](equal.csv)。小幅正收益不代表可观测的实战胜率优势。

## Cross-Agent Review

**验证范围**　根据项目所有者转交的独立复核，ChatGPT 端仅看到初次摘要，以独立的基础伤害与枚举逻辑复现了五维合法数 586,680、确耐爽朗与固执双岩崩的最低偏离 22 和 33、爽朗最低偏离的 40 组，以及满血和部分削血档数、M1 阈值 27.39%。双方可比项一致。对方未直接检查完整代码与全部产物，此记录只表明部分数值交叉验证通过。新给出的七组双模型临界值、两个反解和四个等权增量在所示精度上也全部一致。

**修订理由**　[初次建议](../{PRIOR.name}/handoff.md)强调“默认保留原配”，原因是只掉 1 HP 就会失去双岩崩的确耐，岩封也从 11 档降为 9 档。这个反例仍成立，但它只比较了物理分支。忽略同一条件下十万从 12 档提高到 15 档，会高估保持满血的必要性。尤其在 M1，十万优势已抵消等权的两种岩招损失。

1. **指定压力集**　以三招等权的综合存活率为目标，两个备选中微调较优。并未证明它是所有合法配点中的最优解。
2. **模型鲁棒性**　对两种非满血分布与所有共同 p，等权结论均成立。改变 q 后，选择取决于边界。对其他血量分布、逐招不同的 p 或不同岩招比例没有相同保证。
3. **实际排位**　原配可保留为偏重物理可靠性的保守方案。若常遇到先削血后岩崩，保住这一条线可能更重要。真实条件权重、其他威胁、连续受击、换人、畏缩与可执行行动的收益均未系统验证。不能从这一项指标推出排位通用推荐。

这次协作发现的是从局部反例推向整体建议时缺少了权重条件。已将[先检查决策边界再采样](../../docs/methodology.md)写入长期方法。原始结论和数值记录保留，未追溯改写。

## 收线与复现

**03A 已结束。** 只有真实对战记录足以区分血量模型、条件权重出现新估计、有更具代表性的攻击样本，或实战表现与建议冲突时，再讨论重启。没有启动采集或其他课题。

运行 `python -m pokequant boundary --offline`，以 [参数](../../studies/beat_the_32/boundary.json) 和冻结的 03A 证据复算。共 {run["tests"]} 项边界测试通过。图用 1,001 个 p 采样点绘制，判断与反解使用准确分数。下载本目录的 explorer.html 和 boundary.svg 到同一文件夹，可离线调整 p、q。运行 ID 为 `{run["id"]}`，代码版本为 `{run["git"]["commit"]}`。
"""


def handoff(run, models, prefix, root):
    d = differences(models)
    limit = d["A"].solve_q(0)[1]
    gains = "、".join(f"{r['delta_pp']:+.2f}" for r in equal_rows(models))
    git = run["git"]
    return f"""# 交接｜Beat the 32 · 03A 最终复核（已收线）

**三招等权，选三点微调。** 满血不是必要条件。即使 p=0，两个模型的综合存活率也都提高。真实排位可以保留原配作为保守起点，当前证据不足以确定通用赢家。

[最终报告]({prefix}report.md) · [边界图]({prefix}boundary.svg) · [CSV]({prefix}boundary.csv) · [交互计算器]({prefix}explorer.html) · [运行清单]({prefix}manifest.json)

- **证据**　运行 `{run["id"]}`，代码 `{git["commit"]}`，运行前工作区变更条数 {git["changed_entries"]}。[输入参数]({root}studies/beat_the_32/boundary.json) · [上轮证据]({root}reports/{PRIOR.name}/manifest.json) · [引擎 {COMMIT[:10]}](https://github.com/smogon/damage-calc/tree/{COMMIT}/calc/src)。
- **唯一变化**　M-D 双打，沿用喷 Y 两配点和三招各 16 档。混合满血与两种连续血量分布，改变满血概率 p、十万决策权重 q。两个岩招平分其余权重。没有真实对战样本。
- **结果**　等权 M0–M3 依次增加 {gains} 个百分点。q 高于 {float(limit):.5%} 时两模型在所有 p 上均选微调。q=15%、p=50% 时 A 选原配，B 选微调。仅看物理且 p=0 时，A 的物理平均存活率损失 {float(-d["A"].v00 * 100):.2f} 个百分点。
- **独立审阅**　ChatGPT 仅凭摘要复核部分数值，双方数值一致，缺少权重条件的策略表述已修订。没有完整代码审计。真实权重、逐招血量差异与行动收益仍未验证。
- **复现**　`python -m pokequant boundary --offline`，{run["tests"]} 项边界测试通过。若取得足以改变选择的新证据，优先复核共享 p 和岩招等权这两个假设。当前停止。
"""


def execute():
    git = revision()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_boundary.py")
    result = unittest.TextTestRunner(stream=sys.stderr).run(suite)
    if not result.wasSuccessful() or result.skipped or not result.testsRun:
        raise RuntimeError("Boundary checks failed")
    models = surfaces(probabilities())
    now = datetime.now(timezone.utc)
    rid = "03a-final-" + now.strftime("%Y%m%dT%H%M%S%fZ")
    out = ROOT / "reports" / rid
    out.mkdir(parents=True)
    files = [PRIOR / f for f in ["manifest.json", "inputs.json", "models.csv"]]
    files.extend(
        [
            HERE / "boundary.json",
            HERE / "03a.json",
            HERE / "explorer.html",
            ROOT / "tests/test_boundary.py",
            ROOT / "data/teams/jaylun.json",
            *HERE.glob("*.py"),
            *(ROOT / "pokequant").glob("*.py"),
        ]
    )
    run = dict(
        id=rid,
        time=now.isoformat(),
        git=git,
        tests=result.testsRun,
        python=platform.python_version(),
        command="python -m pokequant boundary --offline",
        prior=PRIOR.name,
        engine=COMMIT,
        engine_sha256=DIGEST,
        mode="frozen Rolls; no battle engine rerun",
        input_hashes={p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)},
    )
    rows = export(out, models)
    plot(out, models, rows)
    explorer(out, models)
    (out / "report.md").write_text(report(run, models), encoding="utf8")
    (out / "handoff.md").write_text(handoff(run, models, "", "../../"), encoding="utf8")
    run["artifacts"] = {p.name: digest(p) for p in sorted(out.iterdir())}
    save(out / "manifest.json", run)
    tmp = out.parent / (rid + ".tmp")
    tmp.write_text(handoff(run, models, rid + "/", "../"), encoding="utf8")
    tmp.replace(out.parent / "latest.md")
    print(out / "report.md")
