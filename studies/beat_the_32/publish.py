"""Local-only evidence bundle. A failed check never advances the latest pointer."""

import platform
import subprocess
import sys
import unittest
from datetime import datetime, timezone

from pokequant.engine import COMMIT, DIGEST, ROOT, Engine
from pokequant.io import digest, save

from .checks import baseline
from .conditional import ATTACKS, BUILDS, HERE, export, sample
from .conditional_report import pct, render


def command(*parts):
    return subprocess.check_output(parts, cwd=ROOT, text=True, encoding="utf8").strip()


def revision():
    try:
        commit = command("git", "rev-parse", "HEAD")
        status = command("git", "status", "--porcelain=v1", "--untracked-files=all")
        return dict(commit=commit, dirty=bool(status), changed_entries=len(status.splitlines()))
    except (OSError, subprocess.CalledProcessError):
        return dict(commit=None, dirty=None, changed_entries=None)


def handoff(run, rows, thresholds):
    rates = [x for x in rows if x["model"] == "M1"]
    delta = " / ".join(f"{r['tweak_minus_jaylun_pp']:+.2f}" for r in rates)
    adverse = min((r for r in rows if r["model"] == "M4"), key=lambda r: r["tweak_minus_jaylun_pp"])
    git = run["git"]
    return f"""# 交接｜Beat the 32 · 03A / {run["id"]}

**默认保留原配。** 只在确保满血迎击或特别重视电柱十万的对局考虑把 3 防分给 2 HP 和 1 特防。

- **证据**　代码 `{git["commit"]}`，计算前未提交变更条数 {git["changed_entries"]}。[配置](../../studies/beat_the_32/03a.json) · [P0 证据](../../studies/beat_the_32/p0/manifest.json) · [引擎 {COMMIT[:10]}](https://github.com/smogon/damage-calc/tree/{COMMIT}/calc/src) · [清单](manifest.json) · [报告](report.md) · [曲线](survival.svg)。
- **样本**　M-D 双打固定压力集，三配点 × 三招 × 16 档，含重复伤害。无排位样本、真实 HP 分布或时间窗。
- **本轮变化**　复核 P0 满血结果，保持晴天、50 级喷 Y、单次命中与非暴击，改变受击前 HP。三点微调对原配固定速度和特攻。
- **结果**　满血十万由 14→16 档，先损 1 HP 时岩封由 11→9 档。M1 双岩崩、岩封、十万分别变化 {delta} 个百分点。M4 最大退化之一为 {adverse["attack"]} 预损 {adverse["scenario"]}，变化 {adverse["tweak_minus_jaylun_pp"]:+.2f} 个百分点。两种耐久方案都放弃了 B32 的部分速度和火力。
- **边界**　M1 若两岩招平分其余权重，十万权重高于 {pct(thresholds[1]["q"])} 微调才占优。模型均为假设，不能推出胜率。未验证实机、对手增伤和真实对局分布。
- **请独立审阅**　固定同一 HP 比例和扣同样整数 HP 哪个更贴近实际进场？若岩封权重高于岩崩，现有 q 阈值会如何偏移？只在能改变推荐且有明确输入时继续。
- **复现**　项目根运行 `python -m pokequant survival --offline`，内置 03A 回归 {run["tests"]} 项通过。精确数据见 [分模型表](models.csv) 和 [区间](intervals.csv)。
"""


def execute():
    git = revision()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_conditional.py")
    result = unittest.TextTestRunner(stream=sys.stderr).run(suite)
    if not result.wasSuccessful() or not result.testsRun or result.skipped:
        raise RuntimeError("03A checks failed")
    with Engine() as e:
        curves, evidence = sample(e)
        panels = {b: evidence[i * len(ATTACKS)]["def"] for i, b in enumerate(BUILDS)}
        audit = baseline(e)
    now = datetime.now(timezone.utc)
    rid = "03a-" + now.strftime("%Y%m%dT%H%M%S%fZ")
    out = ROOT / "reports" / rid
    out.mkdir(parents=True)
    files = [
        HERE / "03a.json",
        HERE / "p0/rolls.jsonl",
        HERE / "p0/manifest.json",
        ROOT / "data/teams/jaylun.json",
        ROOT / "pokequant/bridge.cjs",
        *HERE.glob("*.py"),
        *(ROOT / "pokequant").glob("*.py"),
        ROOT / "tests/test_conditional.py",
    ]
    run = dict(
        id=rid,
        time=now.isoformat(),
        git=git,
        engine=COMMIT,
        engine_sha256=DIGEST,
        python=platform.python_version(),
        node=command("node", "--version"),
        tests=result.testsRun,
        input_hashes={p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)},
        panels=panels,
        audit=audit,
        command="python -m pokequant survival --offline",
    )
    rows, thresholds = export(out, curves, evidence)
    render(out, run, curves, rows, thresholds)
    summary = handoff(run, rows, thresholds)
    (out / "handoff.md").write_text(summary, encoding="utf8")
    run["artifacts"] = {p.name: digest(p) for p in sorted(out.iterdir())}
    save(out / "manifest.json", run)
    # Render the same text with paths relative to the latest entry.
    latest = summary.replace("](../../", "](../")
    for name in ("manifest.json", "report.md", "survival.svg", "models.csv", "intervals.csv"):
        latest = latest.replace(f"]({name})", f"]({rid}/{name})")
    pointer = out.parent / "latest.md"
    tmp = out.parent / (rid + ".tmp")
    tmp.write_text(latest + f"\n[本次归档]({rid}/handoff.md)\n", encoding="utf8")
    tmp.replace(pointer)
    print(out / "report.md")
