"""Produce a portable public report. Private snapshot diagnostics stay on stdout."""

import platform
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from xml.etree import ElementTree

from pokequant.engine import COMMIT, DIGEST, ROOT, Engine
from pokequant.io import digest, read, save, table
from pokequant.pokedb import intersection, metadata, parse_detail

from .map import CONFIG, HERE, POOL, TEAM, build, intervals
from .render import chart, explorer, report


def snapshot_note(folder):
    key = "0894-00"
    path = folder / (key + ".md")
    source = read(folder / "sources.json")[key]
    if metadata(path, source["retrieved_at"]) != source:
        raise ValueError("Snapshot mismatch")
    entries = parse_detail(path.read_text("utf8"), key)
    timid = next(
        x["percent"]
        for x in entries
        if x["kind"] == "nature" and x["label"].startswith("おくびょう")
    )
    full = sum(x["percent"] for x in entries if x["kind"] == "sp" and x["sp"][5] == 32)
    low, high = intersection(timid, full)
    return (
        f"本地 M-9 电柱 · {source['as_of']} · 样本数未知 · 按展示百分比近似\n"
        f"胆小 {timid:.1f}%，已列满速配点合计 {full:.1f}%。假定分母一致，"
        f"胆小与已列满速配点交集约 {low:.1f}%–{high:.1f}%。"
        "未列配点另计，不能推断对局中的先手概率。"
    )


def git_state():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    try:
        rev = git("rev-parse", "HEAD")
        entries = git("status", "--porcelain", "--untracked-files=all").splitlines()
        return dict(commit=rev, dirty=bool(entries), changed_entries=len(entries))
    except (OSError, subprocess.CalledProcessError):
        return dict(commit=None, dirty=None, changed_entries=None)


def handoff(run, prefix):
    return f"""# 交接｜Speed Map · Jaylun

**同优先度、单边顺风。** 龙柱 264 与喷 Y 266 均超过内敛满速电柱 252。胆小 20、22 点分别同速，23 点超过两者。若先吃电网并降速，两个核心都只剩 176。先查效果是否生效，再排序剩余行动。

[报告]({prefix}report.md) · [关键图]({prefix}speed.svg) · [离线查询]({prefix}explorer.html) · [区间]({prefix}intervals.csv) · [速度点]({prefix}speeds.csv) · [清单]({prefix}manifest.json)

- 复跑 `python -m pokequant speed-map --offline`。运行 `{run["id"]}`，计算版本 `{run["git"]["commit"]}`，变更条数 {run["git"]["changed_entries"]}，引擎 `{COMMIT[:10]}`，专用测试 {run["tests"]} 项通过。
- 固定八个面板和 53 个对手形态。优先复核电柱 20–23 点及两种降速取整。隐藏性格只保留相容范围。未验证实机、胜率或实际选出。
- 等待研究负责人确认。Pick Four P0 → P1 尚未启动。
"""


def execute(snapshot=None):
    if snapshot is not None:
        print(snapshot_note(snapshot))
    revision = git_state()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_speed_map.py")
    result = unittest.TextTestRunner(stream=sys.stderr).run(suite)
    if not result.wasSuccessful() or not result.testsRun or result.skipped:
        raise RuntimeError("Speed checks failed")
    with Engine() as engine:
        ours, grid, settings, labels, checks = build(engine)
    rows = list(intervals(ours, grid, settings))
    now = datetime.now(timezone.utc)
    rid = "speed-map-" + now.strftime("%Y%m%dT%H%M%S%fZ")
    files = [
        TEAM,
        POOL,
        CONFIG,
        HERE / "explorer.html",
        ROOT / "docs/speed_map.md",
        ROOT / "pokequant/bridge.cjs",
        ROOT / "tests/test_speed_map.py",
        *HERE.glob("*.py"),
        *(ROOT / "pokequant").glob("*.py"),
    ]
    run = dict(
        id=rid,
        time=now.isoformat(),
        git=revision,
        tests=result.testsRun,
        engine_checks=checks,
        intervals=len(rows),
        python=platform.python_version(),
        node=subprocess.check_output(["node", "-v"], text=True).strip(),
        command="python -m pokequant speed-map --offline",
        engine=COMMIT,
        engine_sha256=DIGEST,
        inputs={p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)},
    )
    svg = chart(ours, grid, settings)
    ElementTree.fromstring(svg)
    html = explorer(ours, grid, settings, labels, rows)
    out = ROOT / "reports" / rid
    out.mkdir()
    table(out / "intervals.csv", rows)
    table(
        out / "speeds.csv",
        (
            dict(opponent=name, zh=labels[name], nature=profile, points=i, raw=value)
            for name, profiles in grid.items()
            for profile, values in profiles.items()
            for i, value in enumerate(values)
        ),
    )
    for name, text in [
        ("report.md", report(ours, grid, settings, labels, checks, run)),
        ("speed.svg", svg),
        ("explorer.html", html),
        ("handoff.md", handoff(run, "")),
    ]:
        (out / name).write_text(text, encoding="utf8", newline="\n")
    run["artifacts"] = {p.name: digest(p) for p in sorted(out.iterdir())}
    save(out / "manifest.json", run)
    tmp = out.parent / (rid + ".tmp")
    tmp.write_text(handoff(run, rid + "/"), encoding="utf8", newline="\n")
    tmp.replace(out.parent / "latest.md")
    print(out / "report.md")
