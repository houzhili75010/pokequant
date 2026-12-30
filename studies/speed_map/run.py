"""Produce a portable public report. Private snapshot diagnostics stay on stdout."""

import platform
import subprocess
from dataclasses import asdict
from datetime import datetime, timezone
from xml.etree import ElementTree

from pokequant.engine import COMMIT, DIGEST, ROOT, Engine
from pokequant.io import digest, read, save, table
from pokequant.pokedb import intersection, metadata, parse_detail

from .inputs import resolve
from .map import CONFIG, HERE, build, intervals
from .render import chart, context, explorer, report


def snapshot_note(folder, season, regulation):
    key = "0894-00"
    path = folder / (key + ".md")
    source = read(folder / "sources.json")[key]
    if metadata(path, source["retrieved_at"], season, regulation) != source:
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
        f"本地 M-{season} 电柱 · {source['as_of']} · 样本数未知 · 按展示百分比近似\n"
        f"胆小 {timid:.1f}%，已列满速配点合计 {full:.1f}%。假定分母一致，"
        f"胆小与已列满速配点交集约 {low:.1f}%–{high:.1f}%。"
        "未列配点另计，不能推断对局中的先手概率。"
    )


def git_state():
    def git(*args):
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()

    try:
        rev = git("rev-parse", "HEAD")
        entries = git("status", "--porcelain", "--untracked-files=all").splitlines()
        return dict(commit=rev, dirty=bool(entries), changed_entries=len(entries))
    except (OSError, subprocess.CalledProcessError):
        return dict(commit=None, dirty=None, changed_entries=None)


def execute(*, snapshot=None, output=None, **options):
    revision = git_state()
    study = resolve(snapshot=snapshot, **options)
    if snapshot and (snapshot / "0894-00.md").exists():
        print(snapshot_note(snapshot, study.season, study.rules.regulation))
    with Engine() as engine:
        ours, grid, settings, labels, checks = build(engine, study)
    rows = list(intervals(ours, grid, settings))
    now = datetime.now(timezone.utc)
    rid = "speed-map-" + now.strftime("%Y%m%dT%H%M%S%fZ")
    files = [
        CONFIG,
        HERE / "baseline.json",
        HERE / "explorer.html",
        ROOT / "pokequant/bridge.cjs",
        *HERE.glob("*.py"),
        *(ROOT / "pokequant").glob("*.py"),
    ]
    run = dict(
        id=rid,
        time=now.isoformat(),
        git=revision,
        engine_checks=checks,
        intervals=len(rows),
        python=platform.python_version(),
        node=subprocess.check_output(["node", "-v"], text=True).strip(),
        engine=COMMIT,
        engine_sha256=DIGEST,
        compatibility=study.rules.status,
        season=study.season,
        rules=asdict(study.rules),
        top_n=study.top_n,
        team=study.team,
        resolved_team=study.members,
        opponents=labels,
        source=study.source,
        source_hashes={k: digest(v) for k, v in study.files.items()},
        inputs={p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)},
    )
    svg = chart(ours, grid, settings, study)
    ElementTree.fromstring(svg)
    html = explorer(ours, grid, settings, labels, rows, study)
    out = (output or ROOT / "reports/local") / rid
    out.mkdir(parents=True)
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
        ("report.md", report(study, ours, grid, settings, checks, run)),
        ("speed.svg", svg),
        ("explorer.html", html),
        (
            "handoff.md",
            f"# {context(study)}\n\n[报告](report.md) · [运行清单](manifest.json) · {study.rules.status}\n",
        ),
    ]:
        (out / name).write_text(text, encoding="utf8", newline="\n")
    run["artifacts"] = {p.name: digest(p) for p in sorted(out.iterdir())}
    save(out / "manifest.json", run)
    print(out / "report.md")
    return out
